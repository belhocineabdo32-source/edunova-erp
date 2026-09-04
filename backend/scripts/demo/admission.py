"""ACT-16 §3 — the admission pipeline: requests, contact attempts, placement
tests and results, management decisions, and the lifecycle states.

Seven applicants, one per reachable resting state of the ADR-033 §19.3
lifecycle — NEW, WAITING, CONTACTED, DEFERRED, DECLINED, CANCELLED and
ENROLLED — so a demo reader sees the whole matrix rather than one happy
path. Every move is an edge that ``AdmissionStatus._valid_transitions``
actually authorizes; nothing here reaches a state by any other means, and
no state is written directly.

**Placement is a precondition, never a state (§20.7).** The applicant who
enrolls applies to the ``requires_placement_test`` program, so her
``Confirm`` only succeeds after a COMPLETED test with a result exists —
the ACT-25 gate doing its job on real data. No ``WAITING_PLACEMENT`` is
written, because none exists.

**Idempotency (§7)** is per step, keyed on the state the step moves *out
of*: a step whose source state is not the request's current state is
skipped. That survives a partial run as well as a completed one — a second
execution of a finished story issues no command at all, and a story
interrupted halfway resumes rather than replaying. The request itself is
probed by its deterministic demo email.

**Nothing is executed by a decision.** ``RecordManagementDecision`` appends
a row and moves nothing (§19.5/§19.9) — the seed records two and then
transitions those requests through the ordinary commands, which is exactly
the separation ACT-21 field 14 protects.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.admission.commands import (
    CancelAdmissionRequestCommand,
    ConfirmAdmissionRequestCommand,
    CreateAdmissionRequestCommand,
    DeclineAdmissionRequestCommand,
    DeferAdmissionRequestCommand,
    OverridePlacementLevelCommand,
    QueueForFollowUpCommand,
    RecordContactCommand,
    RecordManagementDecisionCommand,
    RecordPlacementResultCommand,
    RequestEnrollmentCommand,
    ScheduleContactCommand,
    SchedulePlacementTestCommand,
)
from app.application.admission.dtos import AdmissionRequestDTO
from app.application.admission.handlers import (
    CancelAdmissionRequestHandler,
    ConfirmAdmissionRequestHandler,
    CreateAdmissionRequestHandler,
    DeclineAdmissionRequestHandler,
    DeferAdmissionRequestHandler,
    ListAdmissionRequestsHandler,
    OverridePlacementLevelHandler,
    QueueForFollowUpHandler,
    RecordContactHandler,
    RecordManagementDecisionHandler,
    RecordPlacementResultHandler,
    RequestEnrollmentHandler,
    ScheduleContactHandler,
    SchedulePlacementTestHandler,
    _AdmissionReferenceValidator,
)
from app.application.admission.queries import ListAdmissionRequestsQuery
from app.domains.admission.value_objects.admission_status import AdmissionStatus
from app.infrastructure.integration.enrollment_intake_adapter import (
    EnrollmentBcIntakeAdapter,
)
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.admission.admission_contact_attempt_repository import (
    SqlAlchemyAdmissionContactAttemptRepository,
)
from app.infrastructure.persistence.admission.admission_management_decision_repository import (
    SqlAlchemyAdmissionManagementDecisionRepository,
)
from app.infrastructure.persistence.admission.admission_request_repository import (
    SqlAlchemyAdmissionRequestRepository,
)
from app.infrastructure.persistence.admission.admission_request_status_history_repository import (
    SqlAlchemyAdmissionRequestStatusHistoryRepository,
)
from app.infrastructure.persistence.admission.placement_level_override_repository import (
    SqlAlchemyPlacementLevelOverrideRepository,
)
from app.infrastructure.persistence.admission.placement_result_repository import (
    SqlAlchemyPlacementResultRepository,
)
from app.infrastructure.persistence.admission.placement_test_repository import (
    SqlAlchemyPlacementTestRepository,
)
from app.infrastructure.persistence.student.guardian_repository import (
    SqlAlchemyGuardianRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.subject_repository import SubjectRepository
from scripts.demo.academic import PlacementPath
from scripts.demo.context import DemoContext, SeedFailure, run
from scripts.demo.people import APPLICANT

# Deterministic demo contact details. The email is the idempotency key: it is
# the applicant field closest to an identifier, and admission requests carry
# no unique constraint the seed is allowed to add (§7 — "do not introduce a
# new global uniqueness rule merely for the seed").
EMAIL_DOMAIN = "demo.edunova.com"


@dataclass(frozen=True)
class AdmissionOutcome:
    """What the later steps need from the pipeline."""

    enrolled_request_id: str
    enrollment_id: str
    request_ids: dict[str, str]


def _requests(ctx: DemoContext) -> SqlAlchemyAdmissionRequestRepository:
    return SqlAlchemyAdmissionRequestRepository(ctx.session, tenant_id=ctx.tenant_id)


def _history(
    ctx: DemoContext,
) -> SqlAlchemyAdmissionRequestStatusHistoryRepository:
    return SqlAlchemyAdmissionRequestStatusHistoryRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _attempts(ctx: DemoContext) -> SqlAlchemyAdmissionContactAttemptRepository:
    return SqlAlchemyAdmissionContactAttemptRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _tests(ctx: DemoContext) -> SqlAlchemyPlacementTestRepository:
    return SqlAlchemyPlacementTestRepository(ctx.session, tenant_id=ctx.tenant_id)


def _results(ctx: DemoContext) -> SqlAlchemyPlacementResultRepository:
    return SqlAlchemyPlacementResultRepository(ctx.session, tenant_id=ctx.tenant_id)


def _overrides(ctx: DemoContext) -> SqlAlchemyPlacementLevelOverrideRepository:
    return SqlAlchemyPlacementLevelOverrideRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _decisions(ctx: DemoContext) -> SqlAlchemyAdmissionManagementDecisionRepository:
    return SqlAlchemyAdmissionManagementDecisionRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def email_for(first_name: str, last_name: str, token: str | None = None) -> str:
    """The demo applicant's deterministic email — the §7 probe key.

    ``token`` distinguishes an applicant whose request captures a *student*:
    a name is not an identity, and a request that captured a different student
    can never be reused for this one — ``RequestEnrollment`` refuses it, and it
    is right to. Keying that request on the student code instead means the
    demo's own applicant is found on a re-run and nobody else's request is.
    """
    parts = (first_name, last_name) if token is None else (first_name, last_name, token)
    return f"{'.'.join(parts)}@{EMAIL_DOMAIN}".lower().replace(" ", "")


def _list(ctx: DemoContext) -> list[AdmissionRequestDTO]:
    """Every request in the demo tenant, through the certified read."""
    return run(
        ListAdmissionRequestsHandler(_requests(ctx)),
        ListAdmissionRequestsQuery(tenant_id=ctx.tenant_id, student_id=None),
        "List admission requests",
    )


def find_request(ctx: DemoContext, email: str) -> AdmissionRequestDTO | None:
    return next((d for d in _list(ctx) if d.email == email), None)


def _status_of(ctx: DemoContext, request_id: str) -> AdmissionStatus:
    dto = next((d for d in _list(ctx) if d.id == request_id), None)
    if dto is None:
        raise RuntimeError(f"Admission request {request_id} not found in tenant")
    return dto.status


# --------------------------------------------------------------------------
# One wrapper per certified command. Each carries the SOURCE states its edge
# leaves from, and does nothing when the request is not in one of them — the
# §7 idempotency probe for a lifecycle step.
# --------------------------------------------------------------------------


def create_request(
    ctx: DemoContext,
    *,
    first_name: str,
    last_name: str,
    phone: str,
    path: PlacementPath,
    guardian_name: str | None = None,
    guardian_phone: str | None = None,
    guardian_id: str | None = None,
    student_id: str | None = None,
    email_token: str | None = None,
) -> str:
    """Capture one applicant, or return the request already captured.

    A request found by email is reused, but only when it captured the same
    student: ADR-033 lets a request reference a student, and the enrollment
    handoff refuses to enroll anyone else for it. Adopting such a row would
    fail several steps later with ``INVALID_STATE``; the seed says so here
    instead, where the reason is still visible.
    """
    email = email_for(first_name, last_name, email_token)
    existing = find_request(ctx, email)
    if existing is not None:
        if student_id is not None and existing.student_id != student_id:
            raise SeedFailure(
                f"Admission request {existing.id} ({email}) captured student "
                f"{existing.student_id}, not the demo applicant {student_id}. "
                "A captured student is final — the seed neither re-points nor "
                "closes a request it did not create."
            )
        return existing.id
    session = ctx.session
    dto = run(
        CreateAdmissionRequestHandler(
            _requests(ctx),
            SessionUnitOfWork(session),
            InMemoryEventPublisher(),
            _AdmissionReferenceValidator(
                ProgramRepository(session),
                LevelRepository(session),
                CurriculumRepository(session),
                StudentRepository(session),
                SubjectRepository(session),
                guardians=SqlAlchemyGuardianRepository(session),
            ),
        ),
        CreateAdmissionRequestCommand(
            tenant_id=ctx.tenant_id,
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            program_id=path.program_id,
            level_id=path.level_id,
            subject_id=path.subject_id,
            guardian_name=guardian_name,
            guardian_phone=guardian_phone,
            guardian_id=guardian_id,
            student_id=student_id,
        ),
        f"Admission request for {first_name} {last_name}",
    )
    return dto.id


def _transition(
    ctx: DemoContext,
    request_id: str,
    sources: set[AdmissionStatus],
    handler_cls,
    command,
    what: str,
) -> None:
    """The four §19.4 transitions that need only request + history."""
    if _status_of(ctx, request_id) not in sources:
        return
    run(
        handler_cls(
            _requests(ctx),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
            _history(ctx),
        ),
        command,
        what,
    )


def queue_for_follow_up(ctx: DemoContext, request_id: str, reason: str) -> None:
    _transition(
        ctx,
        request_id,
        {
            AdmissionStatus.NEW,
            AdmissionStatus.CONTACT_SCHEDULED,
            AdmissionStatus.CONTACTED,
            AdmissionStatus.DEFERRED,
        },
        QueueForFollowUpHandler,
        QueueForFollowUpCommand(
            tenant_id=ctx.tenant_id,
            request_id=request_id,
            changed_by=ctx.actor_id,
            reason=reason,
        ),
        f"Queue {request_id} for follow-up",
    )


def defer(ctx: DemoContext, request_id: str, reason: str) -> None:
    _transition(
        ctx,
        request_id,
        {
            AdmissionStatus.NEW,
            AdmissionStatus.WAITING,
            AdmissionStatus.CONTACT_SCHEDULED,
            AdmissionStatus.CONTACTED,
        },
        DeferAdmissionRequestHandler,
        DeferAdmissionRequestCommand(
            tenant_id=ctx.tenant_id,
            request_id=request_id,
            changed_by=ctx.actor_id,
            reason=reason,
        ),
        f"Defer {request_id}",
    )


def decline(ctx: DemoContext, request_id: str, reason: str) -> None:
    _transition(
        ctx,
        request_id,
        {
            AdmissionStatus.NEW,
            AdmissionStatus.WAITING,
            AdmissionStatus.CONTACT_SCHEDULED,
            AdmissionStatus.CONTACTED,
            AdmissionStatus.DEFERRED,
        },
        DeclineAdmissionRequestHandler,
        DeclineAdmissionRequestCommand(
            tenant_id=ctx.tenant_id,
            request_id=request_id,
            changed_by=ctx.actor_id,
            reason=reason,
        ),
        f"Decline {request_id}",
    )


def cancel(ctx: DemoContext, request_id: str) -> None:
    """``Cancel`` takes the history repository as its fourth collaborator too,
    but its own handler rather than ``_TransitionHandler``'s — the parameter
    order is identical, so ``_transition`` composes it unchanged.

    No ``reason``: ``CancelAdmissionRequestCommand`` carries only
    ``cancelled_by``, and the seed will not accept a narrative it cannot
    actually persist."""
    _transition(
        ctx,
        request_id,
        {
            AdmissionStatus.NEW,
            AdmissionStatus.WAITING,
            AdmissionStatus.CONTACT_SCHEDULED,
            AdmissionStatus.CONTACTED,
            AdmissionStatus.DEFERRED,
            AdmissionStatus.CONFIRMED,
        },
        CancelAdmissionRequestHandler,
        CancelAdmissionRequestCommand(
            tenant_id=ctx.tenant_id,
            request_id=request_id,
            cancelled_by=ctx.actor_id,
        ),
        f"Cancel {request_id}",
    )


def _contact(
    ctx: DemoContext,
    request_id: str,
    sources: set[AdmissionStatus],
    handler_cls,
    command,
    what: str,
    notes: str,
) -> None:
    """``ScheduleContact`` / ``RecordContact`` — five collaborators, because
    the BR-105 attempt row and the status-history row land in one commit.

    These two need a second §7 probe that the transitions do not: CONTACTED
    is both a source of ``ScheduleContact`` and a state a demo story rests
    in, so a state guard alone would let a re-run walk
    CONTACTED → CONTACT_SCHEDULED and append a duplicate attempt. The probe
    is the attempt's own deterministic ``notes`` text — the seed recognizing
    a row it wrote, not a uniqueness rule imposed on the table (§7).
    """
    already = _attempts(ctx).list_by_request(ctx.tenant_id, request_id)
    if any(attempt.notes == notes for attempt in already):
        return
    if _status_of(ctx, request_id) not in sources:
        return
    run(
        handler_cls(
            _requests(ctx),
            _attempts(ctx),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
            _history(ctx),
        ),
        command,
        what,
    )


def schedule_contact(
    ctx: DemoContext, request_id: str, *, when: date, notes: str
) -> None:
    _contact(
        ctx,
        request_id,
        {
            AdmissionStatus.NEW,
            AdmissionStatus.WAITING,
            AdmissionStatus.CONTACTED,
        },
        ScheduleContactHandler,
        ScheduleContactCommand(
            tenant_id=ctx.tenant_id,
            request_id=request_id,
            next_follow_up_date=when,
            notes=notes,
            changed_by=ctx.actor_id,
        ),
        f"Schedule contact for {request_id}",
        notes,
    )


def record_contact(
    ctx: DemoContext,
    request_id: str,
    *,
    result: str,
    notes: str,
    next_follow_up_date: date | None = None,
) -> None:
    _contact(
        ctx,
        request_id,
        {
            AdmissionStatus.NEW,
            AdmissionStatus.WAITING,
            AdmissionStatus.CONTACT_SCHEDULED,
        },
        RecordContactHandler,
        RecordContactCommand(
            tenant_id=ctx.tenant_id,
            request_id=request_id,
            result=result,
            notes=notes,
            next_follow_up_date=next_follow_up_date,
            changed_by=ctx.actor_id,
        ),
        f"Record contact for {request_id}",
        notes,
    )


def schedule_placement_test(
    ctx: DemoContext, request_id: str, *, when: date
) -> str:
    """Record that a placement test is to be taken (ACT-24).

    Probed on ``list_by_request``: a test already recorded for this request is
    the seed's own row, and scheduling a second one would be a retake — a flow
    §20.10 item 1 leaves undecided, so the seed never creates one.

    ``program_id`` and ``requires_flag_at_scheduling`` are resolved
    server-side; the seed cannot and does not assert either.
    """
    existing = _tests(ctx).list_by_request(ctx.tenant_id, request_id)
    if existing:
        return str(existing[0].id)
    dto = run(
        SchedulePlacementTestHandler(
            _requests(ctx),
            _tests(ctx),
            ProgramRepository(ctx.session),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
        ),
        SchedulePlacementTestCommand(
            tenant_id=ctx.tenant_id,
            request_id=request_id,
            scheduled_date=when,
            created_by=ctx.actor_id,
        ),
        f"Placement test for {request_id}",
    )
    return dto.id


def record_placement_result(
    ctx: DemoContext,
    placement_test_id: str,
    *,
    recommended_level_id: str,
    raw_outcome: str,
) -> str:
    """Record the outcome and the level it recommends (ACT-24).

    ``recommended_level_id`` is an INPUT — §20.6 forbids deriving it, so the
    seed states the level the demo narrative chose and computes nothing from
    ``raw_outcome``, which is free text nothing parses.
    """
    existing = _results(ctx).get_by_test(ctx.tenant_id, placement_test_id)
    if existing is not None:
        return str(existing.id)
    dto = run(
        RecordPlacementResultHandler(
            _tests(ctx),
            _results(ctx),
            LevelRepository(ctx.session),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
        ),
        RecordPlacementResultCommand(
            tenant_id=ctx.tenant_id,
            placement_test_id=placement_test_id,
            recommended_level_id=recommended_level_id,
            raw_outcome=raw_outcome,
            recorded_by=ctx.actor_id,
        ),
        f"Placement result for test {placement_test_id}",
    )
    return dto.id


def override_placement_level(
    ctx: DemoContext,
    placement_result_id: str,
    *,
    level_id: str,
    reason: str,
) -> str | None:
    """Management's override, appended BESIDE the recommendation (§20.6).

    The recommendation row is not rewritten and nothing executes: the
    override enrolls nobody and moves no level (ACT-24 field 14).
    """
    existing = _overrides(ctx).list_by_result(ctx.tenant_id, placement_result_id)
    if existing:
        return str(existing[0].id)
    dto = run(
        OverridePlacementLevelHandler(
            _results(ctx),
            _overrides(ctx),
            LevelRepository(ctx.session),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
        ),
        OverridePlacementLevelCommand(
            tenant_id=ctx.tenant_id,
            placement_result_id=placement_result_id,
            overridden_to_level_id=level_id,
            reason=reason,
            decided_by=ctx.actor_id,
            created_by=ctx.actor_id,
        ),
        f"Placement level override on result {placement_result_id}",
    )
    return dto.id


def record_management_decision(
    ctx: DemoContext, request_id: str, *, decision: str, rationale: str
) -> str:
    """Append one management decision. It executes nothing (§19.5/§19.9).

    Probed on ``list_by_request`` — the table is append-only and the seed
    must not accumulate a new row per run.
    """
    existing = _decisions(ctx).list_by_request(ctx.tenant_id, request_id)
    if existing:
        return str(existing[0].id)
    dto = run(
        RecordManagementDecisionHandler(
            _requests(ctx),
            _decisions(ctx),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
        ),
        RecordManagementDecisionCommand(
            tenant_id=ctx.tenant_id,
            request_id=request_id,
            decision=decision,
            rationale=rationale,
            decided_by=ctx.actor_id,
        ),
        f"Management decision {decision!r} on {request_id}",
    )
    return dto.id


def confirm(ctx: DemoContext, request_id: str, reason: str) -> None:
    """NEW/WAITING/CONTACTED → CONFIRMED, past the ACT-25 placement gate.

    The gate is the reason this one transition does not use ``_transition``:
    it needs the Program reader and the two placement readers, and the other
    transitions must not be handed them (ACT-25 field 14 — a gate that could
    write a placement record could satisfy itself).
    """
    if _status_of(ctx, request_id) not in {
        AdmissionStatus.NEW,
        AdmissionStatus.WAITING,
        AdmissionStatus.CONTACTED,
    }:
        return
    run(
        ConfirmAdmissionRequestHandler(
            _requests(ctx),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
            _history(ctx),
            ProgramRepository(ctx.session),
            _tests(ctx),
            _results(ctx),
        ),
        ConfirmAdmissionRequestCommand(
            tenant_id=ctx.tenant_id,
            request_id=request_id,
            changed_by=ctx.actor_id,
            reason=reason,
        ),
        f"Confirm {request_id}",
    )


def request_enrollment(ctx: DemoContext, request_id: str, student_id: str) -> str:
    """CONFIRMED → ENROLLED — §8's cross-BC handoff, ACT-22 ordering.

    ``enrollment_id`` is omitted, so Admission *requests* the enrollment and
    the Enrollment BC creates it through ``EnrollmentIntakePort``; Admission
    writes no ``enrollments`` row itself (E-1). The returned request carries
    the ``enrollment_id`` the Enrollment BC minted.
    """
    dto = next((d for d in _list(ctx) if d.id == request_id), None)
    if dto is None:
        raise RuntimeError(f"Admission request {request_id} not found in tenant")
    if dto.status is AdmissionStatus.ENROLLED:
        if dto.enrollment_id is None:
            raise RuntimeError(
                f"Request {request_id} is ENROLLED but carries no enrollment_id"
            )
        return dto.enrollment_id
    if dto.status is not AdmissionStatus.CONFIRMED:
        raise RuntimeError(
            f"Request {request_id} is {dto.status.value} — the §8 handoff runs "
            "only from CONFIRMED, and the seed never forces a state."
        )
    enrolled = run(
        RequestEnrollmentHandler(
            _requests(ctx),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
            EnrollmentRepository(ctx.session),
            _history(ctx),
            EnrollmentBcIntakeAdapter(ctx.session),
        ),
        RequestEnrollmentCommand(
            tenant_id=ctx.tenant_id,
            request_id=request_id,
            enrollment_id=None,
            student_id=student_id,
            subject_id=None,
            enrolled_by=ctx.actor_id,
        ),
        f"Enrollment handoff for {request_id}",
    )
    if enrolled.enrollment_id is None:
        raise RuntimeError(
            f"Request {request_id} reached {enrolled.status.value} without an "
            "enrollment reference"
        )
    return enrolled.enrollment_id


# --------------------------------------------------------------------------
# The scenario. Seven applicants, seven resting states, no invalid edges.
# --------------------------------------------------------------------------


def seed_admission_pipeline(
    ctx: DemoContext,
    path: PlacementPath,
    *,
    applicant_student_id: str,
    applicant_guardian_id: str,
) -> AdmissionOutcome:
    """Walk every reachable resting state of the §19.3 lifecycle once."""
    ids: dict[str, str] = {}

    # 1 — NEW. Captured and not yet worked: the state a request is born in.
    ids["new"] = create_request(
        ctx,
        first_name="Yacine",
        last_name="Mansouri",
        phone="0551000101",
        path=path,
        guardian_name="Hocine Mansouri",
        guardian_phone="0551000100",
    )

    # 2 — WAITING. Queued for follow-up, with a management decision recorded
    # beside it. The decision executes nothing: no group is created and no
    # state moves because of it (§19.5/§19.9) — the transition below is a
    # separate, deliberate command.
    ids["waiting"] = create_request(
        ctx,
        first_name="Sofia",
        last_name="Cherif",
        phone="0551000102",
        path=path,
        guardian_name="Leila Cherif",
        guardian_phone="0551000103",
    )
    queue_for_follow_up(
        ctx, ids["waiting"], "Family asked to be called back after the holiday"
    )
    record_management_decision(
        ctx,
        ids["waiting"],
        decision="open_group",
        rationale=(
            "Management noted the pending Starters demand and intends to open "
            "another group. Recorded as a decision only — no group is created "
            "by this record."
        ),
    )

    # 3 — CONTACTED, with an open follow-up date. This is the request the
    # ACT-19 follow-up queue is meant to surface.
    ids["contacted"] = create_request(
        ctx,
        first_name="Rania",
        last_name="Boudiaf",
        phone="0551000104",
        path=path,
        guardian_name="Samir Boudiaf",
        guardian_phone="0551000105",
    )
    schedule_contact(
        ctx,
        ids["contacted"],
        when=date(2026, 9, 4),
        notes="First call scheduled with the guardian.",
    )
    record_contact(
        ctx,
        ids["contacted"],
        result="reached",
        notes="Guardian reached; wants to see the timetable before deciding.",
        next_follow_up_date=date(2026, 9, 8),
    )

    # 4 — DEFERRED (not terminal, OD-1 item 4). The full placement trail
    # hangs off this one: test → result → management override, appended
    # beside the recommendation and applied to nothing.
    ids["deferred"] = create_request(
        ctx,
        first_name="Bilal",
        last_name="Toumi",
        phone="0551000106",
        path=path,
        guardian_name="Nawal Toumi",
        guardian_phone="0551000107",
    )
    schedule_contact(
        ctx,
        ids["deferred"],
        when=date(2026, 9, 3),
        notes="Placement slot offered by phone.",
    )
    record_contact(
        ctx,
        ids["deferred"],
        result="reached",
        notes="Guardian confirmed the placement appointment.",
    )
    deferred_test_id = schedule_placement_test(
        ctx, ids["deferred"], when=date(2026, 9, 4)
    )
    deferred_result_id = record_placement_result(
        ctx,
        deferred_test_id,
        recommended_level_id=path.level_id,
        raw_outcome="Written 62/100, oral 71/100. Examiner: Starters.",
    )
    override_placement_level(
        ctx,
        deferred_result_id,
        level_id=path.level_2_id,
        reason=(
            "Management placed the applicant one level up after the oral "
            "interview. Recorded beside the recommendation, which stands."
        ),
    )
    record_management_decision(
        ctx,
        ids["deferred"],
        decision="delay",
        rationale="Family asked to start with the January intake.",
    )
    defer(ctx, ids["deferred"], "Deferred to the next intake at the family's request")

    # 5 — DECLINED (terminal; the record stays in history, no reopen edge).
    ids["declined"] = create_request(
        ctx,
        first_name="Nadir",
        last_name="Amrani",
        phone="0551000108",
        path=path,
        guardian_name="Yamina Amrani",
        guardian_phone="0551000109",
    )
    schedule_contact(
        ctx,
        ids["declined"],
        when=date(2026, 9, 2),
        notes="Interview scheduled with the academic team.",
    )
    record_contact(
        ctx,
        ids["declined"],
        result="reached",
        notes="Interview held with the guardian and the applicant.",
    )
    decline(
        ctx,
        ids["declined"],
        "Declined by the academic team after the admission interview.",
    )

    # 6 — CANCELLED (terminal). The applicant withdrew; nobody decided
    # against them, which is why this is a different terminal state.
    ids["cancelled"] = create_request(
        ctx,
        first_name="Lina",
        last_name="Ferhat",
        phone="0551000110",
        path=path,
        guardian_name="Omar Ferhat",
        guardian_phone="0551000111",
    )
    cancel(ctx, ids["cancelled"])

    # 7 — ENROLLED. The one complete story: contact, placement, the ACT-25
    # gate, then the §8 handoff that lets the Enrollment BC create the row.
    # This request carries the real ``student_id`` and ``guardian_id``,
    # because Admission may reference both and materialize neither (E-1,
    # ADR-037 §18.6). The applicant's details come from the student record
    # itself, so the request and the student are one person by construction.
    ids["enrolled"] = create_request(
        ctx,
        first_name=APPLICANT.first_name,
        last_name=APPLICANT.last_name,
        phone=APPLICANT.phone,
        path=path,
        guardian_id=applicant_guardian_id,
        student_id=applicant_student_id,
        email_token=APPLICANT.code,
    )
    schedule_contact(
        ctx,
        ids["enrolled"],
        when=date(2026, 9, 1),
        notes="Placement appointment agreed with the guardian.",
    )
    record_contact(
        ctx,
        ids["enrolled"],
        result="reached",
        notes="Guardian confirmed attendance for the placement test.",
    )
    enrolled_test_id = schedule_placement_test(
        ctx, ids["enrolled"], when=date(2026, 9, 3)
    )
    record_placement_result(
        ctx,
        enrolled_test_id,
        recommended_level_id=path.level_id,
        raw_outcome="Written 78/100, oral 80/100. Examiner: Starters.",
    )
    # Only now can this succeed: the program requires a placement test, and
    # the gate reads a COMPLETED test with a result (§20.7).
    confirm(
        ctx,
        ids["enrolled"],
        "Placement completed; the family confirmed the seat.",
    )
    enrollment_id = request_enrollment(
        ctx, ids["enrolled"], applicant_student_id
    )
    return AdmissionOutcome(
        enrolled_request_id=ids["enrolled"],
        enrollment_id=enrollment_id,
        request_ids=ids,
    )
