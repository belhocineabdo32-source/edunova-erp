from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.db.session import get_db
from app.domains.shared.current_user import ICurrentUser
from app.schemas.level import LevelCreate, LevelResponse, LevelUpdate
from app.services.level_service import LevelService

router = APIRouter(
    prefix="/levels",
    tags=["Levels"],
)


@router.get("", response_model=list[LevelResponse])
def list_levels(
    current_user: ICurrentUser = Depends(require_permission("levels.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    return LevelService(db).list_levels(tenant_id)


@router.get("/{level_id}", response_model=LevelResponse)
def get_level(
    level_id: str,
    current_user: ICurrentUser = Depends(require_permission("levels.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    return LevelService(db).get_level(level_id, tenant_id)


@router.post(
    "",
    response_model=LevelResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_level(
    data: LevelCreate,
    current_user: ICurrentUser = Depends(require_permission("levels.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    return LevelService(db).create_level(tenant_id, data)


@router.put("/{level_id}", response_model=LevelResponse)
def update_level(
    level_id: str,
    data: LevelUpdate,
    current_user: ICurrentUser = Depends(require_permission("levels.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    return LevelService(db).update_level(level_id, tenant_id, data)


@router.delete("/{level_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_level(
    level_id: str,
    current_user: ICurrentUser = Depends(require_permission("levels.delete")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    LevelService(db).delete_level(level_id, tenant_id)
