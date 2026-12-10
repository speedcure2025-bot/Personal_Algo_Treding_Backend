# Section 7 — Risk Management

**Domain:** Risk validation & configuration  
**Contract source:** `src/services/riskValidationService.js`, `src/store/useTradingStore.js` (`saveRiskSettings`), `src/store/useTradingStore.js` (`updateStrategyCapital` — see Section 5)  
**Frontend state:** `useTradingStore.riskSettings`, `useTradingStore.dailyLossLimitBreached`  
**Auth required:** Yes (owner session)  
**Base URL (suggested):** `/api/v1/risk`

---

## 7.1 POST /risk/settings — Save risk settings
**Frontend caller:** `RiskPage.jsx` → `useTradingStore.saveRiskSettings(draftSettings)`

**Request payload:**
```json
{
  "dailyLossLimit": 35000,
  "maxCapitalPerStrategy": 600000,
  "maxOpenPositions": 6,
  "maxOrderQty": 500
}
```

**Response success (200 OK):**
```json
{ "ok": true, "errors": {}, "message": "Updated risk parameters are active immediately across all strategies." }
```

**Response failure (400 Bad Request):**
```json
{ "ok": false, "errors": { "dailyLossLimit": "Daily loss limit cannot exceed total account capital (₹25,00,000).", "maxCapitalPerStrategy": "Cannot save limit of ₹5,00,000: \"NIFTY Opening Range Breakout\" currently has ₹6,00,000 allocated." } }
```

**Response success — warning (position limit reached):**
```json
{ "ok": true, "errors": {}, "message": "Risk Settings Saved — Position Limit Reached", "warning": "Active open positions (6) meets/exceeds configured max (6)." }
```

**Validation (`riskValidationService.validateRiskSettingsForm`):**
| Field | Rule |
|-------|------|
| `dailyLossLimit` | positive number; must not exceed `accountCapital` |
| `maxCapitalPerStrategy` | > 0; no strategy may have `allocatedCapital` above the new limit (names offending strategy) |
| `maxOpenPositions` | integer 1–100 |
| `maxOrderQty` | integer ≥ 1 |

**Side effects on save:**
- Updates `riskSettings`
- If new `dailyLossLimit` is immediately breached by current `todayPnl` → stops all active strategies, sets `dailyLossLimitBreached = true`, logs ERROR
- Pushes toast: success or warning if position limit reached

---

## 7.2 GET /risk/validate/daily-loss-limit — Check daily loss limit breach
**Frontend caller:** `tickSimulation` → `riskValidationService.isDailyLossLimitBreached(todayPnl, riskSettings)`

**Request payload:**
```json
{ "todayPnl": -40000, "riskSettings": { "dailyLossLimit": 35000, ... } }
```

**Response success (200 OK):**
```json
{ "breached": true }
```
*(or `{ "breached": false }`)*

---

## 7.3 GET /risk/validate/max-open-positions — Check max open positions
**Frontend caller:** `submitSimulatedOrder`, `tickSimulation`

**Request payload:**
```json
{ "openPositionsCount": 6, "riskSettings": { "maxOpenPositions": 6, ... } }
```

**Response success (200 OK):**
```json
{ "reached": true }
```

---

## 7.4 POST /risk/validate/order — Validate order against risk
**Frontend caller:** `submitSimulatedOrder`

**Request payload:**
```json
{ "orderDraft": { "qty": 650 }, "riskSettings": { "maxOrderQty": 500, ... } }
```

**Response success (200 OK):**
```json
{ "valid": true, "reason": null }
```

**Response failure (400 Bad Request):**
```json
{ "valid": false, "reason": "Qty limit" }
```
```json
{ "valid": false, "reason": "Invalid order quantity" }
```

---

## 7.5 POST /risk/validate/strategy-capital — Validate strategy capital allocation
**Frontend caller:** `updateStrategyCapital`

**Request payload:**
```json
{
  "allocatedCapital": 600000,
  "riskSettings": { "maxCapitalPerStrategy": 600000, ... },
  "strategies": [ { "id": "STRAT-01", "allocatedCapital": 500000 }, ... ],
  "strategyId": "STRAT-01",
  "accountCapital": 2500000
}
```

**Response success (200 OK):**
```json
{ "valid": true, "error": null }
```

**Response failure (400 Bad Request):**
```json
{ "valid": false, "error": "Allocated capital must be greater than ₹0.00." }
```
```json
{ "valid": false, "error": "Total allocated capital across all strategies (₹26,00,000) cannot exceed total account capital (₹25,00,000)." }
```

---

## 7.6 POST /risk/validate/can-start-strategy — Check if strategy can start
**Frontend caller:** `startStrategy`

**Request payload:**
```json
{ "strategy": { "id": "STRAT-01", "status": "stopped", ... }, "brokerConnected": true, "dailyLossBreached": false }
```

**Response success (200 OK):**
```json
{ "allowed": true, "reason": null }
```

**Response failure (400 Bad Request):**
```json
{ "allowed": false, "reason": "Broker disconnected — reconnect broker before starting strategies." }
```

---

## 7.7 POST /risk/metrics — Compute risk usage metrics
**Frontend caller:** `RiskPage.jsx`, `RiskSummaryPanel.jsx` (via `computeRiskUsageMetrics`)

**Request payload:**
```json
{
  "todayPnl": 12500.50,
  "positions": [ ... ],
  "strategies": [ ... ],
  "accountCapital": 2500000,
  "riskSettings": { "dailyLossLimit": 35000, "maxCapitalPerStrategy": 600000, "maxOpenPositions": 6, "maxOrderQty": 500 }
}
```

**Response success (200 OK):**
```json
{
  "lossAmount": 0,
  "dailyLossLimit": 35000,
  "dailyLossPct": 0,
  "dailyLossBreached": false,
  "openPosCount": 4,
  "maxPos": 6,
  "openPosPct": 66.67,
  "maxPositionsReached": false,
  "totalAllocated": 1900000,
  "accountCapital": 2500000,
  "unallocatedCapital": 600000,
  "totalAllocatedPct": 76,
  "totalAllocationExceeded": false,
  "totalAllocationAtLimit": false,
  "highestStrategyCapital": 500000,
  "maxCapPerStrategy": 600000,
  "maxStratCapPct": 83.33
}
```

---

## Risk page (UI)
**Frontend caller:** `RiskPage.jsx`

**Consumes:** `riskSettings`, `account.capital`, `account.todayPnl`, `positions`, `orders`, `strategies`, `dailyLossLimitBreached`, `simulatedClockIso`, `saveRiskSettings`, `updateStrategyCapital`

**Displays:** Daily Loss Limit, Max Capital per Strategy, Max Open Positions, Max Order Quantity inputs with inline error reporting; risk usage bars; per-strategy capital guardrails; Kill Switch integration.

---

## Risk summary panel (dashboard)
**Frontend caller:** `RiskSummaryPanel.jsx`

**Consumes:** `account.todayPnl`, `account.capital`, `positions`, `strategies`, `riskSettings`, `dailyLossLimitBreached`

**Displays:** daily loss utilization %, open positions vs limit, capital allocation %, breach flag.

---

## Default risk settings (seed)
```json
{ "dailyLossLimit": 35000, "maxCapitalPerStrategy": 600000, "maxOpenPositions": 6, "maxOrderQty": 500 }
```
**Account capital:** ₹25,00,000 (25 lakhs)
