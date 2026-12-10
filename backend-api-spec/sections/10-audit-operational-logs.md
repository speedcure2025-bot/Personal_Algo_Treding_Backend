# Section 10 — Audit & Operational Logs

**Domain:** Operational audit logging  
**Contract source:** `src/services/loggingService.js` (`createLogEvent`), `src/store/useTradingStore.js` (`logs` state + `prependLogEvent` calls), `src/data/initialMockData.js` (`INITIAL_LOGS`)  
**Frontend state:** `useTradingStore.logs`  
**Auth required:** Yes (owner session)  
**Base URL (suggested):** `/api/v1/logs`

---

## 10.1 GET /logs — Get operational audit log
**Frontend caller:** `LogsPage.jsx` (route `/logs`) → `useTradingStore.logs`

**Request payload:** `none` (query params: `level?`, `strategyId?`, `limit?`, `offset?`)

**Response success (200 OK):**
```json
{
  "ok": true,
  "logs": [
    { "id": "LOG-1012", "time": "2026-12-04T14:12:08", "level": "INFO", "strategyId": "STRAT-01", "message": "Protective SL order ORD-9048 placed for NIFTY 31DEC FUT (150 qty @ ₹24,340.00)." },
    { "id": "LOG-1011", "time": "2026-12-04T13:58:10", "level": "WARNING", "strategyId": "STRAT-04", "message": "Strategy paused by operator during midday consolidation window." },
    { "id": "LOG-1010", "time": "2026-12-04T13:44:11", "level": "ERROR", "strategyId": "STRAT-06", "message": "Strategy entered ERROR state: Order ORD-9044 (SBIN) rejected — RMS trigger sync timeout (ERR_RMS_408)." },
    { "id": "LOG-1009", "time": "2026-12-04T13:18:05", "level": "WARNING", "strategyId": "STRAT-03", "message": "Order ORD-9041 (RELIANCE BUY 650 qty) rejected by risk pre-check: Qty limit (max 500)." },
    { "id": "LOG-1008", "time": "2026-12-04T12:41:35", "level": "INFO", "strategyId": "STRAT-05", "message": "Intraday profit target reached (+₹3,784.00). Both FinNifty short legs closed; strategy set to Stopped." }
  ],
  "count": 5,
  "total": 10
}
```

**Display:** newest-first operational audit log with level badges (INFO/WARNING/ERROR), strategy filter, time, message

---

## 10.2 POST /logs — Create log event (internal)
**Frontend caller:** All store actions via `prependLogEvent(state.logs, {...})` → `loggingService.createLogEvent({...})`

**Request payload:**
```json
{ "timeIso": "2026-12-04T14:18:24", "level": "INFO", "strategyId": "STRAT-01", "message": "Strategy \"NIFTY Opening Range Breakout\" started in LIVE mode." }
```

**Response success (200 OK):**
```json
{ "id": "LOG-2001", "time": "2026-12-04T14:18:24", "level": "INFO", "strategyId": "STRAT-01", "message": "Strategy \"NIFTY Opening Range Breakout\" started in LIVE mode." }
```

**Sequence:** `logCounter` starts at 2000 (incrementing); id format `LOG-<sequential>`

---

## Log levels
| Level | Usage examples |
|-------|----------------|
| `INFO` | strategy started/paused/stopped, order placed/executed, position squared off, capital updated, market opened |
| `WARNING` | strategy paused midday, order rejected (qty limit / max positions), MFA/code failures, session expiry |
| `ERROR` | strategy entered ERROR state, daily loss limit breached, kill switch executed, broker disconnected |

---

## Logged event catalog (from store actions)

| Action | Level | Message template |
|--------|-------|------------------|
| startStrategy | INFO | `Strategy "<name>" started in <MODE> mode.` |
| pauseStrategy | INFO | `Strategy "<name>" paused by operator.` |
| stopStrategy | INFO | `Strategy "<name>" stopped by operator.` |
| acknowledgeStrategyError | INFO | `Error acknowledged on "<name>" (<error>). Status set to Stopped.` |
| setStrategyMode | WARNING/INFO | `Strategy "<name>" trading mode switched from <OLD> to <NEW>.` |
| updateStrategyCapital | INFO | `Allocated capital for "<name>" updated to ₹<cap>.` |
| squareOffPosition | INFO | `Squared off <symbol> (<side> <qty> qty @ ₹<ltp>). Realized P&L: <signedPnL>.` |
| cancelOpenOrder | INFO | `Cancelled open <type> order <id> (<symbol> <side> <qty> qty @ ₹<price>).` |
| submitSimulatedOrder (executed) | INFO | `Order <id> executed: opened <side> <qty> <symbol> @ ₹<price>.` |
| submitSimulatedOrder (rejected) | WARNING | `Order <id> (<symbol> <side> <qty> qty) rejected: <reason> (max <maxOrderQty>).` |
| submitSimulatedOrder (open) | INFO | `Placed open <type> order <id> (<symbol> <side> <qty> qty @ ₹<price>).` |
| saveRiskSettings (breach) | ERROR | `Updated daily loss limit (₹<limit>) immediately breached by current P&L (₹<pnl>). All strategies stopped.` |
| executeKillSwitch | ERROR | `GLOBAL KILL SWITCH EXECUTED at <HH:MM>: All active strategies stopped..., <N> open order(s) cancelled[, <N> position(s) squared off].` |
| daily loss breach (tick) | ERROR | `Daily loss limit breached (₹<pnl> vs -₹<limit> limit). All active strategies stopped for the day.` |
| toggleBrokerConnection | INFO/ERROR | `Broker connection restored (Kite Connect OMS).` / `Broker connection lost! Strategy Start controls locked until connection recovers.` |
| simulateDailyLossBreach | ERROR | `Daily loss limit breached (₹<pnl> vs -₹<limit> limit). All active strategies set to 'Stopped - loss limit'...` |

---

## Seed logs (INITIAL_LOGS)
10 seed log events covering: SL order placement, strategy pause, ERROR state entry (ERR_RMS_408), qty-limit rejections, profit target reached, position closes, entry executions, market open.

---

## Mock / Phase 1 notes
- Logs are prepended (newest first) to an in-memory array; capped implicitly by UI display.
- `loggingService.createLogEvent` is a pure factory — Phase 2 may persist logs to a backend audit store.
- Log `id` format: `LOG-<sequential>` starting at `LOG-2001`.
