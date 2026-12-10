"""Risk management service - business logic for risk endpoints."""

from typing import List, Optional

from app.models.risk_setting import RiskSetting


class RiskService:
    def __init__(self, db):
        self.db = db

    def save_risk_settings(self, settings: dict):
        """Save risk settings with validation."""
        errors = {}

        daily_loss = settings.get("daily_loss_limit")
        max_cap = settings.get("max_capital_per_strategy")
        max_pos = settings.get("max_open_positions")
        max_qty = settings.get("max_order_qty")

        if not daily_loss or daily_loss <= 0:
            errors["daily_loss_limit"] = "Daily loss limit must be a positive currency value."

        if not max_cap or max_cap <= 0:
            errors["max_capital_per_strategy"] = "Maximum capital per strategy must be greater than ₹0.00."

        if not max_pos or not isinstance(max_pos, int) or max_pos < 1 or max_pos > 100:
            errors["max_open_positions"] = "Maximum open positions must be a whole number between 1 and 100."

        if not max_qty or not isinstance(max_qty, int) or max_qty < 1:
            errors["max_order_qty"] = "Maximum order quantity must be a whole number greater than 0."

        if errors:
            return {"ok": False, "errors": errors}

        risk = self.db.query(RiskSetting).first()
        if not risk:
            risk = RiskSetting()
            self.db.add(risk)

        risk.daily_loss_limit = daily_loss
        risk.max_capital_per_strategy = max_cap
        risk.max_open_positions = max_pos
        risk.max_order_qty = max_qty
        self.db.commit()

        return {"ok": True, "errors": {}, "message": "Updated risk parameters are active immediately across all strategies."}

    def is_daily_loss_limit_breached(self, today_pnl: float, risk_settings: dict):
        """Check if daily loss limit is breached."""
        limit = abs(float(risk_settings.get("daily_loss_limit", 0)) or 0)
        if limit <= 0:
            return {"breached": False}
        return {"breached": float(today_pnl) <= -limit}

    def is_max_open_positions_reached(self, open_positions_count: int, risk_settings: dict):
        """Check if max open positions reached."""
        max_pos = int(risk_settings.get("max_open_positions", 0) or 0)
        if max_pos <= 0:
            return {"reached": False}
        return {"reached": open_positions_count >= max_pos}

    def validate_order(self, order_draft: dict, risk_settings: dict):
        """Validate order against risk settings."""
        qty = float(order_draft.get("qty", 0) or 0)
        max_qty = float(risk_settings.get("max_order_qty", 0) or 0)

        if qty <= 0:
            return {"valid": False, "reason": "Invalid order quantity"}
        if max_qty > 0 and qty > max_qty:
            return {"valid": False, "reason": "Qty limit"}
        return {"valid": True, "reason": None}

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
                "error": f"Allocated capital (₹{numeric_cap:,.2f}) exceeds the configured Maximum Capital per Strategy limit (₹{max_cap:,.2f}).",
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
                    "error": f"Total allocated capital across all strategies (₹{proposed_aggregate:,.2f}) cannot exceed total account capital (₹{float(account_capital):,.2f}). Maximum available for this strategy is ₹{remaining:,.2f}.",
                }

        return {"valid": True, "error": None}

    def can_start_strategy(self, strategy: dict, broker_connected: bool, daily_loss_breached: bool):
        """Check if strategy can start."""
        if not broker_connected:
            return {"allowed": False, "reason": "Broker disconnected — reconnect broker before starting strategies."}
        if daily_loss_breached:
            return {"allowed": False, "reason": "Daily loss limit breached — strategy start is disabled for the remainder of the session."}
        if strategy.get("status") == "error":
            return {"allowed": False, "reason": "Strategy is in Error state — acknowledge the error before starting."}
        return {"allowed": True, "reason": None}

    def compute_risk_usage_metrics(self, today_pnl: float, positions: List[dict], strategies: List[dict], account_capital: float, risk_settings: dict):
        """Compute risk usage metrics."""
        loss_amount = abs(today_pnl) if today_pnl < 0 else 0
        daily_loss_limit = float(risk_settings.get("daily_loss_limit", 1) or 1)
        daily_loss_pct = min(100, (loss_amount / daily_loss_limit) * 100)

        open_pos_count = len(positions)
        max_pos = int(risk_settings.get("max_open_positions", 1) or 1)
        open_pos_pct = min(100, (open_pos_count / max_pos) * 100)

        total_allocated = sum(float(s.get("allocatedCapital", 0) or 0) for s in strategies)
        numeric_account_cap = float(account_capital) or 0
        unallocated_capital = max(0, numeric_account_cap - total_allocated)
        highest_strategy_capital = max([float(s.get("allocatedCapital", 0) or 0) for s in strategies] or [0])
        max_cap_per_strategy = float(risk_settings.get("max_capital_per_strategy", 1) or 1)
        max_strat_cap_pct = min(100, (highest_strategy_capital / max_cap_per_strategy) * 100)
        total_allocated_pct = min(100, (total_allocated / (numeric_account_cap or 1)) * 100)

        return {
            "loss_amount": loss_amount,
            "daily_loss_limit": daily_loss_limit,
            "daily_loss_pct": daily_loss_pct,
            "daily_loss_breached": loss_amount >= daily_loss_limit,
            "open_pos_count": open_pos_count,
            "max_pos": max_pos,
            "open_pos_pct": open_pos_pct,
            "max_positions_reached": open_pos_count >= max_pos,
            "total_allocated": total_allocated,
            "account_capital": numeric_account_cap,
            "unallocated_capital": unallocated_capital,
            "total_allocated_pct": total_allocated_pct,
            "total_allocation_exceeded": total_allocated > numeric_account_cap,
            "total_allocation_at_limit": numeric_account_cap > 0 and total_allocated >= numeric_account_cap,
            "highest_strategy_capital": highest_strategy_capital,
            "max_cap_per_strategy": max_cap_per_strategy,
            "max_strat_cap_pct": max_strat_cap_pct,
        }
