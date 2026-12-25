"""Authentication for local and remote deployments.

Local single-user mode stays open. Remote mode accepts:
- a session token issued by /api/auth/login
- the optional bootstrap LUNA_API_KEY
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.models import AuthSession, UserAccount, utcnow


bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, _digest = stored.split("$", 1)
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(password, salt), stored)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def users_exist(db: Session) -> bool:
    return db.query(UserAccount).first() is not None


def auth_is_required(db: Session, settings: Settings) -> bool:
    return settings.auth_required or users_exist(db)


def create_session(db: Session, user: UserAccount, ttl_hours: int) -> str:
    token = secrets.token_urlsafe(32)
    session = AuthSession(
        user_id=user.id,
        token_hash=hash_token(token),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=ttl_hours),
    )
    db.add(session)
    db.commit()
    return token


def session_user(db: Session, token: str) -> UserAccount | None:
    row = db.query(AuthSession).filter(AuthSession.token_hash == hash_token(token)).first()
    if row is None:
        return None
    expires = row.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        db.delete(row)
        db.commit()
        return None
    return db.get(UserAccount, row.user_id)


def revoke_session(db: Session, token: str) -> None:
    row = db.query(AuthSession).filter(AuthSession.token_hash == hash_token(token)).first()
    if row:
        db.delete(row)
        db.commit()


def extract_token(request: Request, credentials: HTTPAuthorizationCredentials | None) -> str | None:
    if credentials and credentials.scheme.lower() == "bearer":
        return credentials.credentials
    header = request.headers.get("X-API-Key")
    if header:
        return header
    cookie = request.cookies.get("luna_session")
    return cookie


def require_auth(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> None:
    if not auth_is_required(db, settings):
        return

    token = extract_token(request, credentials)
    if token and settings.luna_api_key and hmac.compare_digest(token, settings.luna_api_key):
        return
    if token and session_user(db, token):
        return
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required",
        headers={"WWW-Authenticate": "Bearer"},
    )


def touch_expired_sessions(db: Session) -> None:
    now = utcnow()
    expired = db.query(AuthSession).filter(AuthSession.expires_at < now).all()
    for row in expired:
        db.delete(row)
    if expired:
        db.commit()
