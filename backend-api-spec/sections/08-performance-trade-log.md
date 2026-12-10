# Section 8 — Performance & Trade Log

**Domain:** Performance analytics & trade history  
**Contract source:** `src/store/useTradingStore.js` (trades/strategies/account), `src/utils/financialMath.js` (analytics functions), `src/utils/csvExport.js` (CSV export), `src/data/initialMockData.js` (seed trades)  
**Frontend state:** `useTradingStore.trades`, `useTradingStore.strategies`, `useTradingStore.account.capital`, `useTradingStore.simulatedClockIso`  
**Auth required:** Yes (owner session)  
**Base URL (suggested):** `/api/v1`

---

## 8.1 GET /trades — List trades with filters
**Frontend caller:** `TradeLogPage.jsx` → `useTradingStore.trades` (filtered client-side in Phase 1)

**Request payload (query params):**
| Param | Type | Description |
|-------|------|-------------|
| `startDate` | string (ISO) | Filter start date |
| `endDate` | string (ISO) | Filter end date |
| `strategyId` | string | Filter by strategy |
| `symbol` | string | Filter by symbol |
| `pnlOutcome` | string | `all` \| `profit` \| `loss` |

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
  "filtersApplied": { "pnlOutcome": "profit" }
}
```

---

## 8.2 GET /trades/export/csv — Export filtered trades as CSV
**Frontend caller:** `TradeLogPage.jsx` → `csvExport.exportToCsv(rows, filename)` (browser-side in Phase 1)

**Request payload (query params):** same as 8.1 (filters applied)

**Response success (200 OK):** `text/csv` file download (RFC-4180 escaped)

**CSV format (RFC-4180):**
```
id,strategyId,symbol,side,qty,entryTime,entryPrice,exitTime,exitPrice,pnl
TRD-2408,STRAT-05,"FINNIFTY 08DEC 24200 CE",SELL,160,"2026-12-04T09:46:05",134.80,"2026-12-04T12:41:33",118.40,2624.00
```

---

## Analytics functions (client-side in Phase 1; Phase 2 may expose as backend aggregation)

All functions in `src/utils/financialMath.js`:

### 8.3 POST /analytics/filter-trades-by-range — Filter trades by date range
**Request payload:**
```json
{ "trades": [ ... ], "rangeId": "1m", "referenceDate": "2026-12-04" }
```
*`rangeId` ∈ `today | 1w | 1m | 3m | 1y | all`*

**Response success (200 OK):**
```json
{ "trades": [ ...filtered trades... ] }
```

### 8.4 POST /analytics/position-pnl — Calculate position P&L
**Request payload:**
```json
{ "position": { "id": "POS-101", "symbol": "NIFTY 31DEC FUT", "side": "BUY", "qty": 150, "avgPrice": 24385.50, "ltp": 24442.25 } }
```

**Response success (200 OK):**
```json
{ "pnl": 8511.25 }
```
*Formula: BUY → `(ltp - avgPrice) * qty`; SELL → `(avgPrice - ltp) * qty`*

### 8.5 POST /analytics/used-margin — Calculate used margin
**Request payload:**
```json
{ "positions": [ { "qty": 150, "avgPrice": 24385.50, "marginRate": 0.14 }, ... ] }
```

**Response success (200 OK):**
```json
{ "usedMargin": 512096.25 }
```
*Formula: sum of `qty * avgPrice * marginRate`*

### 8.6 POST /analytics/strategy-intraday-metrics — Compute strategy intraday metrics
**Request payload:**
```json
{ "strategies": [ ... ], "positions": [ ... ], "trades": [ ... ], "referenceDate": "2026-12-04" }
```

**Response success (200 OK):**
```json
{ "strategies": [ { "id": "STRAT-01", "todayPnl": 3900.00, "tradesToday": 1 }, ... ] }
```

### 8.7 POST /analytics/performance-chart-data — Build performance chart data
**Request payload:**
```json
{ "trades": [ ... ], "rangeId": "1m", "referenceDate": "2026-12-04" }
```

**Response success (200 OK):**
```json
{ "equityCurve": [ ... ], "dailyPnlBars": [ ... ], "maxDrawdown": -5420.00 }
```

### 8.8 POST /analytics/strategy-performance-stats — Calculate per-strategy stats
**Request payload:**
```json
{ "strategies": [ ... ], "trades": [ ... ] }
```

**Response success (200 OK):**
```json
{
  "STRAT-01": { "totalPnl": 15420.00, "trades": 12, "winRate": 75, "averageWin": 2100.00, "averageLoss": -850.00, "maximumDrawdown": -3200.00 }
}
```

---

## Performance page
**Frontend caller:** `PerformancePage.jsx` (route `/performance`)

**Consumes:** `trades`, `strategies`, `account.capital`, `simulatedClockIso`

**Capabilities:**
- Period selector: `Today`, `1W`, `1M`, `3M`, `1Y`, `All` (`PERFORMANCE_RANGES`)
- Portfolio Equity Curve chart
- Daily/Session P&L bar chart
- Per-strategy statistics table: Total P&L, Trades, Win Rate, Average Win, Average Loss, Maximum Drawdown

**Derived:** `rangeTrades = filterTradesByRange(trades, selectedRange, REFERENCE_DATE)`; `chartModel` from `buildPerformanceChartData`; `strategyStats` from `calculateStrategyPerformanceStats`

---

## Trade Log page
**Frontend caller:** `TradeLogPage.jsx` (route `/trade-log`)

**Consumes:** `trades`, `strategies`, `simulatedClockIso`, `pushToast`

**Capabilities:** filter by date range, strategy, symbol, P&L outcome (`All`, `Profit only`, `Loss only`); RFC-4180 escaped browser CSV export of strictly filtered rows

---

## Seed trades (~440 trades spanning ~400 days up to 2026-12-04)
- Today trades (7): STRAT-01..STRAT-06 on NIFTY/BANKNIFTY/FINNIFTY/RELIANCE/TCS/SBIN/INFY
- Historical blueprints: deterministic P&L across past 400 days
- Symbols: NIFTY/BANKNIFTY/FINNIFTY futures & options, RELIANCE, HDFCBANK, TCS, INFY, SBIN, ICICIBANK

**Performance ranges:** `today` (1 day), `1w` (7 days), `1m` (30 days), `3m` (90 days), `1y` (365 days), `all` (no filter)
