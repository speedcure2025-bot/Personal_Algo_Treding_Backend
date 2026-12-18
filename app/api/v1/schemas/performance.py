"""Performance & trade log schemas — Section 8."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class TradeFilterRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    start_date: Optional[datetime] = Field(None, alias="startDate")
    end_date: Optional[datetime] = Field(None, alias="endDate")
    range_id: Optional[str] = Field(None, alias="rangeId")       # today | 1w | 1m | 3m | 1y | all
    reference_date: Optional[str] = Field(None, alias="referenceDate")
    strategy_id: Optional[str] = Field(None, alias="strategyId")
    symbol: Optional[str] = None
    pnl_outcome: str = Field("all", alias="pnlOutcome")           # all | profit | loss


class FilterTradesByRangeRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    trades: List[dict]
    range_id: str = Field(..., alias="rangeId")                   # today | 1w | 1m | 3m | 1y | all
    reference_date: str = Field(..., alias="referenceDate")


class PositionPnLRequest(BaseModel):
    position: dict


class UsedMarginRequest(BaseModel):
    positions: List[dict]


class StrategyIntradayMetricsRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    strategies: List[dict]
    positions: List[dict]
    trades: List[dict]
    reference_date: str = Field(..., alias="referenceDate")


class PerformanceChartDataRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    all_trades: List[dict] = Field(..., alias="allTrades")
    range_trades: List[dict] = Field(..., alias="rangeTrades")
    range_id: str = Field(..., alias="rangeId")
    session_opening_capital: float = Field(..., alias="sessionOpeningCapital")
    reference_date: str = Field(..., alias="referenceDate")


class StrategyPerformanceStatsRequest(BaseModel):
    strategies: List[dict]
    trades: List[dict]


class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
