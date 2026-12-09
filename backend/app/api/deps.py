from dataclasses import dataclass
from typing import Iterable, Optional
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.app.core.security import decode_token
from backend.app.db.database import get_db
from backend.app.models.encounter import Encounter
from backend.app.models.user import DoctorProfile, User, UserRole

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class KioskSessionContext:
    appointment_id: int
    patient_id: int
    encounter_id: int


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    claims = decode_token(credentials.credentials)
    if claims.get("token_type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid portal access token.",
        )

    try:
        user_id = int(claims["sub"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed token subject.",
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account no longer exists.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been blocked by the SuperAdmin.",
        )
    return user


def require_roles(allowed_roles: Iterable[str]):
    allowed = set(allowed_roles)

    def _dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' is not authorized for this resource.",
            )
        return current_user

    return _dependency


require_patient = require_roles([UserRole.PATIENT.value])
require_doctor_user = require_roles([UserRole.DOCTOR.value])
require_reception = require_roles([UserRole.RECEPTION.value, UserRole.SUPERADMIN.value])
require_superadmin = require_roles([UserRole.SUPERADMIN.value])
require_staff = require_roles([
    UserRole.DOCTOR.value,
    UserRole.RECEPTION.value,
    UserRole.SUPERADMIN.value,
])


def require_approved_doctor(
    current_user: User = Depends(require_doctor_user),
    db: Session = Depends(get_db),
) -> DoctorProfile:
    doc = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor profile not found.",
        )
    if not doc.is_approved:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your doctor profile is awaiting SuperAdmin approval.",
        )
    return doc


def get_kiosk_session(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> KioskSessionContext:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kiosk session token required.",
        )
    claims = decode_token(credentials.credentials)
    if claims.get("token_type") != "kiosk":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Valid hospital kiosk token required.",
        )
    return KioskSessionContext(
        appointment_id=int(claims["appointment_id"]),
        patient_id=int(claims["patient_id"]),
        encounter_id=int(claims["encounter_id"]),
    )


def _require_credentials(
    credentials: Optional[HTTPAuthorizationCredentials],
) -> HTTPAuthorizationCredentials:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication or valid hospital kiosk session token required.",
        )
    return credentials


def enforce_encounter_scope_if_present(
    db: Session,
    encounter_id: int,
    credentials: Optional[HTTPAuthorizationCredentials],
) -> None:
    """Enforce role and kiosk ownership strictly via Bearer access or kiosk JWT."""
    creds = _require_credentials(credentials)
    claims = decode_token(creds.credentials)
    token_type = claims.get("token_type")
    if token_type == "kiosk":
        if int(claims.get("encounter_id", -1)) != encounter_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Kiosk terminal session is restricted to its assigned encounter.",
            )
        return
    if token_type == "access":
        user = db.query(User).filter(User.id == int(claims["sub"])).first()
        if not user or not user.is_active:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or inactive account.")
        if user.role == UserRole.RECEPTION.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Reception accounts cannot access private clinical interview records.",
            )
        enc = db.query(Encounter).filter(Encounter.id == encounter_id).first()
        if not enc:
            return
        if user.role == UserRole.PATIENT.value:
            if not user.patient_profile or enc.patient_id != user.patient_profile.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Patients can only access their own clinical encounters.",
                )
        elif user.role == UserRole.DOCTOR.value and enc.appointment:
            if not enc.appointment.doctor or enc.appointment.doctor.user_id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Encounter belongs to another physician's appointment.",
                )
        return
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unsupported token type.")


def enforce_patient_scope_if_present(
    db: Session,
    patient_id: int,
    credentials: Optional[HTTPAuthorizationCredentials],
) -> None:
    creds = _require_credentials(credentials)
    claims = decode_token(creds.credentials)
    token_type = claims.get("token_type")
    if token_type == "kiosk":
        if int(claims.get("patient_id", -1)) != patient_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Kiosk session is restricted to its checked-in patient.",
            )
        return
    if token_type == "access":
        user = db.query(User).filter(User.id == int(claims["sub"])).first()
        if not user or not user.is_active:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or inactive account.")
        if user.role == UserRole.RECEPTION.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Reception role cannot access clinical consent or medical records.",
            )
        if user.role == UserRole.PATIENT.value:
            if not user.patient_profile or user.patient_profile.id != patient_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Patients can only access their own records.",
                )
        return
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unsupported token type.")


def enforce_create_encounter_scope(
    db: Session,
    patient_id: int,
    credentials: Optional[HTTPAuthorizationCredentials],
) -> None:
    creds = _require_credentials(credentials)
    claims = decode_token(creds.credentials)
    if claims.get("token_type") != "access":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Portal authentication is required to create standalone encounters.",
        )
    user = db.query(User).filter(User.id == int(claims["sub"])).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or inactive account.")
    if user.role == UserRole.RECEPTION.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Reception accounts cannot initiate private clinical encounters directly.",
        )
    if user.role == UserRole.PATIENT.value:
        if not user.patient_profile or user.patient_profile.id != patient_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Patients can only create encounters for their own profile.",
            )


def enforce_review_actor_if_present(
    db: Session,
    encounter_id: int,
    credentials: Optional[HTTPAuthorizationCredentials],
) -> None:
    creds = _require_credentials(credentials)
    claims = decode_token(creds.credentials)
    if claims.get("token_type") == "kiosk":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Kiosk terminals cannot mark a summary as doctor-reviewed.",
        )
    if claims.get("token_type") == "access":
        user = db.query(User).filter(User.id == int(claims["sub"])).first()
        if not user or not user.is_active:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or inactive account.")
        if user.role not in (UserRole.DOCTOR.value, UserRole.SUPERADMIN.value):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only a doctor or SuperAdmin may review or amend a clinical summary.",
            )
        enforce_encounter_scope_if_present(db, encounter_id, creds)
        return
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unsupported token type.")


def enforce_list_encounters_scope_if_present(
    db: Session,
    credentials: Optional[HTTPAuthorizationCredentials],
    requested_patient_id: Optional[int],
) -> tuple[Optional[int], Optional[int]]:
    """Return (scoped_patient_id, scoped_doctor_id) for authenticated access."""
    creds = _require_credentials(credentials)
    claims = decode_token(creds.credentials)
    if claims.get("token_type") == "kiosk":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Kiosk terminal cannot browse the hospital encounter directory.",
        )
    if claims.get("token_type") == "access":
        user = db.query(User).filter(User.id == int(claims["sub"])).first()
        if not user or not user.is_active:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or inactive account.")
        if user.role == UserRole.RECEPTION.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Reception role cannot browse private clinical encounter histories.",
            )
        if user.role == UserRole.PATIENT.value:
            if not user.patient_profile:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile missing.")
            return user.patient_profile.id, None
        if user.role == UserRole.DOCTOR.value:
            if not user.doctor_profile:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor profile missing.")
            return requested_patient_id, user.doctor_profile.id
        return requested_patient_id, None
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unsupported token type.")


def enforce_patients_directory_if_present(
    db: Session,
    credentials: Optional[HTTPAuthorizationCredentials],
) -> None:
    creds = _require_credentials(credentials)
    claims = decode_token(creds.credentials)
    if claims.get("token_type") == "kiosk":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Kiosk session cannot browse patient records.",
        )
    if claims.get("token_type") == "access":
        user = db.query(User).filter(User.id == int(claims["sub"])).first()
        if not user or not user.is_active:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or inactive account.")
        if user.role == UserRole.PATIENT.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Patients cannot list other patient records.",
            )
        return
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unsupported token type.")
