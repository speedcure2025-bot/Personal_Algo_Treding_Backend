"""Risk management schemas."""

from typing import List, Optional
from pydantic import BaseModel, Field

from app.api.v1.schemas.trading import RiskSettingsSchema as RiskSettings


class RiskSettingsRequest(BaseModel):
    daily_loss_limit: float = Field(gt=0)
    max_capital_per_strategy: float = Field(gt=0)
    max_open_positions: int = Field(ge=1, le=100)
    max_order_qty: int = Field(ge=1)


class RiskSettingsResponse(BaseModel):
    ok: bool
    errors: dict = {}
    message: Optional[str] = None
    warning: Optional[str] = None


class DailyLossLimitCheck(BaseModel):
    today_pnl: float
    risk_settings: RiskSettings


class DailyLossLimitResult(BaseModel):
    breached: bool


class MaxOpenPositionsCheck(BaseModel):
    open_positions_count: int
    risk_settings: RiskSettings


class MaxOpenPositionsResult(BaseModel):
    reached: bool


class OrderValidationRequest(BaseModel):
    order_draft: dict  # { qty: int }
    risk_settings: RiskSettings


class OrderValidationResult(BaseModel):
    valid: bool
    reason: Optional[str] = None


class StrategyCapitalValidationRequest(BaseModel):
    allocated_capital: float
    risk_settings: RiskSettings
    strategies: List[dict] = []
    strategy_id: Optional[str] = None
    account_capital: float


class StrategyCapitalValidationResult(BaseModel):
    valid: bool
    error: Optional[str] = None


class CanStartStrategyRequest(BaseModel):
    strategy: dict
    broker_connected: bool
    daily_loss_breached: bool


class CanStartStrategyResult(BaseModel):
    allowed: bool
    reason: Optional[str] = None


class RiskUsageMetricsRequest(BaseModel):
    today_pnl: float
    positions: List[dict] = []
    strategies: List[dict] = []
    account_capital: float
    risk_settings: RiskSettings


class RiskUsageMetricsResponse(BaseModel):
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


class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
    errors: Optional[dict] = None
