from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from uuid import uuid4

from app.domains.enrollment.events.enrollment_activated import EnrollmentActivated
from app.domains.enrollment.events.enrollment_cancelled import EnrollmentCancelled
from app.domains.enrollment.events.enrollment_completed import EnrollmentCompleted
from app.domains.enrollment.events.enrollment_created import EnrollmentCreated
from app.domains.enrollment.events.enrollment_failed import EnrollmentFailed
from app.domains.enrollment.events.enrollment_promoted import EnrollmentPromoted
from app.domains.enrollment.events.enrollment_transferred import EnrollmentTransferred
from app.domains.enrollment.events.enrollment_withdrawn import EnrollmentWithdrawn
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
    _concurrency_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    _base_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    student_id: str
    group_id: str
    level_code: str
    level_name: str = ""
    status: str = EnrollmentStatus.PENDING

    @property
    def version(self) -> int:
        return self._concurrency_token.version

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

    @staticmethod
    def create(
        student_id: str,
        group_id: str,
        level_code: str,
        level_name: str = "",
        enrollment_id: EnrollmentId | None = None,
    ) -> Enrollment:
        enrollment = Enrollment(
            id=enrollment_id or EnrollmentId(str(uuid4())),
            student_id=student_id,
            group_id=group_id,
            level_code=level_code,
            level_name=level_name,
        )
        enrollment.record_event(
            EnrollmentCreated(
                aggregate_id=str(enrollment.id),
                aggregate_type="Enrollment",
                enrollment_id=enrollment.id,
                student_id=student_id,
                group_id=group_id,
                level_code=level_code,
            )
        )
        return enrollment

    def activate(self) -> None:
        self._assert_not_terminal()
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
