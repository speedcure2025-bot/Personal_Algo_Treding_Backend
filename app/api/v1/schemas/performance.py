"""Performance & trade log schemas."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

from app.api.v1.schemas.trading import TradeSchema as TradeBase


class TradeFilterRequest(BaseModel):
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    strategy_id: Optional[str] = None
    symbol: Optional[str] = None
    pnl_outcome: str = "all"  # all | profit | loss


class TradeListResponse(BaseModel):
    ok: bool
    trades: List[TradeBase] = []
    count: int = 0
    filters_applied: Optional[dict] = None


class FilterTradesByRangeRequest(BaseModel):
    trades: List[TradeBase]
    range_id: str  # today | 1w | 1m | 3m | 1y | all
    reference_date: str


class PositionPnLRequest(BaseModel):
    position: dict


class PositionPnLResponse(BaseModel):
    pnl: float


class UsedMarginRequest(BaseModel):
    positions: List[dict]


class UsedMarginResponse(BaseModel):
    used_margin: float


class StrategyIntradayMetricsRequest(BaseModel):
    strategies: List[dict]
    positions: List[dict]
    trades: List[TradeBase]
    reference_date: str


class PerformanceChartDataRequest(BaseModel):
    trades: List[TradeBase]
    range_id: str
    reference_date: str


class StrategyPerformanceStatsRequest(BaseModel):
    strategies: List[dict]
    trades: List[TradeBase]


class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
