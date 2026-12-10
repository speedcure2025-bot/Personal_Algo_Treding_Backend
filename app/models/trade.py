"""Trade model."""

from sqlalchemy import Column, DateTime, Float, Integer, String, func
import uuid

from app.db.base import Base


class Trade(Base):
    __tablename__ = "trades"

    id = Column(String, primary_key=True, default=lambda: f"TRD-{uuid.uuid4().hex[:4].upper()}")
    strategy_id = Column(String, index=True, nullable=False)
    symbol = Column(String, nullable=False, index=True)
    side = Column(String, nullable=False)  # BUY | SELL
    qty = Column(Integer, nullable=False)
    entry_time = Column(DateTime(timezone=True), nullable=False)
    entry_price = Column(Float, nullable=False)
    exit_time = Column(DateTime(timezone=True), nullable=True)
    exit_price = Column(Float, nullable=True)
    pnl = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):  # pragma: no cover
        return f"<Trade(id={self.id}, symbol={self.symbol}, pnl={self.pnl})>"
