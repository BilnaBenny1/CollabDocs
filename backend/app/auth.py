import base64
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from pwdlib import PasswordHash


ALGORITHM = "HS256"


def load_secret_key(secret_path: Path) -> str:
    configured_secret = os.getenv("JWT_SECRET_KEY")
    if configured_secret:
        return configured_secret
    if os.getenv("APP_ENV") == "production":
        raise RuntimeError("JWT_SECRET_KEY must be configured in production")

    try:
        secret = secret_path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        secret = secrets.token_urlsafe(48)
        try:
            descriptor = os.open(secret_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            return load_secret_key(secret_path)
        with os.fdopen(descriptor, "w", encoding="utf-8") as secret_file:
            secret_file.write(secret)

    if not secret:
        raise RuntimeError(f"JWT secret file is empty: {secret_path}")
    return secret


SECRET_KEY = load_secret_key(Path(__file__).resolve().parents[1] / ".local_jwt_secret")
TOKEN_EXPIRE_HOURS = 12
DEMO_LOGIN_TICKET_EXPIRE_MINUTES = 5
password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)


def create_access_token(subject: str) -> str:
    expires = datetime.now(timezone.utc) + timedelta(hours=TOKEN_EXPIRE_HOURS)
    return jwt.encode({"sub": subject, "exp": expires}, SECRET_KEY, algorithm=ALGORITHM)


def create_demo_login_ticket(email: str) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=DEMO_LOGIN_TICKET_EXPIRE_MINUTES)
    payload = f"{int(expires.timestamp())}:{email.lower()}"
    signature = base64.urlsafe_b64encode(
        hmac.new(SECRET_KEY.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).digest()
    ).rstrip(b"=").decode("ascii")
    return f"{payload}:{signature}"


def verify_demo_login_ticket(email: str, ticket: str) -> bool:
    try:
        expires_at, ticket_email, signature = ticket.rsplit(":", 2)
        expires = int(expires_at)
    except (AttributeError, ValueError):
        return False

    payload = f"{expires_at}:{ticket_email}"
    expected_signature = base64.urlsafe_b64encode(
        hmac.new(SECRET_KEY.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).digest()
    ).rstrip(b"=").decode("ascii")
    return (
        expires > int(datetime.now(timezone.utc).timestamp())
        and ticket_email == email.lower()
        and hmac.compare_digest(signature, expected_signature)
    )


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
