"""Trading engine & market data schemas.

All response models use camelCase keys (alias_generator) to match the frontend
contract defined in Section 4 of backend-api-spec.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from pydantic.alias_generators import to_camel


class _CamelModel(BaseModel):
    """Base model that serialises to camelCase for all response payloads."""

    model_config = {
        "alias_generator": to_camel,
        "populate_by_name": True,
        "from_attributes": True,
    }


# ---------------------------------------------------------------------------
# Canonical data types
# ---------------------------------------------------------------------------

class StrategySchema(_CamelModel):
    id: str
    name: str
    description: Optional[str] = None
    instruments: List[str] = []
    timeframe: Optional[str] = None
    mode: str = "paper"           # paper | live
    status: str = "stopped"       # running | paused | stopped | error
    loss_limit_stopped: bool = False
    allocated_capital: float = 0.0
    today_pnl: float = 0.0
    trades_today: int = 0
    error_message: Optional[str] = None
    params: Optional[dict] = None


class PositionSchema(_CamelModel):
    id: str
    symbol: str
    strategy_id: str
    side: str                     # BUY | SELL
    qty: int
    avg_price: float
    ltp: float
    entry_time: datetime
    tick_size: float = 0.05
    volatility: float = 1.5
    margin_rate: float = 0.2


class OrderSchema(_CamelModel):
    id: str
    time: datetime
    strategy_id: str
    symbol: str
    side: str                     # BUY | SELL
    type: str                     # MARKET | LIMIT | SL
    qty: int
    price: float
    status: str                   # open | executed | rejected | cancelled
    reason: Optional[str] = None


class TradeSchema(_CamelModel):
    id: str
    strategy_id: str
    symbol: str
    side: str
    qty: int
    entry_time: datetime
    entry_price: float
    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    pnl: Optional[float] = None


class AccountSchema(_CamelModel):
    capital: float
    used_margin: float
    available_margin: float
    today_pnl: float
    mode: str                     # paper | live
    broker_connected: bool
    broker_name: Optional[str] = None
    market_open: bool


class RiskSettingsSchema(_CamelModel):
    daily_loss_limit: float
    max_capital_per_strategy: float
    max_open_positions: int
    max_order_qty: int


class LogEventSchema(_CamelModel):
    id: str
    time: datetime
    level: str                    # INFO | WARNING | ERROR
    strategy_id: Optional[str] = None
    message: str


class IntradayPointSchema(BaseModel):
    """Time-series point — no aliasing needed (keys already match spec)."""
    time: str
    pnl: float


# ---------------------------------------------------------------------------
# 4.1 GET /trading/snapshot
# ---------------------------------------------------------------------------

class TradingSnapshotResponse(_CamelModel):
    account: AccountSchema
    strategies: List[StrategySchema] = []
    positions: List[PositionSchema] = []
    orders: List[OrderSchema] = []
    trades: List[TradeSchema] = []
    risk_settings: RiskSettingsSchema
    logs: List[LogEventSchema] = []
    intraday_series: List[IntradayPointSchema] = []
    simulated_clock_iso: datetime


# ---------------------------------------------------------------------------
# 4.2 GET /trading/account
# ---------------------------------------------------------------------------

class AccountResponse(_CamelModel):
    ok: bool = True
    account: AccountSchema


# ---------------------------------------------------------------------------
# 4.3 POST /trading/tick
# ---------------------------------------------------------------------------

class TickPositionUpdate(_CamelModel):
    id: str
    ltp: float
    strategy_active: bool = True


class TickStrategyUpdate(_CamelModel):
    id: str
    status: str
    today_pnl: float


class TickAccountUpdate(_CamelModel):
    today_pnl: float
    used_margin: float
    available_margin: float
    mode: str


class TickResponse(_CamelModel):
    tick_counter: int
    simulated_clock_iso: datetime
    positions: List[TickPositionUpdate] = []
    strategies: List[TickStrategyUpdate] = []
    account: Optional[TickAccountUpdate] = None
    intraday_series: List[IntradayPointSchema] = []
    daily_loss_limit_breached: bool = False
    is_stale_data: bool = False
    stale_seconds: int = 0


# ---------------------------------------------------------------------------
# 4.4 POST /trading/broker/toggle
# ---------------------------------------------------------------------------

class ToggleBrokerResponse(_CamelModel):
    ok: bool
    broker_connected: bool
    message: str


# ---------------------------------------------------------------------------
# 4.5 POST /trading/feed/toggle-pause
# ---------------------------------------------------------------------------

class ToggleFeedResponse(_CamelModel):
    ok: bool
    feed_paused: bool
    message: str


# ---------------------------------------------------------------------------
# 4.6 POST /trading/simulate/loss-breach
# ---------------------------------------------------------------------------

class SimulateLossBreachResponse(_CamelModel):
    ok: bool
    already_breached: bool
    today_pnl: Optional[float] = None
    message: Optional[str] = None


# ---------------------------------------------------------------------------
# 4.7 POST /trading/reset-snapshot
# ---------------------------------------------------------------------------

class ResetSnapshotResponse(_CamelModel):
    ok: bool
    snapshot: TradingSnapshotResponse


# ---------------------------------------------------------------------------
# Strategy lifecycle request bodies
# ---------------------------------------------------------------------------

class SetModeRequest(BaseModel):
    next_mode: str                # paper | live


class UpdateCapitalRequest(BaseModel):
    next_capital: float


# ---------------------------------------------------------------------------
# Order placement
# ---------------------------------------------------------------------------

class SubmitOrderRequest(BaseModel):
    strategy_id: str
    symbol: str
    side: str                     # BUY | SELL
    type: str = "LIMIT"           # MARKET | LIMIT | SL
    qty: int = Field(gt=0)
    price: float = Field(gt=0)


# ---------------------------------------------------------------------------
# Error
# ---------------------------------------------------------------------------

class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
