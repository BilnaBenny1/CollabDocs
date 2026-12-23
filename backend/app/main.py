import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi import Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .auth import hash_password
from .database import Base, SessionLocal, engine, get_db
from .models import User
from .routes import auth_routes, document_routes, sharing_routes


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if os.getenv("APP_ENV") == "production" and not os.getenv("JWT_SECRET_KEY"):
        raise RuntimeError("JWT_SECRET_KEY must be configured in production")
    initialize_database()
    yield


app = FastAPI(title="CollabDocs API", version="1.0.0", lifespan=lifespan)
origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router)
app.include_router(document_routes.router)
app.include_router(sharing_routes.router)


def initialize_database():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        demo_users = [
            ("Bilna", "bilna@example.com", "BILNA_DEMO_PASSWORD"),
            ("Anjali", "anjali@example.com", "ANJALI_DEMO_PASSWORD"),
        ]
        for name, email, password_variable in demo_users:
            if db.scalar(select(User).where(User.email == email)) is None:
                password = os.getenv(password_variable)
                if not password:
                    raise RuntimeError(
                        f"{password_variable} must be configured before seeding demo users"
                    )
                db.add(User(name=name, email=email, password_hash=hash_password(password)))
        db.commit()


@app.get("/api/health", tags=["health"])
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable",
        ) from None
    return {"status": "ok"}


static_dir = Path(__file__).resolve().parents[2] / "static"
if static_dir.is_dir():
    app.mount("/assets", StaticFiles(directory=static_dir / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        requested = (static_dir / full_path).resolve()
        if requested.is_relative_to(static_dir.resolve()) and requested.is_file():
            return FileResponse(requested)
        return FileResponse(static_dir / "index.html")
