"""Account base model."""

from sqlalchemy import Boolean, Column, DateTime, Float, String, func

from app.db.base import Base


class AccountBase(Base):
    __tablename__ = "account_base"

    id = Column(String, primary_key=True, default="ACCT-0001")
    capital = Column(Float, default=2500000.0, nullable=False)
    used_margin = Column(Float, default=0.0, nullable=False)
    available_margin = Column(Float, default=2500000.0, nullable=False)
    today_pnl = Column(Float, default=0.0, nullable=False)
    mode = Column(String, nullable=False, default="paper")  # paper | live
    broker_connected = Column(Boolean, default=True, nullable=False)
    broker_name = Column(String, nullable=True, default="Kite Connect OMS")
    market_open = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):  # pragma: no cover
        return f"<AccountBase(id={self.id}, mode={self.mode}, today_pnl={self.today_pnl})>"
