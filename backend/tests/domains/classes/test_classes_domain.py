"""BCMP-012 (Classes BC) — Classes domain tests (ADR-039 §4/§5/§7/§R3).

Covers the ratified Class aggregate: creation lands ``is_active=true``
(legacy schema default — no status machine, R-7), field edits emit
ClassUpdated, deactivate/activate transitions emit
ClassDeactivated/ClassActivated (soft-terminal replaces delete — R-1),
``capacity``/``display_order`` legacy-parity attributes (R-04/R-05),
identity-only program/academic-year anchors (R-9), and the 4 v1 events
with ``tenant_id`` mandatory payloads (ADR-039 §7).
"""

from __future__ import annotations

import pytest

from app.domains.classes.entities.classes import Class
from app.domains.classes.events import (
    ClassActivated,
    ClassCreated,
    ClassDeactivated,
    ClassUpdated,
)
from app.domains.classes.identifiers import ClassId


def _base(**overrides) -> dict:
    payload = dict(
        tenant_id="school-1",
        program_id="prog-1",
        academic_year_id="year-1",
        code="CLS-01",
        name="Grade 10 Alpha",
        description="Morning batch",
        capacity=30,
        display_order=1,
    )
    payload.update(overrides)
    return payload


def _create_class(**overrides) -> Class:
    return Class.create(**_create(**overrides))


def _create(**overrides) -> dict:
    return _base(**overrides)


class TestCreate:
    def test_lands_active_with_defaults(self) -> None:
        entity = _create_class()
        assert entity.is_active is True
        assert entity.capacity == 30
        assert entity.display_order == 1
        assert entity.description == "Morning batch"
        assert entity.created_at is not None
        assert entity.updated_at is not None
        assert entity.version == 1

    def test_records_created_event(self) -> None:
        entity = _create_class()
        events = entity.pull_events()
        assert len(events) == 1
        created = events[0]
        assert isinstance(created, ClassCreated)
        assert created.class_id == str(entity.id)
        assert created.tenant_id == "school-1"
        assert created.program_id == "prog-1"
        assert created.academic_year_id == "year-1"
        assert created.code == "CLS-01"
        assert created.name == "Grade 10 Alpha"
        assert created.capacity == 30
        assert created.display_order == 1
        assert created.is_active is True

    def test_assigns_uuid_when_not_supplied(self) -> None:
        entity = _create_class()
        assert str(entity.id) != ""
        assert entity.id is not None

    def test_accepts_supplied_id(self) -> None:
        entity = _create_class(class_id=ClassId("cls-fixed"))
        assert str(entity.id) == "cls-fixed"

    def test_aggregate_type_is_class(self) -> None:
        entity = _create_class()
        event = entity.pull_events()[0]
        assert event.aggregate_type == "Class"
        assert event.aggregate_id == str(entity.id)


class TestUpdate:
    def test_field_edit_increments_version(self) -> None:
        entity = _create_class()
        entity.pull_events()
        entity.update(name="Grade 01 Beta", capacity=25)
        assert entity.name == "Grade 01 Beta"
        assert entity.capacity == 25
        assert entity.version == 2

    def test_emits_updated_event(self) -> None:
        entity = _create_class()
        entity.pull_events()
        entity.update(description="Evening batch", display_order=2)
        events = entity.pull_events()
        assert len(events) == 1
        updated = events[0]
        assert isinstance(updated, ClassUpdated)
        assert updated.description == "Evening batch"
        assert updated.display_order == 2
        assert updated.class_id == str(entity.id)
        assert updated.tenant_id == "school-1"
        assert updated.is_active is True

    def test_repoint_anchors(self) -> None:
        entity = _create_class()
        entity.pull_events()
        entity.update(program_id="prog-2", academic_year_id="year-2")
        assert entity.program_id == "prog-2"
        assert entity.academic_year_id == "year-2"

    def test_is_active_not_an_update_edge(self) -> None:
        entity = _create_class()
        entity.pull_events()
        entity.update(code="CLS-02")
        events = entity.pull_events()
        assert all(not isinstance(e, (ClassDeactivated, ClassActivated)) for e in events)


class TestDeactivateActivate:
    def test_deactivate_soft_terminal(self) -> None:
        entity = _create_class()
        entity.pull_events()
        entity.deactivate()
        assert entity.is_active is False
        assert entity.version == 2
        events = entity.pull_events()
        assert len(events) == 1
        deactivated = events[0]
        assert isinstance(deactivated, ClassDeactivated)
        assert deactivated.class_id == str(entity.id)
        assert deactivated.tenant_id == "school-1"

    def test_activate_restores(self) -> None:
        entity = _create_class()
        entity.pull_events()
        entity.deactivate()
        entity.pull_events()
        entity.activate()
        assert entity.is_active is True
        events = entity.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], ClassActivated)
        assert events[0].class_id == str(entity.id)
        assert events[0].tenant_id == "school-1"

    def test_events_are_frozen(self) -> None:
        entity = _create_class()
        event = entity.pull_events()[0]
        with pytest.raises(Exception):
            event.code = "mutated"  # type: ignore[misc]


class TestTenantByConstruction:
    def test_tenant_id_mandatory(self) -> None:
        entity = _create_class()
        assert entity.tenant_id == "school-1"

    def test_cross_tenant_creation(self) -> None:
        entity = _create_class(tenant_id="school-2")
        assert entity.tenant_id == "school-2"