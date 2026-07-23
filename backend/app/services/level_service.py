from __future__ import annotations

from sqlalchemy.orm import Session

from app.exceptions.levels import (
    LevelAlreadyExistsException,
    LevelNotFoundException,
)
from app.exceptions.programs import ProgramNotFoundException
from app.models.level import Level
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.schemas.level import LevelCreate, LevelUpdate
from app.services.base_service import BaseService


class LevelService(BaseService):
    def __init__(
        self,
        db: Session,
    ) -> None:
        super().__init__(db)
        self.repo = LevelRepository(db)
        self.programs = ProgramRepository(db)

    def _get_level(
        self,
        level_id: str,
        school_id: str,
    ) -> Level:
        level = self.repo.get_by_id(level_id)

        if level is None or level.school_id != school_id:
            raise LevelNotFoundException()

        return level

    def _get_program(
        self,
        program_id: str,
        school_id: str,
    ):
        program = self.programs.get_by_id(program_id)

        if program is None or program.school_id != school_id:
            raise ProgramNotFoundException()

        return program

    def list_levels(
        self,
        school_id: str,
    ) -> list[Level]:
        return self.repo.list_by_school(school_id)

    def get_level(
        self,
        level_id: str,
        school_id: str,
    ) -> Level:
        return self._get_level(level_id, school_id)

    def create_level(
        self,
        school_id: str,
        data: LevelCreate,
    ) -> Level:
        self._get_program(data.program_id, school_id)

        if self.repo.exists_code(data.program_id, data.code):
            raise LevelAlreadyExistsException()

        level = Level(
            school_id=school_id,
            **data.model_dump(),
        )

        with self.uow:
            self.repo.add(level)
            self.uow.commit()

        return level

    def update_level(
        self,
        level_id: str,
        school_id: str,
        data: LevelUpdate,
    ) -> Level:
        level = self._get_level(level_id, school_id)
        values = data.model_dump(exclude_unset=True)
        program_id = values.get("program_id", level.program_id)

        self._get_program(program_id, school_id)

        if "code" in values or "program_id" in values:
            existing = self.repo.get_by_code(
                program_id,
                values.get("code", level.code),
            )

            if existing and existing.id != level.id:
                raise LevelAlreadyExistsException()

        for field, value in values.items():
            setattr(level, field, value)

        with self.uow:
            self.repo.update(level)
            self.uow.commit()

        return level

    def delete_level(
        self,
        level_id: str,
        school_id: str,
    ) -> None:
        level = self._get_level(level_id, school_id)

        with self.uow:
            self.repo.delete(level)
            self.uow.commit()
