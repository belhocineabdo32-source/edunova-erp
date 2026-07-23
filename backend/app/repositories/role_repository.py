from sqlalchemy.orm import Session

from app.models.role import Role
from app.repositories.base_repository import BaseRepository


class RoleRepository(BaseRepository[Role]):
    model = Role

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def get_by_name(self, name: str):

        return self.db.query(Role).filter(Role.name == name).first()

    def create(self, role: Role):

        self.db.add(role)
        self.db.commit()
        self.db.refresh(role)

        return role
