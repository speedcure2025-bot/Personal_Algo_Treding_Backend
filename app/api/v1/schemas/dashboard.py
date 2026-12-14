"""Dashboard & market overview schemas."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel

from app.api.v1.schemas.trading import (
    AccountSchema as Account,
    IntradayPointSchema as IntradayPoint,
    StrategySchema as StrategyBase,
    PositionSchema as PositionBase,
    LogEventSchema as LogEvent,
)


class DashboardSummary(BaseModel):
    account: Account
    positions_count: int
    strategies_count: int
    running_strategies_count: int
    simulated_clock_iso: datetime


class IntradayPnLResponse(BaseModel):
    intraday_series: List[IntradayPoint] = []
    today_pnl: float
    simulated_clock_iso: datetime


class StrategiesListResponse(BaseModel):
    strategies: List[StrategyBase] = []


class RiskSummaryResponse(BaseModel):
    today_pnl: float
    account_capital: float
    positions_count: int
    strategies_count: int
    risk_settings: dict
    daily_loss_limit_breached: bool
    daily_loss_pct: float
    open_pos_pct: float
    total_allocated_pct: float
    max_strat_cap_pct: float


class PositionsListResponse(BaseModel):
    positions: List[PositionBase] = []


class LatestAlertsResponse(BaseModel):
    logs: List[LogEvent] = []


class ModeBadgeResponse(BaseModel):
    mode: str  # paper | live


class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
