"""Kill switch endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.kill_switch import (
    ExecuteKillSwitchRequest,
    ExecuteKillSwitchResponse,
    KillSwitchBannerResponse,
    OpenDialogResponse,
    CloseDialogResponse,
    DismissBannerResponse,
    ErrorResponse,
)
from app.services.kill_switch_service import KillSwitchService

router = APIRouter()


def get_kill_switch_service(db: Session = Depends(get_db)) -> KillSwitchService:
    return KillSwitchService(db)


@router.post("/execute", response_model=dict, tags=["kill-switch"])
def execute_kill_switch(
    request: ExecuteKillSwitchRequest,
    kill_switch_service: KillSwitchService = Depends(get_kill_switch_service),
    current_user=Depends(get_current_user),
):
    """Execute global kill switch."""
    return kill_switch_service.execute_kill_switch(request.square_off_positions)


@router.get("/banner", response_model=dict, tags=["kill-switch"])
def get_banner(
    kill_switch_service: KillSwitchService = Depends(get_kill_switch_service),
    current_user=Depends(get_current_user),
):
    """Get kill switch banner state."""
    return kill_switch_service.get_banner()


@router.post("/dialog/open", response_model=dict, tags=["kill-switch"])
def open_dialog(
    kill_switch_service: KillSwitchService = Depends(get_kill_switch_service),
    current_user=Depends(get_current_user),
):
    """Open kill switch dialog."""
    return kill_switch_service.open_dialog()


@router.post("/dialog/close", response_model=dict, tags=["kill-switch"])
def close_dialog(
    kill_switch_service: KillSwitchService = Depends(get_kill_switch_service),
    current_user=Depends(get_current_user),
):
    """Close kill switch dialog."""
    return kill_switch_service.close_dialog()


@router.post("/banner/dismiss", response_model=dict, tags=["kill-switch"])
def dismiss_banner(
    kill_switch_service: KillSwitchService = Depends(get_kill_switch_service),
    current_user=Depends(get_current_user),
):
    """Dismiss kill switch banner."""
    return kill_switch_service.dismiss_banner()
