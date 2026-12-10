# Section 13 — Utility / Shared Services

**Domain:** Shared utilities — formatting, financial math, CSV export, logging, toasts  
**Contract source:** `src/services/loggingService.js`, `src/services/riskValidationService.js`, `src/utils/financialMath.js`, `src/utils/formatters.js`, `src/utils/csvExport.js`, `src/store/useTradingStore.js`  
**Auth required:** N/A (all items in this section are client-side only)

> **CRITICAL FIX:** The majority of items originally listed in this section as backend REST endpoints are **pure client-side functions** that never make HTTP calls. They must NOT be implemented as backend endpoints. This section now documents them as frontend utilities only. The two canonical analytics endpoints that belong on the backend have been moved to Section 8 (`/performance/analytics/...`).

---

## Items Removed (Were Never Backend Endpoints)

The following were incorrectly listed as `POST /utils/...` endpoints in the original spec. Each is a pure JavaScript function with no network call:

| Original spec entry | Reality | Canonical location |
|---------------------|---------|-------------------|
| `POST /utils/create-log-event` | Pure factory function `createLogEvent()` in `loggingService.js` | Client-side only; logs persisted as side effects of backend operations |
| `POST /utils/format-currency` | `formatCurrency(value)` in `formatters.js` | Client-side only |
| `POST /utils/format-signed-pnl` | `formatSignedPnL(value)` in `formatters.js` | Client-side only |
| `POST /utils/format-time-hms` | `formatTimeHMS(isoString)` in `formatters.js` | Client-side only |
| `POST /utils/export-csv` | `downloadCsvFile(filename, headers, rows)` in `csvExport.js` | Client-side only (Blob + `URL.createObjectURL`) |
| `POST /utils/calculate-position-pnl` | `calculatePositionPnL(position)` in `financialMath.js` | Canonical backend endpoint: `POST /performance/analytics/position-pnl` (§8.4) |
| `POST /utils/calculate-used-margin` | `calculateUsedMargin(positions)` in `financialMath.js` | Canonical backend endpoint: `POST /performance/analytics/used-margin` (§8.5) |
| `POST /toast` | `pushToast()` Zustand store action | Client-side only; toasts are UI state, not persisted |

---

## Client-Side Utility Reference

This section documents the correct client-side function signatures for reference during Phase 2 integration work. These are the actual functions the frontend uses — backend developers should match data shapes to these contracts.

---

### Log Event Factory

**File:** `src/services/loggingService.js`

```js
// Creates a single log entry object (in-memory only, no HTTP call)
createLogEvent({ timeIso, level, strategyId, message })
// Returns: { id: "LOG-<n>", time, level, strategyId, message }

// Prepends a new log entry to an existing array (immutably)
prependLogEvent(logsArray, { timeIso, level, strategyId, message })
// Returns: { entry, logs: [newEntry, ...existingLogs] }
```

Log ID counter starts at 2000 and increments by 1 per entry.

---

### Financial Math Functions

**File:** `src/utils/financialMath.js`

```js
// Unrealized P&L for an open position
calculatePositionPnL(position)
// BUY: (ltp - avgPrice) × qty   SELL: (avgPrice - ltp) × qty
// Returns: number (rounded to 2dp)

// Total margin blocked across all open positions
calculateUsedMargin(positions)
// sum(position.qty × position.avgPrice × position.marginRate)
// Returns: number (rounded to 2dp)

// Per-strategy today's P&L + tradesToday count
computeStrategyIntradayMetrics(strategies, positions, trades, referenceDate)
// Returns: strategy[] with todayPnl and tradesToday fields added

// Filter trades to a date range relative to referenceDate
filterTradesByRange(trades, rangeId, referenceDate)
// rangeId: 'today' | '1w' | '1m' | '3m' | '1y' | 'all'
// Returns: trade[]

// Build equity curve and daily P&L bar data for the Performance page
buildPerformanceChartData({ allTrades, rangeTrades, rangeId, sessionOpeningCapital, referenceDate })
// Returns: { startingEquity, endingEquity, currentRealizedEquity, netPnl, maxDrawdown, equityPoints, pnlBars }

// Per-strategy performance statistics
calculateStrategyPerformanceStats(strategies, trades)
// Returns: { strategyId, strategyName, mode, status, totalPnl, trades, winRate, avgWin, avgLoss, maxDrawdown }[]
```

---

### Formatting Functions

**File:** `src/utils/formatters.js`

```js
formatCurrency(value)
// "₹12,500.50" (en-IN locale, 2dp)

formatSignedPnL(value)
// "+₹12,500.50" for positive, "-₹850.25" for negative

formatTimeHMS(isoString)
// "14:18:24" (HH:mm:ss from ISO datetime)

formatDateShort(isoDateString)
// "04 Dec" (abbreviated day+month from YYYY-MM-DD)
```

---

### CSV Export Functions

**File:** `src/utils/csvExport.js`

```js
// Generate RFC-4180 CSV string from rows
generateCsvContent(headers, rows)
// headers: [{ key: string, label: string }]
// rows: Record<string, any>[]
// Returns: string (RFC-4180 formatted CSV)

// Generate and trigger browser download
downloadCsvFile(filename, headers, rows)
// filename: string (e.g. "trade-log-2026-12-04.csv")
// No return value; triggers file download in browser
```

> **Note:** The function `exportToCsv` does not exist in the codebase. Use `generateCsvContent` and `downloadCsvFile` as documented above.

---

### Toast Notifications (Client-only)

**Store:** `useTradingStore.js`

```js
pushToast({ type, title, message })
// type: 'info' | 'success' | 'warning' | 'error'
// Auto-dismisses after 3800ms; max 3 toasts displayed simultaneously
// Returns: toastId string

dismissToast(id)
// Immediately removes the toast with the given id

clearAllToasts()
// Removes all active toasts
```

Toasts are entirely client-side Zustand state. The backend does not know about toasts.

---

## Implementation Notes

- None of the items in this section require backend implementation.
- For the two analytics functions that do have backend equivalents, use:
  - `calculatePositionPnL` → `POST /performance/analytics/position-pnl` (Section 8.4)
  - `calculateUsedMargin` → `POST /performance/analytics/used-margin` (Section 8.5)
- Currency formatting, log event creation, CSV export, and toast management are all permanent client-side concerns — they will not move to the backend in Phase 2.
