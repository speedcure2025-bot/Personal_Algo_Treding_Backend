"""Order model."""

from sqlalchemy import Column, DateTime, Float, Integer, String, func
import uuid

from app.db.base import Base


class Order(Base):
    __tablename__ = "orders"

    id = Column(String, primary_key=True, default=lambda: f"ORD-{uuid.uuid4().hex[:4].upper()}")
    time = Column(DateTime(timezone=True), nullable=False)
    strategy_id = Column(String, index=True, nullable=False)
    symbol = Column(String, nullable=False, index=True)
    side = Column(String, nullable=False)  # BUY | SELL
    type = Column(String, nullable=False)  # MARKET | LIMIT | SL
    qty = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    status = Column(String, nullable=False, default="open")  # open | executed | rejected | cancelled
    reason = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):  # pragma: no cover
        return f"<Order(id={self.id}, symbol={self.symbol}, status={self.status})>"
