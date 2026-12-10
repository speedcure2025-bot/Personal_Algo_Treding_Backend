"""Simulation & tick engine endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.simulation import (
    TickResponse,
    MarkToMarketRequest,
    MarkToMarketResponse,
    AdvanceClockRequest,
    AdvanceClockResponse,
    ToggleBrokerResponse,
    ToggleFeedResponse,
    ResetSnapshotResponse,
    ErrorResponse,
)
from app.services.simulation_service import SimulationService

router = APIRouter()


def get_simulation_service(db: Session = Depends(get_db)) -> SimulationService:
    return SimulationService(db)


@router.post("/tick", response_model=dict, tags=["simulation"])
def tick(
    simulation_service: SimulationService = Depends(get_simulation_service),
    current_user=Depends(get_current_user),
):
    """Single 1-second market tick."""
    return simulation_service.tick()


@router.post("/positions/mark-to-market", response_model=dict, tags=["simulation"])
def mark_to_market(
    request: MarkToMarketRequest,
    simulation_service: SimulationService = Depends(get_simulation_service),
    current_user=Depends(get_current_user),
):
    """Compute mark-to-market for positions."""
    return simulation_service.mark_to_market(request.positions, request.strategies, request.tick_count)


@router.post("/clock/advance", response_model=dict, tags=["simulation"])
def advance_clock(
    request: AdvanceClockRequest,
    simulation_service: SimulationService = Depends(get_simulation_service),
    current_user=Depends(get_current_user),
):
    """Advance simulated clock."""
    return simulation_service.advance_clock(request.iso_string, request.seconds)


@router.post("/broker/toggle", response_model=dict, tags=["simulation"])
def toggle_broker(
    simulation_service: SimulationService = Depends(get_simulation_service),
    current_user=Depends(get_current_user),
):
    """Toggle broker connection."""
    return simulation_service.toggle_broker()


@router.post("/feed/toggle-pause", response_model=dict, tags=["simulation"])
def toggle_feed_pause(
    simulation_service: SimulationService = Depends(get_simulation_service),
    current_user=Depends(get_current_user),
):
    """Toggle market feed pause."""
    return simulation_service.toggle_feed_pause()


@router.post("/reset", response_model=dict, tags=["simulation"])
def reset_snapshot(
    simulation_service: SimulationService = Depends(get_simulation_service),
    current_user=Depends(get_current_user),
):
    """Reset simulation snapshot."""
    return simulation_service.reset_snapshot()
