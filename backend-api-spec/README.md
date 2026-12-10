# Backend API Specification — Algo Control

> Personal Algorithmic Trading Control Panel (BRD-ALGO-001 · Phase 1 → Phase 2 backend readiness)
>
> This document lists every backend API the **frontend integrates**, organized section-wise by domain.
> It is derived from the live frontend source under `src/` and cross-referenced against the mock service contracts used during Phase 1.
>
> **Use:** Handoff to the backend team for Phase 2 implementation. Each section lists the frontend consumers, service-contract source file(s), expected request/response shapes, auth requirements, and status.
>
> **Revision:** This spec has been fully audited and corrected. All wrong HTTP methods, duplicate endpoints, non-existent endpoints (pure client-side functions incorrectly listed as REST calls), missing endpoints, and wrong response shapes have been fixed. See the **Changelog** at the bottom for a complete list of changes.

---

## How to Read This Document

- **Section** = backend domain grouping (e.g. Auth, KYC, Trading, Risk).
- **Endpoint** = API operation with HTTP method and path. Actual paths use the base URLs defined in each section.
- **Frontend consumer** = the page/component/store that calls it.
- **Contract source** = the mock service / utility file that currently implements it in Phase 1.
- **Auth** = whether an authenticated session is required (`httpOnly` cookie with `Bearer` token).
- **Response shape** = all endpoints return `{ ok: boolean, ...payload }` on success, `{ ok: false, code, message, errors? }` on failure.

---

## Section Index

| # | Section | File | Primary purpose |
|---|---------|------|-----------------|
| 1 | [Authentication & Sessions](sections/01-authentication-sessions.md) | `01-authentication-sessions.md` | Login, MFA, password reset, session lifecycle |
| 2 | [KYC Verification](sections/02-kyc-verification.md) | `02-kyc-verification.md` | Identity/address/bank details, documents, submit & review |
| 3 | [Account Security](sections/03-account-security.md) | `03-account-security.md` | Password change, MFA setup, recovery codes, session revocation, activity timeline |
| 4 | [Trading Engine & Market Data](sections/04-trading-engine-market-data.md) | `04-trading-engine-market-data.md` | Initial snapshot, account state, simulation tick, broker feed |
| 5 | [Strategies](sections/05-strategies.md) | `05-strategies.md` | List, detail, lifecycle (start/pause/stop/error), mode switching, capital allocation |
| 6 | [Positions & Orders](sections/06-positions-orders.md) | `06-positions-orders.md` | List positions, square off, list orders, cancel, place order |
| 7 | [Risk Management](sections/07-risk-management.md) | `07-risk-management.md` | Risk settings GET/POST, validation endpoints, usage metrics |
| 8 | [Performance & Trade Log](sections/08-performance-trade-log.md) | `08-performance-trade-log.md` | Trades list/export, analytics (equity curve, strategy stats), date-range filtering |
| 9 | [Dashboard & Market Overview](sections/09-dashboard-market-overview.md) | `09-dashboard-market-overview.md` | Account summary, intraday chart, strategy table, risk summary, positions, alerts, feed health |
| 10 | [Audit & Operational Logs](sections/10-audit-operational-logs.md) | `10-audit-operational-logs.md` | Log query with filters (level, strategyId, time range, text search) |
| 11 | [Kill Switch](sections/11-kill-switch.md) | `11-kill-switch.md` | Execute global kill switch (stop all strategies, cancel orders, square off positions) |
| 12 | [Simulation & Tick Engine](sections/12-simulation-tick-engine.md) | `12-simulation-tick-engine.md` | Simulation tick (Phase 1), broker toggle, feed pause, reset |
| 13 | [Utility / Shared Services](sections/13-utility-shared-services.md) | `13-utility-shared-services.md` | Client-side utility reference (formatting, CSV, financial math) — no backend endpoints |
| 14 | [WebSocket Real-Time Feed](sections/14-websocket-realtime-feed.md) | `14-websocket-realtime-feed.md` | Phase 2 live broker feed — connection, message schema, heartbeat, fallback |

---

## Complete API Endpoint List

### Auth (`/api/v1/auth`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/auth/restore-session` | Restore session on page load |
| POST | `/auth/login` | Owner login |
| POST | `/auth/verify-mfa` | Verify TOTP MFA code |
| POST | `/auth/verify-recovery-code` | MFA fallback via recovery code |
| POST | `/auth/resend-mfa` | Resend MFA challenge |
| POST | `/auth/cancel-challenge` | Abort pending MFA challenge |
| POST | `/auth/request-password-reset` | Request password reset link |
| POST | `/auth/validate-reset-token` | Validate reset token |
| POST | `/auth/reset-password` | Set new password via token |
| POST | `/auth/logout` | Terminate current session |
| POST | `/auth/expire-session` | Server-initiated session expiry |
| POST | `/auth/touch-session` | Extend idle expiry on user activity |
| GET | `/auth/session-policy` | Get session TTL policy |
| GET | `/auth/sessions` | List all owner sessions |
| DELETE | `/auth/sessions/:targetSessionId` | Revoke a specific session |
| DELETE | `/auth/sessions/others` | Revoke all sessions except current |
| GET | `/auth/last-login` | Get last login metadata |
| GET | `/auth/security-activity` | Get security activity events (alias for §3.10) |
| GET | `/auth/mfa/state` | Get current MFA enabled state |
| GET | `/auth/password-updated-at` | Get timestamp of last password change |

### KYC (`/api/v1/kyc`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/kyc/profile` | Get full KYC profile |
| GET | `/kyc/status` | Get lightweight KYC status |
| GET | `/kyc/timeline` | Get KYC audit timeline |
| POST | `/kyc/personal-details` | Save personal details |
| POST | `/kyc/identity-details` | Save identity details |
| POST | `/kyc/address-details` | Save address details |
| POST | `/kyc/bank-details` | Save bank details |
| POST | `/kyc/documents/upload` | Upload document (multipart) |
| DELETE | `/kyc/documents/:documentId` | Remove a document |
| POST | `/kyc/submit` | Submit KYC application |
| POST | `/kyc/demo/review-outcome` | Demo: apply mock review outcome |
| POST | `/kyc/demo/reset` | Demo: reset KYC to initial state |

### Account Security (`/api/v1/security`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/security/overview` | Get full security overview (sessions + activity bundled) |
| POST | `/security/change-password` | Change password (authenticated) |
| POST | `/security/mfa/begin-setup` | Begin TOTP MFA setup |
| POST | `/security/mfa/confirm-setup` | Confirm MFA setup with code |
| POST | `/security/mfa/disable` | Disable MFA |
| POST | `/security/recovery-codes/regenerate` | Regenerate 10 recovery codes |
| GET | `/security/recovery-codes/reveal` | Reveal recovery codes (demo only) |
| DELETE | `/security/sessions/:targetSessionId` | Revoke a specific session |
| DELETE | `/security/sessions/others` | Revoke all other sessions |
| GET | `/security/activity-timeline` | Get security activity timeline (canonical) |
| POST | `/security/logout` | Sign out (delegates to auth logout) |
| POST | `/security/demo/simulate-expiry` | Demo: simulate session expiry |

### Trading Engine (`/api/v1/trading`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/trading/snapshot` | Full initial trading snapshot |
| GET | `/trading/account` | Account state only (lightweight) |
| POST | `/trading/tick` | Simulation tick — Phase 1 only |
| POST | `/trading/broker/toggle` | Toggle broker connection (alias for §12.4) |
| POST | `/trading/feed/toggle-pause` | Toggle feed pause (alias for §12.5) |
| POST | `/trading/simulate/loss-breach` | Demo: inject daily loss breach |
| POST | `/trading/reset-snapshot` | Demo: reset to initial seed state |

### Strategies (`/api/v1/strategies`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/strategies` | List all strategies |
| GET | `/strategies/:strategyId` | Get single strategy detail |
| POST | `/strategies/:strategyId/start` | Start strategy |
| POST | `/strategies/:strategyId/pause` | Pause strategy |
| POST | `/strategies/:strategyId/stop` | Stop strategy |
| POST | `/strategies/:strategyId/acknowledge-error` | Acknowledge strategy error |
| POST | `/strategies/:strategyId/mode` | Set strategy trading mode |
| POST | `/strategies/:strategyId/capital` | Update strategy allocated capital |

### Positions (`/api/v1/positions`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/positions` | List all open positions |
| POST | `/positions/:positionId/square-off` | Square off a position |

### Orders (`/api/v1/orders`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/orders` | List all orders (filterable by status) |
| POST | `/orders` | Place a new order |
| POST | `/orders/:orderId/cancel` | Cancel an open order |

### Risk Management (`/api/v1/risk`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/risk/settings` | Get current risk settings |
| POST | `/risk/settings` | Save / update risk settings |
| POST | `/risk/validate/daily-loss-limit` | Check daily loss limit breach |
| POST | `/risk/validate/max-open-positions` | Check max open positions reached |
| POST | `/risk/validate/order` | Validate order against risk limits |
| POST | `/risk/validate/strategy-capital` | Validate strategy capital allocation |
| POST | `/risk/validate/can-start-strategy` | Check if strategy can start |
| POST | `/risk/metrics` | Compute risk usage metrics |

### Performance (`/api/v1/performance`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/performance/trades` | List trades with filters |
| GET | `/performance/trades/export/csv` | Export trades as CSV (Phase 2) |
| POST | `/performance/analytics/filter-trades-by-range` | Filter trades by date range preset |
| POST | `/performance/analytics/position-pnl` | Calculate position unrealized P&L |
| POST | `/performance/analytics/used-margin` | Calculate total used margin |
| POST | `/performance/analytics/strategy-intraday-metrics` | Compute strategy intraday metrics |
| POST | `/performance/analytics/performance-chart-data` | Build equity curve and P&L bar data |
| POST | `/performance/analytics/strategy-performance-stats` | Per-strategy performance statistics |

### Dashboard (`/api/v1/dashboard`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/dashboard/summary` | Account summary (5 stat cards) |
| GET | `/dashboard/intraday-pnl` | Intraday P&L series for chart |
| GET | `/dashboard/strategies` | Strategies summary table |
| GET | `/dashboard/risk-summary` | Risk summary panel data |
| GET | `/dashboard/positions` | Open positions for dashboard |
| GET | `/dashboard/latest-alerts` | Latest 5 log entries |
| GET | `/dashboard/feed-health` | Market feed health / stale-data state |

### Audit Logs (`/api/v1/logs`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/logs` | List logs with filters (level, strategyId, time range, text search) |

### Kill Switch (`/api/v1/kill-switch`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/kill-switch/execute` | Execute global kill switch |

### Simulation (`/api/v1/simulation`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/simulation/tick` | 1-second simulation tick (Phase 1 only) |
| POST | `/simulation/broker/toggle` | Toggle broker connection (canonical) |
| POST | `/simulation/feed/toggle-pause` | Toggle market feed pause (canonical) |
| POST | `/simulation/reset` | Reset to initial seed state (demo only) |

### WebSocket (`/api/v1/ws`)

| Protocol | Path | Description |
|----------|------|-------------|
| WebSocket | `/ws/feed` | Live broker price feed (Phase 2) |

---

## Cross-Cutting Contracts

| Item | Detail |
|------|--------|
| **Auth model** | Single-owner account (`USR-0001`). Session via `httpOnly`, `Secure`, `SameSite=Strict` cookie in production. |
| **Response envelope** | `{ ok: boolean; [payload]; code?: string; message?: string; errors?: Record<string,string> }` |
| **Error codes (AUTH)** | `INVALID_CREDENTIALS`, `RATE_LIMITED`, `INVALID_CODE`, `CHALLENGE_EXPIRED`, `CHALLENGE_LOCKED`, `NO_CHALLENGE`, `INVALID_RECOVERY_CODE`, `INVALID_TOKEN`, `EXPIRED_TOKEN`, `WEAK_PASSWORD`, `INVALID_CURRENT_PASSWORD`, `SESSION_NOT_FOUND` |
| **KYC statuses** | `NOT_STARTED`, `IN_PROGRESS`, `SUBMITTED`, `UNDER_REVIEW`, `ACTION_REQUIRED`, `APPROVED`, `REJECTED` |
| **Order statuses** | `open`, `executed`, `rejected`, `cancelled` |
| **Strategy statuses** | `running`, `paused`, `stopped`, `error` |
| **Trading modes** | `paper`, `live` |
| **Log levels** | `INFO`, `WARNING`, `ERROR` |
| **Performance ranges** | `today`, `1w`, `1m`, `3m`, `1y`, `all` |
| **Currency** | INR (₹), 2 decimal places, `en-IN` locale, explicit `+`/`-` prefix on P&L |
| **Reference date** | `2026-12-04` (NSE session, `09:15` open) |
| **`unrealizedPnl`** | Never stored or returned from backend. Always computed client-side from `avgPrice`, `ltp`, `qty`, `side`. |

---

## Phase 1 → Phase 2 Migration Notes

Phase 1 is a **frontend-only interactive mock**. All trading APIs are backed by the Zustand store + in-browser mock services. Phase 2 replaces each mock with real REST/WebSocket adapters, using the same frontend service facades.

**Key Phase 2 changes:**
1. Replace `POST /simulation/tick` with WebSocket feed (`/ws/feed`) — see Section 14
2. `GET /trading/snapshot` becomes the initial hydration endpoint on app load
3. Analytics endpoints (Section 8) may move from client-side `financialMath.js` to backend aggregation queries for performance
4. Kill switch (Section 11) may add re-authentication requirement before execution
5. CSV export (Section 8.2) moves from browser Blob to server-generated `text/csv` response for large datasets

---

## Changelog (Audit Corrections)

| Section | Change |
|---------|--------|
| §1.1 | Fixed HTTP method: `POST` → `GET` for restore-session |
| §1.10 | Removed `POST /auth/change-password` — canonical endpoint is `POST /security/change-password` (§3.2) |
| §1.14 | Noted that session policy is currently read from client constants; endpoint provided for Phase 2 |
| §1.15 | Clarified that session list is consumed via `GET /security/overview` in practice |
| §1.19 | Noted `GET /auth/security-activity` is an alias for `GET /security/activity-timeline` (§3.10) |
| §1.20 | Removed `POST /auth/mfa/enable` toggle — real flow is begin-setup/confirm-setup/disable in §3; removed duplicate recovery code endpoints |
| §2.8 | Removed `onProgress` from request payload table — it is a client-side callback, not an HTTP field |
| §3.10 | Clarified this is the canonical activity endpoint; §1.19 is an alias |
| §3.12 | Noted that logout routes through `useAuthStore.logout()` → `POST /auth/logout`; this endpoint delegates there |
| §4.3–4.4 | Marked `POST /trading/broker/toggle` and `POST /trading/feed/toggle-pause` as aliases for §12.4–12.5 |
| §4 | Added `GET /trading/account` (new) |
| §5 | Added `GET /strategies` (new) and `GET /strategies/:id` (new) |
| §5.5–5.6 | Removed `strategyId` from request body — it is already in the URL path |
| §6 | Fixed all endpoint prefixes: `/trading/positions/...` → `/positions/...`; `/trading/orders/...` → `/orders/...` |
| §6 | Added `GET /positions` (new) and `GET /orders` (new) |
| §7.1 | Added `GET /risk/settings` (new) |
| §7.2–7.3 | Fixed HTTP method: `GET` → `POST` (GET requests cannot carry a JSON body) |
| §8 | Fixed base URL: `/api/v1` → `/api/v1/performance` for all endpoints |
| §8.3–8.8 | Fixed paths: `/analytics/...` → `/performance/analytics/...` |
| §8.7 | Fixed request payload: added `allTrades`, `rangeTrades`, `sessionOpeningCapital`; fixed response field names: `equityCurve`→`equityPoints`, `dailyPnlBars`→`pnlBars`; added missing fields |
| §8.8 | Fixed response: changed from dict-keyed-by-id to array; fixed field names: `averageWin`→`avgWin`, `averageLoss`→`avgLoss`, `maximumDrawdown`→`maxDrawdown`; added `strategyId`, `strategyName`, `mode`, `status` |
| §9.5 | Removed `unrealizedPnl` from position response — not a stored field; computed client-side only |
| §9 | Added `GET /dashboard/feed-health` (new) |
| §10.2 | Removed `POST /logs` as a frontend-callable REST endpoint — log creation is an internal side effect |
| §10.1 | Added `startTime`, `endTime`, `search` query params |
| §11.2–11.5 | Removed `GET /kill-switch/banner`, `POST /kill-switch/dialog/open`, `POST /kill-switch/dialog/close`, `POST /kill-switch/banner/dismiss` — all are client-only Zustand state |
| §12.2 | Removed `POST /simulation/positions/mark-to-market` — pure client function |
| §12.3 | Removed `POST /simulation/clock/advance` — pure client function |
| §13 | Removed all `POST /utils/...` endpoints — all are pure client-side functions; documented correct function signatures instead |
| §13.5 | Corrected CSV export function names: `exportToCsv` does not exist; correct functions are `generateCsvContent(headers, rows)` and `downloadCsvFile(filename, headers, rows)` |
| §14 | Added entire new section: WebSocket Real-Time Feed (Phase 2) |
