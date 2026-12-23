import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import hash_password
from app.database import Base, get_db
from app.main import app
from app.models import User


@pytest.fixture
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestingSessionLocal() as db:
        db.add_all([
            User(name="Bilna", email="bilna@example.com", password_hash=hash_password("test-only-bilna-password")),
            User(name="Anjali", email="anjali@example.com", password_hash=hash_password("test-only-anjali-password")),
        ])
        db.commit()
    test_client = TestClient(app)
    try:
        yield test_client
    finally:
        test_client.close()
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


@pytest.fixture
def bilna_token(client):
    response = client.post("/api/auth/login", json={"email": "bilna@example.com", "password": "test-only-bilna-password"})
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
def bilna_headers(bilna_token):
    return {"Authorization": f"Bearer {bilna_token}"}
