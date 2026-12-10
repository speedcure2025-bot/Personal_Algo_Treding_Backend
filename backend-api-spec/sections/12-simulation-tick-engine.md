# Section 12 — Simulation & Tick Engine

**Domain:** Simulated market engine (Phase 1 substitute for live broker WebSocket feed)  
**Contract source:** `src/simulation/simulationEngine.js`, `src/hooks/useMarketSimulation.js`, `src/store/useTradingStore.js` (`tickSimulation`)  
**Frontend state:** `useTradingStore.tickCounter`, `useTradingStore.simulatedClockIso`, `useTradingStore.lastUpdatedWallMs`, `useTradingStore.feedPaused`, `useTradingStore.isStaleData`, `useTradingStore.staleSeconds`  
**Auth required:** Yes (owner session)  
**Base URL (suggested):** `/api/v1/simulation`

---

## 12.1 POST /simulation/tick — Single 1-second market tick
**Frontend caller:** `useMarketSimulation` hook (mounted once in `AppShell.jsx`) → `setInterval(tickSimulation, SIMULATION_TICK_MS = 1000ms)`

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

**Logic:**
1. If `feedPaused` OR `!brokerConnected` OR `!marketOpen` → stale-data check:
   - `elapsedMs = now - lastUpdatedWallMs`
   - `isStale = elapsedMs >= STALE_DATA_THRESHOLD_MS (5000)`
   - `staleSeconds = floor(elapsedMs / 1000)`
   - Update `isStaleData`, `staleSeconds` if changed; return
2. Else:
   - `tickCounter += 1`
   - `simulatedClockIso = advanceSimulatedClock(clock, 1 second)`
   - `positions = computeNextSimulatedPositions(positions, strategies, tickCounter)` (mark-to-market LTP jitter)
   - `derived = recomputeDerivedState(...)` (strategies, account, intraday series)
   - Check `isDailyLossLimitBreached(derived.account.todayPnl, riskSettings)` → if newly breached: stop all strategies, log ERROR, push toast
   - Commit store: tick, clock, positions, strategies, account, intraday series, logs, dailyLossLimitBreached, reset stale flags

---

## 12.2 POST /simulation/positions/mark-to-market — Compute next simulated positions
**Contract source:** `src/simulation/simulationEngine.js` → `computeNextSimulatedPositions(positions, strategies, tickCount)`

**Request payload:**
```json
{ "positions": [ ... ], "strategies": [ ... ], "tickCount": 1001 }
```

**Response success (200 OK):**
```json
{
  "positions": [
    { "id": "POS-101", "ltp": 24442.30, "strategyActive": true, ... }
  ]
}
```

**Formula:**
- `wave = sin((tickCount + index*7) * 0.45) * 0.35`
- `jitter = (random - 0.485) * volatility`
- `rawDelta = wave * (volatility * 0.4) + jitter`
- `snappedTicks = round(rawDelta / tickSize)`
- `delta = snappedTicks * tickSize`
- `nextLtp = max(tickSize, round((ltp + delta) * 100) / 100)`
- Positions mark-to-market even if strategy is paused/stopped (exchange-held positions still move)

---

## 12.3 POST /simulation/clock/advance — Advance simulated clock
**Contract source:** `src/simulation/simulationEngine.js` → `advanceSimulatedClock(isoString, seconds)`

**Request payload:**
```json
{ "isoString": "2026-12-04T14:18:24", "seconds": 1 }
```

**Response success (200 OK):**
```json
{ "nextClockIso": "2026-12-04T14:18:25" }
```

---

## 12.4 POST /simulation/broker/toggle — Toggle broker connection
**Frontend caller:** `SimulationControlsPopover.jsx` → `useTradingStore.toggleBrokerConnection()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "brokerConnected": true, "message": "Broker connection restored (Kite Connect OMS)." }
```
*(or `brokerConnected: false` with error message and logs)*

---

## 12.5 POST /simulation/feed/toggle-pause — Toggle market feed pause
**Frontend caller:** `SimulationControlsPopover.jsx` → `useTradingStore.toggleFeedPause()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "feedPaused": true, "message": "Market feed paused." }
```

---

## 12.6 POST /simulation/reset — Reset simulation snapshot
**Frontend caller:** Demo/ops reset control → `useTradingStore.resetSimulationSnapshot()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "snapshot": { ...full initial snapshot (same as Section 4.1)... } }
```

---

## Constants
| Constant | Value | Meaning |
|----------|-------|---------|
| `SIMULATION_TICK_MS` | 1000 | Tick interval (1 second) |
| `STALE_DATA_THRESHOLD_MS` | 5000 | Stale-data warning threshold (5 seconds) |
| `REFERENCE_DATE` | `2026-12-04` | NSE session reference date |
| `CURRENCY_SYMBOL` | `₹` | INR |

---

## Mock / Phase 1 notes
- The tick engine is entirely client-side simulated — no real market data feed in Phase 1.
- Phase 2 replaces `tickSimulation` with WebSocket/REST broker-engine adapters (tick prices from broker OMS).
- Stale-data detection (`isStaleData`, `staleSeconds`) surfaces via `OperationalBanners.jsx` / `StaleDataWarning` evidence.
