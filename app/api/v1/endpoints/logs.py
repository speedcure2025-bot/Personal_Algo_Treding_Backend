"""Audit & operational logs endpoints — Section 10.

Only GET /logs is a public endpoint (§10.1). Log entries are written
internally by backend services as side effects of state mutations (§10.2),
so there is deliberately no POST /logs route here.
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.logs import GetLogsResponse
from app.services.logging_service import LoggingService

router = APIRouter()


def get_logging_service(db: Session = Depends(get_db)) -> LoggingService:
    return LoggingService(db)


@router.get("", response_model=GetLogsResponse, tags=["logs"])
def get_logs(
    level: Optional[str] = Query(
        None,
        pattern="(?i)^(INFO|WARNING|ERROR)$",
        description="Filter by level.",
    ),
    strategyId: Optional[str] = Query(
        None, description='Filter by strategy id; use "SYSTEM" for system-level events.'
    ),
    startTime: Optional[datetime] = Query(
        None, description="Include entries with time >= startTime (ISO)."
    ),
    endTime: Optional[datetime] = Query(
        None, description="Include entries with time <= endTime (ISO)."
    ),
    search: Optional[str] = Query(
        None, description="Case-insensitive free-text match within message."
    ),
    limit: int = Query(100, ge=1, le=500, description="Max results per page."),
    offset: int = Query(0, ge=0, description="Pagination offset."),
    logging_service: LoggingService = Depends(get_logging_service),
    current_user=Depends(get_current_user),
):
    """List operational audit logs, newest first, with all §10.1 filters."""
    return logging_service.get_logs(
        level=level,
        strategy_id=strategyId,
        start_time=startTime,
        end_time=endTime,
        search=search,
        limit=limit,
        offset=offset,
    )
