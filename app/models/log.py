"""Audit log model."""

from sqlalchemy import func, Column, DateTime, Integer, String, Text
import uuid

from app.db.base import Base


class Log(Base):
    __tablename__ = "logs"

    id = Column(String, primary_key=True, default=lambda: f"LOG-{uuid.uuid4().hex[:4].upper()}")
    time = Column(DateTime(timezone=True), nullable=False)
    level = Column(String, nullable=False)  # INFO | WARNING | ERROR
    strategy_id = Column(String, index=True, nullable=True)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):  # pragma: no cover
        return f"<Log(id={self.id}, level={self.level}, time={self.time})>"
