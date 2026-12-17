"""Performance & trade log endpoints — Section 8."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.performance import (
    FilterTradesByRangeRequest,
    PerformanceChartDataRequest,
    PositionPnLRequest,
    StrategyIntradayMetricsRequest,
    StrategyPerformanceStatsRequest,
    TradeFilterRequest,
    UsedMarginRequest,
)
from app.services.performance_service import PerformanceService

router = APIRouter()


def get_performance_service(db: Session = Depends(get_db)) -> PerformanceService:
    return PerformanceService(db)


# ---------------------------------------------------------------------------
# 8.1 GET /performance/trades
# ---------------------------------------------------------------------------

@router.get("/trades", response_model=dict, tags=["performance"])
def get_trades(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    range_id: Optional[str] = Query(None),
    reference_date: Optional[str] = Query(None),
    strategy_id: Optional[str] = Query(None),
    symbol: Optional[str] = Query(None),
    pnl_outcome: Optional[str] = Query("all"),
    service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """List trades with optional filters."""
    filters = {
        "start_date": start_date,
        "end_date": end_date,
        "range_id": range_id,
        "reference_date": reference_date,
        "strategy_id": strategy_id,
        "symbol": symbol,
        "pnl_outcome": pnl_outcome,
    }
    return service.get_trades({k: v for k, v in filters.items() if v is not None})


# ---------------------------------------------------------------------------
# 8.1 POST /performance/trades/filter  (body-based alternative)
# ---------------------------------------------------------------------------

@router.post("/trades/filter", response_model=dict, tags=["performance"])
def filter_trades(
    request: TradeFilterRequest,
    service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Filter trades (POST body variant)."""
    return service.get_trades(request.model_dump(exclude_none=True))


# ---------------------------------------------------------------------------
# 8.2 GET /performance/trades/export/csv
# ---------------------------------------------------------------------------

@router.get("/trades/export/csv", tags=["performance"])
def export_trades_csv(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    range_id: Optional[str] = Query(None),
    reference_date: Optional[str] = Query(None),
    strategy_id: Optional[str] = Query(None),
    symbol: Optional[str] = Query(None),
    pnl_outcome: Optional[str] = Query("all"),
    service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Export filtered trades as RFC-4180 CSV."""
    today = datetime.utcnow().strftime("%Y-%m-%d")
    filters = {k: v for k, v in {
        "start_date": start_date, "end_date": end_date, "range_id": range_id,
        "reference_date": reference_date, "strategy_id": strategy_id,
        "symbol": symbol, "pnl_outcome": pnl_outcome,
    }.items() if v is not None}
    csv_content = service.export_trades_csv(filters)
    return Response(
        content=csv_content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="trade-log-{today}.csv"'},
    )


# ---------------------------------------------------------------------------
# 8.3 POST /performance/analytics/filter-trades-by-range
# ---------------------------------------------------------------------------

@router.post("/analytics/filter-trades-by-range", response_model=dict, tags=["performance"])
def filter_trades_by_range(
    request: FilterTradesByRangeRequest,
    service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Filter a trades list to a date range preset."""
    return service.filter_trades_by_range(request.trades, request.range_id, request.reference_date)


# ---------------------------------------------------------------------------
# 8.4 POST /performance/analytics/position-pnl
# ---------------------------------------------------------------------------

@router.post("/analytics/position-pnl", response_model=dict, tags=["performance"])
def calculate_position_pnl(
    request: PositionPnLRequest,
    service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Calculate unrealized P&L for a single position."""
    return service.calculate_position_pnl(request.position)


# ---------------------------------------------------------------------------
# 8.5 POST /performance/analytics/used-margin
# ---------------------------------------------------------------------------

@router.post("/analytics/used-margin", response_model=dict, tags=["performance"])
def calculate_used_margin(
    request: UsedMarginRequest,
    service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Calculate total used margin across positions."""
    return service.calculate_used_margin(request.positions)


# ---------------------------------------------------------------------------
# 8.6 POST /performance/analytics/strategy-intraday-metrics
# ---------------------------------------------------------------------------

@router.post("/analytics/strategy-intraday-metrics", response_model=dict, tags=["performance"])
def compute_strategy_intraday_metrics(
    request: StrategyIntradayMetricsRequest,
    service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Compute today P&L and trades-today per strategy."""
    return service.compute_strategy_intraday_metrics(
        request.strategies, request.positions, request.trades, request.reference_date
    )


# ---------------------------------------------------------------------------
# 8.7 POST /performance/analytics/performance-chart-data
# ---------------------------------------------------------------------------

@router.post("/analytics/performance-chart-data", response_model=dict, tags=["performance"])
def build_performance_chart_data(
    request: PerformanceChartDataRequest,
    service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Build equity curve (equityPoints) and P&L bars (pnlBars)."""
    return service.build_performance_chart_data(
        request.all_trades,
        request.range_trades,
        request.range_id,
        request.session_opening_capital,
        request.reference_date,
    )


# ---------------------------------------------------------------------------
# 8.8 POST /performance/analytics/strategy-performance-stats
# ---------------------------------------------------------------------------

@router.post("/analytics/strategy-performance-stats", response_model=dict, tags=["performance"])
def calculate_strategy_performance_stats(
    request: StrategyPerformanceStatsRequest,
    service: PerformanceService = Depends(get_performance_service),
    current_user=Depends(get_current_user),
):
    """Per-strategy stats: win rate, avg win/loss, max drawdown (array response)."""
    return service.calculate_strategy_performance_stats(request.strategies, request.trades)
