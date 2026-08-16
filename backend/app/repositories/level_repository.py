from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.level import Level
from app.repositories.base_repository import BaseRepository


class LevelRepository(BaseRepository[Level]):
    model = Level

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def get_by_id(
        self,
        level_id: str,
    ) -> Level | None:
        return self.get(level_id)

    def get_by_code(
        self,
        curriculum_id: str,
        code: str,
    ) -> Level | None:
        return self.query.filter(
            Level.curriculum_id == curriculum_id,
            Level.code == code,
        ).first()

    def exists_code(
        self,
        curriculum_id: str,
        code: str,
    ) -> bool:
        return self.get_by_code(curriculum_id, code) is not None

    def list_by_school(
        self,
        school_id: str,
    ) -> list[Level]:
        return (
            self.query.filter(Level.school_id == school_id)
            .order_by(Level.display_order, Level.name)
            .all()
        )
