# Section 1 — Authentication & Sessions

**Domain:** Auth (AUTH-001)  
**Contract source:** `src/modules/auth/services/authService.js`, `mockAuthService.js`  
**Frontend state:** `src/modules/auth/store/useAuthStore.js`  
**Auth required:** No (these are the login/session endpoints themselves)  
**Base URL:** `/api/v1/auth`

---

## 1.1 GET /auth/restore-session — Restore session on page load

> **FIX:** Method changed from `POST` to `GET`. Restore-session reads existing state from a cookie/token — it creates nothing, so `GET` is correct.

**Frontend caller:** `useAuthStore.bootstrap()` → `SessionBootstrap.jsx`, `RequireAuth.jsx`

**Request payload:** `none` (reads `httpOnly` cookie server-side; no request body)

**Response (200 OK):**
```json
{
  "ok": true,
  "session": {
    "id": "SES-9001",
    "userId": "USR-0001",
    "email": "owner@algocontrol.demo",
    "issuedAt": "2026-12-04T08:00:00.000Z",
    "expiresAt": "2026-12-04T16:00:00.000Z",
    "idleExpiresAt": "2026-12-04T14:30:00.000Z",
    "lastActiveAt": "2026-12-04T14:25:00.000Z",
    "device": { "label": "Safari · macOS", "browser": "Safari", "os": "macOS", "deviceType": "desktop" },
    "location": "Pune, IN",
    "ip": "49.36.•••.••",
    "isDemoSeed": false
  },
  "user": {
    "id": "USR-0001",
    "email": "owner@algocontrol.demo",
    "displayName": "Arjun Mehta",
    "initials": "AM",
    "mfaEnabled": true,
    "createdAt": "2026-11-02T09:15:00.000Z",
    "passwordUpdatedAt": "2026-11-02T09:15:00.000Z"
  }
}
```

**Response (401 Unauthorized):**
```json
{ "ok": false, "reason": "NO_SESSION" | "EXPIRED" | "NO_USER" | "INVALID", "message": "Session not found or expired." }
```

---

## 1.2 POST /auth/login — Owner login

**Frontend caller:** `LoginPage.jsx` → `useAuthStore.login({ email, password })`

**Request payload:**
```json
{
  "email": "owner@algocontrol.demo",
  "password": "AlgoControl#2026"
}
```

**Response success — MFA required (200 OK):**
```json
{
  "ok": true,
  "stage": "mfa_required",
  "challenge": {
    "id": "CHL-4101",
    "userId": "USR-0001",
    "maskedDestination": "o******@algocontrol.demo",
    "issuedAt": "2026-12-04T14:18:24.000Z",
    "expiresAt": "2026-12-04T14:23:24.000Z",
    "attemptsRemaining": 5
  },
  "user": {
    "id": "USR-0001",
    "email": "owner@algocontrol.demo",
    "displayName": "Arjun Mehta",
    "initials": "AM",
    "mfaEnabled": true
  }
}
```

**Response success — authenticated (200 OK):**
```json
{
  "ok": true,
  "stage": "authenticated",
  "session": { "id": "SES-9003", "userId": "USR-0001", "email": "owner@algocontrol.demo", "issuedAt": "...", "expiresAt": "...", "idleExpiresAt": "...", "lastActiveAt": "...", "device": {}, "location": "...", "ip": "..." },
  "user": { "id": "USR-0001", "email": "owner@algocontrol.demo", "displayName": "Arjun Mehta", "initials": "AM", "mfaEnabled": true }
}
```

**Response failure (401 Unauthorized):**
```json
{ "ok": false, "code": "INVALID_CREDENTIALS" | "RATE_LIMITED", "message": "Email or password is incorrect." }
```

---

## 1.3 POST /auth/verify-mfa — Verify MFA code

**Frontend caller:** `MfaPage.jsx` → `useAuthStore.verifyMfa(code)`

**Request payload:**
```json
{ "challengeId": "CHL-4101", "code": "482913" }
```

**Response success (200 OK):**
```json
{ "ok": true, "session": { "id": "SES-9004" }, "user": { "id": "USR-0001" } }
```

**Response failure (401 Unauthorized):**
```json
{ "ok": false, "code": "NO_CHALLENGE" | "CHALLENGE_EXPIRED" | "CHALLENGE_LOCKED" | "INVALID_CODE", "message": "Incorrect code.", "attemptsRemaining": 4 }
```

---

## 1.4 POST /auth/verify-recovery-code — MFA fallback via recovery code

**Frontend caller:** `MfaPage.jsx` → `useAuthStore.verifyRecoveryCode(code)`

**Request payload:**
```json
{ "challengeId": "CHL-4101", "code": "AC-2F7KQ-9MX4D" }
```

**Response success (200 OK):**
```json
{ "ok": true, "session": {}, "user": {} }
```

**Response failure (401 Unauthorized):**
```json
{ "ok": false, "code": "NO_CHALLENGE" | "CHALLENGE_EXPIRED" | "INVALID_RECOVERY_CODE", "message": "That recovery code is invalid or has already been used." }
```

---

## 1.5 POST /auth/resend-mfa — Resend MFA challenge

**Frontend caller:** `MfaPage.jsx` → `useAuthStore.resendMfa()`

**Request payload:**
```json
{ "challengeId": "CHL-4101" }
```

**Response success (200 OK):**
```json
{ "ok": true, "challenge": { "id": "CHL-4102", "maskedDestination": "o******@algocontrol.demo", "issuedAt": "...", "expiresAt": "...", "attemptsRemaining": 5 } }
```

**Response failure (400 Bad Request):**
```json
{ "ok": false, "code": "NO_CHALLENGE", "message": "No verification is pending. Sign in again." }
```

---

## 1.6 POST /auth/cancel-challenge — Abort pending MFA challenge

**Frontend caller:** `MfaPage.jsx` → `useAuthStore.cancelMfa()`

**Request payload:**
```json
{ "challengeId": "CHL-4101" }
```

**Response success (200 OK):**
```json
{ "ok": true }
```

---

## 1.7 POST /auth/request-password-reset — Request password reset link

**Frontend caller:** `ForgotPasswordPage.jsx` → `useAuthStore.requestPasswordReset(email)`

**Request payload:**
```json
{ "email": "owner@algocontrol.demo" }
```

**Response success (200 OK):** — always `ok: true` to prevent user enumeration
```json
{ "ok": true, "message": "If an account exists for that email, a password reset link has been sent." }
```

---

## 1.8 POST /auth/validate-reset-token — Validate reset token

**Frontend caller:** `ResetPasswordPage.jsx` → `useAuthStore.validateResetToken(token)`

**Request payload:**
```json
{ "token": "RST-4101" }
```

**Response success (200 OK):**
```json
{ "ok": true, "valid": true, "email": "o*****@algocontrol.demo" }
```

**Response failure (400 Bad Request):**
```json
{ "ok": false, "valid": false, "code": "INVALID_TOKEN" | "EXPIRED_TOKEN", "message": "This reset link is invalid." }
```

---

## 1.9 POST /auth/reset-password — Set new password via token

**Frontend caller:** `ResetPasswordPage.jsx` → `useAuthStore.resetPassword({ token, newPassword })`

**Request payload:**
```json
{ "token": "RST-4101", "newPassword": "NewPass#2026" }
```

**Response success (200 OK):**
```json
{ "ok": true }
```

**Response failure (400 Bad Request):**
```json
{ "ok": false, "code": "INVALID_TOKEN" | "EXPIRED_TOKEN" | "WEAK_PASSWORD", "message": "Use at least 10 characters with uppercase, lowercase, number or symbol (3 of 4)." }
```

---

## 1.10 POST /auth/logout — Terminate current session

> **FIX:** `POST /auth/change-password` removed from this section. Password change is handled exclusively by `POST /security/change-password` (Section 3.2). The auth service `changePassword` method routes through the security service in the actual frontend call path.

**Frontend caller:** `useAuthStore.logout({ reason })`

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{ "ok": true }
```

---

## 1.11 POST /auth/expire-session — Server-initiated session expiry

**Frontend caller:** `useAuthStore.expireSession(reason)` → `authService.expireSession({ sessionId, reason })`

**Request payload:**
```json
{ "sessionId": "SES-9004", "reason": "idle" }
```
*`reason` ∈ `idle` | `absolute` | `simulated`*

**Response success (200 OK):**
```json
{ "ok": true }
```

---

## 1.12 POST /auth/touch-session — Extend idle expiry on user activity

**Frontend caller:** `useAuthStore.touch()` (activity event listener: `pointerdown`, `keydown`, `scroll`, `touchstart`)

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{ "ok": true }
```

**Note:** The frontend throttles calls to this endpoint to once per 5 seconds (`SESSION_POLICY.activityThrottleMs = 5000`).

---

## 1.13 GET /auth/session-policy — Get session TTL policy

> **NOTE:** The frontend currently reads session policy constants locally from `authConstants.js` and does **not** make an HTTP call to this endpoint in Phase 1. This endpoint should be implemented for Phase 2 so the backend can dynamically configure session timeouts without a frontend deploy.

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "absoluteTimeoutMs": 28800000, "idleTimeoutMs": 1800000, "activityThrottleMs": 5000 }
```

---

## 1.14 GET /auth/sessions — List all owner sessions

> **NOTE:** In practice, session list data is consumed through `GET /security/overview` (Section 3.1), which bundles sessions inside the overview response. This standalone endpoint is provided for cases where only session data is needed without the full security overview.

**Frontend caller:** `authService.listSessions({ sessionId })` (via `ActiveSessionsCard.jsx` through the security store)

**Request payload:** `none` (session identity from `httpOnly` cookie)

**Response success (200 OK):**
```json
{
  "sessions": [
    {
      "id": "SES-9004",
      "deviceLabel": "Chrome · Android",
      "browser": "Chrome",
      "os": "Android",
      "deviceType": "mobile",
      "location": "Bengaluru, IN",
      "ip": "106.51.•••.••",
      "issuedAt": "2026-12-03T10:00:00.000Z",
      "lastActiveAt": "2026-12-03T10:30:00.000Z",
      "isCurrent": true
    }
  ]
}
```

---

## 1.15 DELETE /auth/sessions/:targetSessionId — Revoke a specific session

**Frontend caller:** `authService.revokeSession({ sessionId, targetSessionId })`

**Request payload:** `none` (targetSessionId in URL path; current sessionId from cookie)

**Response success (200 OK):**
```json
{ "ok": true, "revokedCurrent": false, "revokedCount": 1 }
```

**Response failure (404 Not Found):**
```json
{ "ok": false, "code": "SESSION_NOT_FOUND", "message": "Session not found." }
```

---

## 1.16 DELETE /auth/sessions/others — Revoke all sessions except current

**Frontend caller:** `authService.revokeOtherSessions({ sessionId })`

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{ "ok": true, "revokedCount": 2 }
```

---

## 1.17 GET /auth/last-login — Get last login metadata

**Frontend caller:** `authService.getLastLogin()` → `SecurityOverviewCards.jsx`

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "lastLoginAt": "2026-12-04T14:10:00.000Z",
  "lastLoginDevice": "Chrome · Windows",
  "previousLogin": { "at": "2026-12-03T09:00:00.000Z", "device": "Safari · macOS" }
}
```

---

## 1.18 GET /auth/security-activity — Get security activity events

> **NOTE:** This endpoint and `GET /security/activity-timeline` (Section 3.10) return the same data. The canonical implementation belongs in Section 3 (`/security/activity-timeline`). This path is an alias for backward compatibility. Backend should implement one and redirect/alias the other.

**Frontend caller:** `authService.getSecurityActivity()` → `SecurityActivityTimeline.jsx`

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "activity": [
    { "id": "ACT-5001", "type": "login", "label": "Signed in", "detail": "Chrome · Windows · Bhubaneswar, IN", "tone": "success", "at": "2026-12-04T14:10:00.000Z" }
  ]
}
```
*`type` ∈ `login | login_failed | logout | mfa_failed | mfa_enabled | mfa_disabled | recovery_code | recovery_failed | recovery_regenerated | password | password_failed | password_reset | password_reset_requested | session_revoked | session_expired`*

---

## 1.19 — MFA State Management

> **FIX:** The original single `POST /auth/mfa/enable` toggle endpoint is removed. MFA follows a multi-step flow. The correct endpoints are in Section 3 (`/security/mfa/begin-setup`, `/security/mfa/confirm-setup`, `/security/mfa/disable`). The endpoints below are read-only helpers only.

| Endpoint | Method | Purpose | Response |
|----------|--------|---------|----------|
| `GET /auth/mfa/state` | GET | Get current MFA enabled state and remaining recovery code count | `{ mfaEnabled: boolean, recoveryCodesRemaining: number }` |
| `GET /auth/password-updated-at` | GET | Get timestamp of last password change | `{ passwordUpdatedAt: string \| null }` |

**Note:** Recovery code retrieval and regeneration are handled by `GET /security/recovery-codes/reveal` and `POST /security/recovery-codes/regenerate` in Section 3.

---

## Shared Types

**Challenge:** `{ id, userId, maskedDestination, issuedAt, expiresAt, attemptsRemaining }` — never contains the actual code.

**PublicUser:** `{ id, email, displayName, initials, mfaEnabled, createdAt, passwordUpdatedAt }` — never the password hash.

**Session:** `{ id, userId, email, issuedAt, expiresAt, idleExpiresAt, lastActiveAt, device, location, ip, isDemoSeed? }`

**SessionDescriptor:** `{ id, deviceLabel, browser, os, deviceType, location, ip, issuedAt, lastActiveAt, isCurrent }`

**SecurityActivityEvent:** `{ id, type, label, detail, tone, at }` — `tone` ∈ `success | danger | warning | info | neutral`

---

## Implementation Notes

- Credentials must be verified server-side with bcrypt (`passlib`); never return password hashes.
- Production sessions must use `httpOnly`, `Secure`, `SameSite=Strict` cookies — not `sessionStorage`.
- Absolute timeout: 8 hours (`28800000 ms`). Idle timeout: 30 minutes (`1800000 ms`).
- Rate limit login attempts (recommend: 5 failures per 15 minutes per IP).
- `POST /auth/change-password` has been removed from this section — use `POST /security/change-password` (Section 3.2).
