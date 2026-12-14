"""Account security schemas."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

from app.api.v1.schemas.auth import SessionDescriptor, SecurityActivityEvent  # noqa: F401


class SecurityOverview(BaseModel):
    mfa_enabled: bool = Field(serialization_alias="mfaEnabled")
    recovery_codes_remaining: int = Field(serialization_alias="recoveryCodesRemaining")
    recovery_codes_total: int = Field(serialization_alias="recoveryCodesTotal")
    last_login_at: Optional[datetime] = Field(None, serialization_alias="lastLoginAt")
    last_login_device: Optional[str] = Field(None, serialization_alias="lastLoginDevice")
    previous_login: Optional[dict] = Field(None, serialization_alias="previousLogin")
    password_updated_at: Optional[datetime] = Field(None, serialization_alias="passwordUpdatedAt")
    sessions: List[SessionDescriptor] = []
    activity: List[SecurityActivityEvent] = []

    model_config = {"from_attributes": True, "populate_by_name": True}


class ChangePasswordRequest(BaseModel):
    session_id: str = Field(alias="sessionId")
    current_password: str = Field(alias="currentPassword")
    new_password: str = Field(alias="newPassword", min_length=10)

    model_config = {"populate_by_name": True}


class ChangePasswordResponse(BaseModel):
    ok: bool
    overview: Optional[SecurityOverview] = None


class BeginMfaSetupRequest(BaseModel):
    session_id: str = Field(alias="sessionId")

    model_config = {"populate_by_name": True}


class BeginMfaSetupResponse(BaseModel):
    ok: bool
    setup: Optional[dict] = None  # secret, otpauthUrl, issuedAt


class ConfirmMfaSetupRequest(BaseModel):
    session_id: str = Field(alias="sessionId")
    code: str

    model_config = {"populate_by_name": True}


class ConfirmMfaSetupResponse(BaseModel):
    ok: bool
    recovery_codes: List[dict] = Field(default=[], serialization_alias="recoveryCodes")
    overview: Optional[SecurityOverview] = None

    model_config = {"populate_by_name": True}


class DisableMfaRequest(BaseModel):
    session_id: str = Field(alias="sessionId")

    model_config = {"populate_by_name": True}


class DisableMfaResponse(BaseModel):
    ok: bool
    overview: Optional[SecurityOverview] = None


class RegenerateRecoveryCodesRequest(BaseModel):
    session_id: str = Field(alias="sessionId")

    model_config = {"populate_by_name": True}


class RegenerateRecoveryCodesResponse(BaseModel):
    ok: bool
    recovery_codes: List[dict] = Field(default=[], serialization_alias="recoveryCodes")
    overview: Optional[SecurityOverview] = None

    model_config = {"populate_by_name": True}


# No request body — GET endpoint reads session from cookie.
class RevealRecoveryCodesResponse(BaseModel):
    ok: bool
    recovery_codes: List[str] = Field(default=[], serialization_alias="recoveryCodes")

    model_config = {"populate_by_name": True}


class RevokeSessionResponse(BaseModel):
    ok: bool
    revoked_current: bool = Field(serialization_alias="revokedCurrent")
    revoked_count: int = Field(serialization_alias="revokedCount")
    overview: Optional[SecurityOverview] = None

    model_config = {"populate_by_name": True}


class RevokeOtherSessionsResponse(BaseModel):
    ok: bool
    revoked_count: int = Field(serialization_alias="revokedCount")
    overview: Optional[SecurityOverview] = None

    model_config = {"populate_by_name": True}


class SimulateSessionExpiryRequest(BaseModel):
    session_id: str = Field(alias="sessionId")

    model_config = {"populate_by_name": True}


class SimulateSessionExpiryResponse(BaseModel):
    ok: bool


class LogoutRequest(BaseModel):
    session_id: str = Field(alias="sessionId")

    model_config = {"populate_by_name": True}


class LogoutResponse(BaseModel):
    ok: bool


class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
