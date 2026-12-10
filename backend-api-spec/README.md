# Backend API Specification — Algo Control

> Personal Algorithmic Trading Control Panel (BRD-ALGO-001 · Phase 1 → Phase 2 backend readiness)
>
> This document lists every backend API the **frontend integrates**, organized section-wise by domain.
> It is derived from the live frontend source under `src/` and the mock service contracts used during Phase 1.
>
> **Use:** Handoff to the backend team for Phase 2 implementation. Each section lists the frontend consumers,
> the service-contract source file(s), expected request/response shapes, auth requirements, and status.

---

## How to read this document

- **Section** = backend domain grouping (e.g. Auth, KYC, Trading, Risk).
- **Endpoint** = logical API operation inferred from the frontend service method. Actual URL paths are *to be defined* by the backend team; this spec defines the **contract** (method name, params, response shape).
- **Frontend consumer** = the page/component/store that calls it.
- **Contract source** = the mock service / provider file that currently implements it in-browser.
- **Auth** = whether an authenticated session is required (`Bearer` / `httpOnly` cookie).
- **Response shape** = all services return `{ ok: true, ...payload } | { ok: false, code, message, errors? }`.

---

## Section index

| # | Section | File | Primary purpose |
|---|---------|------|-----------------|
| 1 | [Authentication & Sessions](sections/01-authentication-sessions.md) | `sections/01-authentication-sessions.md` | Login, MFA, password reset, session lifecycle |
| 2 | [KYC Verification](sections/02-kyc-verification.md) | `sections/02-kyc-verification.md` | Identity/address/bank details, documents, submit & review |
| 3 | [Account Security](sections/03-account-security.md) | `sections/03-account-security.md` | Password change, MFA setup, recovery codes, session revocation, activity timeline |
| 4 | [Trading Engine & Market Data](sections/04-trading-engine-market-data.md) | `sections/04-trading-engine-market-data.md` | Initial snapshot, positions, orders, trades, simulation tick, broker feed |
| 5 | [Strategies](sections/05-strategies.md) | `sections/05-strategies.md` | CRUD lifecycle, mode switching, capital allocation, error acknowledgement |
| 6 | [Positions & Orders](sections/06-positions-orders.md) | `sections/06-positions-orders.md` | Square off, cancel, place/simulate order, order history |
| 7 | [Risk Management](sections/07-risk-management.md) | `sections/07-risk-management.md` | Risk settings CRUD, validation, capital guardrails, usage metrics |
| 8 | [Performance & Trade Log](sections/08-performance-trade-log.md) | `sections/08-performance-trade-log.md` | Equity curve, daily P&L, strategy stats, date-range filtering, CSV export |
| 9 | [Dashboard & Market Overview](sections/09-dashboard-market-overview.md) | `sections/09-dashboard-market-overview.md` | Account summary, intraday P&L chart, strategies table, latest alerts, risk summary |
| 10 | [Audit & Operational Logs](sections/10-audit-operational-logs.md) | `sections/10-audit-operational-logs.md` | Strategy lifecycle, mode changes, square-offs, risk changes, kill switch |
| 11 | [Kill Switch (Global)](sections/11-kill-switch.md) | `sections/11-kill-switch.md` | Stop all strategies, cancel open orders, square off positions |
| 12 | [Simulation & Tick Engine](sections/12-simulation-tick-engine.md) | `sections/12-simulation-tick-engine.md` | 1-second simulated ticks, clock advancement, mark-to-market, stale-data detection |
| 13 | [Utility / Shared Services](sections/13-utility-shared-services.md) | `sections/13-utility-shared-services.md` | Financial math, formatting, CSV export, toasts, logging event creation |

---

## Cross-cutting contracts

| Item | Detail |
|------|--------|
| **Auth model** | Single-owner account (`USR-0001`). Session via `httpOnly`, `Secure`, `SameSite` cookie in production; demo uses `sessionStorage` non-secret marker (`algocontrol.auth.mockSession`). |
| **Response envelope** | `{ ok: boolean; [payload]; code?: string; message?: string; errors?: Record<string,string> }` |
| **Error codes (AUTH)** | `INVALID_CREDENTIALS`, `RATE_LIMITED`, `INVALID_CODE`, `CHALLENGE_EXPIRED`, `CHALLENGE_LOCKED`, `NO_CHALLENGE`, `INVALID_RECOVERY_CODE`, `INVALID_TOKEN`, `EXPIRED_TOKEN`, `WEAK_PASSWORD`, `INVALID_CURRENT_PASSWORD`, `SESSION_NOT_FOUND` |
| **KYC statuses** | `NOT_STARTED`, `IN_PROGRESS`, `SUBMITTED`, `UNDER_REVIEW`, `ACTION_REQUIRED`, `APPROVED`, `REJECTED` |
| **Order statuses** | `OPEN`, `EXECUTED`, `REJECTED`, `CANCELLED` |
| **Strategy statuses** | `RUNNING`, `PAUSED`, `STOPPED`, `ERROR` |
| **Trading modes** | `PAPER`, `LIVE` |
| **Log levels** | `INFO`, `WARNING`, `ERROR` |
| **Performance ranges** | `today`, `1w`, `1m`, `3m`, `1y`, `all` |
| **Currency** | INR (₹), 2 decimals, `en-IN` formatting, `+` / `-` signs on P&L |
| **Reference date** | `2026-12-04` (NSE session, `09:15` open) |
| **Mock latency** | Auth 450ms, KYC 350ms, Security 400ms (configurable per mock) |

---

## Status note

Phase 1 is a **frontend-only interactive mock**. All APIs above are currently backed by in-browser mock services (`mockAuthService`, `mockKycService`, `mockSecurityService`, `tradingDataProvider`, `riskValidationService`, `loggingService`) and a Zustand store (`useTradingStore`). Phase 2 replaces each mock implementation with real REST/WebSocket backend adapters **without changing the UI layer**, because every module imports only the service facade (`authService.js`, `kycService.js`, `securityService.js`, `tradingDataProvider.js`).

---

## Files in this spec

- `README.md` — this overview
- `sections/01-authentication-sessions.md`
- `sections/02-kyc-verification.md`
- `sections/03-account-security.md`
- `sections/04-trading-engine-market-data.md`
- `sections/05-strategies.md`
- `sections/06-positions-orders.md`
- `sections/07-risk-management.md`
- `sections/08-performance-trade-log.md`
- `sections/09-dashboard-market-overview.md`
- `sections/10-audit-operational-logs.md`
- `sections/11-kill-switch.md`
- `sections/12-simulation-tick-engine.md`
- `sections/13-utility-shared-services.md`
