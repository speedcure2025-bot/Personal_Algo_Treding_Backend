"""Password reset token model."""

from sqlalchemy import Boolean, Column, DateTime, String, func

from app.db.base import Base


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(String, primary_key=True)  # the token value itself (url-safe random)
    user_id = Column(String, index=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)

    def __repr__(self):  # pragma: no cover
        return f"<PasswordResetToken(user_id={self.user_id}, used={self.used})>"
