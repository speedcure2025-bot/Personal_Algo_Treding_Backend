"""Dashboard service - business logic for dashboard endpoints."""

from datetime import datetime, timezone

from app.models.account_base import AccountBase
from app.models.position import Position
from app.models.strategy import Strategy
from app.models.log import Log
from app.models.risk_setting import RiskSetting


class DashboardService:
    def __init__(self, db):
        self.db = db

    def get_summary(self):
        """Get dashboard account summary."""
        account = self.db.query(AccountBase).first()
        positions = self.db.query(Position).all()
        strategies = self.db.query(Strategy).all()

        running_count = sum(1 for s in strategies if s.status == "running")

        return {
            "account": account,
            "positions_count": len(positions),
            "strategies_count": len(strategies),
            "running_strategies_count": running_count,
            "simulated_clock_iso": datetime.now(timezone.utc),
        }

    def get_intraday_pnl(self):
        """Get intraday P&L series."""
        account = self.db.query(AccountBase).first()
        today_pnl = account.today_pnl if account else 0.0
        return {
            "intraday_series": [
                {"time": "09:15", "pnl": 0},
                {"time": "09:30", "pnl": 1420.0},
                {"time": "14:18", "pnl": today_pnl},
            ],
            "today_pnl": today_pnl,
            "simulated_clock_iso": datetime.now(timezone.utc),
        }

    def get_strategies(self):
        """Get strategies for dashboard."""
        strategies = self.db.query(Strategy).all()
        return {"strategies": strategies}

    def get_risk_summary(self):
        """Get risk summary for dashboard."""
        account = self.db.query(AccountBase).first()
        positions = self.db.query(Position).all()
        strategies = self.db.query(Strategy).all()
        risk_settings = self.db.query(RiskSetting).first()

        rs = {
            "daily_loss_limit": risk_settings.daily_loss_limit if risk_settings else 35000,
            "max_capital_per_strategy": risk_settings.max_capital_per_strategy if risk_settings else 600000,
            "max_open_positions": risk_settings.max_open_positions if risk_settings else 6,
            "max_order_qty": risk_settings.max_order_qty if risk_settings else 500,
        }

        total_allocated = sum(s.allocated_capital for s in strategies)
        account_capital = account.capital if account else 2500000

        return {
            "today_pnl": account.today_pnl if account else 0.0,
            "account_capital": account_capital,
            "positions_count": len(positions),
            "strategies_count": len(strategies),
            "risk_settings": rs,
            "daily_loss_limit_breached": False,
            "daily_loss_pct": 0.0,
            "open_pos_pct": min(100, (len(positions) / rs["max_open_positions"]) * 100) if rs["max_open_positions"] > 0 else 0,
            "total_allocated_pct": min(100, (total_allocated / account_capital) * 100) if account_capital > 0 else 0,
            "max_strat_cap_pct": 0.0,
        }

    def get_positions(self):
        """Get open positions."""
        positions = self.db.query(Position).all()
        return {"positions": positions}

    def get_latest_alerts(self):
        """Get latest 5 alert log entries."""
        logs = self.db.query(Log).order_by(Log.time.desc()).limit(5).all()
        return {"logs": logs}

    def get_mode(self):
        """Get trading mode."""
        account = self.db.query(AccountBase).first()
        return {"mode": account.mode if account else "paper"}
