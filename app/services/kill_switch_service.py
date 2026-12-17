"""Kill switch service — Section 11.

Banner/dialog state (11.2–11.5) is client-only per spec and has no backend
implementation. Only POST /kill-switch/execute is a backend endpoint.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.log import Log
from app.models.order import Order
from app.models.position import Position
from app.models.strategy import Strategy
from app.models.trade import Trade


class KillSwitchService:
    def __init__(self, db: Session):
        self.db = db

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _new_id(self, prefix: str) -> str:
        return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"

    def _push_log(self, level: str, strategy_id: str, message: str) -> None:
        log = Log(
            id=self._new_id("LOG"),
            time=datetime.now(timezone.utc),
            level=level,
            strategy_id=strategy_id,
            message=message,
        )
        self.db.add(log)
        self.db.commit()

    def _record_trade(
        self,
        strategy_id: str,
        symbol: str,
        side: str,
        qty: int,
        entry_time: datetime,
        entry_price: float,
        exit_price: float,
    ) -> Trade:
        """Create a closed trade record and update strategy counters."""
        pnl = round(
            (exit_price - entry_price) * qty if side == "BUY"
            else (entry_price - exit_price) * qty,
            2,
        )
        trade = Trade(
            id=self._new_id("TRD"),
            strategy_id=strategy_id,
            symbol=symbol,
            side=side,
            qty=qty,
            entry_time=entry_time,
            entry_price=entry_price,
            exit_time=datetime.now(timezone.utc),
            exit_price=exit_price,
            pnl=pnl,
        )
        self.db.add(trade)

        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if strategy:
            strategy.today_pnl = round(strategy.today_pnl + pnl, 2)
            strategy.trades_today = strategy.trades_today + 1

        return trade

    # ------------------------------------------------------------------
    # 11.1 POST /kill-switch/execute
    # ------------------------------------------------------------------

    def execute_kill_switch(self, square_off_positions: bool = True) -> dict:
        """
        Atomically:
        1. Stop all non-error strategies.
        2. Cancel all open orders.
        3. Optionally square off all open positions (creates trade records).
        4. Append ERROR log.
        """
        time_hms = datetime.now(timezone.utc).strftime("%H:%M")

        # Step 1: Stop strategies (preserve error state)
        strategies = self.db.query(Strategy).all()
        stopped = []
        preserved_errors = []
        for s in strategies:
            if s.status == "error":
                preserved_errors.append(s.id)
            else:
                s.status = "stopped"
                stopped.append(s.id)

        # Step 2: Cancel all open orders
        open_orders = self.db.query(Order).filter(Order.status == "open").all()
        cancelled_count = len(open_orders)
        for o in open_orders:
            o.status = "cancelled"

        # Step 3: Square off positions (creates proper trade records)
        squared_off_count = 0
        if square_off_positions:
            positions = self.db.query(Position).all()
            squared_off_count = len(positions)
            for pos in positions:
                self._record_trade(
                    strategy_id=pos.strategy_id,
                    symbol=pos.symbol,
                    side=pos.side,
                    qty=pos.qty,
                    entry_time=pos.entry_time,
                    entry_price=pos.avg_price,
                    exit_price=pos.ltp,
                )
                self.db.delete(pos)

        self.db.commit()

        # Step 4: Audit log
        pos_part = f", {squared_off_count} position(s) squared off" if square_off_positions else ""
        self._push_log(
            "ERROR",
            None,
            f"GLOBAL KILL SWITCH EXECUTED at {time_hms}: All active strategies stopped "
            f"(Error states preserved), {cancelled_count} open order(s) cancelled{pos_part}.",
        )

        if square_off_positions and squared_off_count > 0:
            message = (
                f"All trading stopped at {time_hms} and all positions squared off "
                f"({squared_off_count} closed). Start strategies again one by one."
            )
        else:
            message = f"All trading stopped at {time_hms}. Start strategies again one by one."

        return {
            "ok": True,
            "timeHms": time_hms,
            "squaredOffPositions": square_off_positions,
            "squaredOffCount": squared_off_count,
            "cancelledOrderCount": cancelled_count,
            "stoppedStrategies": stopped,
            "preservedErrorStrategies": preserved_errors,
            "message": message,
        }
