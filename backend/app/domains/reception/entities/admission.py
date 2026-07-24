from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import ClassVar

from app.domains.reception.value_objects.guardian_name import GuardianName
from app.domains.reception.value_objects.phone_number import PhoneNumber
from app.domains.reception.value_objects.student_age import StudentAge


class AdmissionStatus:
    PENDING_PLACEMENT = "PENDING_PLACEMENT"
    PLACED = "PLACED"
    WAITLISTED = "WAITLISTED"
    ADMITTED = "ADMITTED"
    REJECTED = "REJECTED"

    _valid_transitions: ClassVar[dict[str, set[str]]] = {
        PENDING_PLACEMENT: {PLACED, WAITLISTED, REJECTED},
        PLACED: {ADMITTED, WAITLISTED, REJECTED},
        WAITLISTED: {PLACED, ADMITTED, REJECTED},
        ADMITTED: set(),
        REJECTED: set(),
    }


@dataclass
class Admission:
    id: str
    school_id: str
    lead_id: str
    student_id: str | None = None
    guardian_name: GuardianName | None = None
    phone_number: PhoneNumber | None = None
    student_age: StudentAge | None = None
    selected_programs: list[str] = field(default_factory=list)
    placement_test_required: bool = False
    suggested_group_id: str | None = None
    overridden_group_id: str | None = None
    status: str = AdmissionStatus.PENDING_PLACEMENT
    enrollment_id: str | None = None
    enrollment_completed: bool = False
    notes: str | None = None
    rejection_reason: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    created_by: str | None = None
    updated_by: str | None = None

    def request_placement(self) -> None:
        if self.status != AdmissionStatus.PENDING_PLACEMENT:
            raise ValueError(
                f"Cannot request placement in status '{self.status}'"
            )
        if not self.selected_programs:
            raise ValueError("Cannot request placement without selected programs")
        self.placement_test_required = True

    def assign_group(self, group_id: str) -> None:
        self._assert_can_transition_to(AdmissionStatus.PLACED)
        self.suggested_group_id = group_id
        self.status = AdmissionStatus.PLACED

    def override_group(self, group_id: str) -> None:
        self.overridden_group_id = group_id
        self.suggested_group_id = group_id

    def waitlist(self) -> None:
        self._assert_can_transition_to(AdmissionStatus.WAITLISTED)
        self.status = AdmissionStatus.WAITLISTED

    def admit(self) -> None:
        self._assert_can_transition_to(AdmissionStatus.ADMITTED)
        if not self.enrollment_completed:
            raise ValueError("Cannot admit before enrollment is completed")
        self.status = AdmissionStatus.ADMITTED

    def reject(self, reason: str) -> None:
        self._assert_can_transition_to(AdmissionStatus.REJECTED)
        self.rejection_reason = reason
        self.status = AdmissionStatus.REJECTED

    def mark_enrollment_completed(self) -> None:
        self.enrollment_completed = True

    def effective_group_id(self) -> str | None:
        return self.overridden_group_id or self.suggested_group_id

    def _assert_can_transition_to(self, target: str) -> None:
        allowed = AdmissionStatus._valid_transitions.get(self.status, set())
        if target not in allowed:
            raise ValueError(
                f"Cannot transition from '{self.status}' to '{target}'"
            )
