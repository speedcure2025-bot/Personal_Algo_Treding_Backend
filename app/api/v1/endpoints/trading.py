"""Trading engine & market data endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.trading import (
    StartStrategyRequest,
    StartStrategyResponse,
    PauseStrategyRequest,
    StopStrategyRequest,
    AcknowledgeErrorRequest,
    SetModeRequest,
    UpdateCapitalRequest,
    UpdateCapitalResponse,
    SubmitOrderRequest,
    SubmitOrderResponse,
    SquareOffRequest,
    SquareOffResponse,
    CancelOrderRequest,
    CancelOrderResponse,
    ToggleBrokerResponse,
    ToggleFeedResponse,
    SimulateLossBreachResponse,
    ResetSnapshotResponse,
    TickResponse,
    TradingSnapshot,
    ErrorResponse,
)
from app.services.trading_service import TradingService

router = APIRouter()


def get_trading_service(db: Session = Depends(get_db)) -> TradingService:
    return TradingService(db)


@router.get("/snapshot", response_model=dict, tags=["trading"])
def get_snapshot(trading_service: TradingService = Depends(get_trading_service), current_user=Depends(get_current_user)):
    """Get initial trading snapshot."""
    return trading_service.get_initial_snapshot()


@router.post("/tick", response_model=dict, tags=["trading"])
def tick_simulation(trading_service: TradingService = Depends(get_trading_service), current_user=Depends(get_current_user)):
    """Single 1-second simulation tick."""
    return trading_service.tick_simulation()


@router.post("/broker/toggle", response_model=dict, tags=["trading"])
def toggle_broker_connection(trading_service: TradingService = Depends(get_trading_service), current_user=Depends(get_current_user)):
    """Toggle broker connection."""
    return trading_service.toggle_broker_connection()


@router.post("/feed/toggle-pause", response_model=dict, tags=["trading"])
def toggle_feed_pause(trading_service: TradingService = Depends(get_trading_service), current_user=Depends(get_current_user)):
    """Toggle market feed pause."""
    return trading_service.toggle_feed_pause()


@router.post("/simulate/loss-breach", response_model=dict, tags=["trading"])
def simulate_daily_loss_breach(trading_service: TradingService = Depends(get_trading_service), current_user=Depends(get_current_user)):
    """Simulate daily loss breach (demo only)."""
    return trading_service.simulate_daily_loss_breach()


@router.post("/reset-snapshot", response_model=dict, tags=["trading"])
def reset_simulation_snapshot(trading_service: TradingService = Depends(get_trading_service), current_user=Depends(get_current_user)):
    """Reset simulation snapshot."""
    return trading_service.reset_simulation_snapshot()


@router.post("/strategies/{strategy_id}/start", response_model=dict, tags=["trading"])
def start_strategy(
    strategy_id: str,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Start strategy."""
    return trading_service.start_strategy(strategy_id)


@router.post("/strategies/{strategy_id}/pause", response_model=dict, tags=["trading"])
def pause_strategy(
    strategy_id: str,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Pause strategy."""
    return trading_service.pause_strategy(strategy_id)


@router.post("/strategies/{strategy_id}/stop", response_model=dict, tags=["trading"])
def stop_strategy(
    strategy_id: str,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Stop strategy."""
    return trading_service.stop_strategy(strategy_id)


@router.post("/strategies/{strategy_id}/acknowledge-error", response_model=dict, tags=["trading"])
def acknowledge_strategy_error(
    strategy_id: str,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Acknowledge strategy error."""
    return trading_service.acknowledge_strategy_error(strategy_id)


@router.post("/strategies/{strategy_id}/mode", response_model=dict, tags=["trading"])
def set_strategy_mode(
    strategy_id: str,
    request: SetModeRequest,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Set strategy trading mode."""
    return trading_service.set_strategy_mode(strategy_id, request.next_mode)


@router.post("/strategies/{strategy_id}/capital", response_model=dict, tags=["trading"])
def update_strategy_capital(
    strategy_id: str,
    request: UpdateCapitalRequest,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Update strategy capital."""
    return trading_service.update_strategy_capital(strategy_id, request.next_capital)


@router.post("/positions/{position_id}/square-off", response_model=dict, tags=["trading"])
def square_off_position(
    position_id: str,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Square off position."""
    return trading_service.square_off_position(position_id)


@router.post("/orders/{order_id}/cancel", response_model=dict, tags=["trading"])
def cancel_open_order(
    order_id: str,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Cancel open order."""
    return trading_service.cancel_open_order(order_id)


@router.post("/orders", response_model=dict, tags=["trading"])
def submit_simulated_order(
    request: SubmitOrderRequest,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Submit simulated order."""
    return trading_service.submit_simulated_order(request.model_dump())


@router.post("/risk/settings", response_model=dict, tags=["trading"])
def save_risk_settings(
    settings: dict,
    trading_service: TradingService = Depends(get_trading_service),
    current_user=Depends(get_current_user),
):
    """Save risk settings."""
    return trading_service.save_risk_settings(settings)
