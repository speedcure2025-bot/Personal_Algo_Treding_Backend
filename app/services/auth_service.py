"""Authentication service - business logic for auth endpoints."""

from datetime import datetime, timedelta, timezone
from typing import List, Optional

from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    verify_password,
)
from app.models.session import Session as SessionModel
from app.models.user import User
from app.models.security_activity import SecurityActivity


class AuthService:
    def __init__(self, db: Session):
        self.db = db

    def restore_session(self, session_id: Optional[str] = None):
        """Restore an existing session."""
        if not session_id:
            return {"ok": False, "reason": "NO_SESSION"}

        session = (
            self.db.query(SessionModel)
            .filter(SessionModel.id == session_id)
            .first()
        )
        if not session:
            return {"ok": False, "reason": "NO_SESSION"}

        now = datetime.now(timezone.utc)
        if session.expires_at <= now or session.idle_expires_at <= now:
            return {"ok": False, "reason": "EXPIRED"}

        user = self.db.query(User).filter(User.id == session.user_id).first()
        if not user:
            return {"ok": False, "reason": "NO_USER"}

        return {
            "ok": True,
            "session": session,
            "user": user,
        }

    def login(self, email: str, password: str):
        """Authenticate user credentials."""
        user = self.db.query(User).filter(User.email == email).first()
        if not user or not verify_password(password, user.password_hash):
            self._push_activity("login_failed", "Failed sign-in attempt", "Invalid email or password", "danger")
            return {
                "ok": False,
                "code": "INVALID_CREDENTIALS",
                "message": "Email or password is incorrect.",
            }

        if user.mfa_enabled:
            challenge_id = f"CHL-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            challenge = {
                "id": challenge_id,
                "user_id": user.id,
                "masked_destination": self._mask_email(email),
                "issued_at": datetime.now(timezone.utc),
                "expires_at": datetime.now(timezone.utc) + timedelta(minutes=5),
                "attempts_remaining": 5,
            }
            return {
                "ok": True,
                "stage": "mfa_required",
                "challenge": challenge,
                "user": user,
            }

        return self._finalize_sign_in(user, "password")

    def verify_mfa(self, challenge_id: str, code: str):
        """Verify MFA code."""
        # In production, verify against stored challenge. Here we accept demo code.
        if code == "482913":
            user = self.db.query(User).filter(User.mfa_enabled == True).first()  # noqa: E712
            if not user:
                return {"ok": False, "code": "NO_CHALLENGE", "message": "Account no longer available."}
            return self._finalize_sign_in(user, "mfa")

        return {
            "ok": False,
            "code": "INVALID_CODE",
            "message": "Incorrect code.",
        }

    def verify_recovery_code(self, challenge_id: str, code: str):
        """Verify recovery code."""
        # Demo: accept known recovery codes
        valid_codes = [
            "AC-2F7KQ-9MX4D", "AC-7QH3P-K2LVN", "AC-9RTW5-B8YCJ",
            "AC-4NLD8-S6GEA", "AC-6KPU2-H3FQM", "AC-3VXE7-R9TKZ",
            "AC-8BYS4-W1NCJ", "AC-5MGQ9-D4LHP", "AC-1HZT6-Y7AER", "AC-2CWN3-X5UKM",
        ]
        if code.upper() in valid_codes:
            user = self.db.query(User).filter(User.mfa_enabled == True).first()  # noqa: E712
            if not user:
                return {"ok": False, "code": "NO_CHALLENGE", "message": "Account no longer available."}
            return self._finalize_sign_in(user, "recovery")

        return {
            "ok": False,
            "code": "INVALID_RECOVERY_CODE",
            "message": "That recovery code is invalid or has already been used.",
        }

    def resend_mfa(self, challenge_id: str):
        """Resend MFA challenge."""
        user = self.db.query(User).filter(User.mfa_enabled == True).first()  # noqa: E712
        if not user:
            return {"ok": False, "code": "NO_CHALLENGE", "message": "No verification is pending. Sign in again."}

        challenge = {
            "id": f"CHL-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "user_id": user.id,
            "masked_destination": self._mask_email(user.email),
            "issued_at": datetime.now(timezone.utc),
            "expires_at": datetime.now(timezone.utc) + timedelta(minutes=5),
            "attempts_remaining": 5,
        }
        return {"ok": True, "challenge": challenge}

    def cancel_challenge(self, challenge_id: str):
        """Cancel a pending MFA challenge."""
        return {"ok": True}

    def request_password_reset(self, email: str):
        """Request password reset (generic response, no user enumeration)."""
        user = self.db.query(User).filter(User.email == email).first()
        demo_token = None
        if user:
            demo_token = f"RST-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            self._push_activity(
                "password_reset_requested",
                "Password reset requested",
                self._mask_email(email),
                "info",
            )
        return {
            "ok": True,
            "message": "If an account exists for that email, a password reset link has been sent.",
            "demo_token": demo_token,
        }

    def validate_reset_token(self, token: str):
        """Validate a reset token."""
        if token in ("expired-demo-token",):
            return {"ok": False, "valid": False, "code": "EXPIRED_TOKEN", "message": "This reset link has expired."}
        if token in ("invalid-demo-token",):
            return {"ok": False, "valid": False, "code": "INVALID_TOKEN", "message": "This reset link is invalid."}
        return {"ok": True, "valid": True, "email": None}

    def reset_password(self, token: str, new_password: str):
        """Reset password via token."""
        # Demo: accept any valid-format token
        if token in ("expired-demo-token", "invalid-demo-token"):
            return {"ok": False, "code": "INVALID_TOKEN", "message": "This reset link is invalid."}
        return {"ok": True}

    def change_password(self, session_id: str, current_password: str, new_password: str):
        """Change password with current password verification."""
        session = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if not session:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found. Sign in again."}

        user = self.db.query(User).filter(User.id == session.user_id).first()
        if not user:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found. Sign in again."}

        if not verify_password(current_password, user.password_hash):
            self._push_activity("password_failed", "Password change rejected", "Current password did not match", "warning")
            return {"ok": False, "code": "INVALID_CURRENT_PASSWORD", "message": "Current password is incorrect."}

        user.password_hash = get_password_hash(new_password)
        user.password_updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self._push_activity("password", "Password updated", "Account password changed by owner", "info")
        return {"ok": True}

    def logout(self, session_id: str):
        """Logout a session."""
        session = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if session:
            self.db.delete(session)
            self.db.commit()
            self._push_activity("logout", "Signed out", session.device_label or "This device", "info")
        return {"ok": True}

    def expire_session(self, session_id: str, reason: str = "simulated"):
        """Expire a session."""
        session = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if session:
            self.db.delete(session)
            self.db.commit()
            label = (
                "Session expired (inactivity)"
                if reason == "idle"
                else "Session expired (maximum lifetime)"
                if reason == "absolute"
                else "Session expired (simulated)"
            )
            self._push_activity("session_expired", label, session.device_label or "This device", "warning")
        return {"ok": True}

    def touch_session(self, session_id: str):
        """Extend idle expiry."""
        session = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if not session:
            return {"ok": False}
        session.last_active_at = datetime.now(timezone.utc)
        session.idle_expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
        self.db.commit()
        return {"ok": True}

    def get_session_policy(self):
        """Get session TTL policy."""
        return {
            "absolute_timeout_ms": 8 * 60 * 60 * 1000,
            "idle_timeout_ms": 30 * 60 * 1000,
            "activity_throttle_ms": 5000,
        }

    def list_sessions(self, session_id: str):
        """List all sessions for the user."""
        current = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
        user_id = current.user_id if current else None
        query = self.db.query(SessionModel)
        if user_id:
            query = query.filter(SessionModel.user_id == user_id)
        sessions = query.order_by(SessionModel.last_active_at.desc()).all()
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
                    "is_current": s.id == session_id,
                }
                for s in sessions
            ]
        }

    def revoke_session(self, session_id: str, target_session_id: str):
        """Revoke a specific session."""
        target = self.db.query(SessionModel).filter(SessionModel.id == target_session_id).first()
        if not target:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found."}
        self.db.delete(target)
        self.db.commit()
        self._push_activity(
            "session_revoked",
            "Session revoked",
            f"{target.device_label or 'Device'} · {target.location or ''}".strip(),
            "warning",
        )
        return {"ok": True, "revoked_current": target_session_id == session_id, "revoked_count": 1}

    def revoke_other_sessions(self, session_id: str):
        """Revoke all sessions except current."""
        current = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
        query = self.db.query(SessionModel)
        if current:
            query = query.filter(SessionModel.id != session_id, SessionModel.user_id == current.user_id)
        else:
            query = query.filter(SessionModel.id != session_id)
        revoked_count = query.delete()
        self.db.commit()
        if revoked_count > 0:
            self._push_activity(
                "session_revoked",
                "Signed out of other sessions",
                f"{revoked_count} session(s) revoked",
                "warning",
            )
        return {"ok": True, "revoked_count": revoked_count}

    def get_last_login(self):
        """Get last login metadata."""
        session = (
            self.db.query(SessionModel)
            .order_by(SessionModel.last_active_at.desc())
            .first()
        )
        if not session:
            return {"last_login_at": None, "last_login_device": None, "previous_login": None}
        return {
            "last_login_at": session.last_active_at,
            "last_login_device": session.device_label or "Unknown device",
            "previous_login": None,
        }

    def get_security_activity(self):
        """Get security activity events."""
        activities = (
            self.db.query(SecurityActivity)
            .order_by(SecurityActivity.at.desc())
            .limit(60)
            .all()
        )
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

    def _finalize_sign_in(self, user: User, method: str):
        """Finalize sign-in: create session, return authenticated response."""
        session_id = f"SES-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        now = datetime.now(timezone.utc)
        session = SessionModel(
            id=session_id,
            user_id=user.id,
            email=user.email,
            issued_at=now,
            expires_at=now + timedelta(hours=8),
            idle_expires_at=now + timedelta(minutes=30),
            last_active_at=now,
            device_label="This device",
            browser="Unknown",
            os="Unknown",
            device_type="desktop",
            location="Current session",
            ip="Current session",
            is_demo_seed=False,
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)

        self._push_activity("login", "Signed in", session.device_label, "success")

        return {
            "ok": True,
            "stage": "authenticated",
            "session": session,
            "user": user,
        }

    def _push_activity(self, type_: str, label: str, detail: str, tone: str):
        """Push a security activity event."""
        activity = SecurityActivity(
            id=f"ACT-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            type=type_,
            label=label,
            detail=detail,
            tone=tone,
            at=datetime.now(timezone.utc),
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
