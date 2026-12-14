"""Authentication service - business logic for auth endpoints.

All logic is backed by the database. No demo codes, no hardcoded
recovery codes, no magic token strings.
"""

import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core.security import (
    generate_recovery_code,
    get_password_hash,
    validate_password_strength,
    verify_password,
    verify_totp,
)
from app.models.mfa_challenge import MfaChallenge
from app.models.password_reset_token import PasswordResetToken
from app.models.recovery_code import RecoveryCode
from app.models.security_activity import SecurityActivity
from app.models.session import Session as SessionModel
from app.models.user import User

# Policy constants (mirrors GET /auth/session-policy)
ABSOLUTE_TIMEOUT = timedelta(hours=8)
IDLE_TIMEOUT = timedelta(minutes=30)
MFA_CHALLENGE_TTL = timedelta(minutes=5)
MFA_MAX_ATTEMPTS = 5
RESET_TOKEN_TTL = timedelta(minutes=30)
RECOVERY_CODE_COUNT = 10


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_id(prefix: str) -> str:
    """Collision-safe ID (unlike second-resolution timestamps)."""
    return f"{prefix}-{secrets.token_hex(8).upper()}"


class AuthService:
    def __init__(self, db: Session):
        self.db = db

    # ------------------------------------------------------------------
    # Session restore
    # ------------------------------------------------------------------

    def restore_session(self, session_id: Optional[str] = None):
        """Restore an existing session from the httpOnly cookie value."""
        if not session_id:
            return {"ok": False, "reason": "NO_SESSION", "message": "Session not found or expired."}

        session = (
            self.db.query(SessionModel)
            .filter(SessionModel.id == session_id)
            .first()
        )
        if not session:
            return {"ok": False, "reason": "NO_SESSION", "message": "Session not found or expired."}

        now = _utcnow()
        expires_at = session.expires_at if session.expires_at.tzinfo else session.expires_at.replace(tzinfo=timezone.utc)
        idle_expires_at = session.idle_expires_at if session.idle_expires_at.tzinfo else session.idle_expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= now or idle_expires_at <= now:
            self.db.delete(session)
            self.db.commit()
            return {"ok": False, "reason": "EXPIRED", "message": "Session not found or expired."}

        user = self.db.query(User).filter(User.id == session.user_id).first()
        if not user:
            return {"ok": False, "reason": "NO_USER", "message": "Session not found or expired."}

        # Touch idle expiry on restore (active use)
        session.last_active_at = now
        session.idle_expires_at = now + IDLE_TIMEOUT
        self.db.commit()

        return {
            "ok": True,
            "session": session,
            "user": user,
        }

    # ------------------------------------------------------------------
    # Login / MFA
    # ------------------------------------------------------------------

    def login(self, email: str, password: str, device: Optional[dict] = None):
        """Authenticate user credentials. Creates an MFA challenge when MFA is on."""
        user = self.db.query(User).filter(User.email == email).first()
        if not user or not verify_password(password, user.password_hash):
            self._push_activity(
                "login_failed", "Failed sign-in attempt",
                "Invalid email or password", "danger", user_id=user.id if user else None,
            )
            return {
                "ok": False,
                "code": "INVALID_CREDENTIALS",
                "message": "Email or password is incorrect.",
            }

        if user.mfa_enabled:
            challenge = self._create_challenge(user)
            return {
                "ok": True,
                "stage": "mfa_required",
                "challenge": self._challenge_payload(challenge, user),
                "user": user,
            }

        return self._finalize_sign_in(user, "password", device)

    def verify_mfa(self, challenge_id: str, code: str, device: Optional[dict] = None):
        """Verify a TOTP code against the persisted challenge and its owning user."""
        challenge, error = self._load_challenge(challenge_id)
        if error:
            return error

        user = self.db.query(User).filter(User.id == challenge.user_id).first()
        if not user:
            return {"ok": False, "code": "NO_CHALLENGE", "message": "Account no longer available."}

        if not user.totp_secret or not verify_totp(user.totp_secret, code):
            challenge.attempts_remaining -= 1
            if challenge.attempts_remaining <= 0:
                challenge.consumed = True
                self.db.commit()
                self._push_activity(
                    "mfa_failed", "MFA challenge locked",
                    "Too many incorrect codes", "danger", user_id=user.id,
                )
                return {
                    "ok": False,
                    "code": "CHALLENGE_LOCKED",
                    "message": "Too many incorrect codes. Sign in again.",
                }
            self.db.commit()
            return {
                "ok": False,
                "code": "INVALID_CODE",
                "message": "Incorrect code.",
                "attempts_remaining": challenge.attempts_remaining,
            }

        # Success: consume the challenge and sign in
        challenge.consumed = True
        self.db.commit()
        self._push_activity("login", "Signed in (MFA)", "Authenticator app", "success", user_id=user.id)
        return self._finalize_sign_in(user, "mfa", device)

    def verify_recovery_code(self, challenge_id: str, code: str, device: Optional[dict] = None):
        """Verify a single-use recovery code tied to the challenge's user."""
        challenge, error = self._load_challenge(challenge_id)
        if error:
            return error

        user = self.db.query(User).filter(User.id == challenge.user_id).first()
        if not user:
            return {"ok": False, "code": "NO_CHALLENGE", "message": "Account no longer available."}

        recovery = (
            self.db.query(RecoveryCode)
            .filter(
                RecoveryCode.user_id == user.id,
                RecoveryCode.code == (code or "").strip().upper(),
                RecoveryCode.used == False,  # noqa: E712
            )
            .first()
        )
        if not recovery:
            return {
                "ok": False,
                "code": "INVALID_RECOVERY_CODE",
                "message": "That recovery code is invalid or has already been used.",
            }

        # Single use: mark consumed, invalidate all remaining challenges, sign in
        recovery.used = True
        recovery.used_at = _utcnow()
        challenge.consumed = True
        self.db.commit()
        self._push_activity(
            "recovery_code", "Signed in with recovery code",
            f"{recovery.code[:3]}••••• used", "warning", user_id=user.id,
        )
        return self._finalize_sign_in(user, "recovery", device)

    def resend_mfa(self, challenge_id: str):
        """Resend: issue a fresh challenge for the same user."""
        challenge, error = self._load_challenge(challenge_id, allow_expired=True)
        if error:
            return error

        user = self.db.query(User).filter(User.id == challenge.user_id).first()
        if not user:
            return {"ok": False, "code": "NO_CHALLENGE", "message": "No verification is pending. Sign in again."}

        # Invalidate the old challenge and issue a new one
        challenge.consumed = True
        self.db.commit()
        new_challenge = self._create_challenge(user)
        return {"ok": True, "challenge": self._challenge_payload(new_challenge, user)}

    def cancel_challenge(self, challenge_id: str):
        """Cancel a pending MFA challenge."""
        challenge = (
            self.db.query(MfaChallenge)
            .filter(MfaChallenge.id == challenge_id, MfaChallenge.consumed == False)  # noqa: E712
            .first()
        )
        if not challenge:
            return {"ok": False, "code": "NO_CHALLENGE", "message": "No verification is pending. Sign in again."}
        challenge.cancelled = True
        challenge.consumed = True
        self.db.commit()
        return {"ok": True}

    def _create_challenge(self, user: User) -> MfaChallenge:
        # Invalidate any prior live challenges for this user
        self.db.query(MfaChallenge).filter(
            MfaChallenge.user_id == user.id,
            MfaChallenge.consumed == False,  # noqa: E712
        ).update({"consumed": True}, synchronize_session=False)
        challenge = MfaChallenge(
            id=_new_id("CHL"),
            user_id=user.id,
            attempts_remaining=MFA_MAX_ATTEMPTS,
            issued_at=_utcnow(),
            expires_at=_utcnow() + MFA_CHALLENGE_TTL,
        )
        self.db.add(challenge)
        self.db.commit()
        self.db.refresh(challenge)
        return challenge

    def _load_challenge(self, challenge_id: str, allow_expired: bool = False):
        """Load a live (not consumed/cancelled/expired) challenge.

        Returns (challenge, None) on success or (None, error_dict) on failure.
        """
        challenge = self.db.query(MfaChallenge).filter(MfaChallenge.id == challenge_id).first()
        if not challenge or challenge.cancelled or challenge.consumed:
            return None, {"ok": False, "code": "NO_CHALLENGE", "message": "No verification is pending. Sign in again."}

        expires_at = challenge.expires_at if challenge.expires_at.tzinfo else challenge.expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= _utcnow() and not allow_expired:
            return None, {"ok": False, "code": "CHALLENGE_EXPIRED", "message": "This verification has expired. Sign in again."}
        if allow_expired and expires_at <= _utcnow():
            # Resend on an expired challenge: allowed — issues a fresh one
            return challenge, None

        return challenge, None

    @staticmethod
    def _challenge_payload(challenge: MfaChallenge, user: User) -> dict:
        local = user.email.split("@", 1)[0]
        masked = (local[0] + "*" * max(len(local) - 1, 1)) + "@" + user.email.split("@", 1)[1]
        return {
            "id": challenge.id,
            "user_id": challenge.user_id,
            "masked_destination": masked,
            "issued_at": challenge.issued_at,
            "expires_at": challenge.expires_at,
            "attempts_remaining": challenge.attempts_remaining,
        }

    # ------------------------------------------------------------------
    # Password reset flow
    # ------------------------------------------------------------------

    def request_password_reset(self, email: str):
        """Create a single-use reset token (30 min TTL). Always ok to prevent enumeration."""
        user = self.db.query(User).filter(User.email == email).first()
        if not user:
            return {
                "ok": True,
                "message": "If an account exists for that email, a password reset link has been sent.",
                "demo_token": None,
            }

        token = secrets.token_urlsafe(32)
        reset = PasswordResetToken(
            id=token,
            user_id=user.id,
            expires_at=_utcnow() + RESET_TOKEN_TTL,
        )
        self.db.add(reset)
        self.db.commit()

        self._push_activity(
            "password_reset_requested", "Password reset requested",
            self._mask_email(email), "info", user_id=user.id,
        )
        return {
            "ok": True,
            "message": "If an account exists for that email, a password reset link has been sent.",
            # Exposed only because this backend has no mail transport yet.
            # In production this goes out via email and is never in the response.
            "demo_token": token,
        }

    def validate_reset_token(self, token: str):
        """Validate a reset token against the database."""
        reset = self._get_reset_token(token)
        if not reset:
            expired = (
                self.db.query(PasswordResetToken)
                .filter(PasswordResetToken.id == token)
                .first()
            )
            code = "EXPIRED_TOKEN" if expired else "INVALID_TOKEN"
            message = "This reset link has expired." if expired else "This reset link is invalid."
            return {"ok": False, "valid": False, "code": code, "message": message}

        user = self.db.query(User).filter(User.id == reset.user_id).first()
        return {
            "ok": True,
            "valid": True,
            "email": self._mask_email(user.email) if user else None,
        }

    def reset_password(self, token: str, new_password: str):
        """Set a new password via a valid reset token. Revokes all sessions."""
        weak = validate_password_strength(new_password)
        if weak:
            return {"ok": False, "code": "WEAK_PASSWORD", "message": weak}

        reset = self._get_reset_token(token)
        if not reset:
            return {"ok": False, "code": "INVALID_TOKEN", "message": "This reset link is invalid or expired."}

        user = self.db.query(User).filter(User.id == reset.user_id).first()
        if not user:
            return {"ok": False, "code": "INVALID_TOKEN", "message": "This reset link is invalid or expired."}

        user.password_hash = get_password_hash(new_password)
        user.password_updated_at = _utcnow()
        reset.used = True
        reset.used_at = _utcnow()

        # Revoke every session for this user — password change invalidates them
        revoked = (
            self.db.query(SessionModel)
            .filter(SessionModel.user_id == user.id)
            .delete(synchronize_session=False)
        )
        self.db.commit()

        self._push_activity(
            "password_reset", "Password reset via link",
            f"{revoked} session(s) revoked", "warning", user_id=user.id,
        )
        return {"ok": True}

    def _get_reset_token(self, token: str) -> Optional[PasswordResetToken]:
        """Return a valid (unused, unexpired) reset token or None."""
        if not token:
            return None
        reset = (
            self.db.query(PasswordResetToken)
            .filter(PasswordResetToken.id == token, PasswordResetToken.used == False)  # noqa: E712
            .first()
        )
        if not reset:
            return None
        expires_at = reset.expires_at if reset.expires_at.tzinfo else reset.expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= _utcnow():
            return None
        return reset

    # ------------------------------------------------------------------
    # Authenticated password change
    # ------------------------------------------------------------------

    def change_password(self, user_id: str, current_password: str, new_password: str):
        """Change password for the authenticated user after verifying the current one."""
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found. Sign in again."}

        if not verify_password(current_password, user.password_hash):
            self._push_activity(
                "password_failed", "Password change rejected",
                "Current password did not match", "warning", user_id=user.id,
            )
            return {"ok": False, "code": "INVALID_CURRENT_PASSWORD", "message": "Current password is incorrect."}

        weak = validate_password_strength(new_password)
        if weak:
            return {"ok": False, "code": "WEAK_PASSWORD", "message": weak}

        user.password_hash = get_password_hash(new_password)
        user.password_updated_at = _utcnow()
        self.db.commit()
        self._push_activity(
            "password", "Password updated",
            "Account password changed by owner", "info", user_id=user.id,
        )
        return {"ok": True}

    # ------------------------------------------------------------------
    # Session lifecycle
    # ------------------------------------------------------------------

    def logout(self, session_id: str):
        """Logout a session."""
        session = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if session:
            self.db.delete(session)
            self.db.commit()
            self._push_activity(
                "logout", "Signed out", session.device_label or "This device",
                "info", user_id=session.user_id,
            )
        return {"ok": True}

    def expire_session(self, session_id: str, reason: str = "simulated"):
        """Expire a session (idle / absolute timeout / simulated)."""
        session = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if session:
            self.db.delete(session)
            self.db.commit()
            label = {
                "idle": "Session expired (inactivity)",
                "absolute": "Session expired (maximum lifetime)",
            }.get(reason, "Session expired")
            self._push_activity(
                "session_expired", label,
                session.device_label or "This device", "warning", user_id=session.user_id,
            )
        return {"ok": True}

    def touch_session(self, session_id: str):
        """Extend idle expiry (throttled to once per 5s by the frontend)."""
        session = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if not session:
            return {"ok": False}
        now = _utcnow()
        session.last_active_at = now
        session.idle_expires_at = now + IDLE_TIMEOUT
        self.db.commit()
        return {"ok": True}

    def get_session_policy(self):
        """Get session TTL policy."""
        return {
            "absolute_timeout_ms": int(ABSOLUTE_TIMEOUT.total_seconds() * 1000),
            "idle_timeout_ms": int(IDLE_TIMEOUT.total_seconds() * 1000),
            "activity_throttle_ms": 5000,
        }

    # ------------------------------------------------------------------
    # Session listing / revocation
    # ------------------------------------------------------------------

    def list_sessions(self, user_id: str, current_session_id: Optional[str] = None):
        """List all sessions for the user."""
        sessions = (
            self.db.query(SessionModel)
            .filter(SessionModel.user_id == user_id)
            .order_by(SessionModel.last_active_at.desc())
            .all()
        )
        return {
            "sessions": [
                {
                    "id": s.id,
                    "device_label": s.device_label or "Unknown device",
                    "browser": s.browser or "Unknown",
                    "os": s.os or "Unknown",
                    "device_type": s.device_type or "desktop",
                    "location": s.location or "-",
                    "ip": s.ip or "-",
                    "issued_at": s.issued_at,
                    "last_active_at": s.last_active_at,
                    "is_current": s.id == current_session_id,
                }
                for s in sessions
            ]
        }

    def revoke_session(self, user_id: str, target_session_id: str, current_session_id: Optional[str] = None):
        """Revoke a specific session owned by the user."""
        target = (
            self.db.query(SessionModel)
            .filter(SessionModel.id == target_session_id, SessionModel.user_id == user_id)
            .first()
        )
        if not target:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found."}
        self.db.delete(target)
        self.db.commit()
        self._push_activity(
            "session_revoked", "Session revoked",
            f"{target.device_label or 'Device'} · {target.location or ''}".strip(),
            "warning", user_id=user_id,
        )
        return {
            "ok": True,
            "revoked_current": target_session_id == current_session_id,
            "revoked_count": 1,
        }

    def revoke_other_sessions(self, user_id: str, current_session_id: Optional[str] = None):
        """Revoke all sessions except the requesting one."""
        query = self.db.query(SessionModel).filter(SessionModel.user_id == user_id)
        if current_session_id:
            query = query.filter(SessionModel.id != current_session_id)
        revoked_count = query.delete(synchronize_session=False)
        self.db.commit()
        if revoked_count > 0:
            self._push_activity(
                "session_revoked", "Signed out of other sessions",
                f"{revoked_count} session(s) revoked", "warning", user_id=user_id,
            )
        return {"ok": True, "revoked_count": revoked_count}

    # ------------------------------------------------------------------
    # Read-only metadata
    # ------------------------------------------------------------------

    def get_last_login(self, user_id: str):
        """Get last + previous login metadata, scoped to the user."""
        sessions = (
            self.db.query(SessionModel)
            .filter(SessionModel.user_id == user_id)
            .order_by(SessionModel.issued_at.desc())
            .limit(2)
            .all()
        )
        if not sessions:
            return {"last_login_at": None, "last_login_device": None, "previous_login": None}
        last = sessions[0]
        previous = sessions[1] if len(sessions) > 1 else None
        return {
            "last_login_at": last.issued_at,
            "last_login_device": last.device_label or "Unknown device",
            "previous_login": (
                {"at": previous.issued_at, "device": previous.device_label or "Unknown device"}
                if previous
                else None
            ),
        }

    def get_security_activity(self, user_id: Optional[str] = None, limit: int = 60):
        """Get security activity events (newest first), scoped to user when provided."""
        query = self.db.query(SecurityActivity)
        if user_id:
            query = query.filter(SecurityActivity.user_id == user_id)
        activities = query.order_by(SecurityActivity.at.desc()).limit(limit).all()
        return {
            "activity": [
                {
                    "id": a.id,
                    "type": a.type,
                    "label": a.label,
                    "detail": a.detail,
                    "tone": a.tone,
                    "at": a.at,
                }
                for a in activities
            ]
        }

    def get_mfa_state(self, user_id: str):
        """Get MFA enabled state and unused recovery-code count from the DB."""
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"mfa_enabled": False, "recovery_codes_remaining": 0}
        remaining = (
            self.db.query(RecoveryCode)
            .filter(RecoveryCode.user_id == user_id, RecoveryCode.used == False)  # noqa: E712
            .count()
        )
        return {"mfa_enabled": bool(user.mfa_enabled), "recovery_codes_remaining": remaining}

    def get_password_updated_at(self, user_id: str):
        """Get the timestamp of the user's last password change from the DB."""
        user = self.db.query(User).filter(User.id == user_id).first()
        return {"password_updated_at": user.password_updated_at if user else None}

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _finalize_sign_in(self, user: User, method: str, device: Optional[dict] = None):
        """Finalize sign-in: create a session, record activity, return the response."""
        now = _utcnow()
        device = device or {}
        session = SessionModel(
            id=_new_id("SES"),
            user_id=user.id,
            email=user.email,
            issued_at=now,
            expires_at=now + ABSOLUTE_TIMEOUT,
            idle_expires_at=now + IDLE_TIMEOUT,
            last_active_at=now,
            device_label=device.get("label", "Unknown device"),
            browser=device.get("browser", "Unknown"),
            os=device.get("os", "Unknown"),
            device_type=device.get("device_type", "desktop"),
            location=device.get("location", "-"),
            ip=device.get("ip", "-"),
            is_demo_seed=False,
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)

        self._push_activity(
            "login", f"Signed in ({method})",
            session.device_label, "success", user_id=user.id,
        )

        return {
            "ok": True,
            "stage": "authenticated",
            "session": session,
            "user": user,
        }

    def _push_activity(
        self, type_: str, label: str, detail: str, tone: str,
        user_id: Optional[str] = None,
    ):
        """Append a security activity event with a collision-safe ID."""
        activity = SecurityActivity(
            id=_new_id("ACT"),
            user_id=user_id,
            type=type_,
            label=label,
            detail=detail,
            tone=tone,
            at=_utcnow(),
        )
        self.db.add(activity)
        self.db.commit()

    @staticmethod
    def _mask_email(email: str) -> str:
        """Mask email for display."""
        if "@" not in email:
            return email
        local, domain = email.split("@", 1)
        masked = local[0] + "*" * (len(local) - 1) if len(local) > 1 else "*"
        return f"{masked}@{domain}"
