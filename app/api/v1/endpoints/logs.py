"""Audit & operational logs endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.logs import (
    CreateLogEventRequest,
    CreateLogEventResponse,
    GetLogsRequest,
    GetLogsResponse,
    ErrorResponse,
)
from app.services.logging_service import LoggingService

router = APIRouter()


def get_logging_service(db: Session = Depends(get_db)) -> LoggingService:
    return LoggingService(db)


@router.get("", response_model=dict, tags=["logs"])
def get_logs(
    logging_service: LoggingService = Depends(get_logging_service),
    current_user=Depends(get_current_user),
):
    """Get audit logs."""
    return logging_service.get_logs()


@router.post("", response_model=dict, tags=["logs"])
def create_log_event(
    request: CreateLogEventRequest,
    logging_service: LoggingService = Depends(get_logging_service),
    current_user=Depends(get_current_user),
):
    """Create log event."""
    log = logging_service.create_log_event(
        request.time_iso, request.level, request.strategy_id, request.message
    )
    return {
        "id": log.id,
        "time": log.time,
        "level": log.level,
        "strategy_id": log.strategy_id,
        "message": log.message,
    }
