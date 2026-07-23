from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db

from app.core.dependencies import (
    require_permission,
)

from app.schemas.student import (
    StudentCreate,
    StudentUpdate,
    StudentResponse,
)

from app.services.student_service import StudentService

router = APIRouter(
    prefix="/students",
    tags=["Students"],
)


@router.get("/")
def list_students(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_permission("students.view")),
):
    service = StudentService(db)

    return service.list(
        school_id=current_user.school_id,
        page=page,
        page_size=page_size,
        search=search,
    )


@router.get("/{student_id}", response_model=StudentResponse)
def get_student(
    student_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(require_permission("students.view")),
):
    service = StudentService(db)

    student = service.get_or_404(
        student_id,
        current_user.school_id,
    )

    return student


@router.post(
    "/",
    response_model=StudentResponse,
)
def create_student(
    data: StudentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_permission("students.create")),
):
    service = StudentService(db)

    return service.create(
        current_user.school_id,
        data,
    )


@router.put(
    "/{student_id}",
    response_model=StudentResponse,
)
def update_student(
    student_id: str,
    data: StudentUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_permission("students.update")),
):
    service = StudentService(db)

    student = service.get_student(student_id, current_user.school_id)

    if not student:
        raise HTTPException(404, "Student not found")

    return service.update(
        student,
        data,
    )


@router.delete("/{student_id}")
def delete_student(
    student_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(require_permission("students.delete")),
):
    service = StudentService(db)

    student = service.get_student(student_id, current_user.school_id)

    if not student:
        raise HTTPException(404, "Student not found")

    service.delete(student)

    return {"message": "Student deleted successfully"}
