from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from uuid import uuid4

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.shared.exceptions import ConflictError
from app.domains.teaching.entities.lesson import Lesson
from app.domains.teaching.repositories import LessonRepository
from app.infrastructure.persistence.teaching.lesson_mapper import (
    lesson_to_row,
    row_to_lesson,
)
from app.infrastructure.persistence.teaching.lesson_table import lesson_table


class SqlAlchemyLessonRepository(LessonRepository):
    """Tenant-scoped lesson repository (BCMP-001 / ADR-028 §9).

    Every query filters by ``tenant_id`` (ID-008A F4 pattern — no
    cross-tenant reads). ``tenant_id=None`` disables scoping and is used ONLY
    by the ownership probe in the API adapter (to distinguish 403 vs 404); no
    unscoped data is ever returned to callers.
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(lesson_table.c.tenant_id == self._tenant_id)
        return query

    @staticmethod
    def _in_date_range(query, date_from: date | None, date_to: date | None):
        """ACT-09 (S-6): apply the optional calendar-date bounds in SQL.

        Both bounds are INCLUSIVE. ``date_to`` is expanded to the start of the
        following day so a lesson at any time on that day is inside the range
        (the column is a timestamp, not a date). A lesson with no date is
        excluded from any bounded range - an absent date is not a match.
        """
        if date_from is None and date_to is None:
            return query
        query = query.where(lesson_table.c.date.is_not(None))
        if date_from is not None:
            query = query.where(
                lesson_table.c.date
                >= datetime.combine(date_from, time.min, tzinfo=timezone.utc)
            )
        if date_to is not None:
            query = query.where(
                lesson_table.c.date
                < datetime.combine(
                    date_to + timedelta(days=1), time.min, tzinfo=timezone.utc
                )
            )
        return query

    def next_id(self) -> str:
        return str(uuid4())

    def add(self, lesson: Lesson) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(lesson_table).values(
                **lesson_to_row(lesson, tenant_id=self._tenant_id)
            )
        )

    def get_by_id(self, lesson_id: str) -> Lesson | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(lesson_table).where(lesson_table.c.id == lesson_id)
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None
        return row_to_lesson(row)

    def exists_by_id(self, id: str) -> bool:
        result = self._session.execute(
            self._scoped(
                select(lesson_table.c.id).where(lesson_table.c.id == id)
            )
        ).first()
        return result is not None

    def update(self, lesson: Lesson) -> None:
        expected_version = lesson._base_token.version
        result = self._session.execute(
            self._scoped(
                update(lesson_table)
                .where(lesson_table.c.id == lesson.id)
                .where(lesson_table.c.version == expected_version)
            ).values(**lesson_to_row(lesson))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Lesson",
                detail=f"Lesson {lesson.id} was modified by another transaction",
            )

    def list_all(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Lesson]:
        rows = (
            self._session.execute(
                self._in_date_range(
                    self._scoped(
                        select(lesson_table).order_by(lesson_table.c.created_at)
                    ),
                    date_from,
                    date_to,
                )
            )
            .mappings()
            .all()
        )
        return [row_to_lesson(r) for r in rows]

    def list_by_group(
        self,
        group_id: str,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Lesson]:
        rows = (
            self._session.execute(
                self._in_date_range(
                    self._scoped(
                        select(lesson_table)
                        .where(lesson_table.c.group_id == group_id)
                        .order_by(lesson_table.c.created_at)
                    ),
                    date_from,
                    date_to,
                )
            )
            .mappings()
            .all()
        )
        return [row_to_lesson(r) for r in rows]

    def list_by_teacher(
        self,
        teacher_id: str,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Lesson]:
        rows = (
            self._session.execute(
                self._in_date_range(
                    self._scoped(
                        select(lesson_table)
                        .where(lesson_table.c.teacher_id == teacher_id)
                        .order_by(lesson_table.c.created_at)
                    ),
                    date_from,
                    date_to,
                )
            )
            .mappings()
            .all()
        )
        return [row_to_lesson(r) for r in rows]

    def list_by_status(
        self,
        status: str,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Lesson]:
        rows = (
            self._session.execute(
                self._in_date_range(
                    self._scoped(
                        select(lesson_table)
                        .where(lesson_table.c.status == status)
                        .order_by(lesson_table.c.created_at)
                    ),
                    date_from,
                    date_to,
                )
            )
            .mappings()
            .all()
        )
        return [row_to_lesson(r) for r in rows]

    def count_completed_in_level(
        self, program_code: str, level_code: str
    ) -> int:
        row = (
            self._session.execute(
                self._scoped(
                    select(lesson_table.c.id)
                    .where(lesson_table.c.program_code == program_code)
                    .where(lesson_table.c.level_code == level_code)
                    .where(lesson_table.c.status == "COMPLETED")
                )
            )
            .mappings()
            .all()
        )
        return len(row)

    def get(self, object_id: str) -> Lesson | None:
        return self.get_by_id(object_id)

    def remove(self, lesson: Lesson) -> None:
        if self._tenant_id is None:
            raise ValueError("remove() requires a tenant_id")
        self._session.execute(
            delete(lesson_table).where(lesson_table.c.id == lesson.id)
        )

    def exists(self, **filters: object) -> bool:
        query = select(lesson_table.c.id)
        for key, value in filters.items():
            column = getattr(lesson_table.c, key, None)
            if column is not None:
                query = query.where(column == value)
            else:
                msg = f"Unknown filter column: {key}"
                raise ValueError(msg)
        result = self._session.execute(self._scoped(query)).first()
        return result is not None
