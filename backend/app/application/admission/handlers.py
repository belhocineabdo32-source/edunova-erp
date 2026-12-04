from __future__ import annotations

from datetime import UTC, datetime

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
from app.application.admission.ports import EnrollmentIntakePort, StudentIntakePort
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
from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.admission.entities.admission_contact_attempt import (
    AdmissionContactAttempt,
)
from app.domains.admission.entities.admission_management_decision import (
    AdmissionManagementDecision,
)
from app.domains.admission.entities.admission_note import AdmissionNote
from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.entities.admission_request_status_history_entry import (
    AdmissionRequestStatusHistoryEntry,
)
from app.domains.admission.entities.placement_level_override import (
    PlacementLevelOverride,
)
from app.domains.admission.entities.placement_result import PlacementResult
from app.domains.admission.entities.placement_test import PlacementTest
from app.domains.admission.events.admission_management_decision_recorded import (
    AdmissionManagementDecisionRecorded,
)
from app.domains.admission.events.placement_level_overridden import (
    PlacementLevelOverridden,
)
from app.domains.admission.exceptions import (
    InvalidAdmissionConfigurationError,
    InvalidAdmissionStateError,
)
from app.domains.admission.identifiers import (
    AdmissionRequestId,
    PlacementResultId,
    PlacementTestId,
)
from app.domains.admission.repositories import (
    AdmissionContactAttemptRepository,
    AdmissionManagementDecisionRepository,
    AdmissionNoteRepository,
    AdmissionRequestRepository,
    AdmissionRequestStatusHistoryRepository,
    PlacementLevelOverrideRepository,
    PlacementResultRepository,
    PlacementTestRepository,
)
from app.domains.admission.value_objects.admission_management_decision_value import (
    AdmissionManagementDecisionValue,
)
from app.domains.admission.value_objects.admission_status import AdmissionStatus
from app.domains.admission.value_objects.applicant import Applicant
from app.domains.admission.value_objects.guardian_data import GuardianData
from app.domains.admission.value_objects.placement_test_status import (
    PlacementTestStatus,
)
from app.domains.shared.result import Failure, Result
from app.domains.student.identifiers import GuardianId
from app.domains.student.repositories.guardian_repository import (
    GuardianRepository,
)
from app.models.enrollment import Enrollment
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.subject_repository import SubjectRepository

# Legacy ORM repositories used READ-ONLY for the cross-BC reference probes
# (ADR-033 §5.4/§8 — frozen readers; single-writer discipline retained:
# admission writes only its own tables). Level↔program pairing parity is
# BCMP-003 precedent (level belongs to program — ADR-033 §9).


def _handle_domain_error(e: Exception) -> Failure:
    """Error mapping (ADR-033 §5.4 invariant 4, restated by §19.4).

    An illegal lifecycle transition — every edge absent from the exhaustive
    §19.4 matrix, including every edge out of a terminal state — is a
    **CONFLICT -> 409**: the request's present state is incompatible with the
    command, which is a state conflict rather than malformed input. Shape and
    bound violations stay VALIDATION -> 400."""
    if isinstance(e, InvalidAdmissionStateError):
        return Failure(code="CONFLICT", message=str(e))
    if isinstance(e, InvalidAdmissionConfigurationError):
        return Failure(code="VALIDATION", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


def _not_found(entity: str, entity_id: object) -> Failure:
    return Failure(code="NOT_FOUND", message=f"{entity} {entity_id} not found")


_GENDER_FIELD = "gender"
_GUARDIAN_RELATIONSHIP_FIELD = "guardian_relationship"


def _missing_intake_data(request: AdmissionRequest) -> tuple[str, ...]:
    """ACT-01 — what this request still owes before it can materialize a
    Student (OWNER DECISION 1 and 2, reported per OWNER DECISION 3).

    **Derived, never stored.** The answer is a function of the record, so it
    cannot go stale and there is no column to backfill; supplying the data
    empties the list because the record changed, not because a flag was
    cleared.

    Two entries, and the reason each is here is the same reason it cannot be
    defaulted: ``students.gender`` is NOT NULL with no ratified default, and
    ``student_guardians.relationship`` is NOT NULL with three labels and no
    ordering among them. Both are only ever reported — computing this list is
    the alternative to fabricating its contents.

    A request that references **no** guardian owes no relationship: the
    relationship describes the (student, guardian) pair (ADR-037 §18.5) and
    there is no pair.

    **The two entries fall away on different conditions, and deliberately so.**
    ``gender`` is owed only until a Student exists — it is needed to create one,
    and once ``students`` holds the answer there is nothing left to supply (this
    also covers the pre-ACT-01 request that named an existing student at
    creation and never needed a gender at all). ``guardian_relationship`` is
    owed for as long as a guardian is referenced without one, Student or no
    Student: OWNER DECISION 2 requires Admission to capture it *"when a Guardian
    is associated with the applicant"*, and the link it feeds is still unwritten
    until it is supplied. Emptying the list on ``student_id`` alone would hide
    exactly that gap, which is the one *"the UI/API must clearly identify"*."""
    missing: list[str] = []
    if request.student_id is None and request.applicant.gender is None:
        missing.append(_GENDER_FIELD)
    if request.guardian_id is not None and request.guardian_relationship is None:
        missing.append(_GUARDIAN_RELATIONSHIP_FIELD)
    return tuple(missing)


def _missing_intake_message(missing: tuple[str, ...]) -> str:
    """The refusal text OWNER DECISION 3 requires — it has to name the fields.

    *"The UI/API must clearly identify which required information is
    missing"*, and the house error map hands the caller ``Failure.message``
    and nothing else, so the field names live in this sentence as well as in
    ``AdmissionRequestDTO.missing_intake_data``. A generic "not allowed" would
    leave the operator guessing, and a guessing operator is how a fabricated
    default gets typed in by hand."""
    return (
        "This admission request cannot materialize a student yet: "
        + ", ".join(missing)
        + " must be supplied. Nothing is assumed on your behalf."
    )


def _request_dto(request: AdmissionRequest) -> AdmissionRequestDTO:
    return AdmissionRequestDTO(
        id=str(request.id),
        tenant_id=request.tenant_id,
        first_name=request.applicant.first_name,
        last_name=request.applicant.last_name,
        email=request.applicant.email,
        phone=request.applicant.phone,
        first_name_ar=request.applicant.first_name_ar,
        last_name_ar=request.applicant.last_name_ar,
        gender=request.applicant.gender,
        guardian_name=(
            request.guardian.guardian_name if request.guardian else None
        ),
        guardian_phone=(
            request.guardian.guardian_phone if request.guardian else None
        ),
        guardian_id=request.guardian_id,
        guardian_relationship=request.guardian_relationship,
        program_id=request.program_id,
        level_id=request.level_id,
        subject_id=request.subject_id,
        student_id=request.student_id,
        enrollment_id=request.enrollment_id,
        missing_intake_data=_missing_intake_data(request),
        status=request.status,
        next_follow_up_date=request.next_follow_up_date,
        created_at=request.created_at,
        updated_at=request.updated_at,
        version=request.version,
    )


def _note_dto(note: AdmissionNote) -> AdmissionNoteDTO:
    return AdmissionNoteDTO(
        id=str(note.id),
        tenant_id=note.tenant_id,
        admission_request_id=note.admission_request_id,
        content=note.content,
        created_by=note.created_by,
        created_at=note.created_at,
    )


def _history_dto(
    entry: AdmissionRequestStatusHistoryEntry,
) -> AdmissionStatusHistoryEntryDTO:
    return AdmissionStatusHistoryEntryDTO(
        id=str(entry.id),
        tenant_id=entry.tenant_id,
        admission_request_id=entry.admission_request_id,
        from_status=entry.from_status,
        to_status=entry.to_status,
        changed_by=entry.changed_by,
        changed_at=entry.changed_at,
        reason=entry.reason,
    )


def _attempt_dto(attempt: AdmissionContactAttempt) -> AdmissionContactAttemptDTO:
    """Zero-translation projection of one appended attempt (ADR-033 §19.5).

    Eight fields out, matching the eight BR-105/109 fields in — and no
    ``version``, because the row has none."""
    return AdmissionContactAttemptDTO(
        id=str(attempt.id),
        tenant_id=attempt.tenant_id,
        admission_request_id=attempt.admission_request_id,
        attempted_at=attempt.attempted_at,
        attempted_by=attempt.attempted_by,
        result=attempt.result,
        notes=attempt.notes,
        next_follow_up_date=attempt.next_follow_up_date,
    )


def _management_decision_dto(
    decision: AdmissionManagementDecision,
) -> AdmissionManagementDecisionDTO:
    """Zero-translation projection of one recorded decision (ADR-033 §19.5).

    Ten fields out, matching the ten authorized columns in — and no
    ``version``, because the row has none. Nothing is derived on the way out:
    ``pending_demand_count`` is passed through as the snapshot it was, never
    recomputed against today's pool and never turned into a label (§19.8 keeps
    demand aggregation with ACT-20)."""
    return AdmissionManagementDecisionDTO(
        id=str(decision.id),
        tenant_id=decision.tenant_id,
        admission_request_id=decision.admission_request_id,
        decision=decision.decision,
        decided_by=decision.decided_by,
        decided_at=decision.decided_at,
        rationale=decision.rationale,
        program_id=decision.program_id,
        level_id=decision.level_id,
        pending_demand_count=decision.pending_demand_count,
    )


def _placement_test_dto(test: PlacementTest) -> PlacementTestDTO:
    """Zero-translation projection of one placement test (ADR-033 §20.6).

    Ten fields out, matching the eleven authorized columns minus ``version`` —
    the ConcurrencyToken never crosses the API boundary (ADR-028 P4).

    Nothing is derived on the way out. ``requires_flag_at_scheduling`` is passed
    through as the recorded fact it is, never re-read from ``programs`` (§20.5
    rule 2), and no satisfaction flag is computed from ``status``: §20.7 gives
    the gate to ACT-25."""
    return PlacementTestDTO(
        id=str(test.id),
        tenant_id=test.tenant_id,
        admission_request_id=test.admission_request_id,
        program_id=test.program_id,
        requires_flag_at_scheduling=test.requires_flag_at_scheduling,
        status=test.status,
        scheduled_date=test.scheduled_date,
        created_by=test.created_by,
        created_at=test.created_at,
        updated_at=test.updated_at,
    )


def _placement_result_dto(result: PlacementResult) -> PlacementResultDTO:
    """Zero-translation projection of one placement result (ADR-033 §20.6).

    Nine fields out, matching the ten authorized columns minus ``version``.

    ``recommended_level_id`` is passed through exactly as recorded — not
    recomputed from ``raw_outcome`` (there is no mapping to recompute it with,
    §20.6) and not replaced by the level of any later override (an override is
    recorded *beside* the recommendation, never over it). ``raw_outcome`` is
    free text and is not parsed here or anywhere."""
    return PlacementResultDTO(
        id=str(result.id),
        tenant_id=result.tenant_id,
        placement_test_id=result.placement_test_id,
        recommended_level_id=result.recommended_level_id,
        raw_outcome=result.raw_outcome,
        recorded_by=result.recorded_by,
        recorded_at=result.recorded_at,
        created_at=result.created_at,
        updated_at=result.updated_at,
    )


def _placement_level_override_dto(
    override: PlacementLevelOverride,
) -> PlacementLevelOverrideDTO:
    """Zero-translation projection of one override (ADR-033 §20.6 item 4).

    Eight fields out, matching the eight authorized columns — and no
    ``version``, because the row has none.

    The recommendation is deliberately not carried alongside: a payload holding
    both levels would read as a diff to apply, and §20.6 rules the override a
    record standing beside the recommendation rather than a replacement of
    it."""
    return PlacementLevelOverrideDTO(
        id=str(override.id),
        tenant_id=override.tenant_id,
        placement_result_id=override.placement_result_id,
        overridden_to_level_id=override.overridden_to_level_id,
        decided_at=override.decided_at,
        reason=override.reason,
        decided_by=override.decided_by,
        created_at=override.created_at,
    )


def _append_status_history(
    history: AdmissionRequestStatusHistoryRepository,
    request: AdmissionRequest,
) -> None:
    """Drain the aggregate's pending transitions into
    ``admission_request_status_history`` (ADR-033 §19.5).

    Called by **every** transition handler before the commit, so that the
    history write and the status write land in the same unit of work: a
    committed status with no history row would break the OD-1 item 5
    invariant. The repository offers only ``add`` — there is no update and no
    delete path to reach from here."""
    for entry in request.pull_status_history():
        history.add(entry)


def _materialize_student(
    intake: StudentIntakePort,
    repository: AdmissionRequestRepository,
    request: AdmissionRequest,
    *,
    created_by: str | None = None,
) -> Failure | None:
    """ACT-01 — ensure this request has its Student, and its guardian link.

    **One implementation, two callers**, because the rules must not differ
    between them: ``Confirm`` reaches it in the normal flow (the canonical
    chain puts the Student at confirmation) and
    ``MaterializeAdmissionStudentHandler`` reaches it for a request that was
    confirmed before ACT-01 existed (OWNER DECISION 3). A second copy would be
    a second place for the idempotency rule to drift.

    **Two steps, each idempotent on its own**, which is what makes a retry
    safe rather than merely unlikely to be needed:

    1. **The Student.** Absent -> created through ``StudentIntakePort`` and
       recorded on the request. Already present -> nothing happens; the
       existing association is returned unchanged. So *"one Admission -> zero
       or one Student before materialization -> exactly one Student after"*
       holds however many times this runs.
    2. **The guardian link.** Created only when the request carries **both** a
       structured ``guardian_id`` and the relationship for it — the port's
       probe means a link that already exists is reported, not duplicated
       (``uq_student_guardian_pair``, ADR-037 §18.5).

    **Absent gender is a skip, not a failure, and that is deliberate.**
    OWNER DECISION 3 rules that a CONFIRMED request lacking intake data
    *"remains CONFIRMED"* and is completed later by an operator. So on the
    confirmation path this returns ``None`` and writes nothing: the request
    reaches CONFIRMED without a Student, a state ``AdmissionStatus`` already
    documents (*"management accepted; no enrollment exists yet"*), and
    ``missing_intake_data`` tells the operator what to supply. The
    materialization *endpoint* refuses instead — it was asked to produce a
    Student and cannot — which is where the precise missing-data error belongs.
    Neither path invents a value.

    **What it never does:** write to ``students`` or ``student_guardians``
    itself (E-1 — both go through the port), commit (the caller owns the
    transaction — ACT-22's boundary), or touch ``status``, history or events
    (materialization is not a transition, §19.4).

    Returns the Student BC's refusal unmodified, or ``None`` when there is
    nothing left to do."""
    if _GENDER_FIELD in _missing_intake_data(request):
        return None
    if request.student_id is None:
        gender = request.applicant.gender
        if gender is None:  # unreachable: the skip above is the only absence
            return None
        created = intake.materialize_for_admission(
            tenant_id=request.tenant_id,
            first_name=request.applicant.first_name,
            last_name=request.applicant.last_name,
            gender=gender.value,
            first_name_ar=request.applicant.first_name_ar,
            last_name_ar=request.applicant.last_name_ar,
            email=request.applicant.email,
            phone=request.applicant.phone,
            guardian_name=(
                request.guardian.guardian_name if request.guardian else None
            ),
            guardian_phone=(
                request.guardian.guardian_phone if request.guardian else None
            ),
        )
        failure = created.error_or_none()
        if failure is not None:
            return failure
        try:
            request.record_materialized_student(created.unwrap())
        except (
            InvalidAdmissionStateError,
            InvalidAdmissionConfigurationError,
        ) as e:
            return _handle_domain_error(e)
        # The ``student_id`` linkage, written in the caller's transaction
        # alongside everything else it is about to commit.
        repository.update(request)
    student_id = request.student_id
    if (
        student_id is None
        or request.guardian_id is None
        or request.guardian_relationship is None
    ):
        return None
    linked = intake.link_guardian(
        tenant_id=request.tenant_id,
        student_id=student_id,
        guardian_id=request.guardian_id,
        relationship=request.guardian_relationship.value,
        created_by=created_by,
    )
    return linked.error_or_none()


class _AdmissionReferenceValidator:
    """ADR-033 §5.4 invariants 1–4 (read-only, BCMP-004/005
    ``_ReferenceValidator`` precedent — parity 404):

    1. ``program_id`` references an existing same-tenant program -> 404
    2. ``level_id`` references an existing same-tenant level -> 404
       (plus level↔program pairing parity, ADR-033 §9 — BCMP-003
       precedent -> INVALID_STATE 422)
    3. ``subject_id`` (Registration UX-01 D1) references an existing
       same-tenant subject -> 404
    4. ``student_id`` (when present) references an existing same-tenant
       student -> 404
    5. ``guardian_id`` (when present) references an existing same-tenant
       guardian -> 404 (ACT-27, ADR-037 §18.6)

    Probe 5 is a **read** through the Students BC's own port. Admission is
    the consumer and never the owner: §18.6 forbids any admission route
    from writing, updating or deleting a ``guardians`` row, so this class
    holds a reader and there is no path from here to ``add`` or
    ``update``.
    """

    def __init__(
        self,
        programs: ProgramRepository,
        levels: LevelRepository,
        curricula: CurriculumRepository,
        students: StudentRepository,
        subjects: SubjectRepository,
        *,
        guardians: GuardianRepository | None = None,
    ) -> None:
        self._programs = programs
        self._levels = levels
        self._curricula = curricula
        self._students = students
        self._subjects = subjects
        # Keyword-only and defaulted, because every caller that predates
        # ACT-27 passes no guardian and must keep working unchanged. The
        # default does not weaken the probe: ``validate`` FAILS CLOSED when
        # a ``guardian_id`` arrives with no reader wired, so an unwired
        # validator can never let an unchecked reference through.
        self._guardians = guardians

    def validate(
        self,
        tenant_id: str,
        program_id: str,
        level_id: str,
        subject_id: str | None = None,
        student_id: str | None = None,
        guardian_id: str | None = None,
    ) -> Failure | None:
        program = self._programs.get_by_id(program_id)
        if program is None or program.school_id != tenant_id:
            return _not_found("Program", program_id)
        level = self._levels.get_by_id(level_id)
        if level is None or level.school_id != tenant_id:
            return _not_found("Level", level_id)
        # ADR-044 Phase 1 (Q2): Level → Curriculum → Program resolution.
        curriculum = self._curricula.get_by_id(level.curriculum_id)
        if curriculum is None or curriculum.school_id != tenant_id:
            return _not_found("Curriculum", level.curriculum_id)
        if curriculum.program_id != program_id:
            return Failure(
                code="INVALID_STATE",
                message="The level does not belong to the program",
            )
        if subject_id is not None:
            subject = self._subjects.get_by_id(subject_id)
            if subject is None or subject.school_id != tenant_id:
                return _not_found("Subject", subject_id)
        if student_id is not None:
            student = self._students.get_by_id(student_id)
            if student is None or student.school_id != tenant_id:
                return _not_found("Student", student_id)
        if guardian_id is not None:
            # ACT-27 (ADR-037 §18.6). Parity 404 in both directions: a
            # guardian that does not exist and one belonging to another
            # tenant are indistinguishable from here, so a reference can
            # never be used to probe a neighbouring school's records.
            if self._guardians is None:
                return _not_found("Guardian", guardian_id)
            guardian = self._guardians.get_by_id(GuardianId(guardian_id))
            if guardian is None or guardian.tenant_id != tenant_id:
                return _not_found("Guardian", guardian_id)
        return None


class CreateAdmissionRequestHandler(
    CommandHandler[
        CreateAdmissionRequestCommand, Result[AdmissionRequestDTO, Failure]
    ]
):
    def __init__(
        self,
        repository: AdmissionRequestRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        validator: _AdmissionReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

    def handle(
        self, command: CreateAdmissionRequestCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        failure = self._validator.validate(
            command.tenant_id,
            command.program_id,
            command.level_id,
            command.subject_id,
            command.student_id,
            command.guardian_id,
        )
        if failure is not None:
            return Result.failure(failure)  # validator returns plain Failure
        try:
            request = AdmissionRequest.create(
                tenant_id=command.tenant_id,
                applicant=Applicant(
                    first_name=command.first_name,
                    last_name=command.last_name,
                    email=command.email,
                    phone=command.phone,
                    first_name_ar=command.first_name_ar,
                    last_name_ar=command.last_name_ar,
                    gender=command.gender,
                ),
                guardian=(
                    GuardianData(
                        guardian_name=command.guardian_name,
                        guardian_phone=command.guardian_phone,
                    )
                    if command.guardian_name is not None
                    or command.guardian_phone is not None
                    else None
                ),
                guardian_id=command.guardian_id,
                guardian_relationship=command.guardian_relationship,
                program_id=command.program_id,
                level_id=command.level_id,
                subject_id=command.subject_id,
                student_id=command.student_id,
            )
        except (InvalidAdmissionConfigurationError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.add(request)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_dto(request))


class CancelAdmissionRequestHandler(
    CommandHandler[
        CancelAdmissionRequestCommand, Result[AdmissionRequestDTO, Failure]
    ]
):
    """``CancelAdmissionRequest`` -> CANCELLED (terminal).

    **Widened by ADR-033 §19.4** from NEW-only to every non-terminal state.
    Cancelling an already-terminal request is still refused — CONFLICT ->
    409 — because the matrix has no edge out of a terminal state."""

    def __init__(
        self,
        repository: AdmissionRequestRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        history: AdmissionRequestStatusHistoryRepository,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._history = history

    def handle(
        self, command: CancelAdmissionRequestCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(
            AdmissionRequestId(command.request_id)
        )
        if request is None or request.tenant_id != command.tenant_id:
            return Result.failure(_not_found("AdmissionRequest", command.request_id))
        try:
            request.cancel(cancelled_by=command.cancelled_by)
        except InvalidAdmissionStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(request)
        _append_status_history(self._history, request)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_dto(request))


class _TransitionHandler:
    """Shared plumbing for the four ADR-033 §19.4 transition commands that
    carry no cross-BC probe and no ratified event of their own
    (``QueueForFollowUp``, ``Confirm``, ``Defer``, ``Decline``).

    Every one of them does exactly the same four things: resolve the request
    same-tenant (404 parity), invoke the aggregate method — which enforces the
    exhaustive matrix and refuses an absent edge with CONFLICT -> 409 —
    append the history record, then commit and publish
    ``AdmissionRequestStatusChanged`` post-commit. Writing that once is what
    keeps "every transition records actor and timestamp" (ACT-17 acceptance
    criterion) true by construction instead of four times over.

    None of these transitions writes an enrollment row or creates a group
    (E-1, §19.4 ``Confirm`` guard)."""

    _method: str

    def __init__(
        self,
        repository: AdmissionRequestRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        history: AdmissionRequestStatusHistoryRepository,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._history = history

    def _precondition(
        self, command, request: AdmissionRequest
    ) -> Failure | None:
        """A guard that narrows *when* a transition is reachable (§20.7).

        A precondition is neither a state nor an edge: §19.4's matrix stays
        exhaustive, and a subclass that refuses here refuses a transition the
        matrix still contains. Guards run before the aggregate is touched, so a
        refusal writes nothing — no ``version`` bump, no history row, no event.

        Nothing to check by default."""
        return None

    def _post_transition(
        self, command, request: AdmissionRequest
    ) -> Failure | None:
        """Work that belongs *inside* the transition's transaction — ACT-01.

        Runs after the aggregate has moved and its history row has been staged,
        and **before the single commit**. That position is the entire point:
        whatever this does lands with the transition or not at all. A subclass
        that returns a ``Failure`` here rolls the transaction back, so the
        status change, the history row and this hook's writes vanish together —
        there is no committed CONFIRMED with a half-made Student beside it, and
        no Student whose confirmation was refused.

        Distinct from ``_precondition``, which decides *whether* to transition
        and therefore must run before anything is written. This decides what
        the transition *entails*.

        Nothing to do by default, so ``QueueForFollowUp``, ``Defer`` and
        ``Decline`` are untouched by ACT-01 — they gain no writes, no cross-BC
        call and no new failure mode."""
        return None

    def handle(self, command) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(
            AdmissionRequestId(command.request_id)
        )
        if request is None or request.tenant_id != command.tenant_id:
            return Result.failure(_not_found("AdmissionRequest", command.request_id))
        failure = self._precondition(command, request)
        if failure is not None:
            return Result.failure(failure)
        try:
            getattr(request, self._method)(
                changed_by=command.changed_by,
                reason=command.reason,
            )
        except (
            InvalidAdmissionStateError,
            InvalidAdmissionConfigurationError,
        ) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(request)
        _append_status_history(self._history, request)
        post_failure = self._post_transition(command, request)
        if post_failure is not None:
            # The transition is abandoned with it: see ``_post_transition``.
            self._uow.rollback()
            return Result.failure(post_failure)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_dto(request))


class QueueForFollowUpHandler(
    _TransitionHandler,
    CommandHandler[QueueForFollowUpCommand, Result[AdmissionRequestDTO, Failure]],
):
    """NEW/CONTACT_SCHEDULED/CONTACTED/DEFERRED -> WAITING (§19.4). Reception
    work — ``admission.create`` (§19.7)."""

    _method = "queue_for_follow_up"


def _placement_gate_message(tests: list[PlacementTest]) -> str:
    """The ACT-25 refusal text — it has to name the missing placement.

    §20.7 requires the failure carry "enough detail for the UI to name the
    missing placement rather than say 'not allowed'", and the house error map
    hands the caller ``Failure.message`` and nothing else, so the difference
    between the ways a requirement can be unmet lives in this sentence.

    Reading statuses is all it does. Nothing here reads ``raw_outcome``, counts
    toward a threshold or derives a level — §20.6 forbids all three, and a gate
    is the most tempting place to smuggle one in."""
    statuses = {test.status for test in tests}
    if not tests:
        return (
            "This program requires a placement test, and none has been "
            "recorded for this request. Schedule a placement test and record "
            "its result before confirming."
        )
    if PlacementTestStatus.SCHEDULED in statuses:
        return (
            "This program requires a placement test. One is scheduled for this "
            "request but its result has not been recorded, so confirmation is "
            "not available yet."
        )
    if statuses == {PlacementTestStatus.CANCELLED}:
        return (
            "This program requires a placement test. The placement test "
            "recorded for this request was cancelled, and a cancelled test "
            "does not satisfy the requirement."
        )
    return (
        "This program requires a placement test. The placement test for this "
        "request is complete but no result has been recorded for it, so "
        "confirmation is not available yet."
    )


class ConfirmAdmissionRequestHandler(
    _TransitionHandler,
    CommandHandler[
        ConfirmAdmissionRequestCommand, Result[AdmissionRequestDTO, Failure]
    ],
):
    """NEW/WAITING/CONTACTED -> CONFIRMED (§19.4). A management act —
    ``admission.decide`` (§19.7). Writes no enrollment and creates no
    group.

    **ACT-25 — the placement gate (ADR-033 §20.7).** BR-005 ("admission cannot
    be approved until placement has been completed when required") is a
    **precondition on this command**, not a new pipeline state and not a new
    edge. §19.4's matrix is exhaustive and stays untouched: this guard narrows
    *when* CONFIRMED is reachable and adds nothing to the matrix, which is what
    §20.7 exists to keep true and what A1 would otherwise have to be reopened
    for.

    §20.5's two halves meet here and nowhere else:

    * **The Program flag decides whether the gate fires** — read at the moment
      of confirmation (rule 2) through the Program-side reader, never by a
      direct read of the ``programs`` table (ACT-25 field 7). A program that
      turns the requirement on after an application arrived gates that
      application; one that turns it off releases it, with no back-dating and
      no retroactive invalidation.
    * **The Admission record decides whether the gate is satisfied** — a
      ``COMPLETED`` placement test **with a result**. ``SCHEDULED`` does not
      satisfy it and ``CANCELLED`` does not satisfy it (§20.7).
      ``requires_flag_at_scheduling`` is deliberately **not** consulted: it
      records what was true when that test was scheduled, which is history, not
      the question being asked now — rule 2 puts the live flag in charge.

    Where flag and record disagree, neither overrides the other (rule 4): a
    program that requires nothing gates nothing even if placement records
    exist, and a required program with no record is **never auto-satisfied**.
    This handler holds a Program reader and two placement *readers* — no
    ``add`` path to either placement table — so it cannot create a record to
    satisfy its own gate (field 14). It reads and writes **no enrollment**
    (E-1) and does not touch ``WAITING_PLACEMENT``, which §20.7 declines to
    wire.

    A refusal is ``INVALID_STATE`` -> **422** whose message names what is
    missing: "not allowed" is not an explanation a UI can pass on.

    **ACT-01 — the Student, materialized here (OWNER DECISION 1/3).** The
    canonical chain puts the Student at confirmation, so this is where it
    appears: after the transition, inside the same transaction, through
    ``StudentIntakePort``. The docstring line above still holds literally —
    this handler writes **no enrollment** and creates **no group** — and E-1
    holds too, because the ``students`` row is written by the Student BC's own
    application surface, not here.

    Two properties are worth stating because they are what keep every
    pre-ACT-01 confirmation certified:

    * **No gender, no Student, no failure.** A request that captured no gender
      confirms exactly as it always did and stays CONFIRMED without a Student
      (OWNER DECISION 3). Nothing is inferred and no default is chosen; the
      operator is told what is missing and completes it afterwards through
      ``MaterializeAdmissionStudentHandler``.
    * **No port, no change at all.** ``intake`` is optional, so the wiring that
      predates ACT-01 behaves as it did.

    A refusal from the Student BC rolls the confirmation back with it — the
    hook's contract — so a failed materialization never leaves a CONFIRMED
    request beside a half-made person."""

    _method = "confirm"

    def __init__(
        self,
        repository: AdmissionRequestRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        history: AdmissionRequestStatusHistoryRepository,
        programs: ProgramRepository,
        tests: PlacementTestRepository,
        results: PlacementResultRepository,
        intake: StudentIntakePort | None = None,
    ) -> None:
        super().__init__(repository, uow, event_publisher, history)
        self._programs = programs
        self._tests = tests
        self._results = results
        # Absent only in the pre-ACT-01 wiring, which materializes nothing.
        self._intake = intake

    def _post_transition(
        self,
        command: ConfirmAdmissionRequestCommand,
        request: AdmissionRequest,
    ) -> Failure | None:
        if self._intake is None:
            return None
        return _materialize_student(
            self._intake,
            self._repository,
            request,
            created_by=command.changed_by,
        )

    def _precondition(
        self,
        command: ConfirmAdmissionRequestCommand,
        request: AdmissionRequest,
    ) -> Failure | None:
        # §19.4 keeps the first word. Where the matrix has no CONFIRMED edge
        # out of this state, the gate abstains and the aggregate raises the
        # CONFLICT -> 409 it always did: a precondition may narrow a legal
        # edge, never re-answer legality, and this ordering is what makes
        # "the matrix is unchanged" observable rather than merely asserted.
        if not request.status.can_transition_to(AdmissionStatus.CONFIRMED):
            return None
        # The Program-side read (§20.5 rule 1), with the same same-tenant 404
        # parity every other admission cross-BC probe uses (ID-008A F4).
        program = self._programs.get_by_id(request.program_id)
        if program is None or program.school_id != command.tenant_id:
            return _not_found("Program", request.program_id)
        if not bool(program.requires_placement_test):
            return None

        tests = self._tests.list_by_request(command.tenant_id, str(request.id))
        for test in tests:
            if test.status is not PlacementTestStatus.COMPLETED:
                continue
            if (
                self._results.get_by_test(command.tenant_id, str(test.id))
                is not None
            ):
                return None
        return Failure(
            code="INVALID_STATE", message=_placement_gate_message(tests)
        )


class DeferAdmissionRequestHandler(
    _TransitionHandler,
    CommandHandler[
        DeferAdmissionRequestCommand, Result[AdmissionRequestDTO, Failure]
    ],
):
    """-> DEFERRED (§19.4) — NOT terminal; the applicant stays in history and
    may be requeued (OD-1 item 4). ``admission.decide`` (§19.7)."""

    _method = "defer"


class DeclineAdmissionRequestHandler(
    _TransitionHandler,
    CommandHandler[
        DeclineAdmissionRequestCommand, Result[AdmissionRequestDTO, Failure]
    ],
):
    """-> DECLINED (§19.4) — terminal, and the record stays in history. No
    reopen edge exists. ``admission.decide`` (§19.7)."""

    _method = "decline"


class _ContactAttemptHandler:
    """Shared plumbing for the two ADR-033 §19.4 commands that own a
    ``admission_contact_attempts`` row — ``ScheduleContact`` and
    ``RecordContact`` (ACT-18).

    They are not ``_TransitionHandler`` subclasses because they return the
    **attempt**, not the request: BR-105 ("every contact attempt is
    recorded") makes the appended row the thing the caller asked for, and
    ADR-033 §19.5 names the attempt — not the request column — the source of
    truth. Otherwise the shape is the transition shape: resolve the request
    same-tenant (404 parity), invoke the aggregate method, which builds the
    attempt and then walks the exhaustive matrix (an absent edge is CONFLICT
    -> 409), append the status-history record, append the attempt, commit, and
    publish ``AdmissionRequestStatusChanged`` together with
    ``AdmissionContactScheduled``/``AdmissionContactRecorded`` post-commit.

    Both writes land in ONE unit of work: a committed ``CONTACT_SCHEDULED``
    with no attempt row would break BR-105 exactly the way a committed status
    with no history row breaks OD-1 item 5.

    ``reason`` is deliberately not threaded through. The attempt carries
    ``result`` and ``notes``; copying either into the status-history reason
    would be the notes/attempts conflation ACT-18 field 14 forbids."""

    def __init__(
        self,
        repository: AdmissionRequestRepository,
        attempts: AdmissionContactAttemptRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        history: AdmissionRequestStatusHistoryRepository,
    ) -> None:
        self._repository = repository
        self._attempts = attempts
        self._uow = uow
        self._event_publisher = event_publisher
        self._history = history

    def _apply(self, request: AdmissionRequest, command) -> AdmissionContactAttempt:
        raise NotImplementedError

    def handle(self, command) -> Result[AdmissionContactAttemptDTO, Failure]:
        request = self._repository.get_by_id(
            AdmissionRequestId(command.request_id)
        )
        if request is None or request.tenant_id != command.tenant_id:
            return Result.failure(_not_found("AdmissionRequest", command.request_id))
        try:
            attempt = self._apply(request, command)
        except (
            InvalidAdmissionStateError,
            InvalidAdmissionConfigurationError,
        ) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(request)
        _append_status_history(self._history, request)
        self._attempts.add(attempt)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_attempt_dto(attempt))


class ScheduleContactHandler(
    _ContactAttemptHandler,
    CommandHandler[
        ScheduleContactCommand, Result[AdmissionContactAttemptDTO, Failure]
    ],
):
    """``ScheduleContact`` -> CONTACT_SCHEDULED (§19.4: "a scheduled date is
    required; creates the attempt record").

    Reception work — ``admission.create`` (§19.7). ``result`` is left NULL:
    the contact has not happened yet. Rescheduling is a **new** scheduled
    attempt (§19.6 released ``Reschedule`` as redundant), so nothing here
    updates a prior row."""

    def _apply(
        self, request: AdmissionRequest, command: ScheduleContactCommand
    ) -> AdmissionContactAttempt:
        return request.schedule_contact(
            next_follow_up_date=command.next_follow_up_date,
            notes=command.notes,
            changed_by=command.changed_by,
        )


class RecordContactHandler(
    _ContactAttemptHandler,
    CommandHandler[
        RecordContactCommand, Result[AdmissionContactAttemptDTO, Failure]
    ],
):
    """``RecordContact`` -> CONTACTED (§19.4: "records date, user, result,
    notes, next follow-up (BR-105/109); append-only").

    Reception work — ``admission.create`` (§19.7). BR-109 ("a person may be
    contacted multiple times") is served by the authorized cycle
    ``CONTACTED`` -> ``CONTACT_SCHEDULED`` -> ``CONTACTED`` (or via
    ``WAITING``), each pass appending its own row; §19.4 has no self-edge and
    the matrix is exhaustive, so a same-state repeat stays a 409."""

    def _apply(
        self, request: AdmissionRequest, command: RecordContactCommand
    ) -> AdmissionContactAttempt:
        return request.record_contact(
            result=command.result,
            notes=command.notes,
            next_follow_up_date=command.next_follow_up_date,
            changed_by=command.changed_by,
        )


class MaterializeAdmissionStudentHandler(
    CommandHandler[
        MaterializeAdmissionStudentCommand, Result[AdmissionRequestDTO, Failure]
    ]
):
    """ACT-01 — the Student for a request that was confirmed before ACT-01
    existed (OWNER DECISION 3).

    **Why this exists at all.** Confirmation materializes the Student in the
    normal flow, so in the normal flow this endpoint is never called. It exists
    for the requests already sitting at CONFIRMED with no gender on record:
    OWNER DECISION 3 rules that they *"remain CONFIRMED"*, are **not**
    backfilled, and are completed by *"operator supplies missing data ->
    Student materialization -> Enrollment"*. This is that middle step, and it
    is the only way a pre-ACT-01 request can acquire a Student — there is no
    bulk path, no inference and no default anywhere on it.

    **Not a transition** (§19.4's matrix is exhaustive and untouched): the
    request is CONFIRMED before and CONFIRMED after, no history row is written
    and no ratified event fires — the released catalog has no materialization
    event and this handler invents none, which is why it holds no event
    publisher. What changes is a reference and, when the operator supplied
    them, the two intake fields.

    **CONFIRMED only.** Materializing from any other state would put a person
    in ``students`` for a request that was never accepted — or was cancelled or
    declined — so every other state is refused with the state's own name in the
    message. An ENROLLED request is refused too and needs nothing: it could not
    have enrolled without a Student.

    **Idempotent.** Every rule lives in ``_materialize_student``, shared with
    the confirmation path so the two cannot drift. Called twice, the second
    call creates no Student, duplicates no guardian link, and answers with the
    same request.

    **One transaction.** ``StudentIntakePort``'s adapter flushes rather than
    commits (ACT-22's boundary), so the Student, the guardian link, the
    ``student_id`` linkage and any supplied intake field land together or not
    at all. A refusal from the Student BC rolls all of it back — including the
    supplied gender, which must not be recorded as accepted when the operation
    it was supplied for failed."""

    def __init__(
        self,
        repository: AdmissionRequestRepository,
        uow: UnitOfWork,
        intake: StudentIntakePort,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._intake = intake

    def handle(
        self, command: MaterializeAdmissionStudentCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(
            AdmissionRequestId(command.request_id)
        )
        if request is None or request.tenant_id != command.tenant_id:
            return Result.failure(_not_found("AdmissionRequest", command.request_id))
        if request.status is not AdmissionStatus.CONFIRMED:
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        "A student can only be materialized from a confirmed "
                        "admission request; this request is "
                        f"{request.status.value}"
                    ),
                )
            )
        try:
            request.supply_intake_data(
                gender=command.gender,
                guardian_relationship=command.guardian_relationship,
            )
        except (
            InvalidAdmissionStateError,
            InvalidAdmissionConfigurationError,
            ValueError,
        ) as e:
            return Result.failure(_handle_domain_error(e))
        missing = _missing_intake_data(request)
        if missing:
            # Named, not generic (OWNER DECISION 3). Nothing has been written:
            # the refusal leaves the request exactly as it was found, still
            # CONFIRMED, still without a Student, still not backfilled.
            return Result.failure(
                Failure(
                    code="VALIDATION", message=_missing_intake_message(missing)
                )
            )
        failure = _materialize_student(
            self._intake,
            self._repository,
            request,
            created_by=command.created_by,
        )
        if failure is not None:
            self._uow.rollback()
            return Result.failure(failure)
        # Also persists whatever the operator supplied above — one write, so
        # the record cannot claim data that produced no Student.
        self._repository.update(request)
        self._uow.commit()
        return Result.success(_request_dto(request))


class RequestEnrollmentHandler(
    CommandHandler[
        RequestEnrollmentCommand, Result[AdmissionRequestDTO, Failure]
    ]
):
    """Enrollment intake (ADR-033 §8 — "Enrollment confirmation ends
    Admission"; mission CROSS-BC CONTRACT):

    - the enrollment row is created through the Enrollment BC's OWN
      ratified application surface (never by Admission — no duplicated
      ownership, no writes into ``students``/``enrollments``)
    - the terminal transition is **CONFIRMED -> ENROLLED**, narrowed from
      NEW -> ENROLLED by ADR-033 §19.4: the owner's chain places
      confirmation before the enrollment request, so a request that has not
      been confirmed is refused with CONFLICT -> 409
    - it fires ONLY after the confirmation probes pass:
        1. request exists + same-tenant -> 404
        2. enrollment exists + same-tenant -> 404 (frozen reader,
           attendance-precedent)
        3. student linkage: the enrollment row's student is the source of
           truth; a captured ``student_id`` on the request (or in the
           command) must match the enrollment's student -> 422
        4. program/level parity: the enrollment's program/level must match
           the lead's anchors -> 422 (the published handoff record is
           faithful — no dead ENROLLED, R-3)

    **ACT-22 — the ordering, restored.** Two ways of obtaining the
    enrollment id, one way of verifying it:

    * ``enrollment_id`` omitted (the documented direction): the handler asks
      ``EnrollmentIntakePort`` to create it. Admission still writes nothing
      to enrollment persistence — it holds a port, not a repository, and the
      adapter behind it lives outside both contexts.
    * ``enrollment_id`` supplied (the pre-ACT-22 intake): unchanged.

    Whichever way the id arrived, probes 2-4 then run over it. A row this
    handler just asked for is verified exactly as strictly as one an operator
    created an hour ago, so "no dead ENROLLED" is a property of the handler
    rather than of the path taken through it.

    **The order of operations is the safety argument.** The §19.4 edge is
    checked *before* the port is called, so a request that cannot reach
    ENROLLED never causes an enrollment to be created; and the aggregate is
    mutated only *after* the port has succeeded, so a refused creation
    returns that refusal with the request untouched — still CONFIRMED, still
    without an ``enrollment_id``, its history unchanged and its version not
    bumped. The reverse hazard is closed by construction: after a successful
    creation the remaining probes hold by definition, because the row was
    created from this request's own anchors.

    **One transaction, one commit.** Ordering alone cannot close the window
    *between* the two writes, so the composition is atomic as well as
    ordered. The port's adapter runs the Enrollment BC's command against the
    caller's own ``Session`` through ``CallerCommittedUnitOfWork``, whose
    ``commit()`` flushes; the commit at the end of ``handle`` is the only one
    on this path, and it lands the enrollment row, the ENROLLED transition,
    the status-history row and the ``enrollment_id`` linkage together. Should
    anything after the creation refuse, ``_abandon`` rolls the transaction
    back, so the enrollment does not survive the refusal. There is no state
    in which the enrollment exists and the request that asked for it does not
    point at it (ADR-033 R-3), and no compensating action to run — the
    guarantee is the transaction's, not a retry's.
    """

    def __init__(
        self,
        repository: AdmissionRequestRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        enrollments: EnrollmentRepository,
        history: AdmissionRequestStatusHistoryRepository,
        intake: EnrollmentIntakePort | None = None,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._enrollments = enrollments
        self._history = history
        # Absent only where no creation can be asked for — the pre-ACT-22
        # shape, which supplies ``enrollment_id`` itself.
        self._intake = intake

    def handle(
        self, command: RequestEnrollmentCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(
            AdmissionRequestId(command.request_id)
        )
        if request is None or request.tenant_id != command.tenant_id:
            return Result.failure(_not_found("AdmissionRequest", command.request_id))
        resolved_id = self._resolve_enrollment_id(command, request)
        if isinstance(resolved_id, Failure):
            return Result.failure(resolved_id)
        # True exactly when this handler asked the port for the row above —
        # the only case in which a later refusal has a write to undo.
        created_here = command.enrollment_id is None
        enrollment = self._probe_enrollment(resolved_id, command.tenant_id)
        if isinstance(enrollment, Failure):
            return self._abandon(enrollment, created_here)
        student_id = self._resolve_student(command, request, enrollment)
        if isinstance(student_id, Failure):
            return self._abandon(student_id, created_here)
        try:
            request.request_enrollment(
                student_id=student_id,
                enrollment_id=resolved_id,
                enrolled_by=command.enrolled_by,
            )
        except InvalidAdmissionStateError as e:
            return self._abandon(_handle_domain_error(e), created_here)
        self._repository.update(request)
        _append_status_history(self._history, request)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_dto(request))

    def _abandon(
        self, failure: Failure, created_here: bool
    ) -> Result[AdmissionRequestDTO, Failure]:
        """Refuse after the port has already written — and undo the write.

        On the creating path the enrollment row exists in this transaction by
        the time the probes run. Returning the refusal alone would leave it
        there to be committed by whatever the request does next: an enrollment
        nobody asked for, linked to no admission request — the orphan mirror
        of the dead ``ENROLLED`` that ADR-033 R-3 forbids. Rolling back first
        makes the refusal mean what it says.

        The probes are not expected to fail here: the row was created from
        this request's own anchors, so tenant, student, program, level and
        subject all match by construction, and ``_probe_edge`` already
        established the transition is legal. This is the guarantee that the
        *composition* holds regardless — it does not depend on those proofs
        staying true.

        On the pre-ACT-22 path (``enrollment_id`` supplied) this handler has
        written nothing yet, so there is nothing to undo and the caller's
        transaction is left exactly as it was found — the certified failure
        behaviour of that path is unchanged.
        """
        if created_here:
            self._uow.rollback()
        return Result.failure(failure)

    def _probe_edge(self, request: AdmissionRequest) -> Failure | None:
        """ADR-033 §19.4 — the CONFIRMED -> ENROLLED edge, checked before
        anything is created.

        The aggregate guards this edge itself and would raise on the transition
        at the end of ``handle``; checking it here as well is what makes the
        creating path safe rather than merely correct. Without it, a NEW request
        would first cause an enrollment to be created and only then be refused,
        leaving a row nobody asked for.

        This runs *only* on the creating path. The pre-ACT-22 intake creates
        nothing, so it has no orphan to avoid, and pre-checking there would
        reorder its documented failure precedence: a NEW request naming a
        missing enrollment answers 404 on the reference before 409 on the edge.
        The failure is built from the aggregate's own exception with the
        aggregate's own message, so a refusal here is indistinguishable from
        the one the transition itself would have produced."""
        if request.status.can_transition_to(AdmissionStatus.ENROLLED):
            return None
        return _handle_domain_error(
            InvalidAdmissionStateError(
                f"Cannot transition from {request.status.value} to "
                f"{AdmissionStatus.ENROLLED.value}"
            )
        )

    def _resolve_enrollment_id(
        self, command: RequestEnrollmentCommand, request: AdmissionRequest
    ) -> str | Failure:
        """ACT-22 — request the enrollment, or accept the one supplied.

        A supplied ``enrollment_id`` is the pre-ACT-22 intake and is returned
        as given. Otherwise the edge is checked (nothing is created on a
        transition that will be refused) and the Enrollment BC is asked to
        create the row from this request's own anchors: its program, its level,
        its subject and its student. Admission asserts nothing else about the
        enrollment — no group (E-5), no status, no contract (F-10)."""
        if command.enrollment_id is not None:
            if command.subject_id is not None:
                return Failure(
                    code="VALIDATION",
                    message=(
                        "A subject cannot be supplied when confirming an "
                        "existing enrollment — the enrollment already has one"
                    ),
                )
            return command.enrollment_id
        if self._intake is None:
            return Failure(
                code="VALIDATION",
                message=(
                    "An enrollment_id is required: this intake cannot request "
                    "an enrollment"
                ),
            )
        edge_failure = self._probe_edge(request)
        if edge_failure is not None:
            return edge_failure
        student_id = self._resolve_intake_input(
            command.student_id, request.student_id, "student"
        )
        if isinstance(student_id, Failure):
            return student_id
        subject_id = self._resolve_intake_input(
            command.subject_id, request.subject_id, "subject"
        )
        if isinstance(subject_id, Failure):
            return subject_id
        created = self._intake.create_for_admission(
            tenant_id=command.tenant_id,
            student_id=student_id,
            subject_id=subject_id,
            program_id=request.program_id,
            level_id=request.level_id,
        )
        failure = created.error_or_none()
        if failure is not None:
            return failure
        return created.unwrap()

    @staticmethod
    def _resolve_intake_input(
        supplied: str | None, captured: str | None, kind: str
    ) -> str | Failure:
        """One rule for both inputs the request may or may not carry.

        The captured value wins when both are present and they agree; a
        disagreement is refused rather than resolved, which is the
        Registration UX-01 D1 rule ("no silent substitution") applied to the
        request path — an ``INVALID_STATE`` 422, the same code the parity
        checks use. Neither present is a ``VALIDATION`` 400 and not a guess:
        Admission does not invent a student (E-1) and does not choose a
        subject."""
        if supplied is not None and captured is not None and supplied != captured:
            return Failure(
                code="INVALID_STATE",
                message=(
                    f"The requested {kind} does not match the one this "
                    "admission request captured"
                ),
            )
        resolved = captured or supplied
        if resolved is None:
            return Failure(
                code="VALIDATION",
                message=(
                    f"A {kind} is required to request an enrollment: this "
                    f"admission request captured no {kind}"
                ),
            )
        return resolved

    def _probe_enrollment(
        self, enrollment_id: str, tenant_id: str
    ) -> Enrollment | Failure:
        """ADR-033 §8 — same-tenant probe on ``enrollment_id`` (frozen
        reader; 404 parity for missing/foreign). Applied to a row this
        handler just requested as well as to one it was handed."""
        enrollment = self._enrollments.get_by_id(enrollment_id)
        if enrollment is None or enrollment.school_id != tenant_id:
            return _not_found("Enrollment", enrollment_id)
        return enrollment

    def _resolve_student(
        self,
        command: RequestEnrollmentCommand,
        request: AdmissionRequest,
        enrollment: Enrollment,
    ) -> str | Failure:
        """Student linkage (ADR-033 §8/§5.2 — capture-only): the
        enrollment row's student is the source of truth; a captured or
        command-provided ``student_id`` must match it (422 mismatch)."""
        captured = command.student_id or request.student_id
        if captured is not None and captured != enrollment.student_id:
            return Failure(
                code="INVALID_STATE",
                message=(
                    "The enrollment does not belong to this admission "
                    "request's student"
                ),
            )
        if request.program_id != enrollment.program_id:
            return Failure(
                code="INVALID_STATE",
                message="The enrollment is for a different program",
            )
        if request.level_id != enrollment.level_id:
            return Failure(
                code="INVALID_STATE",
                message="The enrollment is for a different level",
            )
        # Registration UX-01 D1 consistency: when the admission request
        # carries a Subject, the confirmed enrollment must use the SAME
        # subject (no silent substitution). Historical requests (NULL
        # subject_id) are unaffected.
        if request.subject_id is not None and request.subject_id != enrollment.subject_id:
            return Failure(
                code="INVALID_STATE",
                message="The enrollment is for a different subject",
            )
        return enrollment.student_id


class AddAdmissionNoteHandler(
    CommandHandler[AddAdmissionNoteCommand, Result[AdmissionNoteDTO, Failure]]
):
    def __init__(
        self,
        repository: AdmissionRequestRepository,
        notes: AdmissionNoteRepository,
        uow: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._notes = notes
        self._uow = uow

    def handle(
        self, command: AddAdmissionNoteCommand
    ) -> Result[AdmissionNoteDTO, Failure]:
        request = self._repository.get_by_id(
            AdmissionRequestId(command.request_id)
        )
        if request is None or request.tenant_id != command.tenant_id:
            return Result.failure(_not_found("AdmissionRequest", command.request_id))
        try:
            note = request.add_note(
                content=command.content,
                created_at=datetime.now(UTC),
                created_by=command.created_by,
            )
        except (InvalidAdmissionConfigurationError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._notes.add(note)
        self._uow.commit()
        return Result.success(_note_dto(note))


class GetAdmissionRequestByIdHandler(
    QueryHandler[
        GetAdmissionRequestByIdQuery, Result[AdmissionRequestDTO, Failure]
    ]
):
    def __init__(self, repository: AdmissionRequestRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetAdmissionRequestByIdQuery
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(
            AdmissionRequestId(query.request_id)
        )
        if request is None or request.tenant_id != query.tenant_id:
            return Result.failure(_not_found("AdmissionRequest", query.request_id))
        return Result.success(_request_dto(request))


class ListAdmissionNotesHandler(
    QueryHandler[ListAdmissionNotesQuery, Result[list[AdmissionNoteDTO], Failure]]
):
    """ACT-06 - read half of the shipped notes capability. The request
    must exist same-tenant (404 parity with every other route); notes
    come back created_at asc (repository contract)."""

    def __init__(
        self,
        repository: AdmissionRequestRepository,
        notes: AdmissionNoteRepository,
    ) -> None:
        self._repository = repository
        self._notes = notes

    def handle(
        self, query: ListAdmissionNotesQuery
    ) -> Result[list[AdmissionNoteDTO], Failure]:
        request = self._repository.get_by_id(
            AdmissionRequestId(query.request_id)
        )
        if request is None or request.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("AdmissionRequest", query.request_id)
            )
        notes = self._notes.list_by_request(query.tenant_id, query.request_id)
        return Result.success([_note_dto(n) for n in notes])


class ListAdmissionStatusHistoryHandler(
    QueryHandler[
        ListAdmissionStatusHistoryQuery,
        Result[list[AdmissionStatusHistoryEntryDTO], Failure],
    ]
):
    """ACT-17 — the read surface for ``admission_request_status_history``
    (ADR-033 §19.5).

    The log is append-only, so this is its **only** surface: there is no
    edit and no delete handler to write, and none may be added (OD-1 item 5
    — waiting and deferred applicants remain in history, and history is
    never silently deleted). The request must exist same-tenant (404 parity
    with every other route); records come back ``changed_at`` asc."""

    def __init__(
        self,
        repository: AdmissionRequestRepository,
        history: AdmissionRequestStatusHistoryRepository,
    ) -> None:
        self._repository = repository
        self._history = history

    def handle(
        self, query: ListAdmissionStatusHistoryQuery
    ) -> Result[list[AdmissionStatusHistoryEntryDTO], Failure]:
        request = self._repository.get_by_id(
            AdmissionRequestId(query.request_id)
        )
        if request is None or request.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("AdmissionRequest", query.request_id)
            )
        entries = self._history.list_by_request(
            query.tenant_id, query.request_id
        )
        return Result.success([_history_dto(e) for e in entries])


class ListAdmissionContactAttemptsHandler(
    QueryHandler[
        ListAdmissionContactAttemptsQuery,
        Result[list[AdmissionContactAttemptDTO], Failure],
    ]
):
    """ACT-18 — the read surface for ``admission_contact_attempts``
    (ADR-033 §19.5).

    The table is append-only, so this is its **only** surface: there is no
    edit and no delete handler to write, and none may be added — an attempt
    is never silently deleted (OD-1 item 5), and a corrected follow-up date is
    a *new* attempt rather than an edit of an old one (§19.5: the history is
    append-only). The request must exist same-tenant (404 parity with every
    other route); attempts come back ``attempted_at`` asc, ``id`` asc.

    Read permission is ``admission.view`` (§19.7)."""

    def __init__(
        self,
        repository: AdmissionRequestRepository,
        attempts: AdmissionContactAttemptRepository,
    ) -> None:
        self._repository = repository
        self._attempts = attempts

    def handle(
        self, query: ListAdmissionContactAttemptsQuery
    ) -> Result[list[AdmissionContactAttemptDTO], Failure]:
        request = self._repository.get_by_id(
            AdmissionRequestId(query.request_id)
        )
        if request is None or request.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("AdmissionRequest", query.request_id)
            )
        attempts = self._attempts.list_by_request(
            query.tenant_id, query.request_id
        )
        return Result.success([_attempt_dto(a) for a in attempts])


class RecordManagementDecisionHandler(
    CommandHandler[
        RecordManagementDecisionCommand,
        Result[AdmissionManagementDecisionDTO, Failure],
    ]
):
    """ACT-21 — record one management decision (ADR-033 §19.5).

    **This handler executes nothing.** §19.5 and §19.9 both state that
    recording a decision executes nothing, and the shape below is what that
    ruling looks like in code:

    * no ``self._repository.update(request)`` — the request aggregate is read
      for the ownership probe and the demand context, then left alone. §19.3
      gives the management decision no lifecycle state, so there is no
      transition, no ``version`` bump and no ``admission_request_status_history``
      row;
    * no group is created, no group repository is injected and none may be —
      a decision to open a group does not open one (plan ACT-21 field 14), and
      wiring that would collapse the recommend/decide separation (field 15);
    * no enrollment is written, which E-1 forbids Admission outright.

    The demand context is resolved **server-side**: ``program_id`` and
    ``level_id`` come from the request, and ``pending_demand_count`` from a
    COUNT over the pre-decision pool for that pair. Those are "the decision's
    own inputs" (plan ACT-21 field 13) rather than a foreign key into the
    recommendation table §19.8 refuses. The client cannot supply them, so the
    snapshot is a fact rather than a claim.

    ``AdmissionManagementDecisionRecorded`` is published post-commit and
    constructed **here**, not drained from the aggregate: the aggregate is
    untouched, so it has no event to pull. Like every other admission event it
    has no in-tree consumer (§19.4) — which is the second place "executes
    nothing" holds.

    Gated by ``admission.decide`` at the route (§19.7)."""

    def __init__(
        self,
        repository: AdmissionRequestRepository,
        decisions: AdmissionManagementDecisionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._decisions = decisions
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: RecordManagementDecisionCommand
    ) -> Result[AdmissionManagementDecisionDTO, Failure]:
        request = self._repository.get_by_id(
            AdmissionRequestId(command.request_id)
        )
        if request is None or request.tenant_id != command.tenant_id:
            return Result.failure(_not_found("AdmissionRequest", command.request_id))

        # The six-value vocabulary, re-asserted behind the schema boundary so
        # a direct application-layer caller cannot widen it (§19.6).
        try:
            decision_value = AdmissionManagementDecisionValue(command.decision)
        except ValueError:
            authorized = ", ".join(
                v.value for v in AdmissionManagementDecisionValue
            )
            return Result.failure(
                Failure(
                    code="VALIDATION",
                    message=(
                        f"decision must be one of: {authorized} "
                        f"(got {command.decision!r})"
                    ),
                )
            )

        # The demand context (§19.5), read from the request and the pool it
        # sits in. A count and nothing more: no threshold is applied and no
        # label is derived, so ACT-20 stays unimplemented and unblocked.
        pending = self._repository.count_pending_demand(
            command.tenant_id, request.program_id, request.level_id
        )

        try:
            decision = AdmissionManagementDecision.record(
                tenant_id=command.tenant_id,
                admission_request_id=str(request.id),
                decision=decision_value,
                program_id=request.program_id,
                level_id=request.level_id,
                pending_demand_count=pending,
                rationale=command.rationale,
                decided_by=command.decided_by,
            )
        except (
            InvalidAdmissionStateError,
            InvalidAdmissionConfigurationError,
        ) as e:
            return Result.failure(_handle_domain_error(e))

        self._decisions.add(decision)
        self._uow.commit()
        self._event_publisher.publish_many(
            [
                AdmissionManagementDecisionRecorded(
                    aggregate_id=str(request.id),
                    aggregate_type="AdmissionRequest",
                    admission_id=str(request.id),
                    tenant_id=command.tenant_id,
                    management_decision_id=str(decision.id),
                    decision=decision.decision.value,
                    decided_at=decision.decided_at,
                    decided_by=decision.decided_by,
                )
            ]
        )
        return Result.success(_management_decision_dto(decision))


class ListAdmissionManagementDecisionsHandler(
    QueryHandler[
        ListAdmissionManagementDecisionsQuery,
        Result[list[AdmissionManagementDecisionDTO], Failure],
    ]
):
    """ACT-21 — the read surface for ``admission_management_decisions``
    (ADR-033 §19.5).

    The table is append-only, so this is its **only** read surface: there is no
    edit and no delete handler to write, and none may be added — plan ACT-21
    field 12 requires history is preserved, and OD-1 item 5 forbids silent
    deletion. A superseded decision therefore stays visible beside the one that
    replaced it, oldest first.

    Scoped to one request. Aggregating decisions across a demand group is the
    shape of the recommendation table §19.8 refuses, so it is not offered here.

    The request must exist same-tenant (404 parity with every other route).
    Read permission is ``admission.view``, not ``admission.decide``: reading
    what was decided is a read (§19.7)."""

    def __init__(
        self,
        repository: AdmissionRequestRepository,
        decisions: AdmissionManagementDecisionRepository,
    ) -> None:
        self._repository = repository
        self._decisions = decisions

    def handle(
        self, query: ListAdmissionManagementDecisionsQuery
    ) -> Result[list[AdmissionManagementDecisionDTO], Failure]:
        request = self._repository.get_by_id(
            AdmissionRequestId(query.request_id)
        )
        if request is None or request.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("AdmissionRequest", query.request_id)
            )
        decisions = self._decisions.list_by_request(
            query.tenant_id, query.request_id
        )
        return Result.success([_management_decision_dto(d) for d in decisions])


class ListAdmissionRequestsHandler(
    QueryHandler[
        ListAdmissionRequestsQuery, Result[list[AdmissionRequestDTO], Failure]
    ]
):
    def __init__(self, repository: AdmissionRequestRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListAdmissionRequestsQuery
    ) -> Result[list[AdmissionRequestDTO], Failure]:
        requests = self._repository.list_by_tenant(query.tenant_id)
        # ACT-29 — one student's requests when the caller named one. Equality on
        # the existing identity link (§19.5); a request that materialized no
        # student carries None and is therefore never a match.
        if query.student_id is not None:
            requests = [r for r in requests if r.student_id == query.student_id]
        return Result.success([_request_dto(r) for r in requests])


class ListAdmissionFollowUpsHandler(
    QueryHandler[
        ListAdmissionFollowUpsQuery, Result[list[AdmissionRequestDTO], Failure]
    ]
):
    """ACT-19 — the reception follow-up queue (ADR-033 §19.5).

    "Call these parents today" answered by a real query: one indexed equality
    on ``admission_requests.next_follow_up_date``, the stored projection of
    the latest contact attempt. The cockpit no longer fetches every request
    and filters client-side, which is the defect ACT-09/ACT-10 exist to
    remove.

    No state is invented on the way out. There is no overdue bucket, no
    escalation flag and no reminder — §19.6 keeps all of that vocabulary
    forbidden, and §29 OD-1 leaves the 90-day expiration NOT_DECIDED, so
    nothing here auto-defers. A request whose follow-up date is NULL simply
    does not appear.

    Read permission is ``admission.view`` (§19.7 — reads create no code)."""

    def __init__(self, repository: AdmissionRequestRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListAdmissionFollowUpsQuery
    ) -> Result[list[AdmissionRequestDTO], Failure]:
        requests = self._repository.list_by_follow_up_date(
            query.tenant_id, query.due_on
        )
        return Result.success([_request_dto(r) for r in requests])


class SchedulePlacementTestHandler(
    CommandHandler[SchedulePlacementTestCommand, Result[PlacementTestDTO, Failure]]
):
    """ACT-24 — schedule one placement test (ADR-033 §20.6, Amendment A2).

    **Two facts are resolved server-side, and neither is a client input.**
    ``program_id`` is read off the request; ``requires_flag_at_scheduling`` is
    read from the Program through the Program-side repository — the frozen
    cross-BC reader every other admission probe uses — and never by a direct
    read of the ``programs`` table (§20.5 rule 1). The value is then **stored**
    on the row: precedence rule 2 requires the flag actually used be recorded
    rather than re-derived, so a program that flips the flag tomorrow cannot
    retro-explain a test scheduled today.

    **Scheduling is not gating.** A test may be scheduled whether the flag is
    true or false, and the honest value is recorded either way: §20.5 rule 4 —
    "a placement record on a Program that does not require one is valid data and
    gates nothing". This handler therefore refuses nothing on the strength of
    the flag, and §20.7 leaves the confirmation guard to ACT-25.

    **Nothing else happens.** The request aggregate is read for the ownership
    probe and the program anchor, then left alone: no transition, no ``version``
    bump, no status-history row — §20.7 rules that placement is a precondition
    of a transition, not a state, so there is no edge to walk here. No
    enrollment is written or read, which E-1 forbids Admission outright, and no
    group is touched.

    ``PlacementTestScheduled`` is published post-commit from the aggregate's
    pending events. It has no in-tree consumer (§19.4 discipline, §20.8), so
    scheduling starts no workflow and notifies nobody (§20.10 item 6).

    Gated by ``admission.create`` at the route (§20.9 — zero new codes)."""

    def __init__(
        self,
        repository: AdmissionRequestRepository,
        tests: PlacementTestRepository,
        programs: ProgramRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._tests = tests
        self._programs = programs
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: SchedulePlacementTestCommand
    ) -> Result[PlacementTestDTO, Failure]:
        request = self._repository.get_by_id(
            AdmissionRequestId(command.request_id)
        )
        if request is None or request.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("AdmissionRequest", command.request_id)
            )

        # The Program-side read (§20.5 rule 1) — same frozen reader and same
        # same-tenant 404 parity as ``_AdmissionReferenceValidator``.
        program = self._programs.get_by_id(request.program_id)
        if program is None or program.school_id != command.tenant_id:
            return Result.failure(_not_found("Program", request.program_id))

        try:
            test = PlacementTest.schedule(
                tenant_id=command.tenant_id,
                admission_request_id=str(request.id),
                program_id=request.program_id,
                # Recorded, never re-derived (§20.5 rule 2).
                requires_flag_at_scheduling=bool(
                    program.requires_placement_test
                ),
                scheduled_date=command.scheduled_date,
                created_by=command.created_by,
            )
        except (
            InvalidAdmissionStateError,
            InvalidAdmissionConfigurationError,
        ) as e:
            return Result.failure(_handle_domain_error(e))

        self._tests.add(test)
        self._uow.commit()
        self._event_publisher.publish_many(test.pull_events())
        return Result.success(_placement_test_dto(test))


class RecordPlacementResultHandler(
    CommandHandler[
        RecordPlacementResultCommand, Result[PlacementResultDTO, Failure]
    ]
):
    """ACT-24 — record the outcome of one placement test (ADR-033 §20.6).

    **The recommended level is entered, never computed.** §20.6 answers the
    question this act was blocked on: "``recommended_level_id`` is chosen by
    whoever records the result, ``raw_outcome`` is free text beside it, and **no
    derivation logic may be written** — not a band table, not a threshold
    constant, not a mapping function, not a default". So the level arrives on the
    command and is written through unchanged; ``raw_outcome`` is never parsed,
    compared or bucketed, and there is no branch anywhere in this handler that
    reads it.

    **Recording a result mutates no enrollment** (ACT-24 field 12). The
    structural guarantee is the dependency list: this handler holds a placement
    test repository, a placement result repository and the frozen level reader.
    It holds **no** enrollment repository, no enrollment port and no group
    repository, and none may be injected — E-1 forbids Admission to write
    enrollment persistence, and OD-2 makes the recommendation advisory. Applying
    it is a separate, deliberate human act elsewhere.

    Two writes in one unit of work: the result row is appended and the test is
    completed. They commit together because a result whose test stayed SCHEDULED
    would leave ACT-25's gate reading a state that contradicts the record.

    At most one result per test, enforced three deep: this handler's explicit
    probe (a clear 409 message), the aggregate's SCHEDULED guard behind it
    (INVALID_STATE -> 409), and ``uq_placement_result_per_test`` underneath both.
    §20.10 item 1 leaves retake semantics undecided, so nothing here supersedes
    an existing result.

    Gated by ``admission.create`` at the route (§20.9)."""

    def __init__(
        self,
        tests: PlacementTestRepository,
        results: PlacementResultRepository,
        levels: LevelRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._tests = tests
        self._results = results
        self._levels = levels
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: RecordPlacementResultCommand
    ) -> Result[PlacementResultDTO, Failure]:
        test = self._tests.get_by_id(PlacementTestId(command.placement_test_id))
        if test is None or test.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("PlacementTest", command.placement_test_id)
            )

        # Level existence + same-tenant ownership, the established probe (404
        # parity). Deliberately NOT checked: whether the recommended level
        # belongs to the applicant's program. §20.6 authorizes no such
        # constraint, and a placement test that may only ever recommend inside
        # the requested program is a placement rule no source states.
        level = self._levels.get_by_id(command.recommended_level_id)
        if level is None or level.school_id != command.tenant_id:
            return Result.failure(
                _not_found("Level", command.recommended_level_id)
            )

        existing = self._results.get_by_test(
            command.tenant_id, str(test.id)
        )
        if existing is not None:
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        "A result is already recorded for this placement test"
                    ),
                )
            )

        try:
            result = PlacementResult.record(
                tenant_id=command.tenant_id,
                placement_test_id=str(test.id),
                recommended_level_id=command.recommended_level_id,
                raw_outcome=command.raw_outcome,
                recorded_by=command.recorded_by,
            )
            test.complete()
        except (
            InvalidAdmissionStateError,
            InvalidAdmissionConfigurationError,
        ) as e:
            return Result.failure(_handle_domain_error(e))

        self._results.add(result)
        self._tests.update(test)
        self._uow.commit()
        self._event_publisher.publish_many(test.pull_events())
        return Result.success(_placement_result_dto(result))


class OverridePlacementLevelHandler(
    CommandHandler[
        OverridePlacementLevelCommand, Result[PlacementLevelOverrideDTO, Failure]
    ]
):
    """ACT-24 — record one management override of a recommended level
    (ADR-033 §20.6 item 4).

    **The override is recorded beside the recommendation, never over it.** §20.6:
    "An override never rewrites ``recommended_level_id``; it is recorded *beside*
    it, which is what OD-2's 'management may override' and ACT-24's acceptance
    criterion both require."

    That holds structurally, not by care: the result repository injected here
    exposes ``add`` and reads and **no ``update``**, so there is no method on any
    object this handler owns that could write ``recommended_level_id``. The
    result is loaded only to prove it exists same-tenant. ACT-24 field 15 names
    the alternative — rewriting the recommendation, or opening an UPDATE/DELETE
    path on the override table — as the thing that destroys the audit trail OD-2
    presumes.

    **Nothing executes.** No enrollment repository, no enrollment port and no
    group repository is injected, so the override enrolls nobody, creates no
    group and moves no existing enrollment (field 14, E-1). The level management
    chose is a record, and acting on it stays a separate deliberate act.

    ``PlacementLevelOverridden`` is published post-commit with no in-tree
    consumer, and it deliberately does not carry the recommended level — a
    payload holding both would invite a subscriber to treat the pair as a diff
    to apply.

    A management act, gated by ``admission.decide`` at the route (§20.9 —
    already authorized by A1 §19.7 and seeded in ACT-21; zero new codes)."""

    def __init__(
        self,
        results: PlacementResultRepository,
        overrides: PlacementLevelOverrideRepository,
        levels: LevelRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._results = results
        self._overrides = overrides
        self._levels = levels
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: OverridePlacementLevelCommand
    ) -> Result[PlacementLevelOverrideDTO, Failure]:
        result = self._results.get_by_id(
            PlacementResultId(command.placement_result_id)
        )
        if result is None or result.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("PlacementResult", command.placement_result_id)
            )

        level = self._levels.get_by_id(command.overridden_to_level_id)
        if level is None or level.school_id != command.tenant_id:
            return Result.failure(
                _not_found("Level", command.overridden_to_level_id)
            )

        try:
            override = PlacementLevelOverride.record(
                tenant_id=command.tenant_id,
                placement_result_id=str(result.id),
                overridden_to_level_id=command.overridden_to_level_id,
                reason=command.reason,
                decided_by=command.decided_by,
            )
        except (
            InvalidAdmissionStateError,
            InvalidAdmissionConfigurationError,
        ) as e:
            return Result.failure(_handle_domain_error(e))

        # One write: the append. The result row is NOT updated — there is no
        # ``update`` to call on ``self._results`` (§20.6).
        self._overrides.add(override)
        self._uow.commit()
        self._event_publisher.publish_many(
            [
                PlacementLevelOverridden(
                    aggregate_id=str(result.id),
                    aggregate_type="PlacementResult",
                    placement_level_override_id=str(override.id),
                    tenant_id=command.tenant_id,
                    placement_result_id=str(result.id),
                    overridden_to_level_id=override.overridden_to_level_id,
                    decided_at=override.decided_at,
                    decided_by=override.decided_by,
                )
            ]
        )
        return Result.success(_placement_level_override_dto(override))


class ListPlacementTestsHandler(
    QueryHandler[ListPlacementTestsQuery, Result[list[PlacementTestDTO], Failure]]
):
    """ACT-24 — the placement tests of one request (ADR-033 §20.6).

    Oldest first, unreduced: no "current" test is chosen and no satisfaction
    flag is computed. Choosing among several tests is a retake rule (§20.10
    item 1, undecided) and answering "is placement satisfied" is ACT-25's gate
    (§20.7) — this query does neither.

    The request must exist same-tenant (404 parity with every other route).
    Read permission is ``admission.view`` (§20.9)."""

    def __init__(
        self,
        repository: AdmissionRequestRepository,
        tests: PlacementTestRepository,
    ) -> None:
        self._repository = repository
        self._tests = tests

    def handle(
        self, query: ListPlacementTestsQuery
    ) -> Result[list[PlacementTestDTO], Failure]:
        request = self._repository.get_by_id(AdmissionRequestId(query.request_id))
        if request is None or request.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("AdmissionRequest", query.request_id)
            )
        tests = self._tests.list_by_request(query.tenant_id, query.request_id)
        return Result.success([_placement_test_dto(t) for t in tests])


class GetPlacementResultHandler(
    QueryHandler[GetPlacementResultQuery, Result[PlacementResultDTO, Failure]]
):
    """ACT-24 — the result of one placement test (ADR-033 §20.6 item 3).

    Single-valued by ``uq_placement_result_per_test``: one row or 404, never a
    list and never a "latest" selection.

    ``recommended_level_id`` comes back exactly as recorded. Overrides are read
    separately and are not folded in — substituting the overridden level here
    would erase what placement recommended, which is the record OD-2's override
    right presumes (§20.6).

    The test must exist same-tenant (404 parity). A SCHEDULED or CANCELLED test
    has no result, so this returns 404 for it — a distinction §20.7 makes
    load-bearing for ACT-25. Read permission is ``admission.view`` (§20.9)."""

    def __init__(
        self,
        tests: PlacementTestRepository,
        results: PlacementResultRepository,
    ) -> None:
        self._tests = tests
        self._results = results

    def handle(
        self, query: GetPlacementResultQuery
    ) -> Result[PlacementResultDTO, Failure]:
        test = self._tests.get_by_id(PlacementTestId(query.placement_test_id))
        if test is None or test.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("PlacementTest", query.placement_test_id)
            )
        result = self._results.get_by_test(
            query.tenant_id, query.placement_test_id
        )
        if result is None:
            return Result.failure(
                _not_found("PlacementResult", query.placement_test_id)
            )
        return Result.success(_placement_result_dto(result))


class ListPlacementLevelOverridesHandler(
    QueryHandler[
        ListPlacementLevelOverridesQuery,
        Result[list[PlacementLevelOverrideDTO], Failure],
    ]
):
    """ACT-24 — the override trail of one result (ADR-033 §20.6 item 4).

    The table is append-only, so this is its **only** read surface: there is no
    edit and no delete handler to write, and none may be added (§20.6 — "no
    UPDATE and no DELETE path may exist at any layer"). A superseded override
    stays visible beside the one that followed it, oldest first.

    Returned unreduced. No effective level is computed from the trail —
    derivation is forbidden in every form (§20.6) — and no row is presented as
    winning, because §20.10 item 5 has not ruled whether overriding an override
    is legitimate.

    The result must exist same-tenant (404 parity). Read permission is
    ``admission.view``, not ``admission.decide``: reading what was decided is a
    read (§19.7, §20.9)."""

    def __init__(
        self,
        results: PlacementResultRepository,
        overrides: PlacementLevelOverrideRepository,
    ) -> None:
        self._results = results
        self._overrides = overrides

    def handle(
        self, query: ListPlacementLevelOverridesQuery
    ) -> Result[list[PlacementLevelOverrideDTO], Failure]:
        result = self._results.get_by_id(
            PlacementResultId(query.placement_result_id)
        )
        if result is None or result.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("PlacementResult", query.placement_result_id)
            )
        overrides = self._overrides.list_by_result(
            query.tenant_id, query.placement_result_id
        )
        return Result.success(
            [_placement_level_override_dto(o) for o in overrides]
        )