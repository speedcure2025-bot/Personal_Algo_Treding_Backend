"""Simulation & tick engine endpoints — Section 12.

Endpoints 12.2 (mark-to-market) and 12.3 (clock/advance) have been removed per
the spec: they are pure client-side functions with no network call.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.services.simulation_service import SimulationService

router = APIRouter()


def get_simulation_service(db: Session = Depends(get_db)) -> SimulationService:
    return SimulationService(db)


# ---------------------------------------------------------------------------
# 12.1 POST /simulation/tick
# ---------------------------------------------------------------------------

@router.post("/tick", response_model=dict, tags=["simulation"])
def tick(
    simulation_service: SimulationService = Depends(get_simulation_service),
    current_user=Depends(get_current_user),
):
    """Single 1-second market tick."""
    return simulation_service.tick()


# ---------------------------------------------------------------------------
# 12.4 POST /simulation/broker/toggle
# ---------------------------------------------------------------------------

@router.post("/broker/toggle", response_model=dict, tags=["simulation"])
def toggle_broker(
    simulation_service: SimulationService = Depends(get_simulation_service),
    current_user=Depends(get_current_user),
):
    """Toggle broker connection (canonical path; /trading/broker/toggle aliases here)."""
    return simulation_service.toggle_broker()


# ---------------------------------------------------------------------------
# 12.5 POST /simulation/feed/toggle-pause
# ---------------------------------------------------------------------------

@router.post("/feed/toggle-pause", response_model=dict, tags=["simulation"])
def toggle_feed_pause(
    simulation_service: SimulationService = Depends(get_simulation_service),
    current_user=Depends(get_current_user),
):
    """Toggle market feed pause (canonical path; /trading/feed/toggle-pause aliases here)."""
    return simulation_service.toggle_feed_pause()


# ---------------------------------------------------------------------------
# 12.6 POST /simulation/reset
# ---------------------------------------------------------------------------

@router.post("/reset", response_model=dict, tags=["simulation"])
def reset_snapshot(
    simulation_service: SimulationService = Depends(get_simulation_service),
    current_user=Depends(get_current_user),
):
    """Reset simulation to initial seed state (demo/development only)."""
    return simulation_service.reset_snapshot()
