from uuid import uuid4

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.enrollment.entities.group_assignment import GroupAssignment
from app.domains.enrollment.repositories import EnrollmentRepository
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import EnrollmentId
from app.infrastructure.persistence.enrollment.enrollment_mapper import (
    TERMINAL_STORAGE_STATUSES,
    assignment_to_row,
    enrollment_to_row,
    row_to_assignment,
    row_to_enrollment,
    status_to_storage,
)
from app.infrastructure.persistence.enrollment.enrollment_table import (
    assignment_table,
    enrollment_table,
)


class SqlAlchemyEnrollmentRepository(EnrollmentRepository):
    """Tenant-scoped enrollment repository (ADR-029 §6.4/§9).

    Every query is filtered by ``tenant_id`` (ID-008A F4 pattern). ``add()``
    refuses unscoped writes. Group-assignment history is loaded with the
    aggregate and persisted on update (ADR-029 §6.6).
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(enrollment_table.c.tenant_id == self._tenant_id)
        return query

    def next_id(self) -> EnrollmentId:
        return EnrollmentId(str(uuid4()))

    def add(self, enrollment: Enrollment) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(enrollment_table).values(
                **enrollment_to_row(enrollment, tenant_id=self._tenant_id)
            )
        )
        for assignment in enrollment.group_assignments:
            self._session.execute(
                insert(assignment_table).values(
                    **assignment_to_row(assignment, self._tenant_id)
                )
            )
            object.__setattr__(assignment, "_persisted", True)

    def get_by_id(self, enrollment_id: EnrollmentId) -> Enrollment | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(enrollment_table)
                    .where(enrollment_table.c.id == str(enrollment_id))
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None
        assignments = self.list_assignments(enrollment_id)
        return row_to_enrollment(row, assignments=assignments)

    def list_assignments(self, enrollment_id: EnrollmentId) -> list[GroupAssignment]:
        query = select(assignment_table).where(
            assignment_table.c.enrollment_id == str(enrollment_id)
        )
        if self._tenant_id is not None:
            query = query.where(assignment_table.c.tenant_id == self._tenant_id)
        rows = (
            self._session.execute(query.order_by(assignment_table.c.assigned_at))
            .mappings()
            .all()
        )
        return [row_to_assignment(r) for r in rows]

    def update(self, enrollment: Enrollment) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = enrollment._base_token.version
        result = self._session.execute(
            self._scoped(
                update(enrollment_table)
                .where(enrollment_table.c.id == str(enrollment.id))
                .where(enrollment_table.c.version == expected_version)
            ).values(**enrollment_to_row(enrollment, tenant_id=self._tenant_id))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Enrollment",
                detail=f"Enrollment {enrollment.id} was modified by another transaction",
            )
        for assignment in enrollment.group_assignments:
            if assignment._persisted:
                self._session.execute(
                    update(assignment_table)
                    .where(assignment_table.c.id == assignment.id)
                    .values(ended_at=assignment.ended_at)
                )
            else:
                self._session.execute(
                    insert(assignment_table).values(
                        **assignment_to_row(assignment, self._tenant_id or enrollment.tenant_id)
                    )
                )
                object.__setattr__(assignment, "_persisted", True)

    def list_all(self) -> list[Enrollment]:
        rows = (
            self._session.execute(
                self._scoped(
                    select(enrollment_table).order_by(enrollment_table.c.created_at)
                )
            )
            .mappings()
            .all()
        )
        return [row_to_enrollment(r) for r in rows]

    def list_by_status(self, status: str) -> list[Enrollment]:
        rows = (
            self._session.execute(
                self._scoped(
                    select(enrollment_table)
                    .where(enrollment_table.c.status == status_to_storage(status))
                    .order_by(enrollment_table.c.created_at)
                )
            )
            .mappings()
            .all()
        )
        return [row_to_enrollment(r) for r in rows]

    def list_by_student(self, student_id: str) -> list[Enrollment]:
        rows = (
            self._session.execute(
                self._scoped(
                    select(enrollment_table)
                    .where(enrollment_table.c.student_id == student_id)
                    .order_by(enrollment_table.c.created_at)
                )
            )
            .mappings()
            .all()
        )
        return [row_to_enrollment(r) for r in rows]

    def list_by_group(self, group_id: str) -> list[Enrollment]:
        rows = (
            self._session.execute(
                self._scoped(
                    select(enrollment_table)
                    .where(enrollment_table.c.current_group_id == group_id)
                    .order_by(enrollment_table.c.created_at)
                )
            )
            .mappings()
            .all()
        )
        return [row_to_enrollment(r) for r in rows]

    def has_open_for_student_subject(
        self, tenant_id: str, student_id: str, subject_id: str
    ) -> bool:
        row = (
            self._session.execute(
                select(enrollment_table.c.id)
                .where(enrollment_table.c.tenant_id == tenant_id)
                .where(enrollment_table.c.student_id == student_id)
                .where(enrollment_table.c.subject_id == subject_id)
                .where(
                    enrollment_table.c.status.notin_(TERMINAL_STORAGE_STATUSES)
                )
            )
            .mappings()
            .first()
        )
        return row is not None

    def get(self, object_id: str) -> Enrollment | None:
        eid = EnrollmentId(object_id) if not isinstance(object_id, EnrollmentId) else object_id
        return self.get_by_id(eid)

    def exists_by_id(self, id: EnrollmentId) -> bool:
        row = (
            self._session.execute(
                self._scoped(
                    select(enrollment_table.c.id).where(
                        enrollment_table.c.id == str(id)
                    )
                )
            )
            .mappings()
            .one_or_none()
        )
        return row is not None

    def remove(self, enrollment: Enrollment) -> None:
        if self._tenant_id is None:
            raise ValueError("remove() requires a tenant_id")
        self._session.execute(
            self._scoped(
                delete(enrollment_table).where(
                    enrollment_table.c.id == str(enrollment.id)
                )
            )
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
        row = self._session.execute(self._scoped(query)).mappings().one_or_none()
        return row is not None
