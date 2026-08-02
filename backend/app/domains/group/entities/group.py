from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from app.domains.group.entities.capacity_history_entry import CapacityHistoryEntry
from app.domains.group.entities.schedule_assignment import ScheduleAssignment
from app.domains.group.entities.teacher_assignment import TeacherAssignment
from app.domains.group.entities.tuition_history_entry import TuitionHistoryEntry
from app.domains.group.events.capacity_adjusted import CapacityAdjusted
from app.domains.group.events.group_activated import GroupActivated
from app.domains.group.events.group_closed import GroupClosed
from app.domains.group.events.group_created import GroupCreated
from app.domains.group.events.group_name_edited import GroupNameEdited
from app.domains.group.events.merge_recommended import MergeRecommended
from app.domains.group.events.schedule_assigned import ScheduleAssigned
from app.domains.group.events.teacher_assigned import TeacherAssigned
from app.domains.group.events.tuition_adjusted import TuitionAdjusted
from app.domains.group.exceptions import InvalidGroupStateError
from app.domains.group.value_objects.group_status import GroupStatus
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.shared.domain_event import DomainEvent


@dataclass(kw_only=True)
class Group(AggregateRoot[str]):
    _concurrency_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    _base_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    name: str
    status: str = GroupStatus.PLANNED
    program_code: str = ""
    program_name: str = ""
    level_code: str = ""
    level_name: str = ""
    capacity: int = 0
    tuition_amount: Decimal = Decimal(0)
    tuition_currency: str = "DZD"
    teacher_assignments: list[TeacherAssignment] = field(default_factory=list)
    schedule_assignments: list[ScheduleAssignment] = field(default_factory=list)
    tuition_history: list[TuitionHistoryEntry] = field(default_factory=list)
    capacity_history: list[CapacityHistoryEntry] = field(default_factory=list)

    @property
    def version(self) -> int:
        return self._concurrency_token.version

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

    @staticmethod
    def create(
        name: str,
        program_code: str,
        program_name: str,
        level_code: str = "",
        level_name: str = "",
        capacity: int = 0,
        group_id: str | None = None,
    ) -> Group:
        group = Group(
            id=group_id or str(uuid.uuid4()),
            name=name,
            program_code=program_code,
            program_name=program_name,
            level_code=level_code,
            level_name=level_name,
            capacity=capacity,
        )
        group.record_event(
            GroupCreated(
                aggregate_id=group.id,
                aggregate_type="Group",
                group_id=group.id,
                name=name,
                program_code=program_code,
                level_code=level_code,
            )
        )
        return group

    def activate(self) -> None:
        self._transition(
            target=GroupStatus.ACTIVE,
            event_factory=lambda: GroupActivated(
                aggregate_id=self.id,
                aggregate_type="Group",
                group_id=self.id,
            ),
        )

    def deactivate(self, reason: str = "") -> None:
        self._transition(
            target=GroupStatus.INACTIVE,
            event_factory=lambda: GroupClosed(
                aggregate_id=self.id,
                aggregate_type="Group",
                group_id=self.id,
                reason=reason,
            ),
        )

    def close(self, reason: str = "") -> None:
        self._transition(
            target=GroupStatus.CLOSED,
            event_factory=lambda: GroupClosed(
                aggregate_id=self.id,
                aggregate_type="Group",
                group_id=self.id,
                reason=reason,
            ),
        )

    def cancel(self, reason: str = "") -> None:
        self._transition(
            target=GroupStatus.CANCELLED,
            event_factory=lambda: GroupClosed(
                aggregate_id=self.id,
                aggregate_type="Group",
                group_id=self.id,
                reason=reason,
            ),
        )

    def edit_name(self, new_name: str) -> None:
        self._assert_not_terminal()
        old_name = self.name
        self.name = new_name
        self._increment_version()
        self.record_event(
            GroupNameEdited(
                aggregate_id=self.id,
                aggregate_type="Group",
                group_id=self.id,
                old_name=old_name,
                new_name=new_name,
            )
        )

    def assign_teacher(
        self,
        teacher_id: str,
        teacher_name: str,
        from_lesson: int = 1,
        assigned_by: str = "",
    ) -> TeacherAssignment:
        self._assert_not_terminal()
        assignment = TeacherAssignment(
            id=uuid.uuid4(),
            teacher_id=teacher_id,
            teacher_name=teacher_name,
            from_lesson=from_lesson,
            assigned_at=datetime.now(),
            assigned_by=assigned_by,
        )
        self.teacher_assignments.append(assignment)
        self._increment_version()
        self.record_event(
            TeacherAssigned(
                aggregate_id=self.id,
                aggregate_type="Group",
                group_id=self.id,
                teacher_id=teacher_id,
                teacher_name=teacher_name,
                from_lesson=from_lesson,
            )
        )
        return assignment

    def assign_schedule(
        self,
        days: tuple[str, ...],
        time_slot: str,
        room: str = "",
        assigned_by: str = "",
    ) -> ScheduleAssignment:
        self._assert_not_terminal()
        assignment = ScheduleAssignment(
            id=uuid.uuid4(),
            days=days,
            time_slot=time_slot,
            room=room,
            assigned_at=datetime.now(),
            assigned_by=assigned_by,
        )
        self.schedule_assignments.append(assignment)
        self._increment_version()
        self.record_event(
            ScheduleAssigned(
                aggregate_id=self.id,
                aggregate_type="Group",
                group_id=self.id,
                days=days,
                time_slot=time_slot,
                room=room,
            )
        )
        return assignment

    def adjust_tuition(
        self,
        amount: Decimal,
        currency: str = "DZD",
        changed_by: str = "",
    ) -> TuitionHistoryEntry:
        self._assert_not_terminal()
        entry = TuitionHistoryEntry(
            id=uuid.uuid4(),
            amount=amount,
            currency=currency,
            effective_from=datetime.now(),
            changed_at=datetime.now(),
            changed_by=changed_by,
        )
        self.tuition_history.append(entry)
        self.tuition_amount = amount
        self.tuition_currency = currency
        self._increment_version()
        self.record_event(
            TuitionAdjusted(
                aggregate_id=self.id,
                aggregate_type="Group",
                group_id=self.id,
                amount=amount,
                currency=currency,
            )
        )
        return entry

    def adjust_capacity(
        self,
        new_capacity: int,
        reason: str,
        changed_by: str = "",
    ) -> CapacityHistoryEntry:
        self._assert_not_terminal()
        entry = CapacityHistoryEntry(
            id=uuid.uuid4(),
            capacity=new_capacity,
            reason=reason,
            changed_at=datetime.now(),
            changed_by=changed_by,
        )
        self.capacity_history.append(entry)
        old_capacity = self.capacity
        self.capacity = new_capacity
        self._increment_version()
        self.record_event(
            CapacityAdjusted(
                aggregate_id=self.id,
                aggregate_type="Group",
                group_id=self.id,
                new_capacity=new_capacity,
                reason=reason,
            )
        )
        if new_capacity < old_capacity and new_capacity <= 3:
            self.record_event(
                MergeRecommended(
                    aggregate_id=self.id,
                    aggregate_type="Group",
                    group_id=self.id,
                    reason=f"Capacity reduced to {new_capacity}",
                )
            )
        return entry

    def recommend_merge(self, reason: str) -> None:
        self.record_event(
            MergeRecommended(
                aggregate_id=self.id,
                aggregate_type="Group",
                group_id=self.id,
                reason=reason,
            )
        )

    def _assert_not_terminal(self) -> None:
        if self.status in (GroupStatus.CLOSED, GroupStatus.CANCELLED):
            raise InvalidGroupStateError(
                f"Cannot modify group in terminal state: {self.status}"
            )

    def _transition(
        self,
        target: str,
        event_factory: Callable[[], DomainEvent],
    ) -> None:
        if not GroupStatus.can_transition_to(self.status, target):
            raise InvalidGroupStateError(
                f"Cannot transition from {self.status} to {target}"
            )
        self.status = target
        self._increment_version()
        self.record_event(event_factory())
