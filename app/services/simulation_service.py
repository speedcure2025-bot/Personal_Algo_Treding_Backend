"""Simulation & tick engine service - business logic for simulation endpoints."""

from datetime import datetime, timezone, timedelta
from typing import List, Optional
import math
import random

from app.models.position import Position


class SimulationService:
    def __init__(self, db):
        self.db = db

    def tick(self):
        """Single 1-second market tick."""
        positions = self.db.query(Position).all()

        for pos in positions:
            wave = math.sin((1 + 0) * 0.45) * 0.35
            jitter = (random.random() - 0.485) * pos.volatility
            raw_delta = wave * (pos.volatility * 0.4) + jitter
            snapped_ticks = round(raw_delta / pos.tick_size)
            delta = snapped_ticks * pos.tick_size
            pos.ltp = max(pos.tick_size, round((pos.ltp + delta) * 100) / 100)

        self.db.commit()

        return {
            "tick_counter": 1,
            "simulated_clock_iso": datetime.now(timezone.utc),
            "positions": positions,
            "daily_loss_limit_breached": False,
            "is_stale_data": False,
            "stale_seconds": 0,
        }

    def mark_to_market(self, positions: List[dict], strategies: List[dict], tick_count: int):
        """Compute mark-to-market for positions."""
        result = []
        for idx, pos in enumerate(positions):
            wave = math.sin((tick_count + idx * 7) * 0.45) * 0.35
            jitter = (random.random() - 0.485) * pos.get("volatility", 1.5)
            raw_delta = wave * (pos.get("volatility", 1.5) * 0.4) + jitter
            snapped_ticks = round(raw_delta / pos.get("tick_size", 0.05))
            delta = snapped_ticks * pos.get("tick_size", 0.05)
            next_ltp = max(pos.get("tick_size", 0.05), round((pos.get("ltp", 0) + delta) * 100) / 100)
            result.append({**pos, "ltp": next_ltp})
        return {"positions": result}

    def advance_clock(self, iso_string: str, seconds: int = 1):
        """Advance simulated clock."""
        current = datetime.fromisoformat(iso_string.replace("Z", "+00:00"))
        next_time = current + timedelta(seconds=seconds)
        return {"next_clock_iso": next_time.isoformat()}

    def toggle_broker(self):
        """Toggle broker connection."""
        # Simplified - in production track in DB
        return {"ok": True, "broker_connected": True, "message": "Broker connection restored (Kite Connect OMS)."}

    def toggle_feed_pause(self):
        """Toggle market feed pause."""
        return {"ok": True, "feed_paused": False, "message": "Market feed resumed."}

    def reset_snapshot(self):
        """Reset simulation snapshot."""
        return {"ok": True, "snapshot": {}}
