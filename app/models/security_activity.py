"""Security activity model."""

from sqlalchemy import Column, DateTime, Integer, String, Text, func
import uuid

from app.db.base import Base


class SecurityActivity(Base):
    __tablename__ = "security_activity"

    id = Column(String, primary_key=True, default=lambda: f"ACT-{uuid.uuid4().hex[:4].upper()}")
    user_id = Column(String, index=True, nullable=True)  # scope activity to a user
    type = Column(String, nullable=False)  # login | login_failed | logout | mfa_* | password_* | session_* | recovery_*
    label = Column(String, nullable=False)
    detail = Column(Text, nullable=True)
    tone = Column(String, nullable=False)  # success | danger | warning | info | neutral
    at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):  # pragma: no cover
        return f"<SecurityActivity(id={self.id}, type={self.type})>"
