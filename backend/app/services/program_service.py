from __future__ import annotations

from sqlalchemy.orm import Session

from app.services.base_service import BaseService
from app.models.program import Program
from app.repositories.program_repository import ProgramRepository
from app.schemas.program import (
    ProgramCreate,
    ProgramUpdate,
)
from app.exceptions.programs import (
    ProgramAlreadyExistsException,
    ProgramNotFoundException,
)


class ProgramService(BaseService):
    def __init__(
        self,
        db: Session,
    ) -> None:

        super().__init__(db)

        self.repo = ProgramRepository(db)

    # ---------------------------------
    # Helpers
    # ---------------------------------

    def _get_program(
        self,
        program_id: str,
        school_id: str,
    ) -> Program:

        program = self.repo.get_by_id(program_id)

        if program is None or program.school_id != school_id:
            raise ProgramNotFoundException()

        return program

    # ---------------------------------
    # List
    # ---------------------------------

    def list_programs(
        self,
        school_id: str,
    ) -> list[Program]:

        return self.repo.list_by_school(
            school_id,
        )

    # ---------------------------------
    # Get
    # ---------------------------------

    def get_program(
        self,
        program_id: str,
        school_id: str,
    ) -> Program:

        return self._get_program(
            program_id,
            school_id,
        )

    # ---------------------------------
    # Create
    # ---------------------------------

    def create_program(
        self,
        school_id: str,
        data: ProgramCreate,
    ) -> Program:

        if self.repo.exists_code(
            school_id,
            data.code,
        ):
            raise ProgramAlreadyExistsException()

        program = Program(
            school_id=school_id,
            **data.model_dump(),
        )

        with self.uow:
            self.repo.add(program)

            self.uow.commit()

        return program

    # ---------------------------------
    # Update
    # ---------------------------------

    def update_program(
        self,
        program_id: str,
        school_id: str,
        data: ProgramUpdate,
    ) -> Program:

        program = self._get_program(
            program_id,
            school_id,
        )

        values = data.model_dump(
            exclude_unset=True,
        )

        if "code" in values:
            existing = self.repo.get_by_code(
                school_id,
                values["code"],
            )

            if existing and existing.id != program.id:
                raise ProgramAlreadyExistsException()

        for field, value in values.items():
            setattr(
                program,
                field,
                value,
            )

        with self.uow:
            self.repo.update(program)

            self.uow.commit()

        return program

    # ---------------------------------
    # Delete
    # ---------------------------------

    def delete_program(
        self,
        program_id: str,
        school_id: str,
    ) -> None:

        program = self._get_program(
            program_id,
            school_id,
        )

        with self.uow:
            self.repo.delete(program)

            self.uow.commit()
