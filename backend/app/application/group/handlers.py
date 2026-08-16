from __future__ import annotations

from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.group.commands import (
    CreateGroupCommand,
    DeleteGroupCommand,
    TransitionGroupCommand,
    UpdateGroupCommand,
)
from app.application.group.dtos import GroupDTO
from app.application.group.queries import GetGroupByIdQuery, ListGroupsQuery
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.group.entities.group import Group
from app.domains.group.exceptions import (
    InvalidGroupConfigurationError,
    InvalidGroupStateError,
)
from app.domains.group.repositories import GroupRepository
from app.domains.group.value_objects.group_status import GroupStatus
from app.domains.shared.result import Failure, Result

# Legacy relationship-validation parity (ADR-030 §4 invariant 3). The legacy
# repositories are used read-only (same-tenant checks) — no business logic in
# routers, no domain-layer coupling.
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.subject_repository import SubjectRepository


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(e, (InvalidGroupStateError, InvalidGroupConfigurationError)):
        return Failure(code="INVALID_STATE", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


def _not_found(group_id: object) -> Failure:
    return Failure(
        code="NOT_FOUND", message=f"Group {group_id} not found",
    )


def _to_dto(group: Group) -> GroupDTO:
    return GroupDTO(
        id=str(group.id),
        tenant_id=group.tenant_id,
        subject_id=group.subject_id,
        program_id=group.program_id,
        level_id=group.level_id,
        code=group.code,
        name=group.name,
        branch=group.branch,
        min_capacity=group.min_capacity,
        max_capacity=group.max_capacity,
        status=group.status.value,
        is_active=group.is_active,
        version=group.version,
        created_at=group.created_at,
        created_by=group.created_by,
        updated_at=group.updated_at,
        updated_by=group.updated_by,
    )


class _ReferenceValidator:
    """ADR-030 §4 invariant 3 — subject/program/level must exist in the same
    tenant and level↔program must be consistent (legacy
    ``GroupService._validate_relationships`` parity)."""

    def __init__(
        self,
        db,
        subjects: SubjectRepository,
        programs: ProgramRepository,
        levels: LevelRepository,
        curricula: CurriculumRepository,
    ) -> None:
        self._db = db
        self._subjects = subjects
        self._programs = programs
        self._levels = levels
        self._curricula = curricula

    def validate(self, tenant_id: str, subject_id: str, program_id: str, level_id: str) -> Failure | None:
        subject = self._subjects.get_by_id(subject_id)
        if subject is None or subject.school_id != tenant_id:
            return Failure(
                code="VALIDATION",
                message=f"Subject {subject_id} not found in tenant",
            )
        program = self._programs.get_by_id(program_id)
        if program is None or program.school_id != tenant_id:
            return Failure(
                code="VALIDATION",
                message=f"Program {program_id} not found in tenant",
            )
        level = self._levels.get_by_id(level_id)
        if level is None or level.school_id != tenant_id:
            return Failure(
                code="VALIDATION",
                message=f"Level {level_id} not found in tenant",
            )
        # ADR-044 Phase 1 (Q2): Level → Curriculum → Program resolution.
        curriculum = self._curricula.get_by_id(level.curriculum_id)
        if curriculum is None or curriculum.school_id != tenant_id:
            return Failure(
                code="VALIDATION",
                message=f"Curriculum {level.curriculum_id} not found in tenant",
            )
        if curriculum.program_id != program_id:
            return Failure(
                code="VALIDATION",
                message=(
                    f"Level {level_id} does not belong to program {program_id} "
                    "(level↔program consistency via curriculum)"
                ),
            )
        return None


class CreateGroupHandler(
    CommandHandler[CreateGroupCommand, Result[GroupDTO, Failure]]
):
    def __init__(
        self,
        repository: GroupRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        validator: _ReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

    def handle(self, command: CreateGroupCommand) -> Result[GroupDTO, Failure]:
        failure = self._validator.validate(
            command.tenant_id,
            command.subject_id,
            command.program_id,
            command.level_id,
        )
        if failure is not None:
            return Result.failure(failure)
        if self._repository.exists_code(command.tenant_id, command.code):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Group code '{command.code}' already exists in tenant"
                    ),
                )
            )
        try:
            group = Group.create(
                tenant_id=command.tenant_id,
                subject_id=command.subject_id,
                program_id=command.program_id,
                level_id=command.level_id,
                code=command.code,
                name=command.name,
                branch=command.branch,
                min_capacity=command.min_capacity,
                max_capacity=command.max_capacity,
            )
        except InvalidGroupConfigurationError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.add(group)
        self._uow.commit()
        self._event_publisher.publish_many(group.pull_events())
        return Result.success(_to_dto(group))


class UpdateGroupHandler(
    CommandHandler[UpdateGroupCommand, Result[GroupDTO, Failure]]
):
    def __init__(
        self,
        repository: GroupRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        validator: _ReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

    def handle(self, command: UpdateGroupCommand) -> Result[GroupDTO, Failure]:
        group = self._repository.get_by_id(command.group_id)
        if group is None:
            return Result.failure(_not_found(command.group_id))
        changes = dict(command.changes)
        # Status changes route through the lifecycle matrix (ADR-030 §5 —
        # PUT parity preserved: status remains a PUT field).
        status_value = changes.pop("status", None)
        if "code" in changes:
            existing = self._repository.get_by_code(
                group.tenant_id, changes["code"]
            )
            if existing is not None and existing.id != group.id:
                return Result.failure(
                    Failure(
                        code="CONFLICT",
                        message=(
                            f"Group code '{changes['code']}' already exists "
                            "in tenant"
                        ),
                    )
                )
        if any(
            field in changes for field in ("subject_id", "program_id", "level_id")
        ):
            failure = self._validator.validate(
                group.tenant_id,
                changes.get("subject_id", group.subject_id),
                changes.get("program_id", group.program_id),
                changes.get("level_id", group.level_id),
            )
            if failure is not None:
                return Result.failure(failure)
        try:
            group.apply_update(changes)
            if status_value is not None:
                group.transition(GroupStatus(status_value))
        except (InvalidGroupStateError, InvalidGroupConfigurationError) as e:
            return Result.failure(_handle_domain_error(e))
        except ValueError as e:
            return Result.failure(Failure(code="VALIDATION", message=str(e)))
        self._repository.update(group)
        self._uow.commit()
        self._event_publisher.publish_many(group.pull_events())
        return Result.success(_to_dto(group))


class TransitionGroupHandler(
    CommandHandler[TransitionGroupCommand, Result[GroupDTO, Failure]]
):
    def __init__(
        self,
        repository: GroupRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: TransitionGroupCommand,
    ) -> Result[GroupDTO, Failure]:
        group = self._repository.get_by_id(command.group_id)
        if group is None:
            return Result.failure(_not_found(command.group_id))
        try:
            group.transition(GroupStatus(command.target_status))
        except (InvalidGroupStateError, ValueError) as e:
            return Result.failure(
                Failure(code="INVALID_STATE", message=str(e))
            )
        self._repository.update(group)
        self._uow.commit()
        self._event_publisher.publish_many(group.pull_events())
        return Result.success(_to_dto(group))


class DeleteGroupHandler(
    CommandHandler[DeleteGroupCommand, Result[GroupDTO, Failure]]
):
    def __init__(
        self,
        repository: GroupRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(self, command: DeleteGroupCommand) -> Result[GroupDTO, Failure]:
        group = self._repository.get_by_id(command.group_id)
        if group is None:
            return Result.failure(_not_found(command.group_id))
        try:
            group.mark_deleted()  # PLANNING-only (ADR-030 §5)
        except InvalidGroupStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.remove(group)  # reference guard -> ConflictError
        self._uow.commit()
        self._event_publisher.publish_many(group.pull_events())
        return Result.success(_to_dto(group))


class GetGroupByIdHandler(
    QueryHandler[GetGroupByIdQuery, Result[GroupDTO, Failure]]
):
    def __init__(self, repository: GroupRepository) -> None:
        self._repository = repository

    def handle(self, query: GetGroupByIdQuery) -> Result[GroupDTO, Failure]:
        group = self._repository.get_by_id(query.group_id)
        if group is None:
            return Result.failure(_not_found(query.group_id))
        return Result.success(_to_dto(group))


class ListGroupsHandler(
    QueryHandler[ListGroupsQuery, Result[list[GroupDTO], Failure]]
):
    def __init__(self, repository: GroupRepository) -> None:
        self._repository = repository

    def handle(self, query: ListGroupsQuery) -> Result[list[GroupDTO], Failure]:
        groups = self._repository.list_all()
        return Result.success([_to_dto(g) for g in groups])
