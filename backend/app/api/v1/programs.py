from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.db.session import get_db
from app.domains.shared.current_user import ICurrentUser
from app.schemas.program import (
    ProgramCreate,
    ProgramResponse,
    ProgramUpdate,
)
from app.services.program_service import ProgramService

router = APIRouter(
    prefix="/programs",
    tags=["Programs"],
)


# -------------------------
# List
# -------------------------


@router.get(
    "",
    response_model=list[ProgramResponse],
)
def list_programs(
    current_user: ICurrentUser = Depends(require_permission("programs.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    service = ProgramService(db)

    return service.list_programs(
        school_id=tenant_id,
    )


# -------------------------
# Get
# -------------------------


@router.get(
    "/{program_id}",
    response_model=ProgramResponse,
)
def get_program(
    program_id: str,
    current_user: ICurrentUser = Depends(require_permission("programs.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    service = ProgramService(db)

    return service.get_program(
        program_id=program_id,
        school_id=tenant_id,
    )


# -------------------------
# Create
# -------------------------


@router.post(
    "",
    response_model=ProgramResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_program(
    data: ProgramCreate,
    current_user: ICurrentUser = Depends(require_permission("programs.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    service = ProgramService(db)

    return service.create_program(
        school_id=tenant_id,
        data=data,
    )


# -------------------------
# Update
# -------------------------


@router.put(
    "/{program_id}",
    response_model=ProgramResponse,
)
def update_program(
    program_id: str,
    data: ProgramUpdate,
    current_user: ICurrentUser = Depends(require_permission("programs.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    service = ProgramService(db)

    return service.update_program(
        program_id=program_id,
        school_id=tenant_id,
        data=data,
    )


# -------------------------
# Delete
# -------------------------


@router.delete(
    "/{program_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_program(
    program_id: str,
    current_user: ICurrentUser = Depends(require_permission("programs.delete")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    service = ProgramService(db)

    service.delete_program(
        program_id=program_id,
        school_id=tenant_id,
    )

