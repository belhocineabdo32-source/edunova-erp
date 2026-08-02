from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.db.session import get_db
from app.domains.shared.current_user import ICurrentUser
from app.schemas.group import GroupCreate, GroupResponse, GroupUpdate
from app.services.group_service import GroupService

router = APIRouter(prefix="/groups", tags=["Groups"])


@router.get("", response_model=list[GroupResponse])
def list_groups(
    current_user: ICurrentUser = Depends(require_permission("groups.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    return GroupService(db).list_groups(tenant_id)


@router.get("/{group_id}", response_model=GroupResponse)
def get_group(
    group_id: str,
    current_user: ICurrentUser = Depends(require_permission("groups.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    return GroupService(db).get_group(group_id, tenant_id)


@router.post("", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
def create_group(
    data: GroupCreate,
    current_user: ICurrentUser = Depends(require_permission("groups.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    return GroupService(db).create_group(tenant_id, data)


@router.put("/{group_id}", response_model=GroupResponse)
def update_group(
    group_id: str,
    data: GroupUpdate,
    current_user: ICurrentUser = Depends(require_permission("groups.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    return GroupService(db).update_group(group_id, tenant_id, data)


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_group(
    group_id: str,
    current_user: ICurrentUser = Depends(require_permission("groups.delete")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    GroupService(db).delete_group(group_id, tenant_id)
