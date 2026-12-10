# Section 9 — Dashboard & Market Overview

**Domain:** Dashboard aggregation & market snapshot  
**Contract source:** `src/store/useTradingStore.js`, `src/services/tradingDataProvider.js`  
**Frontend state:** `useTradingStore.account`, `useTradingStore.positions`, `useTradingStore.strategies`, `useTradingStore.riskSettings`, `useTradingStore.logs`, `useTradingStore.intradaySeries`  
**Auth required:** Yes (owner session)  
**Base URL:** `/api/v1/dashboard`

---

## 9.1 GET /dashboard/summary — Get dashboard account summary

**Frontend caller:** `DashboardPage.jsx` → `useTradingStore.account`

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
  "positionsCount": 4,
  "strategiesCount": 6,
  "runningStrategiesCount": 4,
  "simulatedClockIso": "2026-12-04T14:18:24"
}
```

**Dashboard stat cards:** Capital, Used Margin, Available Margin, Today's P&L, Trading Mode

**Formatting:** INR (₹), 2 decimal places, `en-IN` locale, explicit `+`/`-` prefix on P&L values.

---

## 9.2 GET /dashboard/intraday-pnl — Get intraday P&L series

**Frontend caller:** `IntradayPnLChart.jsx` → `useTradingStore.intradaySeries`

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "intradaySeries": [
    { "time": "09:15", "pnl": 0 },
    { "time": "09:30", "pnl": 1420.00 },
    { "time": "09:45", "pnl": 3180.50 },
    { "time": "14:18", "pnl": 12500.50 }
  ],
  "todayPnl": 12500.50,
  "simulatedClockIso": "2026-12-04T14:18:24"
}
```

**Series rules:**
- Always starts with `{ "time": "09:15", "pnl": 0 }` as the session-open anchor
- Last point matches `account.todayPnl` exactly
- Points are appended each minute; if two consecutive points fall in the same minute, replace rather than append

---

## 9.3 GET /dashboard/strategies — Get strategies summary for dashboard table

**Frontend caller:** `DashboardStrategiesTable.jsx` → `useTradingStore.strategies`

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "strategies": [
    { "id": "STRAT-01", "name": "NIFTY Opening Range Breakout", "status": "running", "todayPnl": 3900.00, "mode": "live" },
    { "id": "STRAT-02", "name": "BankNifty VWAP Mean Reversion", "status": "running", "todayPnl": 3870.00, "mode": "live" },
    { "id": "STRAT-03", "name": "LargeCap Stat-Arb Pair", "status": "running", "todayPnl": 0, "mode": "paper" },
    { "id": "STRAT-04", "name": "IT Sector Momentum Pullback", "status": "paused", "todayPnl": 0, "mode": "live" },
    { "id": "STRAT-05", "name": "FinNifty Intraday Theta Scalp", "status": "stopped", "todayPnl": 3784.00, "mode": "paper" },
    { "id": "STRAT-06", "name": "PSU Bank Volatility Breakout", "status": "error", "todayPnl": 0, "mode": "live" }
  ]
}
```

---

## 9.4 GET /dashboard/risk-summary — Get risk summary for dashboard panel

**Frontend caller:** `RiskSummaryPanel.jsx` → `useTradingStore`

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "todayPnl": 12500.50,
  "accountCapital": 2500000,
  "positionsCount": 4,
  "strategiesCount": 6,
  "riskSettings": {
    "dailyLossLimit": 35000,
    "maxCapitalPerStrategy": 600000,
    "maxOpenPositions": 6,
    "maxOrderQty": 500
  },
  "dailyLossLimitBreached": false,
  "dailyLossPct": 0,
  "openPosPct": 66.67,
  "totalAllocatedPct": 76,
  "maxStratCapPct": 83.33
}
```

---

## 9.5 GET /dashboard/positions — Get open positions for dashboard card

> **FIX:** `unrealizedPnl` removed from the position response shape. It is not a stored field — it is computed client-side. See Section 6.1 for the canonical position shape and the formula. The position shape here is identical to Section 6.1.

**Frontend caller:** `PositionsTable.jsx` (embedded in dashboard) → `useTradingStore.positions`

**Request payload:** `none`

**Response success (200 OK):**
```json
{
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
  "count": 4
}
```

**Client-side computation:** The dashboard computes `unrealizedPnl` from `(ltp − avgPrice) × qty` for BUY, `(avgPrice − ltp) × qty` for SELL. The backend must never include this computed field in any position response.

---

## 9.6 GET /dashboard/latest-alerts — Get latest 5 operational log entries

**Frontend caller:** `LatestAlertsPanel.jsx` → `useTradingStore.logs` (latest 5)

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "logs": [
    { "id": "LOG-1012", "time": "2026-12-04T14:12:08", "level": "INFO", "strategyId": "STRAT-01", "message": "Protective SL order ORD-9048 placed for NIFTY 31DEC FUT (150 qty @ ₹24,340.00)." },
    { "id": "LOG-1011", "time": "2026-12-04T13:58:10", "level": "WARNING", "strategyId": "STRAT-04", "message": "Strategy paused by operator during midday consolidation window." },
    { "id": "LOG-1010", "time": "2026-12-04T13:44:11", "level": "ERROR", "strategyId": "STRAT-06", "message": "Strategy entered ERROR state: Order ORD-9044 (SBIN) rejected — RMS trigger sync timeout (ERR_RMS_408)." },
    { "id": "LOG-1009", "time": "2026-12-04T13:18:05", "level": "WARNING", "strategyId": "STRAT-03", "message": "Order ORD-9041 (RELIANCE BUY 650 qty) rejected by risk pre-check: Qty limit (max 500)." },
    { "id": "LOG-1008", "time": "2026-12-04T12:41:35", "level": "INFO", "strategyId": "STRAT-05", "message": "Intraday profit target reached (+₹3,784.00). Both FinNifty short legs closed; strategy set to Stopped." }
  ]
}
```

Returns the 5 most recent log entries, newest first. All three levels (`INFO`, `WARNING`, `ERROR`) are included.

---

## 9.7 GET /dashboard/feed-health — Get market feed health / stale-data state

> **NEW ENDPOINT** — Added because `OperationalBanners.jsx` reads `isStaleData` and `staleSeconds` from the store. In Phase 2, these values must come from the backend feed health state so the banner reflects the actual broker connection and data freshness.

**Frontend consumer:** `OperationalBanners.jsx`

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "brokerConnected": true,
  "marketOpen": true,
  "feedPaused": false,
  "isStaleData": false,
  "staleSeconds": 0,
  "lastTickAt": "2026-12-04T14:18:24.000Z"
}
```

**Stale-data rule:** `isStaleData = true` when `(now − lastTickAt) >= 5000 ms`. `staleSeconds = floor((now − lastTickAt) / 1000)`.

---

## Implementation Notes

- All dashboard endpoints are read-only aggregation views — they do not mutate state.
- `unrealizedPnl` must NOT be included in any position response from the backend. It is always computed client-side.
- Dashboard endpoints may be cached aggressively (e.g., 1-second TTL with stale-while-revalidate) since they are polled frequently.
- Position shape must remain consistent across Section 4.1 (snapshot), Section 6.1 (list), and Section 9.5 (dashboard). One canonical shape, no extra computed fields.
