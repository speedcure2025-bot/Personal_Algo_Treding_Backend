# Section 1 — Authentication & Sessions

**Domain:** Auth (AUTH-001)  
**Contract source:** `src/modules/auth/services/authService.js`, `mockAuthService.js`  
**Frontend state:** `src/modules/auth/store/useAuthStore.js`  
**Auth required:** No (these are the login/session endpoints themselves)  
**Base URL (suggested):** `/api/v1/auth`

---

## 1.1 POST /auth/restore-session — Restore session on page load
**Frontend caller:** `useAuthStore.bootstrap()` → `SessionBootstrap.jsx`, `RequireAuth.jsx`

**Request payload:** `none` (reads `httpOnly` cookie / `sessionStorage` marker server-side)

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
  "session": { "id": "SES-9003", "userId": "USR-0001", "email": "owner@algocontrol.demo", "issuedAt": "...", "expiresAt": "...", "idleExpiresAt": "...", "lastActiveAt": "...", "device": {...}, "location": "...", "ip": "..." },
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
{ "ok": true, "session": { "id": "SES-9004", ... }, "user": { "id": "USR-0001", ... } }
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
{ "ok": true, "session": { ... }, "user": { ... } }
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
{ "ok": true, "message": "If an account exists for that email, a password reset link has been sent.", "demoToken": "RST-4101" }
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

## 1.10 POST /auth/change-password — Authenticated password change
**Frontend caller:** `ChangePasswordCard.jsx` → `useSecurityStore.changePassword(...)` → `authService.changePassword(...)`

**Request payload:**
```json
{ "sessionId": "SES-9004", "currentPassword": "AlgoControl#2026", "newPassword": "NewPass#2026" }
```

**Response success (200 OK):**
```json
{ "ok": true }
```

**Response failure (401/400):**
```json
{ "ok": false, "code": "SESSION_NOT_FOUND" | "INVALID_CURRENT_PASSWORD" | "WEAK_PASSWORD", "message": "Current password is incorrect." }
```

---

## 1.11 POST /auth/logout — Terminate current session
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

## 1.12 POST /auth/expire-session — Server-initiated session expiry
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

## 1.13 POST /auth/touch-session — Extend idle expiry on activity
**Frontend caller:** `useAuthStore.touch()` (activity event listener) → `authService.touchSession({ sessionId })`

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{ "ok": true }
```

---

## 1.14 GET /auth/session-policy — Get session TTL policy
**Frontend caller:** `useAuthStore` internal (reads policy constants)

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "absoluteTimeoutMs": 28800000, "idleTimeoutMs": 1800000, "activityThrottleMs": 5000 }
```

---

## 1.15 GET /auth/sessions — List all owner sessions
**Frontend caller:** `SecuritySettingsPage.jsx` (ActiveSessionsCard) → `authService.listSessions({ sessionId })`

**Request payload:** `none` (sessionId from cookie)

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
    },
    {
      "id": "SES-9001",
      "deviceLabel": "Safari · macOS",
      "browser": "Safari",
      "os": "macOS",
      "deviceType": "desktop",
      "location": "Pune, IN",
      "ip": "49.36.•••.••",
      "issuedAt": "2026-12-02T12:00:00.000Z",
      "lastActiveAt": "2026-12-02T12:30:00.000Z",
      "isCurrent": false
    }
  ]
}
```

---

## 1.16 DELETE /auth/sessions/:targetSessionId — Revoke a session
**Frontend caller:** `SecuritySettingsPage.jsx` → `authService.revokeSession({ sessionId, targetSessionId })`

**Request payload:** `none` (sessionId, targetSessionId in URL/body)

**Response success (200 OK):**
```json
{ "ok": true, "revokedCurrent": false, "revokedCount": 1 }
```

**Response failure (404 Not Found):**
```json
{ "ok": false, "code": "SESSION_NOT_FOUND", "message": "Session not found." }
```

---

## 1.17 DELETE /auth/sessions/others — Revoke all other sessions
**Frontend caller:** `SecuritySettingsPage.jsx` → `authService.revokeOtherSessions({ sessionId })`

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{ "ok": true, "revokedCount": 2 }
```

---

## 1.18 GET /auth/last-login — Get last login metadata
**Frontend caller:** `SecuritySettingsPage.jsx` (SecurityOverviewCards) → `authService.getLastLogin()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "lastLoginAt": "2026-12-04T14:10:00.000Z", "lastLoginDevice": "Chrome · Windows", "previousLogin": { "at": "2026-12-03T09:00:00.000Z", "device": "Safari · macOS" } }
```

---

## 1.19 GET /auth/security-activity — Get security activity events
**Frontend caller:** `SecuritySettingsPage.jsx` (SecurityActivityTimeline) → `authService.getSecurityActivity()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "activity": [
    { "id": "ACT-5001", "type": "login", "label": "Signed in", "detail": "Chrome · Windows · Bhubaneswar, IN", "tone": "success", "at": "2026-12-04T14:10:00.000Z" },
    { "id": "ACT-5000", "type": "password_reset_requested", "label": "Password reset requested", "detail": "o*****@algocontrol.demo", "tone": "info", "at": "2026-12-03T20:00:00.000Z" }
  ]
}
```
*`type` ∈ `login | login_failed | logout | mfa_failed | mfa_enabled | mfa_disabled | recovery_code | recovery_failed | recovery_regenerated | password | password_failed | password_reset | password_reset_requested | session_revoked | session_expired`*

---

## 1.20 MFA state management (get/set)
**Frontend caller:** `SecuritySettingsPage.jsx` (MfaCard)

| Endpoint | Method | Request payload | Response payload |
|----------|--------|-----------------|------------------|
| `GET /auth/mfa/state` | GET | `{ userId? }` | `{ mfaEnabled: boolean, recoveryCodesRemaining: number }` |
| `POST /auth/mfa/enable` | POST | `{ enabled: boolean, userId? }` | `{ ok: true }` |
| `GET /auth/recovery-codes` | GET | `none` | `{ codes: [{ code: string, used: boolean }] }` |
| `POST /auth/recovery-codes/regenerate` | POST | `none` | `{ codes: string[] }` |
| `GET /auth/password-updated-at` | GET | `{ userId? }` | `{ passwordUpdatedAt: string \| null }` |

---

## Shared types

**Challenge:** `{ id, userId, maskedDestination, issuedAt, expiresAt, attemptsRemaining }` — never contains the actual code.

**PublicUser:** `{ id, email, displayName, initials, mfaEnabled, createdAt, passwordUpdatedAt }` — never the password.

**Session:** `{ id, userId, email, issuedAt, expiresAt, idleExpiresAt, lastActiveAt, device, location, ip, isDemoSeed? }`

**SessionDescriptor:** `{ id, deviceLabel, browser, os, deviceType, location, ip, issuedAt, lastActiveAt, isCurrent }`

**SecurityActivityEvent:** `{ id, type, label, detail, tone, at }` — `tone` ∈ `success | danger | warning | info | neutral`

---

## Mock latency & notes
- All mock auth methods simulate `latencyMs: 450` (configurable via `configureMockAuth`).
- Credentials compared in plain text in Phase 1 — backend must verify server-side and never return passwords.
- Session marker kept in `sessionStorage` only (non-secret demo); production must use `httpOnly`, `Secure`, `SameSite` cookies.
