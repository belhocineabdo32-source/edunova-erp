from __future__ import annotations

from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.program.commands import (
    CreateCurriculumCommand,
    CreateLevelCommand,
    CreateProgramCommand,
    CreateScopeCommand,
    DeleteCurriculumCommand,
    DeleteLevelCommand,
    DeleteProgramCommand,
    DeleteScopeCommand,
    UpdateCurriculumCommand,
    UpdateLevelCommand,
    UpdateProgramCommand,
    UpdateScopeCommand,
)
from app.application.program.dtos import (
    CurriculumDTO,
    LevelDTO,
    ProgramDTO,
    ScopeDTO,
)
from app.application.program.queries import (
    GetCurriculumByIdQuery,
    GetLevelByIdQuery,
    GetProgramByIdQuery,
    GetScopeByIdQuery,
    ListCurriculaQuery,
    ListLevelsQuery,
    ListProgramsQuery,
    ListScopesQuery,
)
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.program.entities.curriculum import Curriculum
from app.domains.program.entities.level import Level
from app.domains.program.entities.program import Program
from app.domains.program.entities.scope import Scope
from app.domains.program.exceptions import (
    InvalidCurriculumConfigurationError,
    InvalidLevelConfigurationError,
    InvalidProgramConfigurationError,
    InvalidScopeConfigurationError,
)
from app.domains.program.identifiers import LevelId
from app.domains.program.repositories import (
    CurriculumRepository,
    LevelRepository,
    ProgramRepository,
    ScopeRepository,
)
from app.domains.shared.result import Failure, Result
from app.repositories.curriculum_repository import (
    CurriculumRepository as LegacyCurriculumRepository,
)
from app.repositories.program_repository import (
    ProgramRepository as LegacyProgramRepository,
)
from app.repositories.subject_repository import (
    SubjectRepository as LegacySubjectRepository,
)

# Parent-relationship validation parity (ADR-031 §5 create/update guards +
# ADR-044 Phase 1 Q1/Q2/Q3). The legacy repositories are used read-only
# (same-tenant existence checks); single-writer discipline retained.


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(
        e,
        (
            InvalidProgramConfigurationError,
            InvalidLevelConfigurationError,
            InvalidCurriculumConfigurationError,
            InvalidScopeConfigurationError,
        ),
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
        requires_placement_test=program.requires_placement_test,
        subject_id=program.subject_id,
        created_at=program.created_at,
        created_by=program.created_by,
        updated_at=program.updated_at,
        updated_by=program.updated_by,
    )


def _curriculum_dto(curriculum: Curriculum) -> CurriculumDTO:
    return CurriculumDTO(
        id=str(curriculum.id),
        tenant_id=curriculum.tenant_id,
        program_id=curriculum.program_id,
        code=curriculum.code.value,
        name=curriculum.name,
        description=curriculum.description,
        display_order=curriculum.display_order,
        is_active=curriculum.is_active,
        version=curriculum.version,
        created_at=curriculum.created_at,
        created_by=curriculum.created_by,
        updated_at=curriculum.updated_at,
        updated_by=curriculum.updated_by,
    )


def _level_dto(level: Level) -> LevelDTO:
    return LevelDTO(
        id=str(level.id),
        tenant_id=level.tenant_id,
        curriculum_id=level.curriculum_id,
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


def _scope_dto(scope: Scope) -> ScopeDTO:
    return ScopeDTO(
        id=str(scope.id),
        tenant_id=scope.tenant_id,
        level_id=scope.level_id,
        code=scope.code.value,
        name=scope.name,
        description=scope.description,
        display_order=scope.display_order,
        is_active=scope.is_active,
        version=scope.version,
        created_at=scope.created_at,
        created_by=scope.created_by,
        updated_at=scope.updated_at,
        updated_by=scope.updated_by,
    )


class _ProgramReferenceValidator:
    """Legacy-parity existence check (ADR-031 §5 Create/UpdateProgram) — the
    duplicate-code check is per-tenant (uq_program_code_per_school).

    R-2.2 adds the Subject reference check. ``subjects`` is a **required**
    dependency, not an optional one: a validator that could be constructed
    without it would silently accept a cross-tenant ``subject_id``, which is
    precisely the tenant-safety property this repair has to hold. The legacy
    ``SubjectRepository`` is read-only here (ADR-036 R-4 — Program is a
    reference consumer of ``subjects``, never its writer), mirroring how Group
    validates its own ``subject_id`` (ADR-030 §4 invariant 3)."""

    def __init__(
        self,
        programs: ProgramRepository,
        subjects: LegacySubjectRepository,
    ) -> None:
        self._programs = programs
        self._subjects = subjects

    def code_taken(self, tenant_id: str, code: str, exclude_id: str | None) -> bool:
        existing = self._programs.get_by_code(tenant_id, code)
        return existing is not None and (exclude_id is None or existing.id != exclude_id)

    def validate_subject(
        self, tenant_id: str, subject_id: str | None,
    ) -> Failure | None:
        """``None`` is valid and is not probed — "no Subject recorded" is a
        legitimate state (R-2.2), and the two programs whose Subject is not
        authoritatively recorded rely on it. A supplied id must resolve to a
        Subject in the SAME tenant; a cross-tenant id reads as absent, so the
        message deliberately does not distinguish the two cases."""
        if subject_id is None:
            return None
        subject = self._subjects.get_by_id(subject_id)
        if subject is None or subject.school_id != tenant_id:
            return Failure(
                code="VALIDATION",
                message=f"Subject {subject_id} not found in tenant",
            )
        return None


class _CurriculumReferenceValidator:
    """ADR-044 Phase 1 (Q1): the parent program must exist in the same
    tenant. Duplicate-code check is per-program
    (uq_curriculum_code_per_program)."""

    def __init__(self, programs: LegacyProgramRepository) -> None:
        self._programs = programs

    def validate(
        self, tenant_id: str, program_id: str,
    ) -> Failure | None:
        program = self._programs.get_by_id(program_id)
        if program is None or program.school_id != tenant_id:
            return Failure(
                code="VALIDATION",
                message=f"Program {program_id} not found in tenant",
            )
        return None


class _LevelReferenceValidator:
    """ADR-044 Phase 1 (Q2) — LevelService-parity existence check: the parent
    CURRICULUM must exist in the same tenant (supersedes ADR-031 §4.3
    parent-program check)."""

    def __init__(self, curricula: LegacyCurriculumRepository) -> None:
        self._curricula = curricula

    def validate(
        self, tenant_id: str, curriculum_id: str,
    ) -> Failure | None:
        curriculum = self._curricula.get_by_id(curriculum_id)
        if curriculum is None or curriculum.school_id != tenant_id:
            return Failure(
                code="VALIDATION",
                message=f"Curriculum {curriculum_id} not found in tenant",
            )
        return None


class _ScopeReferenceValidator:
    """ADR-044 Phase 1 (Q3): the parent LEVEL must exist in the same
    tenant (tenant-scoped repository — cross-tenant parents fail the check)."""

    def __init__(self, levels: LevelRepository) -> None:
        self._levels = levels

    def validate(self, tenant_id: str, level_id: str) -> Failure | None:
        level = self._levels.get_by_id(LevelId(level_id))
        if level is None:
            return Failure(
                code="VALIDATION",
                message=f"Level {level_id} not found in tenant",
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
        # R-2.2: same-tenant Subject existence, checked before the aggregate is
        # built so a bad reference never reaches the repository.
        subject_failure = self._validator.validate_subject(
            command.tenant_id, command.subject_id
        )
        if subject_failure is not None:
            return Result.failure(subject_failure)
        try:
            program = Program.create(
                tenant_id=command.tenant_id,
                code=command.code,
                name=command.name,
                description=command.description,
                display_order=command.display_order,
                is_active=command.is_active,
                requires_placement_test=command.requires_placement_test,
                subject_id=command.subject_id,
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
        # R-2.2: only probed when the caller actually supplies the field, so an
        # unrelated PUT (e.g. renaming) never re-validates a stored reference.
        if "subject_id" in changes:
            subject_failure = self._validator.validate_subject(
                program.tenant_id, changes["subject_id"]
            )
            if subject_failure is not None:
                return Result.failure(subject_failure)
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


class CreateCurriculumHandler(
    CommandHandler[CreateCurriculumCommand, Result[CurriculumDTO, Failure]]
):
    def __init__(
        self,
        repository: CurriculumRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        validator: _CurriculumReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

    def handle(
        self, command: CreateCurriculumCommand,
    ) -> Result[CurriculumDTO, Failure]:
        failure = self._validator.validate(
            command.tenant_id, command.program_id,
        )
        if failure is not None:
            return Result.failure(failure)
        if self._repository.exists_code(
            command.tenant_id, command.program_id, command.code,
        ):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Curriculum code '{command.code}' already exists "
                        "in program"
                    ),
                )
            )
        try:
            curriculum = Curriculum.create(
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
        self._repository.add(curriculum)
        self._uow.commit()
        self._event_publisher.publish_many(curriculum.pull_events())
        return Result.success(_curriculum_dto(curriculum))


class UpdateCurriculumHandler(
    CommandHandler[UpdateCurriculumCommand, Result[CurriculumDTO, Failure]]
):
    def __init__(
        self,
        repository: CurriculumRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        validator: _CurriculumReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

    def handle(
        self, command: UpdateCurriculumCommand,
    ) -> Result[CurriculumDTO, Failure]:
        curriculum = self._repository.get_by_id(command.curriculum_id)
        if curriculum is None:
            return Result.failure(
                _not_found("Curriculum", command.curriculum_id),
            )
        changes = dict(command.changes)
        if "code" in changes:
            existing = self._repository.get_by_code(
                curriculum.tenant_id,
                curriculum.program_id,
                changes["code"],
            )
            if existing is not None and existing.id != curriculum.id:
                return Result.failure(
                    Failure(
                        code="CONFLICT",
                        message=(
                            f"Curriculum code '{changes['code']}' already "
                            "exists in program"
                        ),
                    )
                )
        try:
            curriculum.apply_update(changes)
        except (InvalidCurriculumConfigurationError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(curriculum)
        self._uow.commit()
        self._event_publisher.publish_many(curriculum.pull_events())
        return Result.success(_curriculum_dto(curriculum))


class DeleteCurriculumHandler(
    CommandHandler[DeleteCurriculumCommand, Result[CurriculumDTO, Failure]]
):
    def __init__(
        self,
        repository: CurriculumRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: DeleteCurriculumCommand,
    ) -> Result[CurriculumDTO, Failure]:
        curriculum = self._repository.get_by_id(command.curriculum_id)
        if curriculum is None:
            return Result.failure(
                _not_found("Curriculum", command.curriculum_id),
            )
        curriculum.mark_deleted()
        self._repository.remove(curriculum)  # reference guard -> ConflictError
        self._uow.commit()
        self._event_publisher.publish_many(curriculum.pull_events())
        return Result.success(_curriculum_dto(curriculum))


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
        failure = self._validator.validate(
            command.tenant_id, command.curriculum_id,
        )
        if failure is not None:
            return Result.failure(failure)
        if self._repository.exists_code(command.curriculum_id, command.code):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Level code '{command.code}' already exists in "
                        "curriculum"
                    ),
                )
            )
        try:
            level = Level.create(
                tenant_id=command.tenant_id,
                curriculum_id=command.curriculum_id,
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
        next_curriculum_id = changes.get(
            "curriculum_id", level.curriculum_id,
        )
        if "curriculum_id" in changes or "code" in changes:
            failure = self._validator.validate(
                level.tenant_id, next_curriculum_id,
            )
            if failure is not None:
                return Result.failure(failure)
            existing = self._repository.get_by_code(
                next_curriculum_id,
                changes.get("code", level.code.value),
            )
            if existing is not None and existing.id != level.id:
                return Result.failure(
                    Failure(
                        code="CONFLICT",
                        message=(
                            f"Level code '{changes.get('code', level.code.value)}' "
                            "already exists in curriculum"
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


class CreateScopeHandler(
    CommandHandler[CreateScopeCommand, Result[ScopeDTO, Failure]]
):
    def __init__(
        self,
        repository: ScopeRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        validator: _ScopeReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

    def handle(self, command: CreateScopeCommand) -> Result[ScopeDTO, Failure]:
        failure = self._validator.validate(command.tenant_id, command.level_id)
        if failure is not None:
            return Result.failure(failure)
        if self._repository.exists_code(command.level_id, command.code):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Scope code '{command.code}' already exists in level"
                    ),
                )
            )
        try:
            scope = Scope.create(
                tenant_id=command.tenant_id,
                level_id=command.level_id,
                code=command.code,
                name=command.name,
                description=command.description,
                display_order=command.display_order,
                is_active=command.is_active,
            )
        except ValueError as e:
            return Result.failure(Failure(code="VALIDATION", message=str(e)))
        self._repository.add(scope)
        self._uow.commit()
        self._event_publisher.publish_many(scope.pull_events())
        return Result.success(_scope_dto(scope))


class UpdateScopeHandler(
    CommandHandler[UpdateScopeCommand, Result[ScopeDTO, Failure]]
):
    def __init__(
        self,
        repository: ScopeRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        validator: _ScopeReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

    def handle(self, command: UpdateScopeCommand) -> Result[ScopeDTO, Failure]:
        scope = self._repository.get_by_id(command.scope_id)
        if scope is None:
            return Result.failure(_not_found("Scope", command.scope_id))
        changes = dict(command.changes)
        if "level_id" in changes or "code" in changes:
            next_level_id = changes.get("level_id", scope.level_id)
            failure = self._validator.validate(scope.tenant_id, next_level_id)
            if failure is not None:
                return Result.failure(failure)
            existing = self._repository.get_by_code(
                next_level_id, changes.get("code", scope.code.value),
            )
            if existing is not None and existing.id != scope.id:
                return Result.failure(
                    Failure(
                        code="CONFLICT",
                        message=(
                            f"Scope code '{changes.get('code', scope.code.value)}' "
                            "already exists in level"
                        ),
                    )
                )
        try:
            scope.apply_update(changes)
        except (InvalidScopeConfigurationError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(scope)
        self._uow.commit()
        self._event_publisher.publish_many(scope.pull_events())
        return Result.success(_scope_dto(scope))


class DeleteScopeHandler(
    CommandHandler[DeleteScopeCommand, Result[ScopeDTO, Failure]]
):
    def __init__(
        self,
        repository: ScopeRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(self, command: DeleteScopeCommand) -> Result[ScopeDTO, Failure]:
        scope = self._repository.get_by_id(command.scope_id)
        if scope is None:
            return Result.failure(_not_found("Scope", command.scope_id))
        scope.mark_deleted()
        self._repository.remove(scope)  # no children — no reference gate
        self._uow.commit()
        self._event_publisher.publish_many(scope.pull_events())
        return Result.success(_scope_dto(scope))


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


class GetCurriculumByIdHandler(
    QueryHandler[GetCurriculumByIdQuery, Result[CurriculumDTO, Failure]]
):
    def __init__(self, repository: CurriculumRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetCurriculumByIdQuery,
    ) -> Result[CurriculumDTO, Failure]:
        curriculum = self._repository.get_by_id(query.curriculum_id)
        if curriculum is None:
            return Result.failure(
                _not_found("Curriculum", query.curriculum_id),
            )
        return Result.success(_curriculum_dto(curriculum))


class ListCurriculaHandler(
    QueryHandler[ListCurriculaQuery, Result[list[CurriculumDTO], Failure]]
):
    def __init__(self, repository: CurriculumRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListCurriculaQuery,
    ) -> Result[list[CurriculumDTO], Failure]:
        if query.program_id is not None:
            curricula = self._repository.list_by_program(
                self._repository.tenant_scope_required(),
                query.program_id,
            )
        else:
            curricula = self._repository.list_all()
        return Result.success([_curriculum_dto(c) for c in curricula])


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
        if query.curriculum_id is not None:
            levels = self._repository.list_by_curriculum(
                self._repository.tenant_scope_required(),
                query.curriculum_id,
            )
        else:
            levels = self._repository.list_all()
        return Result.success([_level_dto(lvl) for lvl in levels])


class GetScopeByIdHandler(
    QueryHandler[GetScopeByIdQuery, Result[ScopeDTO, Failure]]
):
    def __init__(self, repository: ScopeRepository) -> None:
        self._repository = repository

    def handle(self, query: GetScopeByIdQuery) -> Result[ScopeDTO, Failure]:
        scope = self._repository.get_by_id(query.scope_id)
        if scope is None:
            return Result.failure(_not_found("Scope", query.scope_id))
        return Result.success(_scope_dto(scope))


class ListScopesHandler(
    QueryHandler[ListScopesQuery, Result[list[ScopeDTO], Failure]]
):
    def __init__(self, repository: ScopeRepository) -> None:
        self._repository = repository

    def handle(self, query: ListScopesQuery) -> Result[list[ScopeDTO], Failure]:
        if query.level_id is not None:
            scopes = self._repository.list_by_level(
                self._repository.tenant_scope_required(),
                query.level_id,
            )
        else:
            scopes = self._repository.list_all()
        return Result.success([_scope_dto(s) for s in scopes])
