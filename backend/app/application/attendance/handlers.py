from __future__ import annotations

from app.application.attendance.commands import (
    CreateLearningSessionCommand,
    RecordAttendanceCommand,
)
from app.application.attendance.dtos import (
    AttendanceRecordDTO,
    LearningSessionDTO,
)
from app.application.attendance.queries import (
    ListEnrollmentAttendanceQuery,
    ListLearningSessionsQuery,
)
from app.application.command import CommandHandler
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
    invariants 1–5, read-only):

    1. enrollment exists + same-tenant → NOT_FOUND (404)
    2. session exists + same-tenant → NOT_FOUND (404)
    3. enrollment status ACTIVE → CONFLICT (409
       ATTENDANCE_INVALID_ENROLLMENT_STATE parity)
    4. enrollment.current_group_id == session.group_id → INVALID_STATE (422
       ATTENDANCE_ENROLLMENT_MISMATCH parity)
    5. duplicate (enrollment, session) → CONFLICT (409
       ATTENDANCE_ALREADY_RECORDED parity; dual-enforced with the
       production unique index)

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
        validator: _LearningSessionReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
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
        self._uow.commit()
        self._event_publisher.publish_many(session.pull_events())
        return Result.success(_learning_session_dto(session))


class RecordAttendanceHandler(
    CommandHandler[RecordAttendanceCommand, Result[AttendanceRecordDTO, Failure]]
):
    def __init__(
        self,
        repository: AttendanceRecordRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        validator: _AttendanceRecordValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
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
        self._uow.commit()
        self._event_publisher.publish_many(record.pull_events())
        return Result.success(_attendance_record_dto(record))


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
