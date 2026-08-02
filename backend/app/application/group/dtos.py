from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TeacherAssignmentDTO:
    id: str
    teacher_id: str
    teacher_name: str
    from_lesson: int
    assigned_at: str | None
    assigned_by: str


@dataclass(frozen=True)
class ScheduleAssignmentDTO:
    id: str
    days: tuple[str, ...]
    time_slot: str
    room: str
    assigned_at: str | None
    assigned_by: str


@dataclass(frozen=True)
class TuitionHistoryEntryDTO:
    id: str
    amount: str
    currency: str
    effective_from: str | None
    changed_at: str | None
    changed_by: str


@dataclass(frozen=True)
class CapacityHistoryEntryDTO:
    id: str
    capacity: int
    reason: str
    changed_at: str | None
    changed_by: str


@dataclass(frozen=True)
class GroupDTO:
    id: str
    name: str
    status: str
    program_code: str
    program_name: str
    level_code: str
    level_name: str
    capacity: int
    tuition_amount: str
    tuition_currency: str
    version: int
    teacher_assignments: list[TeacherAssignmentDTO] = field(default_factory=list)
    schedule_assignments: list[ScheduleAssignmentDTO] = field(default_factory=list)
    tuition_history: list[TuitionHistoryEntryDTO] = field(default_factory=list)
    capacity_history: list[CapacityHistoryEntryDTO] = field(default_factory=list)
