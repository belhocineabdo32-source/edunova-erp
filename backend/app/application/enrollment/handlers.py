from app.application.command import CommandHandler
from app.application.enrollment.commands import (
    ActivateEnrollmentCommand,
    CancelEnrollmentCommand,
    CompleteEnrollmentCommand,
    CreateEnrollmentCommand,
    FailEnrollmentCommand,
    PromoteEnrollmentCommand,
    TransferEnrollmentCommand,
    WithdrawEnrollmentCommand,
)
from app.application.enrollment.dtos import EnrollmentDTO
from app.application.enrollment.queries import (
    GetEnrollmentByIdQuery,
    ListEnrollmentsByStatusQuery,
    ListEnrollmentsByStudentQuery,
    ListEnrollmentsQuery,
)
from app.application.event_publisher import EventPublisher
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.enrollment.exceptions import InvalidEnrollmentStateError
from app.domains.enrollment.repositories import EnrollmentRepository
from app.domains.shared.result import Failure, Result


def _enrollment_to_dto(enrollment: Enrollment) -> EnrollmentDTO:
    return EnrollmentDTO(
        id=str(enrollment.id),
        student_id=enrollment.student_id,
        group_id=enrollment.group_id,
        level_code=enrollment.level_code,
        level_name=enrollment.level_name,
        status=enrollment.status,
        version=enrollment.version,
    )


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(e, InvalidEnrollmentStateError):
        return Failure(code="INVALID_STATE", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


class CreateEnrollmentHandler(
    CommandHandler[CreateEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CreateEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = Enrollment.create(
            student_id=command.student_id,
            group_id=command.group_id,
            level_code=command.level_code,
            level_name=command.level_name,
            enrollment_id=command.enrollment_id,
        )
        self._repository.add(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class ActivateEnrollmentHandler(
    CommandHandler[ActivateEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: ActivateEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Enrollment {command.enrollment_id} not found")
            )
        try:
            enrollment.activate()
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class PromoteEnrollmentHandler(
    CommandHandler[PromoteEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: PromoteEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Enrollment {command.enrollment_id} not found")
            )
        try:
            enrollment.promote(
                next_level_code=command.next_level_code,
                next_level_name=command.next_level_name,
            )
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        new_enrollment = Enrollment.create(
            student_id=enrollment.student_id,
            group_id=enrollment.group_id,
            level_code=command.next_level_code,
            level_name=command.next_level_name,
        )
        self._repository.add(new_enrollment)
        self._uow.commit()
        events = enrollment.pull_events() + new_enrollment.pull_events()
        self._event_publisher.publish_many(events)
        return Result.success(_enrollment_to_dto(new_enrollment))


class TransferEnrollmentHandler(
    CommandHandler[TransferEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: TransferEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Enrollment {command.enrollment_id} not found")
            )
        try:
            enrollment.transfer(new_group_id=command.new_group_id)
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        new_enrollment = Enrollment.create(
            student_id=enrollment.student_id,
            group_id=command.new_group_id,
            level_code=enrollment.level_code,
            level_name=enrollment.level_name,
        )
        self._repository.add(new_enrollment)
        self._uow.commit()
        events = enrollment.pull_events() + new_enrollment.pull_events()
        self._event_publisher.publish_many(events)
        return Result.success(_enrollment_to_dto(new_enrollment))


class WithdrawEnrollmentHandler(
    CommandHandler[WithdrawEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: WithdrawEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Enrollment {command.enrollment_id} not found")
            )
        try:
            enrollment.withdraw(reason=command.reason)
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class FailEnrollmentHandler(
    CommandHandler[FailEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: FailEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Enrollment {command.enrollment_id} not found")
            )
        try:
            enrollment.fail(reason=command.reason)
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        new_enrollment = Enrollment.create(
            student_id=enrollment.student_id,
            group_id=enrollment.group_id,
            level_code=enrollment.level_code,
            level_name=enrollment.level_name,
        )
        self._repository.add(new_enrollment)
        self._uow.commit()
        events = enrollment.pull_events() + new_enrollment.pull_events()
        self._event_publisher.publish_many(events)
        return Result.success(_enrollment_to_dto(new_enrollment))


class CancelEnrollmentHandler(
    CommandHandler[CancelEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CancelEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Enrollment {command.enrollment_id} not found")
            )
        try:
            enrollment.cancel(reason=command.reason)
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class CompleteEnrollmentHandler(
    CommandHandler[CompleteEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CompleteEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Enrollment {command.enrollment_id} not found")
            )
        try:
            enrollment.complete()
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class GetEnrollmentByIdHandler(
    QueryHandler[GetEnrollmentByIdQuery, Result[EnrollmentDTO, Failure]]
):
    def __init__(self, repository: EnrollmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetEnrollmentByIdQuery,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(query.enrollment_id)
        if enrollment is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Enrollment {query.enrollment_id} not found")
            )
        return Result.success(_enrollment_to_dto(enrollment))


class ListEnrollmentsHandler(
    QueryHandler[ListEnrollmentsQuery, Result[list[EnrollmentDTO], Failure]]
):
    def __init__(self, repository: EnrollmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListEnrollmentsQuery,
    ) -> Result[list[EnrollmentDTO], Failure]:
        enrollments = self._repository.list_all()
        return Result.success([_enrollment_to_dto(e) for e in enrollments])


class ListEnrollmentsByStatusHandler(
    QueryHandler[ListEnrollmentsByStatusQuery, Result[list[EnrollmentDTO], Failure]]
):
    def __init__(self, repository: EnrollmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListEnrollmentsByStatusQuery,
    ) -> Result[list[EnrollmentDTO], Failure]:
        enrollments = self._repository.list_by_status(query.status)
        return Result.success([_enrollment_to_dto(e) for e in enrollments])


class ListEnrollmentsByStudentHandler(
    QueryHandler[ListEnrollmentsByStudentQuery, Result[list[EnrollmentDTO], Failure]]
):
    def __init__(self, repository: EnrollmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListEnrollmentsByStudentQuery,
    ) -> Result[list[EnrollmentDTO], Failure]:
        enrollments = self._repository.list_by_student(query.student_id)
        return Result.success([_enrollment_to_dto(e) for e in enrollments])
