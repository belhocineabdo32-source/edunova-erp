from __future__ import annotations

from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.program.commands import (
    CreateLevelCommand,
    CreateProgramCommand,
    DeleteLevelCommand,
    DeleteProgramCommand,
    UpdateLevelCommand,
    UpdateProgramCommand,
)
from app.application.program.dtos import LevelDTO, ProgramDTO
from app.application.program.queries import (
    GetLevelByIdQuery,
    GetProgramByIdQuery,
    ListLevelsQuery,
    ListProgramsQuery,
)
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.program.entities.level import Level
from app.domains.program.entities.program import Program
from app.domains.program.exceptions import (
    InvalidLevelConfigurationError,
    InvalidProgramConfigurationError,
)
from app.domains.program.repositories import LevelRepository, ProgramRepository
from app.domains.shared.result import Failure, Result
from app.repositories.program_repository import (
    ProgramRepository as LegacyProgramRepository,
)

# Legacy relationship-validation parity (ADR-031 §5 — create/update guards).
# The legacy ProgramRepository is used read-only (same-tenant existence
# checks); single-writer discipline retained until cut-over (ADR-031 §10).


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(
        e, (InvalidProgramConfigurationError, InvalidLevelConfigurationError)
    ):
        return Failure(code="VALIDATION", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


def _not_found(entity: str, entity_id: object) -> Failure:
    return Failure(
        code="NOT_FOUND", message=f"{entity} {entity_id} not found",
    )


def _program_dto(program: Program) -> ProgramDTO:
    return ProgramDTO(
        id=str(program.id),
        tenant_id=program.tenant_id,
        code=program.code.value,
        name=program.name,
        description=program.description,
        display_order=program.display_order,
        is_active=program.is_active,
        version=program.version,
        created_at=program.created_at,
        created_by=program.created_by,
        updated_at=program.updated_at,
        updated_by=program.updated_by,
    )


def _level_dto(level: Level) -> LevelDTO:
    return LevelDTO(
        id=str(level.id),
        tenant_id=level.tenant_id,
        program_id=level.program_id,
        code=level.code.value,
        name=level.name,
        description=level.description,
        display_order=level.display_order,
        is_active=level.is_active,
        version=level.version,
        created_at=level.created_at,
        created_by=level.created_by,
        updated_at=level.updated_at,
        updated_by=level.updated_by,
    )


class _ProgramReferenceValidator:
    """Legacy-parity existence check (ADR-031 §5 Create/UpdateProgram) — the
    duplicate-code check is per-tenant (uq_program_code_per_school)."""

    def __init__(self, programs: ProgramRepository) -> None:
        self._programs = programs

    def code_taken(self, tenant_id: str, code: str, exclude_id: str | None) -> bool:
        existing = self._programs.get_by_code(tenant_id, code)
        return existing is not None and (exclude_id is None or existing.id != exclude_id)


class _LevelReferenceValidator:
    """Legacy LevelService parity (ADR-031 §4.3 invariant 3): the parent
    program must exist in the same tenant."""

    def __init__(self, programs: LegacyProgramRepository) -> None:
        self._programs = programs

    def validate(self, tenant_id: str, program_id: str) -> Failure | None:
        program = self._programs.get_by_id(program_id)
        if program is None or program.school_id != tenant_id:
            return Failure(
                code="VALIDATION",
                message=f"Program {program_id} not found in tenant",
            )
        return None


class CreateProgramHandler(
    CommandHandler[CreateProgramCommand, Result[ProgramDTO, Failure]]
):
    def __init__(
        self,
        repository: ProgramRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        validator: _ProgramReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

    def handle(
        self, command: CreateProgramCommand,
    ) -> Result[ProgramDTO, Failure]:
        if self._validator.code_taken(command.tenant_id, command.code, None):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Program code '{command.code}' already exists in tenant"
                    ),
                )
            )
        try:
            program = Program.create(
                tenant_id=command.tenant_id,
                code=command.code,
                name=command.name,
                description=command.description,
                display_order=command.display_order,
                is_active=command.is_active,
            )
        except ValueError as e:
            return Result.failure(Failure(code="VALIDATION", message=str(e)))
        self._repository.add(program)
        self._uow.commit()
        self._event_publisher.publish_many(program.pull_events())
        return Result.success(_program_dto(program))


class UpdateProgramHandler(
    CommandHandler[UpdateProgramCommand, Result[ProgramDTO, Failure]]
):
    def __init__(
        self,
        repository: ProgramRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        validator: _ProgramReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

    def handle(
        self, command: UpdateProgramCommand,
    ) -> Result[ProgramDTO, Failure]:
        program = self._repository.get_by_id(command.program_id)
        if program is None:
            return Result.failure(_not_found("Program", command.program_id))
        changes = dict(command.changes)
        if "code" in changes and self._validator.code_taken(
            program.tenant_id, changes["code"], str(program.id)
        ):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Program code '{changes['code']}' already exists "
                        "in tenant"
                    ),
                )
            )
        try:
            program.apply_update(changes)
        except (InvalidProgramConfigurationError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(program)
        self._uow.commit()
        self._event_publisher.publish_many(program.pull_events())
        return Result.success(_program_dto(program))


class DeleteProgramHandler(
    CommandHandler[DeleteProgramCommand, Result[ProgramDTO, Failure]]
):
    def __init__(
        self,
        repository: ProgramRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: DeleteProgramCommand,
    ) -> Result[ProgramDTO, Failure]:
        program = self._repository.get_by_id(command.program_id)
        if program is None:
            return Result.failure(_not_found("Program", command.program_id))
        program.mark_deleted()
        self._repository.remove(program)  # reference guard -> ConflictError
        self._uow.commit()
        self._event_publisher.publish_many(program.pull_events())
        return Result.success(_program_dto(program))


class CreateLevelHandler(
    CommandHandler[CreateLevelCommand, Result[LevelDTO, Failure]]
):
    def __init__(
        self,
        repository: LevelRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        validator: _LevelReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

    def handle(self, command: CreateLevelCommand) -> Result[LevelDTO, Failure]:
        failure = self._validator.validate(command.tenant_id, command.program_id)
        if failure is not None:
            return Result.failure(failure)
        if self._repository.exists_code(command.program_id, command.code):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Level code '{command.code}' already exists in "
                        "program"
                    ),
                )
            )
        try:
            level = Level.create(
                tenant_id=command.tenant_id,
                program_id=command.program_id,
                code=command.code,
                name=command.name,
                description=command.description,
                display_order=command.display_order,
                is_active=command.is_active,
            )
        except ValueError as e:
            return Result.failure(Failure(code="VALIDATION", message=str(e)))
        self._repository.add(level)
        self._uow.commit()
        self._event_publisher.publish_many(level.pull_events())
        return Result.success(_level_dto(level))


class UpdateLevelHandler(
    CommandHandler[UpdateLevelCommand, Result[LevelDTO, Failure]]
):
    def __init__(
        self,
        repository: LevelRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        validator: _LevelReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

    def handle(self, command: UpdateLevelCommand) -> Result[LevelDTO, Failure]:
        level = self._repository.get_by_id(command.level_id)
        if level is None:
            return Result.failure(_not_found("Level", command.level_id))
        changes = dict(command.changes)
        next_program_id = changes.get("program_id", level.program_id)
        if "program_id" in changes or "code" in changes:
            failure = self._validator.validate(level.tenant_id, next_program_id)
            if failure is not None:
                return Result.failure(failure)
            existing = self._repository.get_by_code(
                next_program_id, changes.get("code", level.code.value)
            )
            if existing is not None and existing.id != level.id:
                return Result.failure(
                    Failure(
                        code="CONFLICT",
                        message=(
                            f"Level code '{changes.get('code', level.code.value)}' "
                            "already exists in program"
                        ),
                    )
                )
        try:
            level.apply_update(changes)
        except (InvalidLevelConfigurationError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(level)
        self._uow.commit()
        self._event_publisher.publish_many(level.pull_events())
        return Result.success(_level_dto(level))


class DeleteLevelHandler(
    CommandHandler[DeleteLevelCommand, Result[LevelDTO, Failure]]
):
    def __init__(
        self,
        repository: LevelRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(self, command: DeleteLevelCommand) -> Result[LevelDTO, Failure]:
        level = self._repository.get_by_id(command.level_id)
        if level is None:
            return Result.failure(_not_found("Level", command.level_id))
        level.mark_deleted()
        self._repository.remove(level)  # reference guard -> ConflictError
        self._uow.commit()
        self._event_publisher.publish_many(level.pull_events())
        return Result.success(_level_dto(level))


class GetProgramByIdHandler(
    QueryHandler[GetProgramByIdQuery, Result[ProgramDTO, Failure]]
):
    def __init__(self, repository: ProgramRepository) -> None:
        self._repository = repository

    def handle(self, query: GetProgramByIdQuery) -> Result[ProgramDTO, Failure]:
        program = self._repository.get_by_id(query.program_id)
        if program is None:
            return Result.failure(_not_found("Program", query.program_id))
        return Result.success(_program_dto(program))


class ListProgramsHandler(
    QueryHandler[ListProgramsQuery, Result[list[ProgramDTO], Failure]]
):
    def __init__(self, repository: ProgramRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListProgramsQuery,
    ) -> Result[list[ProgramDTO], Failure]:
        programs = self._repository.list_all()
        return Result.success([_program_dto(p) for p in programs])


class GetLevelByIdHandler(
    QueryHandler[GetLevelByIdQuery, Result[LevelDTO, Failure]]
):
    def __init__(self, repository: LevelRepository) -> None:
        self._repository = repository

    def handle(self, query: GetLevelByIdQuery) -> Result[LevelDTO, Failure]:
        level = self._repository.get_by_id(query.level_id)
        if level is None:
            return Result.failure(_not_found("Level", query.level_id))
        return Result.success(_level_dto(level))


class ListLevelsHandler(
    QueryHandler[ListLevelsQuery, Result[list[LevelDTO], Failure]]
):
    def __init__(self, repository: LevelRepository) -> None:
        self._repository = repository

    def handle(self, query: ListLevelsQuery) -> Result[list[LevelDTO], Failure]:
        levels = self._repository.list_all()
        return Result.success([_level_dto(lvl) for lvl in levels])