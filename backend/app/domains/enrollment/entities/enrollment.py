from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4

from app.domains.enrollment.entities.group_assignment import GroupAssignment
from app.domains.enrollment.events.enrollment_activated import EnrollmentActivated
from app.domains.enrollment.events.enrollment_cancelled import EnrollmentCancelled
from app.domains.enrollment.events.enrollment_completed import EnrollmentCompleted
from app.domains.enrollment.events.enrollment_created import EnrollmentCreated
from app.domains.enrollment.events.enrollment_failed import EnrollmentFailed
from app.domains.enrollment.events.enrollment_paused import EnrollmentPaused
from app.domains.enrollment.events.enrollment_promoted import EnrollmentPromoted
from app.domains.enrollment.events.enrollment_resumed import EnrollmentResumed
from app.domains.enrollment.events.enrollment_transferred import EnrollmentTransferred
from app.domains.enrollment.events.enrollment_withdrawn import EnrollmentWithdrawn
from app.domains.enrollment.events.group_changed import GroupChanged
from app.domains.enrollment.events.study_contract_requested import (
    StudyContractRequested,
)
from app.domains.enrollment.exceptions import InvalidEnrollmentStateError
from app.domains.enrollment.value_objects.enrollment_status import EnrollmentStatus
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import EnrollmentId


@dataclass(kw_only=True)
class Enrollment(AggregateRoot[EnrollmentId]):
    """Enrollment aggregate — ADR-029 extended (11-state lifecycle).

    Additive extensions ratified by ADR-029 §6: subject/program/level
    references, tenant invariant, group-optional create with initial states,
    assign-group/pause/resume, group-assignment history, audit timestamps
    (mapper-populated, read-only).
    """

    _concurrency_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    _base_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    student_id: str
    subject_id: str
    program_id: str
    level_id: str
    tenant_id: str
    group_id: str | None
    level_code: str
    level_name: str = ""
    status: str = EnrollmentStatus.PENDING
    group_assignments: list[GroupAssignment] = field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @property
    def version(self) -> int:
        return self._concurrency_token.version

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

    @staticmethod
    def create(
        student_id: str,
        subject_id: str,
        program_id: str,
        level_id: str,
        level_code: str,
        tenant_id: str,
        level_name: str = "",
        group_id: str | None = None,
        initial_status: str = EnrollmentStatus.PENDING,
        enrollment_id: EnrollmentId | None = None,
    ) -> Enrollment:
        """Create an enrollment (ADR-029 §6.3/§6.4).

        ``initial_status`` is restricted to the ratified initial states
        {PENDING, WAITING_PLACEMENT, WAITING_PAYMENT}; ``group_id`` is
        optional (WAITING_PLACEMENT flow); a group assignment record is
        created when a group is provided.
        """
        if not EnrollmentStatus.is_initial(initial_status):
            raise InvalidEnrollmentStateError(
                f"Invalid initial status: {initial_status}. "
                f"Allowed: {sorted(EnrollmentStatus.INITIAL_STATES)}"
            )
        enrollment = Enrollment(
            id=enrollment_id or EnrollmentId(str(uuid4())),
            student_id=student_id,
            subject_id=subject_id,
            program_id=program_id,
            level_id=level_id,
            tenant_id=tenant_id,
            group_id=group_id,
            level_code=level_code,
            level_name=level_name,
            status=initial_status,
        )
        if group_id is not None:
            assignment = GroupAssignment.create(
                enrollment_id=enrollment.id, group_id=group_id,
            )
            enrollment.group_assignments.append(assignment)
        enrollment.record_event(
            EnrollmentCreated(
                aggregate_id=str(enrollment.id),
                aggregate_type="Enrollment",
                enrollment_id=enrollment.id,
                student_id=student_id,
                subject_id=subject_id,
                program_id=program_id,
                level_id=level_id,
                tenant_id=tenant_id,
                group_id=group_id,
                level_code=level_code,
            )
        )
        return enrollment

    def assign_group(self, group_id: str) -> None:
        """Assign/reassign a group (ADR-029 §6.2).

        Allowed from PENDING/WAITING_PLACEMENT/WAITING_PAYMENT/ACTIVE; status
        is unchanged; a GroupAssignment history record is appended (previous
        record closed). Emits GroupChanged.
        """
        self._assert_not_terminal()
        if self.group_id == group_id:
            raise InvalidEnrollmentStateError(
                f"Enrollment {self.id} is already assigned to group {group_id}"
            )
        previous_group_id = self.group_id or ""
        if previous_group_id:
            for assignment in self.group_assignments:
                if assignment.is_active:
                    assignment.close()
        self.group_assignments.append(
            GroupAssignment.create(enrollment_id=self.id, group_id=group_id)
        )
        self.group_id = group_id
        self._increment_version()
        self.record_event(
            GroupChanged(
                aggregate_id=str(self.id),
                aggregate_type="Enrollment",
                enrollment_id=self.id,
                previous_group_id=previous_group_id,
                new_group_id=group_id,
            )
        )

    def activate(self) -> None:
        self._assert_not_terminal()
        if self.group_id is None:
            raise InvalidEnrollmentStateError(
                "A group must be assigned before activating the enrollment"
            )
        if not EnrollmentStatus.can_transition_to(self.status, EnrollmentStatus.ACTIVE):
            raise InvalidEnrollmentStateError(
                f"Cannot transition from {self.status} to {EnrollmentStatus.ACTIVE}"
            )
        self.status = EnrollmentStatus.ACTIVE
        self._increment_version()
        self.record_event(
            EnrollmentActivated(
                aggregate_id=str(self.id),
                aggregate_type="Enrollment",
                enrollment_id=self.id,
                student_id=self.student_id,
                group_id=self.group_id,
                level_code=self.level_code,
            )
        )
        self.record_event(
            StudyContractRequested(
                aggregate_id=str(self.id),
                aggregate_type="Enrollment",
                enrollment_id=self.id,
                student_id=self.student_id,
                group_id=self.group_id,
                level_code=self.level_code,
            )
        )

    def pause(self) -> None:
        """ACTIVE -> PAUSED (ADR-029 §6.2)."""
        self._transition(
            target=EnrollmentStatus.PAUSED,
            event_factory=lambda: EnrollmentPaused(
                aggregate_id=str(self.id),
                aggregate_type="Enrollment",
                enrollment_id=self.id,
                student_id=self.student_id,
                tenant_id=self.tenant_id,
                group_id=self.group_id,
                level_code=self.level_code,
            ),
        )

    def resume(self) -> None:
        """PAUSED -> ACTIVE (ADR-029 §6.2). Requires PAUSED exactly — a
        non-paused enrollment cannot be resumed (activate is the PENDING->
        ACTIVE path)."""
        if self.status != EnrollmentStatus.PAUSED:
            raise InvalidEnrollmentStateError(
                f"Cannot resume enrollment in state: {self.status} "
                "(resume requires PAUSED)"
            )
        self._transition(
            target=EnrollmentStatus.ACTIVE,
            event_factory=lambda: EnrollmentResumed(
                aggregate_id=str(self.id),
                aggregate_type="Enrollment",
                enrollment_id=self.id,
                student_id=self.student_id,
                tenant_id=self.tenant_id,
                group_id=self.group_id,
                level_code=self.level_code,
            ),
        )

    def promote(self, next_level_code: str, next_level_name: str = "") -> None:
        self._transition(
            target=EnrollmentStatus.PROMOTED,
            event_factory=lambda: EnrollmentPromoted(
                aggregate_id=str(self.id),
                aggregate_type="Enrollment",
                enrollment_id=self.id,
                student_id=self.student_id,
                group_id=self.group_id,
                level_code=self.level_code,
                next_level_code=next_level_code,
                next_level_name=next_level_name,
            ),
        )

    def transfer(self, new_group_id: str) -> None:
        self._transition(
            target=EnrollmentStatus.TRANSFERRED,
            event_factory=lambda: EnrollmentTransferred(
                aggregate_id=str(self.id),
                aggregate_type="Enrollment",
                enrollment_id=self.id,
                student_id=self.student_id,
                group_id=self.group_id,
                level_code=self.level_code,
                new_group_id=new_group_id,
            ),
        )

    def withdraw(self, reason: str = "") -> None:
        self._transition(
            target=EnrollmentStatus.WITHDRAWN,
            event_factory=lambda: EnrollmentWithdrawn(
                aggregate_id=str(self.id),
                aggregate_type="Enrollment",
                enrollment_id=self.id,
                student_id=self.student_id,
                group_id=self.group_id,
                level_code=self.level_code,
                reason=reason,
            ),
        )

    def fail(self, reason: str = "") -> None:
        self._transition(
            target=EnrollmentStatus.FAILED,
            event_factory=lambda: EnrollmentFailed(
                aggregate_id=str(self.id),
                aggregate_type="Enrollment",
                enrollment_id=self.id,
                student_id=self.student_id,
                group_id=self.group_id,
                level_code=self.level_code,
                reason=reason,
            ),
        )

    def cancel(self, reason: str = "") -> None:
        self._transition(
            target=EnrollmentStatus.CANCELLED,
            event_factory=lambda: EnrollmentCancelled(
                aggregate_id=str(self.id),
                aggregate_type="Enrollment",
                enrollment_id=self.id,
                student_id=self.student_id,
                group_id=self.group_id,
                level_code=self.level_code,
                reason=reason,
            ),
        )

    def complete(self) -> None:
        self._transition(
            target=EnrollmentStatus.COMPLETED,
            event_factory=lambda: EnrollmentCompleted(
                aggregate_id=str(self.id),
                aggregate_type="Enrollment",
                enrollment_id=self.id,
                student_id=self.student_id,
                group_id=self.group_id,
                level_code=self.level_code,
            ),
        )

    def _assert_not_terminal(self) -> None:
        if self.status in EnrollmentStatus.terminal_statuses():
            raise InvalidEnrollmentStateError(
                f"Cannot modify enrollment in terminal state: {self.status}"
            )

    def _transition(
        self, target: str, event_factory: Callable[[], DomainEvent],
    ) -> None:
        self._assert_not_terminal()
        if not EnrollmentStatus.can_transition_to(self.status, target):
            raise InvalidEnrollmentStateError(
                f"Cannot transition from {self.status} to {target}"
            )
        self.status = target
        self._increment_version()
        self.record_event(event_factory())
