"""ADR-044 Phase 1 (Q1/Q3) — domain tests for the Curriculum + Scope
aggregates.

Covers: aggregate creation (events, defaults), detail update surface
(no status field — boolean is_active only), code value-object validation,
rejected fields, delete flow, and the ratified event payloads
(curriculum_id/program_id/tenant_id + scope level_id present; no
fabricated concepts).
"""

from __future__ import annotations

import pytest

from app.domains.program.entities.curriculum import Curriculum
from app.domains.program.entities.scope import Scope
from app.domains.program.events import (
    CurriculumCreated,
    CurriculumDeleted,
    CurriculumUpdated,
    ScopeCreated,
    ScopeDeleted,
    ScopeUpdated,
)
from app.domains.program.exceptions import (
    InvalidCurriculumConfigurationError,
    InvalidScopeConfigurationError,
)
from app.domains.program.value_objects import CurriculumCode, ScopeCode


# --------------------------------------------------------------------------
# Curriculum aggregate (Q1)
# --------------------------------------------------------------------------

class TestCurriculumCreate:
    def test_create_sets_defaults(self) -> None:
        c = Curriculum.create(
            tenant_id="t-1", program_id="prog-1", code="CUR-1", name="Alpha",
        )
        assert c.tenant_id == "t-1"
        assert c.program_id == "prog-1"
        assert c.code == CurriculumCode("CUR-1")
        assert c.name == "Alpha"
        assert c.description is None
        assert c.display_order == 1
        assert c.is_active is True
        assert c.version == 1

    def test_create_records_event(self) -> None:
        c = Curriculum.create(
            tenant_id="t-1", program_id="prog-1", code="CUR-1", name="Alpha",
            description="Main", display_order=2, is_active=False,
        )
        events = c.pull_events()
        assert len(events) == 1
        ev = events[0]
        assert isinstance(ev, CurriculumCreated)
        assert ev.curriculum_id == c.id
        assert ev.program_id == "prog-1"
        assert ev.tenant_id == "t-1"
        assert ev.code == "CUR-1"
        assert ev.description == "Main"
        assert ev.display_order == 2
        assert ev.is_active is False


class TestCurriculumUpdate:
    def test_update_details(self) -> None:
        c = Curriculum.create(tenant_id="t-1", program_id="p", code="C", name="A")
        c.apply_update({"name": "B", "is_active": False, "display_order": 3})
        assert c.name == "B"
        assert c.is_active is False
        assert c.display_order == 3
        assert c.version == 2

    def test_update_records_event(self) -> None:
        c = Curriculum.create(tenant_id="t-1", program_id="p", code="C", name="A")
        c.pull_events()  # discard the create event
        c.apply_update({"name": "B"})
        events = c.pull_events()
        assert len(events) == 1
        ev = events[0]
        assert isinstance(ev, CurriculumUpdated)
        assert ev.program_id == "p"
        assert ev.changed == {"name": ("A", "B")}

    def test_update_unknown_field_rejected(self) -> None:
        c = Curriculum.create(tenant_id="t-1", program_id="p", code="C", name="A")
        with pytest.raises(InvalidCurriculumConfigurationError):
            c.apply_update({"status": "ACTIVE"})
        with pytest.raises(InvalidCurriculumConfigurationError):
            c.apply_update({"book_product": "x"})


class TestCurriculumDelete:
    def test_mark_deleted_records_event(self) -> None:
        c = Curriculum.create(tenant_id="t-1", program_id="p", code="C", name="A")
        c.pull_events()  # discard the create event
        c.mark_deleted()
        events = c.pull_events()
        assert isinstance(events[0], CurriculumDeleted)
        assert events[0].curriculum_id == c.id
        assert events[0].program_id == "p"


class TestCurriculumCode:
    def test_rejects_empty_and_long(self) -> None:
        with pytest.raises(ValueError):
            CurriculumCode("")
        with pytest.raises(ValueError):
            CurriculumCode("X" * 21)
        assert CurriculumCode("CUR").value == "CUR"


# --------------------------------------------------------------------------
# Scope aggregate (Q3)
# --------------------------------------------------------------------------

class TestScopeCreate:
    def test_create_sets_defaults(self) -> None:
        s = Scope.create(tenant_id="t-1", level_id="lvl-1", code="U-1", name="Unit 1")
        assert s.tenant_id == "t-1"
        assert s.level_id == "lvl-1"
        assert s.code == ScopeCode("U-1")
        assert s.name == "Unit 1"
        assert s.description is None
        assert s.display_order == 1
        assert s.is_active is True
        assert s.version == 1

    def test_create_records_event(self) -> None:
        s = Scope.create(
            tenant_id="t-1", level_id="lvl-1", code="U-1", name="Unit 1",
            description="Scope", display_order=2, is_active=False,
        )
        events = s.pull_events()
        assert len(events) == 1
        ev = events[0]
        assert isinstance(ev, ScopeCreated)
        assert ev.scope_id == s.id
        assert ev.level_id == "lvl-1"
        assert ev.tenant_id == "t-1"
        assert ev.display_order == 2
        assert ev.is_active is False


class TestScopeUpdate:
    def test_update_details(self) -> None:
        s = Scope.create(tenant_id="t-1", level_id="l", code="U", name="A")
        s.apply_update({"name": "B", "is_active": False})
        assert s.name == "B"
        assert s.is_active is False
        assert s.version == 2

    def test_update_records_event(self) -> None:
        s = Scope.create(tenant_id="t-1", level_id="lvl", code="U", name="A")
        s.pull_events()  # discard the create event
        s.apply_update({"name": "B"})
        events = s.pull_events()
        ev = events[0]
        assert isinstance(ev, ScopeUpdated)
        assert ev.level_id == "lvl"
        assert ev.changed == {"name": ("A", "B")}

    def test_update_unknown_field_rejected(self) -> None:
        s = Scope.create(tenant_id="t-1", level_id="l", code="U", name="A")
        with pytest.raises(InvalidScopeConfigurationError):
            s.apply_update({"assessment_type": "x"})


class TestScopeDelete:
    def test_mark_deleted_records_event(self) -> None:
        s = Scope.create(tenant_id="t-1", level_id="lvl", code="U", name="A")
        s.pull_events()  # discard the create event
        s.mark_deleted()
        events = s.pull_events()
        assert isinstance(events[0], ScopeDeleted)
        assert events[0].level_id == "lvl"


class TestScopeCode:
    def test_rejects_empty_and_long(self) -> None:
        with pytest.raises(ValueError):
            ScopeCode("")
        with pytest.raises(ValueError):
            ScopeCode("X" * 21)
        assert ScopeCode("U-1").value == "U-1"
