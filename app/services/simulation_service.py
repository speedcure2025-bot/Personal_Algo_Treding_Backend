"""Simulation & tick engine service — Section 12.

Canonical logic lives in TradingService. This service delegates to it so the
/simulation/* endpoints share the same DB-backed implementation as /trading/*.
"""

from datetime import datetime, timezone
from typing import List

from sqlalchemy.orm import Session

from app.services.trading_service import TradingService


class SimulationService:
    def __init__(self, db: Session):
        self.db = db
        self._trading = TradingService(db)

    # ------------------------------------------------------------------
    # 12.1 POST /simulation/tick
    # ------------------------------------------------------------------

    def tick(self) -> dict:
        """Delegate to TradingService.tick_simulation (single source of truth)."""
        return self._trading.tick_simulation()

    # ------------------------------------------------------------------
    # 12.4 POST /simulation/broker/toggle
    # ------------------------------------------------------------------

    def toggle_broker(self) -> dict:
        """Toggle broker connection and persist to DB."""
        return self._trading.toggle_broker_connection()

    # ------------------------------------------------------------------
    # 12.5 POST /simulation/feed/toggle-pause
    # ------------------------------------------------------------------

    def toggle_feed_pause(self) -> dict:
        """Toggle market feed pause and persist to DB."""
        return self._trading.toggle_feed_pause()

    # ------------------------------------------------------------------
    # 12.6 POST /simulation/reset
    # ------------------------------------------------------------------

    def reset_snapshot(self) -> dict:
        """Reset simulation to initial seed state."""
        return self._trading.reset_simulation_snapshot()
