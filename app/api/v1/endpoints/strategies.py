"""Strategy lifecycle endpoints — Section 5."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.strategies import (
    AcknowledgeErrorResponse,
    PauseStrategyResponse,
    SetModeRequest,
    SetModeResponse,
    StartStrategyResponse,
    StopStrategyResponse,
    StrategyDetailResponse,
    StrategyListResponse,
    UpdateCapitalRequest,
    UpdateCapitalResponse,
)
from app.services.strategies_service import StrategiesService

router = APIRouter()


def get_strategies_service(db: Session = Depends(get_db)) -> StrategiesService:
    return StrategiesService(db)


# ---------------------------------------------------------------------------
# 5.1 GET /strategies
# ---------------------------------------------------------------------------

@router.get("", response_model=StrategyListResponse, tags=["strategies"])
def list_strategies(
    status: Optional[str] = None,
    mode: Optional[str] = None,
    service: StrategiesService = Depends(get_strategies_service),
    current_user=Depends(get_current_user),
):
    """List all strategies with optional status/mode filters."""
    return service.list_strategies(status=status, mode=mode)


# ---------------------------------------------------------------------------
# 5.2 GET /strategies/:strategyId
# ---------------------------------------------------------------------------

@router.get("/{strategy_id}", response_model=StrategyDetailResponse, tags=["strategies"])
def get_strategy(
    strategy_id: str,
    service: StrategiesService = Depends(get_strategies_service),
    current_user=Depends(get_current_user),
):
    """Get full detail for a single strategy."""
    result = service.get_strategy(strategy_id)
    if not result["ok"]:
        raise HTTPException(status_code=404, detail=result)
    return result


# ---------------------------------------------------------------------------
# 5.3 POST /strategies/:strategyId/start
# ---------------------------------------------------------------------------

@router.post("/{strategy_id}/start", response_model=StartStrategyResponse, tags=["strategies"])
def start_strategy(
    strategy_id: str,
    service: StrategiesService = Depends(get_strategies_service),
    current_user=Depends(get_current_user),
):
    """Start a strategy (enforces broker, loss-limit, and error-state pre-checks)."""
    result = service.start_strategy(strategy_id)
    if not result["ok"]:
        raise HTTPException(status_code=400, detail=result)
    return result


# ---------------------------------------------------------------------------
# 5.4 POST /strategies/:strategyId/pause
# ---------------------------------------------------------------------------

@router.post("/{strategy_id}/pause", response_model=PauseStrategyResponse, tags=["strategies"])
def pause_strategy(
    strategy_id: str,
    service: StrategiesService = Depends(get_strategies_service),
    current_user=Depends(get_current_user),
):
    """Pause new signal entries for a running strategy (no-op if not running)."""
    return service.pause_strategy(strategy_id)


# ---------------------------------------------------------------------------
# 5.5 POST /strategies/:strategyId/stop
# ---------------------------------------------------------------------------

@router.post("/{strategy_id}/stop", response_model=StopStrategyResponse, tags=["strategies"])
def stop_strategy(
    strategy_id: str,
    service: StrategiesService = Depends(get_strategies_service),
    current_user=Depends(get_current_user),
):
    """Stop a strategy (no-op if not found)."""
    return service.stop_strategy(strategy_id)


# ---------------------------------------------------------------------------
# 5.6 POST /strategies/:strategyId/acknowledge-error
# ---------------------------------------------------------------------------

@router.post(
    "/{strategy_id}/acknowledge-error",
    response_model=AcknowledgeErrorResponse,
    tags=["strategies"],
)
def acknowledge_strategy_error(
    strategy_id: str,
    service: StrategiesService = Depends(get_strategies_service),
    current_user=Depends(get_current_user),
):
    """Clear an error state and set the strategy to stopped (no-op if not in error)."""
    return service.acknowledge_strategy_error(strategy_id)


# ---------------------------------------------------------------------------
# 5.7 POST /strategies/:strategyId/mode
# ---------------------------------------------------------------------------

@router.post("/{strategy_id}/mode", response_model=SetModeResponse, tags=["strategies"])
def set_strategy_mode(
    strategy_id: str,
    request: SetModeRequest,
    service: StrategiesService = Depends(get_strategies_service),
    current_user=Depends(get_current_user),
):
    """Switch strategy between paper and live execution mode."""
    return service.set_strategy_mode(strategy_id, request.nextMode)


# ---------------------------------------------------------------------------
# 5.8 POST /strategies/:strategyId/capital
# ---------------------------------------------------------------------------

@router.post(
    "/{strategy_id}/capital",
    response_model=UpdateCapitalResponse,
    tags=["strategies"],
)
def update_strategy_capital(
    strategy_id: str,
    request: UpdateCapitalRequest,
    service: StrategiesService = Depends(get_strategies_service),
    current_user=Depends(get_current_user),
):
    """Update the allocated capital for a strategy (validates against risk limits)."""
    result = service.update_strategy_capital(strategy_id, request.nextCapital)
    if not result["ok"]:
        raise HTTPException(status_code=400, detail=result)
    return result
