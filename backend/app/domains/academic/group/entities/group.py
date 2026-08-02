from dataclasses import dataclass, field
from uuid import uuid4

from app.domains.academic.group.entities.assessment_configuration import (
    AssessmentConfiguration,
)
from app.domains.academic.group.entities.capacity import Capacity
from app.domains.academic.group.entities.price_policy import PricePolicy
from app.domains.academic.group.entities.schedule_configuration import (
    ScheduleConfiguration,
)
from app.domains.academic.group.entities.teacher_assignment import TeacherAssignment
from app.domains.academic.group.events.price_changed import PriceChanged
from app.domains.academic.group.events.schedule_updated import ScheduleUpdated
from app.domains.academic.group.events.teacher_assigned import TeacherAssigned
from app.domains.academic.group.exceptions.invalid_group_configuration import (
    InvalidGroupConfigurationError,
)
from app.domains.academic.group.value_objects.group_code import GroupCode
from app.domains.academic.group.value_objects.group_status import GroupStatus
from app.domains.shared.aggregate_root import AggregateRoot


@dataclass(kw_only=True)
class Group(AggregateRoot[str]):
    code: GroupCode
    name: str
    program_id: str
    level_id: str
    status: str = GroupStatus.PENDING_TEACHER
    teacher_assignments: list[TeacherAssignment] = field(default_factory=list)
    schedule: ScheduleConfiguration | None = None
    assessment_config: AssessmentConfiguration | None = None
    price_policy: PricePolicy | None = None
    capacity: Capacity | None = None
    current_unit: int = 1
    current_lesson: int = 1

    def assign_teacher(self, teacher_id: str) -> None:
        if self.status == GroupStatus.ARCHIVED:
            raise InvalidGroupConfigurationError(
                "Cannot assign teacher to an archived group"
            )
        for a in self.teacher_assignments:
            a.is_active = False
        assignment = TeacherAssignment(
            id=uuid4(), group_id=self.id, teacher_id=teacher_id
        )
        self.teacher_assignments.append(assignment)
        if self.status == GroupStatus.PENDING_TEACHER:
            self.status = GroupStatus.PENDING_SCHEDULE
        self.record_event(
            TeacherAssigned(
                aggregate_id=self.id,
                aggregate_type="Group",
                group_id=self.id,
                teacher_id=teacher_id,
                assigned_at=assignment.assigned_at,
            )
        )

    def configure_schedule(self, schedule: ScheduleConfiguration) -> None:
        if self.status == GroupStatus.ARCHIVED:
            raise InvalidGroupConfigurationError(
                "Cannot configure schedule for an archived group"
            )
        self.schedule = schedule
        if self.status == GroupStatus.PENDING_SCHEDULE:
            self.status = GroupStatus.OPEN
        self.record_event(
            ScheduleUpdated(
                aggregate_id=self.id,
                aggregate_type="Group",
                group_id=self.id,
                days=schedule.days,
                start_time=schedule.start_time,
                end_time=schedule.end_time,
                room=schedule.room,
            )
        )

    def set_price(self, monthly_price: PricePolicy) -> None:
        if self.status == GroupStatus.ARCHIVED:
            raise InvalidGroupConfigurationError(
                "Cannot set price for an archived group"
            )
        old_price = (
            self.price_policy.monthly_price
            if self.price_policy
            else monthly_price.monthly_price
        )
        self.price_policy = monthly_price
        self.record_event(
            PriceChanged(
                aggregate_id=self.id,
                aggregate_type="Group",
                group_id=self.id,
                previous_monthly_price=old_price,
                new_monthly_price=monthly_price.monthly_price,
                currency=monthly_price.currency,
            )
        )

    def advance_unit(self) -> None:
        if self.status != GroupStatus.ACTIVE:
            raise InvalidGroupConfigurationError(
                "Can only advance unit for active groups"
            )
        self.current_unit += 1
        self.current_lesson = 1

    def advance_lesson(self) -> None:
        if self.status != GroupStatus.ACTIVE:
            raise InvalidGroupConfigurationError(
                "Can only advance lesson for active groups"
            )
        self.current_lesson += 1

    def open_registration(self) -> None:
        if self.status not in (
            GroupStatus.OPEN,
            GroupStatus.PENDING_TEACHER,
            GroupStatus.PENDING_SCHEDULE,
        ):
            raise InvalidGroupConfigurationError(
                f"Cannot open registration for group in status {self.status}"
            )
        self.status = GroupStatus.OPEN

    def start_teaching(self) -> None:
        if self.status != GroupStatus.OPEN:
            raise InvalidGroupConfigurationError(
                f"Cannot start teaching for group in status {self.status}"
            )
        if self.schedule is None:
            raise InvalidGroupConfigurationError(
                "Cannot start teaching without a schedule"
            )
        if not self.teacher_assignments or not self.teacher_assignments[-1].is_active:
            raise InvalidGroupConfigurationError(
                "Cannot start teaching without an active teacher"
            )
        self.status = GroupStatus.ACTIVE

    def complete(self) -> None:
        if self.status != GroupStatus.ACTIVE:
            raise InvalidGroupConfigurationError("Can only complete an active group")
        self.status = GroupStatus.COMPLETED

    def archive(self) -> None:
        if self.status in (GroupStatus.ARCHIVED,):
            raise InvalidGroupConfigurationError("Group is already archived")
        self.status = GroupStatus.ARCHIVED

    @property
    def active_teacher(self) -> TeacherAssignment | None:
        for a in self.teacher_assignments:
            if a.is_active:
                return a
        return None

    @property
    def is_full(self) -> bool:
        return self.capacity is not None and self.capacity.is_full

    @property
    def available_seats(self) -> int:
        return self.capacity.available_seats if self.capacity else 0
