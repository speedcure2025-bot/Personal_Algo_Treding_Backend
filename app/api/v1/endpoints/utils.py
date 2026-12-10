"""Utility / shared service endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.utils import (
    CreateLogEventRequest,
    CreateLogEventResponse,
    FormatCurrencyRequest,
    FormatCurrencyResponse,
    FormatSignedPnLRequest,
    FormatSignedPnLResponse,
    FormatTimeHMSRequest,
    FormatTimeHMSResponse,
    ExportCsvRequest,
    CalculatePositionPnLRequest,
    CalculatePositionPnLResponse,
    CalculateUsedMarginRequest,
    CalculateUsedMarginResponse,
    PushToastRequest,
    PushToastResponse,
    ErrorResponse,
)
from app.services.utils_service import UtilsService

router = APIRouter()


def get_utils_service(db: Session = Depends(get_db)) -> UtilsService:
    return UtilsService(db)


@router.post("/create-log-event", response_model=dict, tags=["utils"])
def create_log_event(
    request: CreateLogEventRequest,
    utils_service: UtilsService = Depends(get_utils_service),
    current_user=Depends(get_current_user),
):
    """Create normalized audit log event."""
    return utils_service.create_log_event(
        request.time_iso, request.level, request.strategy_id, request.message
    )


@router.post("/format-currency", response_model=dict, tags=["utils"])
def format_currency(
    request: FormatCurrencyRequest,
    utils_service: UtilsService = Depends(get_utils_service),
    current_user=Depends(get_current_user),
):
    """Format INR currency."""
    return utils_service.format_currency(request.value, request.locale, request.currency, request.show_sign)


@router.post("/format-signed-pnl", response_model=dict, tags=["utils"])
def format_signed_pnl(
    request: FormatSignedPnLRequest,
    utils_service: UtilsService = Depends(get_utils_service),
    current_user=Depends(get_current_user),
):
    """Format signed P&L."""
    return utils_service.format_signed_pnl(request.value)


@router.post("/format-time-hms", response_model=dict, tags=["utils"])
def format_time_hms(
    request: FormatTimeHMSRequest,
    utils_service: UtilsService = Depends(get_utils_service),
    current_user=Depends(get_current_user),
):
    """Format ISO time to HH:mm."""
    return utils_service.format_time_hms(request.iso_string)


@router.post("/export-csv", response_model=dict, tags=["utils"])
def export_csv(
    request: ExportCsvRequest,
    utils_service: UtilsService = Depends(get_utils_service),
    current_user=Depends(get_current_user),
):
    """Export data as RFC-4180 CSV."""
    return utils_service.export_csv(request.rows, request.filename)


@router.post("/calculate-position-pnl", response_model=dict, tags=["utils"])
def calculate_position_pnl(
    request: CalculatePositionPnLRequest,
    utils_service: UtilsService = Depends(get_utils_service),
    current_user=Depends(get_current_user),
):
    """Calculate position P&L."""
    return utils_service.calculate_position_pnl(request.position)


@router.post("/calculate-used-margin", response_model=dict, tags=["utils"])
def calculate_used_margin(
    request: CalculateUsedMarginRequest,
    utils_service: UtilsService = Depends(get_utils_service),
    current_user=Depends(get_current_user),
):
    """Calculate used margin."""
    return utils_service.calculate_used_margin(request.positions)


@router.post("/toast", response_model=dict, tags=["utils"])
def push_toast(
    request: PushToastRequest,
    utils_service: UtilsService = Depends(get_utils_service),
    current_user=Depends(get_current_user),
):
    """Push toast notification."""
    return utils_service.push_toast(request.type, request.title, request.message)
