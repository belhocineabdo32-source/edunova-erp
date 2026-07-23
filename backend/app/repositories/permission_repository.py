from sqlalchemy.orm import Session

from app.models.permission import Permission
from app.repositories.base_repository import BaseRepository


class PermissionRepository(BaseRepository[Permission]):
    model = Permission

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def get_by_name(self, name: str):
        return self.db.query(Permission).filter(Permission.name == name).first()

    def create(self, permission: Permission):
        self.db.add(permission)
        self.db.commit()
        self.db.refresh(permission)
        return permission

    def get_all(self):
        return self.db.query(Permission).all()
