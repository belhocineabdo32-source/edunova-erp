from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.db.session import get_db
from app.domains.shared.current_user import ICurrentUser
from app.schemas.academic_year import (
    AcademicYearCreate,
    AcademicYearResponse,
    AcademicYearUpdate,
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
    current_user: ICurrentUser = Depends(require_permission("academic_years.create")),
    tenant_id: str = Depends(get_current_tenant),
):
    service = AcademicYearService(db)

    return service.create(
        school_id=tenant_id,
        data=data,
    )


@router.get(
    "/{academic_year_id}",
    response_model=AcademicYearResponse,
)
def get_academic_year(
    academic_year_id: str,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("academic_years.view")),
    tenant_id: str = Depends(get_current_tenant),
):
    service = AcademicYearService(db)

    return service.get(
        academic_year_id,
        tenant_id,
    )


@router.get(
    "",
    response_model=list[AcademicYearResponse],
)
def list_academic_years(
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("academic_years.view")),
    tenant_id: str = Depends(get_current_tenant),
):
    service = AcademicYearService(db)

    return service.list(
        tenant_id,
    )


@router.put(
    "/{academic_year_id}",
    response_model=AcademicYearResponse,
)
def update_academic_year(
    academic_year_id: str,
    data: AcademicYearUpdate,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("academic_years.update")),
    tenant_id: str = Depends(get_current_tenant),
):
    service = AcademicYearService(db)

    return service.update(
        academic_year_id,
        tenant_id,
        data,
    )


@router.delete(
    "/{academic_year_id}",
)
def delete_academic_year(
    academic_year_id: str,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("academic_years.delete")),
    tenant_id: str = Depends(get_current_tenant),
):
    service = AcademicYearService(db)

    service.delete(
        academic_year_id,
        tenant_id,
    )

    return {"message": "Academic year deleted successfully."}
