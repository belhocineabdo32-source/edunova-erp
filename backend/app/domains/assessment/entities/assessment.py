from __future__ import annotations

import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal

from app.domains.assessment.entities.assessment_note import AssessmentNote
from app.domains.assessment.entities.assessment_result import AssessmentResult
from app.domains.assessment.events.assessment_completed import AssessmentCompleted
from app.domains.assessment.events.assessment_published import AssessmentPublished
from app.domains.assessment.events.assessment_scheduled import AssessmentScheduled
from app.domains.assessment.events.assessment_started import AssessmentStarted
from app.domains.assessment.events.student_failed import StudentFailed
from app.domains.assessment.events.student_passed import StudentPassed
from app.domains.assessment.exceptions import (
    InvalidAssessmentResultError,
    InvalidAssessmentStateError,
)
from app.domains.assessment.identifiers import AssessmentId
from app.domains.assessment.value_objects.assessment_status import AssessmentStatus
from app.domains.shared.aggregate_root import AggregateRoot


@dataclass(kw_only=True)
class Assessment(AggregateRoot[AssessmentId]):
    """Production-aligned Assessment aggregate (ADR-034 §5.2) — 1:1 with
    the new ``assessments`` table.

    Tenant-by-construction (R-1): ``tenant_id`` on every row. Program/
    Level/Group are REFERENCE IDENTITY only (``program_id`` -> ``programs.id``,
    ``level_id`` -> ``levels.id``, ``group_id`` -> ``groups.id`` — R-2; no
    snapshots, no duplicated vocabulary). ``results`` is the per-student
    roster (1 row per student — UNIQUE (assessment_id, student_id));
    ``notes`` are lifecycle-neutral annotations. NO type dimension, no
    unit_number, no skill machinery (R-3 — all 6 island types rejected).

    Lifecycle (ADR-034 §7): SCHEDULED -> IN_PROGRESS -> COMPLETED ->
    PUBLISHED (TERMINAL); reschedule IN_PROGRESS -> SCHEDULED; reopen
    COMPLETED -> IN_PROGRESS. Every transition is command-mapped and
    version-guarded (P4).
    """

    tenant_id: str
    # D2-C Subject-only assessment anchor. Program/Level are optional; NULL
    # means the real academic structure does not use them.
    subject_id: str | None = None
    program_id: str | None = None
    level_id: str | None = None
    status: AssessmentStatus = AssessmentStatus.SCHEDULED
    group_id: str | None = None
    scheduled_date: date | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    results: list[AssessmentResult] = field(default_factory=list)
    notes: list[AssessmentNote] = field(default_factory=list)

    @staticmethod
    def create(
        *,
        tenant_id: str,
        student_ids: Iterable[str],
        subject_id: str | None = None,
        program_id: str | None = None,
        level_id: str | None = None,
        group_id: str | None = None,
        scheduled_date: date | None = None,
        assessment_id: AssessmentId | None = None,
    ) -> "Assessment":
        """Create a SCHEDULED assessment (CreateAssessment).

        Program/level/group/student same-tenant existence probes happen at
        the application layer (``_AssessmentReferenceValidator``, ADR-034
        §5.4 — parity 404). D2-C adds the Subject-only anchor: an assessment
        without a Program must carry a Subject, and a Level always requires
        its Program. Roster invariant: at least one student (island
        invariant, ADR-034 §5.2) — the roster is persisted as per-student
        result rows at create. No status transition happens here."""

        if program_id is None and subject_id is None:
            raise InvalidAssessmentConfigurationError(
                "subject_id or program_id is required"
            )
        if level_id is not None and program_id is None:
            raise InvalidAssessmentConfigurationError(
                "level_id requires program_id"
            )
        student_ids = tuple(student_ids)
        if not student_ids:
            raise InvalidAssessmentResultError(
                "at least one student is required"
            )
        if len(set(student_ids)) != len(student_ids):
            raise InvalidAssessmentResultError(
                "duplicate students are not allowed on one assessment"
            )
        now = datetime.now(UTC)
        final_id = assessment_id or AssessmentId(str(uuid.uuid4()))
        assessment = Assessment(
            id=final_id,
            tenant_id=tenant_id,
            subject_id=subject_id,
            program_id=program_id,
            level_id=level_id,
            group_id=group_id,
            scheduled_date=scheduled_date,
            created_at=now,
            updated_at=now,
            results=[
                AssessmentResult.create(
                    tenant_id=tenant_id,
                    assessment_id=str(final_id),
                    student_id=student_id,
                )
                for student_id in student_ids
            ],
        )
        assessment.record_event(
            AssessmentScheduled(
                aggregate_id=str(assessment.id),
                aggregate_type="Assessment",
                assessment_id=str(assessment.id),
                tenant_id=tenant_id,
                subject_id=subject_id,
                program_id=program_id,
                level_id=level_id,
                group_id=group_id,
                student_ids=student_ids,
                scheduled_date=scheduled_date,
            )
        )
        return assessment

    # ------------------------------------------------------------------
    # Lifecycle (ADR-034 §7) — every transition command-mapped.
    # ------------------------------------------------------------------

    def start(self, started_by: str | None = None) -> None:
        """SCHEDULED -> IN_PROGRESS (StartAssessment)."""
        self._transition(
            target=AssessmentStatus.IN_PROGRESS,
            event_factory=lambda: AssessmentStarted(
                aggregate_id=str(self.id),
                aggregate_type="Assessment",
                assessment_id=str(self.id),
                tenant_id=self.tenant_id,
                subject_id=self.subject_id,
                program_id=self.program_id,
                level_id=self.level_id,
                group_id=self.group_id,
                student_id=self._single_student_id(),
                started_by=started_by,
            ),
        )

    def complete(self, completed_by: str | None = None) -> None:
        """IN_PROGRESS -> COMPLETED (CompleteAssessment)."""
        self._transition(
            target=AssessmentStatus.COMPLETED,
            event_factory=lambda: AssessmentCompleted(
                aggregate_id=str(self.id),
                aggregate_type="Assessment",
                assessment_id=str(self.id),
                tenant_id=self.tenant_id,
                subject_id=self.subject_id,
                program_id=self.program_id,
                level_id=self.level_id,
                group_id=self.group_id,
                student_id=self._single_student_id(),
                completed_by=completed_by,
                result_count=len(self.results),
            ),
        )

    def publish(self, published_by: str | None = None) -> None:
        """COMPLETED -> PUBLISHED — TERMINAL (PublishAssessment).

        Pass/fail counts are computed from the recorded results at
        publication (island behavior, ADR-034 §7). No transition leaves
        PUBLISHED."""

        pass_count = sum(1 for r in self.results if r.is_passing)
        fail_count = len(self.results) - pass_count
        self._transition(
            target=AssessmentStatus.PUBLISHED,
            event_factory=lambda: AssessmentPublished(
                aggregate_id=str(self.id),
                aggregate_type="Assessment",
                assessment_id=str(self.id),
                tenant_id=self.tenant_id,
                subject_id=self.subject_id,
                program_id=self.program_id,
                level_id=self.level_id,
                group_id=self.group_id,
                student_id=self._single_student_id(),
                published_by=published_by,
                pass_count=pass_count,
                fail_count=fail_count,
                total_students=len(self.results),
            ),
        )

    def reschedule(self, scheduled_date: date | None) -> None:
        """IN_PROGRESS -> SCHEDULED (RescheduleAssessment) — updates the
        scheduling field and re-emits AssessmentScheduled with the updated
        date (island behavior, ADR-034 §7)."""

        self.scheduled_date = scheduled_date
        self._transition(
            target=AssessmentStatus.SCHEDULED,
            event_factory=lambda: AssessmentScheduled(
                aggregate_id=str(self.id),
                aggregate_type="Assessment",
                assessment_id=str(self.id),
                tenant_id=self.tenant_id,
                subject_id=self.subject_id,
                program_id=self.program_id,
                level_id=self.level_id,
                group_id=self.group_id,
                student_ids=tuple(r.student_id for r in self.results),
                scheduled_date=scheduled_date,
            ),
        )

    def reopen(self, started_by: str | None = None) -> None:
        """COMPLETED -> IN_PROGRESS (ReopenAssessment) — re-emits
        AssessmentStarted (island behavior, ADR-034 §7)."""

        self._transition(
            target=AssessmentStatus.IN_PROGRESS,
            event_factory=lambda: AssessmentStarted(
                aggregate_id=str(self.id),
                aggregate_type="Assessment",
                assessment_id=str(self.id),
                tenant_id=self.tenant_id,
                subject_id=self.subject_id,
                program_id=self.program_id,
                level_id=self.level_id,
                group_id=self.group_id,
                student_id=self._single_student_id(),
                started_by=started_by,
            ),
        )

    # ------------------------------------------------------------------
    # Results (ADR-034 §7 RecordResult).
    # ------------------------------------------------------------------

    def record_result(
        self,
        *,
        student_id: str,
        overall_score: Decimal | None = None,
        overall_grade: str | None = None,
        pass_fail: str | None = None,
        teacher_comments: str | None = None,
        recorded_by: str | None = None,
    ) -> None:
        """Record a per-student outcome. Guarded: no results after
        PUBLISHED (island ``_assert_not_terminal``, ADR-034 §7). Raises
        InvalidAssessmentResultError for unknown students. Publishes
        StudentPassed/StudentFailed post-commit."""

        if self.status is AssessmentStatus.PUBLISHED:
            raise InvalidAssessmentStateError(
                "cannot record results on a PUBLISHED assessment"
            )
        result = self._find_result(student_id)
        if result is None:
            raise InvalidAssessmentResultError(
                f"student {student_id} is not on this assessment roster"
            )
        result.record(
            overall_score=overall_score,
            overall_grade=overall_grade,
            pass_fail=pass_fail,
            teacher_comments=teacher_comments,
            recorded_by=recorded_by,
        )
        self.updated_at = datetime.now(UTC)
        event_cls = StudentPassed if result.is_passing else StudentFailed
        self.record_event(
            event_cls(
                aggregate_id=str(self.id),
                aggregate_type="Assessment",
                assessment_id=str(self.id),
                tenant_id=self.tenant_id,
                subject_id=self.subject_id,
                program_id=self.program_id,
                level_id=self.level_id,
                group_id=self.group_id,
                student_id=student_id,
                grade=result.overall_grade,
                score=result.overall_score,
            )
        )

    # ------------------------------------------------------------------
    # Notes (ADR-034 §7 AddNote) — lifecycle-neutral.
    # ------------------------------------------------------------------

    def add_note(
        self,
        content: str,
        created_at: datetime | None = None,
        created_by: str | None = None,
    ) -> AssessmentNote:
        """Attach a lifecycle-neutral annotation (ADR-034 §7 AddNote — no
        status change, no event in the ratified catalog)."""

        note = AssessmentNote.create(
            tenant_id=self.tenant_id,
            assessment_id=str(self.id),
            content=content,
            created_at=created_at,
            created_by=created_by,
        )
        self.notes.append(note)
        return note

    # ------------------------------------------------------------------
    # Internals.
    # ------------------------------------------------------------------

    def _find_result(self, student_id: str) -> AssessmentResult | None:
        return next(
            (r for r in self.results if r.student_id == student_id), None
        )

    def _single_student_id(self) -> str | None:
        """Empty-safe student_id for group-level lifecycle events — the
        sole roster member when the assessment targets one student."""

        return self.results[0].student_id if len(self.results) == 1 else None

    def _transition(
        self,
        target: AssessmentStatus,
        event_factory: object,  # Callable[[], DomainEvent]
    ) -> None:
        if not self.status.can_transition_to(target):
            raise InvalidAssessmentStateError(
                f"Cannot transition from {self.status.value} to {target.value}"
            )
        self.status = target
        self._increment_version()
        self.updated_at = datetime.now(UTC)
        self.record_event(event_factory())  # type: ignore[operator]