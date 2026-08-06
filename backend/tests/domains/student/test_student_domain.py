"""BCMP-010 (Students BC) — domain tests (ADR-037 §4/§5).

Covers: the Student aggregate 1:1 shape (16 ratified fields + tenant +
version), create semantics (lands ACTIVE — legacy model default; the
create DTO carries no status), the ACTIVE <-> INACTIVE lifecycle ONLY
(no status machine — transitions between inactive states are rejected;
deactivate targets a soft-terminal state; reactivate restores),
soft-terminal deactivate / reactivate events, the is_active projection,
and the reference-only anchor contract (no navigation into certified
consumers).
"""

from __future__ import annotations

from datetime import date

import pytest

from app.domains.student.entities.student import Gender, Student, StudentStatus
from app.domains.student.events.student_activated import StudentActivated
from app.domains.student.events.student_created import StudentCreated
from app.domains.student.events.student_deactivated import StudentDeactivated
from app.domains.student.events.student_updated import StudentUpdated
from app.domains.student.identifiers import StudentId


def _create(**kw) -> Student:
    return Student.create(
        tenant_id=kw.pop("tenant_id", "school-a"),
        student_code=kw.pop("student_code", "STU-0001"),
        first_name=kw.pop("first_name", "Ada"),
        last_name=kw.pop("last_name", "Lovelace"),
        gender=kw.pop("gender", Gender.FEMALE),
        **kw,
    )


class TestCreate:
    def test_create_lands_active(self) -> None:
        student = _create()
        assert student.status is StudentStatus.ACTIVE
        assert student.is_active is True
        assert student.tenant_id == "school-a"
        assert student.student_code == "STU-0001"
        assert student.gender is Gender.FEMALE
        assert student.enrollment_date is not None
        assert student.version == 1

    def test_create_records_student_created(self) -> None:
        student = _create(guardian_name="Mary", guardian_phone="+123")
        events = student.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, StudentCreated)
        assert event.tenant_id == "school-a"
        assert event.student_id == str(student.id)
        assert event.status == "ACTIVE"
        assert event.guardian_name == "Mary"

    def test_create_explicit_enrollment_date_and_birth_date(self) -> None:
        student = _create(
            birth_date=date(1815, 12, 10),
            enrollment_date=date(2024, 9, 1),
        )
        assert student.birth_date == date(1815, 12, 10)
        assert student.enrollment_date == date(2024, 9, 1)

    def test_create_supplies_explicit_id(self) -> None:
        student = _create(student_id=StudentId("stu-abc"))
        assert str(student.id) == "stu-abc"


class TestUpdate:
    def test_field_edit_preserves_status(self) -> None:
        student = _create()
        student.pull_events()
        student.update(
            first_name="Augusta",
            phone="+1-555",
            guardian_phone="+2-555",
        )
        assert student.first_name == "Augusta"
        assert student.phone == "+1-555"
        assert student.guardian_phone == "+2-555"
        assert student.status is StudentStatus.ACTIVE
        assert student.version == 2
        events = student.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], StudentUpdated)

    def test_student_code_edit(self) -> None:
        student = _create()
        student.pull_events()
        student.update(student_code="STU-0002")
        assert student.student_code == "STU-0002"


class TestLifecycle:
    @pytest.mark.parametrize(
        "target",
        [
            StudentStatus.SUSPENDED,
            StudentStatus.GRADUATED,
            StudentStatus.TRANSFERRED,
        ],
    )
    def test_deactivate_to_soft_terminal_state(self, target) -> None:
        student = _create()
        student.pull_events()
        student.deactivate(target)
        assert student.status is target
        assert student.is_active is False
        assert student.version == 2
        events = student.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], StudentDeactivated)
        assert events[0].status == target.name

    def test_deactivate_requires_soft_terminal_target(self) -> None:
        student = _create()
        student.pull_events()
        with pytest.raises(ValueError):
            student.deactivate(StudentStatus.ACTIVE)

    def test_reactivate_restores_active(self) -> None:
        student = _create()
        student.pull_events()
        student.deactivate(StudentStatus.SUSPENDED)
        student.pull_events()
        student.activate()
        assert student.status is StudentStatus.ACTIVE
        assert student.is_active is True
        events = student.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], StudentActivated)

    def test_deactivate_already_inactive_is_noop(self) -> None:
        student = _create()
        student.pull_events()
        student.deactivate(StudentStatus.GRADUATED)
        student.pull_events()
        student.deactivate(StudentStatus.SUSPENDED)
        assert student.status is StudentStatus.GRADUATED
        assert student.pull_events() == []

    def test_activate_already_active_is_noop(self) -> None:
        student = _create()
        student.pull_events()
        student.activate()
        assert student.status is StudentStatus.ACTIVE
        assert student.pull_events() == []

    def test_no_delete_and_no_status_machine(self) -> None:
        # No delete()/remove() surface exists; the lifecycle is
        # ACTIVE <-> INACTIVE only (ADR-037 §5) — the aggregate carries
        # exactly the two transitions.
        assert not hasattr(Student, "delete")
        assert not hasattr(Student, "remove")
        assert not hasattr(Student, "mark_graduated")
        assert not hasattr(Student, "suspend")


class TestAnchorContract:
    def test_aggregate_never_navigates_consumers(self) -> None:
        # Reference-only anchor (ADR-037 §6): no relationship, no
        # navigation into enrollments/admission/assessment.
        assert "enrollments" not in Student.__dataclass_fields__
        assert "admission" not in Student.__dataclass_fields__
        assert "assessment" not in Student.__dataclass_fields__
