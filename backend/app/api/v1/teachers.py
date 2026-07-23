from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db

from app.schemas.teacher import (
    TeacherCreate,
    TeacherUpdate,
    TeacherResponse,
    TeacherListResponse,
)

from app.services.teacher_service import TeacherService


router = APIRouter(
    prefix="/teachers",
    tags=["Teachers"],
)


@router.post("/", response_model=TeacherResponse)
def create_teacher(
    data: TeacherCreate,
    db: Session = Depends(get_db),
):

    service = TeacherService(db)

    school_id = "d3d92b33-c6ed-4564-80f2-f146093bafdf"

    return service.create(
        school_id,
        data,
    )


@router.get("/{teacher_id}", response_model=TeacherResponse)
def get_teacher(
    teacher_id: str,
    db: Session = Depends(get_db),
):

    service = TeacherService(db)

    teacher = service.get(teacher_id)

    if teacher is None:
        raise HTTPException(
            status_code=404,
            detail="Teacher not found",
        )

    return teacher


@router.get("/", response_model=TeacherListResponse)
def list_teachers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    db: Session = Depends(get_db),
):

    service = TeacherService(db)

    return service.list(
        page=page,
        page_size=page_size,
        search=search,
    )


@router.put("/{teacher_id}")
def update_teacher(
    teacher_id: str,
    data: TeacherUpdate,
    db: Session = Depends(get_db),
):

    service = TeacherService(db)

    teacher = service.teacher_repo.get(teacher_id)

    if teacher is None:
        raise HTTPException(
            status_code=404,
            detail="Teacher not found",
        )

    return service.update(
        teacher,
        data,
    )


@router.delete("/{teacher_id}")
def delete_teacher(
    teacher_id: str,
    db: Session = Depends(get_db),
):

    service = TeacherService(db)

    teacher = service.teacher_repo.get(teacher_id)

    if teacher is None:
        raise HTTPException(
            status_code=404,
            detail="Teacher not found",
        )

    service.delete(teacher)

    return {"message": "Teacher deleted successfully"}
