"""Trading engine & market data schemas."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class StrategyBase(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    instruments: List[str] = []
    timeframe: Optional[str] = None
    mode: str = "paper"  # paper | live
    status: str = "stopped"  # running | paused | stopped | error
    loss_limit_stopped: bool = False
    allocated_capital: float = 0.0
    today_pnl: float = 0.0
    trades_today: int = 0
    error_message: Optional[str] = None
    params: Optional[dict] = None

    class Config:
        from_attributes = True


class PositionBase(BaseModel):
    id: str
    symbol: str
    strategy_id: str
    side: str  # BUY | SELL
    qty: int
    avg_price: float
    ltp: float
    entry_time: datetime
    tick_size: float = 0.05
    volatility: float = 1.5
    margin_rate: float = 0.2

    class Config:
        from_attributes = True


class OrderBase(BaseModel):
    id: str
    time: datetime
    strategy_id: str
    symbol: str
    side: str  # BUY | SELL
    type: str  # MARKET | LIMIT | SL
    qty: int
    price: float
    status: str  # open | executed | rejected | cancelled
    reason: Optional[str] = None

    class Config:
        from_attributes = True


class TradeBase(BaseModel):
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

    class Config:
        from_attributes = True


class Account(BaseModel):
    capital: float
    used_margin: float
    available_margin: float
    today_pnl: float
    mode: str  # paper | live
    broker_connected: bool
    broker_name: Optional[str] = None
    market_open: bool

    class Config:
        from_attributes = True


class RiskSettings(BaseModel):
    daily_loss_limit: float
    max_capital_per_strategy: float
    max_open_positions: int
    max_order_qty: int

    class Config:
        from_attributes = True


class LogEvent(BaseModel):
    id: str
    time: datetime
    level: str  # INFO | WARNING | ERROR
    strategy_id: Optional[str] = None
    message: str

    class Config:
        from_attributes = True


class IntradayPoint(BaseModel):
    time: str
    pnl: float


# --- Snapshot ---

class TradingSnapshot(BaseModel):
    account: Account
    strategies: List[StrategyBase] = []
    positions: List[PositionBase] = []
    orders: List[OrderBase] = []
    trades: List[TradeBase] = []
    risk_settings: RiskSettings
    logs: List[LogEvent] = []
    intraday_series: List[IntradayPoint] = []
    simulated_clock_iso: datetime


# --- Strategy lifecycle ---

class StartStrategyRequest(BaseModel):
    strategy_id: str


class StartStrategyResponse(BaseModel):
    ok: bool
    strategy_id: str
    status: str
    mode: str
    message: Optional[str] = None


class PauseStrategyRequest(BaseModel):
    strategy_id: str


class StopStrategyRequest(BaseModel):
    strategy_id: str


class AcknowledgeErrorRequest(BaseModel):
    strategy_id: str


class SetModeRequest(BaseModel):
    strategy_id: str
    next_mode: str  # paper | live


class UpdateCapitalRequest(BaseModel):
    strategy_id: str
    next_capital: float


class UpdateCapitalResponse(BaseModel):
    ok: bool
    strategy_id: str
    allocated_capital: float
    message: Optional[str] = None


# --- Order placement ---

class SubmitOrderRequest(BaseModel):
    strategy_id: str
    symbol: str
    side: str  # BUY | SELL
    type: str = "LIMIT"  # MARKET | LIMIT | SL
    qty: int = Field(gt=0)
    price: float = Field(gt=0)


class SubmitOrderResponse(BaseModel):
    ok: bool
    order_id: Optional[str] = None
    status: Optional[str] = None
    position_id: Optional[str] = None
    reason: Optional[str] = None
    message: Optional[str] = None


# --- Square off ---

class SquareOffRequest(BaseModel):
    position_id: str


class SquareOffResponse(BaseModel):
    ok: bool
    position_id: str
    symbol: str
    side: str
    qty: int
    exit_price: float
    realized_pnl: float
    closing_order_id: Optional[str] = None
    trade_id: Optional[str] = None
    message: Optional[str] = None


# --- Cancel order ---

class CancelOrderRequest(BaseModel):
    order_id: str


class CancelOrderResponse(BaseModel):
    ok: bool
    order_id: str
    status: str
    symbol: str
    message: Optional[str] = None


# --- Simulation ---

class ToggleBrokerResponse(BaseModel):
    ok: bool
    broker_connected: bool
    message: str


class ToggleFeedResponse(BaseModel):
    ok: bool
    feed_paused: bool
    message: str


class SimulateLossBreachResponse(BaseModel):
    ok: bool
    already_breached: bool
    trade_id: Optional[str] = None
    today_pnl: Optional[float] = None


class ResetSnapshotResponse(BaseModel):
    ok: bool
    snapshot: TradingSnapshot


# --- Tick ---

class TickResponse(BaseModel):
    tick_counter: int
    simulated_clock_iso: datetime
    positions: List[PositionBase] = []
    strategies: List[StrategyBase] = []
    account: Optional[Account] = None
    intraday_series: List[IntradayPoint] = []
    daily_loss_limit_breached: bool = False
    is_stale_data: bool = False
    stale_seconds: int = 0


class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
