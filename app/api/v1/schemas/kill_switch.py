"""Kill switch schemas."""

from typing import List, Optional
from pydantic import BaseModel


class ExecuteKillSwitchRequest(BaseModel):
    square_off_positions: bool = True


class ExecuteKillSwitchResponse(BaseModel):
    ok: bool
    time_hms: str
    squared_off_positions: bool
    squared_off_count: int
    cancelled_order_count: int
    stopped_strategies: List[str] = []
    preserved_error_strategies: List[str] = []
    message: str


class KillSwitchBanner(BaseModel):
    time_hms: str
    squared_off_positions: bool
    squared_off_count: int
    message: str


class KillSwitchBannerResponse(BaseModel):
    kill_switch_banner: Optional[KillSwitchBanner] = None
    kill_dialog_open: bool = False


class OpenDialogResponse(BaseModel):
    kill_dialog_open: bool = True


class CloseDialogResponse(BaseModel):
    kill_dialog_open: bool = False


class DismissBannerResponse(BaseModel):
    kill_switch_banner: None = None


class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
