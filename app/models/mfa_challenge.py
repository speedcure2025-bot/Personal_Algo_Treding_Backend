"""MFA challenge model - persisted login-time TOTP challenges."""

from sqlalchemy import Boolean, Column, DateTime, Integer, String, func
import uuid

from app.db.base import Base


class MfaChallenge(Base):
    __tablename__ = "mfa_challenges"

    id = Column(String, primary_key=True, default=lambda: f"CHL-{uuid.uuid4().hex[:10].upper()}")
    user_id = Column(String, index=True, nullable=False)
    attempts_remaining = Column(Integer, default=5, nullable=False)
    cancelled = Column(Boolean, default=False, nullable=False)
    consumed = Column(Boolean, default=False, nullable=False)
    issued_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)

    def __repr__(self):  # pragma: no cover
        return f"<MfaChallenge(id={self.id}, user_id={self.user_id})>"
