"""Account security service - business logic for security endpoints.

All logic is backed by the database: TOTP secrets are generated and
stored per user, recovery codes are persisted single-use rows, and the
overview aggregates real data for the requesting user only.
"""

import secrets
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core.security import (
    generate_recovery_code,
    generate_totp_secret,
    verify_totp,
)
from app.models.recovery_code import RecoveryCode
from app.models.security_activity import SecurityActivity
from app.models.session import Session as SessionModel
from app.models.user import User

RECOVERY_CODE_COUNT = 10


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_id(prefix: str) -> str:
    return f"{prefix}-{secrets.token_hex(8).upper()}"


class SecurityService:
    def __init__(self, db: Session):
        self.db = db

    def _get_user(self, user_id: str) -> Optional[User]:
        return self.db.query(User).filter(User.id == user_id).first()

    def _build_overview(self, user_id: str, current_session_id: Optional[str] = None) -> dict:
        """Build the SecurityOverview dict for a user."""
        user = self._get_user(user_id)
        if not user:
            return {}

        sessions = (
            self.db.query(SessionModel)
            .filter(SessionModel.user_id == user_id)
            .order_by(SessionModel.last_active_at.desc())
            .all()
        )
        activities = (
            self.db.query(SecurityActivity)
            .filter(SecurityActivity.user_id == user_id)
            .order_by(SecurityActivity.at.desc())
            .limit(50)
            .all()
        )
        recovery_remaining = (
            self.db.query(RecoveryCode)
            .filter(RecoveryCode.user_id == user_id, RecoveryCode.used == False)  # noqa: E712
            .count()
        )

        last = sessions[0] if sessions else None
        previous = sessions[1] if len(sessions) > 1 else None

        return {
            "mfa_enabled": bool(user.mfa_enabled),
            "recovery_codes_remaining": recovery_remaining,
            "recovery_codes_total": RECOVERY_CODE_COUNT if user.mfa_enabled else 0,
            "last_login_at": last.issued_at if last else None,
            "last_login_device": (last.device_label or "Unknown device") if last else None,
            "previous_login": (
                {"at": previous.issued_at, "device": previous.device_label or "Unknown device"}
                if previous
                else None
            ),
            "password_updated_at": user.password_updated_at,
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
            ],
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
            ],
        }

    # ------------------------------------------------------------------
    # Overview
    # ------------------------------------------------------------------

    def get_security_overview(self, user_id: str, current_session_id: Optional[str] = None):
        """Get the full security overview, scoped to the requesting user."""
        user = self._get_user(user_id)
        if not user:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found. Sign in again."}
        return {"ok": True, "overview": self._build_overview(user_id, current_session_id)}

    # ------------------------------------------------------------------
    # Password change
    # ------------------------------------------------------------------

    def change_password(
        self, user_id: str, current_password: str, new_password: str,
        current_session_id: Optional[str] = None
    ):
        """Change password for the authenticated user."""
        user = self._get_user(user_id)
        if not user:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found. Sign in again."}

        from app.core.security import get_password_hash, validate_password_strength, verify_password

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

        # Keep only the current session; revoke all others.
        self.db.query(SessionModel).filter(
            SessionModel.user_id == user_id,
            SessionModel.id != current_session_id,
        ).delete(synchronize_session=False)
        self.db.commit()

        self._push_activity(
            "password", "Password updated", "Account password changed by owner",
            "info", user_id=user.id,
        )
        return {"ok": True, "overview": self._build_overview(user_id, current_session_id)}

    # ------------------------------------------------------------------
    # MFA setup / disable
    # ------------------------------------------------------------------

    def begin_mfa_setup(self, user_id: str):
        """Generate a fresh TOTP secret for the user (committed on confirm)."""
        user = self._get_user(user_id)
        if not user:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found. Sign in again."}

        secret = generate_totp_secret()
        user.totp_secret = secret
        self.db.commit()

        otpauth_url = (
            f"otpauth://totp/AlgoControl:{user.email}"
            f"?secret={secret}&issuer=AlgoControl"
        )
        return {
            "ok": True,
            "setup": {
                "secret": secret,
                "otpauthUrl": otpauth_url,
                "issuedAt": _utcnow(),
            },
        }

    def confirm_mfa_setup(self, user_id: str, code: str, current_session_id: Optional[str] = None):
        """Confirm MFA: verify TOTP code, enable MFA, issue fresh recovery codes."""
        user = self._get_user(user_id)
        if not user:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found. Sign in again."}
        if not user.totp_secret:
            return {"ok": False, "code": "NO_SETUP", "message": "Begin MFA setup first."}

        if not verify_totp(user.totp_secret, code):
            self._push_activity(
                "mfa_failed", "MFA setup rejected", "Incorrect authenticator code",
                "danger", user_id=user.id,
            )
            return {"ok": False, "code": "INVALID_CODE", "message": "The code does not match. Check your authenticator app."}

        user.mfa_enabled = True
        codes = self._issue_recovery_codes(user.id)
        self.db.commit()

        self._push_activity(
            "mfa_enabled", "Two-step verification enabled",
            "Authenticator app · new recovery codes issued", "success", user_id=user.id,
        )
        return {
            "ok": True,
            "recovery_codes": [{"code": c.code, "used": c.used} for c in codes],
            "overview": self._build_overview(user_id, current_session_id),
        }

    def disable_mfa(self, user_id: str, current_session_id: Optional[str] = None):
        """Disable MFA and destroy the secret + recovery codes."""
        user = self._get_user(user_id)
        if not user:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found. Sign in again."}

        user.mfa_enabled = False
        user.totp_secret = None
        self.db.query(RecoveryCode).filter(RecoveryCode.user_id == user_id).delete(
            synchronize_session=False
        )
        self.db.commit()
        self._push_activity("mfa_disabled", "Two-step verification disabled", "", "warning", user_id=user.id)
        return {"ok": True, "overview": self._build_overview(user_id, current_session_id)}

    # ------------------------------------------------------------------
    # Recovery codes
    # ------------------------------------------------------------------

    def regenerate_recovery_codes(self, user_id: str, current_session_id: Optional[str] = None):
        """Invalidate all existing codes and issue a fresh set (MFA required)."""
        user = self._get_user(user_id)
        if not user:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found. Sign in again."}
        if not user.mfa_enabled:
            return {"ok": False, "code": "MFA_DISABLED", "message": "Enable two-step verification first."}

        codes = self._issue_recovery_codes(user_id, replace=True)
        self.db.commit()
        self._push_activity(
            "recovery_regenerated", "Recovery codes regenerated",
            f"{len(codes)} new codes issued", "warning", user_id=user.id,
        )
        return {
            "ok": True,
            "recovery_codes": [{"code": c.code, "used": c.used} for c in codes],
            "overview": self._build_overview(user_id, current_session_id),
        }

    def reveal_recovery_codes(self, user_id: str):
        """List the user's current (unused) recovery codes.

        Only available when ENVIRONMENT != production (guard in endpoint layer).
        """
        codes = (
            self.db.query(RecoveryCode)
            .filter(RecoveryCode.user_id == user_id, RecoveryCode.used == False)  # noqa: E712
            .all()
        )
        return {"ok": True, "recovery_codes": [c.code for c in codes]}

    def _issue_recovery_codes(self, user_id: str, replace: bool = False):
        """Create RECOVERY_CODE_COUNT single-use codes for the user."""
        if replace:
            self.db.query(RecoveryCode).filter(RecoveryCode.user_id == user_id).delete(
                synchronize_session=False
            )
        rows = [
            RecoveryCode(
                id=_new_id("RC"),
                user_id=user_id,
                code=generate_recovery_code(),
            )
            for _ in range(RECOVERY_CODE_COUNT)
        ]
        self.db.add_all(rows)
        self.db.flush()
        return rows

    # ------------------------------------------------------------------
    # Session revocation
    # ------------------------------------------------------------------

    def revoke_session(self, user_id: str, target_session_id: str, current_session_id: Optional[str] = None):
        """Revoke a session owned by the user."""
        target = (
            self.db.query(SessionModel)
            .filter(SessionModel.id == target_session_id, SessionModel.user_id == user_id)
            .first()
        )
        if not target:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found."}
        # Capture fields before the ORM object is expired by delete.
        device_label = target.device_label or "Device"
        location = target.location or ""
        self.db.delete(target)
        self.db.commit()
        self._push_activity(
            "session_revoked", "Session revoked",
            f"{device_label} · {location}".strip(" ·"),
            "warning", user_id=user_id,
        )
        return {
            "ok": True,
            "revoked_current": target_session_id == current_session_id,
            "revoked_count": 1,
            "overview": self._build_overview(user_id, current_session_id),
        }

    def revoke_other_sessions(self, user_id: str, current_session_id: Optional[str] = None):
        """Revoke all of the user's sessions except the requesting one."""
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
        return {
            "ok": True,
            "revoked_count": revoked_count,
            "overview": self._build_overview(user_id, current_session_id),
        }

    # ------------------------------------------------------------------
    # Activity timeline / demo expiry
    # ------------------------------------------------------------------

    def get_activity_timeline(self, user_id: str, limit: int = 60):
        """Get the security activity timeline for a user (newest first)."""
        activities = (
            self.db.query(SecurityActivity)
            .filter(SecurityActivity.user_id == user_id)
            .order_by(SecurityActivity.at.desc())
            .limit(limit)
            .all()
        )
        return {
            "ok": True,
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
            ],
        }

    def simulate_session_expiry(self, session_id: str):
        """Force-expire a session (demo/ops control)."""
        session = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if not session:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found."}
        # Capture fields before the ORM object is expired by delete.
        user_id = session.user_id
        device_label = session.device_label or "This device"
        self.db.delete(session)
        self.db.commit()
        self._push_activity(
            "session_expired", "Session expired (simulated)",
            device_label, "warning", user_id=user_id,
        )
        return {"ok": True}

    def logout(self, session_id: str):
        """Sign out from security settings."""
        session = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if session:
            # Capture fields before the ORM object is expired by delete.
            user_id = session.user_id
            device = session.device_label or "This device"
            self.db.delete(session)
            self.db.commit()
            self._push_activity("logout", "Signed out", device, "info", user_id=user_id)
        return {"ok": True}

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _push_activity(self, type_: str, label: str, detail: str, tone: str, user_id: Optional[str] = None):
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
