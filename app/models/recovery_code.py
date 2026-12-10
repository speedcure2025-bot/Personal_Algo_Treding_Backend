"""Recovery code model - single-use MFA fallback codes."""

from sqlalchemy import Boolean, Column, DateTime, String, func
import uuid

from app.db.base import Base


class RecoveryCode(Base):
    __tablename__ = "recovery_codes"

    id = Column(String, primary_key=True, default=lambda: f"RC-{uuid.uuid4().hex[:10].upper()}")
    user_id = Column(String, index=True, nullable=False)
    code = Column(String, index=True, nullable=False, unique=True)  # AC-XXXXX-XXXXX
    used = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)

    def __repr__(self):  # pragma: no cover
        return f"<RecoveryCode(id={self.id}, used={self.used})>"
