"""Authentication schemas."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field


class ChallengeBase(BaseModel):
    id: str
    user_id: str
    masked_destination: str
    issued_at: datetime
    expires_at: datetime
    attempts_remaining: int


class PublicUser(BaseModel):
    id: str
    email: EmailStr
    display_name: Optional[str] = None
    initials: Optional[str] = None
    mfa_enabled: bool = False
    created_at: Optional[datetime] = None
    password_updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SessionBase(BaseModel):
    id: str
    user_id: str
    email: EmailStr
    issued_at: datetime
    expires_at: datetime
    idle_expires_at: datetime
    last_active_at: datetime
    device_label: Optional[str] = None
    browser: Optional[str] = None
    os: Optional[str] = None
    device_type: Optional[str] = None
    location: Optional[str] = None
    ip: Optional[str] = None
    is_current: bool = False
    is_demo_seed: bool = False

    class Config:
        from_attributes = True


class SessionDescriptor(BaseModel):
    id: str
    device_label: str
    browser: str
    os: str
    device_type: str
    location: str
    ip: str
    issued_at: datetime
    last_active_at: datetime
    is_current: bool


class SecurityActivityEvent(BaseModel):
    id: str
    type: str
    label: str
    detail: Optional[str] = None
    tone: str
    at: datetime


# --- Request/Response schemas ---

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class LoginResponse(BaseModel):
    ok: bool
    stage: Optional[str] = None  # "mfa_required" | "authenticated" on success
    challenge: Optional[ChallengeBase] = None
    session: Optional[SessionBase] = None
    user: Optional[PublicUser] = None
    code: Optional[str] = None
    message: Optional[str] = None


class VerifyMfaRequest(BaseModel):
    challenge_id: str
    code: str


class VerifyMfaResponse(BaseModel):
    ok: bool
    session: Optional[SessionBase] = None
    user: Optional[PublicUser] = None
    code: Optional[str] = None
    message: Optional[str] = None
    attempts_remaining: Optional[int] = None


class VerifyRecoveryCodeRequest(BaseModel):
    challenge_id: str
    code: str


class ResendMfaRequest(BaseModel):
    challenge_id: str


class CancelChallengeRequest(BaseModel):
    challenge_id: str


class RequestPasswordResetRequest(BaseModel):
    email: EmailStr


class RequestPasswordResetResponse(BaseModel):
    ok: bool
    message: str
    demo_token: Optional[str] = None


class ValidateResetTokenRequest(BaseModel):
    token: str


class ValidateResetTokenResponse(BaseModel):
    ok: bool
    valid: bool
    email: Optional[str] = None


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=10)


class ResetPasswordResponse(BaseModel):
    ok: bool


class ChangePasswordRequest(BaseModel):
    session_id: str
    current_password: str
    new_password: str = Field(min_length=10)


class ChangePasswordResponse(BaseModel):
    ok: bool


class LogoutRequest(BaseModel):
    session_id: str


class LogoutResponse(BaseModel):
    ok: bool


class ExpireSessionRequest(BaseModel):
    session_id: str
    reason: str = "simulated"  # idle | absolute | simulated


class TouchSessionRequest(BaseModel):
    session_id: str


class SessionPolicyResponse(BaseModel):
    absolute_timeout_ms: int
    idle_timeout_ms: int
    activity_throttle_ms: int


class ListSessionsResponse(BaseModel):
    sessions: List[SessionDescriptor]


class RevokeSessionRequest(BaseModel):
    session_id: str
    target_session_id: str


class RevokeSessionResponse(BaseModel):
    ok: bool
    revoked_current: bool
    revoked_count: int


class RevokeOtherSessionsRequest(BaseModel):
    session_id: str


class RevokeOtherSessionsResponse(BaseModel):
    ok: bool
    revoked_count: int


class LastLoginResponse(BaseModel):
    last_login_at: Optional[datetime] = None
    last_login_device: Optional[str] = None
    previous_login: Optional[dict] = None


class SecurityActivityResponse(BaseModel):
    activity: List[SecurityActivityEvent]


# MFA state
class MfaStateResponse(BaseModel):
    mfa_enabled: bool
    recovery_codes_remaining: int


class SetMfaRequest(BaseModel):
    enabled: bool


class RecoveryCodesResponse(BaseModel):
    codes: List[str]


class PasswordUpdatedAtResponse(BaseModel):
    password_updated_at: Optional[datetime] = None


# Error envelope
class ErrorResponse(BaseModel):
    ok: bool = False
    code: str
    message: str
    errors: Optional[dict] = None
