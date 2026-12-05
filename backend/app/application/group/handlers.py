from __future__ import annotations

from datetime import datetime

from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.group.commands import (
    CreateGroupCommand,
    DeleteGroupCommand,
    TransitionGroupCommand,
    UpdateGroupCommand,
)
from app.application.group.dtos import GroupDTO, GroupOccupancyDTO
from app.application.group.queries import (
    GetGroupByIdQuery,
    GetGroupOccupancyQuery,
    ListGroupsQuery,
)
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.enrollment.repositories import GroupOccupancyRepository
from app.domains.group.entities.group import Group
from app.domains.group.exceptions import (
    InvalidGroupConfigurationError,
    InvalidGroupStateError,
)
from app.domains.group.repositories import GroupRepository
from app.domains.group.value_objects.group_status import GroupStatus
from app.domains.shared.result import Failure, Result
from app.infrastructure.persistence.program.book_repositories import (
    SqlAlchemyBookPackageRepository,
)

# Legacy relationship-validation parity (ADR-030 §4 invariant 3). The legacy
# repositories are used read-only (same-tenant checks) — no business logic in
# routers, no domain-layer coupling.
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.subject_repository import SubjectRepository

# RATIFIED canonical Educational Segments (2026-08-18) — K/T/S/GA; the
# taxonomy is canonical and NOT tenant-configurable.
_CANONICAL_SEGMENTS = frozenset({"K", "T", "S", "GA"})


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
        book_package_id=group.book_package_id,
        code=group.code,
        segment=group.segment,
        legacy_source_code=group.legacy_source_code,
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
    """D2 academic-depth validation.

    Subject is always required. Program and Level are optional, but the real
    hierarchy is still enforced when present:

    * a Program must exist in the tenant and may not belong to a different
      recorded Subject;
    * a Level requires its Program, must exist in the tenant, and must resolve
      Level -> Curriculum -> Program consistently.

    A Program whose ``subject_id`` is NULL remains usable under an explicitly
    chosen Subject (R-2/D1 held-program behavior); NULL is never treated as
    membership of every Subject and no mapping is inferred.
    """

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

    def validate(
        self,
        tenant_id: str,
        subject_id: str,
        program_id: str | None,
        level_id: str | None,
    ) -> Failure | None:
        subject = self._subjects.get_by_id(subject_id)
        if subject is None or subject.school_id != tenant_id:
            return Failure(
                code="VALIDATION",
                message=f"Subject {subject_id} not found in tenant",
            )

        if program_id is not None:
            program = self._programs.get_by_id(program_id)
            if program is None or program.school_id != tenant_id:
                return Failure(
                    code="VALIDATION",
                    message=f"Program {program_id} not found in tenant",
                )
            recorded_subject_id = getattr(program, "subject_id", None)
            if recorded_subject_id is not None and recorded_subject_id != subject_id:
                return Failure(
                    code="VALIDATION",
                    message=(
                        f"Program {program_id} does not belong to subject "
                        f"{subject_id}"
                    ),
                )

        if level_id is None:
            return None

        if program_id is None:
            return Failure(
                code="VALIDATION",
                message="Level requires a Program",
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

    def validate_book_package(
        self,
        tenant_id: str,
        book_package_id: str | None,
        level_id: str | None,
    ) -> Failure | None:
        """S4 (F-DP-03) — the assigned package must exist in the tenant.

        When the group has a Level, the package's current version must
        belong to that same Level (Q6/Q5 consistency). The assignment is
        the logical package (``entity_id``), so any version row of that
        entity proves existence.
        """
        if book_package_id is None:
            return None
        packages = SqlAlchemyBookPackageRepository(
            self._db, tenant_id=tenant_id
        )
        versions = packages.list_versions(tenant_id, book_package_id)
        if not versions:
            return Failure(
                code="VALIDATION",
                message=(
                    f"Book package {book_package_id} not found in tenant"
                ),
            )
        if level_id is not None:
            current = packages.get_current(
                tenant_id, book_package_id, datetime.now().date()
            )
            reference = current or max(
                versions, key=lambda v: v.effective_from
            )
            if reference.level_id != level_id:
                return Failure(
                    code="VALIDATION",
                    message=(
                        f"Book package {book_package_id} does not belong to "
                        f"the group's level {level_id}"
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
        failure = self._validator.validate_book_package(
            command.tenant_id,
            command.book_package_id,
            command.level_id,
        )
        if failure is not None:
            return Result.failure(failure)
        if command.segment is not None and command.segment not in _CANONICAL_SEGMENTS:
            return Result.failure(
                Failure(
                    code="VALIDATION",
                    message=(
                        f"Educational Segment must be one of "
                        f"{sorted(_CANONICAL_SEGMENTS)}, got {command.segment!r}"
                    ),
                )
            )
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
                book_package_id=command.book_package_id,
                code=command.code,
                segment=command.segment,
                legacy_source_code=command.legacy_source_code,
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
        # RATIFIED identifier system — the operational group code and the
        # canonical Educational Segment are IMMUTABLE: a material identity
        # change must archive the old group and create a new one.
        if group.segment is not None and "code" in changes:
            if changes["code"] != group.code:
                return Result.failure(
                    Failure(
                        code="VALIDATION",
                        message=(
                            "Operational group code is immutable — archive "
                            "this group and create a new one for a material "
                            "identity change"
                        ),
                    )
                )
            del changes["code"]
        if "segment" in changes and changes["segment"] != group.segment:
            return Result.failure(
                Failure(
                    code="VALIDATION",
                    message=(
                        "Educational Segment is immutable — archive this "
                        "group and create a new one to change its segment"
                    ),
                )
            )
        # segment immutability enforced above; never forwarded to apply_update.
        changes.pop("segment", None)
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
        if "book_package_id" in changes:
            failure = self._validator.validate_book_package(
                group.tenant_id,
                changes["book_package_id"],
                changes.get("level_id", group.level_id),
            )
            if failure is not None:
                return Result.failure(failure)
        elif "level_id" in changes and group.book_package_id is not None:
            # S4 — a package belongs to one level: moving the group to a
            # different level must clear or replace the assignment in the
            # same update, never leave a stale cross-level package.
            failure = self._validator.validate_book_package(
                group.tenant_id,
                group.book_package_id,
                changes["level_id"],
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


class GetGroupOccupancyHandler(
    QueryHandler[GetGroupOccupancyQuery, Result[GroupOccupancyDTO, Failure]]
):
    """CAP-04 — reads the occupied-seat count for one group (OD-G7).

    Two collaborators, both read-only: the Group repository answers whether the
    group exists in this tenant (so an unknown id is a ``NOT_FOUND`` failure
    rather than a bare ``0``), and the Enrollment bounded context's
    ``GroupOccupancyRepository`` port answers the count. The count itself is
    computed by SQL in the adapter — this handler never loads enrollments and
    never counts them in Python.

    Nothing about capacity happens here: ``min_capacity``/``max_capacity`` are
    not read, not compared, and not returned.
    """

    def __init__(
        self,
        repository: GroupRepository,
        occupancy: GroupOccupancyRepository,
    ) -> None:
        self._repository = repository
        self._occupancy = occupancy

    def handle(
        self, query: GetGroupOccupancyQuery,
    ) -> Result[GroupOccupancyDTO, Failure]:
        group = self._repository.get_by_id(query.group_id)
        if group is None:
            return Result.failure(_not_found(query.group_id))
        return Result.success(
            GroupOccupancyDTO(
                group_id=str(group.id),
                occupied_count=self._occupancy.count_active_in_group(
                    group_id=str(group.id)
                ),
            )
        )


class ListGroupsHandler(
    QueryHandler[ListGroupsQuery, Result[list[GroupDTO], Failure]]
):
    def __init__(self, repository: GroupRepository) -> None:
        self._repository = repository

    def handle(self, query: ListGroupsQuery) -> Result[list[GroupDTO], Failure]:
        groups = self._repository.list_all()
        # ACT-29 — narrow to one academic path when the caller named it. The
        # repository stays tenant-scoped (ID-008A F4) and the filter is applied
        # here, before the route paginates, so a narrowed page is a page of
        # matches rather than the matches that happen to fall in the first
        # unfiltered page. Each criterion is independent; none is defaulted.
        if query.subject_id is not None:
            groups = [g for g in groups if g.subject_id == query.subject_id]
        if query.program_id is not None:
            groups = [g for g in groups if g.program_id == query.program_id]
        if query.level_id is not None:
            groups = [g for g in groups if g.level_id == query.level_id]
        return Result.success([_to_dto(g) for g in groups])
