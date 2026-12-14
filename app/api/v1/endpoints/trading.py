"""Trading engine & market data endpoints — Section 4."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.trading import (
    TradingSnapshotResponse,
    AccountResponse,
    TickResponse,
    ToggleBrokerResponse,
    ToggleFeedResponse,
    SimulateLossBreachResponse,
    ResetSnapshotResponse,
    SetModeRequest,
    UpdateCapitalRequest,
    SubmitOrderRequest,
)
from app.services.trading_service import TradingService

router = APIRouter()


def get_trading_service(db: Session = Depends(get_db)) -> TradingService:
    return TradingService(db)


# ---------------------------------------------------------------------------
# 4.1 GET /trading/snapshot
# ---------------------------------------------------------------------------

@router.get("/snapshot", response_model=TradingSnapshotResponse, tags=["trading"])
def get_snapshot(
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Return the full initial trading snapshot (called once on app load)."""
    return trading_service.get_initial_snapshot()


# ---------------------------------------------------------------------------
# 4.2 GET /trading/account
# ---------------------------------------------------------------------------

@router.get("/account", response_model=AccountResponse, tags=["trading"])
def get_account(
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Lightweight account-state refresh without a full snapshot reload."""
    return trading_service.get_account()


# ---------------------------------------------------------------------------
# 4.3 POST /trading/tick
# ---------------------------------------------------------------------------

@router.post("/tick", response_model=TickResponse, tags=["trading"])
def tick_simulation(
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Single 1-second simulation tick (Phase 1 only)."""
    return trading_service.tick_simulation()


# ---------------------------------------------------------------------------
# 4.4 POST /trading/broker/toggle  (alias for /simulation/broker/toggle)
# ---------------------------------------------------------------------------

@router.post("/broker/toggle", response_model=ToggleBrokerResponse, tags=["trading"])
def toggle_broker_connection(
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Toggle broker connection. Canonical: POST /simulation/broker/toggle."""
    return trading_service.toggle_broker_connection()


# ---------------------------------------------------------------------------
# 4.5 POST /trading/feed/toggle-pause  (alias for /simulation/feed/toggle-pause)
# ---------------------------------------------------------------------------

@router.post("/feed/toggle-pause", response_model=ToggleFeedResponse, tags=["trading"])
def toggle_feed_pause(
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Toggle market feed pause. Canonical: POST /simulation/feed/toggle-pause."""
    return trading_service.toggle_feed_pause()


# ---------------------------------------------------------------------------
# 4.6 POST /trading/simulate/loss-breach
# ---------------------------------------------------------------------------

@router.post("/simulate/loss-breach", response_model=SimulateLossBreachResponse, tags=["trading"])
def simulate_daily_loss_breach(
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Inject a daily loss breach (demo/development only)."""
    result = trading_service.simulate_daily_loss_breach()
    if not result["ok"] and result.get("already_breached"):
        raise HTTPException(status_code=409, detail=result)
    return result


# ---------------------------------------------------------------------------
# 4.7 POST /trading/reset-snapshot
# ---------------------------------------------------------------------------

@router.post("/reset-snapshot", response_model=ResetSnapshotResponse, tags=["trading"])
def reset_simulation_snapshot(
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Reset simulation state to initial seed (demo/development only)."""
    return trading_service.reset_simulation_snapshot()


# ---------------------------------------------------------------------------
# Strategy lifecycle  (paths kept under /trading per the router prefix)
# ---------------------------------------------------------------------------

@router.post("/strategies/{strategy_id}/start", tags=["trading"])
def start_strategy(
    strategy_id: str,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    return trading_service.start_strategy(strategy_id)


@router.post("/strategies/{strategy_id}/pause", tags=["trading"])
def pause_strategy(
    strategy_id: str,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    return trading_service.pause_strategy(strategy_id)


@router.post("/strategies/{strategy_id}/stop", tags=["trading"])
def stop_strategy(
    strategy_id: str,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    return trading_service.stop_strategy(strategy_id)


@router.post("/strategies/{strategy_id}/acknowledge-error", tags=["trading"])
def acknowledge_strategy_error(
    strategy_id: str,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    return trading_service.acknowledge_strategy_error(strategy_id)


@router.post("/strategies/{strategy_id}/mode", tags=["trading"])
def set_strategy_mode(
    strategy_id: str,
    request: SetModeRequest,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    return trading_service.set_strategy_mode(strategy_id, request.next_mode)


@router.post("/strategies/{strategy_id}/capital", tags=["trading"])
def update_strategy_capital(
    strategy_id: str,
    request: UpdateCapitalRequest,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    return trading_service.update_strategy_capital(strategy_id, request.next_capital)


# ---------------------------------------------------------------------------
# Position & order actions
# ---------------------------------------------------------------------------

@router.post("/positions/{position_id}/square-off", tags=["trading"])
def square_off_position(
    position_id: str,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    return trading_service.square_off_position(position_id)


@router.post("/orders/{order_id}/cancel", tags=["trading"])
def cancel_open_order(
    order_id: str,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    return trading_service.cancel_open_order(order_id)


@router.post("/orders", tags=["trading"])
def submit_simulated_order(
    request: SubmitOrderRequest,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    return trading_service.submit_simulated_order(request.model_dump())


# ---------------------------------------------------------------------------
# Risk settings (kept here for backwards compat — canonical is /risk/settings)
# ---------------------------------------------------------------------------

@router.post("/risk/settings", tags=["trading"])
def save_risk_settings(
    settings: dict,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    return trading_service.save_risk_settings(settings)
