"""Simulation & tick engine schemas."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel

from app.api.v1.schemas.trading import (
    PositionSchema as PositionBase,
    StrategySchema as StrategyBase,
    AccountSchema as Account,
    IntradayPointSchema as IntradayPoint,
)


class TickResponse(BaseModel):
    tick_counter: int
    simulated_clock_iso: datetime
    positions: List[PositionBase] = []
    strategies: List[StrategyBase] = []
    account: Optional[Account] = None
    intraday_series: List[IntradayPoint] = []
    daily_loss_limit_breached: bool = False
    is_stale_data: bool = False
    stale_seconds: int = 0


class MarkToMarketRequest(BaseModel):
    positions: List[dict]
    strategies: List[dict]
    tick_count: int


class MarkToMarketResponse(BaseModel):
    positions: List[PositionBase] = []


class AdvanceClockRequest(BaseModel):
    iso_string: str
    seconds: int = 1


class AdvanceClockResponse(BaseModel):
    next_clock_iso: str


class ToggleBrokerResponse(BaseModel):
    ok: bool
    broker_connected: bool
    message: str


class ToggleFeedResponse(BaseModel):
    ok: bool
    feed_paused: bool
    message: str


class ResetSnapshotResponse(BaseModel):
    ok: bool
    snapshot: dict


class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
