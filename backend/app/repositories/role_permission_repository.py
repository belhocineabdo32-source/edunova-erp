from sqlalchemy.orm import Session

from app.models.role_permission import RolePermission
from app.repositories.base_repository import BaseRepository


class RolePermissionRepository(BaseRepository[RolePermission]):
    model = RolePermission

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def create(self, role_permission: RolePermission):
        self.db.add(role_permission)
        self.db.commit()
        self.db.refresh(role_permission)
        return role_permission

    def exists_by_role_and_permission(self, role_id: str, permission_id: str):

        return (
            self.db.query(RolePermission)
            .filter(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission_id,
            )
            .first()
            is not None
        )
