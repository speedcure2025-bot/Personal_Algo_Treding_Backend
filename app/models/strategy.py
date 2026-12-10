"""Strategy model."""

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSON
import uuid

from app.db.base import Base


class Strategy(Base):
    __tablename__ = "strategies"

    id = Column(String, primary_key=True, default=lambda: f"STRAT-{uuid.uuid4().hex[:4].upper()}")
    name = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    instruments = Column(JSON, nullable=True)  # list of symbol strings
    timeframe = Column(String, nullable=True)
    mode = Column(String, nullable=False, default="paper")  # paper | live
    status = Column(String, nullable=False, default="stopped")  # running | paused | stopped | error
    loss_limit_stopped = Column(Boolean, default=False, nullable=False)
    allocated_capital = Column(Float, default=0.0, nullable=False)
    today_pnl = Column(Float, default=0.0, nullable=False)
    trades_today = Column(Integer, default=0, nullable=False)
    error_message = Column(Text, nullable=True)
    params = Column(JSON, nullable=True)  # strategy-specific parameters
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):  # pragma: no cover
        return f"<Strategy(id={self.id}, name={self.name}, status={self.status})>"
