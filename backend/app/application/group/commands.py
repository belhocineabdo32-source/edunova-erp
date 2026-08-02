from __future__ import annotations

from decimal import Decimal

from app.application.command import Command


class CreateGroupCommand(Command):
    def __init__(
        self,
        name: str,
        program_code: str,
        program_name: str,
        level_code: str = "",
        level_name: str = "",
        capacity: int = 0,
        group_id: str | None = None,
    ) -> None:
        super().__init__()
        self.name = name
        self.program_code = program_code
        self.program_name = program_name
        self.level_code = level_code
        self.level_name = level_name
        self.capacity = capacity
        self.group_id = group_id


class ActivateGroupCommand(Command):
    def __init__(self, group_id: str) -> None:
        super().__init__()
        self.group_id = group_id


class DeactivateGroupCommand(Command):
    def __init__(self, group_id: str, reason: str = "") -> None:
        super().__init__()
        self.group_id = group_id
        self.reason = reason


class CloseGroupCommand(Command):
    def __init__(self, group_id: str, reason: str = "") -> None:
        super().__init__()
        self.group_id = group_id
        self.reason = reason


class CancelGroupCommand(Command):
    def __init__(self, group_id: str, reason: str = "") -> None:
        super().__init__()
        self.group_id = group_id
        self.reason = reason


class EditGroupNameCommand(Command):
    def __init__(self, group_id: str, new_name: str) -> None:
        super().__init__()
        self.group_id = group_id
        self.new_name = new_name


class AssignTeacherCommand(Command):
    def __init__(
        self,
        group_id: str,
        teacher_id: str,
        teacher_name: str,
        from_lesson: int = 1,
        assigned_by: str = "",
    ) -> None:
        super().__init__()
        self.group_id = group_id
        self.teacher_id = teacher_id
        self.teacher_name = teacher_name
        self.from_lesson = from_lesson
        self.assigned_by = assigned_by


class AssignScheduleCommand(Command):
    def __init__(
        self,
        group_id: str,
        days: tuple[str, ...],
        time_slot: str,
        room: str = "",
        assigned_by: str = "",
    ) -> None:
        super().__init__()
        self.group_id = group_id
        self.days = days
        self.time_slot = time_slot
        self.room = room
        self.assigned_by = assigned_by


class AdjustTuitionCommand(Command):
    def __init__(
        self,
        group_id: str,
        amount: Decimal,
        currency: str = "DZD",
        changed_by: str = "",
    ) -> None:
        super().__init__()
        self.group_id = group_id
        self.amount = amount
        self.currency = currency
        self.changed_by = changed_by


class AdjustCapacityCommand(Command):
    def __init__(
        self,
        group_id: str,
        new_capacity: int,
        reason: str,
        changed_by: str = "",
    ) -> None:
        super().__init__()
        self.group_id = group_id
        self.new_capacity = new_capacity
        self.reason = reason
        self.changed_by = changed_by


class RecommendMergeCommand(Command):
    def __init__(self, group_id: str, reason: str) -> None:
        super().__init__()
        self.group_id = group_id
        self.reason = reason
