"""BCMP-011 (Academic Years BC) — domain tests (ADR-038 §4/§5).

Covers: the AcademicYear aggregate 1:1 shape (9 ratified fields +
tenant + version), create semantics (PLANNED, or ACTIVE when created
as current — legacy service parity; the create DTO carries no status),
the ACTIVE <-> INACTIVE lifecycle ONLY (no status machine —
transitions between inactive states are rejected; close targets a
soft-terminal state; reactivate restores), soft-terminal close /
reactivate events, the dual-flag single rule (set_current /
demote_from_current / clear_current — ADR-038 R-7), the is_active
projection, and the reference-only anchor contract (no navigation into
consumers).
"""

from __future__ import annotations

from datetime import date

import pytest

from app.domains.academic_year.entities.academic_year import (
    AcademicYear,
    AcademicYearStatus,
)
from app.domains.academic_year.events.academic_year_closed import (
    AcademicYearClosed,
)
from app.domains.academic_year.events.academic_year_created import (
    AcademicYearCreated,
)
from app.domains.academic_year.events.academic_year_reactivated import (
    AcademicYearReactivated,
)
from app.domains.academic_year.events.academic_year_updated import (
    AcademicYearUpdated,
)
from app.domains.academic_year.identifiers import AcademicYearId


def _create(**kw) -> AcademicYear:
    return AcademicYear.create(
        tenant_id=kw.pop("tenant_id", "school-a"),
        name=kw.pop("name", "2025-2026"),
        start_date=kw.pop("start_date", date(2025, 9, 1)),
        end_date=kw.pop("end_date", date(2026, 6, 30)),
        **kw,
    )


class TestCreate:
    def test_create_lands_planned_by_default(self) -> None:
        year = _create()
        assert year.status is AcademicYearStatus.PLANNED
        assert year.is_active is False
        assert year.is_current is False
        assert year.tenant_id == "school-a"
        assert year.name == "2025-2026"
        assert year.version == 1

    def test_create_as_current_lands_active(self) -> None:
        year = _create(is_current=True)
        assert year.status is AcademicYearStatus.ACTIVE
        assert year.is_active is True
        assert year.is_current is True

    def test_create_records_academic_year_created(self) -> None:
        year = _create()
        events = year.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, AcademicYearCreated)
        assert event.tenant_id == "school-a"
        assert event.academic_year_id == str(year.id)
        assert event.status == "PLANNED"
        assert event.is_current is False

    def test_create_supplies_explicit_id(self) -> None:
        year = _create(academic_year_id=AcademicYearId("year-abc"))
        assert str(year.id) == "year-abc"


class TestUpdate:
    def test_field_edit_preserves_status_and_current(self) -> None:
        year = _create()
        year.pull_events()
        year.update(name="2025-2026 v2")
        assert year.name == "2025-2026 v2"
        assert year.status is AcademicYearStatus.PLANNED
        assert year.is_current is False
        assert year.version == 2
        events = year.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AcademicYearUpdated)

    def test_date_edit(self) -> None:
        year = _create()
        year.pull_events()
        year.update(
            start_date=date(2025, 10, 1),
            end_date=date(2026, 7, 31),
        )
        assert year.start_date == date(2025, 10, 1)
        assert year.end_date == date(2026, 7, 31)


class TestLifecycle:
    @pytest.mark.parametrize(
        "target",
        [
            AcademicYearStatus.CLOSED,
            AcademicYearStatus.ARCHIVED,
        ],
    )
    def test_close_to_soft_terminal_state(self, target) -> None:
        year = _create(is_current=True)
        year.pull_events()
        year.close(target)
        assert year.status is target
        assert year.is_active is False
        assert year.version == 2
        events = year.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AcademicYearClosed)
        assert events[0].status == target.name

    def test_close_requires_soft_terminal_target(self) -> None:
        year = _create(is_current=True)
        year.pull_events()
        with pytest.raises(ValueError):
            year.close(AcademicYearStatus.ACTIVE)

    def test_reactivate_restores_active(self) -> None:
        year = _create(is_current=True)
        year.pull_events()
        year.close(AcademicYearStatus.CLOSED)
        year.pull_events()
        year.reactivate()
        assert year.status is AcademicYearStatus.ACTIVE
        assert year.is_active is True
        events = year.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AcademicYearReactivated)

    def test_close_already_inactive_is_noop(self) -> None:
        year = _create()
        year.pull_events()
        year.close(AcademicYearStatus.CLOSED)
        assert year.status is AcademicYearStatus.PLANNED
        assert year.pull_events() == []

    def test_reactivate_already_active_is_noop(self) -> None:
        year = _create(is_current=True)
        year.pull_events()
        year.reactivate()
        assert year.pull_events() == []

    def test_planned_cannot_transition_to_archived_via_close(self) -> None:
        # Lifecycle is ACTIVE <-> INACTIVE ONLY — a non-ACTIVE year
        # never moves between inactive states through close()
        # (idempotent noop; the 400 for inactive->inactive is enforced
        # at the application layer).
        year = _create()
        year.pull_events()
        year.close(AcademicYearStatus.ARCHIVED)
        assert year.status is AcademicYearStatus.PLANNED


class TestCurrentSwitchRule:
    """ADR-038 R-7 single rule: is_current=True => ACTIVE; switching
    current auto-closes the previous current (demote); clearing the
    flag does NOT close the year (legacy parity)."""

    def test_set_current_activates_planned_year(self) -> None:
        year = _create()
        year.pull_events()
        year.set_current()
        assert year.is_current is True
        assert year.status is AcademicYearStatus.ACTIVE
        events = year.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AcademicYearReactivated)

    def test_set_current_already_current_is_noop(self) -> None:
        year = _create(is_current=True)
        year.pull_events()
        year.set_current()
        assert year.pull_events() == []

    def test_demote_from_current_closes_active_year(self) -> None:
        year = _create(is_current=True)
        year.pull_events()
        year.demote_from_current()
        assert year.is_current is False
        assert year.status is AcademicYearStatus.CLOSED
        events = year.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AcademicYearClosed)
        assert events[0].status == "CLOSED"

    def test_clear_current_only_clears_flag(self) -> None:
        year = _create(is_current=True)
        year.pull_events()
        year.clear_current()
        assert year.is_current is False
        assert year.status is AcademicYearStatus.ACTIVE
        events = year.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AcademicYearUpdated)


class TestAnchorContract:
    def test_aggregate_carries_no_consumer_navigation(self) -> None:
        year = _create()
        # Reference-only anchor contract (ADR-038 §6): the aggregate
        # exposes no relationships/navigation into classes or any
        # consumer table.
        assert not hasattr(year, "classes")
        assert not hasattr(year, "enrollments")
        assert set(vars(year)) == {
            "id",
            "tenant_id",
            "name",
            "start_date",
            "end_date",
            "status",
            "is_current",
            "created_at",
            "updated_at",
            "_version",
            "_base_version",
            "_events",
        }