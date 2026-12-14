"""Audit & operational logs schemas."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel

from app.api.v1.schemas.trading import LogEventSchema as LogEvent


class CreateLogEventRequest(BaseModel):
    time_iso: datetime
    level: str  # INFO | WARNING | ERROR
    strategy_id: Optional[str] = None
    message: str


class CreateLogEventResponse(BaseModel):
    id: str
    time: datetime
    level: str
    strategy_id: Optional[str] = None
    message: str


class GetLogsRequest(BaseModel):
    level: Optional[str] = None
    strategy_id: Optional[str] = None
    limit: int = 50
    offset: int = 0


class GetLogsResponse(BaseModel):
    ok: bool
    logs: List[LogEvent] = []
    count: int = 0
    total: int = 0


class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
