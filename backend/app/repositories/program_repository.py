from __future__ import annotations

from sqlalchemy.orm import Session

from app.repositories.base_repository import BaseRepository
from app.models.program import Program


class ProgramRepository(BaseRepository[Program]):
    model = Program

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    # ---------------------------------
    # By Id
    # ---------------------------------

    def get_by_id(
        self,
        program_id: str,
    ) -> Program | None:

        return self.get(program_id)

    # ---------------------------------
    # By Code
    # ---------------------------------

    def get_by_code(
        self,
        school_id: str,
        code: str,
    ) -> Program | None:

        return self.query.filter(
            Program.school_id == school_id,
            Program.code == code,
        ).first()

    # ---------------------------------
    # Exists Code
    # ---------------------------------

    def exists_code(
        self,
        school_id: str,
        code: str,
    ) -> bool:

        return (
            self.get_by_code(
                school_id,
                code,
            )
            is not None
        )

    # ---------------------------------
    # List By School
    # ---------------------------------

    def list_by_school(
        self,
        school_id: str,
    ) -> list[Program]:

        return (
            self.query.filter(
                Program.school_id == school_id,
            )
            .order_by(
                Program.name,
            )
            .all()
        )
