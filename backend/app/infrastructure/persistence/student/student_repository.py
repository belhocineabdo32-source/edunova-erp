from __future__ import annotations

from sqlalchemy import func, insert, or_, select, update
from sqlalchemy.orm import Session

from app.domains.enrollment.value_objects.enrollment_status import (
    EnrollmentStatus,
)
from app.domains.shared.exceptions import ConflictError
from app.domains.student.entities.student import Student
from app.domains.student.identifiers import StudentId
from app.domains.student.repositories import (
    StudentRepository,
    StudentSearchRepository,
)
from app.infrastructure.persistence.admission.admission_requests_table import (
    admission_requests_table,
)
from app.infrastructure.persistence.assessment.assessment_tables import (
    assessment_results_table,
)
from app.infrastructure.persistence.student.student_mapper import (
    row_to_student,
    student_to_row,
)
from app.infrastructure.persistence.student.student_tables import (
    students_table,
)
from app.models.enrollment import Enrollment

# Certified-consumer reference tables (ADR-037 §6 — read-only probe):
# the deactivate-guard counts live references from the three certified
# BCs WITHOUT writing them (single-writer discipline; Enrollment owns
# enrollments, Admission owns admission_requests, Assessment owns
# assessment_results).


class SqlAlchemyStudentRepository(StudentRepository, StudentSearchRepository):
    """Tenant-scoped Student repository (ADR-037 §9, P3).

    - every query/write filtered by ``tenant_id`` (``_scoped``); unscoped
      writes refused (ADR-028 §9)
    - optimistic locking: UPDATE ... WHERE version = base -> ConflictError
      (P4 — the ``version`` column is additive, ADR-037 §8)
    - commit-free: no commit/rollback here — UoW owns transactions
    - deactivate-guard (``count_references``): raw COUNT probe over the
      certified consumers — non-terminal enrollments + ANY admission
      request + ANY assessment roster row referencing the student
      (ADR-037 R-3)
    - uniqueness: ``find_by_student_code`` (application layer 409) AND
      the live PG unique ``uq_students_school_id_student_code`` (R-2 —
      dual enforcement; today service-level only, race -> 500)
    - single writer: Students only writes ``students`` — the legacy
      ``school_id`` column is written from the aggregate tenant (ADR-027
      mirror — no drift; BCMP-004/008/009 precedent)
    - CAP-01 ``search``: the paged read of ``StudentSearchRepository`` —
      ILIKE contains-match + ``LIMIT``/``OFFSET`` in SQL, never a Python
      slice over ``list_by_tenant``
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(students_table.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: StudentId) -> Student | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(students_table).where(
                        students_table.c.id == str(id)
                    )
                )
            )
            .mappings()
            .first()
        )
        return row_to_student(row) if row is not None else None

    def exists_by_id(self, id: StudentId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str) -> list[Student]:
        rows = (
            self._session.execute(
                select(students_table)
                .where(students_table.c.tenant_id == tenant_id)
                .order_by(students_table.c.created_at.desc())
            )
            .mappings()
            .all()
        )
        return [row_to_student(r) for r in rows]

    def search(
        self,
        tenant_id: str,
        term: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[Student]:
        """CAP-01 — one page of the tenant's students, resolved in SQL.

        The filter is a case-insensitive contains-match (``ILIKE`` on PG;
        ``lower() LIKE lower()`` on sqlite) over the seven authorized
        columns, and ``limit``/``offset`` are the statement's ``LIMIT``/
        ``OFFSET``: the database decides which rows travel, so the whole
        tenant is never materialized to be sliced afterwards.

        ``term is None`` is the unfiltered page (``GET /students`` without
        ``?q``); a term that is empty once stripped matches nothing rather
        than everything (Guardian ``search`` precedent — ADR-037 §18.10
        item 1's restraint). No normalisation, no fuzzy matching, no
        ranking, no relevance score, no de-duplication and no merge: the
        ``created_at`` desc + ``id`` order is a stable page order and
        carries no "best match" meaning.
        """
        statement = select(students_table).where(
            students_table.c.tenant_id == tenant_id
        )
        if term is not None:
            needle = term.strip()
            if not needle:
                return []
            pattern = f"%{needle}%"
            statement = statement.where(
                or_(
                    students_table.c.first_name.ilike(pattern),
                    students_table.c.last_name.ilike(pattern),
                    students_table.c.first_name_ar.ilike(pattern),
                    students_table.c.last_name_ar.ilike(pattern),
                    students_table.c.student_code.ilike(pattern),
                    students_table.c.phone.ilike(pattern),
                    students_table.c.email.ilike(pattern),
                )
            )
        rows = (
            self._session.execute(
                statement.order_by(
                    students_table.c.created_at.desc(),
                    students_table.c.id.asc(),
                )
                .limit(limit)
                .offset(offset)
            )
            .mappings()
            .all()
        )
        return [row_to_student(r) for r in rows]

    def find_by_student_code(
        self, tenant_id: str, student_code: str
    ) -> Student | None:
        row = (
            self._session.execute(
                select(students_table)
                .where(students_table.c.tenant_id == tenant_id)
                .where(students_table.c.student_code == student_code)
            )
            .mappings()
            .first()
        )
        return row_to_student(row) if row is not None else None

    def count_references(self, tenant_id: str, student_id: str) -> int:
        """ADR-037 R-3 — deactivate-guard probe: live references from
        the certified consumers (read-only, identity-anchor contract).
        Non-terminal enrollments + ANY admission request + ANY
        assessment roster row referencing the student."""

        enrollment_count = (
            self._session.execute(
                select(func.count())
                .select_from(Enrollment.__table__)
                .where(Enrollment.__table__.c.tenant_id == tenant_id)
                .where(
                    Enrollment.__table__.c.student_id == student_id
                )
                .where(
                    Enrollment.__table__.c.status.notin_(
                        EnrollmentStatus.terminal_statuses()
                    )
                )
            ).scalar_one()
        )
        admission_count = (
            self._session.execute(
                select(func.count())
                .select_from(admission_requests_table)
                .where(admission_requests_table.c.tenant_id == tenant_id)
                .where(admission_requests_table.c.student_id == student_id)
            ).scalar_one()
        )
        assessment_count = (
            self._session.execute(
                select(func.count())
                .select_from(assessment_results_table)
                .where(assessment_results_table.c.tenant_id == tenant_id)
                .where(assessment_results_table.c.student_id == student_id)
            ).scalar_one()
        )
        return (
            int(enrollment_count)
            + int(admission_count)
            + int(assessment_count)
        )

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, student: Student) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(students_table).values(
                **student_to_row(student, tenant_id=self._tenant_id)
            )
        )

    def update(self, student: Student) -> None:
        """Version-guarded aggregate UPDATE (P4)."""
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = student._base_version
        result = self._session.execute(
            self._scoped(
                update(students_table)
                .where(students_table.c.id == str(student.id))
                .where(students_table.c.version == expected_version)
            ).values(
                **student_to_row(student, tenant_id=self._tenant_id)
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Student",
                detail=(
                    f"Student {student.id} was modified by another "
                    "transaction"
                ),
            )
        student._base_version = student.version