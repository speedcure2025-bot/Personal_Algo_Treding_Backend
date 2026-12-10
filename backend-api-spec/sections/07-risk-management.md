# Section 7 — Risk Management

**Domain:** Risk validation & configuration  
**Contract source:** `src/services/riskValidationService.js`, `src/store/useTradingStore.js`  
**Frontend state:** `useTradingStore.riskSettings`, `useTradingStore.dailyLossLimitBreached`  
**Auth required:** Yes (owner session)  
**Base URL:** `/api/v1/risk`

---

## 7.1 GET /risk/settings — Get current risk settings

> **NEW ENDPOINT** — Added because `RiskPage.jsx` needs to load current risk settings when the page mounts in Phase 2 (independent of the full trading snapshot). Previously settings were only available via `GET /trading/snapshot`.

**Frontend consumer:** `RiskPage.jsx` on mount

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "ok": true,
  "riskSettings": {
    "dailyLossLimit": 35000,
    "maxCapitalPerStrategy": 600000,
    "maxOpenPositions": 6,
    "maxOrderQty": 500
  }
}
```

---

## 7.2 POST /risk/settings — Save / update risk settings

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

**Validation rules:**
| Field | Rule |
|-------|------|
| `dailyLossLimit` | Positive number; must not exceed `account.capital` |
| `maxCapitalPerStrategy` | > 0; no existing strategy may have `allocatedCapital` above the new limit (name the offending strategy in the error) |
| `maxOpenPositions` | Integer between 1 and 100 (inclusive) |
| `maxOrderQty` | Integer ≥ 1 |

**Side effects on save:**
- If the new `dailyLossLimit` is immediately breached by current `todayPnl` → stop all active strategies, set `dailyLossLimitBreached = true`, append ERROR log entry
- Append INFO log entry documenting all four saved values

**Response success (200 OK):**
```json
{ "ok": true, "errors": {}, "message": "Updated risk parameters are active immediately across all strategies." }
```

**Response success with warning (position limit already reached):**
```json
{
  "ok": true,
  "errors": {},
  "message": "Risk Settings Saved — Position Limit Reached",
  "warning": "Active open positions (6) meets/exceeds configured max (6)."
}
```

**Response failure (400 Bad Request):**
```json
{
  "ok": false,
  "errors": {
    "dailyLossLimit": "Daily loss limit cannot exceed total account capital (₹25,00,000).",
    "maxCapitalPerStrategy": "Cannot save limit of ₹5,00,000: \"NIFTY Opening Range Breakout\" currently has ₹6,00,000 allocated. Reduce strategy capital first or set a limit ≥ ₹6,00,000."
  }
}
```

---

## 7.3 POST /risk/validate/daily-loss-limit — Check if daily loss limit is breached

> **FIX:** Method changed from `GET` to `POST`. GET requests cannot carry a JSON body per HTTP semantics.

**Frontend caller:** `tickSimulation` → `riskValidationService.isDailyLossLimitBreached(todayPnl, riskSettings)`

**Request payload:**
```json
{ "todayPnl": -40000, "riskSettings": { "dailyLossLimit": 35000 } }
```

**Response success (200 OK):**
```json
{ "breached": true }
```
*(or `{ "breached": false }`)*

---

## 7.4 POST /risk/validate/max-open-positions — Check if max open positions is reached

> **FIX:** Method changed from `GET` to `POST`. GET requests cannot carry a JSON body per HTTP semantics.

**Frontend caller:** `submitSimulatedOrder`, `tickSimulation`

**Request payload:**
```json
{ "openPositionsCount": 6, "riskSettings": { "maxOpenPositions": 6 } }
```

**Response success (200 OK):**
```json
{ "reached": true }
```
*(or `{ "reached": false }`)*

---

## 7.5 POST /risk/validate/order — Validate an order draft against risk limits

**Frontend caller:** `useTradingStore.submitSimulatedOrder`

**Request payload:**
```json
{ "orderDraft": { "qty": 650 }, "riskSettings": { "maxOrderQty": 500 } }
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

## 7.6 POST /risk/validate/strategy-capital — Validate strategy capital allocation

**Frontend caller:** `useTradingStore.updateStrategyCapital`

**Request payload:**
```json
{
  "allocatedCapital": 600000,
  "riskSettings": { "maxCapitalPerStrategy": 600000 },
  "strategies": [ { "id": "STRAT-01", "allocatedCapital": 500000 } ],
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
{ "valid": false, "error": "Total allocated capital across all strategies (₹26,00,000) cannot exceed total account capital (₹25,00,000). Maximum available for this strategy is ₹1,00,000." }
```

---

## 7.7 POST /risk/validate/can-start-strategy — Check if a strategy can be started

**Frontend caller:** `useTradingStore.startStrategy`

**Request payload:**
```json
{
  "strategy": { "id": "STRAT-01", "status": "stopped" },
  "brokerConnected": true,
  "dailyLossBreached": false
}
```

**Response success (200 OK):**
```json
{ "allowed": true, "reason": null }
```

**Response failure (200 OK with allowed: false):**
```json
{ "allowed": false, "reason": "Broker disconnected — reconnect broker before starting strategies." }
```
```json
{ "allowed": false, "reason": "Daily loss limit breached — strategy start is disabled for the remainder of the session." }
```
```json
{ "allowed": false, "reason": "Strategy is in Error state — acknowledge the error before starting." }
```

---

## 7.8 POST /risk/metrics — Compute risk usage metrics for display

**Frontend caller:** `RiskPage.jsx`, `RiskSummaryPanel.jsx` → `riskValidationService.computeRiskUsageMetrics(...)`

**Request payload:**
```json
{
  "todayPnl": 12500.50,
  "positions": [ { "id": "POS-101", "qty": 150, "avgPrice": 24385.50, "marginRate": 0.14 } ],
  "strategies": [ { "id": "STRAT-01", "allocatedCapital": 500000 } ],
  "accountCapital": 2500000,
  "riskSettings": {
    "dailyLossLimit": 35000,
    "maxCapitalPerStrategy": 600000,
    "maxOpenPositions": 6,
    "maxOrderQty": 500
  }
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

**Field definitions:**
| Field | Formula |
|-------|---------|
| `lossAmount` | `abs(todayPnl)` if `todayPnl < 0` else `0` |
| `dailyLossPct` | `min(100, lossAmount / dailyLossLimit × 100)` |
| `openPosPct` | `min(100, openPosCount / maxPos × 100)` |
| `totalAllocated` | `sum(strategy.allocatedCapital)` |
| `unallocatedCapital` | `max(0, accountCapital − totalAllocated)` |
| `totalAllocatedPct` | `min(100, totalAllocated / accountCapital × 100)` |
| `maxStratCapPct` | `min(100, highestStrategyCapital / maxCapPerStrategy × 100)` |

---

## Default Risk Settings (Seed)

```json
{ "dailyLossLimit": 35000, "maxCapitalPerStrategy": 600000, "maxOpenPositions": 6, "maxOrderQty": 500 }
```

**Account capital:** ₹25,00,000 (25 lakhs)

---

## Implementation Notes

- Validation endpoints (7.3–7.7) are provided for Phase 2 server-side enforcement. In Phase 1 these checks run client-side in `riskValidationService.js`.
- `POST /risk/settings` must apply changes immediately: any currently running strategy that now violates the new limits must be stopped server-side.
- Risk settings changes must append a log entry (Section 10).
