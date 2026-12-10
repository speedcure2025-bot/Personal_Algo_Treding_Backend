# Section 13 — Utility / Shared Services

**Domain:** Shared utilities, formatting, CSV export, logging event factory, toasts  
**Contract source:** `src/services/loggingService.js`, `src/services/riskValidationService.js`, `src/utils/financialMath.js`, `src/utils/formatters.js`, `src/utils/csvExport.js`, `src/store/useTradingStore.js` (toasts)  
**Auth required:** Varies (most are read-only utilities)  
**Base URL (suggested):** `/api/v1`

---

## 13.1 POST /utils/create-log-event — Create normalized audit log event
**Contract source:** `src/services/loggingService.js` → `createLogEvent({...})`

**Request payload:**
```json
{ "timeIso": "2026-12-04T14:18:24", "level": "INFO", "strategyId": "STRAT-01", "message": "Strategy started." }
```

**Response success (200 OK):**
```json
{ "id": "LOG-2001", "time": "2026-12-04T14:18:24", "level": "INFO", "strategyId": "STRAT-01", "message": "Strategy started." }
```

**Sequence:** `logCounter` starts at 2000 (incrementing)

**Log levels:** `INFO | WARNING | ERROR`

---

## 13.2 POST /utils/format-currency — Format INR currency
**Contract source:** `src/utils/formatters.js` → `formatCurrency(value)`

**Request payload:**
```json
{ "value": 12500.50, "locale": "en-IN", "currency": "INR", "showSign": true }
```

**Response success (200 OK):**
```json
{ "formatted": "+₹12,500.50" }
```

---

## 13.3 POST /utils/format-signed-pnl — Format signed P&L
**Contract source:** `src/utils/formatters.js` → `formatSignedPnL(value)`

**Request payload:**
```json
{ "value": -850.25 }
```

**Response success (200 OK):**
```json
{ "formatted": "-₹850.25" }
```

---

## 13.4 POST /utils/format-time-hms — Format ISO time to HH:mm
**Contract source:** `src/utils/formatters.js` → `formatTimeHMS(isoString)`

**Request payload:**
```json
{ "isoString": "2026-12-04T14:18:24" }
```

**Response success (200 OK):**
```json
{ "formatted": "14:18" }
```

---

## 13.5 POST /utils/export-csv — Export data as RFC-4180 CSV
**Contract source:** `src/utils/csvExport.js` → `exportToCsv(rows, filename)`

**Request payload:**
```json
{ "rows": [ { "id": "TRD-2408", "symbol": "FINNIFTY 08DEC 24200 CE", "pnl": 2624.00 } ], "filename": "trade-log-2026-12-04.csv" }
```

**Response success (200 OK):** `text/csv` file download

**CSV format (RFC-4180):** fields with commas/quotes/newlines are double-quoted; quotes escaped by doubling.

---

## 13.6 POST /utils/calculate-position-pnl — Calculate position P&L
**Contract source:** `src/utils/financialMath.js` → `calculatePositionPnL(position)`

**Request payload:**
```json
{ "position": { "id": "POS-101", "symbol": "NIFTY 31DEC FUT", "side": "BUY", "qty": 150, "avgPrice": 24385.50, "ltp": 24442.25 } }
```

**Response success (200 OK):**
```json
{ "pnl": 8511.25 }
```

---

## 13.7 POST /utils/calculate-used-margin — Calculate used margin
**Contract source:** `src/utils/financialMath.js` → `calculateUsedMargin(positions)`

**Request payload:**
```json
{ "positions": [ { "qty": 150, "avgPrice": 24385.50, "marginRate": 0.14 }, ... ] }
```

**Response success (200 OK):**
```json
{ "usedMargin": 512096.25 }
```

---

## 13.8 POST /toast — Push toast notification
**Contract source:** `src/store/useTradingStore.js` → `pushToast({ type, title, message })`

**Request payload:**
```json
{ "type": "success", "title": "Strategy Running", "message": "NIFTY Opening Range Breakout is now Running (LIVE)." }
```
*`type` ∈ `info | success | warning | error`*

**Response success (200 OK):**
```json
{ "ok": true, "toastId": "TOAST-1" }
```

**Toast lifecycle:** auto-dismiss after 3800 ms; max 3 toasts displayed at once

---

## Currency / formatting constants
| Constant | Value |
|----------|-------|
| `CURRENCY_SYMBOL` | `₹` |
| Locale | `en-IN` |
| Decimals | 2 |
| P&L sign | explicit `+` / `-` |

---

## Mock / Phase 1 notes
- Most utilities are pure functions in Phase 1; Phase 2 may expose formatting/analytics as lightweight backend endpoints.
- CSV export is browser-side (no backend endpoint needed) in Phase 1.
- Toasts are client-only state (Zustand store) — no backend persistence.
