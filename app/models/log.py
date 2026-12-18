"""Audit log model."""

from sqlalchemy import Column, DateTime, String, Text, func

from app.db.base import Base


class Log(Base):
    __tablename__ = "logs"

    # Sequential ids (LOG-1001, LOG-1002, ...) are always assigned explicitly
    # by the logging service — there is deliberately no uuid-style fallback
    # default, so an insert without an explicit id fails loudly instead of
    # silently violating the spec's id format.
    id = Column(String, primary_key=True)
    time = Column(DateTime(timezone=True), nullable=False)
    level = Column(String, nullable=False)  # INFO | WARNING | ERROR
    strategy_id = Column(String, index=True, nullable=True)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):  # pragma: no cover
        return f"<Log(id={self.id}, level={self.level}, time={self.time})>"
