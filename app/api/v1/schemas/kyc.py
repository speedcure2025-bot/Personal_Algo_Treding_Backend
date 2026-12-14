"""KYC schemas — camelCase aliases to match frontend contract."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field
from pydantic.alias_generators import to_camel


def _camel(s: str) -> str:
    """Convert snake_case to camelCase."""
    parts = s.split("_")
    return parts[0] + "".join(p.capitalize() for p in parts[1:])


class _CamelModel(BaseModel):
    """Base model that serialises to camelCase for the frontend."""

    model_config = {
        "alias_generator": _camel,
        "populate_by_name": True,
        "from_attributes": True,
    }


# ---------------------------------------------------------------------------
# Sub-models (used in profile responses)
# ---------------------------------------------------------------------------

class KycDocument(_CamelModel):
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


class PersonalDetails(_CamelModel):
    full_name: str
    date_of_birth: str
    email: str
    mobile: str
    country_of_residence: str = "IN"
    nationality: str = "IN"
    residential_address: str
    saved_at: Optional[str] = None


class IdentityDetails(_CamelModel):
    document_type: str  # PAN_CARD | PASSPORT | DRIVING_LICENCE | OTHER_ID
    document_number: str
    document_id: Optional[str] = None
    saved_at: Optional[str] = None


class AddressDetails(_CamelModel):
    line1: str
    line2: Optional[str] = ""
    city: str
    state: str
    postal_code: str
    country: str = "IN"
    proof_type: str  # UTILITY_BILL | RENTAL_AGREEMENT | PROPERTY_TAX | BANK_STATEMENT
    proof_document_id: Optional[str] = None
    saved_at: Optional[str] = None


class BankDetails(_CamelModel):
    account_holder_name: str
    bank_name: str
    account_number: str
    ifsc: str
    account_type: str  # SAVINGS | CURRENT
    proof_document_id: Optional[str] = None
    saved_at: Optional[str] = None


class Declarations(_CamelModel):
    accepted: bool
    terms_accepted: bool
    accepted_at: Optional[str] = None


class SubmissionInfo(_CamelModel):
    reference: str
    submitted_at: str
    version: int


class KycProfile(_CamelModel):
    id: str
    status: str
    personal_details: Optional[PersonalDetails] = None
    identity_details: Optional[IdentityDetails] = None
    address_details: Optional[AddressDetails] = None
    bank_details: Optional[BankDetails] = None
    documents: List[KycDocument] = []
    declarations: Optional[Declarations] = None
    submission: Optional[SubmissionInfo] = None
    review: Optional[dict] = None
    resubmission_count: int = 0
    timeline: List[dict] = []
    updated_at: Optional[datetime] = None


# ---------------------------------------------------------------------------
# Request schemas (accept camelCase from frontend)
# ---------------------------------------------------------------------------

class SavePersonalDetailsRequest(_CamelModel):
    full_name: str
    date_of_birth: str
    email: str
    mobile: str
    country_of_residence: str = "IN"
    nationality: str = "IN"
    residential_address: str


class SaveIdentityDetailsRequest(_CamelModel):
    document_type: str
    document_number: str


class SaveAddressDetailsRequest(_CamelModel):
    line1: str
    line2: Optional[str] = ""
    city: str
    state: str
    postal_code: str
    country: str = "IN"
    proof_type: str


class SaveBankDetailsRequest(_CamelModel):
    account_holder_name: str
    bank_name: str
    account_number: str
    ifsc: str
    account_type: str


class UploadDocumentRequest(_CamelModel):
    document_type: str
    category: Optional[str] = None  # identity | address | bank


class SubmitKycRequest(_CamelModel):
    declarations: Declarations


class DemoReviewOutcomeRequest(_CamelModel):
    outcome: str  # APPROVED | ACTION_REQUIRED | REJECTED
    payload: Optional[dict] = None


class DemoResetKycRequest(_CamelModel):
    default_email: Optional[str] = None


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------

class KycStatus(_CamelModel):
    ok: bool
    status: str
    submission: Optional[SubmissionInfo] = None
    review: Optional[dict] = None
    completion_percent: int


class KycTimelineEvent(_CamelModel):
    id: str
    at: datetime
    type: str
    label: str
    detail: Optional[str] = None
    tone: str


class SubmitKycResponse(_CamelModel):
    ok: bool
    profile: Optional[KycProfile] = None
    reference: Optional[str] = None
    incomplete_sections: Optional[List[str]] = None
    declarations_ok: Optional[bool] = None


class ErrorResponse(_CamelModel):
    ok: bool = False
    code: str
    message: str
    errors: Optional[dict] = None
