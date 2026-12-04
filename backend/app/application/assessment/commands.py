from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.application.command import Command


@dataclass(frozen=True)
class CreateAssessmentCommand(Command):
    """Ratified command (ADR-034 §7) — POST /assessments.

    Tenant comes from the ambient ICurrentUser (ADR-27). Subject is
    required for Subject-only assessments; Program/Level are optional and
    may be omitted when the real academic structure does not use them
    (D2-C). Same-tenant existence is enforced by
    ``_AssessmentReferenceValidator`` (ADR-034 §5.4 — parity 404). The
    roster (>= 1 student) is persisted as per-student result rows at create.
    """

    tenant_id: str
    student_ids: tuple[str, ...]
    subject_id: str | None = None
    program_id: str | None = None
    level_id: str | None = None
    group_id: str | None = None
    scheduled_date: date | None = None


@dataclass(frozen=True)
class StartAssessmentCommand(Command):
    """Ratified command (ADR-034 §7) — POST /assessments/{id}/start.

    SCHEDULED -> IN_PROGRESS. ``started_by`` is the ambient ICurrentUser
    identity (empty-safe)."""

    tenant_id: str
    assessment_id: str
    started_by: str | None = None


@dataclass(frozen=True)
class RecordResultCommand(Command):
    """Ratified command (ADR-034 §7) — POST /assessments/{id}/results.

    Records a per-student outcome (score/grade/pass_fail/comments);
    guarded: not after PUBLISHED; the student must be on the roster.
    ``recorded_by`` is the ambient ICurrentUser identity (empty-safe)."""

    tenant_id: str
    assessment_id: str
    student_id: str
    overall_score: Decimal | None = None
    overall_grade: str | None = None
    pass_fail: str | None = None
    teacher_comments: str | None = None
    recorded_by: str | None = None


@dataclass(frozen=True)
class CompleteAssessmentCommand(Command):
    """Ratified command (ADR-034 §7) — POST /assessments/{id}/complete.

    IN_PROGRESS -> COMPLETED. ``completed_by`` is the ambient ICurrentUser
    identity (empty-safe)."""

    tenant_id: str
    assessment_id: str
    completed_by: str | None = None


@dataclass(frozen=True)
class PublishAssessmentCommand(Command):
    """Ratified command (ADR-034 §7) — POST /assessments/{id}/publish.

    COMPLETED -> PUBLISHED — TERMINAL; results released. ``published_by``
    is the ambient ICurrentUser identity (empty-safe)."""

    tenant_id: str
    assessment_id: str
    published_by: str | None = None


@dataclass(frozen=True)
class RescheduleAssessmentCommand(Command):
    """Ratified command (ADR-034 §7) — POST /assessments/{id}/reschedule.

    IN_PROGRESS -> SCHEDULED with the updated ``scheduled_date`` (re-emits
    AssessmentScheduled — island behavior)."""

    tenant_id: str
    assessment_id: str
    scheduled_date: date | None = None


@dataclass(frozen=True)
class ReopenAssessmentCommand(Command):
    """Ratified command (ADR-034 §7) — POST /assessments/{id}/reopen.

    COMPLETED -> IN_PROGRESS (re-emits AssessmentStarted — island
    behavior). ``started_by`` is the ambient ICurrentUser identity
    (empty-safe)."""

    tenant_id: str
    assessment_id: str
    started_by: str | None = None


@dataclass(frozen=True)
class AddAssessmentNoteCommand(Command):
    """Ratified supporting command (ADR-034 §7) —
    POST /assessments/{id}/notes.

    Lifecycle-neutral (no status change); no event in the ratified catalog
    (ADR-034 §10). Content <= 2000."""

    tenant_id: str
    assessment_id: str
    content: str
    created_by: str | None = None