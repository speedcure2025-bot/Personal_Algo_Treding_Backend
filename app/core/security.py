"""Security utilities: password hashing, JWT tokens, TOTP (RFC 6238)."""

import base64
import hashlib
import hmac
import secrets
import struct
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Union

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

TOTP_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
TOTP_PERIOD = 30  # seconds
TOTP_DIGITS = 6
TOTP_WINDOW = 1  # accept codes from ±1 period (±30s clock drift)


def generate_totp_secret(length: int = 32) -> str:
    """Generate a random base32 TOTP secret."""
    return "".join(secrets.choice(TOTP_ALPHABET) for _ in range(length))


def _totp_at(secret: str, counter: int) -> str:
    """Compute the 6-digit TOTP code for a time counter."""
    # Pad base32 secret to a valid length, then decode
    padded = secret.upper().rstrip("=")
    padded += "=" * ((8 - len(padded) % 8) % 8)
    key = base64.b32decode(padded)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code = (struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % (10**TOTP_DIGITS)
    return f"{code:0{TOTP_DIGITS}d}"


def verify_totp(secret: str, code: str, window: int = TOTP_WINDOW) -> bool:
    """Verify a TOTP code against a secret, allowing clock drift of ±window periods."""
    if not secret or not code or not code.strip().isdigit():
        return False
    code = code.strip()
    counter = int(time.time()) // TOTP_PERIOD
    for drift in range(-window, window + 1):
        if hmac.compare_digest(_totp_at(secret, counter + drift), code):
            return True
    return False


def generate_recovery_code() -> str:
    """Generate a recovery code in AC-XXXXX-XXXXX format (5-char alnum segments)."""
    segment = lambda: "".join(  # noqa: E731
        secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(5)
    )
    return f"AC-{segment()}-{segment()}"


def validate_password_strength(password: str) -> Optional[str]:
    """Validate the 3-of-4 password rule from the spec.

    Returns None when valid, or an error message when invalid.
    Rule: min 10 chars, and at least 3 of: uppercase, lowercase, digit, symbol.
    """
    if not password or len(password) < 10:
        return "Use at least 10 characters with uppercase, lowercase, number or symbol (3 of 4)."
    checks = [
        any(c.isupper() for c in password),
        any(c.islower() for c in password),
        any(c.isdigit() for c in password),
        any(not c.isalnum() for c in password),
    ]
    if sum(checks) < 3:
        return "Use at least 10 characters with uppercase, lowercase, number or symbol (3 of 4)."
    return None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against a hashed password."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password."""
    return pwd_context.hash(password)


def create_access_token(
    subject: Union[str, Any],
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a JWT access token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    to_encode: Dict[str, Any] = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def create_refresh_token(subject: Union[str, Any]) -> str:
    """Create a JWT refresh token."""
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode: Dict[str, Any] = {"exp": expire, "sub": str(subject), "type": "refresh"}
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and verify a JWT token. Returns payload or None."""
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError:
        return None
