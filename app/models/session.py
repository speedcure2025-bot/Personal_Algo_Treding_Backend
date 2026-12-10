"""Session model."""

from sqlalchemy import Boolean, Column, DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
import uuid

from app.db.base import Base


class Session(Base):
    __tablename__ = "sessions"

    id = Column(String, primary_key=True, default=lambda: f"SES-{uuid.uuid4().hex[:8]}")
    user_id = Column(String, index=True, nullable=False)
    email = Column(String, nullable=False)
    issued_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    idle_expires_at = Column(DateTime(timezone=True), nullable=False)
    last_active_at = Column(DateTime(timezone=True), nullable=False)
    device_label = Column(String, nullable=True)
    browser = Column(String, nullable=True)
    os = Column(String, nullable=True)
    device_type = Column(String, nullable=True)
    location = Column(String, nullable=True)
    ip = Column(String, nullable=True)
    is_current = Column(Boolean, default=False, nullable=False)
    is_demo_seed = Column(Boolean, default=False, nullable=False)

    def __repr__(self):  # pragma: no cover
        return f"<Session(id={self.id}, user_id={self.user_id})>"
