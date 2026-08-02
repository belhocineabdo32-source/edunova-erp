from uuid import uuid4

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.enrollment.repositories import EnrollmentRepository
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import EnrollmentId
from app.infrastructure.persistence.enrollment.enrollment_mapper import (
    enrollment_to_row,
    row_to_enrollment,
)
from app.infrastructure.persistence.enrollment.enrollment_table import enrollment_table


class SqlAlchemyEnrollmentRepository(EnrollmentRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def next_id(self) -> EnrollmentId:
        return EnrollmentId(str(uuid4()))

    def add(self, enrollment: Enrollment) -> None:
        self._session.execute(
            insert(enrollment_table).values(**enrollment_to_row(enrollment))
        )

    def get_by_id(self, enrollment_id: EnrollmentId) -> Enrollment | None:
        row = (
            self._session.execute(
                select(enrollment_table).where(enrollment_table.c.id == str(enrollment_id))
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None
        return row_to_enrollment(row)

    def update(self, enrollment: Enrollment) -> None:
        expected_version = enrollment._base_token.version
        result = self._session.execute(
            update(enrollment_table)
            .where(enrollment_table.c.id == str(enrollment.id))
            .where(enrollment_table.c.version == expected_version)
            .values(**enrollment_to_row(enrollment))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Enrollment",
                detail=f"Enrollment {enrollment.id} was modified by another transaction",
            )

    def list_all(self) -> list[Enrollment]:
        rows = (
            self._session.execute(
                select(enrollment_table).order_by(enrollment_table.c.created_at)
            )
            .mappings()
            .all()
        )
        return [row_to_enrollment(r) for r in rows]

    def list_by_status(self, status: str) -> list[Enrollment]:
        rows = (
            self._session.execute(
                select(enrollment_table)
                .where(enrollment_table.c.status == status)
                .order_by(enrollment_table.c.created_at)
            )
            .mappings()
            .all()
        )
        return [row_to_enrollment(r) for r in rows]

    def list_by_student(self, student_id: str) -> list[Enrollment]:
        rows = (
            self._session.execute(
                select(enrollment_table)
                .where(enrollment_table.c.student_id == student_id)
                .order_by(enrollment_table.c.created_at)
            )
            .mappings()
            .all()
        )
        return [row_to_enrollment(r) for r in rows]

    def list_by_group(self, group_id: str) -> list[Enrollment]:
        rows = (
            self._session.execute(
                select(enrollment_table)
                .where(enrollment_table.c.group_id == group_id)
                .order_by(enrollment_table.c.created_at)
            )
            .mappings()
            .all()
        )
        return [row_to_enrollment(r) for r in rows]

    def get(self, object_id: str) -> Enrollment | None:
        eid = EnrollmentId(object_id) if not isinstance(object_id, EnrollmentId) else object_id
        return self.get_by_id(eid)

    def exists_by_id(self, id: EnrollmentId) -> bool:
        row = (
            self._session.execute(
                select(enrollment_table.c.id).where(enrollment_table.c.id == str(id))
            )
            .mappings()
            .one_or_none()
        )
        return row is not None

    def remove(self, enrollment: Enrollment) -> None:
        self._session.execute(
            delete(enrollment_table).where(enrollment_table.c.id == str(enrollment.id))
        )

    def exists(self, **filters: object) -> bool:
        query = select(enrollment_table)
        for col, val in filters.items():
            if hasattr(enrollment_table.c, col):
                if isinstance(val, EnrollmentId):
                    val = str(val)
                query = query.where(
                    getattr(enrollment_table.c, col) == val
                )
        row = self._session.execute(query).mappings().one_or_none()
        return row is not None
