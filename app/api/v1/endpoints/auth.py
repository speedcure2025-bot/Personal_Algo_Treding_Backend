"""Authentication endpoints."""

from typing import Optional

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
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
    LogoutRequest,
    LogoutResponse,
    ExpireSessionRequest,
    TouchSessionRequest,
    SessionPolicyResponse,
    ListSessionsResponse,
    RevokeOtherSessionsResponse,
    RevokeSessionResponse,
    LastLoginResponse,
    SecurityActivityResponse,
    MfaStateResponse,
    PasswordUpdatedAtResponse,
)
from app.core.config import settings
from app.services.auth_service import AuthService

router = APIRouter()

# Cookie name carrying the session identifier (set at sign-in)
SESSION_COOKIE = "algocontrol_session"
SESSION_COOKIE_MAX_AGE = 8 * 60 * 60  # 8 hours, matches absolute timeout


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(db)


def parse_device(request: Request) -> dict:
    """Derive device metadata from the User-Agent and client host headers."""
    ua = request.headers.get("user-agent", "")
    browser, os_name = "Unknown", "Unknown"

    if "Edg/" in ua or "Edge" in ua:
        browser = "Edge"
    elif "OPR/" in ua or "Opera" in ua:
        browser = "Opera"
    elif "Chrome" in ua and "Chromium" not in ua:
        browser = "Chrome"
    elif "Firefox" in ua:
        browser = "Firefox"
    elif "Safari" in ua:
        browser = "Safari"

    if "Windows" in ua:
        os_name = "Windows"
    elif "Mac OS" in ua or "Macintosh" in ua:
        os_name = "macOS"
    elif "Android" in ua:
        os_name = "Android"
    elif "iPhone" in ua or "iPad" in ua or "iOS" in ua:
        os_name = "iOS"
    elif "Linux" in ua:
        os_name = "Linux"

    is_mobile = any(marker in ua for marker in ("Mobile", "Android", "iPhone"))
    device_type = "mobile" if is_mobile else "desktop"

    return {
        "label": f"{browser} · {os_name}",
        "browser": browser,
        "os": os_name,
        "device_type": device_type,
        "location": request.headers.get("x-geo-location", "-"),
        "ip": request.client.host if request.client else "-",
    }


def _set_session_cookie(response: Response, session) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        session.id,
        max_age=SESSION_COOKIE_MAX_AGE,
        httponly=True,
        secure=settings.ENVIRONMENT == "production",
        samesite="strict",
    )


@router.post("/login", response_model=LoginResponse, tags=["auth"])
def login(
    request: LoginRequest,
    raw_request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
):
    """Owner login. Sets the httpOnly session cookie on successful authentication."""
    result = auth_service.login(request.email, request.password, parse_device(raw_request))
    if result.get("ok") and result.get("session"):
        _set_session_cookie(response, result["session"])
    return result


@router.get("/restore-session", response_model=LoginResponse, tags=["auth"])
def restore_session(
    response: Response,
    session_id: Optional[str] = Cookie(None, alias=SESSION_COOKIE),
    auth_service: AuthService = Depends(get_auth_service),
):
    """Restore session on page load. Reads the httpOnly session cookie."""
    result = auth_service.restore_session(session_id)
    if not result.get("ok"):
        response.delete_cookie(SESSION_COOKIE)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=result.get("message", "Session not found or expired."),
        )
    # Refresh the cookie lifetime on restore
    _set_session_cookie(response, result["session"])
    return {
        "ok": True,
        "stage": "authenticated",
        "session": result["session"],
        "user": result["user"],
    }


@router.post("/verify-mfa", response_model=VerifyMfaResponse, tags=["auth"])
def verify_mfa(
    request: VerifyMfaRequest,
    raw_request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
):
    """Verify TOTP MFA code. Sets the session cookie on success."""
    result = auth_service.verify_mfa(request.challenge_id, request.code, parse_device(raw_request))
    if result.get("ok") and result.get("session"):
        _set_session_cookie(response, result["session"])
    return result


@router.post("/verify-recovery-code", response_model=VerifyMfaResponse, tags=["auth"])
def verify_recovery_code(
    request: VerifyRecoveryCodeRequest,
    raw_request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
):
    """Verify a single-use MFA recovery code. Sets the session cookie on success."""
    result = auth_service.verify_recovery_code(
        request.challenge_id, request.code, parse_device(raw_request)
    )
    if result.get("ok") and result.get("session"):
        _set_session_cookie(response, result["session"])
    return result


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
    """Request password reset link. Always ok (no user enumeration)."""
    return auth_service.request_password_reset(request.email)


@router.post("/validate-reset-token", response_model=ValidateResetTokenResponse, tags=["auth"])
def validate_reset_token(request: ValidateResetTokenRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Validate reset token."""
    return auth_service.validate_reset_token(request.token)


@router.post("/reset-password", response_model=ResetPasswordResponse, tags=["auth"])
def reset_password(request: ResetPasswordRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Reset password via token. Revokes all sessions on success."""
    return auth_service.reset_password(request.token, request.new_password)


@router.post("/logout", response_model=LogoutResponse, tags=["auth"])
def logout(
    request: LogoutRequest,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
):
    """Logout session. Clears the session cookie."""
    result = auth_service.logout(request.session_id)
    response.delete_cookie(SESSION_COOKIE)
    return result


@router.post("/expire-session", tags=["auth"])
def expire_session(request: ExpireSessionRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Expire session (idle / absolute / simulated)."""
    return auth_service.expire_session(request.session_id, request.reason)


@router.post("/touch-session", tags=["auth"])
def touch_session(request: TouchSessionRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Touch session (extend idle). Throttled to once per 5s by the frontend."""
    return auth_service.touch_session(request.session_id)


@router.get("/session-policy", response_model=SessionPolicyResponse, tags=["auth"])
def get_session_policy(auth_service: AuthService = Depends(get_auth_service)):
    """Get session TTL policy."""
    return auth_service.get_session_policy()


@router.get("/sessions", response_model=ListSessionsResponse, tags=["auth"])
def list_sessions(
    current_session_id: Optional[str] = Cookie(None, alias=SESSION_COOKIE),
    auth_service: AuthService = Depends(get_auth_service),
    current_user=Depends(get_current_user),
):
    """List all sessions for the authenticated user."""
    return auth_service.list_sessions(current_user.id, current_session_id)


# NOTE: /sessions/others MUST be registered BEFORE the parameterized
# /sessions/{target_session_id} route, otherwise FastAPI matches "others"
# as a target_session_id path parameter.
@router.delete("/sessions/others", response_model=RevokeOtherSessionsResponse, tags=["auth"])
def revoke_other_sessions(
    current_session_id: Optional[str] = Cookie(None, alias=SESSION_COOKIE),
    auth_service: AuthService = Depends(get_auth_service),
    current_user=Depends(get_current_user),
):
    """Revoke all the user's sessions except the requesting one."""
    return auth_service.revoke_other_sessions(current_user.id, current_session_id)


@router.delete("/sessions/{target_session_id}", response_model=RevokeSessionResponse, tags=["auth"])
def revoke_session(
    target_session_id: str,
    current_session_id: Optional[str] = Cookie(None, alias=SESSION_COOKIE),
    auth_service: AuthService = Depends(get_auth_service),
    current_user=Depends(get_current_user),
):
    """Revoke a specific session owned by the current user."""
    return auth_service.revoke_session(current_user.id, target_session_id, current_session_id)


@router.get("/last-login", response_model=LastLoginResponse, tags=["auth"])
def get_last_login(
    auth_service: AuthService = Depends(get_auth_service),
    current_user=Depends(get_current_user),
):
    """Get last login metadata for the current user."""
    return auth_service.get_last_login(current_user.id)


@router.get("/security-activity", response_model=SecurityActivityResponse, tags=["auth"])
def get_security_activity(
    auth_service: AuthService = Depends(get_auth_service),
    current_user=Depends(get_current_user),
):
    """Get security activity events. Alias for GET /security/activity-timeline."""
    return auth_service.get_security_activity(user_id=current_user.id)


@router.get("/mfa/state", response_model=MfaStateResponse, tags=["auth"])
def get_mfa_state(
    auth_service: AuthService = Depends(get_auth_service),
    current_user=Depends(get_current_user),
):
    """Get current MFA enabled state and unused recovery-code count (from DB)."""
    return auth_service.get_mfa_state(current_user.id)


@router.get("/password-updated-at", response_model=PasswordUpdatedAtResponse, tags=["auth"])
def get_password_updated_at(
    auth_service: AuthService = Depends(get_auth_service),
    current_user=Depends(get_current_user),
):
    """Get timestamp of the user's last password change (from DB)."""
    return auth_service.get_password_updated_at(current_user.id)
