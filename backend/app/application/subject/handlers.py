from __future__ import annotations

from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.query import QueryHandler
from app.application.subject.commands import (
    CreateSubjectCommand,
    UpdateSubjectCommand,
)
from app.application.subject.dtos import SubjectDTO
from app.application.subject.queries import (
    GetSubjectByIdQuery,
    ListSubjectsQuery,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.shared.result import Failure, Result
from app.domains.subject.entities.subject import Subject
from app.domains.subject.identifiers import SubjectId
from app.domains.subject.repositories import SubjectRepository


def _not_found(entity: str, entity_id: object) -> Failure:
    return Failure(code="NOT_FOUND", message=f"{entity} {entity_id} not found")


def _conflict(message: str) -> Failure:
    return Failure(code="CONFLICT", message=message)


def _subject_dto(subject: Subject) -> SubjectDTO:
    return SubjectDTO(
        id=str(subject.id),
        tenant_id=subject.tenant_id,
        code=subject.code,
        name=subject.name,
        description=subject.description,
        display_order=subject.display_order,
        color=subject.color,
        icon=subject.icon,
        is_active=subject.is_active,
        created_at=subject.created_at,
        updated_at=subject.updated_at,
        version=subject.version,
    )


class CreateSubjectHandler(
    CommandHandler[CreateSubjectCommand, Result[SubjectDTO, Failure]]
):
    """Ratified command (ADR-036 §5) — creates the Subject
    (``is_active=true`` — legacy schema truth). Uniqueness (code/name
    per tenant) -> CONFLICT 409 (legacy ``SubjectAlreadyExistsException``
    parity; dual-enforced by the live PG unique constraints). Publishes
    SubjectCreated post-commit (ADR-036 §7). No reference validator —
    Subjects is the identity anchor; consumers validate through their own
    frozen readers (ADR-036 §6)."""

    def __init__(
        self,
        repository: SubjectRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CreateSubjectCommand
    ) -> Result[SubjectDTO, Failure]:
        if self._repository.find_by_code(
            command.tenant_id, command.code
        ) is not None:
            return Result.failure(
                _conflict(f"Subject code already exists: {command.code}")
            )
        if self._repository.find_by_name(
            command.tenant_id, command.name
        ) is not None:
            return Result.failure(
                _conflict(f"Subject name already exists: {command.name}")
            )
        subject = Subject.create(
            tenant_id=command.tenant_id,
            code=command.code,
            name=command.name,
            description=command.description,
            display_order=command.display_order,
            color=command.color,
            icon=command.icon,
        )
        self._repository.add(subject)
        self._uow.commit()
        self._event_publisher.publish_many(subject.pull_events())
        return Result.success(_subject_dto(subject))


class UpdateSubjectHandler(
    CommandHandler[UpdateSubjectCommand, Result[SubjectDTO, Failure]]
):
    """Ratified command (ADR-036 §5) — field edits + the ``is_active``
    lifecycle edge via PUT /subjects/{id}:

    * code/name uniqueness probes (409 — cross-subject only, legacy
      parity)
    * deactivate-guard (ADR-036 R-3/R-4): ``is_active`` true -> false is
      rejected (409) while the subject has live references (raw COUNT
      probe over non-terminal enrollments + any group)
    * reactivate (false -> true) is unrestrained (legacy
      ``activate()`` parity)
    * publishes SubjectUpdated / SubjectDeactivated / SubjectActivated
      post-commit (ADR-036 §7).
    """

    def __init__(
        self,
        repository: SubjectRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: UpdateSubjectCommand
    ) -> Result[SubjectDTO, Failure]:
        subject = self._repository.get_by_id(
            SubjectId(command.subject_id)
        )
        if subject is None or subject.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Subject", command.subject_id)
            )
        if (
            command.code is not None
            and command.code != subject.code
            and self._repository.find_by_code(
                command.tenant_id, command.code
            )
            is not None
        ):
            return Result.failure(
                _conflict(f"Subject code already exists: {command.code}")
            )
        if (
            command.name is not None
            and command.name != subject.name
            and self._repository.find_by_name(
                command.tenant_id, command.name
            )
            is not None
        ):
            return Result.failure(
                _conflict(f"Subject name already exists: {command.name}")
            )
        deactivating = (
            command.is_active is False and subject.is_active
        )
        if deactivating:
            references = self._repository.count_references(
                command.tenant_id, command.subject_id
            )
            if references:
                return Result.failure(
                    _conflict(
                        f"Subject {command.subject_id} is referenced by "
                        f"{references} live enrollment(s)/group(s) and "
                        "cannot be deactivated"
                    )
                )
        if any(
            v is not None
            for v in (
                command.code,
                command.name,
                command.description,
                command.display_order,
                command.color,
                command.icon,
            )
        ):
            subject.update(
                code=command.code,
                name=command.name,
                description=command.description,
                display_order=command.display_order,
                color=command.color,
                icon=command.icon,
            )
        if deactivating:
            subject.deactivate()
        elif command.is_active is True and not subject.is_active:
            subject.activate()
        self._repository.update(subject)
        self._uow.commit()
        self._event_publisher.publish_many(subject.pull_events())
        return Result.success(_subject_dto(subject))


class GetSubjectByIdHandler(
    QueryHandler[GetSubjectByIdQuery, Result[SubjectDTO, Failure]]
):
    def __init__(self, repository: SubjectRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetSubjectByIdQuery
    ) -> Result[SubjectDTO, Failure]:
        subject = self._repository.get_by_id(
            SubjectId(query.subject_id)
        )
        if subject is None or subject.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("Subject", query.subject_id)
            )
        return Result.success(_subject_dto(subject))


class ListSubjectsHandler(
    QueryHandler[ListSubjectsQuery, Result[list[SubjectDTO], Failure]]
):
    def __init__(self, repository: SubjectRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListSubjectsQuery
    ) -> Result[list[SubjectDTO], Failure]:
        subjects = self._repository.list_by_tenant(query.tenant_id)
        return Result.success([_subject_dto(s) for s in subjects])