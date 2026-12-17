"""Logging service - business logic for audit log endpoints."""

import uuid
from datetime import datetime, timezone
from typing import List, Optional

from app.models.log import Log


class LoggingService:
    def __init__(self, db):
        self.db = db

    def create_log_event(self, time_iso: datetime, level: str, strategy_id: Optional[str], message: str):
        """Create a normalized audit log event."""
        log = Log(
            id=f"LOG-{uuid.uuid4().hex[:8].upper()}",
            time=time_iso,
            level=level,
            strategy_id=strategy_id,
            message=message,
        )
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def get_logs(self, level: Optional[str] = None, strategy_id: Optional[str] = None, limit: int = 50, offset: int = 0):
        """Get audit logs with filtering."""
        query = self.db.query(Log)
        if level:
            query = query.filter(Log.level == level)
        if strategy_id:
            query = query.filter(Log.strategy_id == strategy_id)

        total = query.count()
        logs = query.order_by(Log.time.desc()).offset(offset).limit(limit).all()
        return {"ok": True, "logs": logs, "count": len(logs), "total": total}
