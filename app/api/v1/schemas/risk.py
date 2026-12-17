"""Risk management schemas."""

from typing import List, Optional
from pydantic import BaseModel, Field
from pydantic.alias_generators import to_camel

from app.api.v1.schemas.trading import RiskSettingsSchema as RiskSettings


class _CamelModel(BaseModel):
    """Accepts both camelCase (from frontend) and snake_case field names."""
    model_config = {
        "alias_generator": to_camel,
        "populate_by_name": True,
        "from_attributes": True,
    }


# ---------------------------------------------------------------------------
# 7.1 / 7.2 — Settings
# ---------------------------------------------------------------------------

class RiskSettingsRequest(_CamelModel):
    daily_loss_limit: float = Field(gt=0)
    max_capital_per_strategy: float = Field(gt=0)
    max_open_positions: int = Field(ge=1, le=100)
    max_order_qty: int = Field(ge=1)


class RiskSettingsData(_CamelModel):
    daily_loss_limit: float
    max_capital_per_strategy: float
    max_open_positions: int
    max_order_qty: int


class RiskSettingsGetResponse(_CamelModel):
    ok: bool
    risk_settings: RiskSettingsData


class RiskSettingsResponse(_CamelModel):
    ok: bool
    errors: dict = {}
    message: Optional[str] = None
    warning: Optional[str] = None


# ---------------------------------------------------------------------------
# 7.3 — Daily loss limit
# ---------------------------------------------------------------------------

class DailyLossLimitCheck(_CamelModel):
    today_pnl: float
    risk_settings: RiskSettings


class DailyLossLimitResult(_CamelModel):
    breached: bool


# ---------------------------------------------------------------------------
# 7.4 — Max open positions
# ---------------------------------------------------------------------------

class MaxOpenPositionsCheck(_CamelModel):
    open_positions_count: int
    risk_settings: RiskSettings


class MaxOpenPositionsResult(_CamelModel):
    reached: bool


# ---------------------------------------------------------------------------
# 7.5 — Order validation
# ---------------------------------------------------------------------------

class OrderValidationRequest(_CamelModel):
    order_draft: dict  # { qty: int }
    risk_settings: RiskSettings


class OrderValidationResult(_CamelModel):
    valid: bool
    reason: Optional[str] = None


# ---------------------------------------------------------------------------
# 7.6 — Strategy capital validation
# ---------------------------------------------------------------------------

class StrategyCapitalValidationRequest(_CamelModel):
    allocated_capital: float
    risk_settings: RiskSettings
    strategies: List[dict] = []
    strategy_id: Optional[str] = None
    account_capital: float


class StrategyCapitalValidationResult(_CamelModel):
    valid: bool
    error: Optional[str] = None


# ---------------------------------------------------------------------------
# 7.7 — Can start strategy
# ---------------------------------------------------------------------------

class CanStartStrategyRequest(_CamelModel):
    strategy: dict
    broker_connected: bool
    daily_loss_breached: bool


class CanStartStrategyResult(_CamelModel):
    allowed: bool
    reason: Optional[str] = None


# ---------------------------------------------------------------------------
# 7.8 — Risk metrics
# ---------------------------------------------------------------------------

class RiskUsageMetricsRequest(_CamelModel):
    today_pnl: float
    positions: List[dict] = []
    strategies: List[dict] = []
    account_capital: float
    risk_settings: RiskSettings


class RiskUsageMetricsResponse(_CamelModel):
    loss_amount: float
    daily_loss_limit: float
    daily_loss_pct: float
    daily_loss_breached: bool
    open_pos_count: int
    max_pos: int
    open_pos_pct: float
    max_positions_reached: bool
    total_allocated: float
    account_capital: float
    unallocated_capital: float
    total_allocated_pct: float
    total_allocation_exceeded: bool
    total_allocation_at_limit: bool
    highest_strategy_capital: float
    max_cap_per_strategy: float
    max_strat_cap_pct: float


# ---------------------------------------------------------------------------
# Error
# ---------------------------------------------------------------------------

class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
    errors: Optional[dict] = None
