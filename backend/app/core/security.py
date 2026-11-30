"""Core cryptographic, password hashing, and JWT utilities."""

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
from typing import Any

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
import jwt
from jwt import InvalidTokenError


_password_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=65536,
    parallelism=2,
)

JWT_ALGORITHM = "HS256"


def hash_secret(plain_secret: str) -> str:
    """Hash a password, staff PIN, or device token using Argon2id."""
    return _password_hasher.hash(plain_secret)


def verify_secret(plain_secret: str, secret_hash: str) -> bool:
    """Verify a password, staff PIN, or device token against its Argon2id hash."""
    if not plain_secret or not secret_hash:
        return False
    try:
        return _password_hasher.verify(secret_hash, plain_secret)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(secret_hash: str) -> bool:
    """Return True if an Argon2id hash should be upgraded to current parameters."""
    return _password_hasher.check_needs_rehash(secret_hash)


def hash_token_sha256(raw_token: str, pepper: str = "") -> str:
    """Deterministically hash high-entropy tokens (refresh tokens, visit codes) for lookup."""
    if pepper:
        return hmac.new(pepper.encode("utf-8"), raw_token.encode("utf-8"), hashlib.sha256).hexdigest()
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_opaque_token(num_bytes: int = 32) -> str:
    """Generate a URL-safe cryptographically random opaque token."""
    return secrets.token_urlsafe(num_bytes)


def generate_visit_code() -> str:
    """Generate an ambiguous-character-free 8-character random check-in code (grouped as XXXX-XXXX)."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    chars = [secrets.choice(alphabet) for _ in range(8)]
    return f"{''.join(chars[:4])}-{''.join(chars[4:])}"


def normalize_visit_code(raw_code: str) -> str:
    """Normalize a patient-entered visit code by stripping whitespace/hyphens and uppercasing."""
    return "".join(ch for ch in raw_code.strip().upper() if ch.isalnum())


def create_access_token(
    *,
    user_id: int,
    role: str,
    session_id: int,
    secret_key: str,
    expires_minutes: int,
) -> str:
    """Issue a short-lived signed JWT access token bound to a user session."""
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "sid": session_id,
        "type": "access",
        "jti": secrets.token_hex(12),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expires_minutes)).timestamp()),
    }
    return jwt.encode(payload, secret_key, algorithm=JWT_ALGORITHM)


def create_patient_kiosk_token(
    *,
    encounter_id: int,
    patient_id: int,
    kiosk_device_id: int | None,
    secret_key: str,
    expires_minutes: int = 45,
) -> str:
    """Issue a short-lived encounter-scoped patient token for kiosk intake only."""
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": f"patient:{patient_id}",
        "role": "patient",
        "encounter_id": encounter_id,
        "patient_id": patient_id,
        "kiosk_device_id": kiosk_device_id,
        "type": "patient_kiosk",
        "jti": secrets.token_hex(12),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expires_minutes)).timestamp()),
    }
    return jwt.encode(payload, secret_key, algorithm=JWT_ALGORITHM)


def decode_jwt_token(token: str, secret_key: str) -> dict[str, Any] | None:
    """Verify signature and expiration of a JWT; return None on any invalid token."""
    try:
        decoded = jwt.decode(token, secret_key, algorithms=[JWT_ALGORITHM])
        return dict(decoded)
    except InvalidTokenError:
        return None
