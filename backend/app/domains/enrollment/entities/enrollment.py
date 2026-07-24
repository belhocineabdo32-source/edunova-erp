from dataclasses import dataclass, field
from datetime import date

from app.domains.enrollment.entities.group_assignment import GroupAssignment
from app.domains.enrollment.events.enrollment_cancelled import EnrollmentCancelled
from app.domains.enrollment.events.enrollment_completed import EnrollmentCompleted
from app.domains.enrollment.events.enrollment_created import EnrollmentCreated
from app.domains.enrollment.events.group_changed import GroupChanged
from app.domains.enrollment.exceptions.invalid_transfer import InvalidTransferError
from app.domains.enrollment.value_objects.enrollment_number import EnrollmentNumber
from app.domains.enrollment.value_objects.enrollment_status import EnrollmentStatus


@dataclass
class Enrollment:
    id: str
    enrollment_number: EnrollmentNumber
    student_id: str
    program_id: str
    level_id: str
    academic_year_id: str
    status: str = EnrollmentStatus.ACTIVE
    enrollment_date: date = field(default_factory=date.today)
    notes: str = ""
    group_assignments: list[GroupAssignment] = field(default_factory=list)
    events: list[
        EnrollmentCreated | EnrollmentCancelled | GroupChanged | EnrollmentCompleted
    ] = field(default_factory=list)

    def cancel(self, reason: str = "") -> None:
        if not EnrollmentStatus.can_transition_to(
            self.status, EnrollmentStatus.CANCELLED
        ):
            raise InvalidTransferError(
                f"Cannot cancel enrollment in status {self.status}"
            )
        self.status = EnrollmentStatus.CANCELLED
        self.events.append(
            EnrollmentCancelled(
                enrollment_id=self.id,
                enrollment_number=str(self.enrollment_number),
                reason=reason,
            )
        )

    def complete(self) -> None:
        if not EnrollmentStatus.can_transition_to(
            self.status, EnrollmentStatus.COMPLETED
        ):
            raise InvalidTransferError(
                f"Cannot complete enrollment in status {self.status}"
            )
        self.status = EnrollmentStatus.COMPLETED
        self.events.append(
            EnrollmentCompleted(
                enrollment_id=self.id,
                enrollment_number=str(self.enrollment_number),
            )
        )

    def change_group(self, new_group_id: str) -> None:
        if self.status != EnrollmentStatus.ACTIVE:
            raise InvalidTransferError("Can only change group for active enrollment")
        active = self._active_assignment()
        if active and active.group_id == new_group_id:
            return
        if active:
            active.is_active = False
            previous_group_id = active.group_id
        else:
            previous_group_id = ""
        new_assignment = GroupAssignment(enrollment_id=self.id, group_id=new_group_id)
        self.group_assignments.append(new_assignment)
        self.events.append(
            GroupChanged(
                enrollment_id=self.id,
                previous_group_id=previous_group_id,
                new_group_id=new_group_id,
            )
        )

    def _active_assignment(self) -> GroupAssignment | None:
        for a in self.group_assignments:
            if a.is_active:
                return a
        return None
