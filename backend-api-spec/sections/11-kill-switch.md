# Section 11 — Kill Switch (Global)

**Domain:** Emergency stop / global kill switch  
**Contract source:** `src/store/useTradingStore.js` (`executeKillSwitch`), `src/components/dialogs/KillSwitchDialog.jsx`, `src/components/feedback/KillSwitchBanner.jsx`  
**Frontend state:** `useTradingStore.killDialogOpen`, `useTradingStore.killSwitchBanner`, `useTradingStore.executeKillSwitch`  
**Auth required:** Yes (owner session)  
**Base URL:** `/api/v1/kill-switch`

---

## 11.1 POST /kill-switch/execute — Execute global kill switch

**Frontend caller:** `KillSwitchDialog.jsx` → `useTradingStore.executeKillSwitch({ squareOffPositions })` (confirmation-gated dialog)

**Request payload:**
```json
{ "squareOffPositions": true }
```
*`squareOffPositions` ∈ `true` (default) | `false`*

**Behavior (must execute atomically in this sequence):**
1. **Stop all strategies** — set status to `"stopped"` for all non-error strategies; preserve `"error"` status for error-state strategies; preserve `lossLimitStopped` for error strategies
2. **Cancel all open orders** — set status to `"cancelled"` for all orders with status `"open"`; count them
3. **Optionally square off positions** — if `squareOffPositions = true`: for each open position create a closing `EXECUTED` market order (opposite side, price = current ltp), create a completed trade (realized P&L computed), remove the position; count them
4. **Recompute derived state** — `account.usedMargin`, `account.availableMargin`, `account.todayPnl`, strategy `todayPnl`, intraday series
5. **Append ERROR log** — message: `GLOBAL KILL SWITCH EXECUTED at <HH:MM>: All active strategies stopped (Error states preserved), <N> open order(s) cancelled[, <N> position(s) squared off].`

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

**Banner message variants (included in `message` field):**
- With positions squared off: `All trading stopped at <HH:MM> and all positions squared off (<N> closed). Start strategies again one by one.`
- Without positions: `All trading stopped at <HH:MM>. Start strategies again one by one.`

---

## 11.2 — Kill Switch Banner and Dialog State (Client-only — NOT backend endpoints)

> **FIX:** Endpoints 11.2 through 11.5 from the original spec (`GET /kill-switch/banner`, `POST /kill-switch/dialog/open`, `POST /kill-switch/dialog/close`, `POST /kill-switch/banner/dismiss`) have been **removed**. These are purely client-side UI state managed by the Zustand store (`killDialogOpen`, `killSwitchBanner`). They are synchronous store mutations with zero network calls — the backend has no knowledge of dialog open/close state.

**Frontend store actions (client-only, no HTTP):**
- `useTradingStore.openKillDialog()` — sets `killDialogOpen = true`
- `useTradingStore.closeKillDialog()` — sets `killDialogOpen = false`
- `useTradingStore.dismissKillBanner()` — sets `killSwitchBanner = null`

The `killSwitchBanner` object is populated client-side from the `POST /kill-switch/execute` response and cleared when the user dismisses it. The backend does not store or serve banner state.

---

## Kill Switch UI Flow

```
User clicks "Kill Switch" button
  → store.openKillDialog()          [client-only]
  → KillSwitchDialog opens
  → User confirms with squareOffPositions toggle
  → POST /kill-switch/execute       [backend call]
  → Response populates killSwitchBanner in store
  → store.closeKillDialog()         [client-only]
  → KillSwitchBanner renders in TopBar
  → User clicks dismiss
  → store.dismissKillBanner()       [client-only]
```

---

## Implementation Notes

- The kill switch execute endpoint must be **atomic** — if any step fails, the entire operation must roll back and return a 500 error with details.
- Error-status strategies must be preserved as `"error"` — the kill switch does not auto-acknowledge errors.
- Phase 2 may add a second-factor confirmation requirement (e.g., re-enter current password) before executing. Build with this extension point in mind.
- After kill switch execution, strategy `start` actions remain available for individual restart — the kill switch does not permanently lock strategies.
