from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db

from app.dependencies.auth import get_current_user
from app.models.user import User

from app.schemas.class_schema import (
    ClassCreate,
    ClassUpdate,
    ClassResponse,
)

from app.services.class_service import ClassService

router = APIRouter(
    prefix="/classes",
    tags=["Classes"],
)


@router.get(
    "",
    response_model=list[ClassResponse],
)
def list_classes(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return ClassService(db).list_classes(
        current_user.school_id,
    )


@router.get(
    "/{class_id}",
    response_model=ClassResponse,
)
def get_class(
    class_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return ClassService(db).get_class(
        class_id,
        current_user.school_id,
    )


@router.post(
    "",
    response_model=ClassResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_class(
    data: ClassCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    print("USER SCHOOL =", current_user.school_id)

    return ClassService(db).create_class(
        current_user.school_id,
        data,
    )


@router.put(
    "/{class_id}",
    response_model=ClassResponse,
)
def update_class(
    class_id: str,
    data: ClassUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return ClassService(db).update_class(
        class_id,
        current_user.school_id,
        data,
    )


@router.delete(
    "/{class_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_class(
    class_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ClassService(db).delete_class(
        class_id,
        current_user.school_id,
    )

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )
