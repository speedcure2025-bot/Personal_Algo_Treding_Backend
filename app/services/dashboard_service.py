"""Dashboard service — Section 9."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.account_base import AccountBase
from app.models.log import Log
from app.models.position import Position
from app.models.strategy import Strategy
from app.services.trading_service import TradingService


class DashboardService:
    def __init__(self, db: Session):
        self.db = db
        self._trading = TradingService(db)

    # ------------------------------------------------------------------
    # 9.1 GET /dashboard/summary
    # ------------------------------------------------------------------

    def get_summary(self) -> dict:
        account = self._trading._ensure_account()
        positions = self.db.query(Position).all()
        strategies = self.db.query(Strategy).all()

        today = self._trading._today_utc()
        for s in strategies:
            self._trading._compute_strategy_pnl(s, today)
        self.db.commit()

        self._trading._compute_account_fields(account, positions, strategies)

        running_count = sum(1 for s in strategies if s.status == "running")

        return {
            "account": {
                "capital": account.capital,
                "used_margin": account.used_margin,
                "available_margin": account.available_margin,
                "today_pnl": account.today_pnl,
                "mode": account.mode,
                "broker_connected": account.broker_connected,
                "broker_name": account.broker_name,
                "market_open": account.market_open,
            },
            "positions_count": len(positions),
            "strategies_count": len(strategies),
            "running_strategies_count": running_count,
            "simulated_clock_iso": datetime.now(timezone.utc),
        }

    # ------------------------------------------------------------------
    # 9.2 GET /dashboard/intraday-pnl
    # ------------------------------------------------------------------

    def get_intraday_pnl(self) -> dict:
        account = self._trading._ensure_account()
        positions = self.db.query(Position).all()
        strategies = self.db.query(Strategy).all()

        today = self._trading._today_utc()
        for s in strategies:
            self._trading._compute_strategy_pnl(s, today)
        self.db.commit()

        self._trading._compute_account_fields(account, positions, strategies)

        intraday_series = self._trading._build_intraday_series()
        today_pnl = round(account.today_pnl, 2)

        # Spec rule: the last point must match account.todayPnl exactly. The
        # trade/position-derived series can lag (e.g. simulated loss-breach
        # writes strategy PnL directly), so reconcile the trailing point.
        if intraday_series and intraday_series[-1]["pnl"] != today_pnl:
            now_minute = datetime.now(timezone.utc).strftime("%H:%M")
            if intraday_series[-1]["time"] == now_minute and len(intraday_series) > 1:
                intraday_series[-1]["pnl"] = today_pnl
            else:
                intraday_series.append({"time": now_minute, "pnl": today_pnl})

        return {
            "intraday_series": intraday_series,
            "today_pnl": account.today_pnl,
            "simulated_clock_iso": datetime.now(timezone.utc),
        }

    # ------------------------------------------------------------------
    # 9.3 GET /dashboard/strategies
    # ------------------------------------------------------------------

    def get_strategies(self) -> dict:
        strategies = self.db.query(Strategy).all()
        today = self._trading._today_utc()
        for s in strategies:
            self._trading._compute_strategy_pnl(s, today)
        self.db.commit()

        return {
            "strategies": [
                {
                    "id": s.id,
                    "name": s.name,
                    "status": s.status,
                    "today_pnl": s.today_pnl,
                    "mode": s.mode,
                }
                for s in strategies
            ]
        }

    # ------------------------------------------------------------------
    # 9.4 GET /dashboard/risk-summary
    # ------------------------------------------------------------------

    def get_risk_summary(self) -> dict:
        account = self._trading._ensure_account()
        positions = self.db.query(Position).all()
        strategies = self.db.query(Strategy).all()
        risk = self._trading._ensure_risk_settings()

        today = self._trading._today_utc()
        for s in strategies:
            self._trading._compute_strategy_pnl(s, today)
        self.db.commit()
        self._trading._compute_account_fields(account, positions, strategies)

        total_allocated = sum(s.allocated_capital for s in strategies)
        account_capital = account.capital or 1.0
        daily_loss_limit = risk.daily_loss_limit or 1.0
        max_open_positions = risk.max_open_positions or 1
        max_cap_per_strategy = risk.max_capital_per_strategy or 1.0

        # Derived metrics
        daily_loss_limit_breached = account.today_pnl <= -abs(daily_loss_limit)
        loss_amount = abs(account.today_pnl) if account.today_pnl < 0 else 0.0
        daily_loss_pct = round(min(100.0, (loss_amount / daily_loss_limit) * 100), 2)
        open_pos_pct = round(min(100.0, (len(positions) / max_open_positions) * 100), 2)
        total_allocated_pct = round(min(100.0, (total_allocated / account_capital) * 100), 2)
        highest_cap = max((s.allocated_capital for s in strategies), default=0.0)
        max_strat_cap_pct = round(min(100.0, (highest_cap / max_cap_per_strategy) * 100), 2)

        return {
            "today_pnl": account.today_pnl,
            "account_capital": account_capital,
            "positions_count": len(positions),
            "strategies_count": len(strategies),
            "risk_settings": {
                "daily_loss_limit": risk.daily_loss_limit,
                "max_capital_per_strategy": risk.max_capital_per_strategy,
                "max_open_positions": risk.max_open_positions,
                "max_order_qty": risk.max_order_qty,
            },
            "daily_loss_limit_breached": daily_loss_limit_breached,
            "daily_loss_pct": daily_loss_pct,
            "open_pos_pct": open_pos_pct,
            "total_allocated_pct": total_allocated_pct,
            "max_strat_cap_pct": max_strat_cap_pct,
        }

    # ------------------------------------------------------------------
    # 9.5 GET /dashboard/positions
    # ------------------------------------------------------------------

    def get_positions(self) -> dict:
        positions = self.db.query(Position).all()
        return {
            "positions": [
                {
                    "id": p.id,
                    "symbol": p.symbol,
                    "strategy_id": p.strategy_id,
                    "side": p.side,
                    "qty": p.qty,
                    "avg_price": p.avg_price,
                    "ltp": p.ltp,
                    "entry_time": p.entry_time,
                    "tick_size": p.tick_size,
                    "volatility": p.volatility,
                    "margin_rate": p.margin_rate,
                }
                for p in positions
            ],
            "count": len(positions),
        }

    # ------------------------------------------------------------------
    # 9.6 GET /dashboard/latest-alerts
    # ------------------------------------------------------------------

    def get_latest_alerts(self) -> dict:
        logs = (
            self.db.query(Log)
            .order_by(Log.time.desc(), Log.created_at.desc())
            .limit(5)
            .all()
        )
        return {
            "logs": [
                {
                    "id": lg.id,
                    "time": lg.time,
                    "level": lg.level,
                    "strategy_id": lg.strategy_id,
                    "message": lg.message,
                }
                for lg in logs
            ]
        }

    # ------------------------------------------------------------------
    # 9.7 GET /dashboard/feed-health
    # ------------------------------------------------------------------

    def get_feed_health(self) -> dict:
        from app.services.trading_service import _last_live_tick_time
        account = self._trading._ensure_account()
        feed_paused = not account.market_open
        now = datetime.now(timezone.utc)
        last_tick = _last_live_tick_time

        # Staleness mirrors the tick engine: no fresh ticks while the broker is
        # disconnected or the feed is paused, plus the 5-second freshness window.
        elapsed_ms = (
            int((now - last_tick).total_seconds() * 1000) if last_tick else None
        )
        if not account.broker_connected or feed_paused:
            is_stale = True
            stale_seconds = (elapsed_ms // 1000) if elapsed_ms is not None else 0
        elif elapsed_ms is not None:
            is_stale = elapsed_ms >= 5000
            stale_seconds = elapsed_ms // 1000
        else:
            is_stale = False
            stale_seconds = 0

        return {
            "broker_connected": account.broker_connected,
            "market_open": account.market_open,
            "feed_paused": feed_paused,
            "is_stale_data": is_stale,
            "stale_seconds": stale_seconds,
            "last_tick_at": last_tick,
        }

    # ------------------------------------------------------------------
    # Legacy alias
    # ------------------------------------------------------------------

    def get_mode(self) -> dict:
        account = self.db.query(AccountBase).first()
        return {"mode": account.mode if account else "paper"}
