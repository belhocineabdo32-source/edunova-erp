from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import RowMapping

from app.domains.group.entities.capacity_history_entry import CapacityHistoryEntry
from app.domains.group.entities.group import Group
from app.domains.group.entities.schedule_assignment import ScheduleAssignment
from app.domains.group.entities.teacher_assignment import TeacherAssignment
from app.domains.group.entities.tuition_history_entry import TuitionHistoryEntry
from app.domains.shared.concurrency_token import ConcurrencyToken

# ---------------------------------------------------------------------------
# Domain -> Persistence
# ---------------------------------------------------------------------------


def group_to_row(group: Group) -> dict:
    return {
        "id": group.id,
        "name": group.name,
        "status": group.status,
        "program_code": group.program_code,
        "program_name": group.program_name,
        "level_code": group.level_code,
        "level_name": group.level_name,
        "capacity": group.capacity,
        "tuition_amount": float(group.tuition_amount),
        "tuition_currency": group.tuition_currency,
        "version": group.version,
        "updated_at": datetime.now(timezone.utc),
    }


def teacher_assignment_to_row(assignment: TeacherAssignment, group_id: str) -> dict:
    return {
        "id": str(assignment.id),
        "group_id": group_id,
        "teacher_id": assignment.teacher_id,
        "teacher_name": assignment.teacher_name,
        "from_lesson": assignment.from_lesson,
        "assigned_at": assignment.assigned_at,
        "assigned_by": assignment.assigned_by,
    }


def schedule_assignment_to_row(assignment: ScheduleAssignment, group_id: str) -> dict:
    return {
        "id": str(assignment.id),
        "group_id": group_id,
        "days": ",".join(assignment.days),
        "time_slot": assignment.time_slot,
        "room": assignment.room,
        "assigned_at": assignment.assigned_at,
        "assigned_by": assignment.assigned_by,
    }


def tuition_history_entry_to_row(entry: TuitionHistoryEntry, group_id: str) -> dict:
    return {
        "id": str(entry.id),
        "group_id": group_id,
        "amount": float(entry.amount),
        "currency": entry.currency,
        "effective_from": entry.effective_from,
        "changed_at": entry.changed_at,
        "changed_by": entry.changed_by,
    }


def capacity_history_entry_to_row(entry: CapacityHistoryEntry, group_id: str) -> dict:
    return {
        "id": str(entry.id),
        "group_id": group_id,
        "capacity": entry.capacity,
        "reason": entry.reason,
        "changed_at": entry.changed_at,
        "changed_by": entry.changed_by,
    }


# ---------------------------------------------------------------------------
# Persistence -> Domain
# ---------------------------------------------------------------------------


def row_to_group(group_row: RowMapping) -> Group:
    group = Group(
        id=group_row["id"],
        name=group_row.get("name", ""),
        status=group_row.get("status", "PLANNED"),
        program_code=group_row.get("program_code", ""),
        program_name=group_row.get("program_name", ""),
        level_code=group_row.get("level_code", ""),
        level_name=group_row.get("level_name", ""),
        capacity=group_row.get("capacity", 0),
        tuition_amount=Decimal(str(group_row.get("tuition_amount", 0))),
        tuition_currency=group_row.get("tuition_currency", "DZD"),
    )
    _set_version(group, group_row)
    return group


def row_to_teacher_assignment(row: RowMapping) -> TeacherAssignment:
    return TeacherAssignment(
        id=UUID(row["id"]),
        teacher_id=row.get("teacher_id", ""),
        teacher_name=row.get("teacher_name", ""),
        from_lesson=row.get("from_lesson", 1),
        assigned_at=row.get("assigned_at"),
        assigned_by=row.get("assigned_by", ""),
    )


def row_to_schedule_assignment(row: RowMapping) -> ScheduleAssignment:
    days_str = row.get("days", "")
    days: tuple[str, ...] = tuple(days_str.split(",")) if days_str else ()
    return ScheduleAssignment(
        id=UUID(row["id"]),
        days=days,
        time_slot=row.get("time_slot", ""),
        room=row.get("room", ""),
        assigned_at=row.get("assigned_at"),
        assigned_by=row.get("assigned_by", ""),
    )


def row_to_tuition_history_entry(row: RowMapping) -> TuitionHistoryEntry:
    return TuitionHistoryEntry(
        id=UUID(row["id"]),
        amount=Decimal(str(row.get("amount", 0))),
        currency=row.get("currency", "DZD"),
        effective_from=row.get("effective_from"),
        changed_at=row.get("changed_at"),
        changed_by=row.get("changed_by", ""),
    )


def row_to_capacity_history_entry(row: RowMapping) -> CapacityHistoryEntry:
    return CapacityHistoryEntry(
        id=UUID(row["id"]),
        capacity=row.get("capacity", 0),
        reason=row.get("reason", ""),
        changed_at=row.get("changed_at"),
        changed_by=row.get("changed_by", ""),
    )


def _set_version(group: Group, row: RowMapping) -> None:
    object.__setattr__(group, "_concurrency_token", ConcurrencyToken(version=row["version"]))
    object.__setattr__(group, "_base_token", ConcurrencyToken(version=row["version"]))
