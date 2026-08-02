from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.db.session import get_db
from app.domains.shared.current_user import ICurrentUser
from app.schemas.attendance import (
    AttendanceRecordCreate,
    AttendanceResponse,
    LearningSessionCreate,
    LearningSessionResponse,
)
from app.services.attendance_service import AttendanceService

router = APIRouter(tags=["Attendance"])


@router.get("/sessions", response_model=list[LearningSessionResponse])
def list_sessions(
    current_user: ICurrentUser = Depends(require_permission("attendance.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    return AttendanceService(db).list_sessions(tenant_id)


@router.post(
    "/sessions",
    response_model=LearningSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_session(
    data: LearningSessionCreate,
    current_user: ICurrentUser = Depends(require_permission("attendance.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    return AttendanceService(db).create_session(tenant_id, data)


@router.post(
    "/attendance",
    response_model=AttendanceResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_attendance(
    data: AttendanceRecordCreate,
    current_user: ICurrentUser = Depends(require_permission("attendance.record")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    return AttendanceService(db).record_attendance(tenant_id, data)


@router.get(
    "/enrollments/{enrollment_id}/attendance", response_model=list[AttendanceResponse]
)
def list_enrollment_attendance(
    enrollment_id: str,
    current_user: ICurrentUser = Depends(require_permission("attendance.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    return AttendanceService(db).list_enrollment_attendance(
        enrollment_id, tenant_id
    )
