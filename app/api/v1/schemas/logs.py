"""Audit & operational logs schemas — Section 10.

Only GET /logs exists as a public endpoint (§10.1). Log creation is an
internal side effect (§10.2), so there are no request schemas for creating
log entries.
"""

from typing import List

from pydantic import BaseModel
from pydantic.alias_generators import to_camel

from app.api.v1.schemas.trading import LogEventSchema as LogEvent


class _CamelModel(BaseModel):
    """Serialize to camelCase to match the frontend contract."""

    model_config = {
        "alias_generator": to_camel,
        "populate_by_name": True,
        "from_attributes": True,
    }


class GetLogsResponse(_CamelModel):
    ok: bool = True
    logs: List[LogEvent] = []
    count: int = 0
    total: int = 0
