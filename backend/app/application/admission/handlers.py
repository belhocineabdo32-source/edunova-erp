from __future__ import annotations

from datetime import UTC, datetime

from app.application.admission.commands import (
    AddAdmissionNoteCommand,
    CancelAdmissionRequestCommand,
    CreateAdmissionRequestCommand,
    RequestEnrollmentCommand,
)
from app.application.admission.dtos import (
    AdmissionNoteDTO,
    AdmissionRequestDTO,
)
from app.application.admission.queries import (
    GetAdmissionRequestByIdQuery,
    ListAdmissionRequestsQuery,
)
from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.admission.entities.admission_note import AdmissionNote
from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.exceptions import (
    InvalidAdmissionConfigurationError,
    InvalidAdmissionStateError,
)
from app.domains.admission.identifiers import AdmissionRequestId
from app.domains.admission.repositories import (
    AdmissionNoteRepository,
    AdmissionRequestRepository,
)
from app.domains.admission.value_objects.applicant import Applicant
from app.domains.admission.value_objects.guardian_data import GuardianData
from app.domains.shared.result import Failure, Result
from app.models.enrollment import Enrollment
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.student_repository import StudentRepository

# Legacy ORM repositories used READ-ONLY for the cross-BC reference probes
# (ADR-033 §5.4/§8 — frozen readers; single-writer discipline retained:
# admission writes only its own tables). Level↔program pairing parity is
# BCMP-003 precedent (level belongs to program — ADR-033 §9).


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(
        e,
        (
            InvalidAdmissionConfigurationError,
            InvalidAdmissionStateError,
        ),
    ):
        return Failure(code="VALIDATION", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


def _not_found(entity: str, entity_id: object) -> Failure:
    return Failure(code="NOT_FOUND", message=f"{entity} {entity_id} not found")


def _request_dto(request: AdmissionRequest) -> AdmissionRequestDTO:
    return AdmissionRequestDTO(
        id=str(request.id),
        tenant_id=request.tenant_id,
        first_name=request.applicant.first_name,
        last_name=request.applicant.last_name,
        email=request.applicant.email,
        phone=request.applicant.phone,
        guardian_name=(
            request.guardian.guardian_name if request.guardian else None
        ),
        guardian_phone=(
            request.guardian.guardian_phone if request.guardian else None
        ),
        program_id=request.program_id,
        level_id=request.level_id,
        student_id=request.student_id,
        status=request.status,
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


class _AdmissionReferenceValidator:
    """ADR-033 §5.4 invariants 1–3 (read-only, BCMP-004/005
    ``_ReferenceValidator`` precedent — parity 404):

    1. ``program_id`` references an existing same-tenant program -> 404
    2. ``level_id`` references an existing same-tenant level -> 404
       (plus level↔program pairing parity, ADR-033 §9 — BCMP-003
       precedent -> INVALID_STATE 422)
    3. ``student_id`` (when present) references an existing same-tenant
       student -> 404
    """

    def __init__(
        self,
        programs: ProgramRepository,
        levels: LevelRepository,
        curricula: CurriculumRepository,
        students: StudentRepository,
    ) -> None:
        self._programs = programs
        self._levels = levels
        self._curricula = curricula
        self._students = students

    def validate(
        self,
        tenant_id: str,
        program_id: str,
        level_id: str,
        student_id: str | None = None,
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
        if student_id is not None:
            student = self._students.get_by_id(student_id)
            if student is None or student.school_id != tenant_id:
                return _not_found("Student", student_id)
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
            command.student_id,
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
                program_id=command.program_id,
                level_id=command.level_id,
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
    def __init__(
        self,
        repository: AdmissionRequestRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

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
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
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
    - the terminal NEW -> ENROLLED transition fires ONLY after the
      confirmation probes pass:
        1. request exists + same-tenant -> 404
        2. enrollment exists + same-tenant -> 404 (frozen reader,
           attendance-precedent)
        3. student linkage: the enrollment row's student is the source of
           truth; a captured ``student_id`` on the request (or in the
           command) must match the enrollment's student -> 422
        4. program/level parity: the enrollment's program/level must match
           the lead's anchors -> 422 (the published handoff record is
           faithful — no dead ENROLLED, R-3)
    """

    def __init__(
        self,
        repository: AdmissionRequestRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        enrollments: EnrollmentRepository,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._enrollments = enrollments

    def handle(
        self, command: RequestEnrollmentCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(
            AdmissionRequestId(command.request_id)
        )
        if request is None or request.tenant_id != command.tenant_id:
            return Result.failure(_not_found("AdmissionRequest", command.request_id))
        enrollment = self._probe_enrollment(command)
        if isinstance(enrollment, Failure):
            return Result.failure(enrollment)
        student_id = self._resolve_student(command, request, enrollment)
        if isinstance(student_id, Failure):
            return Result.failure(student_id)
        try:
            request.request_enrollment(
                student_id=student_id,
                enrollment_id=command.enrollment_id,
                enrolled_by=command.enrolled_by,
            )
        except InvalidAdmissionStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(request)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_dto(request))

    def _probe_enrollment(
        self, command: RequestEnrollmentCommand
    ) -> Enrollment | Failure:
        """ADR-033 §8 — same-tenant probe on ``enrollment_id`` (frozen
        reader; 404 parity for missing/foreign)."""
        enrollment = self._enrollments.get_by_id(command.enrollment_id)
        if enrollment is None or enrollment.school_id != command.tenant_id:
            return _not_found("Enrollment", command.enrollment_id)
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
        return Result.success([_request_dto(r) for r in requests])