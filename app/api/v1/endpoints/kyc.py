"""KYC endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.kyc import (
    SavePersonalDetailsRequest,
    SaveIdentityDetailsRequest,
    SaveAddressDetailsRequest,
    SaveBankDetailsRequest,
    SubmitKycRequest,
    DemoReviewOutcomeRequest,
    DemoResetKycRequest,
)
from app.services.kyc_service import KycService

router = APIRouter()


def get_kyc_service(db: Session = Depends(get_db)) -> KycService:
    return KycService(db)


# ---------------------------------------------------------------------------
# 2.1  GET /kyc/profile
# ---------------------------------------------------------------------------

@router.get("/profile", response_model=dict, tags=["kyc"])
def get_kyc_profile(
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Get full KYC profile."""
    return kyc_service.get_kyc_profile()


# ---------------------------------------------------------------------------
# 2.2  GET /kyc/status
# ---------------------------------------------------------------------------

@router.get("/status", response_model=dict, tags=["kyc"])
def get_kyc_status(
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Get lightweight KYC status."""
    return kyc_service.get_kyc_status()


# ---------------------------------------------------------------------------
# 2.3  GET /kyc/timeline
# ---------------------------------------------------------------------------

@router.get("/timeline", response_model=dict, tags=["kyc"])
def get_kyc_timeline(
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Get KYC audit timeline."""
    return kyc_service.get_kyc_timeline()


# ---------------------------------------------------------------------------
# 2.4  POST /kyc/personal-details
# ---------------------------------------------------------------------------

@router.post("/personal-details", response_model=dict, tags=["kyc"])
def save_personal_details(
    request: SavePersonalDetailsRequest,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Save personal details."""
    return kyc_service.save_personal_details(request.model_dump())


# ---------------------------------------------------------------------------
# 2.5  POST /kyc/identity-details
# ---------------------------------------------------------------------------

@router.post("/identity-details", response_model=dict, tags=["kyc"])
def save_identity_details(
    request: SaveIdentityDetailsRequest,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Save identity details."""
    return kyc_service.save_identity_details(request.model_dump())


# ---------------------------------------------------------------------------
# 2.6  POST /kyc/address-details
# ---------------------------------------------------------------------------

@router.post("/address-details", response_model=dict, tags=["kyc"])
def save_address_details(
    request: SaveAddressDetailsRequest,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Save address details."""
    return kyc_service.save_address_details(request.model_dump())


# ---------------------------------------------------------------------------
# 2.7  POST /kyc/bank-details
# ---------------------------------------------------------------------------

@router.post("/bank-details", response_model=dict, tags=["kyc"])
def save_bank_details(
    request: SaveBankDetailsRequest,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Save bank details."""
    return kyc_service.save_bank_details(request.model_dump())


# ---------------------------------------------------------------------------
# 2.8  POST /kyc/documents/upload  (multipart/form-data)
# ---------------------------------------------------------------------------

@router.post("/documents/upload", response_model=dict, tags=["kyc"])
async def upload_document(
    file: UploadFile = File(...),
    document_type: str = Form(...),
    category: Optional[str] = Form(None),
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Upload a KYC document (PDF / PNG / JPEG, max 5 MB)."""
    file_bytes = await file.read()
    return kyc_service.upload_document(
        file_bytes=file_bytes,
        filename=file.filename or "document",
        content_type=file.content_type or "",
        document_type=document_type,
        category=category,
    )


# ---------------------------------------------------------------------------
# 2.9  DELETE /kyc/documents/:documentId
# ---------------------------------------------------------------------------

@router.delete("/documents/{document_id}", response_model=dict, tags=["kyc"])
def remove_document(
    document_id: str,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Remove a document by ID."""
    return kyc_service.remove_document(document_id)


# ---------------------------------------------------------------------------
# 2.10  POST /kyc/submit
# ---------------------------------------------------------------------------

@router.post("/submit", response_model=dict, tags=["kyc"])
def submit_kyc(
    request: SubmitKycRequest,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Submit KYC application."""
    return kyc_service.submit_kyc(request.declarations.model_dump())


# ---------------------------------------------------------------------------
# 2.11  POST /kyc/demo/review-outcome
# ---------------------------------------------------------------------------

@router.post("/demo/review-outcome", response_model=dict, tags=["kyc"])
def apply_mock_review_outcome(
    request: DemoReviewOutcomeRequest,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Demo: apply a mock review outcome (APPROVED / ACTION_REQUIRED / REJECTED)."""
    return kyc_service.apply_mock_review_outcome(request.outcome, request.payload)


# ---------------------------------------------------------------------------
# 2.12  POST /kyc/demo/reset
# ---------------------------------------------------------------------------

@router.post("/demo/reset", response_model=dict, tags=["kyc"])
def reset_mock_kyc(
    request: DemoResetKycRequest,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Demo: reset KYC profile to NOT_STARTED."""
    return kyc_service.reset_mock_kyc(request.default_email)
