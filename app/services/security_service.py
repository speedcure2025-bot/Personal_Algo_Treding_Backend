"""Account security service - business logic for security endpoints."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.security_activity import SecurityActivity
from app.models.session import Session as SessionModel
from app.models.user import User


class SecurityService:
    def __init__(self, db: Session):
        self.db = db

    def get_security_overview(self, session_id: str):
        """Get security overview."""
        mfa_enabled = self.db.query(User).filter(User.mfa_enabled == True).first() is not None  # noqa: E712
        sessions = self.db.query(SessionModel).all()
        activities = (
            self.db.query(SecurityActivity)
            .order_by(SecurityActivity.at.desc())
            .limit(50)
            .all()
        )

        return {
            "ok": True,
            "overview": {
                "mfa_enabled": mfa_enabled,
                "recovery_codes_remaining": 10,
                "recovery_codes_total": 10,
                "last_login_at": None,
                "last_login_device": None,
                "previous_login": None,
                "password_updated_at": None,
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
            },
        }

    def change_password(self, session_id: str, current_password: str, new_password: str):
        """Change password."""
        session = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if not session:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found."}

        user = self.db.query(User).filter(User.id == session.user_id).first()
        if not user:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found."}

        from app.core.security import verify_password, get_password_hash

        if not verify_password(current_password, user.password_hash):
            return {"ok": False, "code": "INVALID_CURRENT_PASSWORD", "message": "Current password is incorrect."}

        user.password_hash = get_password_hash(new_password)
        user.password_updated_at = datetime.now(timezone.utc)
        self.db.commit()

        return {
            "ok": True,
            "overview": self.get_security_overview(session_id)["overview"],
        }

    def begin_mfa_setup(self, session_id: str):
        """Begin MFA setup."""
        return {
            "ok": True,
            "setup": {
                "secret": "JBSWY3DPEHPK3PXPDEMO",
                "otpauth_url": "otpauth://totp/AlgoControl:owner@algocontrol.demo?secret=JBSWY3DPEHPK3PXPDEMO&issuer=AlgoControl",
                "demo_code": "482913",
                "issued_at": datetime.now(timezone.utc).isoformat(),
            },
        }

    def confirm_mfa_setup(self, session_id: str, code: str):
        """Confirm MFA setup."""
        if code != "482913":
            return {"ok": False, "code": "INVALID_CODE", "message": "That code does not match the demo authenticator."}

        user = self.db.query(User).filter(User.mfa_enabled == True).first()  # noqa: E712
        if user:
            user.mfa_enabled = True
            self.db.commit()

        return {
            "ok": True,
            "recovery_codes": [{"code": f"AC-{i}", "used": False} for i in range(10)],
            "overview": self.get_security_overview(session_id)["overview"],
        }

    def disable_mfa(self, session_id: str):
        """Disable MFA."""
        user = self.db.query(User).filter(User.mfa_enabled == True).first()  # noqa: E712
        if user:
            user.mfa_enabled = False
            self.db.commit()
        return {
            "ok": True,
            "overview": self.get_security_overview(session_id)["overview"],
        }

    def regenerate_recovery_codes(self, session_id: str):
        """Regenerate recovery codes."""
        return {
            "ok": True,
            "recovery_codes": [{"code": f"AC-{i}", "used": False} for i in range(10)],
            "overview": self.get_security_overview(session_id)["overview"],
        }

    def reveal_recovery_codes(self, session_id: str):
        """Reveal recovery codes (demo only)."""
        return {"ok": True, "recovery_codes": ["AC-2F7KQ-9MX4D", "AC-7QH3P-K2LVN"]}

    def revoke_session(self, session_id: str, target_session_id: str):
        """Revoke a session."""
        target = self.db.query(SessionModel).filter(SessionModel.id == target_session_id).first()
        if not target:
            return {"ok": False, "code": "SESSION_NOT_FOUND", "message": "Session not found."}
        self.db.delete(target)
        self.db.commit()
        return {
            "ok": True,
            "revoked_current": target_session_id == session_id,
            "revoked_count": 1,
            "overview": self.get_security_overview(session_id)["overview"],
        }

    def revoke_other_sessions(self, session_id: str):
        """Revoke all other sessions."""
        revoked_count = (
            self.db.query(SessionModel)
            .filter(SessionModel.id != session_id)
            .delete()
        )
        self.db.commit()
        return {
            "ok": True,
            "revoked_count": revoked_count,
            "overview": self.get_security_overview(session_id)["overview"],
        }

    def get_activity_timeline(self):
        """Get activity timeline."""
        activities = (
            self.db.query(SecurityActivity)
            .order_by(SecurityActivity.at.desc())
            .limit(60)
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
        """Simulate session expiry (demo only)."""
        return {"ok": True}

    def logout(self, session_id: str):
        """Logout from security settings."""
        session = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if session:
            self.db.delete(session)
            self.db.commit()
        return {"ok": True}
