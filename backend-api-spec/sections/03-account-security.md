# Section 3 — Account Security

**Domain:** Account Security (AUTH-001 §10)  
**Contract source:** `src/modules/account-security/services/securityService.js`, `mockSecurityService.js`  
**Frontend state:** `src/modules/account-security/store/useSecurityStore.js`  
**Auth required:** Yes (sessionId on every call)  
**Base URL (suggested):** `/api/v1/security`

---

## 3.1 GET /security/overview — Get security overview
**Frontend caller:** `SecuritySettingsPage.jsx` → `useSecurityStore.loadOverview({ sessionId })`

**Request payload:** `none` (sessionId from cookie)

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
      { "id": "SES-9004", "deviceLabel": "Chrome · Windows", "browser": "Chrome", "os": "Windows", "deviceType": "desktop", "location": "Bhubaneswar, IN", "ip": "•••.•••.•••.•••", "issuedAt": "...", "lastActiveAt": "...", "isCurrent": true }
    ],
    "activity": [
      { "id": "ACT-5001", "type": "login", "label": "Signed in", "detail": "Chrome · Windows · Bhubaneswar, IN", "tone": "success", "at": "2026-12-04T14:10:00.000Z" }
    ]
  }
}
```

---

## 3.2 POST /security/change-password — Change password
**Frontend caller:** `ChangePasswordCard.jsx` → `useSecurityStore.changePassword({ sessionId, currentPassword, newPassword })`

**Request payload:**
```json
{ "sessionId": "SES-9004", "currentPassword": "AlgoControl#2026", "newPassword": "NewPass#2026" }
```

**Response success (200 OK):**
```json
{ "ok": true, "overview": { ...SecurityOverview... } }
```

**Response failure (401/400):**
```json
{ "ok": false, "code": "SESSION_NOT_FOUND" | "INVALID_CURRENT_PASSWORD" | "WEAK_PASSWORD", "message": "Current password is incorrect." }
```

---

## 3.3 POST /security/mfa/begin-setup — Begin MFA setup
**Frontend caller:** `MfaCard.jsx` → `useSecurityStore.beginMfaSetup({ sessionId })`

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
    "demoCode": "482913",
    "issuedAt": "2026-12-04T14:18:24.000Z"
  }
}
```

---

## 3.4 POST /security/mfa/confirm-setup — Confirm MFA setup
**Frontend caller:** `MfaCard.jsx` → `useSecurityStore.confirmMfaSetup({ sessionId, code })`

**Request payload:**
```json
{ "sessionId": "SES-9004", "code": "482913" }
```

**Response success (200 OK):**
```json
{
  "ok": true,
  "recoveryCodes": [{ "code": "AC-2F7KQ-9MX4D", "used": false }, { "code": "AC-7QH3P-K2LVN", "used": false }],
  "overview": { ...SecurityOverview... }
}
```

**Response failure (400 Bad Request):**
```json
{ "ok": false, "code": "INVALID_CODE", "message": "That code does not match the demo authenticator. Enter the demo code shown above." }
```

---

## 3.5 POST /security/mfa/disable — Disable MFA
**Frontend caller:** `MfaCard.jsx` → `useSecurityStore.disableMfa({ sessionId })`

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{ "ok": true, "overview": { ...SecurityOverview... } }
```

---

## 3.6 POST /security/recovery-codes/regenerate — Regenerate recovery codes
**Frontend caller:** `MfaCard.jsx` → `useSecurityStore.regenerateRecoveryCodes({ sessionId })`

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{
  "ok": true,
  "recoveryCodes": [{ "code": "AC-1HZT6-Y7AER", "used": false }, ...10 codes...],
  "overview": { ...SecurityOverview... }
}
```

---

## 3.7 GET /security/recovery-codes/reveal — Reveal recovery codes (demo only)
**Frontend caller:** `MfaCard.jsx` → `useSecurityStore.revealRecoveryCodes({ sessionId })`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "recoveryCodes": ["AC-2F7KQ-9MX4D", "AC-7QH3P-K2LVN", ...] }
```

---

## 3.8 DELETE /security/sessions/:targetSessionId — Revoke session
**Frontend caller:** `ActiveSessionsCard.jsx` → `useSecurityStore.revokeSession({ sessionId, targetSessionId })`

**Request payload:** `none` (sessionId, targetSessionId in URL)

**Response success (200 OK):**
```json
{ "ok": true, "revokedCurrent": false, "revokedCount": 1, "overview": { ...SecurityOverview... } }
```

**Response failure (404):**
```json
{ "ok": false, "code": "SESSION_NOT_FOUND", "message": "Session not found." }
```

---

## 3.9 DELETE /security/sessions/others — Revoke all other sessions
**Frontend caller:** `ActiveSessionsCard.jsx` → `useSecurityStore.revokeOtherSessions({ sessionId })`

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{ "ok": true, "revokedCount": 2, "overview": { ...SecurityOverview... } }
```

---

## 3.10 GET /security/activity-timeline — Get activity timeline
**Frontend caller:** `SecurityActivityTimeline.jsx`

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "ok": true,
  "activity": [
    { "id": "ACT-5001", "type": "login", "label": "Signed in", "detail": "Chrome · Windows · Bhubaneswar, IN", "tone": "success", "at": "2026-12-04T14:10:00.000Z" },
    { "id": "ACT-5000", "type": "mfa_enabled", "label": "Two-step verification enabled", "detail": "Authenticator app (simulated) · new recovery codes issued", "tone": "success", "at": "2026-12-04T14:05:00.000Z" }
  ]
}
```

---

## 3.11 POST /security/demo/simulate-expiry — Demo: simulate session expiry
**Frontend caller:** `SecuritySettingsPage.jsx` (demo control)

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{ "ok": true }
```

---

## 3.12 POST /security/logout — Logout from security settings
**Frontend caller:** `SecuritySettingsPage.jsx` → `securityService.logout({ sessionId })`

**Request payload:**
```json
{ "sessionId": "SES-9004" }
```

**Response success (200 OK):**
```json
{ "ok": true }
```

---

## MFA constants (demo)
| Constant | Value |
|----------|-------|
| `DEMO_MFA_SECRET` | `JBSWY3DPEHPK3PXPDEMO` |
| `DEMO_MFA_CODE` | `482913` |
| `DEMO_MFA_ISSUER` | `AlgoControl` |
| `DEMO_MFA_ACCOUNT` | `owner@algocontrol.demo` |
| `RECOVERY_CODE_COUNT` | 10 |

**Activity types:** `login | login_failed | logout | mfa_failed | mfa_enabled | mfa_disabled | recovery_code | recovery_failed | recovery_regenerated | password | password_failed | password_reset | password_reset_requested | session_revoked | session_expired`  
**Tone values:** `success | danger | warning | info | neutral`

---

## Mock latency & notes
- All mock security methods simulate `latencyMs: 400` (configurable via `configureMockSecurity`).
- `revealRecoveryCodes` uses shorter latency (250 ms) as demo convenience.
- MFA codes are a fixed demo value in Phase 1 — backend must implement real TOTP/HOTP verification.
- A real backend never re-shows recovery codes (`revealRecoveryCodes` is demo-only).
