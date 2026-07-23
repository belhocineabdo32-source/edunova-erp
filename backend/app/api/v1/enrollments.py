from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.enrollment import (
    EnrollmentCreate,
    EnrollmentResponse,
    GroupAssignmentCreate,
)
from app.services.enrollment_service import EnrollmentService

router = APIRouter(prefix="/enrollments", tags=["Enrollments"])


@router.get("", response_model=list[EnrollmentResponse])
def list_enrollments(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return EnrollmentService(db).list_enrollments(current_user.school_id)


@router.get("/{enrollment_id}", response_model=EnrollmentResponse)
def get_enrollment(
    enrollment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EnrollmentService(db).get_enrollment(enrollment_id, current_user.school_id)


@router.post("", response_model=EnrollmentResponse, status_code=status.HTTP_201_CREATED)
def create_enrollment(
    data: EnrollmentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EnrollmentService(db).create_enrollment(current_user.school_id, data)


@router.post("/{enrollment_id}/assign-group", response_model=EnrollmentResponse)
def assign_group(
    enrollment_id: str,
    data: GroupAssignmentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EnrollmentService(db).assign_group(
        enrollment_id, current_user.school_id, data.group_id
    )


@router.post("/{enrollment_id}/transfer-group", response_model=EnrollmentResponse)
def transfer_group(
    enrollment_id: str,
    data: GroupAssignmentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EnrollmentService(db).transfer_group(
        enrollment_id, current_user.school_id, data.group_id
    )


@router.post("/{enrollment_id}/activate", response_model=EnrollmentResponse)
def activate_enrollment(
    enrollment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EnrollmentService(db).activate(enrollment_id, current_user.school_id)


@router.post("/{enrollment_id}/pause", response_model=EnrollmentResponse)
def pause_enrollment(
    enrollment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EnrollmentService(db).pause(enrollment_id, current_user.school_id)


@router.post("/{enrollment_id}/resume", response_model=EnrollmentResponse)
def resume_enrollment(
    enrollment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EnrollmentService(db).resume(enrollment_id, current_user.school_id)


@router.post("/{enrollment_id}/complete", response_model=EnrollmentResponse)
def complete_enrollment(
    enrollment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EnrollmentService(db).complete(enrollment_id, current_user.school_id)


@router.post("/{enrollment_id}/cancel", response_model=EnrollmentResponse)
def cancel_enrollment(
    enrollment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EnrollmentService(db).cancel(enrollment_id, current_user.school_id)
