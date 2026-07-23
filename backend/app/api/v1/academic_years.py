from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.db.session import get_db

from app.schemas.academic_year import (
    AcademicYearCreate,
    AcademicYearUpdate,
    AcademicYearResponse,
)

from app.services.academic_year_service import (
    AcademicYearService,
)


router = APIRouter(
    prefix="/academic-years",
    tags=["Academic Years"],
)


@router.post(
    "",
    response_model=AcademicYearResponse,
)
def create_academic_year(
    data: AcademicYearCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AcademicYearService(db)

    return service.create(
        school_id=current_user.school_id,
        data=data,
    )


@router.get(
    "/{academic_year_id}",
    response_model=AcademicYearResponse,
)
def get_academic_year(
    academic_year_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AcademicYearService(db)

    return service.get(
        academic_year_id,
        current_user.school_id,
    )


@router.get(
    "",
    response_model=list[AcademicYearResponse],
)
def list_academic_years(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AcademicYearService(db)

    return service.list(
        current_user.school_id,
    )


@router.put(
    "/{academic_year_id}",
    response_model=AcademicYearResponse,
)
def update_academic_year(
    academic_year_id: str,
    data: AcademicYearUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AcademicYearService(db)

    return service.update(
        academic_year_id,
        current_user.school_id,
        data,
    )


@router.delete(
    "/{academic_year_id}",
)
def delete_academic_year(
    academic_year_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AcademicYearService(db)

    service.delete(
        academic_year_id,
        current_user.school_id,
    )

    return {"message": "Academic year deleted successfully."}
