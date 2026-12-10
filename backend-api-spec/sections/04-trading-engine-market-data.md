# Section 4 — Trading Engine & Market Data

**Domain:** Core trading / market data  
**Contract source:** `src/services/tradingDataProvider.js`, `src/store/useTradingStore.js`, `src/simulation/simulationEngine.js`, `src/hooks/useMarketSimulation.js`, `src/data/initialMockData.js`  
**Frontend state:** `src/store/useTradingStore.js` (Zustand)  
**Auth required:** Yes (owner session)  
**Base URL (suggested):** `/api/v1/trading`

---

## 4.1 GET /trading/snapshot — Get initial trading snapshot
**Frontend caller:** `useTradingStore` (initial state) → `tradingDataProvider.getInitialSnapshot()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "account": {
    "capital": 2500000,
    "usedMargin": 450000,
    "availableMargin": 2050000,
    "todayPnl": 12500.50,
    "mode": "live",
    "brokerConnected": true,
    "brokerName": "Kite Connect OMS",
    "marketOpen": true
  },
  "strategies": [
    {
      "id": "STRAT-01",
      "name": "NIFTY Opening Range Breakout",
      "description": "Captures directional momentum breakouts outside the 09:15–09:30 opening range...",
      "instruments": ["NIFTY 31DEC FUT"],
      "timeframe": "5m",
      "mode": "live",
      "status": "running",
      "lossLimitStopped": false,
      "allocatedCapital": 500000,
      "todayPnl": 3900.00,
      "tradesToday": 1,
      "errorMessage": null,
      "params": { "openingWindow": "09:15 – 09:30 IST", "atrPeriod": "14", "breakoutBufferPts": "12.50", "stopLossAtrMult": "1.4x", "trailingTargetAtrMult": "2.8x", "sessionSquareOff": "15:18 IST" }
    }
  ],
  "positions": [
    {
      "id": "POS-101",
      "symbol": "NIFTY 31DEC FUT",
      "strategyId": "STRAT-01",
      "side": "BUY",
      "qty": 150,
      "avgPrice": 24385.50,
      "ltp": 24442.25,
      "entryTime": "2026-12-04T10:32:48",
      "tickSize": 0.05,
      "volatility": 6.5,
      "marginRate": 0.14
    }
  ],
  "orders": [
    {
      "id": "ORD-9048",
      "time": "2026-12-04T14:12:08",
      "strategyId": "STRAT-01",
      "symbol": "NIFTY 31DEC FUT",
      "side": "SELL",
      "type": "SL",
      "qty": 150,
      "price": 24340.00,
      "status": "open",
      "reason": null
    }
  ],
  "trades": [
    {
      "id": "TRD-2408",
      "strategyId": "STRAT-05",
      "symbol": "FINNIFTY 08DEC 24200 CE",
      "side": "SELL",
      "qty": 160,
      "entryTime": "2026-12-04T09:46:05",
      "entryPrice": 134.80,
      "exitTime": "2026-12-04T12:41:33",
      "exitPrice": 118.40,
      "pnl": 2624.00
    }
  ],
  "riskSettings": {
    "dailyLossLimit": 35000,
    "maxCapitalPerStrategy": 600000,
    "maxOpenPositions": 6,
    "maxOrderQty": 500
  },
  "logs": [
    { "id": "LOG-1012", "time": "2026-12-04T14:12:08", "level": "INFO", "strategyId": "STRAT-01", "message": "Protective SL order ORD-9048 placed for NIFTY 31DEC FUT (150 qty @ ₹24,340.00)." }
  ],
  "intradaySeries": [
    { "time": "09:15", "pnl": 0 },
    { "time": "09:30", "pnl": 1420.00 },
    { "time": "14:18", "pnl": 12500.50 }
  ],
  "simulatedClockIso": "2026-12-04T14:18:24"
}
```

---

## Shared trading types

**Strategy:** `{ id, name, description, instruments: string[], timeframe, mode ('paper'|'live'), status ('running'|'paused'|'stopped'|'error'), lossLimitStopped, allocatedCapital, todayPnl, tradesToday, errorMessage, params: {...} }`

**Position:** `{ id, symbol, strategyId, side ('BUY'|'SELL'), qty, avgPrice, ltp, entryTime, tickSize, volatility, marginRate }`

**Order:** `{ id, time, strategyId, symbol, side, type ('MARKET'|'LIMIT'|'SL'), qty, price, status ('open'|'executed'|'rejected'|'cancelled'), reason }`

**Trade:** `{ id, strategyId, symbol, side, qty, entryTime, entryPrice, exitTime, exitPrice, pnl }`

**LogEvent:** `{ id, time, level ('INFO'|'WARNING'|'ERROR'), strategyId, message }`

**Account:** `{ capital, usedMargin, availableMargin, todayPnl, mode, brokerConnected, brokerName, marketOpen }`

**RiskSettings:** `{ dailyLossLimit, maxCapitalPerStrategy, maxOpenPositions, maxOrderQty }`

---

## 4.2 POST /trading/tick — Simulation tick (1-second market update)
**Frontend caller:** `useMarketSimulation` hook (mounted once in `AppShell.jsx`) → `useTradingStore.tickSimulation()` every 1000 ms

**Request payload:** `none` (operates on server-side state if moved to backend)

**Response success (200 OK):**
```json
{
  "tickCounter": 1001,
  "simulatedClockIso": "2026-12-04T14:19:25",
  "positions": [ { "id": "POS-101", "ltp": 24442.30, "strategyActive": true } ],
  "strategies": [ { "id": "STRAT-01", "status": "running", "todayPnl": 4200.00 } ],
  "account": { "todayPnl": 13200.75, "usedMargin": 450000, "availableMargin": 2049999.25 },
  "intradaySeries": [ { "time": "14:19", "pnl": 13200.75 } ],
  "dailyLossLimitBreached": false,
  "isStaleData": false,
  "staleSeconds": 0
}
```

**Behavior:**
- If feed paused OR broker disconnected OR market closed → stale-data check (≥5000 ms threshold)
- Else: advance clock by 1s, mark-to-market positions, recompute derived state, check daily-loss-limit breach

---

## 4.3 POST /trading/broker/toggle — Toggle broker connection
**Frontend caller:** `SimulationControlsPopover.jsx` → `useTradingStore.toggleBrokerConnection()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "brokerConnected": true, "message": "Broker connection restored (Kite Connect OMS)." }
```
*(or `brokerConnected: false` with error message)*

---

## 4.4 POST /trading/feed/toggle-pause — Toggle market feed pause
**Frontend caller:** `SimulationControlsPopover.jsx` → `useTradingStore.toggleFeedPause()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "feedPaused": true, "message": "Market feed paused." }
```

---

## 4.5 POST /trading/simulate/loss-breach — Demo: simulate daily loss breach
**Frontend caller:** Demo/ops controls

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "alreadyBreached": false, "tradeId": "TRD-2411", "todayPnl": -39250.00 }
```

**Response failure (409 Conflict):**
```json
{ "ok": false, "alreadyBreached": true, "message": "Daily loss limit already breached." }
```

---

## 4.6 POST /trading/reset-snapshot — Reset simulation snapshot
**Frontend caller:** Demo/ops reset control

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "snapshot": { ...full initial snapshot (same as 4.1)... } }
```

---

## Market data derived (read-only, computed server-side in Phase 2)

| Derived | Computed from | Frontend consumer |
|---------|---------------|-------------------|
| Intraday P&L series | `buildInitialIntradaySeries(todayPnl)` anchored 09:15→14:18 | `IntradayPnLChart.jsx`, `DashboardPage.jsx` |
| Used / available margin | `calculateUsedMargin(positions)` vs `account.capital` | `DashboardPage.jsx`, `RiskSummaryPanel.jsx` |
| Strategy intraday metrics | `computeStrategyIntradayMetrics(strategies, positions, trades, referenceDate)` | `StrategiesPage.jsx`, `StrategyDetailDrawer.jsx` |
| Stale-data detection | `STALE_DATA_THRESHOLD_MS = 5000` vs `lastUpdatedWallMs` | `tickSimulation`, `OperationalBanners.jsx` |

---

## Mock / Phase 1 notes
- `tradingDataProvider` is the single data-hydration abstraction — Phase 2 replaces `getInitialSnapshot()` with REST/WS snapshot endpoint.
- `tickSimulation` is the Phase 1 substitute for live broker WebSocket tick feed.
- Sequence counters: `orderSeq` starts 9050, `tradeSeq` 2410, `posSeq` 110.
- Reference date: `2026-12-04`; NSE session `09:15`–`15:30` IST; live clock starts `14:18:24`.
- Currency: INR (₹), 2 decimals, `en-IN`.
