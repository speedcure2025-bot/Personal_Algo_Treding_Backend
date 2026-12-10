# Section 8 — Performance & Trade Log

**Domain:** Performance analytics & trade history  
**Contract source:** `src/utils/financialMath.js`, `src/utils/csvExport.js`, `src/store/useTradingStore.js`  
**Frontend state:** `useTradingStore.trades`, `useTradingStore.strategies`, `useTradingStore.account.capital`  
**Auth required:** Yes (owner session)  
**Base URL:** `/api/v1/performance`

> **FIX:** Previous spec used `/api/v1` as the base URL for `/trades` and `/analytics` paths, which don't match any registered router in `api.py`. All endpoints in this section now use `/api/v1/performance` as the base, consistent with the `performance.router` registered in `api.py`.

---

## 8.1 GET /performance/trades — List trades with filters

**Frontend caller:** `TradeLogPage.jsx` → `useTradingStore.trades` (filtered client-side in Phase 1; this endpoint is for Phase 2)

**Query params (all optional):**
| Param | Type | Description |
|-------|------|-------------|
| `startDate` | string (ISO date) | Filter by exit date ≥ startDate |
| `endDate` | string (ISO date) | Filter by exit date ≤ endDate |
| `rangeId` | string | Shortcut range: `today \| 1w \| 1m \| 3m \| 1y \| all` (overrides startDate/endDate if provided) |
| `strategyId` | string | Filter by strategy ID |
| `symbol` | string | Filter by symbol |
| `pnlOutcome` | string | `all \| profit \| loss` |

**Response success (200 OK):**
```json
{
  "ok": true,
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
  "count": 1,
  "total": 440,
  "filtersApplied": { "pnlOutcome": "profit", "rangeId": "1m" }
}
```

---

## 8.2 GET /performance/trades/export/csv — Export filtered trades as CSV

> **FIX:** Endpoint path corrected from `GET /trades/export/csv` to `GET /performance/trades/export/csv`.

> **NOTE:** In Phase 1 CSV export is entirely browser-side using `generateCsvContent(headers, rows)` + `downloadCsvFile(filename, headers, rows)` from `csvExport.js` — no backend call is made. This endpoint is for Phase 2 server-side export (useful for large datasets). The function names `exportToCsv` previously listed in the spec do not exist in the codebase; the actual exports are `generateCsvContent` and `downloadCsvFile`.

**Frontend consumer:** `TradeLogPage.jsx` download button (Phase 2)

**Query params:** same as 8.1

**Response success (200 OK):**
```
Content-Type: text/csv; charset=utf-8
Content-Disposition: attachment; filename="trade-log-2026-12-04.csv"
```

**CSV format (RFC-4180):**
```
id,strategyId,symbol,side,qty,entryTime,entryPrice,exitTime,exitPrice,pnl
TRD-2408,STRAT-05,"FINNIFTY 08DEC 24200 CE",SELL,160,2026-12-04T09:46:05,134.80,2026-12-04T12:41:33,118.40,2624.00
```

Fields containing commas, double-quotes, or newlines must be enclosed in double-quotes with internal double-quotes doubled (RFC-4180 §2).

---

## 8.3 POST /performance/analytics/filter-trades-by-range — Filter trades by date range preset

> **FIX:** Endpoint path corrected from `POST /analytics/filter-trades-by-range`. No `/analytics` router exists in `api.py` — all analytics endpoints belong under `/performance`.

**Frontend consumer:** `PerformancePage.jsx` → `filterTradesByRange(trades, rangeId, referenceDate)` (client-side in Phase 1)

**Request payload:**
```json
{ "trades": [], "rangeId": "1m", "referenceDate": "2026-12-04" }
```
*`rangeId` ∈ `today | 1w | 1m | 3m | 1y | all`*

**Range → cutoff mapping:**
| rangeId | Days back from referenceDate |
|---------|------------------------------|
| `today` | 0 (only referenceDate) |
| `1w` | 7 |
| `1m` | 30 |
| `3m` | 90 |
| `1y` | 365 |
| `all` | no filter |

**Response success (200 OK):**
```json
{ "trades": [] }
```

---

## 8.4 POST /performance/analytics/position-pnl — Calculate position unrealized P&L

> **FIX:** Endpoint path corrected from `POST /analytics/position-pnl`. Also duplicated as `POST /utils/calculate-position-pnl` (Section 13) — the canonical path is here.

**Request payload:**
```json
{ "position": { "side": "BUY", "qty": 150, "avgPrice": 24385.50, "ltp": 24442.25 } }
```

**Formula:** `BUY → (ltp − avgPrice) × qty`; `SELL → (avgPrice − ltp) × qty`; result rounded to 2 decimal places.

**Response success (200 OK):**
```json
{ "pnl": 8511.25 }
```

---

## 8.5 POST /performance/analytics/used-margin — Calculate total used margin

> **FIX:** Endpoint path corrected from `POST /analytics/used-margin`. Also duplicated as `POST /utils/calculate-used-margin` (Section 13) — the canonical path is here.

**Request payload:**
```json
{ "positions": [ { "qty": 150, "avgPrice": 24385.50, "marginRate": 0.14 } ] }
```

**Formula:** `sum(position.qty × position.avgPrice × position.marginRate)` rounded to 2 decimal places.

**Response success (200 OK):**
```json
{ "usedMargin": 512096.25 }
```

---

## 8.6 POST /performance/analytics/strategy-intraday-metrics — Compute strategy intraday P&L metrics

> **FIX:** Endpoint path corrected from `POST /analytics/strategy-intraday-metrics`.

**Request payload:**
```json
{ "strategies": [], "positions": [], "trades": [], "referenceDate": "2026-12-04" }
```

**Response success (200 OK):**
```json
{
  "strategies": [
    { "id": "STRAT-01", "todayPnl": 3900.00, "tradesToday": 1 }
  ]
}
```

**Computation per strategy:**
- `todayPnl` = sum of `trade.pnl` where `trade.exitTime` starts with `referenceDate` AND `trade.strategyId` matches, plus sum of unrealized P&L across open positions for the strategy
- `tradesToday` = count of such completed trades

---

## 8.7 POST /performance/analytics/performance-chart-data — Build equity curve and daily P&L data

> **FIX:** Endpoint path corrected from `POST /analytics/performance-chart-data`. Response field names and request payload corrected to match the actual `buildPerformanceChartData()` function in `financialMath.js`.

**Request payload:**
```json
{
  "allTrades": [],
  "rangeTrades": [],
  "rangeId": "1m",
  "sessionOpeningCapital": 2500000,
  "referenceDate": "2026-12-04"
}
```

| Field | Description |
|-------|-------------|
| `allTrades` | All historical trades (used to compute `sessionRealizedPnl` from referenceDate onward) |
| `rangeTrades` | Pre-filtered trades for the selected range (from endpoint 8.3) |
| `rangeId` | Range identifier (`today \| 1w \| 1m \| 3m \| 1y \| all`) |
| `sessionOpeningCapital` | Account capital at session open (`account.capital`) |
| `referenceDate` | NSE session reference date (`2026-12-04`) |

**Response success (200 OK):**
```json
{
  "startingEquity": 2487500.00,
  "endingEquity": 2512500.00,
  "currentRealizedEquity": 2512500.00,
  "netPnl": 25000.00,
  "maxDrawdown": -3200.00,
  "equityPoints": [
    { "axisLabel": "09:15", "label": "Session Open (09:15)", "equity": 2500000, "stepPnl": 0, "pnl": 0, "isBaseline": true },
    { "axisLabel": "10:32", "label": "10:32 · NIFTY 31DEC FUT", "equity": 2503900, "stepPnl": 3900, "pnl": 3900, "isBaseline": false }
  ],
  "pnlBars": [
    { "axisLabel": "10:32", "label": "10:32 · NIFTY 31DEC FUT", "equity": 2503900, "stepPnl": 3900, "pnl": 3900, "isBaseline": false }
  ]
}
```

**Field definitions:**
| Field | Description |
|-------|-------------|
| `startingEquity` | `currentRealizedEquity − rangeNetPnl` — baseline before the range's first trade |
| `endingEquity` | Equity after the last trade in the range |
| `currentRealizedEquity` | `sessionOpeningCapital + todayRealizedPnl` |
| `netPnl` | Sum of pnl across all rangeTrades |
| `maxDrawdown` | Maximum peak-to-trough drawdown (negative number) |
| `equityPoints` | Array including one baseline anchor + one point per trade (today) or per day (multi-day ranges) |
| `pnlBars` | Same array without the baseline anchor point — used for the daily P&L bar chart |

**equityPoint shape:**
```
{ axisLabel: string, label: string, equity: number, stepPnl: number, pnl: number, isBaseline: boolean }
```

> **Important:** Frontend components `EquityCurveChart.jsx` and `DailyPnLChart.jsx` consume `equityPoints` and `pnlBars` respectively. Use these exact field names — not `equityCurve` or `dailyPnlBars`.

---

## 8.8 POST /performance/analytics/strategy-performance-stats — Per-strategy performance statistics

> **FIX (critical):** Response shape corrected. Previous spec returned a dict keyed by strategy ID. The actual `calculateStrategyPerformanceStats()` function returns an **array**. Field names also corrected: `avgWin`/`avgLoss`/`maxDrawdown` (not `averageWin`/`averageLoss`/`maximumDrawdown`). The array must include `strategyId`, `strategyName`, `mode`, and `status` fields that `StrategyStatsTable.jsx` uses to render the table.

**Request payload:**
```json
{ "strategies": [], "trades": [] }
```

**Response success (200 OK) — array, not dict:**
```json
{
  "stats": [
    {
      "strategyId": "STRAT-01",
      "strategyName": "NIFTY Opening Range Breakout",
      "mode": "live",
      "status": "running",
      "totalPnl": 15420.00,
      "trades": 12,
      "winRate": 75.0,
      "avgWin": 2100.00,
      "avgLoss": -850.00,
      "maxDrawdown": -3200.00
    }
  ]
}
```

**Field definitions:**
| Field | Formula |
|-------|---------|
| `winRate` | `(wins / totalTrades) × 100`, rounded to 1 decimal |
| `avgWin` | Average P&L of trades where `pnl > 0` |
| `avgLoss` | Average P&L of trades where `pnl < 0` (negative number) |
| `maxDrawdown` | Max peak-to-trough cumulative P&L drawdown (negative number) |

---

## Performance Ranges

| rangeId | Label | Days back |
|---------|-------|-----------|
| `today` | Today | current date only |
| `1w` | 1W | 7 |
| `1m` | 1M | 30 |
| `3m` | 3M | 90 |
| `1y` | 1Y | 365 |
| `all` | All | no filter |

---

## Implementation Notes

- In Phase 1, all analytics (8.3–8.8) run client-side in `financialMath.js`. Phase 2 may move them to backend aggregation queries for performance.
- CSV export (8.2) is browser-only in Phase 1 using `generateCsvContent(headers, rows)` and `downloadCsvFile(filename, headers, rows)`. The function `exportToCsv` does not exist — do not reference it.
- `equityPoints` and `pnlBars` are the correct field names for chart data — not `equityCurve` or `dailyPnlBars`.
- `strategyPerformanceStats` response is an array — not a dict keyed by strategy ID.
