"""KYC schemas."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class KycDocument(BaseModel):
    id: str
    category: str  # identity | address | bank
    document_type: str
    document_type_label: str
    file_name: str
    file_size: int
    mime_type: str
    preview_kind: str  # image | pdf
    uploaded_at: datetime
    status: str = "UPLOADED_SIMULATED"
    synthetic: bool = False


class PersonalDetails(BaseModel):
    full_name: str
    date_of_birth: str
    email: str
    mobile: str
    country_of_residence: str = "IN"
    nationality: str = "IN"
    residential_address: str


class IdentityDetails(BaseModel):
    document_type: str  # PAN_CARD | PASSPORT | DRIVING_LICENCE | OTHER_ID
    document_number: str


class AddressDetails(BaseModel):
    line1: str
    line2: Optional[str] = ""
    city: str
    state: str
    postal_code: str
    country: str = "IN"
    proof_type: str  # UTILITY_BILL | RENTAL_AGREEMENT | PROPERTY_TAX | BANK_STATEMENT


class BankDetails(BaseModel):
    account_holder_name: str
    bank_name: str
    account_number: str
    ifsc: str
    account_type: str  # SAVINGS | CURRENT


class Declarations(BaseModel):
    accepted: bool
    terms_accepted: bool


class KycProfile(BaseModel):
    id: str
    status: str
    personal_details: Optional[PersonalDetails] = None
    identity_details: Optional[IdentityDetails] = None
    address_details: Optional[AddressDetails] = None
    bank_details: Optional[BankDetails] = None
    documents: List[KycDocument] = []
    declarations: Optional[Declarations] = None
    submission: Optional[dict] = None
    review: Optional[dict] = None
    resubmission_count: int = 0
    timeline: List[dict] = []
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class KycStatus(BaseModel):
    ok: bool
    status: str
    submission: Optional[dict] = None
    review: Optional[dict] = None
    completion_percent: int


class KycTimelineEvent(BaseModel):
    id: str
    at: datetime
    type: str
    label: str
    detail: Optional[str] = None
    tone: str


class SavePersonalDetailsRequest(BaseModel):
    full_name: str
    date_of_birth: str
    email: str
    mobile: str
    country_of_residence: str = "IN"
    nationality: str = "IN"
    residential_address: str


class SaveIdentityDetailsRequest(BaseModel):
    document_type: str
    document_number: str


class SaveAddressDetailsRequest(BaseModel):
    line1: str
    line2: Optional[str] = ""
    city: str
    state: str
    postal_code: str
    country: str = "IN"
    proof_type: str


class SaveBankDetailsRequest(BaseModel):
    account_holder_name: str
    bank_name: str
    account_number: str
    ifsc: str
    account_type: str


class UploadDocumentRequest(BaseModel):
    document_type: str
    category: Optional[str] = None  # identity | address | bank


class SubmitKycRequest(BaseModel):
    declarations: Declarations


class SubmitKycResponse(BaseModel):
    ok: bool
    profile: Optional[KycProfile] = None
    reference: Optional[str] = None
    incomplete_sections: Optional[List[str]] = None
    declarations_ok: Optional[bool] = None


class DemoReviewOutcomeRequest(BaseModel):
    outcome: str  # APPROVED | ACTION_REQUIRED | REJECTED
    payload: Optional[dict] = None


class DemoResetKycRequest(BaseModel):
    default_email: Optional[str] = None


class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
    errors: Optional[dict] = None
