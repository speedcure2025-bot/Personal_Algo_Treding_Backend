# Section 12 — Simulation & Tick Engine

**Domain:** Simulated market engine (Phase 1 substitute for live broker WebSocket feed)  
**Contract source:** `src/simulation/simulationEngine.js`, `src/hooks/useMarketSimulation.js`, `src/store/useTradingStore.js`  
**Frontend state:** `useTradingStore.tickCounter`, `useTradingStore.simulatedClockIso`, `useTradingStore.feedPaused`, `useTradingStore.isStaleData`, `useTradingStore.staleSeconds`  
**Auth required:** Yes (owner session)  
**Base URL:** `/api/v1/simulation`

---

## 12.1 POST /simulation/tick — Single 1-second market tick

> **Phase 1 only.** In Phase 2 this endpoint is replaced by a WebSocket push feed. See Section 14 for the WebSocket contract.

**Frontend caller:** `useMarketSimulation` hook → `setInterval(tickSimulation, 1000ms)` mounted once in `AppShell.jsx`

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "tickCounter": 1001,
  "simulatedClockIso": "2026-12-04T14:19:25",
  "lastUpdatedWallMs": 1733307565000,
  "positions": [
    { "id": "POS-101", "ltp": 24442.30, "strategyActive": true }
  ],
  "strategies": [
    { "id": "STRAT-01", "status": "running", "todayPnl": 4200.00 }
  ],
  "account": {
    "todayPnl": 13200.75,
    "usedMargin": 450000,
    "availableMargin": 2049999.25,
    "mode": "live"
  },
  "intradaySeries": [
    { "time": "14:19", "pnl": 13200.75 }
  ],
  "dailyLossLimitBreached": false,
  "isStaleData": false,
  "staleSeconds": 0
}
```

**Server-side tick logic:**
1. If `feedPaused` OR `brokerConnected = false` OR `marketOpen = false`:
   - Compute `elapsedMs = now − lastUpdatedWallMs`
   - `isStale = elapsedMs >= 5000`
   - `staleSeconds = floor(elapsedMs / 1000)`
   - Return stale state without updating prices
2. Else:
   - `tickCounter += 1`
   - Advance `simulatedClockIso` by 1 second
   - Mark-to-market all positions using the formula in 12.2
   - Recompute `account.todayPnl`, `account.usedMargin`, `account.availableMargin`, strategy `todayPnl`
   - Check daily loss limit breach → if newly breached: stop all strategies, append ERROR log
   - Return updated state

---

## 12.2 — Mark-to-Market Formula (Internal — Not a standalone REST endpoint)

> **FIX:** `POST /simulation/positions/mark-to-market` has been **removed** as a standalone REST endpoint. `computeNextSimulatedPositions()` is a pure function in `simulationEngine.js` with zero network calls. It runs entirely client-side as part of `tickSimulation`. The backend simulation tick (12.1) applies the same formula internally.

**Formula for each position (applied server-side during tick):**
```
wave         = sin((tickCounter + positionIndex × 7) × 0.45) × 0.35
jitter       = (random() − 0.485) × position.volatility
rawDelta     = wave × (position.volatility × 0.4) + jitter
snappedTicks = round(rawDelta / position.tickSize)
delta        = snappedTicks × position.tickSize
nextLtp      = max(position.tickSize, round((position.ltp + delta) × 100) / 100)
```

Positions are mark-to-market even if the owning strategy is paused or stopped (exchange-held positions continue to move while the market is open).

---

## 12.3 — Clock Advance Formula (Internal — Not a standalone REST endpoint)

> **FIX:** `POST /simulation/clock/advance` has been **removed** as a standalone REST endpoint. `advanceSimulatedClock()` is a pure function in `simulationEngine.js` that simply adds `seconds` to an ISO datetime string. It has no network call.

**Formula (applied server-side during tick):**
```
nextClockIso = currentClockIso + 1 second (ISO 8601)
```

---

## 12.4 POST /simulation/broker/toggle — Toggle broker connection

**Frontend caller:** `SimulationControlsPopover.jsx` → `useTradingStore.toggleBrokerConnection()`

**Request payload:** `none`

**Response success (200 OK — broker restored):**
```json
{ "ok": true, "brokerConnected": true, "message": "Broker connection restored (Kite Connect OMS)." }
```

**Response success (200 OK — broker disconnected):**
```json
{ "ok": true, "brokerConnected": false, "message": "Broker connection lost! Strategy Start controls locked until connection recovers." }
```

**Side effects:**
- Append INFO/ERROR log entry
- If disconnected: reset `lastUpdatedWallMs` for stale-data tracking; strategy Start buttons lock client-side

---

## 12.5 POST /simulation/feed/toggle-pause — Toggle market feed pause

**Frontend caller:** `SimulationControlsPopover.jsx` → `useTradingStore.toggleFeedPause()`

**Request payload:** `none`

**Response success (200 OK — paused):**
```json
{ "ok": true, "feedPaused": true, "message": "Market feed paused. Stale-data warning will trigger after 5 seconds." }
```

**Response success (200 OK — resumed):**
```json
{ "ok": true, "feedPaused": false, "message": "1-second market ticks resumed." }
```

---

## 12.6 POST /simulation/reset — Reset simulation to initial seed state

> **Demo only** — gate behind `ENVIRONMENT=development`.

**Frontend caller:** Demo/ops reset control → `useTradingStore.resetSimulationSnapshot()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "snapshot": { "...full initial snapshot (same shape as Section 4.1)..." } }
```

---

## Constants

| Constant | Value | Meaning |
|----------|-------|---------|
| `SIMULATION_TICK_MS` | 1000 | Tick interval (milliseconds) |
| `STALE_DATA_THRESHOLD_MS` | 5000 | Stale-data warning threshold (milliseconds) |
| `REFERENCE_DATE` | `2026-12-04` | NSE session reference date |
| `SESSION_OPEN` | `09:15 IST` | Market open time |
| `SESSION_CLOSE` | `15:30 IST` | Market close time |

---

## Implementation Notes

- `computeNextSimulatedPositions` and `advanceSimulatedClock` are client-side pure functions — do not expose them as REST endpoints.
- The tick endpoint (12.1) is a Phase 1 simulation facility. The backend should not implement it as a production-grade feed endpoint. In Phase 2 it is superseded by the WebSocket feed (Section 14).
- `POST /simulation/broker/toggle` and `POST /simulation/feed/toggle-pause` are the canonical paths. `POST /trading/broker/toggle` and `POST /trading/feed/toggle-pause` in Section 4 are aliases that delegate here.
