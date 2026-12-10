"""Position model."""

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, func
import uuid

from app.db.base import Base


class Position(Base):
    __tablename__ = "positions"

    id = Column(String, primary_key=True, default=lambda: f"POS-{uuid.uuid4().hex[:4].upper()}")
    symbol = Column(String, nullable=False, index=True)
    strategy_id = Column(String, index=True, nullable=False)
    side = Column(String, nullable=False)  # BUY | SELL
    qty = Column(Integer, nullable=False)
    avg_price = Column(Float, nullable=False)
    ltp = Column(Float, nullable=False)  # last traded price
    entry_time = Column(DateTime(timezone=True), nullable=False)
    tick_size = Column(Float, default=0.05, nullable=False)
    volatility = Column(Float, default=1.5, nullable=False)
    margin_rate = Column(Float, default=0.2, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):  # pragma: no cover
        return f"<Position(id={self.id}, symbol={self.symbol}, side={self.side}, qty={self.qty})>"
