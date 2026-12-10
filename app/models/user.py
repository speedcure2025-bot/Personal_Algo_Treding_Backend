"""User model."""

from sqlalchemy import Boolean, Column, DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
import uuid

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    display_name = Column(String, nullable=True)
    initials = Column(String, nullable=True)
    mfa_enabled = Column(Boolean, default=False, nullable=False)
    totp_secret = Column(String, nullable=True)  # base32 TOTP secret (set during MFA setup)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    password_updated_at = Column(DateTime(timezone=True), nullable=True)

    def __repr__(self):  # pragma: no cover
        return f"<User(id={self.id}, email={self.email})>"
