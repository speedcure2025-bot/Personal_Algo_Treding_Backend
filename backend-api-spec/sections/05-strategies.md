# Section 5 — Strategies

**Domain:** Strategy lifecycle & configuration  
**Contract source:** `src/store/useTradingStore.js` (actions), `src/services/riskValidationService.js` (validation), `src/data/initialMockData.js` (seed data)  
**Frontend state:** `useTradingStore.strategies`, `useTradingStore.account`, `useTradingStore.riskSettings`  
**Auth required:** Yes (owner session)  
**Base URL (suggested):** `/api/v1/strategies`

---

## 5.1 POST /strategies/:strategyId/start — Start strategy
**Frontend caller:** `StrategyActionsCell.jsx` → `useTradingStore.startStrategy(strategyId)`

**Request payload:** `none` (strategyId in URL)

**Response success (200 OK):**
```json
{ "ok": true, "strategyId": "STRAT-01", "status": "running", "mode": "live", "message": "Strategy \"NIFTY Opening Range Breakout\" started in LIVE mode." }
```

**Response failure (400 Bad Request / 409 Conflict):**
```json
{ "ok": false, "allowed": false, "reason": "Broker disconnected — reconnect broker before starting strategies." }
```
```json
{ "ok": false, "allowed": false, "reason": "Daily loss limit breached — strategy start is disabled for the remainder of the session." }
```
```json
{ "ok": false, "allowed": false, "reason": "Strategy is in Error state — acknowledge the error before starting." }
```

**Pre-checks (`riskValidationService.canStartStrategy`):**
1. `brokerConnected` must be `true`
2. `dailyLossBreached` must be `false`
3. `strategy.status !== 'error'`

---

## 5.2 POST /strategies/:strategyId/pause — Pause strategy
**Frontend caller:** `StrategyActionsCell.jsx` → `useTradingStore.pauseStrategy(strategyId)`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "strategyId": "STRAT-04", "status": "paused", "message": "Strategy \"IT Sector Momentum Pullback\" new signal entries paused." }
```

**No-op:** if strategy not found or not `running`.

---

## 5.3 POST /strategies/:strategyId/stop — Stop strategy
**Frontend caller:** `StrategyActionsCell.jsx` → `useTradingStore.stopStrategy(strategyId)`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "strategyId": "STRAT-01", "status": "stopped", "message": "Strategy \"NIFTY Opening Range Breakout\" has been stopped." }
```

**No-op:** if strategy not found.

---

## 5.4 POST /strategies/:strategyId/acknowledge-error — Acknowledge strategy error
**Frontend caller:** `StrategyActionsCell.jsx` → `useTradingStore.acknowledgeStrategyError(strategyId)`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "strategyId": "STRAT-06", "status": "stopped", "errorMessage": null, "message": "Error acknowledged on \"PSU Bank Volatility Breakout\" (Exchange RMS rejected SL-M trigger sync). Status set to Stopped." }
```

**No-op:** if strategy not found or not `error`.

---

## 5.5 POST /strategies/:strategyId/mode — Set strategy trading mode
**Frontend caller:** `StrategyDetailDrawer.jsx` / `LiveModeConfirmDialog.jsx` → `useTradingStore.setStrategyMode(strategyId, nextMode)`

**Request payload:**
```json
{ "strategyId": "STRAT-03", "nextMode": "live" }
```
*`nextMode` ∈ `paper` \| `live`*

**Response success (200 OK):**
```json
{ "ok": true, "strategyId": "STRAT-03", "mode": "live", "accountMode": "live", "message": "Strategy \"LargeCap Stat-Arb Pair\" is now set to LIVE execution." }
```

**No-op:** if strategy not found or mode unchanged.

**Note:** Switching to `live` requires a mandatory confirmation dialog (`LiveModeConfirmDialog.jsx`).

---

## 5.6 POST /strategies/:strategyId/capital — Update strategy capital
**Frontend caller:** `StrategyDetailDrawer.jsx` → `useTradingStore.updateStrategyCapital(strategyId, nextCapital)`

**Request payload:**
```json
{ "strategyId": "STRAT-01", "nextCapital": 600000 }
```

**Response success (200 OK):**
```json
{ "ok": true, "strategyId": "STRAT-01", "allocatedCapital": 600000, "message": "Allocated capital for \"NIFTY Opening Range Breakout\" updated to ₹6,00,000." }
```

**Response failure (400 Bad Request):**
```json
{ "ok": false, "error": "Allocated capital (₹6,00,000) exceeds the configured Maximum Capital per Strategy limit (₹5,00,000)." }
```
```json
{ "ok": false, "error": "Total allocated capital across all strategies (₹26,00,000) cannot exceed total account capital (₹25,00,000). Maximum available for this strategy is ₹1,00,000." }
```

**Validation (`riskValidationService.validateStrategyCapital`):**
- Capital must be > ₹0 and finite
- Must not exceed `riskSettings.maxCapitalPerStrategy`
- Total allocated across all strategies must not exceed `account.capital`

---

## Strategy detail drawer (read-only data aggregation)
**Frontend caller:** `StrategyDetailDrawer.jsx`

**Consumes:**
- `strategy` (by id from `strategies`)
- `strategies` (all strategies)
- `account.capital`
- `trades` (filtered to this strategy)
- `riskSettings.maxCapitalPerStrategy`
- `updateStrategyCapital` (write)

**Displays:** read-only engine parameters (`params`), timeframe, instruments, recent trades, validated capital allocation input.

---

## Strategies table (list)
**Frontend caller:** `StrategiesPage.jsx`, `DashboardStrategiesTable.jsx`

**Consumes:** `strategies`, `simulatedClockIso`

**Capabilities:** sortable by `Today's P&L` / `Status`; filterable; lifecycle action buttons (Start/Pause/Stop/Acknowledge) per row; mode switch with LIVE confirmation.

---

## Seed strategies (6)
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
**Account mode:** derives from `strategies.some(s => s.mode === 'live')`
