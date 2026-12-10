"""Kill switch service - business logic for kill switch endpoints."""

from datetime import datetime, timezone

from app.models.order import Order
from app.models.position import Position
from app.models.strategy import Strategy
from app.models.log import Log


class KillSwitchService:
    def __init__(self, db):
        self.db = db

    def execute_kill_switch(self, square_off_positions: bool = True):
        """Execute global kill switch."""
        time_hms = datetime.now(timezone.utc).strftime("%H:%M")

        # Stop all strategies (preserve error states)
        strategies = self.db.query(Strategy).all()
        stopped = []
        preserved_errors = []
        for s in strategies:
            if s.status == "error":
                preserved_errors.append(s.id)
            else:
                s.status = "stopped"
                stopped.append(s.id)

        # Cancel all open orders
        open_orders = self.db.query(Order).filter(Order.status == "open").all()
        cancelled_count = 0
        for o in open_orders:
            o.status = "cancelled"
            cancelled_count += 1

        # Square off positions
        squared_off_count = 0
        if square_off_positions:
            positions = self.db.query(Position).all()
            squared_off_count = len(positions)
            for p in positions:
                self.db.delete(p)

        self.db.commit()

        self._push_log(
            "ERROR",
            "SYSTEM",
            f"GLOBAL KILL SWITCH EXECUTED at {time_hms}: All active strategies stopped, {cancelled_count} open order(s) cancelled{f', {squared_off_count} position(s) squared off' if square_off_positions else ''}.",
        )

        banner_message = (
            f"All trading stopped at {time_hms} and all positions squared off ({squared_off_count} closed). Start strategies again one by one."
            if square_off_positions and squared_off_count > 0
            else f"All trading stopped at {time_hms}. Start strategies again one by one."
        )

        return {
            "ok": True,
            "time_hms": time_hms,
            "squared_off_positions": square_off_positions,
            "squared_off_count": squared_off_count,
            "cancelled_order_count": cancelled_count,
            "stopped_strategies": stopped,
            "preserved_error_strategies": preserved_errors,
            "message": banner_message,
        }

    def get_banner(self):
        """Get kill switch banner state."""
        # In production, track banner state in DB
        return {"kill_switch_banner": None, "kill_dialog_open": False}

    def open_dialog(self):
        """Open kill switch dialog."""
        return {"kill_dialog_open": True}

    def close_dialog(self):
        """Close kill switch dialog."""
        return {"kill_dialog_open": False}

    def dismiss_banner(self):
        """Dismiss kill switch banner."""
        return {"kill_switch_banner": None}

    def _push_log(self, level: str, strategy_id: str, message: str):
        """Push a log event."""
        log = Log(
            id=f"LOG-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            time=datetime.now(timezone.utc),
            level=level,
            strategy_id=strategy_id,
            message=message,
        )
        self.db.add(log)
        self.db.commit()
