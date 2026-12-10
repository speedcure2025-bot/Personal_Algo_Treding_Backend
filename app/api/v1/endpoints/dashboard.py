"""Dashboard & market overview endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.dashboard import (
    DashboardSummary,
    IntradayPnLResponse,
    StrategiesListResponse,
    RiskSummaryResponse,
    PositionsListResponse,
    LatestAlertsResponse,
    ModeBadgeResponse,
    ErrorResponse,
)
from app.services.dashboard_service import DashboardService

router = APIRouter()


def get_dashboard_service(db: Session = Depends(get_db)) -> DashboardService:
    return DashboardService(db)


@router.get("/summary", response_model=dict, tags=["dashboard"])
def get_summary(
    dashboard_service: DashboardService = Depends(get_dashboard_service),
    current_user=Depends(get_current_user),
):
    """Get dashboard account summary."""
    return dashboard_service.get_summary()


@router.get("/intraday-pnl", response_model=dict, tags=["dashboard"])
def get_intraday_pnl(
    dashboard_service: DashboardService = Depends(get_dashboard_service),
    current_user=Depends(get_current_user),
):
    """Get intraday P&L series."""
    return dashboard_service.get_intraday_pnl()


@router.get("/strategies", response_model=dict, tags=["dashboard"])
def get_strategies(
    dashboard_service: DashboardService = Depends(get_dashboard_service),
    current_user=Depends(get_current_user),
):
    """Get strategies for dashboard."""
    return dashboard_service.get_strategies()


@router.get("/risk-summary", response_model=dict, tags=["dashboard"])
def get_risk_summary(
    dashboard_service: DashboardService = Depends(get_dashboard_service),
    current_user=Depends(get_current_user),
):
    """Get risk summary."""
    return dashboard_service.get_risk_summary()


@router.get("/positions", response_model=dict, tags=["dashboard"])
def get_positions(
    dashboard_service: DashboardService = Depends(get_dashboard_service),
    current_user=Depends(get_current_user),
):
    """Get open positions."""
    return dashboard_service.get_positions()


@router.get("/latest-alerts", response_model=dict, tags=["dashboard"])
def get_latest_alerts(
    dashboard_service: DashboardService = Depends(get_dashboard_service),
    current_user=Depends(get_current_user),
):
    """Get latest alert log entries."""
    return dashboard_service.get_latest_alerts()


@router.get("/mode", response_model=dict, tags=["dashboard"])
def get_mode(
    dashboard_service: DashboardService = Depends(get_dashboard_service),
    current_user=Depends(get_current_user),
):
    """Get trading mode."""
    return dashboard_service.get_mode()
