"""Performance & trade log service — Section 8."""

import io
import csv
from datetime import datetime, timedelta, timezone
from typing import List

from sqlalchemy.orm import Session

from app.models.trade import Trade


class PerformanceService:
    def __init__(self, db: Session):
        self.db = db

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _serialize_trade(t: Trade) -> dict:
        return {
            "id": t.id,
            "strategyId": t.strategy_id,
            "symbol": t.symbol,
            "side": t.side,
            "qty": t.qty,
            "entryTime": t.entry_time.isoformat() if t.entry_time else None,
            "entryPrice": t.entry_price,
            "exitTime": t.exit_time.isoformat() if t.exit_time else None,
            "exitPrice": t.exit_price,
            "pnl": t.pnl,
        }

    # ------------------------------------------------------------------
    # 8.1 GET /performance/trades
    # ------------------------------------------------------------------

    def get_trades(self, filters: dict) -> dict:
        query = self.db.query(Trade)

        range_id = filters.get("range_id") or filters.get("rangeId")
        reference_date_str = filters.get("reference_date") or filters.get("referenceDate")

        if range_id and range_id != "all":
            if reference_date_str:
                ref = datetime.strptime(reference_date_str, "%Y-%m-%d")
            else:
                ref = datetime.utcnow()

            if range_id == "today":
                cutoff = ref.replace(hour=0, minute=0, second=0, microsecond=0)
            else:
                days = {"1w": 7, "1m": 30, "3m": 90, "1y": 365}.get(range_id)
                cutoff = ref - timedelta(days=days) if days is not None else None

            if cutoff is not None:
                query = query.filter(Trade.exit_time >= cutoff)
        else:
            start_date = filters.get("start_date") or filters.get("startDate")
            end_date = filters.get("end_date") or filters.get("endDate")
            if start_date:
                query = query.filter(Trade.exit_time >= start_date)
            if end_date:
                query = query.filter(Trade.exit_time <= end_date)

        strategy_id = filters.get("strategy_id") or filters.get("strategyId")
        if strategy_id:
            query = query.filter(Trade.strategy_id == strategy_id)

        if filters.get("symbol"):
            query = query.filter(Trade.symbol == filters["symbol"])

        pnl_outcome = filters.get("pnl_outcome") or filters.get("pnlOutcome")
        if pnl_outcome == "profit":
            query = query.filter(Trade.pnl > 0)
        elif pnl_outcome == "loss":
            query = query.filter(Trade.pnl < 0)

        total = query.count()
        trades = query.order_by(Trade.exit_time.desc()).all()
        trades_data = [self._serialize_trade(t) for t in trades]

        return {
            "ok": True,
            "trades": trades_data,
            "count": len(trades_data),
            "total": total,
            "filtersApplied": filters,
        }

    # ------------------------------------------------------------------
    # 8.2 GET /performance/trades/export/csv
    # ------------------------------------------------------------------

    def export_trades_csv(self, filters: dict) -> str:
        """Return RFC-4180 CSV string of filtered trades."""
        result = self.get_trades(filters)
        trades = result["trades"]  # list of dicts from _serialize_trade

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(["id", "strategyId", "symbol", "side", "qty",
                         "entryTime", "entryPrice", "exitTime", "exitPrice", "pnl"])
        for t in trades:
            writer.writerow([
                t["id"],
                t["strategyId"],
                t["symbol"],
                t["side"],
                t["qty"],
                t["entryTime"] or "",
                t["entryPrice"],
                t["exitTime"] or "",
                t["exitPrice"] if t["exitPrice"] is not None else "",
                t["pnl"] if t["pnl"] is not None else "",
            ])
        return output.getvalue()

    # ------------------------------------------------------------------
    # 8.3 POST /performance/analytics/filter-trades-by-range
    # ------------------------------------------------------------------

    def filter_trades_by_range(self, trades: List[dict], range_id: str, reference_date: str) -> dict:
        ref = datetime.strptime(reference_date, "%Y-%m-%d")

        if range_id == "all":
            return {"trades": trades}

        if range_id == "today":
            cutoff = ref.replace(hour=0, minute=0, second=0, microsecond=0)
        else:
            days = {"1w": 7, "1m": 30, "3m": 90, "1y": 365}.get(range_id)
            if days is None:
                return {"trades": trades}
            cutoff = ref - timedelta(days=days)

        filtered = []
        for t in trades:
            exit_val = t.get("exitTime") or t.get("exit_time")
            if not exit_val:
                continue
            if isinstance(exit_val, str):
                exit_val = datetime.fromisoformat(exit_val.replace("Z", "+00:00")).replace(tzinfo=None)
            if exit_val >= cutoff:
                filtered.append(t)
        return {"trades": filtered}

    # ------------------------------------------------------------------
    # 8.4 POST /performance/analytics/position-pnl
    # ------------------------------------------------------------------

    def calculate_position_pnl(self, position: dict) -> dict:
        side = position.get("side", "BUY")
        qty = float(position.get("qty", 0))
        avg_price = float(position.get("avgPrice") or position.get("avg_price") or 0)
        ltp = float(position.get("ltp") or 0)
        pnl = (ltp - avg_price) * qty if side == "BUY" else (avg_price - ltp) * qty
        return {"pnl": round(pnl, 2)}

    # ------------------------------------------------------------------
    # 8.5 POST /performance/analytics/used-margin
    # ------------------------------------------------------------------

    def calculate_used_margin(self, positions: List[dict]) -> dict:
        used = 0.0
        for p in positions:
            qty = float(p.get("qty") or 0)
            avg_price = float(p.get("avgPrice") or p.get("avg_price") or 0)
            margin_rate = float(p.get("marginRate") or p.get("margin_rate") or 0)
            used += qty * avg_price * margin_rate
        return {"usedMargin": round(used, 2)}

    # ------------------------------------------------------------------
    # 8.6 POST /performance/analytics/strategy-intraday-metrics
    # ------------------------------------------------------------------

    def compute_strategy_intraday_metrics(
        self,
        strategies: List[dict],
        positions: List[dict],
        trades: List[dict],
        reference_date: str,
    ) -> dict:
        result = []
        for s in strategies:
            sid = s.get("id") or s.get("strategyId")

            # Completed trades for this strategy whose exitTime is on referenceDate
            day_trades = [
                t for t in trades
                if (t.get("strategyId") or t.get("strategy_id")) == sid
                and str(t.get("exitTime") or t.get("exit_time") or "").startswith(reference_date)
            ]
            realized = sum(float(t.get("pnl") or 0) for t in day_trades)

            # Unrealized P&L from open positions belonging to this strategy
            strat_positions = [
                p for p in positions
                if (p.get("strategyId") or p.get("strategy_id")) == sid
            ]
            unrealized = 0.0
            for p in strat_positions:
                qty = float(p.get("qty") or 0)
                avg_price = float(p.get("avgPrice") or p.get("avg_price") or 0)
                ltp = float(p.get("ltp") or 0)
                if p.get("side", "BUY") == "BUY":
                    unrealized += (ltp - avg_price) * qty
                else:
                    unrealized += (avg_price - ltp) * qty

            result.append({
                "id": sid,
                "todayPnl": round(realized + unrealized, 2),
                "tradesToday": len(day_trades),
            })

        return {"strategies": result}

    # ------------------------------------------------------------------
    # 8.7 POST /performance/analytics/performance-chart-data
    # ------------------------------------------------------------------

    def build_performance_chart_data(
        self,
        all_trades: List[dict],
        range_trades: List[dict],
        range_id: str,
        session_opening_capital: float,
        reference_date: str,
    ) -> dict:
        # Today's realized PnL from allTrades whose exitTime is on referenceDate
        today_realized = sum(
            float(t.get("pnl") or 0) for t in all_trades
            if str(t.get("exitTime") or t.get("exit_time") or "").startswith(reference_date)
        )
        current_realized_equity = round(session_opening_capital + today_realized, 2)

        net_pnl = round(sum(float(t.get("pnl") or 0) for t in range_trades), 2)
        starting_equity = round(current_realized_equity - net_pnl, 2)
        ending_equity = current_realized_equity

        def _exit_dt(t: dict) -> datetime:
            raw = t.get("exitTime") or t.get("exit_time") or ""
            try:
                return datetime.fromisoformat(str(raw).replace("Z", "+00:00")).replace(tzinfo=None)
            except (ValueError, TypeError):
                return datetime.min

        sorted_trades = sorted(range_trades, key=_exit_dt)

        equity_points = [{
            "axisLabel": "09:15",
            "label": "Session Open (09:15)",
            "equity": session_opening_capital,
            "stepPnl": 0,
            "pnl": 0,
            "isBaseline": True,
        }]

        running_equity = session_opening_capital
        running_pnl = 0.0
        for t in sorted_trades:
            pnl = float(t.get("pnl") or 0)
            running_equity = round(running_equity + pnl, 2)
            running_pnl = round(running_pnl + pnl, 2)
            exit_dt = _exit_dt(t)
            if range_id == "today":
                axis_label = exit_dt.strftime("%H:%M")
                label = f"{axis_label} · {t.get('symbol', '')}"
            else:
                axis_label = exit_dt.strftime("%Y-%m-%d")
                label = axis_label
            equity_points.append({
                "axisLabel": axis_label,
                "label": label,
                "equity": running_equity,
                "stepPnl": round(pnl, 2),
                "pnl": running_pnl,
                "isBaseline": False,
            })

        pnl_bars = [p for p in equity_points if not p["isBaseline"]]

        # Max peak-to-trough drawdown
        peak = session_opening_capital
        max_drawdown = 0.0
        for point in equity_points:
            eq = point["equity"]
            if eq > peak:
                peak = eq
            dd = eq - peak
            if dd < max_drawdown:
                max_drawdown = dd

        return {
            "startingEquity": starting_equity,
            "endingEquity": ending_equity,
            "currentRealizedEquity": current_realized_equity,
            "netPnl": net_pnl,
            "maxDrawdown": round(max_drawdown, 2),
            "equityPoints": equity_points,
            "pnlBars": pnl_bars,
        }

    # ------------------------------------------------------------------
    # 8.8 POST /performance/analytics/strategy-performance-stats
    # ------------------------------------------------------------------

    def calculate_strategy_performance_stats(
        self,
        strategies: List[dict],
        trades: List[dict],
    ) -> dict:
        stats = []
        for s in strategies:
            sid = s.get("id") or s.get("strategyId")
            strat_trades = [
                t for t in trades
                if (t.get("strategyId") or t.get("strategy_id")) == sid
            ]

            pnl_values = [float(t.get("pnl") or 0) for t in strat_trades]
            total_pnl = round(sum(pnl_values), 2)
            trade_count = len(pnl_values)

            wins = [p for p in pnl_values if p > 0]
            losses = [p for p in pnl_values if p < 0]
            win_rate = round(len(wins) / trade_count * 100, 1) if trade_count else 0.0
            avg_win = round(sum(wins) / len(wins), 2) if wins else 0.0
            avg_loss = round(sum(losses) / len(losses), 2) if losses else 0.0

            # Max peak-to-trough drawdown over cumulative P&L series
            peak = 0.0
            max_drawdown = 0.0
            cumulative = 0.0
            for p in pnl_values:
                cumulative += p
                if cumulative > peak:
                    peak = cumulative
                dd = cumulative - peak
                if dd < max_drawdown:
                    max_drawdown = dd

            stats.append({
                "strategyId": sid,
                "strategyName": s.get("name") or s.get("strategyName") or "",
                "mode": s.get("mode") or "paper",
                "status": s.get("status") or "stopped",
                "totalPnl": total_pnl,
                "trades": trade_count,
                "winRate": win_rate,
                "avgWin": avg_win,
                "avgLoss": avg_loss,
                "maxDrawdown": round(max_drawdown, 2),
            })

        return {"stats": stats}
