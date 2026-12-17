"""Kill switch schemas — Section 11."""

from typing import List
from pydantic import BaseModel, Field


class ExecuteKillSwitchRequest(BaseModel):
    # Accept camelCase from frontend or snake_case
    square_off_positions: bool = Field(True, alias="squareOffPositions")

    model_config = {"populate_by_name": True}


class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
