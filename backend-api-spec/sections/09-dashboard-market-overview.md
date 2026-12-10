# Section 9 — Dashboard & Market Overview

**Domain:** Dashboard aggregation & market snapshot  
**Contract source:** `src/store/useTradingStore.js`, `src/services/tradingDataProvider.js`, `src/data/initialMockData.js`  
**Frontend state:** `useTradingStore.account`, `useTradingStore.positions`, `useTradingStore.strategies`, `useTradingStore.riskSettings`, `useTradingStore.logs`, `useTradingStore.intradaySeries`, `useTradingStore.simulatedClockIso`  
**Auth required:** Yes (owner session)  
**Base URL (suggested):** `/api/v1/dashboard`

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

**5 stat cards:** Capital, Used Margin, Available Margin, Today's P&L, Trading Mode  
**Formatting:** INR (₹), 2 decimals, `en-IN`, `+`/`-` signs on P&L

---

## 9.2 GET /dashboard/intraday-pnl — Get intraday P&L series
**Frontend caller:** `IntradayPnLChart.jsx` → `useTradingStore.intradaySeries`, `useTradingStore.account.todayPnl`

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
*Note: Last point is the live current tick matching `account.todayPnl`. Series anchored 09:15 → current tick.*

---

## 9.3 GET /dashboard/strategies — Get strategies for dashboard table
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

**Capabilities:** sortable by `Today's P&L` / `Status`; filterable; lifecycle actions per row

---

## 9.4 GET /dashboard/risk-summary — Get risk summary for dashboard
**Frontend caller:** `RiskSummaryPanel.jsx` → `useTradingStore`

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "todayPnl": 12500.50,
  "accountCapital": 2500000,
  "positionsCount": 4,
  "strategiesCount": 6,
  "riskSettings": { "dailyLossLimit": 35000, "maxCapitalPerStrategy": 600000, "maxOpenPositions": 6, "maxOrderQty": 500 },
  "dailyLossLimitBreached": false,
  "dailyLossPct": 0,
  "openPosPct": 66.67,
  "totalAllocatedPct": 76,
  "maxStratCapPct": 83.33
}
```

---

## 9.5 GET /dashboard/positions — Get open positions (dashboard card)
**Frontend caller:** `PositionsTable.jsx` (embedded in dashboard) → `useTradingStore.positions`

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "positions": [
    { "id": "POS-101", "symbol": "NIFTY 31DEC FUT", "strategyId": "STRAT-01", "side": "BUY", "qty": 150, "avgPrice": 24385.50, "ltp": 24442.25, "unrealizedPnl": 8511.25 },
    { "id": "POS-102", "symbol": "BANKNIFTY 31DEC FUT", "strategyId": "STRAT-02", "side": "SELL", "qty": 60, "avgPrice": 52490.00, "ltp": 52398.50, "unrealizedPnl": 5490.00 },
    { "id": "POS-103", "symbol": "RELIANCE", "strategyId": "STRAT-03", "side": "BUY", "qty": 200, "avgPrice": 1312.40, "ltp": 1319.85, "unrealizedPnl": 1490.00 },
    { "id": "POS-104", "symbol": "HDFCBANK", "strategyId": "STRAT-03", "side": "SELL", "qty": 180, "avgPrice": 1794.00, "ltp": 1801.20, "unrealizedPnl": -1296.00 }
  ]
}
```

**Actions:** confirmation-gated Square Off per position

---

## 9.6 GET /dashboard/latest-alerts — Get latest 5 alert log entries
**Frontend caller:** `LatestAlertsPanel.jsx` → `useTradingStore.logs`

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

**Levels:** `INFO | WARNING | ERROR` — newest first, latest 5

---

## Market data / clock
- **Simulated clock:** `simulatedClockIso` (starts `2026-12-04T14:18:24`, advances 1s/tick)
- **Market state:** `account.marketOpen` (boolean), `account.brokerConnected` (boolean)
- **Stale data:** `isStaleData`, `staleSeconds` (threshold 5000 ms) — shown via `OperationalBanners.jsx`

---

## Mode badge
**Frontend caller:** `ModeBadge.jsx` → `useTradingStore.account.mode`

**Response:** `{ "mode": "live" }` or `{ "mode": "paper" }`
