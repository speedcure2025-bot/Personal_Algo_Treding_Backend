"""Utility / shared service - formatting, CSV, toasts."""

from datetime import datetime
from typing import List, Optional


class UtilsService:
    def __init__(self, db):
        self.db = db

    def create_log_event(self, time_iso: str, level: str, strategy_id: str, message: str):
        """Create a normalized audit log event."""
        return {
            "id": f"LOG-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "time": time_iso,
            "level": level,
            "strategy_id": strategy_id,
            "message": message,
        }

    def format_currency(self, value: float, locale: str = "en-IN", currency: str = "INR", show_sign: bool = True):
        """Format INR currency."""
        sign = "+" if show_sign and value >= 0 else ""
        return {"formatted": f"{sign}₹{value:,.2f}"}

    def format_signed_pnl(self, value: float):
        """Format signed P&L."""
        sign = "+" if value >= 0 else "-"
        return {"formatted": f"{sign}₹{abs(value):,.2f}"}

    def format_time_hms(self, iso_string: str):
        """Format ISO time to HH:mm."""
        dt = datetime.fromisoformat(iso_string.replace("Z", "+00:00"))
        return {"formatted": dt.strftime("%H:%M")}

    def export_csv(self, rows: List[dict], filename: str = "export.csv"):
        """Export data as RFC-4180 CSV."""
        # In production, return a streaming response
        return {"filename": filename, "rows_count": len(rows)}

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

    def push_toast(self, type_: str, title: str, message: str):
        """Push toast notification."""
        return {"ok": True, "toast_id": f"TOAST-{datetime.now().strftime('%Y%m%d%H%M%S')}"}
