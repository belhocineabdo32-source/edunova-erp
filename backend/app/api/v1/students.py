from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import get_current_tenant, require_permission
from app.db.session import get_db
from app.domains.shared.current_user import ICurrentUser
from app.schemas.student import (
    StudentCreate,
    StudentResponse,
    StudentUpdate,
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
    current_user: ICurrentUser = Depends(require_permission("students.view")),
    tenant_id: str = Depends(get_current_tenant),
):
    service = StudentService(db)

    return service.list(
        school_id=tenant_id,
        page=page,
        page_size=page_size,
        search=search,
    )


@router.get("/{student_id}", response_model=StudentResponse)
def get_student(
    student_id: str,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("students.view")),
    tenant_id: str = Depends(get_current_tenant),
):
    service = StudentService(db)

    student = service.get_or_404(
        student_id,
        tenant_id,
    )

    return student


@router.post(
    "/",
    response_model=StudentResponse,
)
def create_student(
    data: StudentCreate,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("students.create")),
    tenant_id: str = Depends(get_current_tenant),
):
    service = StudentService(db)

    return service.create(
        tenant_id,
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
    current_user: ICurrentUser = Depends(require_permission("students.update")),
    tenant_id: str = Depends(get_current_tenant),
):
    service = StudentService(db)

    student = service.get_student(student_id, tenant_id)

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
    current_user: ICurrentUser = Depends(require_permission("students.delete")),
    tenant_id: str = Depends(get_current_tenant),
):
    service = StudentService(db)

    student = service.get_student(student_id, tenant_id)

    if not student:
        raise HTTPException(404, "Student not found")

    service.delete(student)

    return {"message": "Student deleted successfully"}
