from __future__ import annotations

from app.application.attendance.commands import (
    AddAttendanceNoteCommand,
    CorrectAttendanceCommand,
    CreateAttendanceSessionCommand,
    LockAttendanceCommand,
    PublishAttendanceCommand,
    RecordAbsentCommand,
    RecordExcusedCommand,
    RecordLateCommand,
    RecordPresentCommand,
    RePublishAttendanceCommand,
    UnlockAttendanceCommand,
)
from app.application.attendance.dtos import (
    AttendanceDTO,
    AttendanceEntryDTO,
)
from app.application.attendance.queries import (
    GetAttendanceByIdQuery,
    ListAttendanceByGroupQuery,
    ListAttendanceByLessonQuery,
    ListAttendanceByStatusQuery,
    ListAttendanceSessionsQuery,
    ListStudentAttendanceHistoryQuery,
)
from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.attendance.entities.attendance_entry import AttendanceEntry
from app.domains.attendance.entities.session_attendance import SessionAttendance
from app.domains.attendance.exceptions import (
    AttendanceValidationError,
    InvalidAttendanceStateError,
)
from app.domains.attendance.repositories import AttendanceRepository
from app.domains.shared.result import Failure, Result


def _entry_to_dto(entry: AttendanceEntry) -> AttendanceEntryDTO:
    return AttendanceEntryDTO(
        id=entry.id,
        student_id=entry.student_id,
        status=entry.status,
        minutes_late=entry.minutes_late.minutes if entry.minutes_late else None,
        reason=entry.reason.reason if entry.reason else None,
        recorded_by=entry.recorded_by,
        recorded_at=entry.recorded_at,
        lesson_consumption=entry.lesson_consumption,
        make_up_lesson_id=entry.make_up_lesson_id,
        note=entry.note,
    )


def _session_to_dto(session: SessionAttendance) -> AttendanceDTO:
    return AttendanceDTO(
        id=session.id,
        lesson_id=session.lesson_id,
        group_id=session.group_id,
        date=session.date,
        status=session.status,
        published_at=session.published_at,
        corrected_at=session.corrected_at,
        correction_reason=session.correction_reason,
        corrected_by=session.corrected_by,
        is_locked=session.is_locked,
        version=session.version,
        entries=tuple(
            _entry_to_dto(e) for e in session.entries.values()
        ),
    )


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(e, InvalidAttendanceStateError):
        return Failure(code="INVALID_STATE", message=str(e))
    if isinstance(e, AttendanceValidationError):
        return Failure(code="VALIDATION_ERROR", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


class CreateAttendanceSessionHandler(
    CommandHandler[CreateAttendanceSessionCommand, Result[AttendanceDTO, Failure]]
):
    def __init__(
        self,
        repository: AttendanceRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CreateAttendanceSessionCommand
    ) -> Result[AttendanceDTO, Failure]:
        try:
            session = SessionAttendance.create(
                lesson_id=command.lesson_id,
                group_id=command.group_id,
                date=command.date,
                student_ids=command.student_ids,
                session_id=command.session_id,
            )
        except AttendanceValidationError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.add(session)
        self._uow.commit()
        self._event_publisher.publish_many(session.pull_events())
        return Result.success(_session_to_dto(session))


class RecordPresentHandler(
    CommandHandler[RecordPresentCommand, Result[AttendanceDTO, Failure]]
):
    def __init__(
        self,
        repository: AttendanceRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: RecordPresentCommand
    ) -> Result[AttendanceDTO, Failure]:
        session = self._repository.get_by_id(command.session_id)
        if session is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Attendance session {command.session_id} not found",
                )
            )
        try:
            session.record_present(
                student_id=command.student_id,
                recorded_by=command.recorded_by,
            )
        except (InvalidAttendanceStateError, AttendanceValidationError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(session)
        self._uow.commit()
        self._event_publisher.publish_many(session.pull_events())
        return Result.success(_session_to_dto(session))


class RecordAbsentHandler(
    CommandHandler[RecordAbsentCommand, Result[AttendanceDTO, Failure]]
):
    def __init__(
        self,
        repository: AttendanceRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: RecordAbsentCommand
    ) -> Result[AttendanceDTO, Failure]:
        session = self._repository.get_by_id(command.session_id)
        if session is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Attendance session {command.session_id} not found",
                )
            )
        try:
            session.record_absent(
                student_id=command.student_id,
                reason=command.reason,
                recorded_by=command.recorded_by,
            )
        except (InvalidAttendanceStateError, AttendanceValidationError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(session)
        self._uow.commit()
        self._event_publisher.publish_many(session.pull_events())
        return Result.success(_session_to_dto(session))


class RecordExcusedHandler(
    CommandHandler[RecordExcusedCommand, Result[AttendanceDTO, Failure]]
):
    def __init__(
        self,
        repository: AttendanceRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: RecordExcusedCommand
    ) -> Result[AttendanceDTO, Failure]:
        session = self._repository.get_by_id(command.session_id)
        if session is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Attendance session {command.session_id} not found",
                )
            )
        try:
            session.record_excused(
                student_id=command.student_id,
                reason=command.reason,
                recorded_by=command.recorded_by,
            )
        except (InvalidAttendanceStateError, AttendanceValidationError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(session)
        self._uow.commit()
        self._event_publisher.publish_many(session.pull_events())
        return Result.success(_session_to_dto(session))


class RecordLateHandler(
    CommandHandler[RecordLateCommand, Result[AttendanceDTO, Failure]]
):
    def __init__(
        self,
        repository: AttendanceRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: RecordLateCommand
    ) -> Result[AttendanceDTO, Failure]:
        session = self._repository.get_by_id(command.session_id)
        if session is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Attendance session {command.session_id} not found",
                )
            )
        try:
            session.record_late(
                student_id=command.student_id,
                minutes_late=command.minutes_late,
                recorded_by=command.recorded_by,
            )
        except (InvalidAttendanceStateError, AttendanceValidationError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(session)
        self._uow.commit()
        self._event_publisher.publish_many(session.pull_events())
        return Result.success(_session_to_dto(session))


class PublishAttendanceHandler(
    CommandHandler[PublishAttendanceCommand, Result[AttendanceDTO, Failure]]
):
    def __init__(
        self,
        repository: AttendanceRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: PublishAttendanceCommand
    ) -> Result[AttendanceDTO, Failure]:
        session = self._repository.get_by_id(command.session_id)
        if session is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Attendance session {command.session_id} not found",
                )
            )
        try:
            session.publish(published_by=command.published_by)
        except (InvalidAttendanceStateError, AttendanceValidationError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(session)
        self._uow.commit()
        self._event_publisher.publish_many(session.pull_events())
        return Result.success(_session_to_dto(session))


class CorrectAttendanceHandler(
    CommandHandler[CorrectAttendanceCommand, Result[AttendanceDTO, Failure]]
):
    def __init__(
        self,
        repository: AttendanceRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CorrectAttendanceCommand
    ) -> Result[AttendanceDTO, Failure]:
        session = self._repository.get_by_id(command.session_id)
        if session is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Attendance session {command.session_id} not found",
                )
            )
        try:
            session.correct(
                correction_reason=command.correction_reason,
                corrected_by=command.corrected_by,
            )
        except (InvalidAttendanceStateError, AttendanceValidationError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(session)
        self._uow.commit()
        self._event_publisher.publish_many(session.pull_events())
        return Result.success(_session_to_dto(session))


class RePublishAttendanceHandler(
    CommandHandler[RePublishAttendanceCommand, Result[AttendanceDTO, Failure]]
):
    def __init__(
        self,
        repository: AttendanceRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: RePublishAttendanceCommand
    ) -> Result[AttendanceDTO, Failure]:
        session = self._repository.get_by_id(command.session_id)
        if session is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Attendance session {command.session_id} not found",
                )
            )
        try:
            session.re_publish(published_by=command.published_by)
        except (InvalidAttendanceStateError, AttendanceValidationError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(session)
        self._uow.commit()
        self._event_publisher.publish_many(session.pull_events())
        return Result.success(_session_to_dto(session))


class LockAttendanceHandler(
    CommandHandler[LockAttendanceCommand, Result[AttendanceDTO, Failure]]
):
    def __init__(
        self,
        repository: AttendanceRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: LockAttendanceCommand
    ) -> Result[AttendanceDTO, Failure]:
        session = self._repository.get_by_id(command.session_id)
        if session is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Attendance session {command.session_id} not found",
                )
            )
        session.lock()
        self._repository.update(session)
        self._uow.commit()
        self._event_publisher.publish_many(session.pull_events())
        return Result.success(_session_to_dto(session))


class UnlockAttendanceHandler(
    CommandHandler[UnlockAttendanceCommand, Result[AttendanceDTO, Failure]]
):
    def __init__(
        self,
        repository: AttendanceRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: UnlockAttendanceCommand
    ) -> Result[AttendanceDTO, Failure]:
        session = self._repository.get_by_id(command.session_id)
        if session is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Attendance session {command.session_id} not found",
                )
            )
        session.unlock()
        self._repository.update(session)
        self._uow.commit()
        return Result.success(_session_to_dto(session))


class AddAttendanceNoteHandler(
    CommandHandler[AddAttendanceNoteCommand, Result[AttendanceDTO, Failure]]
):
    def __init__(
        self,
        repository: AttendanceRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: AddAttendanceNoteCommand
    ) -> Result[AttendanceDTO, Failure]:
        session = self._repository.get_by_id(command.session_id)
        if session is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Attendance session {command.session_id} not found",
                )
            )
        try:
            session.add_note(
                student_id=command.student_id,
                note=command.note,
            )
        except AttendanceValidationError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(session)
        self._uow.commit()
        return Result.success(_session_to_dto(session))


class GetAttendanceByIdHandler(
    QueryHandler[GetAttendanceByIdQuery, Result[AttendanceDTO, Failure]]
):
    def __init__(self, repository: AttendanceRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetAttendanceByIdQuery
    ) -> Result[AttendanceDTO, Failure]:
        session = self._repository.get_by_id(query.session_id)
        if session is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Attendance session {query.session_id} not found",
                )
            )
        return Result.success(_session_to_dto(session))


class ListAttendanceSessionsHandler(
    QueryHandler[ListAttendanceSessionsQuery, Result[list[AttendanceDTO], Failure]]
):
    def __init__(self, repository: AttendanceRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListAttendanceSessionsQuery
    ) -> Result[list[AttendanceDTO], Failure]:
        sessions = self._repository.list_all()
        return Result.success([_session_to_dto(s) for s in sessions])


class ListAttendanceByGroupHandler(
    QueryHandler[ListAttendanceByGroupQuery, Result[list[AttendanceDTO], Failure]]
):
    def __init__(self, repository: AttendanceRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListAttendanceByGroupQuery
    ) -> Result[list[AttendanceDTO], Failure]:
        sessions = self._repository.list_by_group(query.group_id)
        return Result.success([_session_to_dto(s) for s in sessions])


class ListAttendanceByLessonHandler(
    QueryHandler[ListAttendanceByLessonQuery, Result[list[AttendanceDTO], Failure]]
):
    def __init__(self, repository: AttendanceRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListAttendanceByLessonQuery
    ) -> Result[list[AttendanceDTO], Failure]:
        sessions = self._repository.list_by_lesson(query.lesson_id)
        return Result.success([_session_to_dto(s) for s in sessions])


class ListAttendanceByStatusHandler(
    QueryHandler[ListAttendanceByStatusQuery, Result[list[AttendanceDTO], Failure]]
):
    def __init__(self, repository: AttendanceRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListAttendanceByStatusQuery
    ) -> Result[list[AttendanceDTO], Failure]:
        sessions = self._repository.list_by_status(query.status)
        return Result.success([_session_to_dto(s) for s in sessions])


class ListStudentAttendanceHistoryHandler(
    QueryHandler[ListStudentAttendanceHistoryQuery, Result[list[AttendanceDTO], Failure]]
):
    def __init__(self, repository: AttendanceRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListStudentAttendanceHistoryQuery
    ) -> Result[list[AttendanceDTO], Failure]:
        all_sessions = self._repository.list_all()
        result = [
            s for s in all_sessions
            if query.student_id in s.entries
        ]
        return Result.success([_session_to_dto(s) for s in result])
