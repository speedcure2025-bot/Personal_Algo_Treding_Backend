# Section 5 — Strategies

**Domain:** Strategy lifecycle & configuration  
**Contract source:** `src/store/useTradingStore.js`, `src/services/riskValidationService.js`, `src/data/initialMockData.js`  
**Frontend state:** `useTradingStore.strategies`, `useTradingStore.account`, `useTradingStore.riskSettings`  
**Auth required:** Yes (owner session)  
**Base URL:** `/api/v1/strategies`

---

## 5.1 GET /strategies — List all strategies

> **NEW ENDPOINT** — Added because `StrategiesPage.jsx` and `DashboardStrategiesTable.jsx` need a dedicated strategy list endpoint for independent refreshes in Phase 2 (without re-fetching the full trading snapshot).

**Frontend consumer:** `StrategiesPage.jsx`, `DashboardStrategiesTable.jsx`

**Request payload:** `none`

**Query params (optional):**
| Param | Type | Description |
|-------|------|-------------|
| `status` | string | Filter by status: `running \| paused \| stopped \| error` |
| `mode` | string | Filter by mode: `paper \| live` |

**Response success (200 OK):**
```json
{
  "ok": true,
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
      "params": { "openingWindow": "09:15 – 09:30 IST", "atrPeriod": "14" }
    }
  ],
  "count": 6
}
```

---

## 5.2 GET /strategies/:strategyId — Get single strategy detail

> **NEW ENDPOINT** — Added because `StrategyDetailDrawer.jsx` renders full strategy detail (params, instruments, description, timeframe, recent trades, capital allocation). In Phase 2 it needs to fetch a single strategy without a full snapshot reload.

**Frontend consumer:** `StrategyDetailDrawer.jsx`

**Request payload:** `none` (strategyId in URL)

**Response success (200 OK):**
```json
{
  "ok": true,
  "strategy": {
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
    "params": {
      "openingWindow": "09:15 – 09:30 IST",
      "atrPeriod": "14",
      "breakoutBufferPts": "12.50",
      "stopLossAtrMult": "1.4x",
      "trailingTargetAtrMult": "2.8x",
      "sessionSquareOff": "15:18 IST"
    }
  }
}
```

**Response failure (404 Not Found):**
```json
{ "ok": false, "code": "NOT_FOUND", "message": "Strategy not found." }
```

---

## 5.3 POST /strategies/:strategyId/start — Start strategy

**Frontend caller:** `StrategyActionsCell.jsx` → `useTradingStore.startStrategy(strategyId)`

**Request payload:** `none` (strategyId in URL path)

**Pre-checks before starting:**
1. `account.brokerConnected` must be `true`
2. `dailyLossLimitBreached` must be `false`
3. `strategy.status` must not be `"error"`

**Response success (200 OK):**
```json
{
  "ok": true,
  "strategyId": "STRAT-01",
  "status": "running",
  "mode": "live",
  "message": "Strategy \"NIFTY Opening Range Breakout\" started in LIVE mode."
}
```

**Response failure (400/409):**
```json
{ "ok": false, "allowed": false, "reason": "Broker disconnected — reconnect broker before starting strategies." }
```
```json
{ "ok": false, "allowed": false, "reason": "Daily loss limit breached — strategy start is disabled for the remainder of the session." }
```
```json
{ "ok": false, "allowed": false, "reason": "Strategy is in Error state — acknowledge the error before starting." }
```

---

## 5.4 POST /strategies/:strategyId/pause — Pause strategy

**Frontend caller:** `StrategyActionsCell.jsx` → `useTradingStore.pauseStrategy(strategyId)`

**Request payload:** `none` (strategyId in URL path)

**No-op condition:** strategy not found or status is not `"running"`.

**Response success (200 OK):**
```json
{ "ok": true, "strategyId": "STRAT-04", "status": "paused", "message": "Strategy \"IT Sector Momentum Pullback\" new signal entries paused." }
```

---

## 5.5 POST /strategies/:strategyId/stop — Stop strategy

**Frontend caller:** `StrategyActionsCell.jsx` → `useTradingStore.stopStrategy(strategyId)`

**Request payload:** `none` (strategyId in URL path)

**No-op condition:** strategy not found.

**Response success (200 OK):**
```json
{ "ok": true, "strategyId": "STRAT-01", "status": "stopped", "message": "Strategy \"NIFTY Opening Range Breakout\" has been stopped." }
```

---

## 5.6 POST /strategies/:strategyId/acknowledge-error — Acknowledge strategy error

**Frontend caller:** `StrategyActionsCell.jsx` → `useTradingStore.acknowledgeStrategyError(strategyId)`

**Request payload:** `none` (strategyId in URL path)

**No-op condition:** strategy not found or status is not `"error"`.

**Response success (200 OK):**
```json
{
  "ok": true,
  "strategyId": "STRAT-06",
  "status": "stopped",
  "errorMessage": null,
  "message": "Error acknowledged on \"PSU Bank Volatility Breakout\". Status set to Stopped."
}
```

---

## 5.7 POST /strategies/:strategyId/mode — Set strategy trading mode (paper ↔ live)

> **FIX:** `strategyId` removed from request body — it is already in the URL path. Only `nextMode` belongs in the body.

**Frontend caller:** `StrategyDetailDrawer.jsx` / `LiveModeConfirmDialog.jsx` → `useTradingStore.setStrategyMode(strategyId, nextMode)`

**Request payload:**
```json
{ "nextMode": "live" }
```
*`nextMode` ∈ `paper` | `live`*

**No-op condition:** strategy not found or mode is unchanged.

**Response success (200 OK):**
```json
{
  "ok": true,
  "strategyId": "STRAT-03",
  "mode": "live",
  "accountMode": "live",
  "message": "Strategy \"LargeCap Stat-Arb Pair\" is now set to LIVE execution."
}
```

**Note:** `accountMode` is re-derived server-side: `"live"` if any strategy has `mode === "live"`, else `"paper"`. Switching to `live` requires a mandatory confirmation dialog in the frontend (`LiveModeConfirmDialog.jsx`). The backend does not enforce this dialog — it is a UI-layer safeguard only.

---

## 5.8 POST /strategies/:strategyId/capital — Update strategy allocated capital

> **FIX:** `strategyId` removed from request body — it is already in the URL path. Only `nextCapital` belongs in the body.

**Frontend caller:** `StrategyDetailDrawer.jsx` → `useTradingStore.updateStrategyCapital(strategyId, nextCapital)`

**Request payload:**
```json
{ "nextCapital": 600000 }
```

**Validation rules:**
- `nextCapital` must be a finite number > 0
- Must not exceed `riskSettings.maxCapitalPerStrategy`
- Sum of all strategies' `allocatedCapital` (after update) must not exceed `account.capital`

**Response success (200 OK):**
```json
{
  "ok": true,
  "strategyId": "STRAT-01",
  "allocatedCapital": 600000,
  "message": "Allocated capital for \"NIFTY Opening Range Breakout\" updated to ₹6,00,000."
}
```

**Response failure (400 Bad Request):**
```json
{ "ok": false, "error": "Allocated capital (₹6,00,000) exceeds the configured Maximum Capital per Strategy limit (₹5,00,000)." }
```
```json
{ "ok": false, "error": "Total allocated capital across all strategies (₹26,00,000) cannot exceed total account capital (₹25,00,000). Maximum available for this strategy is ₹1,00,000." }
```

---

## Seed Strategies (6)

| ID | Name | Instruments | Mode | Status | Allocated Capital |
|----|------|-------------|------|--------|-------------------|
| STRAT-01 | NIFTY Opening Range Breakout | NIFTY 31DEC FUT | live | running | ₹5,00,000 |
| STRAT-02 | BankNifty VWAP Mean Reversion | BANKNIFTY 31DEC FUT | live | running | ₹4,50,000 |
| STRAT-03 | LargeCap Stat-Arb Pair | RELIANCE, HDFCBANK | paper | running | ₹4,00,000 |
| STRAT-04 | IT Sector Momentum Pullback | TCS, INFY | live | paused | ₹3,50,000 |
| STRAT-05 | FinNifty Intraday Theta Scalp | FINNIFTY 08DEC 24200 CE/PE | paper | stopped | ₹3,00,000 |
| STRAT-06 | PSU Bank Volatility Breakout | SBIN, ICICIBANK | live | error | ₹2,50,000 |

**Strategy statuses:** `running | paused | stopped | error`  
**Trading modes:** `paper | live`  
**Account mode:** derives from `strategies.some(s => s.mode === "live")`

---

## Implementation Notes

- All lifecycle actions (start/pause/stop/acknowledge-error/mode/capital) must append a log entry to the audit log (Section 10).
- `strategyId` must only appear in the URL path for action endpoints — never duplicate it in the request body.
- The `params` field stores strategy-specific engine parameters as a free-form JSON object; validate that it is a valid JSON object but do not enforce schema.
