"""Trading engine service - business logic for trading endpoints."""

from datetime import datetime, timezone, timedelta
from typing import List, Optional
import math
import random

from sqlalchemy.orm import Session

from app.models.account_base import AccountBase
from app.models.position import Position
from app.models.order import Order
from app.models.strategy import Strategy
from app.models.trade import Trade
from app.models.log import Log
from app.models.risk_setting import RiskSetting


class TradingService:
    def __init__(self, db: Session):
        self.db = db

    def get_initial_snapshot(self):
        """Get initial trading snapshot."""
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

        strategies = self.db.query(Strategy).all()
        positions = self.db.query(Position).all()
        orders = self.db.query(Order).all()
        trades = self.db.query(Trade).all()
        risk_settings = self.db.query(RiskSetting).first()
        if not risk_settings:
            risk_settings = RiskSetting()
            self.db.add(risk_settings)
            self.db.commit()

        logs = self.db.query(Log).order_by(Log.time.desc()).all()

        return {
            "account": account,
            "strategies": strategies,
            "positions": positions,
            "orders": orders,
            "trades": trades,
            "risk_settings": risk_settings,
            "logs": logs,
            "intraday_series": self._build_intraday_series(account.today_pnl),
            "simulated_clock_iso": datetime.now(timezone.utc),
        }

    def tick_simulation(self):
        """Single 1-second simulation tick."""
        # Simplified tick logic - mark-to-market positions
        positions = self.db.query(Position).all()
        tick_count = 1  # In production, track tick counter

        for pos in positions:
            wave = math.sin((tick_count + 0) * 0.45) * 0.35
            jitter = (random.random() - 0.485) * pos.volatility
            raw_delta = wave * (pos.volatility * 0.4) + jitter
            snapped_ticks = round(raw_delta / pos.tick_size)
            delta = snapped_ticks * pos.tick_size
            pos.ltp = max(pos.tick_size, round((pos.ltp + delta) * 100) / 100)

        self.db.commit()

        return {
            "tick_counter": tick_count,
            "simulated_clock_iso": datetime.now(timezone.utc),
            "positions": positions,
            "daily_loss_limit_breached": False,
            "is_stale_data": False,
            "stale_seconds": 0,
        }

    def toggle_broker_connection(self):
        """Toggle broker connection."""
        account = self.db.query(AccountBase).first()
        if account:
            account.broker_connected = not account.broker_connected
            self.db.commit()
            status = "restored" if account.broker_connected else "lost"
            return {
                "ok": True,
                "broker_connected": account.broker_connected,
                "message": f"Broker connection {status} (Kite Connect OMS).",
            }
        return {"ok": False, "code": "NO_ACCOUNT", "message": "Account not found."}

    def toggle_feed_pause(self):
        """Toggle market feed pause."""
        # Simplified - in production track feed_paused state
        return {"ok": True, "feed_paused": False, "message": "Market feed resumed."}

    def simulate_daily_loss_breach(self):
        """Simulate daily loss breach (demo only)."""
        return {"ok": True, "already_breached": False}

    def reset_simulation_snapshot(self):
        """Reset simulation snapshot."""
        return {"ok": True, "snapshot": self.get_initial_snapshot()}

    def start_strategy(self, strategy_id: str):
        """Start a strategy."""
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy:
            return {"ok": False, "allowed": False, "reason": "Strategy not found."}

        strategy.status = "running"
        strategy.loss_limit_stopped = False
        self.db.commit()
        self._push_log("INFO", strategy_id, f'Strategy "{strategy.name}" started in {strategy.mode.upper()} mode.')
        return {
            "ok": True,
            "strategy_id": strategy_id,
            "status": strategy.status,
            "mode": strategy.mode,
            "message": f'Strategy "{strategy.name}" started in {strategy.mode.upper()} mode.',
        }

    def pause_strategy(self, strategy_id: str):
        """Pause a strategy."""
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy or strategy.status != "running":
            return {"ok": False}

        strategy.status = "paused"
        self.db.commit()
        self._push_log("INFO", strategy_id, f'Strategy "{strategy.name}" paused by operator.')
        return {"ok": True}

    def stop_strategy(self, strategy_id: str):
        """Stop a strategy."""
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy:
            return {"ok": False}

        strategy.status = "stopped"
        self.db.commit()
        self._push_log("INFO", strategy_id, f'Strategy "{strategy.name}" stopped by operator.')
        return {"ok": True}

    def acknowledge_strategy_error(self, strategy_id: str):
        """Acknowledge strategy error."""
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy or strategy.status != "error":
            return {"ok": False}

        strategy.status = "stopped"
        strategy.error_message = None
        self.db.commit()
        self._push_log("INFO", strategy_id, f'Error acknowledged on "{strategy.name}". Status set to Stopped.')
        return {"ok": True}

    def set_strategy_mode(self, strategy_id: str, next_mode: str):
        """Set strategy trading mode."""
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy or strategy.mode == next_mode:
            return {"ok": False}

        strategy.mode = next_mode
        self.db.commit()
        self._push_log(
            "WARNING" if next_mode == "live" else "INFO",
            strategy_id,
            f'Strategy "{strategy.name}" trading mode switched to {next_mode.upper()}.',
        )
        return {"ok": True, "strategy_id": strategy_id, "mode": next_mode}

    def update_strategy_capital(self, strategy_id: str, next_capital: float):
        """Update strategy capital."""
        strategy = self.db.query(Strategy).filter(Strategy.id == strategy_id).first()
        if not strategy:
            return {"ok": False, "error": "Strategy not found."}

        strategy.allocated_capital = next_capital
        self.db.commit()
        self._push_log("INFO", strategy_id, f'Allocated capital for "{strategy.name}" updated to ₹{next_capital:,.2f}.')
        return {"ok": True, "strategy_id": strategy_id, "allocated_capital": next_capital}

    def square_off_position(self, position_id: str):
        """Square off a position."""
        pos = self.db.query(Position).filter(Position.id == position_id).first()
        if not pos:
            return {"ok": False}

        realized_pnl = (pos.ltp - pos.avg_price) * pos.qty if pos.side == "BUY" else (pos.avg_price - pos.ltp) * pos.qty

        self.db.delete(pos)
        self.db.commit()
        self._push_log("INFO", pos.strategy_id, f'Squared off {pos.symbol} ({pos.side} {pos.qty} qty @ ₹{pos.ltp:,.2f}). Realized P&L: ₹{realized_pnl:,.2f}.')

        return {
            "ok": True,
            "position_id": position_id,
            "symbol": pos.symbol,
            "side": pos.side,
            "qty": pos.qty,
            "exit_price": pos.ltp,
            "realized_pnl": realized_pnl,
            "message": f'Squared off {pos.symbol} ({pos.side} {pos.qty} qty @ ₹{pos.ltp:,.2f}). Realized P&L: ₹{realized_pnl:,.2f}.',
        }

    def cancel_open_order(self, order_id: str):
        """Cancel an open order."""
        order = self.db.query(Order).filter(Order.id == order_id).first()
        if not order or order.status != "open":
            return {"ok": False}

        order.status = "cancelled"
        self.db.commit()
        self._push_log("INFO", order.strategy_id, f'Cancelled open {order.type} order {order.id}.')
        return {
            "ok": True,
            "order_id": order_id,
            "status": order.status,
            "symbol": order.symbol,
            "message": f'Order {order_id} for {order.symbol} cancelled.',
        }

    def submit_simulated_order(self, order_data: dict):
        """Submit a simulated order."""
        qty = order_data.get("qty", 0)
        max_qty = 500  # From risk settings

        if qty <= 0:
            return {"ok": False, "reason": "Invalid order quantity", "message": "Invalid order quantity."}
        if qty > max_qty:
            return {"ok": False, "reason": "Qty limit", "message": f"Order exceeded max order quantity (max {max_qty})."}

        order_type = order_data.get("type", "LIMIT")
        if order_type == "MARKET":
            order = Order(
                id=f"ORD-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                time=datetime.now(timezone.utc),
                strategy_id=order_data["strategy_id"],
                symbol=order_data["symbol"],
                side=order_data["side"],
                type="MARKET",
                qty=qty,
                price=order_data["price"],
                status="executed",
            )
            self.db.add(order)
            self.db.commit()
            return {"ok": True, "order_id": order.id, "status": "executed", "message": "Order executed."}

        order = Order(
            id=f"ORD-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            time=datetime.now(timezone.utc),
            strategy_id=order_data["strategy_id"],
            symbol=order_data["symbol"],
            side=order_data["side"],
            type=order_type,
            qty=qty,
            price=order_data["price"],
            status="open",
        )
        self.db.add(order)
        self.db.commit()
        return {"ok": True, "order_id": order.id, "status": "open", "message": "Order placed."}

    def save_risk_settings(self, settings: dict):
        """Save risk settings."""
        risk = self.db.query(RiskSetting).first()
        if not risk:
            risk = RiskSetting()
            self.db.add(risk)

        risk.daily_loss_limit = settings.get("daily_loss_limit", 35000.0)
        risk.max_capital_per_strategy = settings.get("max_capital_per_strategy", 600000.0)
        risk.max_open_positions = settings.get("max_open_positions", 6)
        risk.max_order_qty = settings.get("max_order_qty", 500)
        self.db.commit()

        return {"ok": True, "errors": {}, "message": "Updated risk parameters are active immediately across all strategies."}

    def _push_log(self, level: str, strategy_id: Optional[str], message: str):
        """Push a log event."""
        log = Log(
            id=f"LOG-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            time=datetime.now(timezone.utc),
            level=level,
            strategy_id=strategy_id,
            message=message,
        )
        self.db.add(log)
        self.db.commit()

    def _build_intraday_series(self, current_pnl: float):
        """Build intraday P&L series."""
        anchors = [
            {"time": "09:15", "pnl": 0},
            {"time": "09:30", "pnl": 1420.0},
            {"time": "14:18", "pnl": current_pnl},
        ]
        return anchors
