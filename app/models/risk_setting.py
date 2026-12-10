"""Risk settings model."""

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, func

from app.db.base import Base


class RiskSetting(Base):
    __tablename__ = "risk_settings"

    id = Column(Integer, primary_key=True, index=True)
    daily_loss_limit = Column(Float, default=35000.0, nullable=False)
    max_capital_per_strategy = Column(Float, default=600000.0, nullable=False)
    max_open_positions = Column(Integer, default=6, nullable=False)
    max_order_qty = Column(Integer, default=500, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):  # pragma: no cover
        return f"<RiskSetting(id={self.id}, daily_loss_limit={self.daily_loss_limit})>"
