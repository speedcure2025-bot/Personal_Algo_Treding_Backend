"""KYC service — business logic for KYC endpoints."""

import os
import secrets
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.kyc_profile import KycProfile

# Allowed MIME types and extensions for document upload
_ALLOWED_MIME = {"application/pdf", "image/png", "image/jpeg"}
_ALLOWED_EXT = {".pdf", ".png", ".jpg", ".jpeg"}
_MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB

_EDITABLE_STATUSES = {"NOT_STARTED", "IN_PROGRESS", "ACTION_REQUIRED", "REJECTED"}


def _profile_to_dict(profile: KycProfile) -> dict:
    """Serialise ORM profile to the camelCase dict the frontend expects."""

    def _sub(d: Optional[dict]) -> Optional[dict]:
        return d if d else None

    return {
        "id": profile.id,
        "status": profile.status,
        "personalDetails": _snake_to_camel_dict(profile.personal_details),
        "identityDetails": _snake_to_camel_dict(profile.identity_details),
        "addressDetails": _snake_to_camel_dict(profile.address_details),
        "bankDetails": _snake_to_camel_dict(profile.bank_details),
        "documents": [_snake_to_camel_dict(d) for d in (profile.documents or [])],
        "declarations": _snake_to_camel_dict(profile.declarations),
        "submission": _snake_to_camel_dict(profile.submission),
        "review": profile.review,
        "resubmissionCount": profile.resubmission_count,
        "timeline": profile.timeline or [],
        "updatedAt": profile.updated_at.isoformat() if profile.updated_at else None,
    }


def _snake_to_camel(key: str) -> str:
    parts = key.split("_")
    return parts[0] + "".join(p.capitalize() for p in parts[1:])


def _snake_to_camel_dict(d: Optional[dict]) -> Optional[dict]:
    if d is None:
        return None
    return {_snake_to_camel(k): v for k, v in d.items()}


def _next_timeline_id(profile: KycProfile) -> str:
    existing = profile.timeline or []
    return f"KYCT-{str(len(existing) + 1).zfill(4)}"


class KycService:
    def __init__(self, db: Session):
        self.db = db

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _get_or_create_profile(self) -> KycProfile:
        profile = self.db.query(KycProfile).first()
        if not profile:
            profile = KycProfile(
                id="KYC-DEMO-0001",
                status="NOT_STARTED",
                personal_details=None,
                identity_details=None,
                address_details=None,
                bank_details=None,
                documents=[],
                declarations={"accepted": False, "termsAccepted": False, "acceptedAt": None},
                submission=None,
                review=None,
                resubmission_count=0,
                timeline=[
                    {
                        "id": "KYCT-0001",
                        "at": "2026-11-02T09:15:00.000Z",
                        "type": "ACCOUNT_CREATED",
                        "label": "Account created",
                        "detail": "Owner account provisioned by operator",
                        "tone": "neutral",
                    }
                ],
                updated_at=datetime.now(timezone.utc),
            )
            self.db.add(profile)
            self.db.commit()
            self.db.refresh(profile)
        return profile

    def _push_timeline(self, profile: KycProfile, type_: str, label: str, detail: str = ""):
        timeline = list(profile.timeline or [])
        timeline.append({
            "id": _next_timeline_id(profile),
            "at": datetime.now(timezone.utc).isoformat(),
            "type": type_,
            "label": label,
            "detail": detail,
            "tone": "info",
        })
        profile.timeline = timeline
        self.db.commit()

    def _compute_completion(self, profile: KycProfile) -> int:
        sections = [
            bool(profile.personal_details),
            bool(profile.identity_details),
            bool(profile.address_details),
            bool(profile.bank_details),
            bool(profile.declarations and profile.declarations.get("accepted")),
        ]
        return int(sum(sections) / len(sections) * 100)

    # ------------------------------------------------------------------
    # 2.1  GET /kyc/profile
    # ------------------------------------------------------------------

    def get_kyc_profile(self):
        profile = self._get_or_create_profile()
        return {"ok": True, "profile": _profile_to_dict(profile)}

    # ------------------------------------------------------------------
    # 2.2  GET /kyc/status
    # ------------------------------------------------------------------

    def get_kyc_status(self):
        profile = self._get_or_create_profile()
        return {
            "ok": True,
            "status": profile.status,
            "submission": _snake_to_camel_dict(profile.submission),
            "review": profile.review,
            "completionPercent": self._compute_completion(profile),
        }

    # ------------------------------------------------------------------
    # 2.3  GET /kyc/timeline
    # ------------------------------------------------------------------

    def get_kyc_timeline(self):
        profile = self._get_or_create_profile()
        return {"ok": True, "timeline": profile.timeline or []}

    # ------------------------------------------------------------------
    # 2.4  POST /kyc/personal-details
    # ------------------------------------------------------------------

    def save_personal_details(self, data: dict):
        profile = self._get_or_create_profile()
        if profile.status not in _EDITABLE_STATUSES:
            return {"ok": False, "code": "LOCKED", "message": "Sections are locked while the application is submitted or under review."}

        profile.personal_details = {
            "full_name": data.get("full_name"),
            "date_of_birth": data.get("date_of_birth"),
            "email": data.get("email"),
            "mobile": data.get("mobile"),
            "country_of_residence": data.get("country_of_residence", "IN"),
            "nationality": data.get("nationality", "IN"),
            "residential_address": data.get("residential_address"),
            "saved_at": datetime.now(timezone.utc).isoformat(),
        }
        if profile.status == "NOT_STARTED":
            profile.status = "IN_PROGRESS"
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_timeline(profile, "SECTION_SAVED", "Section saved", "Personal details saved")
        return {"ok": True, "profile": _profile_to_dict(profile)}

    # ------------------------------------------------------------------
    # 2.5  POST /kyc/identity-details
    # ------------------------------------------------------------------

    def save_identity_details(self, data: dict):
        profile = self._get_or_create_profile()
        if profile.status not in _EDITABLE_STATUSES:
            return {"ok": False, "code": "LOCKED", "message": "Sections are locked while the application is submitted or under review."}

        doc_type = data.get("document_type", "")
        profile.identity_details = {
            "document_type": doc_type,
            "document_number": data.get("document_number"),
            "saved_at": datetime.now(timezone.utc).isoformat(),
        }
        if profile.status == "NOT_STARTED":
            profile.status = "IN_PROGRESS"
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_timeline(profile, "SECTION_SAVED", "Section saved", f"Identity details saved ({doc_type})")
        return {"ok": True, "profile": _profile_to_dict(profile)}

    # ------------------------------------------------------------------
    # 2.6  POST /kyc/address-details
    # ------------------------------------------------------------------

    def save_address_details(self, data: dict):
        profile = self._get_or_create_profile()
        if profile.status not in _EDITABLE_STATUSES:
            return {"ok": False, "code": "LOCKED", "message": "Sections are locked while the application is submitted or under review."}

        profile.address_details = {
            "line1": data.get("line1"),
            "line2": data.get("line2", ""),
            "city": data.get("city"),
            "state": data.get("state"),
            "postal_code": data.get("postal_code"),
            "country": data.get("country", "IN"),
            "proof_type": data.get("proof_type"),
            "saved_at": datetime.now(timezone.utc).isoformat(),
        }
        if profile.status == "NOT_STARTED":
            profile.status = "IN_PROGRESS"
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_timeline(profile, "SECTION_SAVED", "Section saved", "Address details saved")
        return {"ok": True, "profile": _profile_to_dict(profile)}

    # ------------------------------------------------------------------
    # 2.7  POST /kyc/bank-details
    # ------------------------------------------------------------------

    def save_bank_details(self, data: dict):
        profile = self._get_or_create_profile()
        if profile.status not in _EDITABLE_STATUSES:
            return {"ok": False, "code": "LOCKED", "message": "Sections are locked while the application is submitted or under review."}

        profile.bank_details = {
            "account_holder_name": data.get("account_holder_name"),
            "bank_name": data.get("bank_name"),
            "account_number": data.get("account_number"),
            "ifsc": data.get("ifsc"),
            "account_type": data.get("account_type"),
            "saved_at": datetime.now(timezone.utc).isoformat(),
        }
        if profile.status == "NOT_STARTED":
            profile.status = "IN_PROGRESS"
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_timeline(profile, "SECTION_SAVED", "Section saved", f'Bank details saved ({data.get("account_type", "")})')
        return {"ok": True, "profile": _profile_to_dict(profile)}

    # ------------------------------------------------------------------
    # 2.8  POST /kyc/documents/upload
    # ------------------------------------------------------------------

    def upload_document(self, file_bytes: bytes, filename: str, content_type: str, document_type: str, category: Optional[str] = None):
        if not document_type:
            return {"ok": False, "code": "UNKNOWN_TYPE", "message": "Select a document type before uploading."}

        # Validate MIME type
        if content_type not in _ALLOWED_MIME:
            return {"ok": False, "code": "INVALID_TYPE", "message": "Only PDF, PNG, and JPEG files are accepted."}

        # Validate extension
        ext = os.path.splitext(filename)[1].lower()
        if ext not in _ALLOWED_EXT:
            return {"ok": False, "code": "INVALID_TYPE", "message": "Only .pdf, .png, .jpg, .jpeg files are accepted."}

        # Validate size
        file_size = len(file_bytes)
        if file_size > _MAX_FILE_SIZE:
            return {"ok": False, "code": "FILE_TOO_LARGE", "message": "File exceeds the 5 MB limit."}

        profile = self._get_or_create_profile()

        # Infer category from document type if not provided
        if not category:
            identity_types = {"PAN_CARD", "PASSPORT", "DRIVING_LICENCE", "OTHER_ID"}
            address_types = {"UTILITY_BILL", "RENTAL_AGREEMENT", "PROPERTY_TAX", "BANK_STATEMENT"}
            bank_types = {"CANCELLED_CHEQUE", "PASSBOOK_PAGE", "BANK_LETTER"}
            if document_type in identity_types:
                category = "identity"
            elif document_type in address_types:
                category = "address"
            elif document_type in bank_types:
                category = "bank"
            else:
                category = "identity"

        preview_kind = "pdf" if content_type == "application/pdf" else "image"

        document = {
            "id": f"DOC-{secrets.token_hex(6).upper()}",
            "category": category,
            "document_type": document_type,
            "document_type_label": document_type.replace("_", " ").title(),
            "file_name": filename,
            "file_size": file_size,
            "mime_type": content_type,
            "preview_kind": preview_kind,
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
            "status": "UPLOADED_SIMULATED",
            "synthetic": False,
        }

        # One document per category — replace existing
        docs = [d for d in (profile.documents or []) if d.get("category") != category]
        docs.append(document)
        profile.documents = docs
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_timeline(profile, "DOCUMENT_UPLOADED", "Document uploaded (simulated)", f"{document_type} · {filename}")
        return {"ok": True, "document": _snake_to_camel_dict(document), "profile": _profile_to_dict(profile)}

    # ------------------------------------------------------------------
    # 2.9  DELETE /kyc/documents/:documentId
    # ------------------------------------------------------------------

    def remove_document(self, document_id: str):
        profile = self._get_or_create_profile()
        docs = profile.documents or []
        target = next((d for d in docs if d.get("id") == document_id), None)
        if not target:
            return {"ok": False, "code": "NOT_FOUND", "message": "Document not found."}

        profile.documents = [d for d in docs if d.get("id") != document_id]
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_timeline(
            profile,
            "DOCUMENT_REMOVED",
            "Document removed",
            f'{target.get("document_type_label", "Document")} · {target.get("file_name", "file")}',
        )
        return {"ok": True, "profile": _profile_to_dict(profile)}

    # ------------------------------------------------------------------
    # 2.10  POST /kyc/submit
    # ------------------------------------------------------------------

    def submit_kyc(self, declarations: dict):
        profile = self._get_or_create_profile()
        if profile.status not in _EDITABLE_STATUSES:
            return {"ok": False, "code": "LOCKED", "message": "Sections are locked while the application is submitted or under review."}

        declarations_accepted = bool(declarations.get("accepted") and declarations.get("terms_accepted"))

        incomplete = []
        if not profile.personal_details:
            incomplete.append("personalDetails")
        if not profile.identity_details:
            incomplete.append("identityDetails")
        if not profile.address_details:
            incomplete.append("addressDetails")
        if not profile.bank_details:
            incomplete.append("bankDetails")

        if incomplete or not declarations_accepted:
            return {
                "ok": False,
                "code": "INCOMPLETE",
                "message": "Complete all mandatory sections and accept the declarations before submitting.",
                "incompleteSections": incomplete,
                "declarationsOk": declarations_accepted,
            }

        is_resubmission = profile.resubmission_count > 0 or profile.status in ("ACTION_REQUIRED", "REJECTED")
        reference = f"KYC-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"

        profile.declarations = {
            "accepted": declarations.get("accepted"),
            "terms_accepted": declarations.get("terms_accepted"),
            "accepted_at": datetime.now(timezone.utc).isoformat(),
        }
        profile.status = "UNDER_REVIEW"
        profile.review = None
        if is_resubmission:
            profile.resubmission_count = profile.resubmission_count + 1
        prev_version = (profile.submission.get("version", 0) if profile.submission else 0)
        profile.submission = {
            "reference": reference,
            "submitted_at": datetime.now(timezone.utc).isoformat(),
            "version": prev_version + 1,
        }
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        event_type = "RESUBMITTED" if is_resubmission else "SUBMITTED"
        self._push_timeline(profile, event_type, "Application submitted", f"Reference {reference}")
        return {"ok": True, "profile": _profile_to_dict(profile), "reference": reference}

    # ------------------------------------------------------------------
    # 2.11  POST /kyc/demo/review-outcome
    # ------------------------------------------------------------------

    def apply_mock_review_outcome(self, outcome: str, payload: Optional[dict] = None):
        profile = self._get_or_create_profile()
        allowed_transition_from = {"SUBMITTED", "UNDER_REVIEW"}
        if profile.status not in allowed_transition_from:
            return {"ok": False, "code": "INVALID_TRANSITION", "message": "Submit the application before simulating a review outcome."}

        allowed_outcomes = {"APPROVED", "ACTION_REQUIRED", "REJECTED"}
        if outcome not in allowed_outcomes:
            return {"ok": False, "code": "INVALID_OUTCOME", "message": f"outcome must be one of: {', '.join(allowed_outcomes)}."}

        profile.status = outcome
        profile.review = {"outcome": outcome, "payload": payload or {}, "reviewedAt": datetime.now(timezone.utc).isoformat()}
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_timeline(profile, outcome, f"Review outcome: {outcome}", "")
        return {"ok": True, "profile": _profile_to_dict(profile)}

    # ------------------------------------------------------------------
    # 2.12  POST /kyc/demo/reset
    # ------------------------------------------------------------------

    def reset_mock_kyc(self, default_email: Optional[str] = None):
        profile = self.db.query(KycProfile).first()
        if profile:
            self.db.delete(profile)
            self.db.commit()

        profile = KycProfile(
            id="KYC-DEMO-0001",
            status="NOT_STARTED",
            personal_details=None,
            identity_details=None,
            address_details=None,
            bank_details=None,
            documents=[],
            declarations={"accepted": False, "termsAccepted": False, "acceptedAt": None},
            submission=None,
            review=None,
            resubmission_count=0,
            timeline=[
                {
                    "id": "KYCT-0001",
                    "at": "2026-11-02T09:15:00.000Z",
                    "type": "ACCOUNT_CREATED",
                    "label": "Account created",
                    "detail": "Owner account provisioned by operator",
                    "tone": "neutral",
                }
            ],
            updated_at=datetime.now(timezone.utc),
        )
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(profile)
        return {"ok": True, "profile": _profile_to_dict(profile)}
