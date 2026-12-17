"""Service layer for Section 5 — Strategies."""

from sqlalchemy.orm import Session

from app.models.account_base import AccountBase
from app.models.log import Log
from app.models.risk_setting import RiskSetting
from app.models.strategy import Strategy


class StrategiesService:
    def __init__(self, db: Session):
        self.db = db

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _push_log(self, level: str, strategy_id, message: str) -> None:
        from datetime import timezone, datetime
        import uuid
        entry = Log(
            id=f"LOG-{uuid.uuid4().hex[:8].upper()}",
            level=level,
            strategy_id=strategy_id,
            message=message,
            time=datetime.now(timezone.utc),
        )
        self.db.add(entry)
        self.db.commit()

    def _strategy_to_dict(self, s: Strategy) -> dict:
        return {
            "id": s.id,
            "name": s.name,
            "description": s.description,
            "instruments": s.instruments or [],
            "timeframe": s.timeframe,
            "mode": s.mode,
            "status": s.status,
            "lossLimitStopped": s.loss_limit_stopped,
            "allocatedCapital": s.allocated_capital,
            "todayPnl": s.today_pnl,
            "tradesToday": s.trades_today,
            "errorMessage": s.error_message,
            "params": s.params,
        }

    # ------------------------------------------------------------------
    # 5.1 GET /strategies
    # ------------------------------------------------------------------

    def list_strategies(self, status: str = None, mode: str = None) -> dict:
        query = self.db.query(Strategy)
        if status:
            query = query.filter(Strategy.status == status)
        if mode:
            query = query.filter(Strategy.mode == mode)
        strategies = query.all()
        return {
            "ok": True,
            "strategies": [self._strategy_to_dict(s) for s in strategies],
            "count": len(strategies),
        }

    # ------------------------------------------------------------------
    # 5.2 GET /strategies/:strategyId
    # ------------------------------------------------------------------

    def get_strategy(self, strategy_id: str) -> dict:
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy:
            return {"ok": False, "code": "NOT_FOUND", "message": "Strategy not found."}
        return {"ok": True, "strategy": self._strategy_to_dict(strategy)}

    # ------------------------------------------------------------------
    # 5.3 POST /strategies/:strategyId/start
    # ------------------------------------------------------------------

    def start_strategy(self, strategy_id: str) -> dict:
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy:
            return {"ok": False, "allowed": False, "reason": "Strategy not found."}

        # Pre-check 1: broker must be connected
        account = self.db.query(AccountBase).first()
        if not account or not account.broker_connected:
            return {
                "ok": False,
                "allowed": False,
                "reason": "Broker disconnected — reconnect broker before starting strategies.",
            }

        # Pre-check 2: daily loss limit must not be breached
        risk = self.db.query(RiskSetting).first()
        if risk and account and account.today_pnl <= -abs(risk.daily_loss_limit):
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

    # ------------------------------------------------------------------
    # 5.4 POST /strategies/:strategyId/pause
    # ------------------------------------------------------------------

    def pause_strategy(self, strategy_id: str) -> dict:
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy or strategy.status != "running":
            return {"ok": True, "strategyId": strategy_id, "status": strategy.status if strategy else None, "message": "No-op."}

        strategy.status = "paused"
        self.db.commit()

        self._push_log("INFO", strategy_id, f'Strategy "{strategy.name}" new signal entries paused.')
        return {
            "ok": True,
            "strategyId": strategy_id,
            "status": "paused",
            "message": f'Strategy "{strategy.name}" new signal entries paused.',
        }

    # ------------------------------------------------------------------
    # 5.5 POST /strategies/:strategyId/stop
    # ------------------------------------------------------------------

    def stop_strategy(self, strategy_id: str) -> dict:
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy:
            return {"ok": True, "strategyId": strategy_id, "status": None, "message": "No-op."}

        strategy.status = "stopped"
        self.db.commit()

        self._push_log("INFO", strategy_id, f'Strategy "{strategy.name}" has been stopped.')
        return {
            "ok": True,
            "strategyId": strategy_id,
            "status": "stopped",
            "message": f'Strategy "{strategy.name}" has been stopped.',
        }

    # ------------------------------------------------------------------
    # 5.6 POST /strategies/:strategyId/acknowledge-error
    # ------------------------------------------------------------------

    def acknowledge_strategy_error(self, strategy_id: str) -> dict:
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy or strategy.status != "error":
            return {"ok": True, "strategyId": strategy_id, "status": strategy.status if strategy else None, "message": "No-op."}

        strategy.status = "stopped"
        strategy.error_message = None
        self.db.commit()

        self._push_log(
            "INFO", strategy_id,
            f'Error acknowledged on "{strategy.name}". Status set to Stopped.',
        )
        return {
            "ok": True,
            "strategyId": strategy_id,
            "status": "stopped",
            "errorMessage": None,
            "message": f'Error acknowledged on "{strategy.name}". Status set to Stopped.',
        }

    # ------------------------------------------------------------------
    # 5.7 POST /strategies/:strategyId/mode
    # ------------------------------------------------------------------

    def set_strategy_mode(self, strategy_id: str, next_mode: str) -> dict:
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy or strategy.mode == next_mode:
            return {"ok": True, "strategyId": strategy_id, "mode": strategy.mode if strategy else None, "message": "No-op."}

        strategy.mode = next_mode
        self.db.commit()

        # Derive account mode: live if any strategy is live
        all_strategies = self.db.query(Strategy).all()
        account_mode = "live" if any(s.mode == "live" for s in all_strategies) else "paper"

        level = "WARNING" if next_mode == "live" else "INFO"
        self._push_log(
            level, strategy_id,
            f'Strategy "{strategy.name}" mode switched to {next_mode.upper()}.',
        )
        return {
            "ok": True,
            "strategyId": strategy_id,
            "mode": next_mode,
            "accountMode": account_mode,
            "message": f'Strategy "{strategy.name}" is now set to {next_mode.upper()} execution.',
        }

    # ------------------------------------------------------------------
    # 5.8 POST /strategies/:strategyId/capital
    # ------------------------------------------------------------------

    def update_strategy_capital(self, strategy_id: str, next_capital: float) -> dict:
        if not isinstance(next_capital, (int, float)) or next_capital <= 0:
            return {"ok": False, "error": "nextCapital must be a positive number."}

        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy:
            return {"ok": False, "error": "Strategy not found."}

        risk = self.db.query(RiskSetting).first()
        if risk and next_capital > risk.max_capital_per_strategy:
            limit = risk.max_capital_per_strategy
            return {
                "ok": False,
                "error": (
                    f"Allocated capital (₹{next_capital:,.0f}) exceeds the configured "
                    f"Maximum Capital per Strategy limit (₹{limit:,.0f})."
                ),
            }

        # Check total capital constraint
        account = self.db.query(AccountBase).first()
        if account:
            other_total = (
                self.db.query(Strategy)
                .filter(Strategy.id != strategy_id)
                .all()
            )
            total_after = sum(s.allocated_capital for s in other_total) + next_capital
            if total_after > account.capital:
                available = account.capital - sum(s.allocated_capital for s in other_total)
                return {
                    "ok": False,
                    "error": (
                        f"Total allocated capital across all strategies (₹{total_after:,.0f}) "
                        f"cannot exceed total account capital (₹{account.capital:,.0f}). "
                        f"Maximum available for this strategy is ₹{max(available, 0):,.0f}."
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
