"""Dashboard & market overview schemas — Section 9.

All response models use camelCase keys via alias_generator to match the
frontend contract defined in Section 9 of backend-api-spec.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel
from pydantic.alias_generators import to_camel

from app.api.v1.schemas.trading import (
    AccountSchema,
    IntradayPointSchema,
    PositionSchema,
    LogEventSchema,
)


class _CamelModel(BaseModel):
    model_config = {
        "alias_generator": to_camel,
        "populate_by_name": True,
        "from_attributes": True,
    }


# ---------------------------------------------------------------------------
# 9.1 GET /dashboard/summary
# ---------------------------------------------------------------------------

class DashboardSummaryResponse(_CamelModel):
    account: AccountSchema
    positions_count: int
    strategies_count: int
    running_strategies_count: int
    simulated_clock_iso: datetime


# ---------------------------------------------------------------------------
# 9.2 GET /dashboard/intraday-pnl
# ---------------------------------------------------------------------------

class IntradayPnLResponse(_CamelModel):
    intraday_series: List[IntradayPointSchema] = []
    today_pnl: float
    simulated_clock_iso: datetime


# ---------------------------------------------------------------------------
# 9.3 GET /dashboard/strategies
# ---------------------------------------------------------------------------

class DashboardStrategyItem(_CamelModel):
    id: str
    name: str
    status: str
    today_pnl: float
    mode: str


class StrategiesListResponse(_CamelModel):
    strategies: List[DashboardStrategyItem] = []


# ---------------------------------------------------------------------------
# 9.4 GET /dashboard/risk-summary
# ---------------------------------------------------------------------------

class RiskSettingsItem(_CamelModel):
    daily_loss_limit: float
    max_capital_per_strategy: float
    max_open_positions: int
    max_order_qty: int


class RiskSummaryResponse(_CamelModel):
    today_pnl: float
    account_capital: float
    positions_count: int
    strategies_count: int
    risk_settings: RiskSettingsItem
    daily_loss_limit_breached: bool
    daily_loss_pct: float
    open_pos_pct: float
    total_allocated_pct: float
    max_strat_cap_pct: float


# ---------------------------------------------------------------------------
# 9.5 GET /dashboard/positions
# ---------------------------------------------------------------------------

class PositionsListResponse(_CamelModel):
    positions: List[PositionSchema] = []
    count: int


# ---------------------------------------------------------------------------
# 9.6 GET /dashboard/latest-alerts
# ---------------------------------------------------------------------------

class LatestAlertsResponse(_CamelModel):
    logs: List[LogEventSchema] = []


# ---------------------------------------------------------------------------
# 9.7 GET /dashboard/feed-health
# ---------------------------------------------------------------------------

class FeedHealthResponse(_CamelModel):
    broker_connected: bool
    market_open: bool
    feed_paused: bool
    is_stale_data: bool
    stale_seconds: int
    last_tick_at: Optional[datetime] = None


# ---------------------------------------------------------------------------
# Error
# ---------------------------------------------------------------------------

class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
