from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.application.admission.commands import (
    AddAdmissionNoteCommand,
    CancelAdmissionRequestCommand,
    ConfirmRegistrationCommand,
    CreateAdmissionRequestCommand,
    DeclineRegistrationCommand,
    DeferRegistrationCommand,
    QueueAdmissionRequestCommand,
    RecordContactCommand,
    RequestEnrollmentCommand,
    RequeueAdmissionRequestCommand,
    RescheduleContactCommand,
    ScheduleContactCommand,
)
from app.application.admission.dtos import (
    AdmissionNoteDTO,
    AdmissionRequestDTO,
    ContactAttemptDTO,
)
from app.application.admission.queries import (
    GetAdmissionRequestByIdQuery,
    ListAdmissionRequestsByStatusQuery,
    ListAdmissionRequestsQuery,
)
from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.entities.guardian import Guardian
from app.domains.admission.entities.person import Person
from app.domains.admission.exceptions import InvalidAdmissionStateError
from app.domains.admission.repositories import AdmissionRepository
from app.domains.admission.value_objects.desired_level import DesiredLevel
from app.domains.admission.value_objects.desired_program import DesiredProgram
from app.domains.admission.value_objects.preferred_schedule import (
    PreferredSchedule,
)
from app.domains.shared.identifier import UserId
from app.domains.shared.result import Failure, Result


def _request_to_dto(request: AdmissionRequest) -> AdmissionRequestDTO:
    person = request.person
    guardian = request.guardian
    dl = request.desired_level
    ps = request.preferred_schedule

    contact_attempts = [
        ContactAttemptDTO(
            id=str(ca.id),
            attempted_at=ca.attempted_at.isoformat() if ca.attempted_at else None,
            result=ca.result,
            notes=ca.notes,
        )
        for ca in request.contact_attempts
    ]
    notes = [
        AdmissionNoteDTO(
            id=str(n.id),
            content=n.content,
            created_by=str(n.audit_info.created_by) if n.audit_info and n.audit_info.created_by else None,
            created_at=n.audit_info.created_at.isoformat() if n.audit_info and n.audit_info.created_at else None,
        )
        for n in request.notes
    ]

    return AdmissionRequestDTO(
        id=request.id,
        person_first_name=person.first_name,
        person_last_name=person.last_name,
        person_email=person.email,
        person_phone=person.phone,
        desired_program_code=request.desired_program.program_code,
        desired_program_name=request.desired_program.program_name,
        status=request.status,
        source=request.source,
        version=request.version,
        guardian_full_name=guardian.full_name if guardian else None,
        guardian_relationship=guardian.relationship if guardian else None,
        guardian_phone=guardian.phone if guardian else None,
        guardian_email=guardian.email if guardian else None,
        desired_level_code=dl.level_code if dl else None,
        desired_level_name=dl.level_name if dl else None,
        preferred_schedule_days=ps.days if ps else None,
        preferred_schedule_time_slot=ps.time_slot if ps else None,
        contact_attempts=contact_attempts,
        notes=notes,
    )


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(e, InvalidAdmissionStateError):
        return Failure(code="INVALID_STATE", message=str(e))
    return Failure(code="DOMAIN_ERROR", message=str(e))


# ---------------------------------------------------------------------------
# Command Handlers
# ---------------------------------------------------------------------------


class CreateAdmissionRequestHandler(
    CommandHandler[CreateAdmissionRequestCommand, Result[AdmissionRequestDTO, Failure]]
):
    def __init__(
        self,
        repository: AdmissionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CreateAdmissionRequestCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        try:
            desired_program = DesiredProgram(
                program_code=command.desired_program_code,
                program_name=command.desired_program_name,
            )
        except ValueError as e:
            return Result.failure(Failure(code="VALIDATION", message=str(e)))

        desired_level: DesiredLevel | None = None
        if command.desired_level_code or command.desired_level_name:
            try:
                desired_level = DesiredLevel(
                    level_code=command.desired_level_code or "",
                    level_name=command.desired_level_name or "",
                )
            except ValueError as e:
                return Result.failure(Failure(code="VALIDATION", message=str(e)))

        preferred_schedule: PreferredSchedule | None = None
        if command.preferred_schedule_days or command.preferred_schedule_time_slot:
            try:
                preferred_schedule = PreferredSchedule(
                    days=command.preferred_schedule_days or (),
                    time_slot=command.preferred_schedule_time_slot or "",
                )
            except ValueError as e:
                return Result.failure(Failure(code="VALIDATION", message=str(e)))

        guardian: Guardian | None = None
        if command.guardian_full_name:
            guardian = Guardian(
                id=uuid4(),
                full_name=command.guardian_full_name,
                relationship=command.guardian_relationship or "",
                phone=command.guardian_phone or "",
                email=command.guardian_email or "",
            )

        person = Person(
            id=uuid4(),
            first_name=command.person_first_name,
            last_name=command.person_last_name,
            email=command.person_email,
            phone=command.person_phone,
        )

        try:
            request = AdmissionRequest.create(
                person=person,
                desired_program=desired_program,
                desired_level=desired_level,
                preferred_schedule=preferred_schedule,
                guardian=guardian,
                source=command.source,
                request_id=command.request_id,
            )
        except ValueError as e:
            return Result.failure(Failure(code="VALIDATION", message=str(e)))

        self._repository.add(request)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_to_dto(request))


class QueueAdmissionRequestHandler(
    CommandHandler[QueueAdmissionRequestCommand, Result[AdmissionRequestDTO, Failure]]
):
    def __init__(
        self,
        repository: AdmissionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: QueueAdmissionRequestCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(command.request_id)
        if request is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Admission request {command.request_id} not found")
            )

        try:
            request.queue()
        except InvalidAdmissionStateError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(request)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_to_dto(request))


class ScheduleContactHandler(
    CommandHandler[ScheduleContactCommand, Result[AdmissionRequestDTO, Failure]]
):
    def __init__(
        self,
        repository: AdmissionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: ScheduleContactCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(command.request_id)
        if request is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Admission request {command.request_id} not found")
            )

        try:
            request.schedule_contact(
                scheduled_at=command.scheduled_at,
                scheduled_by=command.scheduled_by,
            )
        except InvalidAdmissionStateError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(request)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_to_dto(request))


class RecordContactHandler(
    CommandHandler[RecordContactCommand, Result[AdmissionRequestDTO, Failure]]
):
    def __init__(
        self,
        repository: AdmissionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: RecordContactCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(command.request_id)
        if request is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Admission request {command.request_id} not found")
            )

        try:
            request.record_contact(
                result=command.result,
                contacted_by=command.contacted_by,
            )
        except InvalidAdmissionStateError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(request)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_to_dto(request))


class ConfirmRegistrationHandler(
    CommandHandler[ConfirmRegistrationCommand, Result[AdmissionRequestDTO, Failure]]
):
    def __init__(
        self,
        repository: AdmissionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: ConfirmRegistrationCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(command.request_id)
        if request is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Admission request {command.request_id} not found")
            )

        try:
            request.confirm(confirmed_by=command.confirmed_by)
        except InvalidAdmissionStateError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(request)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_to_dto(request))


class DeferRegistrationHandler(
    CommandHandler[DeferRegistrationCommand, Result[AdmissionRequestDTO, Failure]]
):
    def __init__(
        self,
        repository: AdmissionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: DeferRegistrationCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(command.request_id)
        if request is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Admission request {command.request_id} not found")
            )

        try:
            request.defer(reason=command.reason, defer_until=command.defer_until)
        except InvalidAdmissionStateError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(request)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_to_dto(request))


class DeclineRegistrationHandler(
    CommandHandler[DeclineRegistrationCommand, Result[AdmissionRequestDTO, Failure]]
):
    def __init__(
        self,
        repository: AdmissionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: DeclineRegistrationCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(command.request_id)
        if request is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Admission request {command.request_id} not found")
            )

        try:
            request.decline(reason=command.reason)
        except InvalidAdmissionStateError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(request)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_to_dto(request))


class CancelAdmissionRequestHandler(
    CommandHandler[CancelAdmissionRequestCommand, Result[AdmissionRequestDTO, Failure]]
):
    def __init__(
        self,
        repository: AdmissionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CancelAdmissionRequestCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(command.request_id)
        if request is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Admission request {command.request_id} not found")
            )

        try:
            request.cancel(reason=command.reason)
        except InvalidAdmissionStateError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(request)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_to_dto(request))


class RequeueAdmissionRequestHandler(
    CommandHandler[RequeueAdmissionRequestCommand, Result[AdmissionRequestDTO, Failure]]
):
    def __init__(
        self,
        repository: AdmissionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: RequeueAdmissionRequestCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(command.request_id)
        if request is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Admission request {command.request_id} not found")
            )

        try:
            request.requeue()
        except InvalidAdmissionStateError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(request)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_to_dto(request))


class RescheduleContactHandler(
    CommandHandler[RescheduleContactCommand, Result[AdmissionRequestDTO, Failure]]
):
    def __init__(
        self,
        repository: AdmissionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: RescheduleContactCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(command.request_id)
        if request is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Admission request {command.request_id} not found")
            )

        try:
            request.reschedule()
        except InvalidAdmissionStateError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(request)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_to_dto(request))


class RequestEnrollmentHandler(
    CommandHandler[RequestEnrollmentCommand, Result[AdmissionRequestDTO, Failure]]
):
    def __init__(
        self,
        repository: AdmissionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: RequestEnrollmentCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(command.request_id)
        if request is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Admission request {command.request_id} not found")
            )

        try:
            request.request_enrollment(
                enrolled_by=command.enrolled_by,
                target_date=command.target_date,
            )
        except InvalidAdmissionStateError as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(request)
        self._uow.commit()
        self._event_publisher.publish_many(request.pull_events())
        return Result.success(_request_to_dto(request))


class AddAdmissionNoteHandler(
    CommandHandler[AddAdmissionNoteCommand, Result[AdmissionRequestDTO, Failure]]
):
    def __init__(
        self,
        repository: AdmissionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: AddAdmissionNoteCommand
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(command.request_id)
        if request is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Admission request {command.request_id} not found")
            )

        request.add_note(
            content=command.content,
            created_at=datetime.now(timezone.utc),
            created_by=UserId(command.created_by) if command.created_by else None,
        )

        self._repository.update(request)
        self._uow.commit()
        return Result.success(_request_to_dto(request))


# ---------------------------------------------------------------------------
# Query Handlers
# ---------------------------------------------------------------------------


class GetAdmissionRequestByIdHandler(
    QueryHandler[GetAdmissionRequestByIdQuery, Result[AdmissionRequestDTO, Failure]]
):
    def __init__(self, repository: AdmissionRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetAdmissionRequestByIdQuery
    ) -> Result[AdmissionRequestDTO, Failure]:
        request = self._repository.get_by_id(query.request_id)
        if request is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Admission request {query.request_id} not found")
            )
        return Result.success(_request_to_dto(request))


class ListAdmissionRequestsHandler(
    QueryHandler[ListAdmissionRequestsQuery, Result[list[AdmissionRequestDTO], Failure]]
):
    def __init__(self, repository: AdmissionRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListAdmissionRequestsQuery
    ) -> Result[list[AdmissionRequestDTO], Failure]:
        requests = self._repository.list_all()
        return Result.success([_request_to_dto(r) for r in requests])


class ListAdmissionRequestsByStatusHandler(
    QueryHandler[ListAdmissionRequestsByStatusQuery, Result[list[AdmissionRequestDTO], Failure]]
):
    def __init__(self, repository: AdmissionRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListAdmissionRequestsByStatusQuery
    ) -> Result[list[AdmissionRequestDTO], Failure]:
        requests = self._repository.list_by_status(query.status)
        return Result.success([_request_to_dto(r) for r in requests])
