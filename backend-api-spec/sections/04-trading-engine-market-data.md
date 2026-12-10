# Section 4 — Trading Engine & Market Data

**Domain:** Core trading / market data  
**Contract source:** `src/services/tradingDataProvider.js`, `src/store/useTradingStore.js`, `src/simulation/simulationEngine.js`, `src/hooks/useMarketSimulation.js`  
**Frontend state:** `src/store/useTradingStore.js` (Zustand)  
**Auth required:** Yes (owner session)  
**Base URL:** `/api/v1/trading`

---

## 4.1 GET /trading/snapshot — Get full initial trading snapshot

**Frontend caller:** `useTradingStore` initial hydration → `tradingDataProvider.getInitialSnapshot()`

Returns the complete application state in one call. Called once on app load. All derived fields (`usedMargin`, `availableMargin`, `todayPnl`, account `mode`) must be computed server-side before returning.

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
      "description": "Captures directional momentum breakouts...",
      "instruments": ["NIFTY 31DEC FUT"],
      "timeframe": "5m",
      "mode": "live",
      "status": "running",
      "lossLimitStopped": false,
      "allocatedCapital": 500000,
      "todayPnl": 3900.00,
      "tradesToday": 1,
      "errorMessage": null,
      "params": { "openingWindow": "09:15 – 09:30 IST", "atrPeriod": "14", "breakoutBufferPts": "12.50" }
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
    { "id": "LOG-1012", "time": "2026-12-04T14:12:08", "level": "INFO", "strategyId": "STRAT-01", "message": "Protective SL order placed." }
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

## 4.2 GET /trading/account — Get account state only

> **NEW ENDPOINT** — Added because `DashboardPage.jsx`, `RiskPage.jsx`, and `StrategiesPage.jsx` read account state independently and need a lightweight refresh endpoint without re-fetching the full snapshot.

**Frontend consumer:** Any page that needs `capital`, `brokerConnected`, `marketOpen`, `todayPnl`, `mode` without a full snapshot reload.

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "ok": true,
  "account": {
    "capital": 2500000,
    "usedMargin": 450000,
    "availableMargin": 2050000,
    "todayPnl": 12500.50,
    "mode": "live",
    "brokerConnected": true,
    "brokerName": "Kite Connect OMS",
    "marketOpen": true
  }
}
```

---

## 4.3 POST /trading/tick — Simulation tick (1-second market update)

> **Phase 1 only.** In Phase 2 this is replaced by a WebSocket push feed from the broker OMS. See Section 14 for the WebSocket contract.

**Frontend caller:** `useMarketSimulation` hook → `useTradingStore.tickSimulation()` every 1000 ms

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "tickCounter": 1001,
  "simulatedClockIso": "2026-12-04T14:19:25",
  "positions": [ { "id": "POS-101", "ltp": 24442.30, "strategyActive": true } ],
  "strategies": [ { "id": "STRAT-01", "status": "running", "todayPnl": 4200.00 } ],
  "account": { "todayPnl": 13200.75, "usedMargin": 450000, "availableMargin": 2049999.25, "mode": "live" },
  "intradaySeries": [ { "time": "14:19", "pnl": 13200.75 } ],
  "dailyLossLimitBreached": false,
  "isStaleData": false,
  "staleSeconds": 0
}
```

**Stale-data behavior:** If feed is paused OR broker disconnected OR market closed, do not mark-to-market. Instead return `{ isStaleData: true, staleSeconds: N }` where N = seconds since last live tick. Stale threshold: `5000 ms`.

---

## 4.4 POST /trading/broker/toggle — Toggle broker connection (simulation / ops)

> **FIX:** Duplicate removed. This endpoint and `POST /simulation/broker/toggle` (Section 12) are the same operation. The canonical path is `/simulation/broker/toggle`. This path is kept as an alias.

**Frontend caller:** `SimulationControlsPopover.jsx` → `useTradingStore.toggleBrokerConnection()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "brokerConnected": true, "message": "Broker connection restored (Kite Connect OMS)." }
```

**Note:** Canonical endpoint is `POST /simulation/broker/toggle` (Section 12.4). Backend should implement once and alias.

---

## 4.5 POST /trading/feed/toggle-pause — Toggle market feed pause (simulation / ops)

> **FIX:** Duplicate removed. This endpoint and `POST /simulation/feed/toggle-pause` (Section 12) are the same operation. The canonical path is `/simulation/feed/toggle-pause`. This path is kept as an alias.

**Frontend caller:** `SimulationControlsPopover.jsx` → `useTradingStore.toggleFeedPause()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "feedPaused": true, "message": "Market feed paused." }
```

**Note:** Canonical endpoint is `POST /simulation/feed/toggle-pause` (Section 12.5). Backend should implement once and alias.

---

## 4.6 POST /trading/simulate/loss-breach — Demo: inject daily loss breach

> **Demo only** — gate behind `ENVIRONMENT=development`.

**Frontend caller:** `SimulationControlsPopover.jsx` demo controls

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "alreadyBreached": false, "todayPnl": -39250.00 }
```

**Response (already breached — 409 Conflict):**
```json
{ "ok": false, "alreadyBreached": true, "message": "Daily loss limit already breached." }
```

---

## 4.7 POST /trading/reset-snapshot — Reset simulation to initial seed state

> **Demo only** — gate behind `ENVIRONMENT=development`.

**Frontend caller:** Demo/ops reset control → `useTradingStore.resetSimulationSnapshot()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "snapshot": { "...full initial snapshot (same shape as 4.1)..." } }
```

---

## Canonical Data Types

**Strategy:**
```
{
  id: string, name: string, description: string,
  instruments: string[], timeframe: string,
  mode: "paper" | "live",
  status: "running" | "paused" | "stopped" | "error",
  lossLimitStopped: boolean,
  allocatedCapital: number, todayPnl: number, tradesToday: number,
  errorMessage: string | null,
  params: Record<string, string>
}
```

**Position:**
```
{
  id: string, symbol: string, strategyId: string,
  side: "BUY" | "SELL",
  qty: number, avgPrice: number, ltp: number,
  entryTime: string (ISO),
  tickSize: number, volatility: number, marginRate: number
}
```

**Order:**
```
{
  id: string, time: string (ISO), strategyId: string,
  symbol: string, side: "BUY" | "SELL",
  type: "MARKET" | "LIMIT" | "SL",
  qty: number, price: number,
  status: "open" | "executed" | "rejected" | "cancelled",
  reason: string | null
}
```

**Trade:**
```
{
  id: string, strategyId: string, symbol: string,
  side: "BUY" | "SELL",
  qty: number,
  entryTime: string (ISO), entryPrice: number,
  exitTime: string (ISO), exitPrice: number,
  pnl: number
}
```

**Account:**
```
{
  capital: number, usedMargin: number, availableMargin: number,
  todayPnl: number,
  mode: "paper" | "live",
  brokerConnected: boolean, brokerName: string,
  marketOpen: boolean
}
```

**RiskSettings:**
```
{ dailyLossLimit: number, maxCapitalPerStrategy: number, maxOpenPositions: number, maxOrderQty: number }
```

---

## Server-Side Derived Fields

These values must be computed by the backend before returning any snapshot or account response:

| Field | Formula |
|-------|---------|
| `usedMargin` | `sum(position.qty × position.avgPrice × position.marginRate)` |
| `availableMargin` | `account.capital − usedMargin` |
| `todayPnl` | `sum(strategy.todayPnl)` across all strategies |
| `account.mode` | `"live"` if any strategy has `mode === "live"`, else `"paper"` |
| `strategy.todayPnl` | Today's realized P&L (closed trades) + unrealized P&L (open positions) for that strategy |
| `strategy.tradesToday` | Count of completed trades with `exitTime` on the reference date |

---

## Implementation Notes

- Reference date: `2026-12-04`; NSE session `09:15`–`15:30` IST.
- Currency: INR (₹), 2 decimal places, `en-IN` locale.
- `POST /trading/tick` is a Phase 1 simulation aid. In Phase 2, the broker WebSocket feed (Section 14) replaces this endpoint. The backend should not implement this as a persistent polling endpoint in production.
- `POST /trading/broker/toggle` and `POST /trading/feed/toggle-pause` are aliases for their canonical simulation counterparts in Section 12.
