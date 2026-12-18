"""Dashboard & market overview endpoints — Section 9."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.services.dashboard_service import DashboardService
from app.api.v1.schemas.dashboard import (
    DashboardSummaryResponse,
    IntradayPnLResponse,
    StrategiesListResponse,
    RiskSummaryResponse,
    PositionsListResponse,
    LatestAlertsResponse,
    FeedHealthResponse,
)

router = APIRouter()


def get_dashboard_service(db: Session = Depends(get_db)) -> DashboardService:
    return DashboardService(db)


# ---------------------------------------------------------------------------
# 9.1 GET /dashboard/summary
# ---------------------------------------------------------------------------

@router.get("/summary", response_model=DashboardSummaryResponse, tags=["dashboard"])
def get_summary(
    service: DashboardService = Depends(get_dashboard_service),
    current_user=Depends(get_current_user),
):
    """Dashboard account summary — capital, margins, today P&L, running strategies."""
    return service.get_summary()


# ---------------------------------------------------------------------------
# 9.2 GET /dashboard/intraday-pnl
# ---------------------------------------------------------------------------

@router.get("/intraday-pnl", response_model=IntradayPnLResponse, tags=["dashboard"])
def get_intraday_pnl(
    service: DashboardService = Depends(get_dashboard_service),
    current_user=Depends(get_current_user),
):
    """Intraday cumulative P&L series built from actual closed trades + open positions."""
    return service.get_intraday_pnl()


# ---------------------------------------------------------------------------
# 9.3 GET /dashboard/strategies
# ---------------------------------------------------------------------------

@router.get("/strategies", response_model=StrategiesListResponse, tags=["dashboard"])
def get_strategies(
    service: DashboardService = Depends(get_dashboard_service),
    current_user=Depends(get_current_user),
):
    """Strategy summary list for the dashboard table."""
    return service.get_strategies()


# ---------------------------------------------------------------------------
# 9.4 GET /dashboard/risk-summary
# ---------------------------------------------------------------------------

@router.get("/risk-summary", response_model=RiskSummaryResponse, tags=["dashboard"])
def get_risk_summary(
    service: DashboardService = Depends(get_dashboard_service),
    current_user=Depends(get_current_user),
):
    """Risk usage metrics — loss pct, position utilisation, capital allocation."""
    return service.get_risk_summary()


# ---------------------------------------------------------------------------
# 9.5 GET /dashboard/positions
# ---------------------------------------------------------------------------

@router.get("/positions", response_model=PositionsListResponse, tags=["dashboard"])
def get_positions(
    service: DashboardService = Depends(get_dashboard_service),
    current_user=Depends(get_current_user),
):
    """Open positions for the dashboard positions card — no unrealizedPnl field."""
    return service.get_positions()


# ---------------------------------------------------------------------------
# 9.6 GET /dashboard/latest-alerts
# ---------------------------------------------------------------------------

@router.get("/latest-alerts", response_model=LatestAlertsResponse, tags=["dashboard"])
def get_latest_alerts(
    service: DashboardService = Depends(get_dashboard_service),
    current_user=Depends(get_current_user),
):
    """Latest 5 operational log entries, newest first."""
    return service.get_latest_alerts()


# ---------------------------------------------------------------------------
# 9.7 GET /dashboard/feed-health
# ---------------------------------------------------------------------------

@router.get("/feed-health", response_model=FeedHealthResponse, tags=["dashboard"])
def get_feed_health(
    service: DashboardService = Depends(get_dashboard_service),
    current_user=Depends(get_current_user),
):
    """Market feed health — broker connection, stale-data state, last tick timestamp."""
    return service.get_feed_health()
