"""Admission API — Admission bounded context (BCMP-006, ADR-033).

Greenfield router (the island's fictional ``/api/v1/admission`` pipeline
had NO production runtime counterpart — Discovery §4; nothing to bridge;
ACL: NO — D1, ADR-033 §12). 25 endpoints (6 ratified by ADR-033, the
ACT-06 notes read, the five added by ACT-17 for the Amendment A1 pipeline,
the three added by ACT-18 for the BR-105/109 contact history, the
ACT-19 reception follow-up queue, the two added by ACT-21 for the
management-decision record, the six added by ACT-24 for the placement
pipeline, and the one added by ACT-01 for Student materialization):

  GET  /admission-requests                     (admission.view)
  GET  /admission-requests/follow-ups          (admission.view — ACT-19,
                                                ?due_on=YYYY-MM-DD)
  POST /admission-requests                     (admission.create)
  GET  /admission-requests/{id}                (admission.view  + probe)
  POST /admission-requests/{id}/cancel         (admission.cancel)
  POST /admission-requests/{id}/enroll         (admission.enroll — ADR-033
                                                §8 confirmation intake)
  POST /admission-requests/{id}/notes          (admission.create)
  GET  /admission-requests/{id}/notes          (admission.view  + probe
                                                - ACT-06, read half of BR-108)
  POST /admission-requests/{id}/queue-for-follow-up
                                               (admission.create — ACT-17)
  POST /admission-requests/{id}/confirm        (admission.decide — ACT-17)
  POST /admission-requests/{id}/defer          (admission.decide — ACT-17)
  POST /admission-requests/{id}/decline        (admission.decide — ACT-17)
  GET  /admission-requests/{id}/status-history (admission.view  + probe
                                                - ACT-17, §19.5)
  POST /admission-requests/{id}/schedule-contact
                                               (admission.create — ACT-18)
  POST /admission-requests/{id}/record-contact (admission.create — ACT-18)
  GET  /admission-requests/{id}/contact-attempts
                                               (admission.view  + probe
                                                - ACT-18, §19.5)
  POST /admission-requests/{id}/management-decisions
                                               (admission.decide — ACT-21,
                                                §19.5 — records a decision,
                                                executes nothing)
  GET  /admission-requests/{id}/management-decisions
                                               (admission.view  + probe
                                                - ACT-21, §19.5)
  POST /admission-requests/{id}/student        (admission.create +
                                                students.create — ACT-01,
                                                OWNER DECISION 3 — materializes
                                                the Student of an admission
                                                confirmed before ACT-01; not a
                                                transition)

(the six placement endpoints added by ACT-24 are listed in their own section
below rather than here, so this list is the pipeline as of ACT-21 plus ACT-01's
one write; ``app.openapi()`` is the count of record either way.)

Patterns (attendance/BCMP-005 precedent):
  * every endpoint permission-gated. ADR-033 §19.7 is the explicit ruling:
    reads use ``admission.view``; reception work (create, note, queue for
    follow-up) uses ``admission.create``; confirm/defer/decline **and** the
    ACT-21 management-decision record use the ONE new code
    ``admission.decide`` — seeded by ``scripts/seed_identity_roles.py``, not
    by this router — and cancel/enroll keep ``admission.cancel``/
    ``admission.enroll``. **No other code may be created** (§19.7)
  * tenant-scoped repositories (ADR-028 §9 / ADR-027) + ownership probes:
    cross-tenant request access is 403 (ID-008A), never 404, never data
  * error mapping: NOT_FOUND->404 (request/program/level/student/enrollment
    parity), CONFLICT->409 (an illegal lifecycle transition — every edge
    absent from the exhaustive §19.4 matrix, §5.4 invariant 4),
    INVALID_STATE->422 (level<->program parity, enrollment program/level/
    student mismatch), VALIDATION->400
  * lifecycle: the nine states of ADR-033 §19.3 and the exhaustive §19.4
    matrix. ``ENROLLED``/``DECLINED``/``CANCELLED`` are terminal,
    ``WAITING``/``DEFERRED`` are not, and there is no reopen edge — a
    returning declined applicant is a NEW request (OD-1 item 5)
  * every transition appends one ``admission_request_status_history`` row in
    the same unit of work (§19.5, append-only — no route updates or deletes
    one) and publishes ``AdmissionRequestStatusChanged`` post-commit
  * ``schedule-contact``/``record-contact`` additionally append one
    ``admission_contact_attempts`` row in that SAME unit of work (§19.5,
    BR-105 — every contact attempt is recorded) and return the **attempt**,
    not the request: §19.5 makes the attempt the source of truth. Both are
    append-only — a changed follow-up date is a new attempt, never an edit
  * those two commands are also the ONLY writers of
    ``admission_requests.next_follow_up_date`` (§19.5 — ACT-19): the column
    is a stored projection of the attempt they appended, exposed read-only on
    every request response and queried by ``/follow-ups``. No body accepts
    it, and there is no route that edits it
  * ``management-decisions`` appends one ``admission_management_decisions``
    row and **executes nothing** (§19.5, plan ACT-21): the decision has no
    state in §19.3, so the POST moves no status, bumps no ``version``, appends
    no status-history row, creates no group and writes no enrollment (E-1).
    ``program_id``/``level_id``/``pending_demand_count`` are resolved
    server-side as the decision's own inputs — a count, carrying no threshold,
    label or advice — so a client cannot assert its own figure. Append-only: a
    superseded decision is a new row, never an edit, so the history stays
    complete
  * no transition writes an enrollment row or creates a group (E-1)
  * **ACT-01 — Admission is the single operational student intake.** The
    ``students`` row for a new applicant is written on ``/confirm`` (and, for a
    request confirmed before ACT-01, on ``/{id}/student``) through the Student
    BC's OWN ratified application surface via
    ``StudentBcIntakeAdapter`` — this router holds no student repository for a
    write and no route here INSERTs into ``students`` or
    ``student_guardians``. The adapter flushes and the route commits (ACT-22's
    boundary), so each is one transaction with one commit. Two rules the router
    enforces rather than assumes: **no gender is ever defaulted** (an absent
    gender is a skip on confirm and a named 400 on ``/{id}/student``, never a
    fabricated ``MALE``), and ``students.create`` is demanded on exactly the
    paths that exercise it — unconditionally on ``/{id}/student``, and on
    ``/confirm`` only where the confirmation would actually materialize
  * ``school_id`` mirrors ``tenant_id`` in responses (zero translation,
    ADR-027); the ConcurrencyToken ``version`` is never exposed (ADR-028
    P4); ``created_by``/``enrolled_by``/``cancelled_by``/``changed_by`` are
    the ambient ICurrentUser identity (capture-only)

Not here (ADR-033 §19.9): demand recommendation (ACT-20) — this router has
no cross-request or per-program decision aggregate, because that is the shape
of the recommendation table §19.8 refuses — any placement gate (§19.8), any
guardian surface (Phase 8). A contact attempt is
**not** an admission note and does not replace or absorb one: notes stay free
text on ``/notes``, attempts are structured history on ``/contact-attempts``.
No notification, no reminder, no task, no overdue bucket and no escalation —
Operations Center, blocked by GOV-07; ``/follow-ups`` answers one day at a
time and invents no state (§19.6).
"""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_authorization_service,
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.admission.commands import (
    AddAdmissionNoteCommand,
    CancelAdmissionRequestCommand,
    ConfirmAdmissionRequestCommand,
    CreateAdmissionRequestCommand,
    DeclineAdmissionRequestCommand,
    DeferAdmissionRequestCommand,
    MaterializeAdmissionStudentCommand,
    OverridePlacementLevelCommand,
    QueueForFollowUpCommand,
    RecordContactCommand,
    RecordManagementDecisionCommand,
    RecordPlacementResultCommand,
    RequestEnrollmentCommand,
    ScheduleContactCommand,
    SchedulePlacementTestCommand,
)
from app.application.admission.dtos import (
    AdmissionContactAttemptDTO,
    AdmissionManagementDecisionDTO,
    AdmissionNoteDTO,
    AdmissionRequestDTO,
    AdmissionStatusHistoryEntryDTO,
    PlacementLevelOverrideDTO,
    PlacementResultDTO,
    PlacementTestDTO,
)
from app.application.admission.handlers import (
    AddAdmissionNoteHandler,
    CancelAdmissionRequestHandler,
    ConfirmAdmissionRequestHandler,
    CreateAdmissionRequestHandler,
    DeclineAdmissionRequestHandler,
    DeferAdmissionRequestHandler,
    GetAdmissionRequestByIdHandler,
    GetPlacementResultHandler,
    ListAdmissionContactAttemptsHandler,
    ListAdmissionFollowUpsHandler,
    ListAdmissionManagementDecisionsHandler,
    ListAdmissionNotesHandler,
    ListAdmissionRequestsHandler,
    ListAdmissionStatusHistoryHandler,
    ListPlacementLevelOverridesHandler,
    ListPlacementTestsHandler,
    MaterializeAdmissionStudentHandler,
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
from app.application.admission.queries import (
    GetAdmissionRequestByIdQuery,
    GetPlacementResultQuery,
    ListAdmissionContactAttemptsQuery,
    ListAdmissionFollowUpsQuery,
    ListAdmissionManagementDecisionsQuery,
    ListAdmissionNotesQuery,
    ListAdmissionRequestsQuery,
    ListAdmissionStatusHistoryQuery,
    ListPlacementLevelOverridesQuery,
    ListPlacementTestsQuery,
)
from app.db.session import get_db
from app.domains.admission.identifiers import (
    AdmissionRequestId,
    PlacementResultId,
    PlacementTestId,
)
from app.domains.admission.value_objects.applicant_gender import (
    ApplicantGender as DomainApplicantGender,
)
from app.domains.admission.value_objects.guardian_relationship import (
    AdmissionGuardianRelationship as DomainGuardianRelationship,
)
from app.domains.identity.authorization import (
    AuthorizationService,
    RequirePermission,
)
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.infrastructure.integration.enrollment_intake_adapter import (
    EnrollmentBcIntakeAdapter,
)
from app.infrastructure.integration.student_intake_adapter import (
    StudentBcIntakeAdapter,
)
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.admission.admission_contact_attempt_repository import (  # noqa: E501
    SqlAlchemyAdmissionContactAttemptRepository,
)
from app.infrastructure.persistence.admission.admission_management_decision_repository import (  # noqa: E501
    SqlAlchemyAdmissionManagementDecisionRepository,
)
from app.infrastructure.persistence.admission.admission_note_repository import (
    SqlAlchemyAdmissionNoteRepository,
)
from app.infrastructure.persistence.student.guardian_repository import (
    SqlAlchemyGuardianRepository,
)
from app.infrastructure.persistence.admission.admission_request_repository import (
    SqlAlchemyAdmissionRequestRepository,
)
from app.infrastructure.persistence.admission.admission_request_status_history_repository import (  # noqa: E501
    SqlAlchemyAdmissionRequestStatusHistoryRepository,
)
from app.infrastructure.persistence.admission.placement_level_override_repository import (  # noqa: E501
    SqlAlchemyPlacementLevelOverrideRepository,
)
from app.infrastructure.persistence.admission.placement_result_repository import (
    SqlAlchemyPlacementResultRepository,
)
from app.infrastructure.persistence.admission.placement_test_repository import (
    SqlAlchemyPlacementTestRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.subject_repository import SubjectRepository
from app.schemas.admission import (
    AdmissionContactAttemptResponse,
    AdmissionContactRecordCreate,
    AdmissionContactScheduleCreate,
    AdmissionManagementDecisionCreate,
    AdmissionManagementDecisionResponse,
    AdmissionNoteCreate,
    AdmissionNoteResponse,
    AdmissionRequestCreate,
    AdmissionRequestResponse,
    AdmissionStatusHistoryResponse,
    AdmissionTransitionCreate,
    EnrollmentConfirmationCreate,
    PlacementLevelOverrideCreate,
    PlacementLevelOverrideResponse,
    PlacementResultCreate,
    PlacementResultResponse,
    PlacementTestCreate,
    PlacementTestResponse,
    StudentMaterializationCreate,
)

router = APIRouter(tags=["Admission"])


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------


def _to_request_response(dto: AdmissionRequestDTO) -> AdmissionRequestResponse:
    """Schema boundary — ``school_id`` mirrors ``tenant_id`` (ADR-027 zero
    translation); status serializes the ``admissionstatus`` name-token
    verbatim; no version exposed (ADR-028 P4)."""
    return AdmissionRequestResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        first_name=dto.first_name,
        last_name=dto.last_name,
        program_id=dto.program_id,
        level_id=dto.level_id,
        subject_id=dto.subject_id,
        status=dto.status.value,
        email=dto.email,
        phone=dto.phone,
        first_name_ar=dto.first_name_ar,
        last_name_ar=dto.last_name_ar,
        # ACT-01: the labels are identical on both sides (R-8), so the schema
        # enum is constructed from the domain member's value — no mapping.
        gender=(dto.gender.value if dto.gender is not None else None),
        guardian_name=dto.guardian_name,
        guardian_phone=dto.guardian_phone,
        guardian_id=dto.guardian_id,
        guardian_relationship=(
            dto.guardian_relationship.value
            if dto.guardian_relationship is not None
            else None
        ),
        student_id=dto.student_id,
        enrollment_id=dto.enrollment_id,
        missing_intake_data=list(dto.missing_intake_data),
        next_follow_up_date=dto.next_follow_up_date,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


def _to_note_response(dto: AdmissionNoteDTO) -> AdmissionNoteResponse:
    return AdmissionNoteResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        admission_request_id=dto.admission_request_id,
        content=dto.content,
        created_by=dto.created_by,
        created_at=dto.created_at,
    )


def _to_history_response(
    dto: AdmissionStatusHistoryEntryDTO,
) -> AdmissionStatusHistoryResponse:
    """Schema boundary for the append-only log (ADR-033 §19.5) — status
    tokens verbatim, ``school_id`` mirrors ``tenant_id``, no version (the
    table has none)."""
    return AdmissionStatusHistoryResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        admission_request_id=dto.admission_request_id,
        from_status=dto.from_status.value if dto.from_status is not None else None,
        to_status=dto.to_status.value,
        changed_by=dto.changed_by,
        changed_at=dto.changed_at,
        reason=dto.reason,
    )


def _to_attempt_response(
    dto: AdmissionContactAttemptDTO,
) -> AdmissionContactAttemptResponse:
    """Schema boundary for one appended contact attempt (ADR-033 §19.5,
    BR-105/109) — eight fields out, ``school_id`` mirrors ``tenant_id``, no
    version (the table has none). ``result`` is null while the scheduled
    contact has not happened."""
    return AdmissionContactAttemptResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        admission_request_id=dto.admission_request_id,
        attempted_at=dto.attempted_at,
        attempted_by=dto.attempted_by,
        result=dto.result,
        notes=dto.notes,
        next_follow_up_date=dto.next_follow_up_date,
    )


def _to_management_decision_response(
    dto: AdmissionManagementDecisionDTO,
) -> AdmissionManagementDecisionResponse:
    """Schema boundary for one recorded management decision (ADR-033 §19.5) —
    ten fields out, ``school_id`` mirrors ``tenant_id``, no version (the table
    has none). ``decision`` serializes its authorized value token verbatim, and
    ``pending_demand_count`` passes through as the snapshot it was: nothing is
    recomputed and no label is derived on the way out (§19.8 keeps demand
    aggregation with ACT-20)."""
    return AdmissionManagementDecisionResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        admission_request_id=dto.admission_request_id,
        decision=dto.decision.value,
        decided_by=dto.decided_by,
        decided_at=dto.decided_at,
        rationale=dto.rationale,
        program_id=dto.program_id,
        level_id=dto.level_id,
        pending_demand_count=dto.pending_demand_count,
    )


def _to_placement_test_response(dto: PlacementTestDTO) -> PlacementTestResponse:
    """Schema boundary for one placement test (ADR-033 §20.6 item 2) — ten
    fields out, ``school_id`` mirrors ``tenant_id``, no ``version`` (ADR-028
    P4).

    ``status`` serializes as its authorized label and nothing is derived from
    it: no "placement satisfied" flag is computed here, because §20.7 makes the
    gate a precondition of Confirm rather than a property of this row.
    ``requires_flag_at_scheduling`` passes through as the recorded fact it is
    (§20.5 rule 2)."""
    return PlacementTestResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        admission_request_id=dto.admission_request_id,
        program_id=dto.program_id,
        requires_flag_at_scheduling=dto.requires_flag_at_scheduling,
        status=dto.status.value,
        scheduled_date=dto.scheduled_date,
        created_by=dto.created_by,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


def _to_placement_result_response(
    dto: PlacementResultDTO,
) -> PlacementResultResponse:
    """Schema boundary for one placement result (ADR-033 §20.6 item 3) — nine
    fields out, ``school_id`` mirrors ``tenant_id``, no ``version``.

    ``recommended_level_id`` and ``raw_outcome`` are copied verbatim. Nothing
    parses the outcome and nothing recomputes the level — §20.6: "no derivation
    logic may be written". No override is folded in, so what placement
    recommended stays legible even after management disagreed."""
    return PlacementResultResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        placement_test_id=dto.placement_test_id,
        recommended_level_id=dto.recommended_level_id,
        raw_outcome=dto.raw_outcome,
        recorded_by=dto.recorded_by,
        recorded_at=dto.recorded_at,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


def _to_placement_level_override_response(
    dto: PlacementLevelOverrideDTO,
) -> PlacementLevelOverrideResponse:
    """Schema boundary for one recorded level override (ADR-033 §20.6 item 4) —
    eight fields out, ``school_id`` mirrors ``tenant_id``, and no ``version``
    because the append-only table has no such column.

    The recommended level is deliberately not carried beside it: the override
    stands next to the recommendation rather than replacing it, and a payload
    holding both would read as a diff to apply."""
    return PlacementLevelOverrideResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        placement_result_id=dto.placement_result_id,
        overridden_to_level_id=dto.overridden_to_level_id,
        decided_at=dto.decided_at,
        reason=dto.reason,
        decided_by=dto.decided_by,
        created_at=dto.created_at,
    )


def _request_repo(db: Session, tenant_id: str) -> SqlAlchemyAdmissionRequestRepository:
    return SqlAlchemyAdmissionRequestRepository(db, tenant_id=tenant_id)

def _note_repo(db: Session, tenant_id: str) -> SqlAlchemyAdmissionNoteRepository:
    return SqlAlchemyAdmissionNoteRepository(db, tenant_id=tenant_id)


def _history_repo(
    db: Session, tenant_id: str
) -> SqlAlchemyAdmissionRequestStatusHistoryRepository:
    """Tenant-scoped, append-only (ADR-033 §19.5): the repository exposes
    ``add`` and reads only, so no route can reach an update or a delete."""
    return SqlAlchemyAdmissionRequestStatusHistoryRepository(db, tenant_id=tenant_id)


def _attempts_repo(
    db: Session, tenant_id: str
) -> SqlAlchemyAdmissionContactAttemptRepository:
    """Tenant-scoped, append-only (ADR-033 §19.5): the repository exposes
    ``add`` and reads only — it has no ``update`` and no ``remove`` — so no
    route can reach an edit or a delete for a contact attempt."""
    return SqlAlchemyAdmissionContactAttemptRepository(db, tenant_id=tenant_id)


def _decisions_repo(
    db: Session, tenant_id: str
) -> SqlAlchemyAdmissionManagementDecisionRepository:
    """Tenant-scoped, append-only (ADR-033 §19.5): the repository exposes
    ``add`` and reads only — it has no ``update`` and no ``remove`` — so no
    route can reach an edit or a delete for a management decision. It also has
    no cross-request aggregate read, because that is the recommendation table
    §19.8 refuses."""
    return SqlAlchemyAdmissionManagementDecisionRepository(db, tenant_id=tenant_id)


def _placement_tests_repo(
    db: Session, tenant_id: str
) -> SqlAlchemyPlacementTestRepository:
    """Tenant-scoped placement-test repository (ADR-033 §20.6 item 2).

    ``add``, ``update`` and reads — and **no ``remove``**: §20.5 rule 3 keeps a
    recorded test forever, whatever the Program flag later says, so no route can
    reach a delete. ``update`` exists for exactly one transition, SCHEDULED ->
    COMPLETED, and is version-guarded."""
    return SqlAlchemyPlacementTestRepository(db, tenant_id=tenant_id)


def _placement_results_repo(
    db: Session, tenant_id: str
) -> SqlAlchemyPlacementResultRepository:
    """Tenant-scoped, **add-only** placement-result repository (§20.6 item 3):
    ``add`` and reads, no ``update`` and no ``remove``. The absence of
    ``update`` is what makes "an override never rewrites
    ``recommended_level_id``" unreachable rather than merely forbidden — no
    route, and no handler a route can build, has a method that writes that
    column after the insert."""
    return SqlAlchemyPlacementResultRepository(db, tenant_id=tenant_id)


def _placement_overrides_repo(
    db: Session, tenant_id: str
) -> SqlAlchemyPlacementLevelOverrideRepository:
    """Tenant-scoped, **append-only** override repository (§20.6 item 4): one
    write, ``add``, and reads. "**No UPDATE and no DELETE path may exist at any
    layer**" — so there is no PATCH and no DELETE route below, and none may be
    added, because there is no repository method to route one to."""
    return SqlAlchemyPlacementLevelOverrideRepository(db, tenant_id=tenant_id)


def _current_user_id(current_user: ICurrentUser) -> str | None:
    return current_user.user_id.value if current_user.user_id is not None else None


def _fail(result: Result[object, Failure]) -> HTTPException:
    error = result.error_or_none()
    code = error.code if error is not None else "UNKNOWN"
    detail = (
        (error.message if error is not None else "Operation failed")
        or "Operation failed"
    )
    if code == "NOT_FOUND":
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
    if code == "INVALID_STATE":
        return HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail,
        )
    if code == "CONFLICT":
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
    if code == "VALIDATION":
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail,
    )


def _run_command(handler, command) -> Any:
    try:
        result = handler.handle(command)
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _run_query(handler, query):
    result = handler.handle(query)
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _probe_request_owned(db: Session, request_id: str, tenant_id: str) -> None:
    """ID-008A ownership probe: cross-tenant access to a request is 403,
    never 404, never data; a missing request stays 404 (parity). The probe
    reads UN-scoped (P3 — reads stay legal without a tenant scope) so it
    can tell "missing" (404) from "foreign" (403); write repos stay
    tenant-scoped (ADR-028 §9)."""
    request = SqlAlchemyAdmissionRequestRepository(db).get_by_id(
        AdmissionRequestId(request_id)
    )
    if request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AdmissionRequest not found",
        )
    if request.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this admission request")


def _probe_placement_test_owned(
    db: Session, placement_test_id: str, tenant_id: str
) -> None:
    """ID-008A ownership probe for a placement-test-scoped **read** (ACT-24
    field 11): cross-tenant -> 403, missing -> 404, never data either way.

    Reads UN-scoped (P3) so it can tell "missing" from "foreign"; the repository
    the handler then uses stays tenant-scoped (ADR-028 §9)."""
    test = SqlAlchemyPlacementTestRepository(db).get_by_id(
        PlacementTestId(placement_test_id)
    )
    if test is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="PlacementTest not found",
        )
    if test.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this placement test")


def _probe_placement_result_owned(
    db: Session, placement_result_id: str, tenant_id: str
) -> None:
    """ID-008A ownership probe for a result-scoped **read** — same parity:
    cross-tenant -> 403, missing -> 404."""
    result = SqlAlchemyPlacementResultRepository(db).get_by_id(
        PlacementResultId(placement_result_id)
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="PlacementResult not found",
        )
    if result.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this placement result")


def _require_enrollment_creation(
    authorization_service: AuthorizationService, current_user: ICurrentUser
) -> None:
    """ACT-22 field 10 — the second existing code, required exactly on the
    path that uses it.

    Asking the Enrollment BC to create a row is exercising *its* authority,
    so the request path requires ``enrollments.create`` in addition to
    ``admission.enroll``. Checking it here rather than on the route keeps the
    pre-ACT-22 confirm-an-existing-enrollment path at the single permission
    it shipped with: that path creates nothing, so demanding a create code
    for it would break working callers to protect nothing. Neither code is
    new (§19.7 authorizes no new vocabulary for these acts, and ACT-21 spent
    the one code it did authorize)."""
    result = authorization_service.authorize(
        current_user, RequirePermission(PermissionCode(value="enrollments.create"))
    )
    if not result.is_allowed:
        raise ForbiddenHTTP("Permission required: enrollments.create")


def _require_student_creation(
    authorization_service: AuthorizationService, current_user: ICurrentUser
) -> None:
    """ACT-01 — ``_require_enrollment_creation``'s doctrine, one BC earlier.

    Asking the Student BC to write a ``students`` row is exercising *its*
    authority, so the paths that do it require ``students.create`` in addition
    to their own admission code. The code is not new — ``POST /students`` and
    ``POST /guardians`` already gate on it — and no admission code is added
    either (§19.7 authorizes no new vocabulary for these acts)."""
    result = authorization_service.authorize(
        current_user, RequirePermission(PermissionCode(value="students.create"))
    )
    if not result.is_allowed:
        raise ForbiddenHTTP("Permission required: students.create")


def _materializes_student(db: Session, request_id: str, tenant_id: str) -> bool:
    """Whether confirming this request would ask the Student BC to write.

    Read rather than assumed, because the answer decides whether the second
    permission is required and the rule is "required exactly on the path that
    uses it". Two confirmations materialize nothing and therefore need nothing:
    one whose request captured no gender (it stays CONFIRMED without a Student
    — OWNER DECISION 3) and one whose Student already exists. Demanding
    ``students.create`` for either would break working callers to protect
    nothing, which is the trap ACT-22 field 10 already named.

    Missing or foreign -> ``False``. The handler answers 404 from its own
    tenant-scoped read, and a permission refusal must never be the thing that
    reveals whether a request exists in another tenant."""
    request = _request_repo(db, tenant_id).get_by_id(
        AdmissionRequestId(request_id)
    )
    if request is None:
        return False
    return request.student_id is None and request.applicant.gender is not None


# ---------------------------------------------------------------------------
# Endpoints (25 on this router; app-wide OpenAPI 158 -> 161 paths and
# 211 -> 217 methods - ACT-24 added three paths carrying a write and a read
# each, counted empirically from ``app.openapi()``; ACT-01 then added one more
# path carrying a single write - POST /admission-requests/{id}/student -
# taking the app-wide count 170 -> 171 paths and 229 -> 230 methods, the app
# having grown elsewhere since ACT-24 measured it)
# ---------------------------------------------------------------------------


@router.get(
    "/admission-requests", response_model=list[AdmissionRequestResponse]
)
def list_admission_requests(
    current_user: ICurrentUser = Depends(require_permission("admission.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    # ACT-29 (Enrollment V2) — optional: the requests that name one student.
    # A student workspace needs "which admission produced this enrollment"
    # answered by a query rather than by downloading the tenant's admissions
    # and filtering client-side. Same permission, same tenant scope; omitting
    # it returns the list this route shipped with.
    student_id: str | None = Query(
        default=None,
        description="Only requests that reference this student (identity link)",
    ),
):
    dtos = _run_query(
        ListAdmissionRequestsHandler(_request_repo(db, tenant_id)),
        ListAdmissionRequestsQuery(tenant_id=tenant_id, student_id=student_id),
    )
    return [_to_request_response(d) for d in dtos]


# ---------------------------------------------------------------------------
# ACT-19 — the reception follow-up queue (ADR-033 §19.5)
#
# Declared BEFORE ``/admission-requests/{request_id}``: FastAPI matches in
# declaration order, so a static segment that sits under a path-parameter
# route would otherwise be swallowed as an id.
# ---------------------------------------------------------------------------


@router.get(
    "/admission-requests/follow-ups",
    response_model=list[AdmissionRequestResponse],
)
def list_admission_follow_ups(
    due_on: date = Query(
        ...,
        description=(
            "The business day whose follow-ups to return (YYYY-MM-DD). "
            "Required: 'today' is a business-day judgment and no school "
            "timezone is ratified, so the caller states the day it means."
        ),
    ),
    current_user: ICurrentUser = Depends(require_permission("admission.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """"Call these parents today" — the requests whose current open follow-up
    date is ``due_on`` (ADR-033 §19.5, ACT-19).

    ``admission.view`` (§19.7 — reads create no permission code). One indexed
    equality on ``admission_requests.next_follow_up_date``, the stored
    projection of the latest contact attempt; the cockpit no longer fetches
    every request and filters client-side.

    ``due_on`` is **required**, and that is the timezone answer rather than a
    gap: the server does not decide what "today" is on the caller's behalf.
    Equality, not "on or before" — an overdue bucket is Operations Center
    vocabulary (§19.6, blocked by GOV-07), and nothing here auto-defers (§29
    OD-1 leaves the 90-day expiration NOT_DECIDED). A request with no open
    follow-up date is simply absent; it is never defaulted into the queue.

    Read-only, like every other follow-up surface: the date is written only by
    ``schedule-contact`` and ``record-contact``, and a changed date is a new
    attempt (§19.5)."""
    dtos = _run_query(
        ListAdmissionFollowUpsHandler(_request_repo(db, tenant_id)),
        ListAdmissionFollowUpsQuery(tenant_id=tenant_id, due_on=due_on),
    )
    return [_to_request_response(d) for d in dtos]


@router.post(
    "/admission-requests",
    response_model=AdmissionRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_admission_request(
    data: AdmissionRequestCreate,
    current_user: ICurrentUser = Depends(require_permission("admission.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _request_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    validator = _AdmissionReferenceValidator(
        ProgramRepository(db), LevelRepository(db),
        CurriculumRepository(db), StudentRepository(db),
        SubjectRepository(db),
        # ACT-27 (ADR-037 §18.6) — a READER of the Students BC's guardians,
        # for the same-tenant existence probe and nothing else. Unscoped so
        # the probe can tell 'absent' from 'another tenant's' and answer 404
        # to both. Admission may not write, update or delete a guardian row
        # through any route, and no handler on this router is given a path
        # that could.
        guardians=SqlAlchemyGuardianRepository(db),
    )
    return _to_request_response(
        _run_command(
            CreateAdmissionRequestHandler(repo, uow, publisher, validator),
            CreateAdmissionRequestCommand(
                tenant_id=tenant_id,
                first_name=data.first_name,
                last_name=data.last_name,
                email=data.email,
                phone=data.phone,
                first_name_ar=data.first_name_ar,
                last_name_ar=data.last_name_ar,
                gender=(
                    DomainApplicantGender(data.gender.value)
                    if data.gender is not None
                    else None
                ),
                guardian_name=data.guardian_name,
                guardian_phone=data.guardian_phone,
                guardian_id=data.guardian_id,
                guardian_relationship=(
                    DomainGuardianRelationship(data.guardian_relationship.value)
                    if data.guardian_relationship is not None
                    else None
                ),
                program_id=data.program_id,
                level_id=data.level_id,
                subject_id=data.subject_id,
                student_id=data.student_id,
            ),
        )
    )


@router.get(
    "/admission-requests/{request_id}",
    response_model=AdmissionRequestResponse,
)
def get_admission_request(
    request_id: str,
    current_user: ICurrentUser = Depends(require_permission("admission.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_request_owned(db, request_id, tenant_id)
    dto = _run_query(
        GetAdmissionRequestByIdHandler(_request_repo(db, tenant_id)),
        GetAdmissionRequestByIdQuery(
            tenant_id=tenant_id, request_id=request_id
        ),
    )
    return _to_request_response(dto)


@router.post(
    "/admission-requests/{request_id}/cancel",
    response_model=AdmissionRequestResponse,
)
def cancel_admission_request(
    request_id: str,
    current_user: ICurrentUser = Depends(require_permission("admission.cancel")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """-> CANCELLED (terminal). **Widened by ADR-033 §19.4** from NEW-only
    to every non-terminal state; ``admission.cancel`` is unchanged (§19.7 —
    widened only in which states it accepts). Cancelling an already-terminal
    request is refused with 409."""
    repo = _request_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_request_response(
        _run_command(
            CancelAdmissionRequestHandler(
                repo, uow, publisher, _history_repo(db, tenant_id)
            ),
            CancelAdmissionRequestCommand(
                tenant_id=tenant_id,
                request_id=request_id,
                cancelled_by=_current_user_id(current_user),
            ),
        )
    )


@router.post(
    "/admission-requests/{request_id}/enroll",
    response_model=AdmissionRequestResponse,
)
def confirm_enrollment(
    request_id: str,
    data: EnrollmentConfirmationCreate,
    current_user: ICurrentUser = Depends(require_permission("admission.enroll")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    authorization_service: AuthorizationService = Depends(get_authorization_service),
):
    """ADR-033 §8 intake — Admission never writes ``students``/
    ``enrollments``; the enrollment row is created through the Enrollment
    BC's OWN surface, and this route then transitions **CONFIRMED ->
    ENROLLED** (terminal). §19.4 narrowed the source state from NEW: a
    request that has not been confirmed is refused with 409.

    **ACT-22 restores the documented ordering.** Omit ``enrollment_id`` and
    Admission *requests* the enrollment: the Enrollment BC creates it through
    its own ratified surface behind ``EnrollmentIntakePort``, and the
    transition then verifies the row exactly as it verifies one it was handed.
    Supply ``enrollment_id`` and the pre-ACT-22 intake runs unchanged, so a
    caller that already created the enrollment keeps working (field 12).

    **Two permissions, each required exactly when its context is asked to
    write** (field 10, both codes pre-existing). ``admission.enroll`` gates
    the route, because every shape of it ends an admission. The request path
    additionally requires ``enrollments.create``, because that path asks the
    Enrollment BC to create a row and the authority to do that is the
    Enrollment BC's to grant. The confirm-existing path creates nothing and
    so still needs only ``admission.enroll`` — the shipped contract is not
    quietly widened for callers who were already using it."""
    if data.enrollment_id is None:
        _require_enrollment_creation(authorization_service, current_user)
    repo = _request_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_request_response(
        _run_command(
            RequestEnrollmentHandler(
                repo,
                uow,
                publisher,
                EnrollmentRepository(db),
                _history_repo(db, tenant_id),
                EnrollmentBcIntakeAdapter(db),
            ),
            RequestEnrollmentCommand(
                tenant_id=tenant_id,
                request_id=request_id,
                enrollment_id=data.enrollment_id,
                student_id=data.student_id,
                subject_id=data.subject_id,
                enrolled_by=_current_user_id(current_user),
            ),
        )
    )


@router.post(
    "/admission-requests/{request_id}/notes",
    response_model=AdmissionNoteResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_admission_note(
    request_id: str,
    data: AdmissionNoteCreate,
    current_user: ICurrentUser = Depends(require_permission("admission.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _request_repo(db, tenant_id)
    notes = _note_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    return _to_note_response(
        _run_command(
            AddAdmissionNoteHandler(repo, notes, uow),
            AddAdmissionNoteCommand(
                tenant_id=tenant_id,
                request_id=request_id,
                content=data.content,
                created_by=_current_user_id(current_user),
            ),
        )
    )


@router.get(
    "/admission-requests/{request_id}/notes",
    response_model=list[AdmissionNoteResponse],
)
def list_admission_notes(
    request_id: str,
    current_user: ICurrentUser = Depends(require_permission("admission.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ACT-06 - read half of the shipped notes capability (BR-108). Notes
    are add-only history (OD-1 - never edited, never deleted); ordering is
    created_at asc. Ownership probe parity with the other five routes:
    cross-tenant -> 403, missing -> 404."""
    _probe_request_owned(db, request_id, tenant_id)
    dtos = _run_query(
        ListAdmissionNotesHandler(
            _request_repo(db, tenant_id), _note_repo(db, tenant_id)
        ),
        ListAdmissionNotesQuery(tenant_id=tenant_id, request_id=request_id),
    )
    return [_to_note_response(d) for d in dtos]


# ---------------------------------------------------------------------------
# ACT-17 — the ADR-033 §19.4 pipeline transitions and the §19.5 log
#
# One helper per route rather than a generic dispatcher: the permission gate
# differs (``admission.create`` for reception work, ``admission.decide`` for
# the management decisions), and §19.7 is the point the ADR asks not to blur.
# ---------------------------------------------------------------------------


def _run_transition(db: Session, tenant_id: str, handler_cls, command):
    handler = handler_cls(
        _request_repo(db, tenant_id),
        SessionUnitOfWork(db),
        InMemoryEventPublisher(),
        _history_repo(db, tenant_id),
    )
    return _to_request_response(_run_command(handler, command))


@router.post(
    "/admission-requests/{request_id}/queue-for-follow-up",
    response_model=AdmissionRequestResponse,
)
def queue_admission_request_for_follow_up(
    request_id: str,
    data: AdmissionTransitionCreate | None = None,
    current_user: ICurrentUser = Depends(require_permission("admission.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """``QueueForFollowUp`` — NEW/CONTACT_SCHEDULED/CONTACTED/DEFERRED ->
    WAITING (ADR-033 §19.4).

    Gated by ``admission.create``: this is the reception desk recording its
    own work (§19.7). A request may stay in WAITING indefinitely (BR-107) —
    nothing expires it, and no auto-defer exists (§19.8)."""
    return _run_transition(
        db,
        tenant_id,
        QueueForFollowUpHandler,
        QueueForFollowUpCommand(
            tenant_id=tenant_id,
            request_id=request_id,
            changed_by=_current_user_id(current_user),
            reason=data.reason if data is not None else None,
        ),
    )


@router.post(
    "/admission-requests/{request_id}/confirm",
    response_model=AdmissionRequestResponse,
)
def confirm_admission_request(
    request_id: str,
    data: AdmissionTransitionCreate | None = None,
    current_user: ICurrentUser = Depends(require_permission("admission.decide")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    authorization_service: AuthorizationService = Depends(
        get_authorization_service
    ),
):
    """``Confirm`` — NEW/WAITING/CONTACTED -> CONFIRMED (ADR-033 §19.4).

    Writes **no** enrollment row and creates **no** group (E-1): confirmation
    precedes the enrollment request, and ENROLLED still fires only when the
    §8 intake confirms an enrollment row exists. Gated by the one new code
    ``admission.decide`` (§19.7) — deciding is a management act, not a
    reception act (OD-1 items 6 and 7).

    **ACT-25 — the placement gate (§20.7).** Where this request's Program has
    ``requires_placement_test`` true *at this moment*, confirmation is refused
    with **422** until a COMPLETED placement test with a result exists, and the
    refusal names what is missing rather than saying "not allowed". The gate is
    a precondition on this command: the route gains no path, no status label
    and no permission code, and §19.4's matrix is untouched.

    The flag is read server-side through the Program reader, so the caller
    needs no ``programs.view`` — the same shape as ACT-24's
    ``SchedulePlacementTest``, which resolves the same flag under
    ``admission.create`` alone. A management principal who cannot browse
    programs can still confirm; what it cannot do is confirm past the gate.

    This is the one transition route that does not go through
    ``_run_transition``: the guard needs the Program reader and the two
    placement readers, and the other three transitions must not be given
    them.

    **ACT-01 — the Student, materialized here.** Admission is the single
    operational entry point for registering a student, so the confirmation
    that accepts the applicant is also what turns the applicant into a
    Student — through the Student BC's own application surface, inside this
    route's single transaction. Two consequences the route makes explicit:

    * ``students.create`` is required **only when this confirmation would
      actually materialize** (``_materializes_student``). A confirmation whose
      request captured no gender materializes nothing and stays CONFIRMED
      (OWNER DECISION 3), and one whose Student already exists materializes
      nothing either; demanding a second code for those would break working
      callers to protect nothing — ``_require_enrollment_creation``'s doctrine.
    * the Student is written by ``StudentBcIntakeAdapter``, not by this
      router. No ``students`` INSERT is reachable from here, and no gender is
      defaulted anywhere along the path: absent gender is a skip, never a
      fabricated ``MALE``."""
    if _materializes_student(db, request_id, tenant_id):
        _require_student_creation(authorization_service, current_user)
    handler = ConfirmAdmissionRequestHandler(
        _request_repo(db, tenant_id),
        SessionUnitOfWork(db),
        InMemoryEventPublisher(),
        _history_repo(db, tenant_id),
        ProgramRepository(db),
        # Readers only — a gate that could write a placement record could
        # satisfy itself (ACT-25 field 14).
        _placement_tests_repo(db, tenant_id),
        _placement_results_repo(db, tenant_id),
        # ACT-01 — the Student BC's own surface, sharing this transaction
        # (CallerCommittedUnitOfWork inside; the commit stays here).
        StudentBcIntakeAdapter(db),
    )
    return _to_request_response(
        _run_command(
            handler,
            ConfirmAdmissionRequestCommand(
                tenant_id=tenant_id,
                request_id=request_id,
                changed_by=_current_user_id(current_user),
                reason=data.reason if data is not None else None,
            ),
        )
    )


@router.post(
    "/admission-requests/{request_id}/defer",
    response_model=AdmissionRequestResponse,
)
def defer_admission_request(
    request_id: str,
    data: AdmissionTransitionCreate | None = None,
    current_user: ICurrentUser = Depends(require_permission("admission.decide")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """``Defer`` -> DEFERRED (ADR-033 §19.4).

    **Not terminal** — the applicant remains in history and may be requeued
    (OD-1 item 4). No auto-expiry, no overdue state and no 90-day rule: PR-7
    has no parameters and stays NOT_DECIDED (§19.8)."""
    return _run_transition(
        db,
        tenant_id,
        DeferAdmissionRequestHandler,
        DeferAdmissionRequestCommand(
            tenant_id=tenant_id,
            request_id=request_id,
            changed_by=_current_user_id(current_user),
            reason=data.reason if data is not None else None,
        ),
    )


@router.post(
    "/admission-requests/{request_id}/decline",
    response_model=AdmissionRequestResponse,
)
def decline_admission_request(
    request_id: str,
    data: AdmissionTransitionCreate | None = None,
    current_user: ICurrentUser = Depends(require_permission("admission.decide")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """``Decline`` -> DECLINED (ADR-033 §19.4).

    Terminal, and the record stays in history. There is **no reopen edge**: a
    declined applicant who returns is a NEW request, which preserves the
    earlier record instead of overwriting it (OD-1 item 5)."""
    return _run_transition(
        db,
        tenant_id,
        DeclineAdmissionRequestHandler,
        DeclineAdmissionRequestCommand(
            tenant_id=tenant_id,
            request_id=request_id,
            changed_by=_current_user_id(current_user),
            reason=data.reason if data is not None else None,
        ),
    )


@router.get(
    "/admission-requests/{request_id}/status-history",
    response_model=list[AdmissionStatusHistoryResponse],
)
def list_admission_status_history(
    request_id: str,
    current_user: ICurrentUser = Depends(require_permission("admission.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """The permanent transition log for one request (ADR-033 §19.5).

    This is the log's **only** surface: it is append-only, so there is no
    PATCH and no DELETE here and none may be added — waiting, deferred and
    declined applicants remain in history, and history is never silently
    deleted (OD-1 items 4 and 5). Ordering is ``changed_at`` asc. Ownership
    probe parity with the other read routes: cross-tenant -> 403,
    missing -> 404."""
    _probe_request_owned(db, request_id, tenant_id)
    dtos = _run_query(
        ListAdmissionStatusHistoryHandler(
            _request_repo(db, tenant_id), _history_repo(db, tenant_id)
        ),
        ListAdmissionStatusHistoryQuery(
            tenant_id=tenant_id, request_id=request_id
        ),
    )
    return [_to_history_response(d) for d in dtos]


# ---------------------------------------------------------------------------
# ACT-18 — the BR-105/109 contact history (ADR-033 §19.5)
#
# Both writes are ``admission.create``: §19.7 puts "schedule a contact,
# record a contact attempt" in the reception column, not the decision column,
# so neither route may borrow ``admission.decide``. Both return the appended
# **attempt** — §19.5 makes it the source of truth — and both are 201, since
# each call creates a row that is never afterwards updated or deleted.
#
# There is deliberately no PATCH and no DELETE here, and none may be added: a
# corrected follow-up date is a NEW attempt (§19.5), rescheduling is a NEW
# scheduled attempt (§19.6 released ``Reschedule`` as redundant), and an
# attempt is never silently deleted (OD-1 item 5).
# ---------------------------------------------------------------------------


def _run_contact(db: Session, tenant_id: str, handler_cls, command):
    """Both contact commands take the same five collaborators — the attempt
    repository sits beside the history repository because the attempt row and
    the status-history row land in one unit of work (BR-105)."""
    handler = handler_cls(
        _request_repo(db, tenant_id),
        _attempts_repo(db, tenant_id),
        SessionUnitOfWork(db),
        InMemoryEventPublisher(),
        _history_repo(db, tenant_id),
    )
    return _to_attempt_response(_run_command(handler, command))

@router.post(
    "/admission-requests/{request_id}/schedule-contact",
    response_model=AdmissionContactAttemptResponse,
    status_code=status.HTTP_201_CREATED,
)
def schedule_admission_contact(
    request_id: str,
    data: AdmissionContactScheduleCreate,
    current_user: ICurrentUser = Depends(require_permission("admission.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """``ScheduleContact`` — NEW/WAITING/CONTACTED -> CONTACT_SCHEDULED
    (ADR-033 §19.4: "a scheduled date is required; creates the attempt
    record").

    Gated by ``admission.create`` (§19.7 — reception work). The body is
    required because the scheduled date is: a missing
    ``next_follow_up_date`` is a 422 at the boundary. ``result`` stays null —
    the contact has not happened yet — and ``attempted_at``/``attempted_by``
    are the server's, so an append-only row cannot be backdated or
    misattributed by a client.

    The follow-up date is written to the attempt **and** projected onto
    ``admission_requests.next_follow_up_date`` in the same unit of work
    (ACT-19): §19.5 makes the attempt the source of truth and the column a
    stored projection, which is why the projection is assigned from the
    appended attempt rather than from this body."""
    return _run_contact(
        db,
        tenant_id,
        ScheduleContactHandler,
        ScheduleContactCommand(
            tenant_id=tenant_id,
            request_id=request_id,
            next_follow_up_date=data.next_follow_up_date,
            notes=data.notes,
            changed_by=_current_user_id(current_user),
        ),
    )

@router.post(
    "/admission-requests/{request_id}/record-contact",
    response_model=AdmissionContactAttemptResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_admission_contact(
    request_id: str,
    data: AdmissionContactRecordCreate,
    current_user: ICurrentUser = Depends(require_permission("admission.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """``RecordContact`` — WAITING/CONTACT_SCHEDULED/NEW... -> CONTACTED per
    the exhaustive §19.4 matrix (ADR-033 §19.4: "records date, user, result,
    notes, next follow-up (BR-105/109); append-only").

    Gated by ``admission.create`` (§19.7 — reception work). ``result`` is
    required free text: no vocabulary of result values is ratified, so none
    is invented (the recommendation labels are ACT-20's).

    BR-109 — "a person may be contacted multiple times" — is served by the
    authorized cycle ``CONTACTED`` -> ``CONTACT_SCHEDULED`` -> ``CONTACTED``
    (or back through ``WAITING``), each pass appending its own row. §19.4 has
    no self-edge and the matrix is exhaustive, so calling this route twice in
    a row is refused with 409; widening the matrix would be an amendment, not
    an implementation decision."""
    return _run_contact(
        db,
        tenant_id,
        RecordContactHandler,
        RecordContactCommand(
            tenant_id=tenant_id,
            request_id=request_id,
            result=data.result,
            notes=data.notes,
            next_follow_up_date=data.next_follow_up_date,
            changed_by=_current_user_id(current_user),
        ),
    )

@router.get(
    "/admission-requests/{request_id}/contact-attempts",
    response_model=list[AdmissionContactAttemptResponse],
)
def list_admission_contact_attempts(
    request_id: str,
    current_user: ICurrentUser = Depends(require_permission("admission.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """The BR-105/109 contact history for one request (ADR-033 §19.5).

    ``admission.view`` (§19.7 — reads). This is the attempt log's **only**
    surface: the table is append-only, so there is no PATCH and no DELETE
    here and none may be added — an attempt is never silently deleted (OD-1
    item 5). Ordering is ``attempted_at`` asc, ``id`` asc.

    A contact attempt is not an admission note: notes stay free text on
    ``/notes``, and this route never returns one (ACT-18 field 14). Ownership
    probe parity with the other read routes: cross-tenant -> 403,
    missing -> 404."""
    _probe_request_owned(db, request_id, tenant_id)
    dtos = _run_query(
        ListAdmissionContactAttemptsHandler(
            _request_repo(db, tenant_id), _attempts_repo(db, tenant_id)
        ),
        ListAdmissionContactAttemptsQuery(
            tenant_id=tenant_id, request_id=request_id
        ),
    )
    return [_to_attempt_response(d) for d in dtos]


# ---------------------------------------------------------------------------
# ACT-21 — the management decision record (ADR-033 §19.5)
#
# "Recording a decision executes nothing" (§19.5, §19.9). Both routes below
# honour that literally: the POST appends one row and publishes one event with
# no in-tree consumer, and neither route creates a group, writes an enrollment,
# moves a status or appends status history.
#
# There is deliberately no PATCH and no DELETE here, and none may be added: the
# table is append-only, a changed mind is a NEW decision row, and history is
# preserved (plan ACT-21 field 12 / OD-1 item 5).
#
# There is also no ``/management-decisions`` collection route across requests
# and no per-program aggregate: that is the shape of the recommendation table
# §19.8 refuses, and demand aggregation is ACT-20's, still blocked.
# ---------------------------------------------------------------------------


@router.post(
    "/admission-requests/{request_id}/management-decisions",
    response_model=AdmissionManagementDecisionResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_admission_management_decision(
    request_id: str,
    data: AdmissionManagementDecisionCreate,
    current_user: ICurrentUser = Depends(require_permission("admission.decide")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Record the management decision taken against a demand recommendation
    (ADR-033 §19.5 — "``decision`` (open_group / delay / reject / merge /
    open_multiple / split) ... **Recording a decision executes nothing**").

    Gated by ``admission.decide`` — the ONE new permission code §19.7
    authorizes, seeded by this act: "the management decision record (ACT-21) is
    that same authority applied to a group recommendation. One code, five
    surfaces." A principal holding only ``admission.create`` is refused here,
    exactly as it is refused at confirm/defer/decline.

    **Nothing is executed.** A decision of ``open_group`` does not open a group;
    ``merge`` merges no demand; ``split`` splits no level; ``reject`` declines
    no request and ``delay`` defers none — those two remain reachable only
    through ``/decline`` and ``/defer`` and the exhaustive §19.4 matrix. The
    request's status, ``version`` and status history are all untouched, because
    §19.3 gives the management decision no lifecycle state. This is not an
    approval step and the row enters no queue (§19.6; an approval queue is
    GOV-07).

    The demand context is the server's: ``program_id`` and ``level_id`` come
    from the request, and ``pending_demand_count`` from a COUNT over the
    pre-decision pool (NEW/WAITING/CONTACT_SCHEDULED/CONTACTED) for that pair.
    They are recorded as the decision's own inputs rather than as a foreign key
    into the recommendation table §19.8 refuses (plan ACT-21 field 13). The
    count carries no threshold and no label, so this route does not do ACT-20's
    work. ``decided_at``/``decided_by`` are the server's, so an append-only row
    cannot be backdated or misattributed by a client.

    Ownership parity with the other request-scoped **writes**: a foreign
    request is 404, not 403, and appends nothing. Mutating commands leak no
    existence — the tenant-scoped repository simply does not find the row, so
    this route runs no ownership probe (the reads on this router do, because
    ID-008A distinguishes "foreign" from "missing" on a read)."""
    handler = RecordManagementDecisionHandler(
        _request_repo(db, tenant_id),
        _decisions_repo(db, tenant_id),
        SessionUnitOfWork(db),
        InMemoryEventPublisher(),
    )
    return _to_management_decision_response(
        _run_command(
            handler,
            RecordManagementDecisionCommand(
                tenant_id=tenant_id,
                request_id=request_id,
                decision=data.decision.value,
                rationale=data.rationale,
                decided_by=_current_user_id(current_user),
            ),
        )
    )


@router.get(
    "/admission-requests/{request_id}/management-decisions",
    response_model=list[AdmissionManagementDecisionResponse],
)
def list_admission_management_decisions(
    request_id: str,
    current_user: ICurrentUser = Depends(require_permission("admission.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """The management-decision history for one request (ADR-033 §19.5, ACT-21
    field 8).

    ``admission.view`` (§19.7 — reads), deliberately **not**
    ``admission.decide``: reading what was decided is a read, and gating it
    behind the decide authority would hide the record from the reception desk
    that has to live with it.

    This is the record's **only** read surface: the table is append-only, so
    there is no PATCH and no DELETE here and none may be added — history is
    preserved (field 12) and a decision is never silently deleted (OD-1 item
    5). Ordering is ``decided_at`` asc, ``id`` asc, so a superseded decision
    stays visible beside the one that replaced it.

    Ownership probe parity with the other read routes: cross-tenant -> 403,
    missing -> 404."""
    _probe_request_owned(db, request_id, tenant_id)
    dtos = _run_query(
        ListAdmissionManagementDecisionsHandler(
            _request_repo(db, tenant_id), _decisions_repo(db, tenant_id)
        ),
        ListAdmissionManagementDecisionsQuery(
            tenant_id=tenant_id, request_id=request_id
        ),
    )
    return [_to_management_decision_response(d) for d in dtos]


# ---------------------------------------------------------------------------
# ACT-24 — placement test, result and recommended level (ADR-033 §20.6,
# Amendment A2). Six endpoints on three paths, and the set is deliberately
# closed:
#
# * three writes, matching the three commands §20.8 releases — schedule, record,
#   override — and no fourth. There is no cancel route (the label is released,
#   the command is not), no re-record route and no retake route (§20.10 item 1
#   is undecided; §20.8 keeps ``retake`` forbidden).
# * three reads, all ``admission.view``.
# * **no PATCH and no DELETE anywhere below**, on any of the three tables:
#   §20.6 for the override table ("no UPDATE and no DELETE path may exist at any
#   layer"), §20.5 rule 3 for the other two ("a result already recorded is never
#   deleted, whatever the flag says").
#
# Zero new permission codes (§20.9): ``admission.create`` to schedule and
# record, ``admission.view`` to read, ``admission.decide`` to override.
#
# Nothing here enrolls anybody, and no enrollment repository is reachable from
# any of the six handlers: the recommended level is advice (OD-2) and E-1
# forbids Admission to write enrollment persistence.
# ---------------------------------------------------------------------------


@router.post(
    "/admission-requests/{request_id}/placement-tests",
    response_model=PlacementTestResponse,
    status_code=status.HTTP_201_CREATED,
)
def schedule_placement_test(
    request_id: str,
    data: PlacementTestCreate,
    current_user: ICurrentUser = Depends(require_permission("admission.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Record that a placement test is to be taken for one request (ADR-033
    §20.6 item 2).

    ``program_id`` comes off the request and ``requires_flag_at_scheduling`` from
    the Program, read through the Program repository rather than by touching the
    ``programs`` table (§20.5 rule 1) — and then **recorded**, because rule 2
    requires the flag actually used be stored rather than re-derived later.
    Neither is a client input (``extra="forbid"``).

    A test may be scheduled whether or not the Program requires one, and the
    honest flag value is recorded either way (§20.5 rule 4). This route gates
    nothing: §20.7 puts the gate on Confirm, which is ACT-25.

    The request's status, ``version`` and status history are untouched —
    placement is a precondition of a transition, not a state (§20.7), so
    ``WAITING_PLACEMENT`` is not written, cleared or read here (§20.10 item 4).

    Ownership parity with the other request-scoped **writes**: a foreign request
    is 404, not 403, and schedules nothing — a mutating command leaks no
    existence, so this route runs no ownership probe (the reads below do)."""
    handler = SchedulePlacementTestHandler(
        _request_repo(db, tenant_id),
        _placement_tests_repo(db, tenant_id),
        ProgramRepository(db),
        SessionUnitOfWork(db),
        InMemoryEventPublisher(),
    )
    return _to_placement_test_response(
        _run_command(
            handler,
            SchedulePlacementTestCommand(
                tenant_id=tenant_id,
                request_id=request_id,
                scheduled_date=data.scheduled_date,
                created_by=_current_user_id(current_user),
            ),
        )
    )

@router.get(
    "/admission-requests/{request_id}/placement-tests",
    response_model=list[PlacementTestResponse],
)
def list_placement_tests(
    request_id: str,
    current_user: ICurrentUser = Depends(require_permission("admission.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """The placement tests recorded for one request (ADR-033 §20.6 item 2).

    Oldest first and unreduced: no "current" test is selected and no
    satisfaction verdict is returned. Picking a winner among several rows is a
    retake rule (§20.10 item 1, undecided — "permission by silence is not
    authorization to build a retake flow"), and answering "is placement
    satisfied" belongs to ACT-25's gate (§20.7).

    ``admission.view`` (§20.9). This and the two reads below are the tables'
    only read surfaces, and there is no PATCH or DELETE beside them.

    Ownership probe parity with the other read routes: cross-tenant -> 403,
    missing -> 404."""
    _probe_request_owned(db, request_id, tenant_id)
    dtos = _run_query(
        ListPlacementTestsHandler(
            _request_repo(db, tenant_id), _placement_tests_repo(db, tenant_id)
        ),
        ListPlacementTestsQuery(tenant_id=tenant_id, request_id=request_id),
    )
    return [_to_placement_test_response(d) for d in dtos]

@router.post(
    "/placement-tests/{placement_test_id}/result",
    response_model=PlacementResultResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_placement_result(
    placement_test_id: str,
    data: PlacementResultCreate,
    current_user: ICurrentUser = Depends(require_permission("admission.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Record the outcome of one placement test and the level it recommends
    (ADR-033 §20.6 item 3).

    **The level is entered, never computed.** §20.6: "``recommended_level_id``
    is chosen by whoever records the result, ``raw_outcome`` is free text beside
    it, and **no derivation logic may be written** — not a band table, not a
    threshold constant, not a mapping function, not a default." So the body
    carries the level directly, ``raw_outcome`` is free text that nothing parses,
    and the schema forbids ``score``, ``band``, ``grade`` and ``threshold``
    outright (§20.10 item 2 leaves scoring undecided).

    **Recording a result mutates no enrollment** (ACT-24 field 12, E-1). No
    enrollment is created, confirmed or moved; no group is created or changed;
    the applicant is not promoted to the recommended level. The recommendation is
    advice under OD-2, and acting on it stays a separate deliberate act — which
    is why no enrollment repository is passed to this handler and none can be.
    The request's own status, ``version`` and history are likewise untouched.

    The test moves SCHEDULED -> COMPLETED in the same unit of work, which is the
    state §20.7's gate will read. At most one result per test: a second attempt
    is 409, and nothing supersedes the first (§20.10 item 1).

    ``recorded_at``/``recorded_by`` are the server's. Foreign test -> 404, as on
    every other write."""
    handler = RecordPlacementResultHandler(
        _placement_tests_repo(db, tenant_id),
        _placement_results_repo(db, tenant_id),
        LevelRepository(db),
        SessionUnitOfWork(db),
        InMemoryEventPublisher(),
    )
    return _to_placement_result_response(
        _run_command(
            handler,
            RecordPlacementResultCommand(
                tenant_id=tenant_id,
                placement_test_id=placement_test_id,
                recommended_level_id=data.recommended_level_id,
                raw_outcome=data.raw_outcome,
                recorded_by=_current_user_id(current_user),
            ),
        )
    )

@router.get(
    "/placement-tests/{placement_test_id}/result",
    response_model=PlacementResultResponse,
)
def get_placement_result(
    placement_test_id: str,
    current_user: ICurrentUser = Depends(require_permission("admission.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """The result of one placement test (ADR-033 §20.6 item 3).

    One row or 404 — ``uq_placement_result_per_test`` makes this single-valued,
    so there is no list and no "latest" selection. A SCHEDULED or CANCELLED test
    simply has no result and returns 404, a distinction §20.7 makes load-bearing
    for ACT-25's gate.

    ``recommended_level_id`` comes back exactly as recorded, never re-derived
    from ``raw_outcome`` and never replaced by the level of a later override —
    the override is recorded beside the recommendation (§20.6) and is read from
    its own endpoint below.

    ``admission.view`` (§20.9). Probe parity: cross-tenant -> 403, missing ->
    404."""
    _probe_placement_test_owned(db, placement_test_id, tenant_id)
    dto = _run_query(
        GetPlacementResultHandler(
            _placement_tests_repo(db, tenant_id),
            _placement_results_repo(db, tenant_id),
        ),
        GetPlacementResultQuery(
            tenant_id=tenant_id, placement_test_id=placement_test_id
        ),
    )
    return _to_placement_result_response(dto)

@router.post(
    "/placement-results/{placement_result_id}/level-overrides",
    response_model=PlacementLevelOverrideResponse,
    status_code=status.HTTP_201_CREATED,
)
def override_placement_level(
    placement_result_id: str,
    data: PlacementLevelOverrideCreate,
    current_user: ICurrentUser = Depends(require_permission("admission.decide")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Record that management chose a different level from the one placement
    recommended (ADR-033 §20.6 item 4).

    **Recorded beside, never over.** §20.6: "An override never rewrites
    ``recommended_level_id``; it is recorded *beside* it, which is what OD-2's
    'management may override' and ACT-24's acceptance criterion both require."
    One INSERT happens and the result row is not touched — the result repository
    reachable from here has no ``update`` to call. ACT-24 field 15 names the
    rewrite, and an UPDATE/DELETE path on this table, as what destroys the audit
    trail.

    **Nothing is executed.** The override enrolls nobody, creates no group and
    moves no existing enrollment (field 14, E-1); it does not confirm or advance
    the request, and it does not edit the result. It is a record of a decision,
    and applying it stays a separate deliberate act.

    ``admission.decide`` — the management authority already seeded by ACT-21;
    §20.9 authorizes no new code. A principal holding only ``admission.create``
    is refused here, exactly as at confirm/defer/decline.

    Appending, not replacing: a second override is appended beside the first
    (§20.10 item 5 has not ruled whether that is legitimate, so nothing here
    presents either as winning). ``decided_at``/``decided_by`` are the server's,
    so an append-only row cannot be backdated or misattributed. Foreign result ->
    404, as on every other write."""
    handler = OverridePlacementLevelHandler(
        _placement_results_repo(db, tenant_id),
        _placement_overrides_repo(db, tenant_id),
        LevelRepository(db),
        SessionUnitOfWork(db),
        InMemoryEventPublisher(),
    )
    return _to_placement_level_override_response(
        _run_command(
            handler,
            OverridePlacementLevelCommand(
                tenant_id=tenant_id,
                placement_result_id=placement_result_id,
                overridden_to_level_id=data.overridden_to_level_id,
                reason=data.reason,
                decided_by=_current_user_id(current_user),
            ),
        )
    )

@router.get(
    "/placement-results/{placement_result_id}/level-overrides",
    response_model=list[PlacementLevelOverrideResponse],
)
def list_placement_level_overrides(
    placement_result_id: str,
    current_user: ICurrentUser = Depends(require_permission("admission.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """The override trail of one placement result (ADR-033 §20.6 item 4).

    The table's **only** surface besides the append above: no PATCH and no
    DELETE, and none may be added — "**No UPDATE and no DELETE path may exist at
    any layer**". A superseded override stays visible beside the one that
    followed it, oldest first.

    Unreduced. No effective level is computed from the trail (derivation is
    forbidden in every form, §20.6) and no row is marked as winning, because
    §20.10 item 5 has not ruled whether an override may itself be overridden.
    The recommendation the trail departs from is read from the result endpoint,
    where it remains unchanged.

    ``admission.view``, deliberately not ``admission.decide``: reading what was
    decided is a read (§19.7 precedent, §20.9). Probe parity: cross-tenant ->
    403, missing -> 404."""
    _probe_placement_result_owned(db, placement_result_id, tenant_id)
    dtos = _run_query(
        ListPlacementLevelOverridesHandler(
            _placement_results_repo(db, tenant_id),
            _placement_overrides_repo(db, tenant_id),
        ),
        ListPlacementLevelOverridesQuery(
            tenant_id=tenant_id, placement_result_id=placement_result_id
        ),
    )
    return [_to_placement_level_override_response(d) for d in dtos]


# ---------------------------------------------------------------------------
# ACT-01 — the Student for an admission confirmed before ACT-01 existed
# (OWNER DECISION 3)
#
# One endpoint on one new path, and it is deliberately the only one. In the
# normal flow confirmation materializes the Student, so nothing calls this;
# it exists for the requests already sitting at CONFIRMED without the intake
# data ACT-01 requires. OWNER DECISION 3 rules those requests "remain
# CONFIRMED", forbids inferring or fabricating what they lack, and gives the
# completion path as "operator supplies missing data -> Student
# materialization -> Enrollment". This is that middle step.
#
# No new status, no new edge and no history row: §19.4's exhaustive matrix is
# untouched, because a CONFIRMED request that gains its Student is still
# CONFIRMED. No new permission vocabulary either (§19.7) — the two codes it
# gates on both already exist.
#
# There is no bulk route here and none may be added: a route that materialized
# many students at once would be the backfill OWNER DECISION 3 forbids, whether
# or not the operator typed each value.
# ---------------------------------------------------------------------------


@router.post(
    "/admission-requests/{request_id}/student",
    response_model=AdmissionRequestResponse,
)
def materialize_admission_student(
    request_id: str,
    data: StudentMaterializationCreate | None = None,
    current_user: ICurrentUser = Depends(require_permission("admission.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    authorization_service: AuthorizationService = Depends(
        get_authorization_service
    ),
):
    """Materialize the Student of a CONFIRMED admission request (ACT-01).

    **Two permissions, both existing.** ``admission.create`` because supplying
    intake data is reception work recording its own (§19.7), **and**
    ``students.create`` because the call ends in a ``students`` row written by
    the Student BC. Unlike ``/confirm``, the second code is required
    unconditionally: producing the Student is this route's entire purpose, so
    there is no caller it could break — the shape
    ``_require_enrollment_creation`` asks for, applied to the path that always
    uses the authority.

    **An empty body is the normal request** and the endpoint is idempotent:
    called twice, the second call creates no Student, duplicates no guardian
    link and returns the same request. The two optional fields are the
    missing-data path only — a value that contradicts one already captured is
    refused rather than substituted, and omitting a field the request still
    needs is not an instruction to choose one.

    **Nothing is defaulted.** A request that still lacks its gender is refused
    with **400** naming the fields in ``missing_intake_data``; no ``MALE`` is
    assumed, no Student appears, and the request is left exactly as it was
    found. Any other status is **409** with the state's own name; missing or
    cross-tenant is **404** from the handler's own tenant-scoped read.

    One transaction: the adapter flushes and this route's ``SessionUnitOfWork``
    commits (ACT-22's boundary), so the Student, the guardian link, the
    ``student_id`` linkage and any supplied field land together or not at
    all."""
    _require_student_creation(authorization_service, current_user)
    handler = MaterializeAdmissionStudentHandler(
        _request_repo(db, tenant_id),
        SessionUnitOfWork(db),
        # ACT-01 — the Student BC's own surface. This router writes no
        # ``students`` row and holds no student repository for one.
        StudentBcIntakeAdapter(db),
    )
    return _to_request_response(
        _run_command(
            handler,
            MaterializeAdmissionStudentCommand(
                tenant_id=tenant_id,
                request_id=request_id,
                gender=(
                    DomainApplicantGender(data.gender.value)
                    if data is not None and data.gender is not None
                    else None
                ),
                guardian_relationship=(
                    DomainGuardianRelationship(data.guardian_relationship.value)
                    if data is not None
                    and data.guardian_relationship is not None
                    else None
                ),
                created_by=_current_user_id(current_user),
            ),
        )
    )

