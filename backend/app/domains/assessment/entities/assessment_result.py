from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from app.domains.assessment.exceptions import InvalidAssessmentResultError
from app.domains.assessment.identifiers import AssessmentResultId
from app.domains.shared.entity import Entity

# Ratified tokens / shapes (ADR-034 §5.3).
_PASS_FAIL_TOKENS = frozenset({"PASS", "FAIL"})
_GRADE_MAX = 2  # `assessment_results.overall_grade` VARCHAR(2)


@dataclass(kw_only=True)
class AssessmentResult(Entity[AssessmentResultId]):
    """Per-student child entity (ADR-034 §5.3) — 1:N child of the
    Assessment aggregate, 1:1 with the new ``assessment_results`` table
    (UNIQUE (assessment_id, student_id) — one result per student per
    assessment; island entity invariant ``_find_result``).

    ``student_id`` is a FK identity anchor (R-2 — no snapshot). Outcome
    fields are the ratified set: overall_score / overall_grade / pass_fail
    (PASS|FAIL tokens) / teacher_comments. NOT an aggregate — no version
    column (ADR-034 §11); ``varchar`` semantics guarded at the boundary.
    """

    tenant_id: str
    assessment_id: str
    student_id: str
    overall_score: Decimal | None = None
    overall_grade: str | None = None
    pass_fail: str | None = None
    teacher_comments: str | None = None
    recorded_by: str | None = None
    recorded_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        assessment_id: str,
        student_id: str,
        result_id: AssessmentResultId | None = None,
    ) -> "AssessmentResult":
        """Create an empty roster result row (ADR-034 §5.2 — the roster is
        persisted as per-student result rows at create). Outcome fields are
        filled later by RecordResult."""

        return AssessmentResult(
            id=result_id or AssessmentResultId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            assessment_id=assessment_id,
            student_id=student_id,
        )

    def record(
        self,
        *,
        overall_score: Decimal | None = None,
        overall_grade: str | None = None,
        pass_fail: str | None = None,
        teacher_comments: str | None = None,
        recorded_by: str | None = None,
        recorded_at: datetime | None = None,
    ) -> None:
        """Fill the outcome fields (ADR-034 §7 RecordResult). Ratified
        shapes: pass_fail must be a PASS|FAIL token when given; grade at
        most 2 chars (VARCHAR(2) parity); score is Decimal(6,2) —
        bounded at the boundary to 6 significant digits."""

        if pass_fail is not None and pass_fail not in _PASS_FAIL_TOKENS:
            raise InvalidAssessmentResultError(
                "pass_fail must be one of PASS, FAIL"
            )
        if overall_grade is not None and len(overall_grade) > _GRADE_MAX:
            raise InvalidAssessmentResultError(
                f"overall_grade must be at most {_GRADE_MAX} characters"
            )
        self.overall_score = overall_score
        self.overall_grade = overall_grade
        self.pass_fail = pass_fail
        self.teacher_comments = teacher_comments
        self.recorded_by = recorded_by
        self.recorded_at = recorded_at or datetime.now(UTC)

    @property
    def is_passing(self) -> bool:
        return self.pass_fail == "PASS"