"""Kill switch endpoints — Section 11.

Only POST /kill-switch/execute is a backend endpoint.
Banner and dialog state (11.2–11.5) is managed entirely client-side by the
Zustand store and has no backend implementation per spec.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.kill_switch import ExecuteKillSwitchRequest
from app.services.kill_switch_service import KillSwitchService

router = APIRouter()


def get_kill_switch_service(db: Session = Depends(get_db)) -> KillSwitchService:
    return KillSwitchService(db)


# ---------------------------------------------------------------------------
# 11.1 POST /kill-switch/execute
# ---------------------------------------------------------------------------

@router.post("/execute", response_model=dict, tags=["kill-switch"])
def execute_kill_switch(
    request: ExecuteKillSwitchRequest,
    service: KillSwitchService = Depends(get_kill_switch_service),
    current_user=Depends(get_current_user),
):
    """
    Global kill switch: stop all strategies, cancel open orders, optionally
    square off positions. Atomic — rolls back on any failure.
    """
    return service.execute_kill_switch(request.square_off_positions)
