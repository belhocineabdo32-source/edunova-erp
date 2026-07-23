from __future__ import annotations

from sqlalchemy.orm import Session

from app.exceptions.groups import (
    GroupAlreadyExistsException,
    GroupCapacityException,
    GroupLevelProgramMismatchException,
    GroupNotFoundException,
)
from app.exceptions.levels import LevelNotFoundException
from app.exceptions.programs import ProgramNotFoundException
from app.exceptions.subjects import SubjectNotFoundException
from app.models.group import Group
from app.repositories.group_repository import GroupRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.subject_repository import SubjectRepository
from app.schemas.group import GroupCreate, GroupUpdate
from app.services.base_service import BaseService


class GroupService(BaseService):
    def __init__(self, db: Session) -> None:
        super().__init__(db)
        self.repo = GroupRepository(db)
        self.subjects = SubjectRepository(db)
        self.programs = ProgramRepository(db)
        self.levels = LevelRepository(db)

    def _get_group(self, group_id: str, school_id: str) -> Group:
        group = self.repo.get_by_id(group_id)
        if group is None or group.school_id != school_id:
            raise GroupNotFoundException()
        return group

    def _validate_relationships(
        self, school_id: str, subject_id: str, program_id: str, level_id: str
    ) -> None:
        subject = self.subjects.get_by_id(subject_id)
        if subject is None or subject.school_id != school_id:
            raise SubjectNotFoundException()

        program = self.programs.get_by_id(program_id)
        if program is None or program.school_id != school_id:
            raise ProgramNotFoundException()

        level = self.levels.get_by_id(level_id)
        if level is None or level.school_id != school_id:
            raise LevelNotFoundException()
        if level.program_id != program_id:
            raise GroupLevelProgramMismatchException()

    @staticmethod
    def _validate_capacity(min_capacity: int, max_capacity: int) -> None:
        if min_capacity > max_capacity:
            raise GroupCapacityException()

    def list_groups(self, school_id: str) -> list[Group]:
        return self.repo.list_by_school(school_id)

    def get_group(self, group_id: str, school_id: str) -> Group:
        return self._get_group(group_id, school_id)

    def create_group(self, school_id: str, data: GroupCreate) -> Group:
        self._validate_relationships(
            school_id, data.subject_id, data.program_id, data.level_id
        )
        self._validate_capacity(data.min_capacity, data.max_capacity)
        if self.repo.exists_code(school_id, data.code):
            raise GroupAlreadyExistsException()

        group = Group(school_id=school_id, **data.model_dump())
        with self.uow:
            self.repo.add(group)
            self.uow.commit()
        return group

    def update_group(self, group_id: str, school_id: str, data: GroupUpdate) -> Group:
        group = self._get_group(group_id, school_id)
        values = data.model_dump(exclude_unset=True)
        subject_id = values.get("subject_id", group.subject_id)
        program_id = values.get("program_id", group.program_id)
        level_id = values.get("level_id", group.level_id)
        min_capacity = values.get("min_capacity", group.min_capacity)
        max_capacity = values.get("max_capacity", group.max_capacity)

        self._validate_relationships(school_id, subject_id, program_id, level_id)
        self._validate_capacity(min_capacity, max_capacity)

        if "code" in values:
            existing = self.repo.get_by_code(school_id, values["code"])
            if existing and existing.id != group.id:
                raise GroupAlreadyExistsException()

        for field, value in values.items():
            setattr(group, field, value)

        with self.uow:
            self.repo.update(group)
            self.uow.commit()
        return group

    def delete_group(self, group_id: str, school_id: str) -> None:
        group = self._get_group(group_id, school_id)
        with self.uow:
            self.repo.delete(group)
            self.uow.commit()
