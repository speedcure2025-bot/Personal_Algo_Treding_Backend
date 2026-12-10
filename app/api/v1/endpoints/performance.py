"""Performance & trade log endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.performance import (
    TradeFilterRequest,
    TradeListResponse,
    FilterTradesByRangeRequest,
    PositionPnLRequest,
    PositionPnLResponse,
    UsedMarginRequest,
    UsedMarginResponse,
    StrategyIntradayMetricsRequest,
    PerformanceChartDataRequest,
    StrategyPerformanceStatsRequest,
    ErrorResponse,
)
from app.services.performance_service import PerformanceService

router = APIRouter()


def get_performance_service(db: Session = Depends(get_db)) -> PerformanceService:
    return PerformanceService(db)


@router.get("/trades", response_model=dict, tags=["performance"])
def get_trades(
    performance_service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Get trades."""
    return performance_service.get_trades({})


@router.post("/trades/filter", response_model=dict, tags=["performance"])
def filter_trades(
    request: TradeFilterRequest,
    performance_service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Filter trades."""
    return performance_service.get_trades(request.model_dump())


@router.post("/analytics/filter-trades-by-range", response_model=dict, tags=["performance"])
def filter_trades_by_range(
    request: FilterTradesByRangeRequest,
    performance_service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Filter trades by date range."""
    return performance_service.filter_trades_by_range(request.trades, request.range_id, request.reference_date)


@router.post("/analytics/position-pnl", response_model=dict, tags=["performance"])
def calculate_position_pnl(
    request: PositionPnLRequest,
    performance_service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Calculate position P&L."""
    return performance_service.calculate_position_pnl(request.position)


@router.post("/analytics/used-margin", response_model=dict, tags=["performance"])
def calculate_used_margin(
    request: UsedMarginRequest,
    performance_service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Calculate used margin."""
    return performance_service.calculate_used_margin(request.positions)


@router.post("/analytics/strategy-intraday-metrics", response_model=dict, tags=["performance"])
def compute_strategy_intraday_metrics(
    request: StrategyIntradayMetricsRequest,
    performance_service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Compute strategy intraday metrics."""
    return performance_service.compute_strategy_intraday_metrics(
        request.strategies, request.positions, request.trades, request.reference_date
    )


@router.post("/analytics/performance-chart-data", response_model=dict, tags=["performance"])
def build_performance_chart_data(
    request: PerformanceChartDataRequest,
    performance_service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Build performance chart data."""
    return performance_service.build_performance_chart_data(request.trades, request.range_id, request.reference_date)


@router.post("/analytics/strategy-performance-stats", response_model=dict, tags=["performance"])
def calculate_strategy_performance_stats(
    request: StrategyPerformanceStatsRequest,
    performance_service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Calculate per-strategy performance stats."""
    return performance_service.calculate_strategy_performance_stats(request.strategies, request.trades)
