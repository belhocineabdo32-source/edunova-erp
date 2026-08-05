from __future__ import annotations

from sqlalchemy import func, insert, select, update
from sqlalchemy.orm import Session

from app.domains.enrollment.value_objects.enrollment_status import (
    EnrollmentStatus,
)
from app.domains.shared.exceptions import ConflictError
from app.domains.subject.entities.subject import Subject
from app.domains.subject.identifiers import SubjectId
from app.domains.subject.repositories import SubjectRepository
from app.infrastructure.persistence.subject.subject_mapper import (
    row_to_subject,
    subject_to_row,
)
from app.infrastructure.persistence.subject.subject_tables import (
    subjects_table,
)
from app.models.enrollment import Enrollment
from app.models.group import Group

# Certified-consumer reference tables (ADR-036 §6 — read-only probe):
# the deactivate-guard counts live references from the two certified
# BCs WITHOUT writing them (single-writer discipline; Enrollment owns
# enrollments, Group owns groups).


class SqlAlchemySubjectRepository(SubjectRepository):
    """Tenant-scoped Subject repository (ADR-036 §9, P3).

    - every query/write filtered by ``tenant_id`` (``_scoped``); unscoped
      writes refused (ADR-028 §9)
    - optimistic locking: UPDATE ... WHERE version = base -> ConflictError
      (P4 — the ``version`` column is additive, ADR-036 §8)
    - commit-free: no commit/rollback here — UoW owns transactions
    - deactivate-guard (``count_references``): raw COUNT probe over the
      certified consumers — non-terminal enrollments + any group
      referencing the subject (ADR-036 R-3/R-4)
    - single writer: Subjects only writes ``subjects`` — the legacy
      ``school_id`` column is written from the aggregate tenant (ADR-027
      mirror — no drift; BCMP-004 precedent)
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(subjects_table.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: SubjectId) -> Subject | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(subjects_table).where(
                        subjects_table.c.id == str(id)
                    )
                )
            )
            .mappings()
            .first()
        )
        return row_to_subject(row) if row is not None else None

    def exists_by_id(self, id: SubjectId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str) -> list[Subject]:
        rows = (
            self._session.execute(
                select(subjects_table)
                .where(subjects_table.c.tenant_id == tenant_id)
                .order_by(subjects_table.c.created_at.desc())
            )
            .mappings()
            .all()
        )
        return [row_to_subject(r) for r in rows]

    def find_by_code(self, tenant_id: str, code: str) -> Subject | None:
        row = (
            self._session.execute(
                select(subjects_table)
                .where(subjects_table.c.tenant_id == tenant_id)
                .where(subjects_table.c.code == code)
            )
            .mappings()
            .first()
        )
        return row_to_subject(row) if row is not None else None

    def find_by_name(self, tenant_id: str, name: str) -> Subject | None:
        row = (
            self._session.execute(
                select(subjects_table)
                .where(subjects_table.c.tenant_id == tenant_id)
                .where(subjects_table.c.name == name)
            )
            .mappings()
            .first()
        )
        return row_to_subject(row) if row is not None else None

    def count_references(self, tenant_id: str, subject_id: str) -> int:
        """ADR-036 R-3/R-4 — deactivate-guard probe: live references from
        the certified consumers (read-only, identity-anchor contract).
        Non-terminal enrollments + ANY group referencing the subject."""

        enrollment_count = (
            self._session.execute(
                select(func.count())
                .select_from(Enrollment.__table__)
                .where(Enrollment.__table__.c.tenant_id == tenant_id)
                .where(
                    Enrollment.__table__.c.subject_id == subject_id
                )
                .where(
                    Enrollment.__table__.c.status.notin_(
                        EnrollmentStatus.terminal_statuses()
                    )
                )
            ).scalar_one()
        )
        group_count = (
            self._session.execute(
                select(func.count())
                .select_from(Group.__table__)
                .where(Group.__table__.c.tenant_id == tenant_id)
                .where(Group.__table__.c.subject_id == subject_id)
            ).scalar_one()
        )
        return int(enrollment_count) + int(group_count)

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, subject: Subject) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(subjects_table).values(
                **subject_to_row(subject, tenant_id=self._tenant_id)
            )
        )

    def update(self, subject: Subject) -> None:
        """Version-guarded aggregate UPDATE (P4)."""
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = subject._base_version
        result = self._session.execute(
            self._scoped(
                update(subjects_table)
                .where(subjects_table.c.id == str(subject.id))
                .where(subjects_table.c.version == expected_version)
            ).values(
                **subject_to_row(subject, tenant_id=self._tenant_id)
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Subject",
                detail=(
                    f"Subject {subject.id} was modified by another "
                    "transaction"
                ),
            )
        subject._base_version = subject.version