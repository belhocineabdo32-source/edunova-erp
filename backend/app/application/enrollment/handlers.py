from app.application.command import CommandHandler
from app.application.enrollment.commands import (
    ActivateEnrollmentCommand,
    AssignGroupEnrollmentCommand,
    CancelEnrollmentCommand,
    CompleteEnrollmentCommand,
    CreateEnrollmentCommand,
    FailEnrollmentCommand,
    PauseEnrollmentCommand,
    PromoteEnrollmentCommand,
    ResumeEnrollmentCommand,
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
        subject_id=enrollment.subject_id,
        program_id=enrollment.program_id,
        level_id=enrollment.level_id,
        tenant_id=enrollment.tenant_id,
        group_id=enrollment.group_id,
        level_code=enrollment.level_code,
        level_name=enrollment.level_name,
        status=enrollment.status,
        version=enrollment.version,
        created_at=enrollment.created_at,
        updated_at=enrollment.updated_at,
    )


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(e, InvalidEnrollmentStateError):
        return Failure(code="INVALID_STATE", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


def _not_found(enrollment_id: object) -> Failure:
    return Failure(
        code="NOT_FOUND", message=f"Enrollment {enrollment_id} not found",
    )


class CreateEnrollmentHandler(
    CommandHandler[CreateEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    """Enforces the ADR-029 §6.5 open-enrollment invariant (409 semantics)."""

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
        if self._repository.has_open_for_student_subject(
            command.tenant_id, command.student_id, command.subject_id
        ):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message="The student already has an open enrollment for this subject",
                )
            )
        try:
            enrollment = Enrollment.create(
                student_id=command.student_id,
                subject_id=command.subject_id,
                program_id=command.program_id,
                level_id=command.level_id,
                level_code=command.level_code,
                level_name=command.level_name,
                tenant_id=command.tenant_id,
                group_id=command.group_id,
                initial_status=command.initial_status,
                enrollment_id=command.enrollment_id,
            )
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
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
            return Result.failure(_not_found(command.enrollment_id))
        try:
            enrollment.activate()
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class AssignGroupEnrollmentHandler(
    CommandHandler[AssignGroupEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    """ADR-029 §6.2 — stay-active group assignment/reassignment."""

    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: AssignGroupEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(_not_found(command.enrollment_id))
        try:
            enrollment.assign_group(command.group_id)
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class PauseEnrollmentHandler(
    CommandHandler[PauseEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    """ADR-029 §6.2 — ACTIVE -> PAUSED."""

    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: PauseEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(_not_found(command.enrollment_id))
        try:
            enrollment.pause()
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class ResumeEnrollmentHandler(
    CommandHandler[ResumeEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    """ADR-029 §6.2 — PAUSED -> ACTIVE."""

    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: ResumeEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(_not_found(command.enrollment_id))
        try:
            enrollment.resume()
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
            return Result.failure(_not_found(command.enrollment_id))
        try:
            enrollment.promote(
                next_level_code=command.next_level_code,
                next_level_name=command.next_level_name,
            )
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class TransferEnrollmentCommandHandler(
    CommandHandler[TransferEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    """Terminal transfer — ACTIVE -> TRANSFERRED (ADR-029 §7.2, terminal).

    No automatic re-enrollment: the aggregate ends in the terminal state and
    the new group reference travels in ``EnrollmentTransferred`` only.
    Stay-active transfers use AssignGroupEnrollmentCommand (ADR-029 §6.2).
    """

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
            return Result.failure(_not_found(command.enrollment_id))
        try:
            enrollment.transfer(new_group_id=command.new_group_id)
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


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
            return Result.failure(_not_found(command.enrollment_id))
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
            return Result.failure(_not_found(command.enrollment_id))
        try:
            enrollment.fail(reason=command.reason)
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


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
            return Result.failure(_not_found(command.enrollment_id))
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
            return Result.failure(_not_found(command.enrollment_id))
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
            return Result.failure(_not_found(query.enrollment_id))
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


# Backwards-compatible alias (package exports kept stable).
TransferEnrollmentHandler = TransferEnrollmentCommandHandler
