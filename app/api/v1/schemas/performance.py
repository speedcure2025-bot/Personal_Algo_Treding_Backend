"""Performance & trade log schemas — Section 8."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel

from app.api.v1.schemas.trading import TradeSchema as TradeBase


class TradeFilterRequest(BaseModel):
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    range_id: Optional[str] = None          # today | 1w | 1m | 3m | 1y | all
    reference_date: Optional[str] = None
    strategy_id: Optional[str] = None
    symbol: Optional[str] = None
    pnl_outcome: str = "all"               # all | profit | loss


class FilterTradesByRangeRequest(BaseModel):
    trades: List[dict]
    range_id: str                           # today | 1w | 1m | 3m | 1y | all
    reference_date: str


class PositionPnLRequest(BaseModel):
    position: dict


class UsedMarginRequest(BaseModel):
    positions: List[dict]


class StrategyIntradayMetricsRequest(BaseModel):
    strategies: List[dict]
    positions: List[dict]
    trades: List[dict]
    reference_date: str


class PerformanceChartDataRequest(BaseModel):
    all_trades: List[dict]
    range_trades: List[dict]
    range_id: str
    session_opening_capital: float
    reference_date: str


class StrategyPerformanceStatsRequest(BaseModel):
    strategies: List[dict]
    trades: List[dict]


class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
