"""Schemas for Section 5 — Strategies."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel


# ---------------------------------------------------------------------------
# Shared strategy shape
# ---------------------------------------------------------------------------

class StrategyOut(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    instruments: List[str] = []
    timeframe: Optional[str] = None
    mode: str
    status: str
    lossLimitStopped: bool = False
    allocatedCapital: float = 0.0
    todayPnl: float = 0.0
    tradesToday: int = 0
    errorMessage: Optional[str] = None
    params: Optional[Dict[str, Any]] = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# 5.1 GET /strategies
# ---------------------------------------------------------------------------

class StrategyListResponse(BaseModel):
    ok: bool = True
    strategies: List[StrategyOut]
    count: int


# ---------------------------------------------------------------------------
# 5.2 GET /strategies/:strategyId
# ---------------------------------------------------------------------------

class StrategyDetailResponse(BaseModel):
    ok: bool = True
    strategy: StrategyOut


# ---------------------------------------------------------------------------
# 5.3 POST /strategies/:strategyId/start
# ---------------------------------------------------------------------------

class StartStrategyResponse(BaseModel):
    ok: bool
    strategyId: Optional[str] = None
    status: Optional[str] = None
    mode: Optional[str] = None
    message: Optional[str] = None
    allowed: Optional[bool] = None
    reason: Optional[str] = None


# ---------------------------------------------------------------------------
# 5.4 POST /strategies/:strategyId/pause
# ---------------------------------------------------------------------------

class PauseStrategyResponse(BaseModel):
    ok: bool
    strategyId: Optional[str] = None
    status: Optional[str] = None
    message: Optional[str] = None


# ---------------------------------------------------------------------------
# 5.5 POST /strategies/:strategyId/stop
# ---------------------------------------------------------------------------

class StopStrategyResponse(BaseModel):
    ok: bool
    strategyId: Optional[str] = None
    status: Optional[str] = None
    message: Optional[str] = None


# ---------------------------------------------------------------------------
# 5.6 POST /strategies/:strategyId/acknowledge-error
# ---------------------------------------------------------------------------

class AcknowledgeErrorResponse(BaseModel):
    ok: bool
    strategyId: Optional[str] = None
    status: Optional[str] = None
    errorMessage: Optional[str] = None
    message: Optional[str] = None


# ---------------------------------------------------------------------------
# 5.7 POST /strategies/:strategyId/mode
# ---------------------------------------------------------------------------

class SetModeRequest(BaseModel):
    nextMode: str  # paper | live


class SetModeResponse(BaseModel):
    ok: bool
    strategyId: Optional[str] = None
    mode: Optional[str] = None
    accountMode: Optional[str] = None
    message: Optional[str] = None


# ---------------------------------------------------------------------------
# 5.8 POST /strategies/:strategyId/capital
# ---------------------------------------------------------------------------

class UpdateCapitalRequest(BaseModel):
    nextCapital: float


class UpdateCapitalResponse(BaseModel):
    ok: bool
    strategyId: Optional[str] = None
    allocatedCapital: Optional[float] = None
    message: Optional[str] = None
    error: Optional[str] = None
