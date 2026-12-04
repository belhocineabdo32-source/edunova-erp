from __future__ import annotations

from datetime import date

from app.application.attendance.commands import (
    CreateLearningSessionCommand,
    RecordAttendanceBatchCommand,
    RecordAttendanceCommand,
)
from app.application.attendance.dtos import (
    AttendanceRecordDTO,
    LearningSessionDTO,
)
from app.application.attendance.queries import (
    ListEnrollmentAttendanceQuery,
    ListLearningSessionsPageQuery,
    ListLearningSessionsQuery,
)
from app.application.command import CommandHandler
from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.event_publisher import EventPublisher
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.attendance.entities.attendance_record import AttendanceRecord
from app.domains.attendance.entities.learning_session import LearningSession
from app.domains.attendance.exceptions import (
    InvalidAttendanceConfigurationError,
    InvalidLearningSessionConfigurationError,
)
from app.domains.attendance.identifiers import LearningSessionId
from app.domains.attendance.repositories import (
    AttendanceRecordRepository,
    LearningSessionPageRepository,
    LearningSessionRepository,
)
from app.domains.shared.result import Failure, Result
from app.models.enrollment import EnrollmentStatus
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.group_repository import GroupRepository

# Legacy relationship-validation parity (ADR-032 §4.4 — read-only,
# BCMP-003/004 ``_ReferenceValidator`` precedent). The legacy ORM
# repositories are used READ-ONLY for the cross-BC probes (enrollments:
# same-tenant + ACTIVE + current_group_id; groups: same-tenant existence);
# single-writer discipline is retained (ADR-032 §11 — legacy service
# unreachable post cut-over; DDD repositories write the attendance-owned
# tables).


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(
        e,
        (
            InvalidAttendanceConfigurationError,
            InvalidLearningSessionConfigurationError,
        ),
    ):
        return Failure(code="VALIDATION", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


def _not_found(entity: str, entity_id: object) -> Failure:
    return Failure(code="NOT_FOUND", message=f"{entity} {entity_id} not found")


def _learning_session_dto(session: LearningSession) -> LearningSessionDTO:
    return LearningSessionDTO(
        id=str(session.id),
        tenant_id=session.tenant_id,
        group_id=session.group_id,
        starts_at=session.starts_at,
        duration_minutes=session.duration_minutes,
        room=session.room,
        lesson=session.lesson,
        homework=session.homework,
        notes=session.notes,
        created_at=session.created_at,
        updated_at=session.updated_at,
        version=session.version,
    )


def _attendance_record_dto(record: AttendanceRecord) -> AttendanceRecordDTO:
    return AttendanceRecordDTO(
        id=str(record.id),
        tenant_id=record.tenant_id,
        enrollment_id=record.enrollment_id,
        session_id=record.session_id,
        status=record.status,
        notes=record.notes,
        recorded_at=record.recorded_at,
        version=record.version,
    )


class _LearningSessionReferenceValidator:
    """Legacy ``AttendanceService.create_session`` parity (ADR-032 §4.4):
    the group must exist in the same tenant → otherwise 404 (legacy
    ``GroupNotFoundException``)."""

    def __init__(self, groups: GroupRepository) -> None:
        self._groups = groups

    def validate(self, tenant_id: str, group_id: str) -> Failure | None:
        group = self._groups.get_by_id(group_id)
        if group is None or group.school_id != tenant_id:
            return _not_found("Group", group_id)
        return None


class _AttendanceRecordValidator:
    """Legacy ``AttendanceService.record_attendance`` parity (ADR-032 §4.4
    invariants 1–6, read-only):

    1. enrollment exists + same-tenant → NOT_FOUND (404)
    2. session exists + same-tenant → NOT_FOUND (404)
    3. enrollment status ACTIVE → CONFLICT (409
       ATTENDANCE_INVALID_ENROLLMENT_STATE parity)
    4. enrollment.current_group_id == session.group_id → INVALID_STATE (422
       ATTENDANCE_ENROLLMENT_MISMATCH parity)
    5. duplicate (enrollment, session) → CONFLICT (409
       ATTENDANCE_ALREADY_RECORDED parity; dual-enforced with the
       production unique index)
    6. session is not in the future → INVALID_STATE (422). Attendance is a
       fact about a class that ran: today and past are recordable (past
       corrections included), a later calendar day is not. ``starts_at`` is a
       wall-clock ``DateTime`` (no offset), so the comparison is by calendar
       day in the server's local zone — a session later today is allowed,
       because the register is taken while that class is running.

    No invariant references ``lesson_id``/``student_id`` or any invented
    lifecycle (vocabulary freeze §9 — fabricated concepts rejected).
    """

    def __init__(
        self,
        enrollments: EnrollmentRepository,
        sessions: LearningSessionRepository,
        attendance: AttendanceRecordRepository,
    ) -> None:
        self._enrollments = enrollments
        self._sessions = sessions
        self._attendance = attendance

    def validate(
        self, tenant_id: str, enrollment_id: str, session_id: str
    ) -> Failure | None:
        enrollment = self._enrollments.get_by_id(enrollment_id)
        if enrollment is None or enrollment.school_id != tenant_id:
            return _not_found("Enrollment", enrollment_id)
        session = self._sessions.get_by_id(LearningSessionId(session_id))
        if session is None or session.tenant_id != tenant_id:
            return _not_found("LearningSession", session_id)
        if enrollment.status != EnrollmentStatus.ACTIVE:
            return Failure(
                code="CONFLICT",
                message=(
                    "Attendance can only be recorded for an active "
                    "enrollment"
                ),
            )
        if enrollment.current_group_id != session.group_id:
            return Failure(
                code="INVALID_STATE",
                message="The enrollment is not assigned to the session group",
            )
        if session.starts_at.date() > date.today():
            return Failure(
                code="INVALID_STATE",
                message=(
                    "Attendance cannot be recorded for a session in the "
                    "future"
                ),
            )
        if (
            self._attendance.get_by_enrollment_session(
                tenant_id, enrollment_id, session_id
            )
            is not None
        ):
            return Failure(
                code="CONFLICT",
                message=(
                    "Attendance has already been recorded for this "
                    "enrollment and session"
                ),
            )
        return None


class CreateLearningSessionHandler(
    CommandHandler[CreateLearningSessionCommand, Result[LearningSessionDTO, Failure]]
):
    def __init__(
        self,
        repository: LearningSessionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
        validator: _LearningSessionReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher
        self._validator = validator

    def handle(
        self, command: CreateLearningSessionCommand
    ) -> Result[LearningSessionDTO, Failure]:
        failure = self._validator.validate(command.tenant_id, command.group_id)
        if failure is not None:
            return Result.failure(failure)
        try:
            session = LearningSession.create(
                tenant_id=command.tenant_id,
                group_id=command.group_id,
                starts_at=command.starts_at,
                duration_minutes=command.duration_minutes,
                room=command.room,
                lesson=command.lesson,
                homework=command.homework,
                notes=command.notes,
            )
        except (
            InvalidLearningSessionConfigurationError,
            ValueError,
        ) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.add(session)
        self._dispatcher.dispatch(
            self._uow, self._event_publisher, session
        )
        return Result.success(_learning_session_dto(session))


class RecordAttendanceHandler(
    CommandHandler[RecordAttendanceCommand, Result[AttendanceRecordDTO, Failure]]
):
    def __init__(
        self,
        repository: AttendanceRecordRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
        validator: _AttendanceRecordValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher
        self._validator = validator

    def handle(
        self, command: RecordAttendanceCommand
    ) -> Result[AttendanceRecordDTO, Failure]:
        failure = self._validator.validate(
            command.tenant_id, command.enrollment_id, command.session_id
        )
        if failure is not None:
            return Result.failure(failure)
        try:
            record = AttendanceRecord.create(
                tenant_id=command.tenant_id,
                enrollment_id=command.enrollment_id,
                session_id=command.session_id,
                status=command.status,
                notes=command.notes,
                recorded_by=command.recorded_by,
            )
        except (
            InvalidAttendanceConfigurationError,
            ValueError,
        ) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.add(record)
        self._dispatcher.dispatch(
            self._uow, self._event_publisher, record
        )
        return Result.success(_attendance_record_dto(record))


class RecordAttendanceBatchHandler(
    CommandHandler[
        RecordAttendanceBatchCommand, Result[list[AttendanceRecordDTO], Failure]
    ]
):
    """ACT-12 (A-6) - one atomic bulk write for the roster of one session.

    The whole roster is validated BEFORE anything is written, and the single
    ``commit`` happens only once every entry has passed. Any failure - a
    validation refusal, a domain error, or a database constraint firing under
    a concurrent writer - rolls back, so a partial register is not
    representable. That is the entire point of the act: a bulk-shaped route
    that could half-succeed would be worse than the honest per-student loop it
    replaces.

    Adds no rule. The invariants, their order and their failure codes are the
    single-record ones (ADR-032 4.4). An already-recorded (enrollment,
    session) pair is a CONFLICT, never an update: attendance corrections are
    rejected vocabulary (A-3).
    """

    def __init__(
        self,
        repository: AttendanceRecordRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
        validator: _AttendanceRecordValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher
        self._validator = validator

    def handle(
        self, command: RecordAttendanceBatchCommand
    ) -> Result[list[AttendanceRecordDTO], Failure]:
        if not command.entries:
            return Result.failure(
                Failure(code="VALIDATION", message="The roster is empty")
            )
        # A repeated enrollment inside one payload would breach the
        # per-(enrollment, session) uniqueness invariant mid-batch. Refused
        # here so the batch fails before any write, with the same CONFLICT
        # code the duplicate invariant already uses.
        seen: set[str] = set()
        for entry in command.entries:
            if entry.enrollment_id in seen:
                return Result.failure(
                    Failure(
                        code="CONFLICT",
                        message=(
                            f"Enrollment {entry.enrollment_id} appears more "
                            "than once in the roster"
                        ),
                    )
                )
            seen.add(entry.enrollment_id)

        # Validate the whole roster first - in payload order, so the reported
        # failure is deterministic - and only then write.
        for entry in command.entries:
            failure = self._validator.validate(
                command.tenant_id, entry.enrollment_id, command.session_id
            )
            if failure is not None:
                return Result.failure(
                    Failure(
                        code=failure.code,
                        message=(
                            f"{failure.message} (enrollment "
                            f"{entry.enrollment_id}); no attendance was saved"
                        ),
                    )
                )

        records: list[AttendanceRecord] = []
        try:
            for entry in command.entries:
                records.append(
                    AttendanceRecord.create(
                        tenant_id=command.tenant_id,
                        enrollment_id=entry.enrollment_id,
                        session_id=command.session_id,
                        status=entry.status,
                        notes=entry.notes,
                        recorded_by=command.recorded_by,
                    )
                )
        except (InvalidAttendanceConfigurationError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))

        try:
            for record in records:
                self._repository.add(record)
            # Dispatch all records atomically: outbox writes happen
            # within the same transaction as the business state.
            self._dispatcher.dispatch(
                self._uow, self._event_publisher, *records
            )
        except Exception:
            # Nothing partially written may survive - including a unique
            # constraint firing between the probe above and the insert.
            self._uow.rollback()
            raise

        return Result.success([_attendance_record_dto(r) for r in records])


class ListLearningSessionsHandler(
    QueryHandler[ListLearningSessionsQuery, Result[list[LearningSessionDTO], Failure]]
):
    def __init__(self, repository: LearningSessionRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListLearningSessionsQuery
    ) -> Result[list[LearningSessionDTO], Failure]:
        sessions = self._repository.list_by_tenant(query.tenant_id)
        return Result.success([_learning_session_dto(s) for s in sessions])


class ListLearningSessionsPageHandler(
    QueryHandler[
        ListLearningSessionsPageQuery, Result[list[LearningSessionDTO], Failure]
    ]
):
    """CAP-02 — ``GET /sessions`` as one bounded page.

    Takes the segregated ``LearningSessionPageRepository`` port so the paged
    read stays out of the ratified aggregate contract (CAP-01 precedent). Same
    tenant list and same ``starts_at`` desc order as
    ``ListLearningSessionsHandler``; the only change is that the bound travels
    to SQL instead of being a slice applied after an unbounded read. No filter,
    no scheduling rule and no attendance semantics are added here.
    """

    def __init__(self, repository: LearningSessionPageRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListLearningSessionsPageQuery
    ) -> Result[list[LearningSessionDTO], Failure]:
        sessions = self._repository.list_page_by_tenant(
            query.tenant_id, limit=query.limit, offset=query.offset
        )
        return Result.success([_learning_session_dto(s) for s in sessions])


class ListEnrollmentAttendanceHandler(
    QueryHandler[ListEnrollmentAttendanceQuery, Result[list[AttendanceRecordDTO], Failure]]
):
    def __init__(
        self,
        repository: AttendanceRecordRepository,
        enrollments: EnrollmentRepository,
    ) -> None:
        self._repository = repository
        self._enrollments = enrollments

    def handle(
        self, query: ListEnrollmentAttendanceQuery
    ) -> Result[list[AttendanceRecordDTO], Failure]:
        enrollment = self._enrollments.get_by_id(query.enrollment_id)
        if enrollment is None or enrollment.school_id != query.tenant_id:
            return Result.failure(_not_found("Enrollment", query.enrollment_id))
        records = self._repository.list_by_enrollment(
            query.tenant_id, query.enrollment_id
        )
        return Result.success([_attendance_record_dto(r) for r in records])
