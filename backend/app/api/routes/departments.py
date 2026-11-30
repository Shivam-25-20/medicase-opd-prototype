"""Public-safe hospital department and intake template catalog routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import utc_now
from app.db.session import get_db
from app.models.hospital import Department
from app.models.intake import IntakeTemplate, IntakeTemplateVersion
from app.schemas.common import ApiResponse, MetaInfo
from app.schemas.hospital import DepartmentOut, IntakeTemplateOut, IntakeTemplateVersionOut


router = APIRouter(prefix="/departments", tags=["Departments"])


@router.get("", response_model=ApiResponse[list[DepartmentOut]])
def list_departments(db: Session = Depends(get_db)) -> ApiResponse[list[DepartmentOut]]:
    """List active general-hospital outpatient departments."""
    departments = db.scalars(
        select(Department).where(Department.is_active.is_(True)).order_by(Department.name.asc())
    ).all()
    data = [DepartmentOut.model_validate(dept) for dept in departments]
    return ApiResponse[list[DepartmentOut]](
        message="Departments retrieved",
        data=data,
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/{department_code}/template", response_model=ApiResponse[IntakeTemplateOut])
def get_department_intake_template(
    department_code: str,
    db: Session = Depends(get_db),
) -> ApiResponse[IntakeTemplateOut]:
    """Return the active published bilingual intake template for a department."""
    dept = db.scalar(
        select(Department).where(
            Department.code == department_code.upper(),
            Department.is_active.is_(True),
        )
    )
    if dept is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")

    template = db.scalar(
        select(IntakeTemplate).where(
            IntakeTemplate.department_id == dept.id,
            IntakeTemplate.is_active.is_(True),
        )
    )
    if template is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active intake template not found for department.",
        )

    latest_version = db.scalar(
        select(IntakeTemplateVersion)
        .where(
            IntakeTemplateVersion.template_id == template.id,
            IntakeTemplateVersion.is_published.is_(True),
        )
        .order_by(IntakeTemplateVersion.version_number.desc())
    )

    result = IntakeTemplateOut(
        id=template.id,
        department_id=template.department_id,
        code=template.code,
        name=template.name,
        name_hi=template.name_hi,
        is_active=template.is_active,
        latest_version=IntakeTemplateVersionOut.model_validate(latest_version) if latest_version else None,
    )
    return ApiResponse[IntakeTemplateOut](
        message="Intake template retrieved",
        data=result,
        meta=MetaInfo(timestamp=utc_now()),
    )
