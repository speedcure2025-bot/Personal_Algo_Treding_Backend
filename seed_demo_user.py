"""Seed the demo owner account.

Usage:
    python seed_demo_user.py

Creates (or updates) the single owner account the app authenticates:
    owner@algocontrol.demo / AlgoControl#2026

MFA is intentionally left disabled — enable it through
POST /api/v1/security/mfa/begin-setup + confirm-setup, which generates a
real TOTP secret and 10 single-use recovery codes.
"""

from app.core.security import get_password_hash
from app.db.session import init_db, SessionLocal
from app.models.user import User

OWNER_EMAIL = "owner@algocontrol.demo"
OWNER_PASSWORD = "AlgoControl#2026"
OWNER_NAME = "Arjun Mehta"


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == OWNER_EMAIL).first()
        if user:
            print(f"Owner already exists: {user.id} ({user.email})")
            return

        user = User(
            email=OWNER_EMAIL,
            password_hash=get_password_hash(OWNER_PASSWORD),
            display_name=OWNER_NAME,
            initials="AM",
            mfa_enabled=False,
            totp_secret=None,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        print(f"Seeded owner: {user.id} ({user.email})")
        print(f"Password: {OWNER_PASSWORD}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
