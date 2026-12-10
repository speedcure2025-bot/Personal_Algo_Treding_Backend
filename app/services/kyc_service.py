"""KYC service - business logic for KYC endpoints."""

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.kyc_profile import KycProfile


class KycService:
    def __init__(self, db: Session):
        self.db = db

    def get_kyc_profile(self, default_email: Optional[str] = None):
        """Get full KYC profile."""
        profile = self.db.query(KycProfile).first()
        if not profile:
            profile = KycProfile(
                id="KYC-DEMO-0001",
                status="NOT_STARTED",
                personal_details={},
                identity_details=None,
                address_details=None,
                bank_details=None,
                documents=[],
                declarations={"accepted": False, "terms_accepted": False, "acceptedAt": None},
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
        return {"ok": True, "profile": profile}

    def get_kyc_status(self):
        """Get lightweight KYC status."""
        profile = self.db.query(KycProfile).first()
        if not profile:
            return {"ok": True, "status": "NOT_STARTED", "submission": None, "review": None, "completion_percent": 0}
        return {
            "ok": True,
            "status": profile.status,
            "submission": profile.submission,
            "review": profile.review,
            "completion_percent": self._compute_completion(profile),
        }

    def get_kyc_timeline(self):
        """Get KYC timeline."""
        profile = self.db.query(KycProfile).first()
        if not profile:
            return {"ok": True, "timeline": []}
        return {"ok": True, "timeline": profile.timeline or []}

    def save_personal_details(self, data: dict):
        """Save personal details."""
        profile = self.db.query(KycProfile).first()
        if not profile or profile.status not in ("NOT_STARTED", "IN_PROGRESS", "ACTION_REQUIRED", "REJECTED"):
            return {"ok": False, "code": "LOCKED", "message": "Sections are locked while the application is submitted or under review."}

        profile.personal_details = {
            **data,
            "saved_at": datetime.now(timezone.utc).isoformat(),
        }
        if profile.status == "NOT_STARTED":
            profile.status = "IN_PROGRESS"
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_timeline(profile, "SECTION_SAVED", "Personal details saved")
        return {"ok": True, "profile": profile}

    def save_identity_details(self, data: dict):
        """Save identity details."""
        profile = self.db.query(KycProfile).first()
        if not profile or profile.status not in ("NOT_STARTED", "IN_PROGRESS", "ACTION_REQUIRED", "REJECTED"):
            return {"ok": False, "code": "LOCKED", "message": "Sections are locked while the application is submitted or under review."}

        profile.identity_details = {
            **data,
            "saved_at": datetime.now(timezone.utc).isoformat(),
        }
        if profile.status == "NOT_STARTED":
            profile.status = "IN_PROGRESS"
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_timeline(profile, "SECTION_SAVED", f'Identity details saved ({data.get("document_type", "")})')
        return {"ok": True, "profile": profile}

    def save_address_details(self, data: dict):
        """Save address details."""
        profile = self.db.query(KycProfile).first()
        if not profile or profile.status not in ("NOT_STARTED", "IN_PROGRESS", "ACTION_REQUIRED", "REJECTED"):
            return {"ok": False, "code": "LOCKED", "message": "Sections are locked while the application is submitted or under review."}

        profile.address_details = {
            **data,
            "saved_at": datetime.now(timezone.utc).isoformat(),
        }
        if profile.status == "NOT_STARTED":
            profile.status = "IN_PROGRESS"
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_timeline(profile, "SECTION_SAVED", "Address details saved")
        return {"ok": True, "profile": profile}

    def save_bank_details(self, data: dict):
        """Save bank details."""
        profile = self.db.query(KycProfile).first()
        if not profile or profile.status not in ("NOT_STARTED", "IN_PROGRESS", "ACTION_REQUIRED", "REJECTED"):
            return {"ok": False, "code": "LOCKED", "message": "Sections are locked while the application is submitted or under review."}

        profile.bank_details = {
            **data,
            "saved_at": datetime.now(timezone.utc).isoformat(),
        }
        if profile.status == "NOT_STARTED":
            profile.status = "IN_PROGRESS"
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_timeline(profile, "SECTION_SAVED", f'Bank details saved ({data.get("account_type", "")})')
        return {"ok": True, "profile": profile}

    def upload_document(self, file_info: dict, document_type: str, category: Optional[str] = None):
        """Upload document metadata."""
        profile = self.db.query(KycProfile).first()
        if not profile:
            return {"ok": False, "code": "UNKNOWN_TYPE", "message": "Select a document type before uploading."}

        document = {
            "id": f"DOC-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "category": category or "identity",
            "document_type": document_type,
            "document_type_label": document_type,
            "file_name": file_info.get("filename", "document"),
            "file_size": file_info.get("size", 0),
            "mime_type": file_info.get("content_type", "application/octet-stream"),
            "preview_kind": "pdf",
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
            "status": "UPLOADED_SIMULATED",
        }

        # Replace existing document in same category
        docs = profile.documents or []
        docs = [d for d in docs if d.get("category") != document.get("category")]
        docs.append(document)
        profile.documents = docs
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_timeline(profile, "DOCUMENT_UPLOADED", f'{document_type} · {document["file_name"]}')
        return {"ok": True, "document": document, "profile": profile}

    def remove_document(self, document_id: str):
        """Remove a document."""
        profile = self.db.query(KycProfile).first()
        if not profile:
            return {"ok": False, "code": "NOT_FOUND", "message": "Document not found."}

        docs = profile.documents or []
        target = next((d for d in docs if d.get("id") == document_id), None)
        if not target:
            return {"ok": False, "code": "NOT_FOUND", "message": "Document not found."}

        docs = [d for d in docs if d.get("id") != document_id]
        profile.documents = docs
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_timeline(profile, "DOCUMENT_REMOVED", f'{target.get("document_type_label", "Document")} · {target.get("fileName", "file")}')
        return {"ok": True, "profile": profile}

    def submit_kyc(self, declarations: dict):
        """Submit KYC application."""
        profile = self.db.query(KycProfile).first()
        if not profile or profile.status not in ("NOT_STARTED", "IN_PROGRESS", "ACTION_REQUIRED", "REJECTED"):
            return {"ok": False, "code": "LOCKED", "message": "Sections are locked while the application is submitted or under review."}

        declarations_accepted = bool(declarations.get("accepted") and declarations.get("terms_accepted"))

        # Check completeness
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
                "incomplete_sections": incomplete,
                "declarations_ok": declarations_accepted,
            }

        is_resubmission = profile.resubmission_count > 0 or profile.status in ("ACTION_REQUIRED", "REJECTED")
        reference = f"KYC-{datetime.now().strftime('%Y%m%d')}-{datetime.now().strftime('%H%M%S')}"

        profile.declarations = {**declarations, "accepted_at": datetime.now(timezone.utc).isoformat()}
        profile.status = "UNDER_REVIEW"
        profile.review = None
        profile.resubmission_count = (profile.resubmission_count + 1) if is_resubmission else profile.resubmission_count
        profile.submission = {
            "reference": reference,
            "submitted_at": datetime.now(timezone.utc).isoformat(),
            "version": (profile.submission.get("version", 0) if profile.submission else 0) + 1,
        }
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_timeline(profile, "SUBMITTED", f"Reference {reference}")
        return {"ok": True, "profile": profile, "reference": reference}

    def apply_mock_review_outcome(self, outcome: str, payload: Optional[dict] = None):
        """Demo: apply mock review outcome."""
        profile = self.db.query(KycProfile).first()
        if not profile:
            return {"ok": False, "code": "INVALID_TRANSITION", "message": "Submit the application before simulating a review outcome."}

        allowed = ["SUBMITTED", "UNDER_REVIEW", "ACTION_REQUIRED", "REJECTED", "APPROVED"]
        if profile.status not in allowed:
            return {"ok": False, "code": "INVALID_TRANSITION", "message": "Submit the application before simulating a review outcome."}

        profile.status = outcome
        profile.review = {"outcome": outcome, "payload": payload or {}, "reviewed_at": datetime.now(timezone.utc).isoformat()}
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_timeline(profile, outcome, f"Review outcome: {outcome}")
        return {"ok": True, "profile": profile}

    def reset_mock_kyc(self, default_email: Optional[str] = None):
        """Demo: reset mock KYC."""
        profile = self.db.query(KycProfile).first()
        if profile:
            self.db.delete(profile)
            self.db.commit()

        profile = KycProfile(
            id="KYC-DEMO-0001",
            status="NOT_STARTED",
            personal_details={},
            identity_details=None,
            address_details=None,
            bank_details=None,
            documents=[],
            declarations={"accepted": False, "terms_accepted": False, "acceptedAt": None},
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
        return {"ok": True, "profile": profile}

    def _compute_completion(self, profile: KycProfile) -> int:
        """Compute KYC completion percentage."""
        sections = [
            bool(profile.personal_details),
            bool(profile.identity_details),
            bool(profile.address_details),
            bool(profile.bank_details),
            bool(profile.declarations and profile.declarations.get("accepted")),
        ]
        return int(sum(sections) / len(sections) * 100)

    def _push_timeline(self, profile: KycProfile, type_: str, detail: str):
        """Push a timeline event."""
        timeline = profile.timeline or []
        timeline.append({
            "id": f"KYCT-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "at": datetime.now(timezone.utc).isoformat(),
            "type": type_,
            "label": type_.replace("_", " ").title(),
            "detail": detail,
            "tone": "info",
        })
        profile.timeline = timeline
