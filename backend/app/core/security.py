import hashlib
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError
from fastapi import HTTPException, status
from backend.app.config import settings

SAFE_FILENAME_RE = re.compile(r"^[a-zA-Z0-9_\-\.]+$")
KIOSK_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
JWT_ALGORITHM = "HS256"

_password_hasher = PasswordHasher()


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored Argon2id hash."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, VerificationError):
        return False


def create_access_token(
    user_id: int,
    role: str,
    email: str,
    expires_minutes: Optional[int] = None,
) -> str:
    """Create a signed JWT Bearer token for an authenticated portal user."""
    ttl = expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,
        "email": email,
        "token_type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ttl)).timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def create_kiosk_session_token(
    appointment_id: int,
    patient_id: int,
    encounter_id: int,
    expires_minutes: Optional[int] = None,
) -> str:
    """Create a short-lived JWT scoped strictly to a single hospital kiosk intake session."""
    ttl = expires_minutes or settings.KIOSK_CODE_TTL_MINUTES
    now = datetime.now(timezone.utc)
    payload = {
        "sub": f"kiosk:{appointment_id}",
        "appointment_id": appointment_id,
        "patient_id": patient_id,
        "encounter_id": encounter_id,
        "token_type": "kiosk",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ttl)).timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    """Decode and validate a signed JWT token."""
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session token has expired. Please sign in again.",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )


def generate_kiosk_code() -> str:
    """Generate a single-use human-readable check-in code (MK-XXXX-XXXX)."""
    part1 = "".join(secrets.choice(KIOSK_CODE_ALPHABET) for _ in range(4))
    part2 = "".join(secrets.choice(KIOSK_CODE_ALPHABET) for _ in range(4))
    return f"MK-{part1}-{part2}"


def normalize_kiosk_code(code: str) -> str:
    """Normalize kiosk check-in code (uppercase, stripped whitespace)."""
    return re.sub(r"\s+", "", code or "").upper()


def hash_kiosk_code(code: str) -> str:
    """Compute SHA-256 hex digest of a normalized kiosk code for storage."""
    normalized = normalize_kiosk_code(code)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def mask_kiosk_code(code: str) -> str:
    """Mask kiosk code for UI listing without exposing full secret."""
    normalized = normalize_kiosk_code(code)
    if len(normalized) >= 4:
        return f"MK-****-{normalized[-4:]}"
    return "MK-****-****"


def sanitize_filename(filename: str) -> str:
    """Sanitize uploaded filenames to prevent path traversal."""
    base = os.path.basename(filename)
    clean = re.sub(r"[^a-zA-Z0-9_\-\.]", "_", base)
    if not clean:
        clean = "document"
    return clean


def get_secure_storage_path(original_filename: str) -> tuple[str, str]:
    """Generate a random secure filename and relative disk path."""
    clean_orig = sanitize_filename(original_filename)
    extension = Path(clean_orig).suffix.lower()
    if extension not in [".pdf", ".jpg", ".jpeg", ".png"]:
        extension = ".pdf"

    unique_token = secrets.token_hex(16)
    storage_name = f"{unique_token}{extension}"
    full_path = os.path.join(settings.UPLOAD_DIR, storage_name)

    target_abs = os.path.abspath(full_path)
    base_abs = os.path.abspath(settings.UPLOAD_DIR)
    if not target_abs.startswith(base_abs):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file path detected"
        )

    return storage_name, full_path
