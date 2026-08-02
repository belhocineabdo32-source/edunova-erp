from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.db.session import get_db
from app.domains.shared.current_user import ICurrentUser
from app.schemas.class_schema import (
    ClassCreate,
    ClassResponse,
    ClassUpdate,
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
    current_user: ICurrentUser = Depends(require_permission("classes.view")),
    tenant_id: str = Depends(get_current_tenant),
):
    return ClassService(db).list_classes(
        tenant_id,
    )


@router.get(
    "/{class_id}",
    response_model=ClassResponse,
)
def get_class(
    class_id: str,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("classes.view")),
    tenant_id: str = Depends(get_current_tenant),
):
    return ClassService(db).get_class(
        class_id,
        tenant_id,
    )


@router.post(
    "",
    response_model=ClassResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_class(
    data: ClassCreate,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("classes.create")),
    tenant_id: str = Depends(get_current_tenant),
):

    return ClassService(db).create_class(
        tenant_id,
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
    current_user: ICurrentUser = Depends(require_permission("classes.update")),
    tenant_id: str = Depends(get_current_tenant),
):
    return ClassService(db).update_class(
        class_id,
        tenant_id,
        data,
    )


@router.delete(
    "/{class_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_class(
    class_id: str,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("classes.delete")),
    tenant_id: str = Depends(get_current_tenant),
):
    ClassService(db).delete_class(
        class_id,
        tenant_id,
    )

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )
