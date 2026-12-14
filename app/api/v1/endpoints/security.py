"""Account security endpoints."""

from typing import Optional

from fastapi import APIRouter, Cookie, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.api.v1.schemas.security import (
    ChangePasswordRequest,
    ChangePasswordResponse,
    BeginMfaSetupRequest,
    BeginMfaSetupResponse,
    ConfirmMfaSetupRequest,
    ConfirmMfaSetupResponse,
    DisableMfaRequest,
    DisableMfaResponse,
    RegenerateRecoveryCodesRequest,
    RegenerateRecoveryCodesResponse,
    RevealRecoveryCodesResponse,
    RevokeSessionResponse,
    RevokeOtherSessionsResponse,
    SimulateSessionExpiryRequest,
    SimulateSessionExpiryResponse,
    LogoutRequest,
    LogoutResponse,
)
from app.core.config import settings
from app.services.security_service import SecurityService

router = APIRouter()

SESSION_COOKIE = "algocontrol_session"


def get_security_service(db: Session = Depends(get_db)) -> SecurityService:
    return SecurityService(db)


@router.get("/overview", response_model=dict, tags=["security"])
def get_security_overview(
    current_session_id: Optional[str] = Cookie(None, alias=SESSION_COOKIE),
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Get security overview for the current user."""
    return security_service.get_security_overview(current_user.id, current_session_id)


@router.post("/change-password", response_model=ChangePasswordResponse, tags=["security"])
def change_password(
    request: ChangePasswordRequest,
    current_session_id: Optional[str] = Cookie(None, alias=SESSION_COOKIE),
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Change password (authenticated via session cookie / Bearer)."""
    return security_service.change_password(
        current_user.id, request.current_password, request.new_password, current_session_id
    )


@router.post("/mfa/begin-setup", response_model=BeginMfaSetupResponse, tags=["security"])
def begin_mfa_setup(
    request: BeginMfaSetupRequest,
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Begin MFA setup — generates a fresh TOTP secret."""
    return security_service.begin_mfa_setup(current_user.id)


@router.post("/mfa/confirm-setup", response_model=ConfirmMfaSetupResponse, tags=["security"])
def confirm_mfa_setup(
    request: ConfirmMfaSetupRequest,
    current_session_id: Optional[str] = Cookie(None, alias=SESSION_COOKIE),
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Confirm MFA setup with a TOTP code; issues 10 recovery codes."""
    return security_service.confirm_mfa_setup(current_user.id, request.code, current_session_id)


@router.post("/mfa/disable", response_model=DisableMfaResponse, tags=["security"])
def disable_mfa(
    request: DisableMfaRequest,
    current_session_id: Optional[str] = Cookie(None, alias=SESSION_COOKIE),
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Disable MFA and destroy the secret + recovery codes."""
    return security_service.disable_mfa(current_user.id, current_session_id)


@router.post("/recovery-codes/regenerate", response_model=RegenerateRecoveryCodesResponse, tags=["security"])
def regenerate_recovery_codes(
    request: RegenerateRecoveryCodesRequest,
    current_session_id: Optional[str] = Cookie(None, alias=SESSION_COOKIE),
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Regenerate the 10 single-use recovery codes (MFA required)."""
    return security_service.regenerate_recovery_codes(current_user.id, current_session_id)


@router.get("/recovery-codes/reveal", response_model=RevealRecoveryCodesResponse, tags=["security"])
def reveal_recovery_codes(
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Reveal unused recovery codes — development/demo environments only."""
    if settings.ENVIRONMENT == "production":
        return {
            "ok": False,
            "code": "NOT_AVAILABLE",
            "message": "Recovery codes cannot be re-revealed. Regenerate them if needed.",
        }
    return security_service.reveal_recovery_codes(current_user.id)


# NOTE: /sessions/others MUST be registered BEFORE the parameterized
# /sessions/{target_session_id} route so FastAPI doesn't match "others"
# as a path parameter.
@router.delete("/sessions/others", response_model=RevokeOtherSessionsResponse, tags=["security"])
def revoke_other_sessions(
    current_session_id: Optional[str] = Cookie(None, alias=SESSION_COOKIE),
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Revoke all the user's sessions except the requesting one."""
    return security_service.revoke_other_sessions(current_user.id, current_session_id)


@router.delete("/sessions/{target_session_id}", response_model=RevokeSessionResponse, tags=["security"])
def revoke_session(
    target_session_id: str,
    current_session_id: Optional[str] = Cookie(None, alias=SESSION_COOKIE),
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Revoke a session owned by the current user."""
    return security_service.revoke_session(current_user.id, target_session_id, current_session_id)


@router.get("/activity-timeline", response_model=dict, tags=["security"])
def get_activity_timeline(
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Get the security activity timeline for the current user."""
    return security_service.get_activity_timeline(current_user.id)


@router.post("/demo/simulate-expiry", response_model=SimulateSessionExpiryResponse, tags=["security"])
def simulate_session_expiry(
    request: SimulateSessionExpiryRequest,
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Demo: force-expire a session (development only)."""
    if settings.ENVIRONMENT == "production":
        return {"ok": False, "code": "NOT_AVAILABLE", "message": "Demo controls disabled in production."}
    return security_service.simulate_session_expiry(request.session_id)


@router.post("/logout", response_model=LogoutResponse, tags=["security"])
def logout(
    request: LogoutRequest,
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Logout from security settings (delegates to the session removal)."""
    return security_service.logout(request.session_id)
