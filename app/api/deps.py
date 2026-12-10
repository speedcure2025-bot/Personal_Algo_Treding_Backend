"""API dependencies: database, authentication, etc."""

from datetime import datetime, timezone
from typing import Generator, Optional

from fastapi import Cookie, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decode_token
from app.db.session import SessionLocal
from app.models.session import Session as SessionModel
from app.models.user import User

SESSION_COOKIE = "algocontrol_session"

# auto_error=False so a missing Bearer token falls back to the cookie
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login", auto_error=False
)


def get_db() -> Generator:
    """Yield a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    db: Session = Depends(get_db),
    token: Optional[str] = Depends(oauth2_scheme),
    session_id: Optional[str] = Cookie(None, alias=SESSION_COOKIE),
) -> User:
    """Resolve the current user.

    Two accepted credentials, in priority order:
    1. ``Authorization: Bearer <jwt>`` — carries ``sub`` = user id.
    2. ``algocontrol_session`` httpOnly cookie — maps to a DB session row.

    Raises 401 when neither resolves to a live, unexpired identity.
    """
    user: Optional[User] = None

    if token:
        payload = decode_token(token)
        if payload and payload.get("sub"):
            user = db.query(User).filter(User.id == payload["sub"]).first()

    if user is None and session_id:
        session = (
            db.query(SessionModel).filter(SessionModel.id == session_id).first()
        )
        if session:
            now = datetime.now(timezone.utc)
            expires_at = (
                session.expires_at
                if session.expires_at.tzinfo
                else session.expires_at.replace(tzinfo=timezone.utc)
            )
            idle_expires_at = (
                session.idle_expires_at
                if session.idle_expires_at.tzinfo
                else session.idle_expires_at.replace(tzinfo=timezone.utc)
            )
            if expires_at > now and idle_expires_at > now:
                # Touch idle expiry (active authenticated request)
                session.last_active_at = now
                from app.services.auth_service import IDLE_TIMEOUT

                session.idle_expires_at = now + IDLE_TIMEOUT
                db.commit()
                user = db.query(User).filter(User.id == session.user_id).first()

    if user is None:
        raise _unauthorized()

    return user
