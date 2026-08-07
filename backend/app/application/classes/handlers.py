from __future__ import annotations

from app.application.classes.commands import (
    CreateClassCommand,
    UpdateClassCommand,
)
from app.application.classes.dtos import ClassDTO
from app.application.classes.queries import (
    GetClassByIdQuery,
    ListClassesQuery,
)
from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.classes.entities.classes import Class
from app.domains.classes.identifiers import ClassId
from app.domains.classes.repositories import ClassRepository
from app.domains.shared.result import Failure, Result


def _not_found(entity: str, entity_id: object) -> Failure:
    return Failure(code="NOT_FOUND", message=f"{entity} {entity_id} not found")


def _conflict(message: str) -> Failure:
    return Failure(code="CONFLICT", message=message)


def _validation(message: str) -> Failure:
    return Failure(code="VALIDATION", message=message)


def _class_dto(entity: Class) -> ClassDTO:
    return ClassDTO(
        id=str(entity.id),
        tenant_id=entity.tenant_id,
        program_id=entity.program_id,
        academic_year_id=entity.academic_year_id,
        code=entity.code,
        name=entity.name,
        description=entity.description,
        capacity=entity.capacity,
        display_order=entity.display_order,
        is_active=entity.is_active,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
        version=entity.version,
    )


class CreateClassHandler(
    CommandHandler[CreateClassCommand, Result[ClassDTO, Failure]]
):
    """Ratified command (ADR-039 §5) — creates the Class
    (``is_active=true`` — legacy schema truth). Uniqueness of ``code``
    per tenant -> CONFLICT 409 (R-01; dual-enforced by the pre-existing
    live PG unique ``uq_class_code_per_school``). The ``program_id`` /
    ``academic_year_id`` same-tenant existence probes -> NOT_FOUND 404
    (R-02/R-03 — reference-validator parity; cross-tenant anchor ->
    404, no disclosure). Publishes ClassCreated post-commit (ADR-039
    §7). No reference validator — Classes is a pure leaf catalog; its
    own guard registry is empty (E-2/E-10)."""

    def __init__(
        self,
        repository: ClassRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CreateClassCommand
    ) -> Result[ClassDTO, Failure]:
        if not self._repository.program_exists(
            command.tenant_id, command.program_id
        ):
            return Result.failure(
                _not_found("Program", command.program_id)
            )
        if not self._repository.academic_year_exists(
            command.tenant_id, command.academic_year_id
        ):
            return Result.failure(
                _not_found("Academic year", command.academic_year_id)
            )
        if self._repository.find_by_code(
            command.tenant_id, command.code
        ) is not None:
            return Result.failure(
                _conflict(f"Class code already exists: {command.code}")
            )
        entity = Class.create(
            tenant_id=command.tenant_id,
            program_id=command.program_id,
            academic_year_id=command.academic_year_id,
            code=command.code,
            name=command.name,
            description=command.description,
            capacity=command.capacity,
            display_order=command.display_order,
        )
        self._repository.add(entity)
        self._uow.commit()
        self._event_publisher.publish_many(entity.pull_events())
        return Result.success(_class_dto(entity))


class UpdateClassHandler(
    CommandHandler[UpdateClassCommand, Result[ClassDTO, Failure]]
):
    """Ratified command (ADR-039 §5) — field edits + the ``is_active``
    lifecycle edge via PUT /classes/{id}:

    * ``code`` uniqueness probe (409 — cross-class only, R-01)
    * program/year re-pointing probes (404 — R-08)
    * deactivate (``is_active`` true -> false): structural guard —
      ``count_references`` registry (any future consumer requires a
      ratified ADR; empty today -> 0, always proceeds)
    * ``inactive -> inactive`` edits rejected (400 — no status
      machine, R-07)
    * reactivate (false -> true) is unrestrained
    * publishes ClassUpdated / ClassDeactivated / ClassActivated
      post-commit (ADR-039 §7).
    """

    def __init__(
        self,
        repository: ClassRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: UpdateClassCommand
    ) -> Result[ClassDTO, Failure]:
        entity = self._repository.get_by_id(
            ClassId(command.class_id)
        )
        if entity is None or entity.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Class", command.class_id)
            )
        if (
            command.program_id is not None
            and command.program_id != entity.program_id
            and not self._repository.program_exists(
                command.tenant_id, command.program_id
            )
        ):
            return Result.failure(
                _not_found("Program", command.program_id)
            )
        if (
            command.academic_year_id is not None
            and command.academic_year_id != entity.academic_year_id
            and not self._repository.academic_year_exists(
                command.tenant_id, command.academic_year_id
            )
        ):
            return Result.failure(
                _not_found("Academic year", command.academic_year_id)
            )
        if (
            command.code is not None
            and command.code != entity.code
            and self._repository.find_by_code(
                command.tenant_id, command.code
            )
            is not None
        ):
            return Result.failure(
                _conflict(f"Class code already exists: {command.code}")
            )
        # ``inactive -> inactive``: rejected — ACTIVE <-> INACTIVE only
        # (ADR-039 R-07 — no status machine; a PUT re-affirming a
        # soft-terminal state is a 400, not a no-op).
        if command.is_active is False and not entity.is_active:
            return Result.failure(
                _validation(
                    "Class is already inactive "
                    f"{command.class_id}"
                )
            )
        deactivating = command.is_active is False and entity.is_active
        if deactivating:
            references = self._repository.count_references(
                command.tenant_id, command.class_id
            )
            if references:
                return Result.failure(
                    _conflict(
                        f"Class {command.class_id} is referenced by "
                        f"{references} consumer row(s) and cannot be "
                        "deactivated"
                    )
                )
        if any(
            v is not None
            for v in (
                command.program_id,
                command.academic_year_id,
                command.code,
                command.name,
                command.description,
                command.capacity,
                command.display_order,
            )
        ):
            entity.update(
                program_id=command.program_id,
                academic_year_id=command.academic_year_id,
                code=command.code,
                name=command.name,
                description=command.description,
                capacity=command.capacity,
                display_order=command.display_order,
            )
        if deactivating:
            entity.deactivate()
        elif command.is_active is True and not entity.is_active:
            entity.activate()
        self._repository.update(entity)
        self._uow.commit()
        self._event_publisher.publish_many(entity.pull_events())
        return Result.success(_class_dto(entity))


class GetClassByIdHandler(
    QueryHandler[GetClassByIdQuery, Result[ClassDTO, Failure]]
):
    def __init__(self, repository: ClassRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetClassByIdQuery
    ) -> Result[ClassDTO, Failure]:
        entity = self._repository.get_by_id(
            ClassId(query.class_id)
        )
        if entity is None or entity.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("Class", query.class_id)
            )
        return Result.success(_class_dto(entity))


class ListClassesHandler(
    QueryHandler[ListClassesQuery, Result[list[ClassDTO], Failure]]
):
    def __init__(self, repository: ClassRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListClassesQuery
    ) -> Result[list[ClassDTO], Failure]:
        entities = self._repository.list_by_tenant(query.tenant_id)
        return Result.success([_class_dto(e) for e in entities])