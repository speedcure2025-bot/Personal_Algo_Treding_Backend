"""Logging service — Section 10 (Audit & Operational Logs).

Log entries are append-only rows written internally by backend services as
side effects of state mutations (spec §10.2). There is intentionally NO
public POST endpoint for creating logs; `append_log` below is the single
shared entry point used by every service that needs to write an audit entry.

Timestamps are persisted as naive UTC values so that time-range filters and
ordering behave identically on SQLite (the Phase-2 dev database) and
PostgreSQL.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from app.models.log import Log

SYSTEM_STRATEGY_ID = "SYSTEM"

LOG_LEVELS = {"INFO", "WARNING", "ERROR"}


def _utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _naive_utc(value: Optional[datetime]) -> Optional[datetime]:
    """Normalize an arbitrary datetime to naive UTC for DB comparisons."""
    if value is None:
        return None
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def _next_log_id(db) -> str:
    """Return the next sequential log id: ``LOG-<n>`` starting at ``LOG-1001``."""
    prefix_len = len("LOG-")
    ids = [row[0] for row in db.query(Log.id).all()]
    seq = max(
        (
            int(i[prefix_len:])
            for i in ids
            if i and i.startswith("LOG-") and i[prefix_len:].isdigit()
        ),
        default=1000,
    )
    return f"LOG-{seq + 1}"


def append_log(db, level: str, message: str, strategy_id: Optional[str] = None) -> Log:
    """Append an immutable audit log entry (commits immediately).

    Events not tied to a specific strategy are recorded with
    ``strategyId = "SYSTEM"`` per spec §10 implementation notes.
    """
    normalized_level = (level or "").upper()
    if normalized_level not in LOG_LEVELS:
        raise ValueError(f"Invalid log level: {level!r} (expected INFO, WARNING or ERROR).")

    log = Log(
        id=_next_log_id(db),
        time=_utc_now_naive(),
        level=normalized_level,
        strategy_id=strategy_id or SYSTEM_STRATEGY_ID,
        message=message,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


# ---------------------------------------------------------------------------
# Seed logs (spec §10 — initial state)
# ---------------------------------------------------------------------------

SEED_LOGS = (
    ("INFO", SYSTEM_STRATEGY_ID, "Market open — trading session started (09:15)."),
    ("INFO", "STRAT-01", 'Strategy "NIFTY Opening Range Breakout" started in PAPER mode.'),
    ("INFO", "STRAT-01", "Order ORD-9041 executed: opened BUY 150 NIFTY 31DEC FUT @ ₹24,318.50."),
    ("INFO", "STRAT-03", "Placed open SL order ORD-9044 (SBIN SELL 400 qty @ ₹812.00)."),
    ("WARNING", "STRAT-06", "Order ORD-9046 (SBIN BUY 900 qty) rejected: Qty limit (max 500)."),
    ("INFO", "STRAT-02", 'Strategy "BankNifty Mean Reversion" paused by operator.'),
    (
        "ERROR",
        "STRAT-04",
        "Strategy entered ERROR state: Order ORD-9044 (SBIN) rejected — "
        "RMS trigger sync timeout (ERR_RMS_408).",
    ),
    ("INFO", "STRAT-02", "Squared off SBIN (BUY 400 qty @ ₹818.25). Realized P&L: +₹2,500.00."),
    ("INFO", "STRAT-05", "Profit target reached — intraday exposure flattened for the session."),
    ("INFO", "STRAT-01", "Position closed on target: NIFTY 31DEC FUT booked via TRD-2210."),
)


def seed_initial_logs(db) -> int:
    """Insert the spec's 10 seed log rows when the logs table is empty.

    Idempotent: returns the number of rows inserted (0 when logs already
    exist — logs are append-only and are never re-seeded on top of real data).
    """
    if db.query(Log.id).count() > 0:
        return 0

    base_time = _utc_now_naive() - timedelta(minutes=75)
    for offset, (level, strategy_id, message) in enumerate(SEED_LOGS):
        db.add(
            Log(
                id=f"LOG-{1001 + offset}",
                time=base_time + timedelta(minutes=7 * offset),
                level=level,
                strategy_id=strategy_id,
                message=message,
            )
        )
    db.commit()
    return len(SEED_LOGS)


class LoggingService:
    def __init__(self, db):
        self.db = db

    def get_logs(
        self,
        level: Optional[str] = None,
        strategy_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        search: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict:
        """List audit logs (newest first) with the full §10.1 filter set."""
        query = self.db.query(Log)
        if level:
            query = query.filter(Log.level == level.upper())
        if strategy_id:
            query = query.filter(Log.strategy_id == strategy_id)

        start_time = _naive_utc(start_time)
        end_time = _naive_utc(end_time)
        if start_time:
            query = query.filter(Log.time >= start_time)
        if end_time:
            query = query.filter(Log.time <= end_time)
        if search:
            query = query.filter(Log.message.ilike(f"%{search}%"))

        total = query.count()
        logs = (
            query.order_by(Log.time.desc(), Log.id.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        return {"ok": True, "logs": logs, "count": len(logs), "total": total}
