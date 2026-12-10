"""Account security schemas."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

from app.api.v1.schemas.auth import SessionDescriptor, SecurityActivityEvent  # noqa: F401


class SecurityOverview(BaseModel):
    mfa_enabled: bool
    recovery_codes_remaining: int
    recovery_codes_total: int
    last_login_at: Optional[datetime] = None
    last_login_device: Optional[str] = None
    previous_login: Optional[dict] = None
    password_updated_at: Optional[datetime] = None
    sessions: List[SessionDescriptor] = []
    activity: List[SecurityActivityEvent] = []

    class Config:
        from_attributes = True


class ChangePasswordRequest(BaseModel):
    session_id: str
    current_password: str
    new_password: str = Field(min_length=10)


class ChangePasswordResponse(BaseModel):
    ok: bool
    overview: Optional[SecurityOverview] = None


class BeginMfaSetupRequest(BaseModel):
    session_id: str


class BeginMfaSetupResponse(BaseModel):
    ok: bool
    setup: dict  # secret, otpauth_url, demo_code, issued_at


class ConfirmMfaSetupRequest(BaseModel):
    session_id: str
    code: str


class ConfirmMfaSetupResponse(BaseModel):
    ok: bool
    recovery_codes: List[dict] = []
    overview: Optional[SecurityOverview] = None


class DisableMfaRequest(BaseModel):
    session_id: str


class DisableMfaResponse(BaseModel):
    ok: bool
    overview: Optional[SecurityOverview] = None


class RegenerateRecoveryCodesRequest(BaseModel):
    session_id: str


class RegenerateRecoveryCodesResponse(BaseModel):
    ok: bool
    recovery_codes: List[dict] = []
    overview: Optional[SecurityOverview] = None


class RevealRecoveryCodesRequest(BaseModel):
    session_id: str


class RevealRecoveryCodesResponse(BaseModel):
    ok: bool
    recovery_codes: List[str]


class RevokeSessionRequest(BaseModel):
    session_id: str
    target_session_id: str


class RevokeSessionResponse(BaseModel):
    ok: bool
    revoked_current: bool
    revoked_count: int
    overview: Optional[SecurityOverview] = None


class RevokeOtherSessionsRequest(BaseModel):
    session_id: str


class RevokeOtherSessionsResponse(BaseModel):
    ok: bool
    revoked_count: int
    overview: Optional[SecurityOverview] = None


class SimulateSessionExpiryRequest(BaseModel):
    session_id: str


class SimulateSessionExpiryResponse(BaseModel):
    ok: bool


class LogoutRequest(BaseModel):
    session_id: str


class LogoutResponse(BaseModel):
    ok: bool


class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
