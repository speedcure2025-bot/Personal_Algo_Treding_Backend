# Section 10 — Audit & Operational Logs

**Domain:** Operational audit logging  
**Contract source:** `src/services/loggingService.js`, `src/store/useTradingStore.js`  
**Frontend state:** `useTradingStore.logs`  
**Auth required:** Yes (owner session)  
**Base URL:** `/api/v1/logs`

---

## 10.1 GET /logs — List operational audit logs

**Frontend caller:** `LogsPage.jsx` (route `/logs`) → `useTradingStore.logs`

**Query params (all optional):**
| Param | Type | Description |
|-------|------|-------------|
| `level` | string | Filter by level: `INFO \| WARNING \| ERROR` |
| `strategyId` | string | Filter by strategy ID (use `SYSTEM` for system-level events) |
| `startTime` | string (ISO) | Filter entries where `time >= startTime` |
| `endTime` | string (ISO) | Filter entries where `time <= endTime` |
| `search` | string | Free-text search within the `message` field |
| `limit` | integer | Max results (default: 100) |
| `offset` | integer | Pagination offset (default: 0) |

**Response success (200 OK):**
```json
{
  "ok": true,
  "logs": [
    { "id": "LOG-1012", "time": "2026-12-04T14:12:08", "level": "INFO", "strategyId": "STRAT-01", "message": "Protective SL order ORD-9048 placed for NIFTY 31DEC FUT (150 qty @ ₹24,340.00)." },
    { "id": "LOG-1011", "time": "2026-12-04T13:58:10", "level": "WARNING", "strategyId": "STRAT-04", "message": "Strategy paused by operator during midday consolidation window." },
    { "id": "LOG-1010", "time": "2026-12-04T13:44:11", "level": "ERROR", "strategyId": "STRAT-06", "message": "Strategy entered ERROR state: Order ORD-9044 (SBIN) rejected — RMS trigger sync timeout (ERR_RMS_408)." }
  ],
  "count": 3,
  "total": 10
}
```

Logs are returned newest-first. The `total` field reflects the unfiltered count; `count` is the number returned in this page.

---

## 10.2 — Log Creation (Internal — Not a frontend REST call)

> **FIX:** This was incorrectly listed as `POST /logs` in the original spec. `loggingService.createLogEvent()` and `prependLogEvent()` are **pure client-side functions** in Phase 1 — they create in-memory log objects and never make HTTP calls.

> In Phase 2, log entries are created as **side effects** of other backend operations (strategy start/stop, kill switch, risk breach, etc.), not via a dedicated frontend → backend log creation call. The backend should write log entries internally within each service method. There is no public `POST /logs` endpoint that the frontend calls directly.

**Internal log entry shape (for backend service implementations):**
```json
{ "id": "LOG-2001", "time": "2026-12-04T14:18:24", "level": "INFO", "strategyId": "STRAT-01", "message": "Strategy \"NIFTY Opening Range Breakout\" started in LIVE mode." }
```

**ID format:** `LOG-<sequential_integer>` starting from `LOG-1001`.  
**Log levels:** `INFO | WARNING | ERROR`

---

## Logged Event Catalog

Every backend service method that mutates state must write a log entry. The following table documents all required log messages:

| Triggering action | Level | Message template |
|-------------------|-------|-----------------|
| `startStrategy` | INFO | `Strategy "<name>" started in <MODE> mode.` |
| `pauseStrategy` | INFO | `Strategy "<name>" paused by operator.` |
| `stopStrategy` | INFO | `Strategy "<name>" stopped by operator.` |
| `acknowledgeStrategyError` | INFO | `Error acknowledged on "<name>" (<prevError \| "fault cleared">). Status set to Stopped.` |
| `setStrategyMode` | WARNING (→live) / INFO (→paper) | `Strategy "<name>" trading mode switched from <OLD> to <NEW>.` |
| `updateStrategyCapital` | INFO | `Allocated capital for "<name>" updated to ₹<cap>.` |
| `squareOffPosition` | INFO | `Squared off <symbol> (<side> <qty> qty @ ₹<ltp>). Realized P&L: <signedPnL>.` |
| `cancelOpenOrder` | INFO | `Cancelled open <type> order <id> (<symbol> <side> <qty> qty @ ₹<price>).` |
| `submitOrder` (executed) | INFO | `Order <id> executed: opened <side> <qty> <symbol> @ ₹<price>.` |
| `submitOrder` (rejected) | WARNING | `Order <id> (<symbol> <side> <qty> qty) rejected: <reason> (max <maxOrderQty>).` |
| `submitOrder` (open) | INFO | `Placed open <type> order <id> (<symbol> <side> <qty> qty @ ₹<price>).` |
| `saveRiskSettings` | INFO | `Risk limits saved — Daily Loss: ₹<limit>, Max Strategy Capital: ₹<cap>, Max Open Positions: <pos>, Max Order Qty: <qty>.` |
| `saveRiskSettings` (immediate breach) | ERROR | `Updated daily loss limit (₹<limit>) immediately breached by current P&L (₹<pnl>). All strategies stopped.` |
| `executeKillSwitch` | ERROR | `GLOBAL KILL SWITCH EXECUTED at <HH:MM>: All active strategies stopped (Error states preserved), <N> open order(s) cancelled[, <N> position(s) squared off].` |
| Daily loss breach (tick) | ERROR | `Daily loss limit breached (₹<pnl> vs -₹<limit> limit). All active strategies stopped for the day.` |
| Broker connection restored | INFO | `Broker connection restored (Kite Connect OMS).` |
| Broker connection lost | ERROR | `Broker connection lost! Strategy Start controls locked until connection recovers.` |

---

## Log Levels

| Level | Usage |
|-------|-------|
| `INFO` | Strategy started/paused/stopped, order placed/executed, position squared off, capital updated, broker reconnected |
| `WARNING` | Order rejected (qty limit / max positions), mode switched to LIVE |
| `ERROR` | Strategy entered ERROR state, daily loss limit breached, kill switch executed, broker disconnected |

---

## Seed Logs (Initial State)

10 seed log entries covering: SL order placement, strategy pause, ERROR state entry (ERR_RMS_408), qty-limit rejection, profit target reached, position closes, entry executions, market open.

---

## Implementation Notes

- Logs are immutable — the backend appends only, never deletes or updates individual entries.
- The `strategyId` field uses `"SYSTEM"` for events not tied to a specific strategy (risk settings, kill switch, broker connection, daily loss breach).
- Phase 2 must persist logs to the `logs` database table using the `Log` SQLAlchemy model.
- `GET /logs` must support all query filters. The `search` param performs a case-insensitive `LIKE` match on the `message` column.
