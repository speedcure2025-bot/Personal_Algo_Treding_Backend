"""KYC endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.kyc import (
    KycProfile,
    KycStatus,
    KycTimelineEvent,
    SavePersonalDetailsRequest,
    SaveIdentityDetailsRequest,
    SaveAddressDetailsRequest,
    SaveBankDetailsRequest,
    UploadDocumentRequest,
    SubmitKycRequest,
    SubmitKycResponse,
    DemoReviewOutcomeRequest,
    DemoResetKycRequest,
    ErrorResponse,
)
from app.services.kyc_service import KycService

router = APIRouter()


def get_kyc_service(db: Session = Depends(get_db)) -> KycService:
    return KycService(db)


@router.get("/profile", response_model=dict, tags=["kyc"])
def get_kyc_profile(kyc_service: KycService = Depends(get_kyc_service), current_user=Depends(get_current_user)):
    """Get full KYC profile."""
    return kyc_service.get_kyc_profile()


@router.get("/status", response_model=dict, tags=["kyc"])
def get_kyc_status(kyc_service: KycService = Depends(get_kyc_service), current_user=Depends(get_current_user)):
    """Get KYC status."""
    return kyc_service.get_kyc_status()


@router.get("/timeline", response_model=dict, tags=["kyc"])
def get_kyc_timeline(kyc_service: KycService = Depends(get_kyc_service), current_user=Depends(get_current_user)):
    """Get KYC timeline."""
    return kyc_service.get_kyc_timeline()


@router.post("/personal-details", response_model=dict, tags=["kyc"])
def save_personal_details(
    request: SavePersonalDetailsRequest,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Save personal details."""
    return kyc_service.save_personal_details(request.model_dump())


@router.post("/identity-details", response_model=dict, tags=["kyc"])
def save_identity_details(
    request: SaveIdentityDetailsRequest,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Save identity details."""
    return kyc_service.save_identity_details(request.model_dump())


@router.post("/address-details", response_model=dict, tags=["kyc"])
def save_address_details(
    request: SaveAddressDetailsRequest,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Save address details."""
    return kyc_service.save_address_details(request.model_dump())


@router.post("/bank-details", response_model=dict, tags=["kyc"])
def save_bank_details(
    request: SaveBankDetailsRequest,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Save bank details."""
    return kyc_service.save_bank_details(request.model_dump())


@router.post("/documents/upload", response_model=dict, tags=["kyc"])
def upload_document(
    file: UploadFile = File(...),
    document_type: str = Form(...),
    category: Optional[str] = Form(None),
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Upload document."""
    file_info = {"filename": file.filename, "size": 0, "content_type": file.content_type}
    return kyc_service.upload_document(file_info, document_type, category)


@router.delete("/documents/{document_id}", response_model=dict, tags=["kyc"])
def remove_document(
    document_id: str,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Remove document."""
    return kyc_service.remove_document(document_id)


@router.post("/submit", response_model=dict, tags=["kyc"])
def submit_kyc(
    request: SubmitKycRequest,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Submit KYC application."""
    return kyc_service.submit_kyc(request.declarations.model_dump())


@router.post("/demo/review-outcome", response_model=dict, tags=["kyc"])
def apply_mock_review_outcome(
    request: DemoReviewOutcomeRequest,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Demo: apply mock review outcome."""
    return kyc_service.apply_mock_review_outcome(request.outcome, request.payload)


@router.post("/demo/reset", response_model=dict, tags=["kyc"])
def reset_mock_kyc(
    request: DemoResetKycRequest,
    kyc_service: KycService = Depends(get_kyc_service),
    current_user=Depends(get_current_user),
):
    """Demo: reset mock KYC."""
    return kyc_service.reset_mock_kyc(request.default_email)
