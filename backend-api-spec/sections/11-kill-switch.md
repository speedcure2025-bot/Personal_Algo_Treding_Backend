# Section 11 — Kill Switch (Global)

**Domain:** Emergency stop / global kill switch  
**Contract source:** `src/store/useTradingStore.js` (`executeKillSwitch`), `src/services/riskValidationService.js`, `src/components/dialogs/KillSwitchDialog.jsx`, `src/components/feedback/KillSwitchBanner.jsx`  
**Frontend state:** `useTradingStore.killDialogOpen`, `useTradingStore.killSwitchBanner`, `useTradingStore.executeKillSwitch`  
**Auth required:** Yes (owner session)  
**Base URL (suggested):** `/api/v1/kill-switch`

---

## 11.1 POST /kill-switch/execute — Execute global kill switch
**Frontend caller:** `KillSwitchDialog.jsx` → `useTradingStore.executeKillSwitch({ squareOffPositions })` (confirmation-gated dialog)

**Request payload:**
```json
{ "squareOffPositions": true }
```
*`squareOffPositions` ∈ `true` (default) \| `false`*

**Response success (200 OK):**
```json
{
  "ok": true,
  "timeHms": "14:18",
  "squaredOffPositions": true,
  "squaredOffCount": 4,
  "cancelledOrderCount": 2,
  "stoppedStrategies": ["STRAT-01", "STRAT-02", "STRAT-03", "STRAT-04"],
  "preservedErrorStrategies": ["STRAT-06"],
  "message": "All trading stopped at 14:18 and all positions squared off (4 closed). Start strategies again one by one."
}
```

**Behavior (sequenced):**
1. **Stop all strategies** — status → `STOPPED` (Error-status strategies preserved; `lossLimitStopped` preserved for error strategies)
2. **Cancel all open orders** — each `OPEN` order → `CANCELLED`; count tracked
3. **Optionally square off all positions** — for each open position: create closing `EXECUTED` market order (opposite side), create completed `Trade` with realized P&L, remove position; count tracked
4. **Recompute derived state** — account, strategies, intraday series via `recomputeDerivedState`
5. **Log ERROR** — `GLOBAL KILL SWITCH EXECUTED at <HH:MM>: ...`
6. **Set kill switch banner** — `{ timeHms, squaredOffPositions, squaredOffCount, message }`
7. **Push error toast** — `All trading stopped at <HH:MM>. Restart strategies individually when safe.`

**Banner message variants:**
- With positions: `All trading stopped at <HH:MM> and all positions squared off (<N> closed). Start strategies again one by one.`
- Without positions: `All trading stopped at <HH:MM>. Start strategies again one by one.`

---

## 11.2 GET /kill-switch/banner — Get kill switch banner state
**Frontend caller:** `KillSwitchBanner.jsx` → `useTradingStore.killSwitchBanner`

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "killSwitchBanner": {
    "timeHms": "14:18",
    "squaredOffPositions": true,
    "squaredOffCount": 4,
    "message": "All trading stopped at 14:18 and all positions squared off (4 closed). Start strategies again one by one."
  },
  "killDialogOpen": false
}
```

**Response (no banner):** `{ "killSwitchBanner": null, "killDialogOpen": false }`

---

## 11.3 POST /kill-switch/dialog/open — Open kill switch dialog
**Frontend caller:** Kill switch button UI → `useTradingStore.openKillDialog()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "killDialogOpen": true }
```

---

## 11.4 POST /kill-switch/dialog/close — Close kill switch dialog
**Frontend caller:** `KillSwitchDialog.jsx` → `useTradingStore.closeKillDialog()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "killDialogOpen": false }
```

---

## 11.5 POST /kill-switch/banner/dismiss — Dismiss kill switch banner
**Frontend caller:** `KillSwitchBanner.jsx` → `useTradingStore.dismissKillBanner()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "killSwitchBanner": null }
```

---

## Kill Switch dialog (UI)
**Frontend caller:** `KillSwitchDialog.jsx`

**Consumes:** `killDialogOpen`, `closeKillDialog`, `executeKillSwitch`, `positions.length` (open positions count)

**Displays:** confirmation dialog with position count warning; `squareOffPositions` toggle

---

## Kill Switch banner (persistent post-execution notice)
**Frontend caller:** `KillSwitchBanner.jsx`

**Consumes:** `killSwitchBanner`, `dismissKillBanner`

**Displays:** persistent banner after execution showing time, squared-off count, and restart instruction; dismissible

---

## Global kill switch banner (top bar)
**Frontend caller:** `OperationalBanners.jsx` / `TopBar.jsx`

**Shows:** broker-disconnected state, stale-data warning, daily loss limit breach, kill switch active state

---

## Mock / Phase 1 notes
- Kill switch is a store action in Phase 1; Phase 2 should expose as a protected backend endpoint (requires auth + possibly 2FA re-verification).
- Error-status strategies are preserved (not stopped) during kill switch — operator must acknowledge errors separately before restarting.
- `killDialogOpen` and `killSwitchBanner` reset on `resetSimulationSnapshot`.
