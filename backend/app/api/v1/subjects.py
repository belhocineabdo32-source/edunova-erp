from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.db.session import get_db
from app.domains.shared.current_user import ICurrentUser
from app.schemas.subject import (
    SubjectCreate,
    SubjectResponse,
    SubjectUpdate,
)
from app.services.subject_service import SubjectService

router = APIRouter(
    prefix="/subjects",
    tags=["Subjects"],
)


# -------------------------
# List
# -------------------------


@router.get(
    "",
    response_model=list[SubjectResponse],
)
def list_subjects(
    current_user: ICurrentUser = Depends(require_permission("subjects.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    service = SubjectService(db)

    return service.list_subjects(
        school_id=tenant_id,
    )


# -------------------------
# Get
# -------------------------


@router.get(
    "/{subject_id}",
    response_model=SubjectResponse,
)
def get_subject(
    subject_id: str,
    current_user: ICurrentUser = Depends(require_permission("subjects.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    service = SubjectService(db)

    return service.get_subject(
        subject_id=subject_id,
        school_id=tenant_id,
    )


# -------------------------
# Create
# -------------------------


@router.post(
    "",
    response_model=SubjectResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_subject(
    data: SubjectCreate,
    current_user: ICurrentUser = Depends(require_permission("subjects.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    service = SubjectService(db)

    return service.create_subject(
        school_id=tenant_id,
        data=data,
    )


# -------------------------
# Update
# -------------------------


@router.put(
    "/{subject_id}",
    response_model=SubjectResponse,
)
def update_subject(
    subject_id: str,
    data: SubjectUpdate,
    current_user: ICurrentUser = Depends(require_permission("subjects.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    service = SubjectService(db)

    return service.update_subject(
        subject_id=subject_id,
        school_id=tenant_id,
        data=data,
    )


# -------------------------
# Delete
# -------------------------


@router.delete(
    "/{subject_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_subject(
    subject_id: str,
    current_user: ICurrentUser = Depends(require_permission("subjects.delete")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    service = SubjectService(db)

    service.delete_subject(
        subject_id=subject_id,
        school_id=tenant_id,
    )

