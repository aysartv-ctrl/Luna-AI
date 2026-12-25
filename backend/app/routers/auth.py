from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from app.auth import (
    auth_is_required,
    create_session,
    extract_token,
    hash_password,
    require_auth,
    revoke_session,
    users_exist,
    verify_password,
)
from app.config import Settings, get_settings
from app.database import get_db
from app.models import UserAccount
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


router = APIRouter(prefix="/api/auth", tags=["auth"])
bearer_scheme = HTTPBearer(auto_error=False)


@router.get("/status")
def auth_status(db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict:
    return {
        "auth_required": auth_is_required(db, settings),
        "setup_required": settings.luna_auth_required and not users_exist(db),
        "users_exist": users_exist(db),
    }


@router.post("/setup")
def setup_admin(payload: dict, db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict:
    if users_exist(db):
        raise HTTPException(status_code=400, detail="An account already exists")
    username = str(payload.get("username") or "").strip()
    password = str(payload.get("password") or "")
    if len(username) < 3 or len(password) < 12:
        raise HTTPException(status_code=400, detail="Username must be 3+ characters and password 12+ characters")
    user = UserAccount(username=username, password_hash=hash_password(password), role="admin")
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_session(db, user, settings.session_ttl_hours)
    return {"token": token, "username": user.username}


@router.post("/login")
def login(payload: dict, response: Response, db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict:
    username = str(payload.get("username") or "").strip()
    password = str(payload.get("password") or "")
    user = db.query(UserAccount).filter(UserAccount.username == username).first()
    if user is None or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = create_session(db, user, settings.session_ttl_hours)
    response.set_cookie("luna_session", token, httponly=True, samesite="lax")
    return {"token": token, "username": user.username}


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    token = extract_token(request, credentials)
    if token:
        revoke_session(db, token)
    response.delete_cookie("luna_session")
    return {"ok": True}


@router.get("/me", dependencies=[Depends(require_auth)])
def me(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> dict:
    from app.auth import session_user

    token = extract_token(request, credentials)
    user = session_user(db, token) if token else None
    if user is None:
        return {"username": "local", "role": "local"}
    return {"username": user.username, "role": user.role}
