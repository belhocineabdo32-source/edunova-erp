from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db

from app.dependencies.auth import get_current_user

from app.models.user import User

from app.schemas.program import (
    ProgramCreate,
    ProgramUpdate,
    ProgramResponse,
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
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = ProgramService(db)

    return service.list_programs(
        school_id=current_user.school_id,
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
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = ProgramService(db)

    return service.get_program(
        program_id=program_id,
        school_id=current_user.school_id,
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
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = ProgramService(db)

    return service.create_program(
        school_id=current_user.school_id,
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
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = ProgramService(db)

    return service.update_program(
        program_id=program_id,
        school_id=current_user.school_id,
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
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = ProgramService(db)

    service.delete_program(
        program_id=program_id,
        school_id=current_user.school_id,
    )

    return None
