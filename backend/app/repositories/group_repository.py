from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.group import Group
from app.repositories.base_repository import BaseRepository


class GroupRepository(BaseRepository[Group]):
    model = Group

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def get_by_id(self, group_id: str) -> Group | None:
        return self.get(group_id)

    def get_by_code(self, school_id: str, code: str) -> Group | None:
        return self.query.filter(
            Group.school_id == school_id, Group.code == code
        ).first()

    def exists_code(self, school_id: str, code: str) -> bool:
        return self.get_by_code(school_id, code) is not None

    def list_by_school(self, school_id: str) -> list[Group]:
        return (
            self.query.filter(Group.school_id == school_id).order_by(Group.name).all()
        )
