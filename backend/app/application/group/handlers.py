from __future__ import annotations

from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.group.commands import (
    ActivateGroupCommand,
    AdjustCapacityCommand,
    AdjustTuitionCommand,
    AssignScheduleCommand,
    AssignTeacherCommand,
    CancelGroupCommand,
    CloseGroupCommand,
    CreateGroupCommand,
    DeactivateGroupCommand,
    EditGroupNameCommand,
    RecommendMergeCommand,
)
from app.application.group.dtos import (
    CapacityHistoryEntryDTO,
    GroupDTO,
    ScheduleAssignmentDTO,
    TeacherAssignmentDTO,
    TuitionHistoryEntryDTO,
)
from app.application.group.queries import (
    GetGroupByIdQuery,
    ListGroupsByStatusQuery,
    ListGroupsQuery,
)
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.group.entities.group import Group
from app.domains.group.exceptions import InvalidGroupStateError
from app.domains.group.repositories import GroupRepository
from app.domains.shared.result import Failure, Result


def _group_to_dto(group: Group) -> GroupDTO:
    teacher_assignments = [
        TeacherAssignmentDTO(
            id=str(ta.id),
            teacher_id=ta.teacher_id,
            teacher_name=ta.teacher_name,
            from_lesson=ta.from_lesson,
            assigned_at=ta.assigned_at.isoformat() if ta.assigned_at else None,
            assigned_by=ta.assigned_by,
        )
        for ta in group.teacher_assignments
    ]
    schedule_assignments = [
        ScheduleAssignmentDTO(
            id=str(sa.id),
            days=sa.days,
            time_slot=sa.time_slot,
            room=sa.room,
            assigned_at=sa.assigned_at.isoformat() if sa.assigned_at else None,
            assigned_by=sa.assigned_by,
        )
        for sa in group.schedule_assignments
    ]
    tuition_history = [
        TuitionHistoryEntryDTO(
            id=str(th.id),
            amount=str(th.amount),
            currency=th.currency,
            effective_from=th.effective_from.isoformat() if th.effective_from else None,
            changed_at=th.changed_at.isoformat() if th.changed_at else None,
            changed_by=th.changed_by,
        )
        for th in group.tuition_history
    ]
    capacity_history = [
        CapacityHistoryEntryDTO(
            id=str(ch.id),
            capacity=ch.capacity,
            reason=ch.reason,
            changed_at=ch.changed_at.isoformat() if ch.changed_at else None,
            changed_by=ch.changed_by,
        )
        for ch in group.capacity_history
    ]
    return GroupDTO(
        id=group.id,
        name=group.name,
        status=group.status,
        program_code=group.program_code,
        program_name=group.program_name,
        level_code=group.level_code,
        level_name=group.level_name,
        capacity=group.capacity,
        tuition_amount=str(group.tuition_amount),
        tuition_currency=group.tuition_currency,
        version=group.version,
        teacher_assignments=teacher_assignments,
        schedule_assignments=schedule_assignments,
        tuition_history=tuition_history,
        capacity_history=capacity_history,
    )


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(e, InvalidGroupStateError):
        return Failure(code="INVALID_STATE", message=str(e))
    return Failure(code="DOMAIN_ERROR", message=str(e))


# ---------------------------------------------------------------------------
# Command Handlers
# ---------------------------------------------------------------------------


class CreateGroupHandler(
    CommandHandler[CreateGroupCommand, Result[GroupDTO, Failure]]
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
        self, command: CreateGroupCommand
    ) -> Result[GroupDTO, Failure]:
        group = Group.create(
            name=command.name,
            program_code=command.program_code,
            program_name=command.program_name,
            level_code=command.level_code,
            level_name=command.level_name,
            capacity=command.capacity,
            group_id=command.group_id,
        )
        self._repository.add(group)
        self._uow.commit()
        self._event_publisher.publish_many(group.pull_events())
        return Result.success(_group_to_dto(group))


class ActivateGroupHandler(
    CommandHandler[ActivateGroupCommand, Result[GroupDTO, Failure]]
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
        self, command: ActivateGroupCommand
    ) -> Result[GroupDTO, Failure]:
        group = self._repository.get_by_id(command.group_id)
        if group is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Group {command.group_id} not found")
            )
        try:
            group.activate()
        except InvalidGroupStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(group)
        self._uow.commit()
        self._event_publisher.publish_many(group.pull_events())
        return Result.success(_group_to_dto(group))


class DeactivateGroupHandler(
    CommandHandler[DeactivateGroupCommand, Result[GroupDTO, Failure]]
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
        self, command: DeactivateGroupCommand
    ) -> Result[GroupDTO, Failure]:
        group = self._repository.get_by_id(command.group_id)
        if group is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Group {command.group_id} not found")
            )
        try:
            group.deactivate(reason=command.reason)
        except InvalidGroupStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(group)
        self._uow.commit()
        self._event_publisher.publish_many(group.pull_events())
        return Result.success(_group_to_dto(group))


class CloseGroupHandler(
    CommandHandler[CloseGroupCommand, Result[GroupDTO, Failure]]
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
        self, command: CloseGroupCommand
    ) -> Result[GroupDTO, Failure]:
        group = self._repository.get_by_id(command.group_id)
        if group is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Group {command.group_id} not found")
            )
        try:
            group.close(reason=command.reason)
        except InvalidGroupStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(group)
        self._uow.commit()
        self._event_publisher.publish_many(group.pull_events())
        return Result.success(_group_to_dto(group))


class CancelGroupHandler(
    CommandHandler[CancelGroupCommand, Result[GroupDTO, Failure]]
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
        self, command: CancelGroupCommand
    ) -> Result[GroupDTO, Failure]:
        group = self._repository.get_by_id(command.group_id)
        if group is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Group {command.group_id} not found")
            )
        try:
            group.cancel(reason=command.reason)
        except InvalidGroupStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(group)
        self._uow.commit()
        self._event_publisher.publish_many(group.pull_events())
        return Result.success(_group_to_dto(group))


class EditGroupNameHandler(
    CommandHandler[EditGroupNameCommand, Result[GroupDTO, Failure]]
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
        self, command: EditGroupNameCommand
    ) -> Result[GroupDTO, Failure]:
        group = self._repository.get_by_id(command.group_id)
        if group is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Group {command.group_id} not found")
            )
        try:
            group.edit_name(new_name=command.new_name)
        except InvalidGroupStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(group)
        self._uow.commit()
        self._event_publisher.publish_many(group.pull_events())
        return Result.success(_group_to_dto(group))


class AssignTeacherHandler(
    CommandHandler[AssignTeacherCommand, Result[GroupDTO, Failure]]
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
        self, command: AssignTeacherCommand
    ) -> Result[GroupDTO, Failure]:
        group = self._repository.get_by_id(command.group_id)
        if group is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Group {command.group_id} not found")
            )
        try:
            group.assign_teacher(
                teacher_id=command.teacher_id,
                teacher_name=command.teacher_name,
                from_lesson=command.from_lesson,
                assigned_by=command.assigned_by,
            )
        except InvalidGroupStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(group)
        self._uow.commit()
        self._event_publisher.publish_many(group.pull_events())
        return Result.success(_group_to_dto(group))


class AssignScheduleHandler(
    CommandHandler[AssignScheduleCommand, Result[GroupDTO, Failure]]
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
        self, command: AssignScheduleCommand
    ) -> Result[GroupDTO, Failure]:
        group = self._repository.get_by_id(command.group_id)
        if group is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Group {command.group_id} not found")
            )
        try:
            group.assign_schedule(
                days=command.days,
                time_slot=command.time_slot,
                room=command.room,
                assigned_by=command.assigned_by,
            )
        except InvalidGroupStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(group)
        self._uow.commit()
        self._event_publisher.publish_many(group.pull_events())
        return Result.success(_group_to_dto(group))


class AdjustTuitionHandler(
    CommandHandler[AdjustTuitionCommand, Result[GroupDTO, Failure]]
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
        self, command: AdjustTuitionCommand
    ) -> Result[GroupDTO, Failure]:
        group = self._repository.get_by_id(command.group_id)
        if group is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Group {command.group_id} not found")
            )
        try:
            group.adjust_tuition(
                amount=command.amount,
                currency=command.currency,
                changed_by=command.changed_by,
            )
        except InvalidGroupStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(group)
        self._uow.commit()
        self._event_publisher.publish_many(group.pull_events())
        return Result.success(_group_to_dto(group))


class AdjustCapacityHandler(
    CommandHandler[AdjustCapacityCommand, Result[GroupDTO, Failure]]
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
        self, command: AdjustCapacityCommand
    ) -> Result[GroupDTO, Failure]:
        group = self._repository.get_by_id(command.group_id)
        if group is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Group {command.group_id} not found")
            )
        try:
            group.adjust_capacity(
                new_capacity=command.new_capacity,
                reason=command.reason,
                changed_by=command.changed_by,
            )
        except InvalidGroupStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(group)
        self._uow.commit()
        self._event_publisher.publish_many(group.pull_events())
        return Result.success(_group_to_dto(group))


class RecommendMergeHandler(
    CommandHandler[RecommendMergeCommand, Result[GroupDTO, Failure]]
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
        self, command: RecommendMergeCommand
    ) -> Result[GroupDTO, Failure]:
        group = self._repository.get_by_id(command.group_id)
        if group is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Group {command.group_id} not found")
            )
        group.recommend_merge(reason=command.reason)
        self._event_publisher.publish_many(group.pull_events())
        return Result.success(_group_to_dto(group))


# ---------------------------------------------------------------------------
# Query Handlers
# ---------------------------------------------------------------------------


class GetGroupByIdHandler(
    QueryHandler[GetGroupByIdQuery, Result[GroupDTO, Failure]]
):
    def __init__(self, repository: GroupRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetGroupByIdQuery
    ) -> Result[GroupDTO, Failure]:
        group = self._repository.get_by_id(query.group_id)
        if group is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Group {query.group_id} not found")
            )
        return Result.success(_group_to_dto(group))


class ListGroupsHandler(
    QueryHandler[ListGroupsQuery, Result[list[GroupDTO], Failure]]
):
    def __init__(self, repository: GroupRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListGroupsQuery
    ) -> Result[list[GroupDTO], Failure]:
        groups = self._repository.list_all()
        return Result.success([_group_to_dto(g) for g in groups])


class ListGroupsByStatusHandler(
    QueryHandler[ListGroupsByStatusQuery, Result[list[GroupDTO], Failure]]
):
    def __init__(self, repository: GroupRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListGroupsByStatusQuery
    ) -> Result[list[GroupDTO], Failure]:
        groups = self._repository.list_by_status(query.status)
        return Result.success([_group_to_dto(g) for g in groups])
