"""Performance & trade log service - business logic for performance endpoints."""

from datetime import datetime, timedelta, timezone
from typing import List, Optional

from app.models.trade import Trade
from app.models.strategy import Strategy


class PerformanceService:
    def __init__(self, db):
        self.db = db

    def get_trades(self, filters: dict):
        """Get trades with filters."""
        query = self.db.query(Trade)

        if filters.get("start_date"):
            query = query.filter(Trade.entry_time >= filters["start_date"])
        if filters.get("end_date"):
            query = query.filter(Trade.entry_time <= filters["end_date"])
        if filters.get("strategy_id"):
            query = query.filter(Trade.strategy_id == filters["strategy_id"])
        if filters.get("symbol"):
            query = query.filter(Trade.symbol == filters["symbol"])

        trades = query.all()
        return {"ok": True, "trades": trades, "count": len(trades), "filters_applied": filters}

    def filter_trades_by_range(self, trades: List[dict], range_id: str, reference_date: str):
        """Filter trades by date range."""
        base_date = datetime.strptime(reference_date, "%Y-%m-%d")
        range_days = {
            "today": 1, "1w": 7, "1m": 30, "3m": 90, "1y": 365, "all": None,
        }
        days = range_days.get(range_id)

        if days is None:
            return {"trades": trades}

        cutoff = base_date - timedelta(days=days)
        filtered = []
        for t in trades:
            entry = t.get("entry_time")
            if isinstance(entry, str):
                entry = datetime.fromisoformat(entry)
            if entry and entry >= cutoff:
                filtered.append(t)
        return {"trades": filtered}

    def calculate_position_pnl(self, position: dict):
        """Calculate position P&L."""
        side = position.get("side", "BUY")
        qty = position.get("qty", 0)
        avg_price = position.get("avg_price", 0)
        ltp = position.get("ltp", 0)

        if side == "BUY":
            pnl = (ltp - avg_price) * qty
        else:
            pnl = (avg_price - ltp) * qty
        return {"pnl": round(pnl, 2)}

    def calculate_used_margin(self, positions: List[dict]):
        """Calculate used margin."""
        used = sum(
            p.get("qty", 0) * p.get("avg_price", 0) * p.get("margin_rate", 0.2)
            for p in positions
        )
        return {"used_margin": round(used, 2)}

    def compute_strategy_intraday_metrics(self, strategies: List[dict], positions: List[dict], trades: List[dict], reference_date: str):
        """Compute strategy intraday metrics."""
        # Simplified - return strategies with computed today_pnl
        for s in strategies:
            s["today_pnl"] = 0.0
            s["trades_today"] = 0
        return {"strategies": strategies}

    def build_performance_chart_data(self, trades: List[dict], range_id: str, reference_date: str):
        """Build performance chart data."""
        return {
            "equity_curve": [],
            "daily_pnl_bars": [],
            "max_drawdown": 0.0,
        }

    def calculate_strategy_performance_stats(self, strategies: List[dict], trades: List[dict]):
        """Calculate per-strategy performance stats."""
        stats = {}
        for s in strategies:
            strat_trades = [t for t in trades if t.get("strategy_id") == s.get("id")]
            total_pnl = sum(t.get("pnl", 0) or 0 for t in strat_trades)
            win_count = sum(1 for t in strat_trades if (t.get("pnl", 0) or 0) > 0)
            win_rate = (win_count / len(strat_trades) * 100) if strat_trades else 0
            stats[s.get("id")] = {
                "total_pnl": round(total_pnl, 2),
                "trades": len(strat_trades),
                "win_rate": round(win_rate, 2),
                "average_win": 0.0,
                "average_loss": 0.0,
                "maximum_drawdown": 0.0,
            }
        return stats
