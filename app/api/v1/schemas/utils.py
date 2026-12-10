"""Utility / shared service schemas."""

from typing import Any, List, Optional
from pydantic import BaseModel, Field


class CreateLogEventRequest(BaseModel):
    time_iso: str
    level: str  # INFO | WARNING | ERROR
    strategy_id: Optional[str] = None
    message: str


class CreateLogEventResponse(BaseModel):
    id: str
    time: str
    level: str
    strategy_id: Optional[str] = None
    message: str


class FormatCurrencyRequest(BaseModel):
    value: float
    locale: str = "en-IN"
    currency: str = "INR"
    show_sign: bool = True


class FormatCurrencyResponse(BaseModel):
    formatted: str


class FormatSignedPnLRequest(BaseModel):
    value: float


class FormatSignedPnLResponse(BaseModel):
    formatted: str


class FormatTimeHMSRequest(BaseModel):
    iso_string: str


class FormatTimeHMSResponse(BaseModel):
    formatted: str


class ExportCsvRequest(BaseModel):
    rows: List[dict]
    filename: str = "export.csv"


class CalculatePositionPnLRequest(BaseModel):
    position: dict


class CalculatePositionPnLResponse(BaseModel):
    pnl: float


class CalculateUsedMarginRequest(BaseModel):
    positions: List[dict]


class CalculateUsedMarginResponse(BaseModel):
    used_margin: float


class PushToastRequest(BaseModel):
    type: str = "info"  # info | success | warning | error
    title: str
    message: str


class PushToastResponse(BaseModel):
    ok: bool
    toast_id: str


class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
