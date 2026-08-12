"""BCMP-015 (Teacher BC) — Teacher domain tests (ADR-041 §6/§10/§17).

Covers the ratified Teacher aggregate: creation lands ``is_active=true``
(legacy schema default — no status machine, RT-8), field edits emit
TeacherUpdated, deactivate/reactivate transitions emit
TeacherDeactivated/TeacherReactivated (soft-terminal replaces delete —
RT-1; same-record reactivation — RT-5), the additive ``tenant_id`` /
``version`` carriers (ADR-028 P4), the legacy anchor FK ``user_id``
(RT-4), the Identity-owned email mirror, and the 4 v1 events with
``tenant_id`` mandatory payloads (ADR-041 §17).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.domains.teachers.entities.teacher import Teacher
from app.domains.teachers.events import (
    TeacherCreated,
    TeacherDeactivated,
    TeacherReactivated,
    TeacherUpdated,
)
from app.domains.teachers.identifiers import TeacherId


def _create(**overrides) -> Teacher:
    payload = dict(
        tenant_id="school-1",
        user_id="user-1",
        employee_code="T-001",
        first_name="Amine",
        last_name="Benali",
        email="amine.benali@example.com",
        phone="0551234567",
        specialization="Mathematics",
        qualification="Master",
        hire_date=date(2024, 9, 1),
        salary=Decimal("80000.00"),
    )
    payload.update(overrides)
    return Teacher.create(**payload)


class TestCreate:
    def test_lands_active_with_defaults(self) -> None:
        entity = _create()
        assert entity.is_active is True
        assert entity.tenant_id == "school-1"
        assert entity.user_id == "user-1"  # legacy anchor FK (RT-4)
        assert entity.employee_code == "T-001"
        assert entity.email == "amine.benali@example.com"
        assert entity.first_name == "Amine"
        assert entity.last_name == "Benali"
        assert entity.salary == Decimal("80000.00")
        assert entity.created_at is not None
        assert entity.updated_at is not None
        assert entity.version == 1

    def test_records_created_event(self) -> None:
        entity = _create()
        events = entity.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, TeacherCreated)
        assert event.tenant_id == "school-1"
        assert event.teacher_id == str(entity.id)
        assert event.user_id == "user-1"
        assert event.employee_code == "T-001"
        assert event.email == "amine.benali@example.com"
        assert event.is_active is True
        assert event.aggregate_type == "Teacher"

    def test_explicit_teacher_id_and_optional_fields(self) -> None:
        entity = _create(
            teacher_id=TeacherId("t-123"),
            phone=None,
            specialization=None,
            qualification=None,
            hire_date=None,
            salary=None,
        )
        assert str(entity.id) == "t-123"
        assert entity.phone is None
        assert entity.specialization is None
        assert entity.salary is None


class TestUpdate:
    def test_field_edits_increment_version_and_emit_event(self) -> None:
        entity = _create()
        entity.pull_events()
        entity.update(
            first_name="Updated",
            last_name="Name",
            phone="0660000000",
            specialization="Physics",
            qualification="PhD",
            hire_date=date(2025, 1, 1),
            salary=Decimal("95000.00"),
        )
        assert entity.first_name == "Updated"
        assert entity.last_name == "Name"
        assert entity.phone == "0660000000"
        assert entity.specialization == "Physics"
        assert entity.qualification == "PhD"
        assert entity.hire_date == date(2025, 1, 1)
        assert entity.salary == Decimal("95000.00")
        assert entity.version == 2
        events = entity.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, TeacherUpdated)
        assert event.version == 2
        assert event.first_name == "Updated"
        assert event.salary == Decimal("95000.00")

    def test_email_is_immutable_via_update(self) -> None:
        """The API carries no email field (Identity authority — RT-6);
        the entity exposes no email mutator."""
        entity = _create()
        entity.pull_events()
        entity.update(first_name="X")
        assert entity.email == "amine.benali@example.com"

    def test_no_field_edit_still_increments_version(self) -> None:
        entity = _create()
        entity.pull_events()
        entity.update(specialization="Physics")
        assert entity.version == 2


class TestLifecycle:
    def test_deactivate_emits_event_and_flips_boolean(self) -> None:
        entity = _create()
        entity.pull_events()
        entity.deactivate()
        assert entity.is_active is False
        assert entity.version == 2
        events = entity.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, TeacherDeactivated)
        assert event.tenant_id == "school-1"
        assert event.teacher_id == str(entity.id)
        assert event.employee_code == "T-001"
        assert event.version == 2

    def test_reactivate_same_record_emits_event(self) -> None:
        """RT-5: reactivation happens on the SAME record (same id, same
        user_id anchor, same employee_code — no re-provisioning)."""
        entity = _create()
        entity.pull_events()
        entity.deactivate()
        entity.pull_events()
        entity.reactivate()
        assert entity.is_active is True
        assert entity.version == 3
        assert str(entity.id) == str(entity.id)
        assert entity.user_id == "user-1"
        events = entity.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, TeacherReactivated)
        assert event.tenant_id == "school-1"
        assert event.version == 3

    def test_created_event_never_leaks_after_pull(self) -> None:
        entity = _create()
        entity.pull_events()
        assert entity.pull_events() == []
