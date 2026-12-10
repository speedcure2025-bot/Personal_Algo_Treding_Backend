# Section 3 — Account Security

**Domain:** Account Security (AUTH-001 §10)  
**Contract source:** `src/modules/account-security/services/securityService.js`, `mockSecurityService.js`  
**Frontend state:** `src/modules/account-security/store/useSecurityStore.js`  
**Auth required:** Yes (`httpOnly` session cookie on every call)  
**Base URL:** `/api/v1/security`

---

## 3.1 GET /security/overview — Get full security overview

**Frontend caller:** `SecuritySettingsPage.jsx` → `useSecurityStore.loadOverview({ sessionId })`

This is the primary endpoint the security settings page calls on mount. It returns all security data in one response so the page renders without waterfall requests.

**Request payload:** `none` (session identity from `httpOnly` cookie)

**Response success (200 OK):**
```json
{
  "ok": true,
  "overview": {
    "mfaEnabled": true,
    "recoveryCodesRemaining": 10,
    "recoveryCodesTotal": 10,
    "lastLoginAt": "2026-12-04T14:10:00.000Z",
    "lastLoginDevice": "Chrome · Windows",
    "previousLogin": { "at": "2026-12-03T09:00:00.000Z", "device": "Safari · macOS" },
    "passwordUpdatedAt": "2026-11-02T09:15:00.000Z",
    "sessions": [
      {
        "id": "SES-9004",
        "deviceLabel": "Chrome · Windows",
        "browser": "Chrome",
        "os": "Windows",
        "deviceType": "desktop",
        "location": "Bhubaneswar, IN",
        "ip": "•••.•••.•••.•••",
        "issuedAt": "2026-12-04T14:10:00.000Z",
        "lastActiveAt": "2026-12-04T14:25:00.000Z",
        "isCurrent": true
      }
    ],
    "activity": [
      { "id": "ACT-5001", "type": "login", "label": "Signed in", "detail": "Chrome · Windows · Bhubaneswar, IN", "tone": "success", "at": "2026-12-04T14:10:00.000Z" }
    ]
  }
}
```

**SecurityOverview type:**
```
{
  mfaEnabled: boolean,
  recoveryCodesRemaining: number,
  recoveryCodesTotal: number,
  lastLoginAt: string | null,
  lastLoginDevice: string | null,
  previousLogin: { at: string, device: string } | null,
  passwordUpdatedAt: string | null,
  sessions: SessionDescriptor[],
  activity: SecurityActivityEvent[]
}
```

---

## 3.2 POST /security/change-password — Change password (authenticated)

> **NOTE:** This is the **canonical** password-change endpoint. `POST /auth/change-password` listed in the original Section 1.10 has been removed — the actual frontend call path goes through `securityService.changePassword()` which maps here. The response includes a refreshed `overview` so the page updates without a second request.

**Frontend caller:** `ChangePasswordCard.jsx` → `useSecurityStore.changePassword({ sessionId, currentPassword, newPassword })`

**Request payload:**
```json
{ "sessionId": "SES-9004", "currentPassword": "AlgoControl#2026", "newPassword": "NewPass#2026" }
```

**Password rules:** min 10 chars, must satisfy 3 of 4: uppercase, lowercase, digit, symbol.

**Response success (200 OK):**
```json
{ "ok": true, "overview": { "...SecurityOverview..." } }
```

**Response failure (400/401):**
```json
{ "ok": false, "code": "SESSION_NOT_FOUND" | "INVALID_CURRENT_PASSWORD" | "WEAK_PASSWORD", "message": "Current password is incorrect." }
```

---

## 3.3 POST /security/mfa/begin-setup — Begin TOTP MFA setup

**Frontend caller:** `MfaCard.jsx` → `useSecurityStore.beginMfaSetup({ sessionId })`

Generates a new TOTP secret and returns the `otpauth://` URL for QR code display. The secret is not committed until `confirm-setup` succeeds.

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{
  "ok": true,
  "setup": {
    "secret": "JBSWY3DPEHPK3PXPDEMO",
    "otpauthUrl": "otpauth://totp/AlgoControl:owner@algocontrol.demo?secret=JBSWY3DPEHPK3PXPDEMO&issuer=AlgoControl",
    "issuedAt": "2026-12-04T14:18:24.000Z"
  }
}
```

**Note:** Backend must implement real TOTP (RFC 6238). The `demoCode` field present in Phase 1 mock must be omitted in production.

---

## 3.4 POST /security/mfa/confirm-setup — Confirm MFA setup with TOTP code

**Frontend caller:** `MfaCard.jsx` → `useSecurityStore.confirmMfaSetup({ sessionId, code })`

Validates the TOTP code against the pending secret. On success: persists `mfaEnabled = true`, generates 10 recovery codes, invalidates any existing recovery codes.

**Request payload:**
```json
{ "sessionId": "SES-9004", "code": "482913" }
```

**Response success (200 OK):**
```json
{
  "ok": true,
  "recoveryCodes": [
    { "code": "AC-2F7KQ-9MX4D", "used": false },
    { "code": "AC-7QH3P-K2LVN", "used": false }
  ],
  "overview": { "...SecurityOverview..." }
}
```

**Response failure (400 Bad Request):**
```json
{ "ok": false, "code": "INVALID_CODE", "message": "The code does not match. Check your authenticator app." }
```

---

## 3.5 POST /security/mfa/disable — Disable MFA

**Frontend caller:** `MfaCard.jsx` → `useSecurityStore.disableMfa({ sessionId })`

Sets `mfaEnabled = false` and invalidates all existing recovery codes.

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{ "ok": true, "overview": { "...SecurityOverview..." } }
```

---

## 3.6 POST /security/recovery-codes/regenerate — Regenerate recovery codes

**Frontend caller:** `MfaCard.jsx` → `useSecurityStore.regenerateRecoveryCodes({ sessionId })`

Invalidates all existing recovery codes and issues 10 new ones. Requires MFA to already be enabled.

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{
  "ok": true,
  "recoveryCodes": [
    { "code": "AC-1HZT6-Y7AER", "used": false },
    { "code": "AC-2CWN3-X5UKM", "used": false }
  ],
  "overview": { "...SecurityOverview..." }
}
```

---

## 3.7 GET /security/recovery-codes/reveal — Reveal current recovery codes (demo / admin only)

> **WARNING:** A production backend must NOT re-expose recovery codes after initial issuance. This endpoint exists for the demo environment only. Gate it behind an `ENVIRONMENT=development` guard.

**Frontend caller:** `MfaCard.jsx` → `useSecurityStore.revealRecoveryCodes({ sessionId })`

**Request payload:** `none`

**Response success (200 OK — demo only):**
```json
{ "ok": true, "recoveryCodes": ["AC-2F7KQ-9MX4D", "AC-7QH3P-K2LVN"] }
```

**Response (production — 403 Forbidden):**
```json
{ "ok": false, "code": "NOT_AVAILABLE", "message": "Recovery codes cannot be re-revealed. Regenerate them if needed." }
```

---

## 3.8 DELETE /security/sessions/:targetSessionId — Revoke a specific session

**Frontend caller:** `ActiveSessionsCard.jsx` → `useSecurityStore.revokeSession({ sessionId, targetSessionId })`

**Request payload:** `none` (targetSessionId in URL path; current session from cookie)

**Response success (200 OK):**
```json
{ "ok": true, "revokedCurrent": false, "revokedCount": 1, "overview": { "...SecurityOverview..." } }
```

**Response failure (404 Not Found):**
```json
{ "ok": false, "code": "SESSION_NOT_FOUND", "message": "Session not found." }
```

---

## 3.9 DELETE /security/sessions/others — Revoke all sessions except current

**Frontend caller:** `ActiveSessionsCard.jsx` → `useSecurityStore.revokeOtherSessions({ sessionId })`

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{ "ok": true, "revokedCount": 2, "overview": { "...SecurityOverview..." } }
```

---

## 3.10 GET /security/activity-timeline — Get security activity timeline

> **NOTE:** This is the **canonical** security activity endpoint. `GET /auth/security-activity` (Section 1.18) returns the same data and should be implemented as an alias that delegates here. The `useSecurityStore` loads activity data bundled inside `GET /security/overview` (3.1). This standalone endpoint is for cases where only the timeline needs refreshing.

**Frontend caller:** `SecurityActivityTimeline.jsx` (via `overview.activity` from `useSecurityStore.loadOverview`)

**Request payload:** `none` (session identity from cookie)

**Response success (200 OK):**
```json
{
  "ok": true,
  "activity": [
    { "id": "ACT-5001", "type": "login", "label": "Signed in", "detail": "Chrome · Windows · Bhubaneswar, IN", "tone": "success", "at": "2026-12-04T14:10:00.000Z" },
    { "id": "ACT-5000", "type": "mfa_enabled", "label": "Two-step verification enabled", "detail": "Authenticator app · new recovery codes issued", "tone": "success", "at": "2026-12-04T14:05:00.000Z" }
  ]
}
```

**Activity types:** `login | login_failed | logout | mfa_failed | mfa_enabled | mfa_disabled | recovery_code | recovery_failed | recovery_regenerated | password | password_failed | password_reset | password_reset_requested | session_revoked | session_expired`

**Tone values:** `success | danger | warning | info | neutral`

---

## 3.11 POST /security/logout — Sign out from security settings page

> **NOTE:** This is a convenience wrapper. The canonical logout is `POST /auth/logout` (Section 1.10). Both invalidate the same session. The frontend's `SecuritySettingsPage.jsx` calls `useAuthStore.logout()` which routes to `POST /auth/logout`. Implement this as a delegate to the auth logout endpoint.

**Frontend caller:** `SecuritySettingsPage.jsx` (logout button) → `useAuthStore.logout()` (which calls `POST /auth/logout`)

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{ "ok": true }
```

---

## 3.12 POST /security/demo/simulate-expiry — Demo: simulate session expiry

> **Demo only** — gate behind `ENVIRONMENT=development`. Do not expose in production.

**Frontend caller:** `SecuritySettingsPage.jsx` (demo control) → `useSecurityStore.simulateSessionExpiry({ sessionId })`

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{ "ok": true }
```

---

## MFA Constants

| Constant | Value |
|----------|-------|
| `RECOVERY_CODE_COUNT` | 10 |
| `RECOVERY_CODE_FORMAT` | `AC-XXXXX-XXXXX` (5 uppercase alphanumeric segments) |
| `TOTP_ISSUER` | `AlgoControl` |
| `TOTP_ACCOUNT` | `owner@algocontrol.demo` |
| `TOTP_ALGORITHM` | SHA-1 (RFC 6238 default) |
| `TOTP_DIGITS` | 6 |
| `TOTP_PERIOD` | 30 seconds |

---

## Implementation Notes

- All write operations (`change-password`, `mfa/confirm-setup`, `mfa/disable`, `regenerate`) must refresh and return the full `SecurityOverview` so the UI stays consistent without a second request.
- Recovery codes are single-use. Mark each as `used: true` on consumption; never re-issue the same code.
- `revealRecoveryCodes` must be disabled in production — codes are shown only once at issuance time.
- Session revocation must immediately invalidate the target session's cookie/token server-side.
