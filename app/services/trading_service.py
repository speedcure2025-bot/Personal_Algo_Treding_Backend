"""Trading engine service — business logic for Section 4 endpoints."""

from datetime import datetime, date, timezone
from typing import List, Optional
import math
import random
import uuid

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.account_base import AccountBase
from app.models.position import Position
from app.models.order import Order
from app.models.strategy import Strategy
from app.models.trade import Trade
from app.models.log import Log
from app.models.risk_setting import RiskSetting
from app.services.logging_service import append_log, seed_initial_logs

# Module-level timestamp tracking the last time a live tick was processed.
# Resets on server restart, which is acceptable for a Phase-1 simulation aid.
_last_live_tick_time: Optional[datetime] = None


class TradingService:
    def __init__(self, db: Session):
        self.db = db

    # -----------------------------------------------------------------------
    # Internal helpers
    # -----------------------------------------------------------------------

    def _today_utc(self) -> date:
        return datetime.now(timezone.utc).date()

    def _new_id(self, prefix: str) -> str:
        """Generate a collision-safe prefixed ID."""
        return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"

    def _compute_strategy_pnl(self, strategy: Strategy, today: date) -> None:
        """
        Recompute strategy.today_pnl and strategy.trades_today from the DB.

        today_pnl  = realized PnL from trades closed today
                   + unrealized PnL from open positions

        trades_today = count of trades whose exit_time falls on today.
        """
        # Realized PnL: sum pnl of trades closed today for this strategy
        realized = (
            self.db.query(func.coalesce(func.sum(Trade.pnl), 0.0))
            .filter(
                Trade.strategy_id == strategy.id,
                Trade.exit_time.isnot(None),
                func.date(Trade.exit_time) == today,
            )
            .scalar()
        )

        # Unrealized PnL: sum per position for this strategy
        positions = (
            self.db.query(Position)
            .filter(Position.strategy_id == strategy.id)
            .all()
        )
        unrealized = sum(
            (p.ltp - p.avg_price) * p.qty if p.side == "BUY"
            else (p.avg_price - p.ltp) * p.qty
            for p in positions
        )

        # trades_today: count closed trades today
        trades_today_count = (
            self.db.query(func.count(Trade.id))
            .filter(
                Trade.strategy_id == strategy.id,
                Trade.exit_time.isnot(None),
                func.date(Trade.exit_time) == today,
            )
            .scalar()
        )

        strategy.today_pnl = round(float(realized) + unrealized, 2)
        strategy.trades_today = trades_today_count

    def _compute_account_fields(
        self,
        account: AccountBase,
        positions: List[Position],
        strategies: List[Strategy],
    ) -> AccountBase:
        """
        Compute server-side derived fields (mutates account in place, no flush).

        usedMargin      = Σ(qty × avgPrice × marginRate)
        availableMargin = capital − usedMargin
        todayPnl        = Σ(strategy.today_pnl)
        mode            = "live" if any strategy is live, else "paper"
        """
        account.used_margin = round(
            sum(p.qty * p.avg_price * p.margin_rate for p in positions), 2
        )
        account.available_margin = round(account.capital - account.used_margin, 2)
        account.today_pnl = round(sum(s.today_pnl for s in strategies), 2)
        account.mode = "live" if any(s.mode == "live" for s in strategies) else "paper"
        return account

    def _ensure_account(self) -> AccountBase:
        account = self.db.query(AccountBase).first()
        if not account:
            account = AccountBase(
                id="ACCT-0001",
                capital=2500000.0,
                used_margin=0.0,
                available_margin=2500000.0,
                today_pnl=0.0,
                mode="paper",
                broker_connected=True,
                broker_name="Kite Connect OMS",
                market_open=True,
            )
            self.db.add(account)
            self.db.commit()
        return account

    def _ensure_risk_settings(self) -> RiskSetting:
        risk = self.db.query(RiskSetting).first()
        if not risk:
            risk = RiskSetting()
            self.db.add(risk)
            self.db.commit()
        return risk

    def _build_intraday_series(self, strategy_id: Optional[str] = None) -> list:
        """
        Build an intraday cumulative PnL series from actual closed trades today.

        Each closed trade contributes its pnl at its exit_time.
        Returns at minimum the session-open anchor (09:15 → 0).
        Consecutive points falling in the same minute replace the previous
        point instead of appending a duplicate timestamp.
        """
        today = self._today_utc()

        query = (
            self.db.query(Trade.exit_time, Trade.pnl)
            .filter(
                Trade.exit_time.isnot(None),
                func.date(Trade.exit_time) == today,
            )
        )
        if strategy_id:
            query = query.filter(Trade.strategy_id == strategy_id)

        trades = query.order_by(Trade.exit_time).all()

        series = [{"time": "09:15", "pnl": 0.0}]
        cumulative = 0.0
        for exit_time, pnl in trades:
            cumulative = round(cumulative + (pnl or 0.0), 2)
            point_time = exit_time.astimezone(timezone.utc).strftime("%H:%M")
            if series[-1]["time"] == point_time and len(series) > 1:
                # Same minute as the previous point — replace, do not append.
                series[-1]["pnl"] = cumulative
            else:
                series.append({"time": point_time, "pnl": cumulative})

        # Append current open-position unrealized PnL at current time if
        # there are any open positions (keeps the chart live during the session).
        positions = self.db.query(Position).all()
        if positions:
            unrealized = sum(
                (p.ltp - p.avg_price) * p.qty if p.side == "BUY"
                else (p.avg_price - p.ltp) * p.qty
                for p in positions
            )
            now_minute = datetime.now(timezone.utc).strftime("%H:%M")
            live_pnl = round(cumulative + unrealized, 2)
            if series[-1]["time"] == now_minute and len(series) > 1:
                series[-1]["pnl"] = live_pnl
            else:
                series.append({"time": now_minute, "pnl": live_pnl})

        return series

    def _push_log(self, level: str, strategy_id: Optional[str], message: str) -> None:
        """Append an audit log entry (spec §10.2 — internal side effect only)."""
        append_log(self.db, level, message, strategy_id=strategy_id)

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
        """Create and persist a closed trade record, then update strategy counters."""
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

        # Update strategy counters immediately so the snapshot is consistent.
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if strategy:
            strategy.today_pnl = round(strategy.today_pnl + pnl, 2)
            strategy.trades_today = strategy.trades_today + 1

        self.db.commit()
        return trade

    # -----------------------------------------------------------------------
    # 4.1 GET /trading/snapshot
    # -----------------------------------------------------------------------

    def get_initial_snapshot(self) -> dict:
        account = self._ensure_account()
        strategies = self.db.query(Strategy).all()
        positions = self.db.query(Position).all()
        orders = self.db.query(Order).all()
        trades = self.db.query(Trade).all()
        risk_settings = self._ensure_risk_settings()
        # Spec §10: seed the 10 initial audit entries when logs are empty
        # (idempotent — never appends over existing audit history).
        seed_initial_logs(self.db)
        logs = self.db.query(Log).order_by(Log.time.desc()).limit(200).all()

        # Recompute derived strategy fields before account roll-up.
        today = self._today_utc()
        for s in strategies:
            self._compute_strategy_pnl(s, today)
        self.db.commit()

        self._compute_account_fields(account, positions, strategies)

        return {
            "account": account,
            "strategies": strategies,
            "positions": positions,
            "orders": orders,
            "trades": trades,
            "risk_settings": risk_settings,
            "logs": logs,
            "intraday_series": self._build_intraday_series(),
            "simulated_clock_iso": datetime.now(timezone.utc),
        }

    # -----------------------------------------------------------------------
    # 4.2 GET /trading/account
    # -----------------------------------------------------------------------

    def get_account(self) -> dict:
        account = self._ensure_account()
        positions = self.db.query(Position).all()
        strategies = self.db.query(Strategy).all()

        today = self._today_utc()
        for s in strategies:
            self._compute_strategy_pnl(s, today)
        self.db.commit()

        self._compute_account_fields(account, positions, strategies)
        return {"ok": True, "account": account}

    # -----------------------------------------------------------------------
    # 4.3 POST /trading/tick
    # -----------------------------------------------------------------------

    def tick_simulation(self) -> dict:
        global _last_live_tick_time

        positions = self.db.query(Position).all()
        strategies = self.db.query(Strategy).all()
        account = self._ensure_account()

        is_stale = not account.broker_connected or not account.market_open

        if is_stale:
            stale_seconds = (
                int((datetime.now(timezone.utc) - _last_live_tick_time).total_seconds())
                if _last_live_tick_time
                else 0
            )
        else:
            # Mark-to-market: advance each position's LTP by one simulated tick.
            for pos in positions:
                wave = math.sin(datetime.now().timestamp() * 0.45) * 0.35
                jitter = (random.random() - 0.485) * pos.volatility
                raw_delta = wave * (pos.volatility * 0.4) + jitter
                snapped_ticks = round(raw_delta / pos.tick_size)
                delta = snapped_ticks * pos.tick_size
                pos.ltp = max(pos.tick_size, round((pos.ltp + delta) * 100) / 100)
            self.db.commit()
            _last_live_tick_time = datetime.now(timezone.utc)
            stale_seconds = 0

            # Recompute strategy pnl with fresh LTPs.
            today = self._today_utc()
            for s in strategies:
                self._compute_strategy_pnl(s, today)
            self.db.commit()

        self._compute_account_fields(account, positions, strategies)

        risk = self._ensure_risk_settings()
        daily_loss_limit_breached = account.today_pnl <= -abs(risk.daily_loss_limit)

        # Spec §10 logged-event catalog: daily loss breach stops all active
        # strategies for the day and writes a single ERROR audit entry.
        if daily_loss_limit_breached:
            running = self.db.query(Strategy).filter(Strategy.status == "running").all()
            for s in running:
                s.status = "stopped"
                s.loss_limit_stopped = True
            if running:
                self.db.commit()
                self._push_log(
                    "ERROR", None,
                    f"Daily loss limit breached (₹{account.today_pnl:,.2f} vs "
                    f"-₹{abs(risk.daily_loss_limit):,.2f} limit). "
                    "All active strategies stopped for the day.",
                )

        tick_counter = int(datetime.now(timezone.utc).timestamp())

        return {
            "tick_counter": tick_counter,
            "simulated_clock_iso": datetime.now(timezone.utc),
            "positions": [
                {"id": p.id, "ltp": p.ltp, "strategy_active": True}
                for p in positions
            ],
            "strategies": [
                {"id": s.id, "status": s.status, "today_pnl": s.today_pnl}
                for s in strategies
            ],
            "account": {
                "today_pnl": account.today_pnl,
                "used_margin": account.used_margin,
                "available_margin": account.available_margin,
                "mode": account.mode,
            },
            "intraday_series": self._build_intraday_series(),
            "daily_loss_limit_breached": daily_loss_limit_breached,
            "is_stale_data": is_stale,
            "stale_seconds": stale_seconds,
        }

    # -----------------------------------------------------------------------
    # 4.4 POST /trading/broker/toggle
    # -----------------------------------------------------------------------

    def toggle_broker_connection(self) -> dict:
        account = self._ensure_account()
        account.broker_connected = not account.broker_connected
        self.db.commit()
        status = "restored" if account.broker_connected else "lost"
        if account.broker_connected:
            self._push_log("INFO", None, "Broker connection restored (Kite Connect OMS).")
        else:
            self._push_log(
                "ERROR", None,
                "Broker connection lost! Strategy Start controls locked until connection recovers.",
            )
        return {
            "ok": True,
            "broker_connected": account.broker_connected,
            "message": f"Broker connection {status} (Kite Connect OMS).",
        }

    # -----------------------------------------------------------------------
    # 4.5 POST /trading/feed/toggle-pause
    # -----------------------------------------------------------------------

    def toggle_feed_pause(self) -> dict:
        account = self._ensure_account()
        account.market_open = not account.market_open
        self.db.commit()
        feed_paused = not account.market_open
        msg = "Market feed paused." if feed_paused else "Market feed resumed."
        return {"ok": True, "feed_paused": feed_paused, "message": msg}

    # -----------------------------------------------------------------------
    # 4.6 POST /trading/simulate/loss-breach
    # -----------------------------------------------------------------------

    def simulate_daily_loss_breach(self) -> dict:
        account = self._ensure_account()
        risk = self._ensure_risk_settings()

        if account.today_pnl <= -abs(risk.daily_loss_limit):
            return {
                "ok": False,
                "already_breached": True,
                "today_pnl": account.today_pnl,
                "message": "Daily loss limit already breached.",
            }

        # Inject a loss just beyond the daily limit across strategy records so
        # that all derived computations remain consistent.
        breach_target = -abs(risk.daily_loss_limit) - 1250.0
        strategies = self.db.query(Strategy).all()

        if strategies:
            # Distribute the shortfall uniformly; avoids leaving orphan today_pnl.
            current_total = sum(s.today_pnl for s in strategies)
            shortfall = breach_target - current_total
            share = round(shortfall / len(strategies), 2)
            for s in strategies:
                s.today_pnl = round(s.today_pnl + share, 2)
        else:
            # No strategies — write directly to account (edge case / empty DB).
            account.today_pnl = round(breach_target, 2)

        self.db.commit()

        # Recompute account from updated strategy values.
        positions = self.db.query(Position).all()
        strategies = self.db.query(Strategy).all()
        self._compute_account_fields(account, positions, strategies)

        # Stop all active strategies for the day and audit the breach (§10).
        running = self.db.query(Strategy).filter(Strategy.status == "running").all()
        for s in running:
            s.status = "stopped"
            s.loss_limit_stopped = True
        self.db.commit()

        self._push_log(
            "ERROR", None,
            f"Daily loss limit breached (₹{account.today_pnl:,.2f} vs "
            f"-₹{abs(risk.daily_loss_limit):,.2f} limit). "
            "All active strategies stopped for the day.",
        )

        return {
            "ok": True,
            "already_breached": False,
            "today_pnl": account.today_pnl,
        }

    # -----------------------------------------------------------------------
    # 4.7 POST /trading/reset-snapshot
    # -----------------------------------------------------------------------

    def reset_simulation_snapshot(self) -> dict:
        """
        Reset simulation state to initial seed:
        - Delete all positions, orders, trades, and logs.
        - Restore account to default capital / flags.
        - Restore all strategies to stopped / paper / zero pnl.
        - Restore risk settings to defaults.
        """
        global _last_live_tick_time
        _last_live_tick_time = None

        self.db.query(Log).delete()
        self.db.query(Trade).delete()
        self.db.query(Order).delete()
        self.db.query(Position).delete()

        # Reset strategies to initial state.
        strategies = self.db.query(Strategy).all()
        for s in strategies:
            s.status = "stopped"
            s.mode = "paper"
            s.today_pnl = 0.0
            s.trades_today = 0
            s.loss_limit_stopped = False
            s.error_message = None

        # Reset account.
        account = self._ensure_account()
        account.capital = 2500000.0
        account.used_margin = 0.0
        account.available_margin = 2500000.0
        account.today_pnl = 0.0
        account.mode = "paper"
        account.broker_connected = True
        account.market_open = True

        # Reset risk settings to defaults.
        risk = self._ensure_risk_settings()
        risk.daily_loss_limit = 35000.0
        risk.max_capital_per_strategy = 600000.0
        risk.max_open_positions = 6
        risk.max_order_qty = 500

        self.db.commit()

        # Spec §10: reset restores the initial seed state, which includes the
        # 10 seed audit entries (replaces the previous single "reset" entry).
        seed_initial_logs(self.db)

        return {"ok": True, "snapshot": self.get_initial_snapshot()}

    # -----------------------------------------------------------------------
    # Strategy lifecycle
    # -----------------------------------------------------------------------

    def start_strategy(self, strategy_id: str) -> dict:
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy:
            return {"ok": False, "allowed": False, "reason": "Strategy not found."}

        # Pre-check 1: broker must be connected
        account = self._ensure_account()
        if not account.broker_connected:
            return {
                "ok": False,
                "allowed": False,
                "reason": "Broker disconnected — reconnect broker before starting strategies.",
            }

        # Pre-check 2: daily loss limit must not be breached
        risk = self._ensure_risk_settings()
        if account.today_pnl <= -abs(risk.daily_loss_limit):
            return {
                "ok": False,
                "allowed": False,
                "reason": "Daily loss limit breached — strategy start is disabled for the remainder of the session.",
            }

        # Pre-check 3: strategy must not be in error state
        if strategy.status == "error":
            return {
                "ok": False,
                "allowed": False,
                "reason": "Strategy is in Error state — acknowledge the error before starting.",
            }

        strategy.status = "running"
        strategy.loss_limit_stopped = False
        self.db.commit()
        self._push_log(
            "INFO", strategy_id,
            f'Strategy "{strategy.name}" started in {strategy.mode.upper()} mode.',
        )
        return {
            "ok": True,
            "strategyId": strategy_id,
            "status": "running",
            "mode": strategy.mode,
            "message": f'Strategy "{strategy.name}" started in {strategy.mode.upper()} mode.',
        }

    def pause_strategy(self, strategy_id: str) -> dict:
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy or strategy.status != "running":
            return {
                "ok": True,
                "strategyId": strategy_id,
                "status": strategy.status if strategy else None,
                "message": "No-op.",
            }
        strategy.status = "paused"
        self.db.commit()
        self._push_log("INFO", strategy_id, f'Strategy "{strategy.name}" paused by operator.')
        return {
            "ok": True,
            "strategyId": strategy_id,
            "status": "paused",
            "message": f'Strategy "{strategy.name}" paused by operator.',
        }

    def stop_strategy(self, strategy_id: str) -> dict:
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy:
            return {"ok": True, "strategyId": strategy_id, "status": None, "message": "No-op."}
        strategy.status = "stopped"
        self.db.commit()
        self._push_log("INFO", strategy_id, f'Strategy "{strategy.name}" stopped by operator.')
        return {
            "ok": True,
            "strategyId": strategy_id,
            "status": "stopped",
            "message": f'Strategy "{strategy.name}" stopped by operator.',
        }

    def acknowledge_strategy_error(self, strategy_id: str) -> dict:
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy or strategy.status != "error":
            return {
                "ok": True,
                "strategyId": strategy_id,
                "status": strategy.status if strategy else None,
                "message": "No-op.",
            }
        prev_error = strategy.error_message or "fault cleared"
        strategy.status = "stopped"
        strategy.error_message = None
        self.db.commit()
        self._push_log(
            "INFO", strategy_id,
            f'Error acknowledged on "{strategy.name}" ({prev_error}). Status set to Stopped.',
        )
        return {
            "ok": True,
            "strategyId": strategy_id,
            "status": "stopped",
            "errorMessage": None,
            "message": f'Error acknowledged on "{strategy.name}". Status set to Stopped.',
        }

    def set_strategy_mode(self, strategy_id: str, next_mode: str) -> dict:
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy or strategy.mode == next_mode:
            return {
                "ok": True,
                "strategyId": strategy_id,
                "mode": strategy.mode if strategy else None,
                "message": "No-op.",
            }
        old_mode = strategy.mode
        strategy.mode = next_mode
        self.db.commit()
        all_strategies = self.db.query(Strategy).all()
        account_mode = "live" if any(s.mode == "live" for s in all_strategies) else "paper"
        level = "WARNING" if next_mode == "live" else "INFO"
        self._push_log(
            level, strategy_id,
            f'Strategy "{strategy.name}" trading mode switched from {old_mode.upper()} to {next_mode.upper()}.',
        )
        return {
            "ok": True,
            "strategyId": strategy_id,
            "mode": next_mode,
            "accountMode": account_mode,
            "message": f'Strategy "{strategy.name}" is now set to {next_mode.upper()} execution.',
        }

    def update_strategy_capital(self, strategy_id: str, next_capital: float) -> dict:
        if not isinstance(next_capital, (int, float)) or next_capital <= 0:
            return {"ok": False, "error": "nextCapital must be a positive number."}

        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy:
            return {"ok": False, "error": "Strategy not found."}

        risk = self._ensure_risk_settings()
        if next_capital > risk.max_capital_per_strategy:
            limit = risk.max_capital_per_strategy
            return {
                "ok": False,
                "error": (
                    f"Allocated capital (₹{next_capital:,.0f}) exceeds the configured "
                    f"Maximum Capital per Strategy limit (₹{limit:,.0f})."
                ),
            }

        account = self._ensure_account()
        other_strategies = self.db.query(Strategy).filter(Strategy.id != strategy_id).all()
        other_total = sum(s.allocated_capital for s in other_strategies)
        total_after = other_total + next_capital
        if total_after > account.capital:
            available = max(0.0, account.capital - other_total)
            return {
                "ok": False,
                "error": (
                    f"Total allocated capital across all strategies (₹{total_after:,.0f}) "
                    f"cannot exceed total account capital (₹{account.capital:,.0f}). "
                    f"Maximum available for this strategy is ₹{available:,.0f}."
                ),
            }

        strategy.allocated_capital = next_capital
        self.db.commit()
        self._push_log(
            "INFO", strategy_id,
            f'Allocated capital for "{strategy.name}" updated to ₹{next_capital:,.2f}.',
        )
        return {
            "ok": True,
            "strategyId": strategy_id,
            "allocatedCapital": next_capital,
            "message": f'Allocated capital for "{strategy.name}" updated to ₹{next_capital:,.0f}.',
        }

    # -----------------------------------------------------------------------
    # Position & order actions
    # -----------------------------------------------------------------------

    def square_off_position(self, position_id: str) -> dict:
        """
        Square off an open position atomically (spec 6.2):
        1. Compute realized PnL at current LTP.
        2. Create a closing Order record (opposite side, MARKET, executed).
        3. Create a closed Trade record.
        4. Delete the Position row.
        5. Commit everything in one shot, then recompute account margins / todayPnl.
        """
        pos = self.db.query(Position).filter(Position.id == position_id).first()
        if not pos:
            return {"ok": False, "code": "NOT_FOUND", "message": "Position not found."}

        exit_price = pos.ltp
        realized_pnl = round(
            (exit_price - pos.avg_price) * pos.qty if pos.side == "BUY"
            else (pos.avg_price - exit_price) * pos.qty,
            2,
        )

        # Capture values before the position is deleted.
        strategy_id = pos.strategy_id
        symbol = pos.symbol
        side = pos.side
        qty = pos.qty
        entry_time = pos.entry_time
        avg_price = pos.avg_price

        # 2. Build closing order (not yet committed).
        closing_order = Order(
            id=self._new_id("ORD"),
            time=datetime.now(timezone.utc),
            strategy_id=strategy_id,
            symbol=symbol,
            side="SELL" if side == "BUY" else "BUY",
            type="MARKET",
            qty=qty,
            price=exit_price,
            status="executed",
        )
        self.db.add(closing_order)

        # 3. Build closed trade record.
        pnl = round(
            (exit_price - avg_price) * qty if side == "BUY"
            else (avg_price - exit_price) * qty,
            2,
        )
        trade = Trade(
            id=self._new_id("TRD"),
            strategy_id=strategy_id,
            symbol=symbol,
            side=side,
            qty=qty,
            entry_time=entry_time,
            entry_price=avg_price,
            exit_time=datetime.now(timezone.utc),
            exit_price=exit_price,
            pnl=pnl,
        )
        self.db.add(trade)

        # Update strategy counters in-session (before commit).
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if strategy:
            strategy.today_pnl = round(strategy.today_pnl + pnl, 2)
            strategy.trades_today = strategy.trades_today + 1

        # 4. Remove the open position.
        self.db.delete(pos)

        # Single atomic commit covering order + trade + position deletion.
        self.db.commit()

        # 5. Recompute account fields with the now-updated DB state.
        account = self._ensure_account()
        remaining_positions = self.db.query(Position).all()
        all_strategies = self.db.query(Strategy).all()
        today = self._today_utc()
        for s in all_strategies:
            self._compute_strategy_pnl(s, today)
        self.db.commit()
        self._compute_account_fields(account, remaining_positions, all_strategies)

        sign = "+" if realized_pnl >= 0 else ""
        self._push_log(
            "INFO", strategy_id,
            f"Squared off {symbol} ({side} {qty} qty @ ₹{exit_price:,.2f}). "
            f"Realized P&L: {sign}₹{realized_pnl:,.2f}.",
        )

        return {
            "ok": True,
            "positionId": position_id,
            "symbol": symbol,
            "side": side,
            "qty": qty,
            "exitPrice": exit_price,
            "realizedPnl": realized_pnl,
            "closingOrderId": closing_order.id,
            "tradeId": trade.id,
            "message": (
                f"Squared off {symbol} ({side} {qty} qty @ ₹{exit_price:,.2f}). "
                f"Realized P&L: {sign}₹{realized_pnl:,.2f}."
            ),
        }

    def cancel_open_order(self, order_id: str) -> dict:
        order = self.db.query(Order).filter(Order.id == order_id).first()
        if not order:
            return {"ok": False, "code": "NOT_FOUND", "message": "Order not found."}
        if order.status != "open":
            return {"ok": False, "code": "NOT_CANCELLABLE", "message": "Only open orders can be cancelled."}
        order.status = "cancelled"
        self.db.commit()
        self._push_log(
            "INFO", order.strategy_id,
            f"Cancelled open {order.type} order {order.id} "
            f"({order.symbol} {order.side} {order.qty} qty @ ₹{order.price:,.2f}).",
        )
        return {
            "ok": True,
            "orderId": order_id,
            "status": order.status,
            "symbol": order.symbol,
            "message": f"Order {order_id} for {order.symbol} cancelled.",
        }

    def submit_simulated_order(self, order_data: dict) -> dict:
        """
        Submit a simulated order.

        MARKET orders execute immediately:
          - If a matching open position exists (opposite side, same symbol+strategy),
            the position is closed and a Trade record is created.
          - Otherwise the order is recorded as executed (entry order).

        LIMIT / SL orders are stored as open and require explicit cancellation or
        a future fill event (Phase 2).
        """
        qty = order_data.get("qty", 0)
        risk = self._ensure_risk_settings()

        strategy_id = order_data.get("strategy_id", "")
        symbol = order_data.get("symbol", "")
        side = order_data.get("side", "")
        order_type = order_data.get("type", "LIMIT")
        price = order_data.get("price", 0.0)

        # Validation 1: qty > 0  (pydantic also enforces this, but guard here too)
        if qty > risk.max_order_qty:
            rejected_order = Order(
                id=self._new_id("ORD"),
                time=datetime.now(timezone.utc),
                strategy_id=strategy_id,
                symbol=symbol,
                side=side,
                type=order_type,
                qty=qty,
                price=price,
                status="rejected",
                reason="Qty limit",
            )
            self.db.add(rejected_order)
            self.db.commit()
            self._push_log(
                "WARNING", strategy_id,
                f"Order {rejected_order.id} ({symbol} {side} {qty} qty) rejected: "
                f"Qty limit (max {risk.max_order_qty}).",
            )
            return {
                "ok": False,
                "orderId": rejected_order.id,
                "status": "rejected",
                "reason": "Qty limit",
                "message": f"{symbol} ({qty} qty) exceeded max order quantity (max {risk.max_order_qty}).",
            }

        # Validation 2: max open positions — only blocks a MARKET order that would
        # open a NEW position (i.e. no opposite-side position to close exists).
        if order_type == "MARKET":
            opposite_side = "SELL" if side == "BUY" else "BUY"
            closing_target = (
                self.db.query(Position)
                .filter(
                    Position.strategy_id == strategy_id,
                    Position.symbol == symbol,
                    Position.side == opposite_side,
                )
                .first()
            )
            if closing_target is None:
                # This is an entry order — check the position cap.
                open_count = self.db.query(func.count(Position.id)).scalar()
                if open_count >= risk.max_open_positions:
                    rejected_order = Order(
                        id=self._new_id("ORD"),
                        time=datetime.now(timezone.utc),
                        strategy_id=strategy_id,
                        symbol=symbol,
                        side=side,
                        type=order_type,
                        qty=qty,
                        price=price,
                        status="rejected",
                        reason="Max open positions limit reached",
                    )
                    self.db.add(rejected_order)
                    self.db.commit()
                    self._push_log(
                        "WARNING", strategy_id,
                        f"Order {rejected_order.id} ({symbol} {side} {qty} qty) rejected: "
                        f"Max open positions limit reached (max {risk.max_open_positions}).",
                    )
                    return {
                        "ok": False,
                        "orderId": rejected_order.id,
                        "status": "rejected",
                        "reason": "Max open positions limit reached",
                        "message": f"Cannot open new position: {open_count}/{risk.max_open_positions} positions open.",
                    }

        # Persist the order as "open" initially.
        order = Order(
            id=self._new_id("ORD"),
            time=datetime.now(timezone.utc),
            strategy_id=strategy_id,
            symbol=symbol,
            side=side,
            type=order_type,
            qty=qty,
            price=price,
            status="open",
        )
        self.db.add(order)
        self.db.commit()

        # ------------------------------------------------------------------ #
        # MARKET order — execute immediately                                  #
        # ------------------------------------------------------------------ #
        if order_type == "MARKET":
            opposite_side = "SELL" if side == "BUY" else "BUY"
            existing_pos = (
                self.db.query(Position)
                .filter(
                    Position.strategy_id == strategy_id,
                    Position.symbol == symbol,
                    Position.side == opposite_side,
                )
                .first()
            )

            position_id: Optional[str] = None

            if existing_pos:
                # Closing an existing position.
                close_qty = min(qty, existing_pos.qty)
                trade = self._record_trade(
                    strategy_id=strategy_id,
                    symbol=symbol,
                    side=existing_pos.side,
                    qty=close_qty,
                    entry_time=existing_pos.entry_time,
                    entry_price=existing_pos.avg_price,
                    exit_price=price,
                )
                if close_qty >= existing_pos.qty:
                    self.db.delete(existing_pos)
                else:
                    existing_pos.qty -= close_qty
                self.db.commit()
                self._push_log(
                    "INFO", strategy_id,
                    f"Order {order.id} executed: closed {close_qty} {symbol} @ ₹{price:,.2f}.",
                )
            else:
                # Entry order — open a new position.
                new_pos = Position(
                    id=self._new_id("POS"),
                    symbol=symbol,
                    strategy_id=strategy_id,
                    side=side,
                    qty=qty,
                    avg_price=price,
                    ltp=price,
                    entry_time=datetime.now(timezone.utc),
                )
                self.db.add(new_pos)
                self.db.commit()
                position_id = new_pos.id
                self._push_log(
                    "INFO", strategy_id,
                    f"Order {order.id} executed: opened {side} {qty} {symbol} @ ₹{price:,.2f}.",
                )

            order.status = "executed"
            self.db.commit()

            # Recompute account margins so the snapshot stays fresh.
            account = self._ensure_account()
            remaining_positions = self.db.query(Position).all()
            all_strategies = self.db.query(Strategy).all()
            today = self._today_utc()
            for s in all_strategies:
                self._compute_strategy_pnl(s, today)
            self.db.commit()
            self._compute_account_fields(account, remaining_positions, all_strategies)

            return {
                "ok": True,
                "orderId": order.id,
                "status": "executed",
                "positionId": position_id,
                "message": f"{symbol} {side} {qty} qty executed at ₹{price:,.2f}.",
            }

        # ------------------------------------------------------------------ #
        # LIMIT / SL — stored as open, nothing else to do now                #
        # ------------------------------------------------------------------ #
        self._push_log(
            "INFO", strategy_id,
            f"Placed open {order_type} order {order.id} "
            f"({symbol} {side} {qty} qty @ ₹{price:,.2f}).",
        )
        return {
            "ok": True,
            "orderId": order.id,
            "status": "open",
            "message": f"{order.id}: {symbol} {side} {qty} qty added to Open Orders.",
        }

    # -----------------------------------------------------------------------
    # Risk settings
    # -----------------------------------------------------------------------

    def save_risk_settings(self, settings: dict) -> dict:
        risk = self._ensure_risk_settings()
        risk.daily_loss_limit = settings.get("daily_loss_limit", risk.daily_loss_limit)
        risk.max_capital_per_strategy = settings.get("max_capital_per_strategy", risk.max_capital_per_strategy)
        risk.max_open_positions = settings.get("max_open_positions", risk.max_open_positions)
        risk.max_order_qty = settings.get("max_order_qty", risk.max_order_qty)
        self.db.commit()

        # Spec §10 logged-event catalog: risk settings save writes an INFO
        # audit entry, plus an ERROR entry if the new limit is already breached.
        account = self._ensure_account()
        today_pnl = account.today_pnl
        if today_pnl <= -abs(risk.daily_loss_limit):
            running = self.db.query(Strategy).filter(Strategy.status == "running").all()
            for s in running:
                s.status = "stopped"
                s.loss_limit_stopped = True
            self.db.commit()
            self._push_log(
                "ERROR", None,
                f"Updated daily loss limit (₹{risk.daily_loss_limit:,.2f}) immediately breached "
                f"by current P&L (₹{today_pnl:,.2f}). All strategies stopped.",
            )

        self._push_log(
            "INFO", None,
            f"Risk limits saved — Daily Loss: ₹{risk.daily_loss_limit:,.2f}, "
            f"Max Strategy Capital: ₹{risk.max_capital_per_strategy:,.2f}, "
            f"Max Open Positions: {risk.max_open_positions}, "
            f"Max Order Qty: {risk.max_order_qty}.",
        )
        return {
            "ok": True,
            "errors": {},
            "message": "Updated risk parameters are active immediately across all strategies.",
        }
