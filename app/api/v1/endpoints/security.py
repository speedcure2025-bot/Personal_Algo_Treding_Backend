"""Account security endpoints."""

from fastapi import APIRouter, Depends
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
    RevealRecoveryCodesRequest,
    RevealRecoveryCodesResponse,
    RevokeSessionRequest,
    RevokeSessionResponse,
    RevokeOtherSessionsRequest,
    RevokeOtherSessionsResponse,
    SimulateSessionExpiryRequest,
    SimulateSessionExpiryResponse,
    LogoutRequest,
    LogoutResponse,
    ErrorResponse,
)
from app.services.security_service import SecurityService

router = APIRouter()


def get_security_service(db: Session = Depends(get_db)) -> SecurityService:
    return SecurityService(db)


@router.get("/overview", response_model=dict, tags=["security"])
def get_security_overview(
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Get security overview."""
    return security_service.get_security_overview(current_user.id)


@router.post("/change-password", response_model=ChangePasswordResponse, tags=["security"])
def change_password(
    request: ChangePasswordRequest,
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Change password."""
    return security_service.change_password(request.session_id, request.current_password, request.new_password)


@router.post("/mfa/begin-setup", response_model=BeginMfaSetupResponse, tags=["security"])
def begin_mfa_setup(
    request: BeginMfaSetupRequest,
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Begin MFA setup."""
    return security_service.begin_mfa_setup(request.session_id)


@router.post("/mfa/confirm-setup", response_model=ConfirmMfaSetupResponse, tags=["security"])
def confirm_mfa_setup(
    request: ConfirmMfaSetupRequest,
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Confirm MFA setup."""
    return security_service.confirm_mfa_setup(request.session_id, request.code)


@router.post("/mfa/disable", response_model=DisableMfaResponse, tags=["security"])
def disable_mfa(
    request: DisableMfaRequest,
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Disable MFA."""
    return security_service.disable_mfa(request.session_id)


@router.post("/recovery-codes/regenerate", response_model=RegenerateRecoveryCodesResponse, tags=["security"])
def regenerate_recovery_codes(
    request: RegenerateRecoveryCodesRequest,
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Regenerate recovery codes."""
    return security_service.regenerate_recovery_codes(request.session_id)


@router.get("/recovery-codes/reveal", response_model=RevealRecoveryCodesResponse, tags=["security"])
def reveal_recovery_codes(
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Reveal recovery codes (demo only)."""
    return security_service.reveal_recovery_codes(current_user.id)


@router.delete("/sessions/{target_session_id}", response_model=RevokeSessionResponse, tags=["security"])
def revoke_session(
    target_session_id: str,
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Revoke a session."""
    return security_service.revoke_session(current_user.id, target_session_id)


@router.delete("/sessions/others", response_model=RevokeOtherSessionsResponse, tags=["security"])
def revoke_other_sessions(
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Revoke all other sessions."""
    return security_service.revoke_other_sessions(current_user.id)


@router.get("/activity-timeline", response_model=dict, tags=["security"])
def get_activity_timeline(
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Get activity timeline."""
    return security_service.get_activity_timeline()


@router.post("/demo/simulate-expiry", response_model=SimulateSessionExpiryResponse, tags=["security"])
def simulate_session_expiry(
    request: SimulateSessionExpiryRequest,
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Demo: simulate session expiry."""
    return security_service.simulate_session_expiry(request.session_id)


@router.post("/logout", response_model=LogoutResponse, tags=["security"])
def logout(
    request: LogoutRequest,
    security_service: SecurityService = Depends(get_security_service),
    current_user=Depends(get_current_user),
):
    """Logout from security settings."""
    return security_service.logout(request.session_id)
