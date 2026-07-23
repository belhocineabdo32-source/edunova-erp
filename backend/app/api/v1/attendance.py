from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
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
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return AttendanceService(db).list_sessions(current_user.school_id)


@router.post(
    "/sessions",
    response_model=LearningSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_session(
    data: LearningSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return AttendanceService(db).create_session(current_user.school_id, data)


@router.post(
    "/attendance",
    response_model=AttendanceResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_attendance(
    data: AttendanceRecordCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return AttendanceService(db).record_attendance(current_user.school_id, data)


@router.get(
    "/enrollments/{enrollment_id}/attendance", response_model=list[AttendanceResponse]
)
def list_enrollment_attendance(
    enrollment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return AttendanceService(db).list_enrollment_attendance(
        enrollment_id, current_user.school_id
    )
