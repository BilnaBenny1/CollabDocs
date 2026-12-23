from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import create_access_token, create_demo_login_ticket, verify_demo_login_ticket, verify_password
from ..database import get_db
from ..dependencies import get_current_user
from ..models import User
from ..schemas import DemoLoginRequest, DemoLoginTicketResponse, LoginRequest, TokenResponse, UserResponse


router = APIRouter(prefix="/api/auth", tags=["authentication"])
DEMO_ACCOUNT_EMAILS = {
    "owner": "bilna@example.com",
    "collaborator": "anjali@example.com",
}


@router.post("/demo-ticket", response_model=DemoLoginTicketResponse)
def demo_login_ticket(payload: DemoLoginRequest, db: Session = Depends(get_db)):
    email = DEMO_ACCOUNT_EMAILS[payload.role]
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The requested demo account is not configured",
        )
    return DemoLoginTicketResponse(ticket=create_demo_login_ticket(email))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    valid_demo_ticket = verify_demo_login_ticket(payload.email, payload.password)
    if user is None or not (valid_demo_ticket or verify_password(payload.password, user.password_hash)):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserResponse)
def current_user(user: User = Depends(get_current_user)):
    return user
