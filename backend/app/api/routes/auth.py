from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.auth import hash_session_token, new_session_token, verify_password
from app.core.config import get_settings
from app.db.database import get_db
from app.db.models import User, UserSession
from app.schemas.customer import LoginInput, UserOut

router = APIRouter(prefix="/auth", tags=["authentication"])
COOKIE_NAME = "customer360_session"
SESSION_HOURS = 12


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid email or password",
        headers={"WWW-Authenticate": "Cookie"},
    )


def get_current_user(
    session_token: str | None = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
) -> User:
    if not session_token:
        raise HTTPException(status_code=401, detail="Sign in required")

    token_hash = hash_session_token(session_token)
    user_session = db.get(UserSession, token_hash)
    if user_session is None:
        raise HTTPException(status_code=401, detail="Sign in required")

    expires_at = user_session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        db.delete(user_session)
        db.commit()
        raise HTTPException(status_code=401, detail="Session expired; sign in again")

    user = db.get(User, user_session.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Sign in required")
    return user


@router.post("/login", response_model=UserOut)
def login(payload: LoginInput, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise unauthorized()

    token = new_session_token()
    expires_at = datetime.now(timezone.utc) + timedelta(hours=SESSION_HOURS)
    db.add(UserSession(token_hash=hash_session_token(token), user_id=user.id, expires_at=expires_at))
    db.commit()
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=SESSION_HOURS * 60 * 60,
        httponly=True,
        secure=get_settings().session_cookie_secure,
        samesite="lax",
        path="/api",
    )
    return UserOut(email=user.email)


@router.get("/me", response_model=UserOut)
def current_user(user: User = Depends(get_current_user)):
    return UserOut(email=user.email)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    session_token: str | None = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
):
    if session_token:
        user_session = db.get(UserSession, hash_session_token(session_token))
        if user_session is not None:
            db.delete(user_session)
            db.commit()
    response.delete_cookie(
        key=COOKIE_NAME,
        path="/api",
        httponly=True,
        secure=get_settings().session_cookie_secure,
        samesite="lax",
    )
