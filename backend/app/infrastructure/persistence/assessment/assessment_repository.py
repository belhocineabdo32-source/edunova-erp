from __future__ import annotations

from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.orm import Session

from app.domains.assessment.entities.assessment import Assessment
from app.domains.assessment.identifiers import AssessmentId
from app.domains.assessment.repositories import AssessmentRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.assessment.assessment_mapper import (
    assessment_note_to_row,
    assessment_result_to_row,
    assessment_to_row,
    row_to_assessment,
    row_to_assessment_note,
    row_to_assessment_result,
)
from app.infrastructure.persistence.assessment.assessment_tables import (
    assessment_notes_table,
    assessment_results_table,
    assessments_table,
)


class SqlAlchemyAssessmentRepository(AssessmentRepository):
    """Tenant-scoped Assessment repository (ADR-034 §6/§11, P3) — the
    aggregate owns its children (results = the roster, notes).

    - every query/write filtered by ``tenant_id`` (``_scoped``); unscoped
      writes refused (ADR-028 §9)
    - optimistic locking: UPDATE ... WHERE version = base -> ConflictError
      (P4)
    - commit-free: no commit/rollback here — UoW owns transactions
    - delete guard (ADR-034 §5.6): the assessment is referenced by its own
      results/notes children — raw COUNT probes -> ConflictError -> 409
      (BCMP-003/004/005/006 ``_assert_not_referenced`` pattern;
      conservative non-tenant-scoped per BCMP-003 O-3 precedent)
    - children are re-synced inside the version-guarded UPDATE (the roster
      rows are the aggregate's per-student results; notes are append-only)
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(
                assessments_table.c.tenant_id == self._tenant_id
            )
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: AssessmentId) -> Assessment | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(assessments_table).where(
                        assessments_table.c.id == str(id)
                    )
                )
            )
            .mappings()
            .first()
        )
        if row is None:
            return None
        assessment = row_to_assessment(row)
        self._load_children(assessment)
        return assessment

    def exists_by_id(self, id: AssessmentId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str) -> list[Assessment]:
        """Tenant-scoped list ordered ``created_at`` desc (query parity —
        ADR-034 §7)."""
        rows = (
            self._session.execute(
                select(assessments_table)
                .where(assessments_table.c.tenant_id == tenant_id)
                .order_by(assessments_table.c.created_at.desc())
            )
            .mappings()
            .all()
        )
        return [self._with_children(row_to_assessment(r)) for r in rows]

    def list_by_status(
        self, tenant_id: str, status: str
    ) -> list[Assessment]:
        rows = (
            self._session.execute(
                select(assessments_table)
                .where(assessments_table.c.tenant_id == tenant_id)
                .where(assessments_table.c.status == status)
                .order_by(assessments_table.c.created_at.desc())
            )
            .mappings()
            .all()
        )
        return [self._with_children(row_to_assessment(r)) for r in rows]

    def list_by_group(
        self, tenant_id: str, group_id: str
    ) -> list[Assessment]:
        rows = (
            self._session.execute(
                select(assessments_table)
                .where(assessments_table.c.tenant_id == tenant_id)
                .where(assessments_table.c.group_id == group_id)
                .order_by(assessments_table.c.created_at.desc())
            )
            .mappings()
            .all()
        )
        return [self._with_children(row_to_assessment(r)) for r in rows]

    def list_by_student(
        self, tenant_id: str, student_id: str
    ) -> list[Assessment]:
        """Assessments whose roster includes the student (ADR-034 §7 —
        ListAssessmentsByStudent; joined through the per-student result
        rows)."""
        rows = (
            self._session.execute(
                select(assessments_table)
                .join(
                    assessment_results_table,
                    assessment_results_table.c.assessment_id
                    == assessments_table.c.id,
                )
                .where(assessments_table.c.tenant_id == tenant_id)
                .where(
                    assessment_results_table.c.student_id == student_id
                )
                .distinct()
                .order_by(assessments_table.c.created_at.desc())
            )
            .mappings()
            .all()
        )
        return [self._with_children(row_to_assessment(r)) for r in rows]

    def _load_children(self, assessment: Assessment) -> None:
        results = (
            self._session.execute(
                select(assessment_results_table)
                .where(
                    assessment_results_table.c.assessment_id
                    == str(assessment.id)
                )
                .order_by(assessment_results_table.c.student_id)
            )
            .mappings()
            .all()
        )
        notes = (
            self._session.execute(
                select(assessment_notes_table)
                .where(
                    assessment_notes_table.c.assessment_id
                    == str(assessment.id)
                )
                .order_by(assessment_notes_table.c.created_at)
            )
            .mappings()
            .all()
        )
        assessment.results = [
            row_to_assessment_result(r) for r in results
        ]
        assessment.notes = [row_to_assessment_note(n) for n in notes]

    def _with_children(self, assessment: Assessment) -> Assessment:
        self._load_children(assessment)
        return assessment

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, assessment: Assessment) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(assessments_table).values(
                **assessment_to_row(assessment, tenant_id=self._tenant_id)
            )
        )
        self._insert_children(assessment)

    def _insert_children(self, assessment: Assessment) -> None:
        for result in assessment.results:
            self._session.execute(
                insert(assessment_results_table).values(
                    **assessment_result_to_row(
                        result, tenant_id=self._tenant_id or ""
                    )
                )
            )
        for note in assessment.notes:
            self._session.execute(
                insert(assessment_notes_table).values(
                    **assessment_note_to_row(
                        note, tenant_id=self._tenant_id or ""
                    )
                )
            )

    def update(self, assessment: Assessment) -> None:
        """Version-guarded aggregate UPDATE (P4) + child re-sync (results
        are the roster — upserted by id; notes are append-only). Children
        rows are always tenant-scoped by their own tenant_id column."""
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = assessment._base_version
        result = self._session.execute(
            self._scoped(
                update(assessments_table)
                .where(assessments_table.c.id == str(assessment.id))
                .where(assessments_table.c.version == expected_version)
            ).values(
                **assessment_to_row(assessment, tenant_id=self._tenant_id)
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Assessment",
                detail=(
                    f"Assessment {assessment.id} was modified by another "
                    "transaction"
                ),
            )
        assessment._base_version = assessment.version

        # Children sync — delete-then-reinsert inside the same UoW
        # transaction (the aggregate's results/notes are the source of
        # truth; idempotent and version-guarded by the parent row).
        self._session.execute(
            delete(assessment_results_table).where(
                assessment_results_table.c.assessment_id
                == str(assessment.id)
            )
        )
        self._session.execute(
            delete(assessment_notes_table).where(
                assessment_notes_table.c.assessment_id
                == str(assessment.id)
            )
        )
        self._insert_children(assessment)

    def remove(self, assessment: Assessment) -> None:
        """Delete guard (ADR-034 §5.6): referenced by its own results/notes
        children -> ConflictError -> 409 (raw COUNT, conservative
        non-tenant-scoped per BCMP-003 O-3 precedent); the DDD layer never
        cascades. No ratified command reaches this path — PUBLISHED is
        terminal (ADR-034 §7)."""
        if self._tenant_id is None:
            raise ValueError("remove() requires a tenant_id")
        result_count = self._session.execute(
            select(func.count())
            .select_from(assessment_results_table)
            .where(
                assessment_results_table.c.assessment_id == str(assessment.id)
            )
        ).scalar_one()
        note_count = self._session.execute(
            select(func.count())
            .select_from(assessment_notes_table)
            .where(
                assessment_notes_table.c.assessment_id == str(assessment.id)
            )
        ).scalar_one()
        if result_count or note_count:
            raise ConflictError(
                entity_type="Assessment",
                detail=(
                    f"Assessment {assessment.id} has {result_count} result(s) "
                    f"and {note_count} note(s) and cannot be deleted"
                ),
            )
        self._session.execute(
            self._scoped(
                delete(assessments_table).where(
                    assessments_table.c.id == str(assessment.id)
                )
            )
        )