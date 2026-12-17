"""Dashboard service — Section 9."""

from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.account_base import AccountBase
from app.models.log import Log
from app.models.position import Position
from app.models.risk_setting import RiskSetting
from app.models.strategy import Strategy
from app.models.trade import Trade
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
            "account": account,
            "positionsCount": len(positions),
            "strategiesCount": len(strategies),
            "runningStrategiesCount": running_count,
            "simulatedClockIso": datetime.now(timezone.utc),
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

        return {
            "intradaySeries": intraday_series,
            "todayPnl": account.today_pnl,
            "simulatedClockIso": datetime.now(timezone.utc),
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
                    "todayPnl": s.today_pnl,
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
            "todayPnl": account.today_pnl,
            "accountCapital": account_capital,
            "positionsCount": len(positions),
            "strategiesCount": len(strategies),
            "riskSettings": {
                "dailyLossLimit": risk.daily_loss_limit,
                "maxCapitalPerStrategy": risk.max_capital_per_strategy,
                "maxOpenPositions": risk.max_open_positions,
                "maxOrderQty": risk.max_order_qty,
            },
            "dailyLossLimitBreached": daily_loss_limit_breached,
            "dailyLossPct": daily_loss_pct,
            "openPosPct": open_pos_pct,
            "totalAllocatedPct": total_allocated_pct,
            "maxStratCapPct": max_strat_cap_pct,
        }

    # ------------------------------------------------------------------
    # 9.5 GET /dashboard/positions
    # ------------------------------------------------------------------

    def get_positions(self) -> dict:
        positions = self.db.query(Position).all()
        return {
            "positions": positions,
            "count": len(positions),
        }

    # ------------------------------------------------------------------
    # 9.6 GET /dashboard/latest-alerts
    # ------------------------------------------------------------------

    def get_latest_alerts(self) -> dict:
        logs = self.db.query(Log).order_by(Log.time.desc()).limit(5).all()
        return {"logs": logs}

    # ------------------------------------------------------------------
    # 9.7 GET /dashboard/feed-health
    # ------------------------------------------------------------------

    def get_feed_health(self) -> dict:
        from app.services.trading_service import _last_live_tick_time
        account = self._trading._ensure_account()
        feed_paused = not account.market_open
        now = datetime.now(timezone.utc)
        last_tick = _last_live_tick_time

        if last_tick:
            elapsed_ms = int((now - last_tick).total_seconds() * 1000)
            is_stale = elapsed_ms >= 5000
            stale_seconds = elapsed_ms // 1000
        else:
            is_stale = False
            stale_seconds = 0

        return {
            "brokerConnected": account.broker_connected,
            "marketOpen": account.market_open,
            "feedPaused": feed_paused,
            "isStaleData": is_stale,
            "staleSeconds": stale_seconds,
            "lastTickAt": last_tick.isoformat() if last_tick else None,
        }

    # ------------------------------------------------------------------
    # Legacy alias
    # ------------------------------------------------------------------

    def get_mode(self) -> dict:
        account = self.db.query(AccountBase).first()
        return {"mode": account.mode if account else "paper"}
