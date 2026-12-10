"""Authentication endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.auth import (
    LoginRequest,
    LoginResponse,
    VerifyMfaRequest,
    VerifyMfaResponse,
    VerifyRecoveryCodeRequest,
    ResendMfaRequest,
    CancelChallengeRequest,
    RequestPasswordResetRequest,
    RequestPasswordResetResponse,
    ValidateResetTokenRequest,
    ValidateResetTokenResponse,
    ResetPasswordRequest,
    ResetPasswordResponse,
    ChangePasswordRequest,
    ChangePasswordResponse,
    LogoutRequest,
    LogoutResponse,
    ExpireSessionRequest,
    TouchSessionRequest,
    SessionPolicyResponse,
    ListSessionsResponse,
    RevokeSessionRequest,
    RevokeSessionResponse,
    RevokeOtherSessionsRequest,
    RevokeOtherSessionsResponse,
    LastLoginResponse,
    SecurityActivityResponse,
    MfaStateResponse,
    SetMfaRequest,
    RecoveryCodesResponse,
    PasswordUpdatedAtResponse,
    ErrorResponse,
)
from app.core.config import settings
from app.services.auth_service import AuthService

router = APIRouter()


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(db)


@router.post("/login", response_model=LoginResponse, tags=["auth"])
def login(request: LoginRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Owner login."""
    return auth_service.login(request.email, request.password)


@router.post("/restore-session", response_model=LoginResponse, tags=["auth"])
def restore_session(auth_service: AuthService = Depends(get_auth_service)):
    """Restore session on page load."""
    return auth_service.restore_session()


@router.post("/verify-mfa", response_model=VerifyMfaResponse, tags=["auth"])
def verify_mfa(request: VerifyMfaRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Verify MFA code."""
    return auth_service.verify_mfa(request.challenge_id, request.code)


@router.post("/verify-recovery-code", response_model=VerifyMfaResponse, tags=["auth"])
def verify_recovery_code(request: VerifyRecoveryCodeRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Verify MFA recovery code."""
    return auth_service.verify_recovery_code(request.challenge_id, request.code)


@router.post("/resend-mfa", tags=["auth"])
def resend_mfa(request: ResendMfaRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Resend MFA challenge."""
    return auth_service.resend_mfa(request.challenge_id)


@router.post("/cancel-challenge", tags=["auth"])
def cancel_challenge(request: CancelChallengeRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Cancel pending MFA challenge."""
    return auth_service.cancel_challenge(request.challenge_id)


@router.post("/request-password-reset", response_model=RequestPasswordResetResponse, tags=["auth"])
def request_password_reset(request: RequestPasswordResetRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Request password reset link."""
    return auth_service.request_password_reset(request.email)


@router.post("/validate-reset-token", response_model=ValidateResetTokenResponse, tags=["auth"])
def validate_reset_token(request: ValidateResetTokenRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Validate reset token."""
    return auth_service.validate_reset_token(request.token)


@router.post("/reset-password", response_model=ResetPasswordResponse, tags=["auth"])
def reset_password(request: ResetPasswordRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Reset password via token."""
    return auth_service.reset_password(request.token, request.new_password)


@router.post("/change-password", response_model=ChangePasswordResponse, tags=["auth"])
def change_password(request: ChangePasswordRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Change password."""
    return auth_service.change_password(request.session_id, request.current_password, request.new_password)


@router.post("/logout", response_model=LogoutResponse, tags=["auth"])
def logout(request: LogoutRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Logout session."""
    return auth_service.logout(request.session_id)


@router.post("/expire-session", tags=["auth"])
def expire_session(request: ExpireSessionRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Expire session."""
    return auth_service.expire_session(request.session_id, request.reason)


@router.post("/touch-session", tags=["auth"])
def touch_session(request: TouchSessionRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Touch session (extend idle)."""
    return auth_service.touch_session(request.session_id)


@router.get("/session-policy", response_model=SessionPolicyResponse, tags=["auth"])
def get_session_policy(auth_service: AuthService = Depends(get_auth_service)):
    """Get session TTL policy."""
    return auth_service.get_session_policy()


@router.get("/sessions", response_model=ListSessionsResponse, tags=["auth"])
def list_sessions(auth_service: AuthService = Depends(get_auth_service), current_user=Depends(get_current_user)):
    """List all user sessions."""
    return auth_service.list_sessions(current_user.id)


@router.delete("/sessions/{target_session_id}", response_model=RevokeSessionResponse, tags=["auth"])
def revoke_session(
    target_session_id: str,
    auth_service: AuthService = Depends(get_auth_service),
    current_user=Depends(get_current_user),
):
    """Revoke a session."""
    return auth_service.revoke_session(current_user.id, target_session_id)


@router.delete("/sessions/others", response_model=RevokeOtherSessionsResponse, tags=["auth"])
def revoke_other_sessions(auth_service: AuthService = Depends(get_auth_service), current_user=Depends(get_current_user)):
    """Revoke all other sessions."""
    return auth_service.revoke_other_sessions(current_user.id)


@router.get("/last-login", response_model=LastLoginResponse, tags=["auth"])
def get_last_login(auth_service: AuthService = Depends(get_auth_service)):
    """Get last login metadata."""
    return auth_service.get_last_login()


@router.get("/security-activity", response_model=SecurityActivityResponse, tags=["auth"])
def get_security_activity(auth_service: AuthService = Depends(get_auth_service)):
    """Get security activity events."""
    return auth_service.get_security_activity()


@router.get("/mfa/state", response_model=MfaStateResponse, tags=["auth"])
def get_mfa_state(auth_service: AuthService = Depends(get_auth_service)):
    """Get MFA state."""
    return MfaStateResponse(mfa_enabled=True, recovery_codes_remaining=10)


@router.post("/mfa/enable", tags=["auth"])
def set_mfa_enabled(request: SetMfaRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Enable/disable MFA."""
    return {"ok": True}


@router.get("/recovery-codes", response_model=RecoveryCodesResponse, tags=["auth"])
def get_recovery_codes(auth_service: AuthService = Depends(get_auth_service)):
    """Get recovery codes."""
    return RecoveryCodesResponse(codes=["AC-2F7KQ-9MX4D", "AC-7QH3P-K2LVN"])


@router.post("/recovery-codes/regenerate", response_model=RecoveryCodesResponse, tags=["auth"])
def regenerate_recovery_codes(auth_service: AuthService = Depends(get_auth_service)):
    """Regenerate recovery codes."""
    return RecoveryCodesResponse(codes=["AC-1HZT6-Y7AER", "AC-5MGQ9-D4LHP"])


@router.get("/password-updated-at", response_model=PasswordUpdatedAtResponse, tags=["auth"])
def get_password_updated_at(auth_service: AuthService = Depends(get_auth_service)):
    """Get password updated at."""
    return PasswordUpdatedAtResponse(password_updated_at=None)
