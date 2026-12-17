"""Risk management service - business logic for risk endpoints."""

import uuid
from datetime import datetime, timezone
from typing import List, Optional

from app.models.account_base import AccountBase
from app.models.log import Log
from app.models.position import Position
from app.models.risk_setting import RiskSetting
from app.models.strategy import Strategy


class RiskService:
    def __init__(self, db):
        self.db = db

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _append_log(self, level: str, message: str, strategy_id: Optional[str] = None):
        """Write an audit log entry."""
        log = Log(
            id=f"LOG-{uuid.uuid4().hex[:8].upper()}",
            time=datetime.now(timezone.utc),
            level=level,
            strategy_id=strategy_id,
            message=message,
        )
        self.db.add(log)

    def _get_account(self) -> Optional[AccountBase]:
        return self.db.query(AccountBase).first()

    # ------------------------------------------------------------------
    # 7.1  GET /risk/settings
    # ------------------------------------------------------------------

    def get_risk_settings(self):
        """Return current risk settings."""
        risk = self.db.query(RiskSetting).first()
        if not risk:
            return {
                "ok": True,
                "riskSettings": {
                    "dailyLossLimit": 35000,
                    "maxCapitalPerStrategy": 600000,
                    "maxOpenPositions": 6,
                    "maxOrderQty": 500,
                },
            }
        return {
            "ok": True,
            "riskSettings": {
                "dailyLossLimit": risk.daily_loss_limit,
                "maxCapitalPerStrategy": risk.max_capital_per_strategy,
                "maxOpenPositions": risk.max_open_positions,
                "maxOrderQty": risk.max_order_qty,
            },
        }

    # ------------------------------------------------------------------
    # 7.2  POST /risk/settings
    # ------------------------------------------------------------------

    def save_risk_settings(self, settings: dict):
        """Save risk settings with full spec validation and side effects."""
        errors = {}

        daily_loss = settings.get("daily_loss_limit")
        max_cap = settings.get("max_capital_per_strategy")
        max_pos = settings.get("max_open_positions")
        max_qty = settings.get("max_order_qty")

        # --- Basic type/range validation ---------------------------------
        if not daily_loss or daily_loss <= 0:
            errors["dailyLossLimit"] = "Daily loss limit must be a positive currency value."

        if not max_cap or max_cap <= 0:
            errors["maxCapitalPerStrategy"] = "Maximum capital per strategy must be greater than ₹0.00."

        if not max_pos or not isinstance(max_pos, int) or max_pos < 1 or max_pos > 100:
            errors["maxOpenPositions"] = "Maximum open positions must be a whole number between 1 and 100."

        if not max_qty or not isinstance(max_qty, int) or max_qty < 1:
            errors["maxOrderQty"] = "Maximum order quantity must be a whole number greater than 0."

        if errors:
            return {"ok": False, "errors": errors}

        # --- Cross-entity validation: dailyLossLimit vs account.capital --
        account = self._get_account()
        account_capital = float(account.capital) if account else 0.0

        if account_capital > 0 and daily_loss > account_capital:
            # Format Indian-style lakhs: ₹25,00,000
            cap_fmt = f"₹{account_capital:,.0f}"
            errors["dailyLossLimit"] = (
                f"Daily loss limit cannot exceed total account capital ({cap_fmt})."
            )

        # --- Cross-entity validation: maxCapitalPerStrategy vs strategies -
        offending = (
            self.db.query(Strategy)
            .filter(
                Strategy.allocated_capital > max_cap,
                Strategy.status != "stopped",
            )
            .first()
        )
        if offending:
            limit_fmt = f"₹{max_cap:,.0f}"
            alloc_fmt = f"₹{offending.allocated_capital:,.0f}"
            errors["maxCapitalPerStrategy"] = (
                f'Cannot save limit of {limit_fmt}: "{offending.name}" currently has '
                f"{alloc_fmt} allocated. Reduce strategy capital first or set a limit "
                f"≥ {alloc_fmt}."
            )

        if errors:
            return {"ok": False, "errors": errors}

        # --- Persist -------------------------------------------------
        risk = self.db.query(RiskSetting).first()
        if not risk:
            risk = RiskSetting()
            self.db.add(risk)

        risk.daily_loss_limit = daily_loss
        risk.max_capital_per_strategy = max_cap
        risk.max_open_positions = max_pos
        risk.max_order_qty = max_qty

        # --- Side effect: breach check on save ------------------------
        today_pnl = float(account.today_pnl) if account else 0.0
        loss_breached = today_pnl <= -daily_loss

        if loss_breached:
            running = (
                self.db.query(Strategy)
                .filter(Strategy.status == "running")
                .all()
            )
            for strat in running:
                strat.status = "stopped"
                strat.loss_limit_stopped = True
            self._append_log(
                level="ERROR",
                message=(
                    f"Daily loss limit breached on settings save. "
                    f"todayPnl=₹{today_pnl:,.2f}, limit=₹{daily_loss:,.2f}. "
                    f"All running strategies stopped."
                ),
            )

        # --- Side effect: INFO log of saved values --------------------
        self._append_log(
            level="INFO",
            message=(
                f"Risk settings updated — "
                f"dailyLossLimit=₹{daily_loss:,.2f}, "
                f"maxCapitalPerStrategy=₹{max_cap:,.2f}, "
                f"maxOpenPositions={max_pos}, "
                f"maxOrderQty={max_qty}."
            ),
        )

        self.db.commit()

        # --- Warning: position limit already reached ------------------
        open_count = self.db.query(Position).count()
        if open_count >= max_pos:
            return {
                "ok": True,
                "errors": {},
                "message": "Risk Settings Saved — Position Limit Reached",
                "warning": (
                    f"Active open positions ({open_count}) meets/exceeds "
                    f"configured max ({max_pos})."
                ),
            }

        return {
            "ok": True,
            "errors": {},
            "message": "Updated risk parameters are active immediately across all strategies.",
        }

    # ------------------------------------------------------------------
    # 7.3  POST /risk/validate/daily-loss-limit
    # ------------------------------------------------------------------

    def is_daily_loss_limit_breached(self, today_pnl: float, risk_settings: dict):
        """Check if daily loss limit is breached."""
        limit = abs(float(risk_settings.get("daily_loss_limit", 0)) or 0)
        if limit <= 0:
            return {"breached": False}
        return {"breached": float(today_pnl) <= -limit}

    # ------------------------------------------------------------------
    # 7.4  POST /risk/validate/max-open-positions
    # ------------------------------------------------------------------

    def is_max_open_positions_reached(self, open_positions_count: int, risk_settings: dict):
        """Check if max open positions limit is reached."""
        max_pos = int(risk_settings.get("max_open_positions", 0) or 0)
        if max_pos <= 0:
            return {"reached": False}
        return {"reached": open_positions_count >= max_pos}

    # ------------------------------------------------------------------
    # 7.5  POST /risk/validate/order
    # ------------------------------------------------------------------

    def validate_order(self, order_draft: dict, risk_settings: dict):
        """Validate order qty against risk settings."""
        qty = float(order_draft.get("qty", 0) or 0)
        max_qty = float(risk_settings.get("max_order_qty", 0) or 0)

        if qty <= 0:
            return {"valid": False, "reason": "Invalid order quantity"}
        if max_qty > 0 and qty > max_qty:
            return {"valid": False, "reason": "Qty limit"}
        return {"valid": True, "reason": None}

    # ------------------------------------------------------------------
    # 7.6  POST /risk/validate/strategy-capital
    # ------------------------------------------------------------------

    def validate_strategy_capital(
        self,
        allocated_capital: float,
        risk_settings: dict,
        strategies: List[dict] = [],
        strategy_id: Optional[str] = None,
        account_capital: Optional[float] = None,
    ):
        """Validate strategy capital allocation."""
        try:
            numeric_cap = float(allocated_capital)
        except (TypeError, ValueError):
            return {"valid": False, "error": "Allocated capital must be greater than ₹0.00."}

        if not numeric_cap or numeric_cap <= 0:
            return {"valid": False, "error": "Allocated capital must be greater than ₹0.00."}

        max_cap = float(risk_settings.get("max_capital_per_strategy", 0) or 0)
        if max_cap > 0 and numeric_cap > max_cap:
            return {
                "valid": False,
                "error": (
                    f"Allocated capital (₹{numeric_cap:,.2f}) exceeds the configured "
                    f"Maximum Capital per Strategy limit (₹{max_cap:,.2f})."
                ),
            }

        if account_capital and float(account_capital) > 0:
            other_total = sum(
                float(s.get("allocatedCapital", 0) or 0)
                for s in strategies
                if s.get("id") != strategy_id
            )
            proposed_aggregate = other_total + numeric_cap
            if proposed_aggregate > float(account_capital):
                remaining = max(0, float(account_capital) - other_total)
                return {
                    "valid": False,
                    "error": (
                        f"Total allocated capital across all strategies "
                        f"(₹{proposed_aggregate:,.2f}) cannot exceed total account capital "
                        f"(₹{float(account_capital):,.2f}). Maximum available for this "
                        f"strategy is ₹{remaining:,.2f}."
                    ),
                }

        return {"valid": True, "error": None}

    # ------------------------------------------------------------------
    # 7.7  POST /risk/validate/can-start-strategy
    # ------------------------------------------------------------------

    def can_start_strategy(self, strategy: dict, broker_connected: bool, daily_loss_breached: bool):
        """Check if a strategy is allowed to start."""
        if not broker_connected:
            return {
                "allowed": False,
                "reason": "Broker disconnected — reconnect broker before starting strategies.",
            }
        if daily_loss_breached:
            return {
                "allowed": False,
                "reason": "Daily loss limit breached — strategy start is disabled for the remainder of the session.",
            }
        if strategy.get("status") == "error":
            return {
                "allowed": False,
                "reason": "Strategy is in Error state — acknowledge the error before starting.",
            }
        return {"allowed": True, "reason": None}

    # ------------------------------------------------------------------
    # 7.8  POST /risk/metrics
    # ------------------------------------------------------------------

    def compute_risk_usage_metrics(
        self,
        today_pnl: float,
        positions: List[dict],
        strategies: List[dict],
        account_capital: float,
        risk_settings: dict,
    ):
        """Compute risk usage metrics for display."""
        loss_amount = abs(today_pnl) if today_pnl < 0 else 0
        daily_loss_limit = float(risk_settings.get("daily_loss_limit", 1) or 1)
        daily_loss_pct = min(100, (loss_amount / daily_loss_limit) * 100)

        open_pos_count = len(positions)
        max_pos = int(risk_settings.get("max_open_positions", 1) or 1)
        open_pos_pct = min(100, (open_pos_count / max_pos) * 100)

        total_allocated = sum(float(s.get("allocatedCapital", 0) or 0) for s in strategies)
        numeric_account_cap = float(account_capital) or 0
        unallocated_capital = max(0, numeric_account_cap - total_allocated)
        highest_strategy_capital = max(
            [float(s.get("allocatedCapital", 0) or 0) for s in strategies] or [0]
        )
        max_cap_per_strategy = float(risk_settings.get("max_capital_per_strategy", 1) or 1)
        max_strat_cap_pct = min(100, (highest_strategy_capital / max_cap_per_strategy) * 100)
        total_allocated_pct = min(100, (total_allocated / (numeric_account_cap or 1)) * 100)

        return {
            "lossAmount": loss_amount,
            "dailyLossLimit": daily_loss_limit,
            "dailyLossPct": round(daily_loss_pct, 2),
            "dailyLossBreached": loss_amount >= daily_loss_limit,
            "openPosCount": open_pos_count,
            "maxPos": max_pos,
            "openPosPct": round(open_pos_pct, 2),
            "maxPositionsReached": open_pos_count >= max_pos,
            "totalAllocated": total_allocated,
            "accountCapital": numeric_account_cap,
            "unallocatedCapital": unallocated_capital,
            "totalAllocatedPct": round(total_allocated_pct, 2),
            "totalAllocationExceeded": total_allocated > numeric_account_cap,
            "totalAllocationAtLimit": numeric_account_cap > 0 and total_allocated >= numeric_account_cap,
            "highestStrategyCapital": highest_strategy_capital,
            "maxCapPerStrategy": max_cap_per_strategy,
            "maxStratCapPct": round(max_strat_cap_pct, 2),
        }
