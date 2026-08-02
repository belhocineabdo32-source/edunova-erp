from __future__ import annotations

from uuid import uuid4

from sqlalchemy import delete, exists, insert, select, update
from sqlalchemy.orm import Session

from app.domains.academic.entities.program import Program
from app.domains.academic.repositories import ProgramRepository
from app.domains.academic.value_objects.program_code import ProgramCode
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.program.program_mapper import (
    assessment_plan_to_row,
    book_package_to_row,
    level_to_row,
    program_to_row,
    row_to_program,
    row_to_program_no_levels,
)
from app.infrastructure.persistence.program.program_table import (
    assessment_plan_table,
    book_package_table,
    level_table,
    program_table,
)


class SqlAlchemyProgramRepository(ProgramRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def next_id(self) -> str:
        return str(uuid4())

    def add(self, program: Program) -> None:
        self._session.execute(
            insert(program_table).values(**program_to_row(program))
        )
        self._save_children(program)

    def get_by_id(self, program_id: str) -> Program | None:
        program_row = self._session.execute(
            select(program_table).where(program_table.c.id == program_id)
        ).mappings().one_or_none()
        if program_row is None:
            return None

        level_rows = self._session.execute(
            select(
                level_table,
                book_package_table.c.name.label("book_package_name"),
                book_package_table.c.description.label("book_package_description"),
                book_package_table.c.price_amount.label("book_package_price_amount"),
                book_package_table.c.price_currency.label("book_package_price_currency"),
                assessment_plan_table.c.name.label("assessment_plan_name"),
                assessment_plan_table.c.description.label("assessment_plan_description"),
            )
            .outerjoin(
                book_package_table,
                level_table.c.book_package_id == book_package_table.c.id,
            )
            .outerjoin(
                assessment_plan_table,
                level_table.c.assessment_plan_id == assessment_plan_table.c.id,
            )
            .where(level_table.c.program_id == program_id)
            .order_by(level_table.c.sequence_number)
        ).mappings().all()

        return row_to_program(program_row, list(level_rows))

    def exists_by_id(self, id: str) -> bool:
        result = self._session.execute(
            select(program_table.c.id).where(program_table.c.id == id)
        ).first()
        return result is not None

    def get_by_code(self, code: ProgramCode) -> Program | None:
        program_row = self._session.execute(
            select(program_table).where(program_table.c.code == str(code))
        ).mappings().one_or_none()
        if program_row is None:
            return None
        return self.get_by_id(program_row["id"])

    def exists_by_code(self, code: ProgramCode) -> bool:
        result = self._session.execute(
            select(
                exists(
                    select(program_table).where(program_table.c.code == str(code))
                ).correlate()
            )
        )
        return bool(result.scalar_one())

    def update(self, program: Program) -> None:
        expected_version = program._base_token.version
        result = self._session.execute(
            update(program_table)
            .where(program_table.c.id == program.id)
            .where(program_table.c.version == expected_version)
            .values(**program_to_row(program))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Program",
                detail=f"Program {program.id} was modified by another transaction",
            )

        self._delete_children(program.id)
        self._save_children(program)

    def list_all(self) -> list[Program]:
        rows = self._session.execute(
            select(program_table).order_by(program_table.c.name)
        ).mappings().all()
        return [row_to_program_no_levels(r) for r in rows]

    def get_active(self) -> list[Program]:
        rows = self._session.execute(
            select(program_table)
            .where(program_table.c.status == "ACTIVE")
            .order_by(program_table.c.name)
        ).mappings().all()
        return [row_to_program_no_levels(r) for r in rows]

    def get(self, object_id: str) -> Program | None:
        return self.get_by_id(object_id)

    def remove(self, obj: Program) -> None:
        self._delete_children(obj.id)
        self._session.execute(
            delete(program_table).where(program_table.c.id == obj.id)
        )

    def exists(self, **filters: object) -> bool:
        query = select(program_table.c.id)
        for key, value in filters.items():
            column = getattr(program_table.c, key, None)
            if column is not None:
                query = query.where(column == value)
            else:
                msg = f"Unknown filter column: {key}"
                raise ValueError(msg)
        result = self._session.execute(query).first()
        return result is not None

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _save_children(self, program: Program) -> None:
        for level in program.levels:
            if level.book_package:
                self._session.execute(
                    insert(book_package_table).values(**book_package_to_row(level.book_package))
                )
            if level.assessment_plan:
                self._session.execute(
                    insert(assessment_plan_table).values(**assessment_plan_to_row(level.assessment_plan))
                )
            self._session.execute(
                insert(level_table).values(**level_to_row(level, program.id))
            )

    def _delete_children(self, program_id: str) -> None:
        level_ids = self._session.execute(
            select(level_table.c.id).where(level_table.c.program_id == program_id)
        ).scalars().all()

        if level_ids:
            bp_ids = self._session.execute(
                select(level_table.c.book_package_id)
                .where(level_table.c.program_id == program_id)
                .where(level_table.c.book_package_id.isnot(None))
            ).scalars().all()
            ap_ids = self._session.execute(
                select(level_table.c.assessment_plan_id)
                .where(level_table.c.program_id == program_id)
                .where(level_table.c.assessment_plan_id.isnot(None))
            ).scalars().all()

            self._session.execute(
                delete(level_table).where(level_table.c.program_id == program_id)
            )

            for bp_id in bp_ids:
                if bp_id:
                    self._session.execute(
                        delete(book_package_table).where(book_package_table.c.id == bp_id)
                    )
            for ap_id in ap_ids:
                if ap_id:
                    self._session.execute(
                        delete(assessment_plan_table).where(assessment_plan_table.c.id == ap_id)
                    )
