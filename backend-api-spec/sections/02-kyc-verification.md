# Section 2 — KYC Verification

**Domain:** KYC (AUTH-001 §7/§8)  
**Contract source:** `src/modules/kyc/services/kycService.js`, `mockKycService.js`  
**Frontend state:** `src/modules/kyc/store/useKycStore.js`  
**Auth required:** Yes (owner session)  
**Base URL (suggested):** `/api/v1/kyc`

---

## 2.1 GET /kyc/profile — Get full KYC profile
**Frontend caller:** `KycOverviewPage.jsx`, `StatusPage.jsx`, `useKycStore.loadProfile()`

**Request payload:** `none` (or `{ defaultEmail?: string }`)

**Response success (200 OK):**
```json
{
  "ok": true,
  "profile": {
    "id": "KYC-DEMO-0001",
    "status": "NOT_STARTED",
    "personalDetails": {
      "fullName": "Arjun Mehta",
      "dateOfBirth": "1990-05-15",
      "email": "owner@algocontrol.demo",
      "mobile": "+91 98765 43210",
      "countryOfResidence": "IN",
      "nationality": "IN",
      "residentialAddress": "Flat 4B, Block A, Bhubaneswar, Odisha 751001",
      "savedAt": "2026-12-01T10:00:00.000Z"
    },
    "identityDetails": {
      "documentType": "PAN_CARD",
      "documentNumber": "ABCDE1234F",
      "documentId": "DOC-7301",
      "savedAt": "2026-12-01T10:15:00.000Z"
    },
    "addressDetails": {
      "line1": "Flat 4B, Block A",
      "line2": "Saheed Nagar",
      "city": "Bhubaneswar",
      "state": "Odisha",
      "postalCode": "751001",
      "country": "IN",
      "proofType": "UTILITY_BILL",
      "proofDocumentId": "DOC-7302",
      "savedAt": "2026-12-01T10:30:00.000Z"
    },
    "bankDetails": {
      "accountHolderName": "Arjun Mehta",
      "bankName": "HDFC Bank",
      "accountNumber": "1234567890",
      "ifsc": "HDFC0001234",
      "accountType": "SAVINGS",
      "proofDocumentId": "DOC-7303",
      "savedAt": "2026-12-01T10:45:00.000Z"
    },
    "documents": [
      {
        "id": "DOC-7301",
        "category": "identity",
        "documentType": "PAN_CARD",
        "documentTypeLabel": "PAN card (India)",
        "fileName": "pan_card.pdf",
        "fileSize": 245760,
        "mimeType": "application/pdf",
        "previewKind": "pdf",
        "uploadedAt": "2026-12-01T10:15:00.000Z",
        "status": "UPLOADED_SIMULATED"
      }
    ],
    "declarations": { "accepted": true, "termsAccepted": true, "acceptedAt": "2026-12-02T09:00:00.000Z" },
    "submission": { "reference": "KYC-20261204-A1B2", "submittedAt": "2026-12-04T09:15:00.000Z", "version": 1 },
    "review": null,
    "resubmissionCount": 0,
    "timeline": [
      { "id": "KYCT-0001", "at": "2026-11-02T09:15:00.000Z", "type": "ACCOUNT_CREATED", "label": "Account created", "detail": "Owner account provisioned by operator", "tone": "neutral" }
    ],
    "updatedAt": "2026-12-04T09:15:00.000Z"
  }
}
```

**Response failure (403 Forbidden):**
```json
{ "ok": false, "code": "LOCKED", "message": "Sections are locked while the application is submitted or under review." }
```

---

## 2.2 GET /kyc/status — Get lightweight KYC status
**Frontend caller:** `KycOverviewPage.jsx`, `StatusPage.jsx`, `KycStatusBadge.jsx` → `useKycStore.ensureLoaded()`

**Request payload:** `none`

**Response success (200 OK):**
```json
{ "ok": true, "status": "UNDER_REVIEW", "submission": { "reference": "KYC-20261204-A1B2", "submittedAt": "2026-12-04T09:15:00.000Z", "version": 1 }, "review": null, "completionPercent": 100 }
```
*`status` ∈ `NOT_STARTED | IN_PROGRESS | SUBMITTED | UNDER_REVIEW | ACTION_REQUIRED | APPROVED | REJECTED`*

---

## 2.3 GET /kyc/timeline — Get KYC audit timeline
**Frontend caller:** `StatusPage.jsx` (KycTimeline)

**Request payload:** `none`

**Response success (200 OK):**
```json
{
  "ok": true,
  "timeline": [
    { "id": "KYCT-0005", "at": "2026-12-04T09:15:00.000Z", "type": "SUBMITTED", "label": "Application submitted", "detail": "Reference KYC-20261204-A1B2", "tone": "info" },
    { "id": "KYCT-0004", "at": "2026-12-01T10:45:00.000Z", "type": "DOCUMENT_UPLOADED", "label": "Document uploaded (simulated)", "detail": "Bank statement · bank_statement.pdf", "tone": "info" },
    { "id": "KYCT-0003", "at": "2026-12-01T10:30:00.000Z", "type": "SECTION_SAVED", "label": "Section saved", "detail": "Address details saved", "tone": "info" },
    { "id": "KYCT-0002", "at": "2026-12-01T10:15:00.000Z", "type": "SECTION_SAVED", "label": "Section saved", "detail": "Identity details saved (PAN card (India))", "tone": "info" },
    { "id": "KYCT-0001", "at": "2026-11-02T09:15:00.000Z", "type": "ACCOUNT_CREATED", "label": "Account created", "detail": "Owner account provisioned by operator", "tone": "neutral" }
  ]
}
```
*`type` ∈ `ACCOUNT_CREATED | SECTION_SAVED | DOCUMENT_UPLOADED | DOCUMENT_REMOVED | SUBMITTED | RESUBMITTED | REVIEW_STARTED | ACTION_REQUIRED | APPROVED | REJECTED | RESET`*

---

## 2.4 POST /kyc/personal-details — Save personal details
**Frontend caller:** `PersonalDetailsPage.jsx` → `useKycStore.savePersonalDetails(data)`

**Request payload:**
```json
{
  "fullName": "Arjun Mehta",
  "dateOfBirth": "1990-05-15",
  "email": "owner@algocontrol.demo",
  "mobile": "+919876543210",
  "countryOfResidence": "IN",
  "nationality": "IN",
  "residentialAddress": "Flat 4B, Block A, Saheed Nagar, Bhubaneswar, Odisha 751001"
}
```

**Response success (200 OK):**
```json
{ "ok": true, "profile": { ...full profile... } }
```

**Response failure (400 Bad Request):**
```json
{ "ok": false, "code": "VALIDATION", "errors": { "fullName": "Full name is required.", "mobile": "Invalid mobile number for India." } }
```

**Response failure (403 Forbidden):**
```json
{ "ok": false, "code": "LOCKED", "message": "Sections are locked while the application is submitted or under review." }
```

---

## 2.5 POST /kyc/identity-details — Save identity details
**Frontend caller:** `IdentityPage.jsx` → `useKycStore.saveIdentityDetails(data)`

**Request payload:**
```json
{ "documentType": "PAN_CARD", "documentNumber": "ABCDE1234F" }
```
*`documentType` ∈ `PAN_CARD | PASSPORT | DRIVING_LICENCE | OTHER_ID`*

**Response success (200 OK):**
```json
{ "ok": true, "profile": { ... } }
```

**Response failure (400 Bad Request):**
```json
{ "ok": false, "code": "VALIDATION", "errors": { "document": "Upload the required document before continuing.", "documentNumber": "Invalid PAN format." } }
```

---

## 2.6 POST /kyc/address-details — Save address details
**Frontend caller:** `AddressPage.jsx` → `useKycStore.saveAddressDetails(data)`

**Request payload:**
```json
{
  "line1": "Flat 4B, Block A",
  "line2": "Saheed Nagar",
  "city": "Bhubaneswar",
  "state": "Odisha",
  "postalCode": "751001",
  "country": "IN",
  "proofType": "UTILITY_BILL"
}
```
*`proofType` ∈ `UTILITY_BILL | RENTAL_AGREEMENT | PROPERTY_TAX | BANK_STATEMENT`*

**Response success (200 OK):**
```json
{ "ok": true, "profile": { ... } }
```

---

## 2.7 POST /kyc/bank-details — Save bank details
**Frontend caller:** `BankDetailsPage.jsx` → `useKycStore.saveBankDetails(data)`

**Request payload:**
```json
{
  "accountHolderName": "Arjun Mehta",
  "bankName": "HDFC Bank",
  "accountNumber": "1234567890",
  "ifsc": "HDFC0001234",
  "accountType": "SAVINGS"
}
```
*`accountType` ∈ `SAVINGS | CURRENT`*

**Response success (200 OK):**
```json
{ "ok": true, "profile": { ... } }
```

---

## 2.8 POST /kyc/documents/upload — Upload document
**Frontend caller:** `DocumentUpload.jsx` → `useKycStore.uploadDocument(file, documentType, options)`

**Request payload (multipart/form-data):**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `file` | File | Yes | Accepted: `.pdf`, `.png`, `.jpg`, `.jpeg`; max 5 MB |
| `documentType` | string | Yes | Must match section's selected document/proof type |
| `category` | string | Optional | `identity` \| `address` \| `bank` (inferred from documentType if omitted) |
| `onProgress` | function | Optional | Client progress callback (steps 12/38/71/100) |

**Response success (200 OK):**
```json
{
  "ok": true,
  "document": {
    "id": "DOC-7304",
    "category": "identity",
    "documentType": "PAN_CARD",
    "documentTypeLabel": "PAN card (India)",
    "fileName": "pan_card.pdf",
    "fileSize": 245760,
    "mimeType": "application/pdf",
    "previewKind": "pdf",
    "uploadedAt": "2026-12-04T10:00:00.000Z",
    "status": "UPLOADED_SIMULATED",
    "synthetic": false
  },
  "profile": { ...full profile... }
}
```

**Response failure (400 Bad Request):**
```json
{ "ok": false, "code": "UNKNOWN_TYPE", "message": "Select a document type before uploading." }
```
```json
{ "ok": false, "code": "TYPE_MISMATCH", "message": "This section expects a Utility bill. Replace the document or change the selected type first." }
```

**Document rules:** accepted MIME `application/pdf`, `image/png`, `image/jpeg`; extensions `.pdf`, `.png`, `.jpg`, `.jpeg`; max 5 MB (5242880 bytes).

---

## 2.9 DELETE /kyc/documents/:documentId — Remove document
**Frontend caller:** `DocumentUpload.jsx` → `useKycStore.removeDocument(documentId)`

**Request payload:** `none` (documentId in URL)

**Response success (200 OK):**
```json
{ "ok": true, "profile": { ...full profile with document removed and section links cleared... } }
```

**Response failure (404 Not Found):**
```json
{ "ok": false, "code": "NOT_FOUND", "message": "Document not found." }
```

---

## 2.10 POST /kyc/submit — Submit KYC application
**Frontend caller:** `ReviewPage.jsx` → `useKycStore.submitKyc({ declarations })`

**Request payload:**
```json
{ "declarations": { "accepted": true, "termsAccepted": true } }
```

**Response success (200 OK):**
```json
{
  "ok": true,
  "profile": { ...status: "UNDER_REVIEW"... },
  "reference": "KYC-20261204-A1B2"
}
```

**Response failure (400 Bad Request):**
```json
{ "ok": false, "code": "INCOMPLETE", "message": "Complete all mandatory sections and accept the declarations before submitting.", "incompleteSections": ["identityDetails", "addressDetails"], "declarationsOk": false }
```

**Response failure (403 Forbidden):**
```json
{ "ok": false, "code": "LOCKED", "message": "Sections are locked while the application is submitted or under review." }
```

---

## 2.11 POST /kyc/demo/review-outcome — Demo: apply mock review outcome
**Frontend caller:** `MockReviewControls.jsx` (demo reviewer simulation — NOT production contract)

**Request payload:**
```json
{ "outcome": "APPROVED", "payload": {} }
```
*`outcome` ∈ `APPROVED | ACTION_REQUIRED | REJECTED`*

**Response success (200 OK):**
```json
{ "ok": true, "profile": { ...status: "APPROVED"... } }
```

**Response failure (400 Bad Request):**
```json
{ "ok": false, "code": "INVALID_TRANSITION", "message": "Submit the application before simulating a review outcome." }
```

---

## 2.12 POST /kyc/demo/reset — Demo: reset mock KYC
**Frontend caller:** `MockReviewControls.jsx` (demo only)

**Request payload:**
```json
{ "defaultEmail?: string } }
```

**Response success (200 OK):**
```json
{ "ok": true, "profile": { ...status: "NOT_STARTED"... } }
```

---

## KYC statuses & editability

| Status | Editable? | Description |
|--------|-----------|-------------|
| `NOT_STARTED` | Yes | Verification not started |
| `IN_PROGRESS` | Yes | Some sections pending |
| `SUBMITTED` | No | Queued for review |
| `UNDER_REVIEW` | No | Reviewer checking |
| `ACTION_REQUIRED` | Yes | Correction requested |
| `APPROVED` | No | Approved |
| `REJECTED` | Yes | Rejected — can resubmit |

**Editable statuses:** `NOT_STARTED`, `IN_PROGRESS`, `ACTION_REQUIRED`, `REJECTED`

**Document categories:** `identity` (PAN/PASSPORT/DRIVING_LICENCE/OTHER_ID), `address` (UTILITY_BILL/RENTAL_AGREEMENT/PROPERTY_TAX/BANK_STATEMENT), `bank` (CANCELLED_CHEQUE/PASSBOOK_PAGE/BANK_LETTER)

---

## Mock latency & notes
- All mock KYC methods simulate `latencyMs: 350` (configurable via `configureMockKyc`).
- Document bytes are never stored or transmitted in Phase 1 — metadata only.
- Declarations text is a legal placeholder pending review.
- One document per category — new upload replaces previous.
