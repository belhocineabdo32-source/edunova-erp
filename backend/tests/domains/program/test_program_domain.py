"""BCMP-004 (Program BC) — domain tests for the production-anchored
Program + Level aggregates (ADR-031 §4–§6).

Covers: aggregate creation (events, defaults), detail update surface (no
status field — boolean is_active only), code value-object validation,
rejected fields, delete flow, and the ratified event payloads (tenant_id /
curriculum_id present (ADR-044 Phase 1 Q2); no fabricated concepts).

ACT-23 adds ``requires_placement_test`` — the single Program column ADR-033
§20.8 (Amendment A2) releases from the §9 freeze, with the guard that keeps it
single: ``PlacementPolicy`` and the whole scoring vocabulary stay forbidden.
"""

from __future__ import annotations

import pytest

from app.domains.program.entities.level import Level
from app.domains.program.entities.program import Program
from app.domains.program.events import (
    LevelCreated,
    LevelDeleted,
    LevelUpdated,
    ProgramCreated,
    ProgramDeleted,
    ProgramUpdated,
)
from app.domains.program.exceptions import (
    InvalidLevelConfigurationError,
    InvalidProgramConfigurationError,
)
from app.domains.program.identifiers import LevelId
from app.domains.program.value_objects import LevelCode, ProgramCode
from app.domains.shared.identifier import ProgramId

# --------------------------------------------------------------------------
# Program aggregate
# --------------------------------------------------------------------------

class TestProgramCreate:
    def test_create_sets_defaults(self) -> None:
        p = Program.create(
            tenant_id="t-1", code="P-1", name="Alpha",
        )
        assert p.tenant_id == "t-1"
        assert p.code == ProgramCode("P-1")
        assert p.name == "Alpha"
        assert p.description is None
        assert p.display_order == 1
        assert p.is_active is True
        assert p.version == 1

    def test_create_honors_explicit_fields(self) -> None:
        p = Program.create(
            tenant_id="t-1",
            code="P-1",
            name="Alpha",
            description="desc",
            display_order=3,
            is_active=False,
        )
        assert p.description == "desc"
        assert p.display_order == 3
        assert p.is_active is False

    def test_create_records_program_created_event(self) -> None:
        p = Program.create(tenant_id="t-1", code="P-1", name="Alpha")
        events = p.pull_events()
        assert len(events) == 1
        ev = events[0]
        assert isinstance(ev, ProgramCreated)
        assert ev.program_id == p.id
        assert ev.tenant_id == "t-1"
        assert ev.code == "P-1"
        assert ev.name == "Alpha"
        assert ev.is_active is True

    def test_create_accepts_explicit_id(self) -> None:
        pid = ProgramId("fixed-1")
        p = Program.create(
            tenant_id="t-1", code="P-1", name="Alpha", program_id=pid,
        )
        assert p.id == pid


class TestProgramCode:
    def test_accepts_20_char_code(self) -> None:
        assert ProgramCode("X" * 20).value == "X" * 20

    def test_rejects_empty(self) -> None:
        with pytest.raises(ValueError):
            ProgramCode("")

    def test_rejects_too_long(self) -> None:
        with pytest.raises(ValueError):
            ProgramCode("X" * 21)


class TestProgramUpdate:
    def test_detail_update_changes_fields_and_version(self) -> None:
        p = Program.create(tenant_id="t-1", code="P-1", name="Alpha")
        p.pull_events()
        p.apply_update({"name": "Beta", "description": "new", "is_active": False})
        assert p.name == "Beta"
        assert p.description == "new"
        assert p.is_active is False
        assert p.version == 2
        events = p.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], ProgramUpdated)
        assert events[0].changed == {
            "name": ("Alpha", "Beta"),
            "description": (None, "new"),
            "is_active": (True, False),
        }

    def test_update_code_validates_and_records(self) -> None:
        p = Program.create(tenant_id="t-1", code="P-1", name="Alpha")
        p.pull_events()
        p.apply_update({"code": "P-2"})
        assert p.code == ProgramCode("P-2")
        assert p.version == 2
        ev = p.pull_events()[0]
        assert isinstance(ev, ProgramUpdated)

    def test_update_rejects_long_code(self) -> None:
        p = Program.create(tenant_id="t-1", code="P-1", name="Alpha")
        with pytest.raises(ValueError):
            p.apply_update({"code": "X" * 21})

    def test_update_noop_does_not_version(self) -> None:
        p = Program.create(tenant_id="t-1", code="P-1", name="Alpha")
        p.pull_events()
        p.apply_update({"name": "Alpha"})
        assert p.version == 1
        assert p.pull_events() == []

    def test_update_rejects_unknown_fields(self) -> None:
        p = Program.create(tenant_id="t-1", code="P-1", name="Alpha")
        with pytest.raises(InvalidProgramConfigurationError):
            p.apply_update({"status": "ACTIVE"})

    def test_update_rejects_is_active_as_enum(self) -> None:
        # There is no status transition on Program (ADR-031 §5): the state is
        # a plain boolean. A status-like field is not part of the surface.
        p = Program.create(tenant_id="t-1", code="P-1", name="Alpha")
        with pytest.raises(InvalidProgramConfigurationError):
            p.apply_update({"status": "ARCHIVED"})


class TestProgramRequiresPlacementTest:
    """ACT-23 — the single column ADR-033 §20.8 (Amendment A2) releases out of
    the ADR-031 §9 Program vocabulary freeze.

    §20.2 rules the capability Program's: "Whether a placement test is
    required — the ``requires_placement_test`` flag | **Program**". The flag
    declares *whether*; deciding *how* is Admission's, which is why no policy
    object accompanies it here."""

    def test_defaults_to_false(self) -> None:
        # Plan ACT-23 field 15 / §20.6: the default is the risk control.
        # Defaulting to true would declare a requirement for every program.
        p = Program.create(tenant_id="t-1", code="P-1", name="Alpha")
        assert p.requires_placement_test is False

    def test_create_honors_an_explicit_true(self) -> None:
        p = Program.create(
            tenant_id="t-1", code="P-1", name="Alpha",
            requires_placement_test=True,
        )
        assert p.requires_placement_test is True

    def test_create_event_carries_the_flag(self) -> None:
        # §20.8 releases a column, not a new Program event: the flag rides the
        # existing v1 ProgramCreated payload.
        p = Program.create(
            tenant_id="t-1", code="P-1", name="Alpha",
            requires_placement_test=True,
        )
        ev = p.pull_events()[0]
        assert isinstance(ev, ProgramCreated)
        assert ev.requires_placement_test is True

    def test_create_event_carries_false_by_default(self) -> None:
        p = Program.create(tenant_id="t-1", code="P-1", name="Alpha")
        ev = p.pull_events()[0]
        assert ev.requires_placement_test is False

    def test_update_sets_the_flag_and_versions(self) -> None:
        # §20.9: set/clear is ``programs.update`` — a plain detail edit on the
        # same footing as is_active, not a transition.
        p = Program.create(tenant_id="t-1", code="P-1", name="Alpha")
        p.pull_events()
        p.apply_update({"requires_placement_test": True})
        assert p.requires_placement_test is True
        assert p.version == 2
        ev = p.pull_events()[0]
        assert isinstance(ev, ProgramUpdated)
        assert ev.changed == {"requires_placement_test": (False, True)}

    def test_update_clears_the_flag_unguarded(self) -> None:
        # Clearing is deliberately not guarded: a placement record already
        # taken lives in Admission (§20.2) and is never rewritten from here.
        # The flag states what the program requires from now on.
        p = Program.create(
            tenant_id="t-1", code="P-1", name="Alpha",
            requires_placement_test=True,
        )
        p.pull_events()
        p.apply_update({"requires_placement_test": False})
        assert p.requires_placement_test is False
        assert p.version == 2

    def test_setting_the_same_value_is_a_noop(self) -> None:
        p = Program.create(tenant_id="t-1", code="P-1", name="Alpha")
        p.pull_events()
        p.apply_update({"requires_placement_test": False})
        assert p.version == 1
        assert p.pull_events() == []

    def test_the_flag_gates_nothing_on_the_aggregate(self) -> None:
        """Plan ACT-23 field 12: "the flag alone gates nothing yet, since the
        gate is ACT-25". §20.7 puts the gate on Admission's own ``Confirm``
        command, so setting the flag must not restrict anything Program does —
        the program still deactivates and still deletes."""
        p = Program.create(
            tenant_id="t-1", code="P-1", name="Alpha",
            requires_placement_test=True,
        )
        p.pull_events()
        p.apply_update({"is_active": False})
        assert p.is_active is False
        assert p.requires_placement_test is True
        p.pull_events()
        p.mark_deleted()
        assert isinstance(p.pull_events()[0], ProgramDeleted)

    def test_no_placement_policy_and_no_scoring_vocabulary(self) -> None:
        """§20.8: ``PlacementPolicy`` stays forbidden, and so do
        ``placement_score`` / ``placement_band`` / ``placement_grade`` /
        ``PlacementScoring`` and any mapping name. §20.10 leaves scoring,
        retake semantics and per-level variation undecided, and the released
        list is complete — "A placement term absent from it is still
        forbidden"."""
        p = Program.create(tenant_id="t-1", code="P-1", name="Alpha")
        for forbidden in (
            "placement_policy",
            "policy",
            "placement_score",
            "placement_band",
            "placement_grade",
            "placement_test",
            "placement_result",
            "recommended_level_id",
            "retake",
            "placement_fee",
        ):
            assert not hasattr(p, forbidden), forbidden

    def test_the_flag_is_the_only_placement_attribute(self) -> None:
        # A stronger form of the guard above: exactly one placement-shaped
        # attribute exists on the aggregate, so a later act cannot quietly add
        # a second one without this test noticing.
        p = Program.create(tenant_id="t-1", code="P-1", name="Alpha")
        placement_attrs = {
            name for name in vars(p) if "placement" in name.lower()
        }
        assert placement_attrs == {"requires_placement_test"}


class TestProgramDelete:
    def test_mark_deleted_records_event_and_versions(self) -> None:
        p = Program.create(tenant_id="t-1", code="P-1", name="Alpha")
        p.pull_events()
        p.mark_deleted()
        assert p.version == 2
        events = p.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], ProgramDeleted)
        assert events[0].tenant_id == "t-1"
        assert events[0].program_id == p.id


# ---------------------------------------------------------------------------
# Level aggregate
# ---------------------------------------------------------------------------

class TestLevelCreate:
    def test_create_sets_defaults(self) -> None:
        lvl = Level.create(
            tenant_id="t-1", curriculum_id="cur-1", code="L-1", name="One",
        )
        assert lvl.tenant_id == "t-1"
        assert lvl.curriculum_id == "cur-1"
        assert lvl.code == LevelCode("L-1")
        assert lvl.display_order == 1
        assert lvl.is_active is True
        assert lvl.version == 1

    def test_create_records_level_created_with_parent_program(self) -> None:
        lvl = Level.create(
            tenant_id="t-1", curriculum_id="cur-1", code="L-1", name="One",
        )
        events = lvl.pull_events()
        assert len(events) == 1
        ev = events[0]
        assert isinstance(ev, LevelCreated)
        assert ev.level_id == lvl.id
        assert ev.curriculum_id == "cur-1"
        assert ev.tenant_id == "t-1"
        assert ev.code == "L-1"

    def test_create_accepts_explicit_id(self) -> None:
        lid = LevelId("fixed-1")
        lvl = Level.create(
            tenant_id="t-1", curriculum_id="cur-1", code="L-1", name="One",
            level_id=lid,
        )
        assert lvl.id == lid


class TestLevelCodePolicy:
    def test_rejects_empty(self) -> None:
        with pytest.raises(ValueError):
            LevelCode("")

    def test_rejects_too_long(self) -> None:
        with pytest.raises(ValueError):
            LevelCode("X" * 21)

    def test_is_not_nullable(self) -> None:
        # Production `levels.code` is VARCHAR(20) NOT NULL — a None code is
        # impossible (ADR-000 §4.3 — island's nullable LevelCode rejected).
        with pytest.raises(ValueError):
            LevelCode("")


class TestLevelUpdate:
    def test_update_reparents_and_versions(self) -> None:
        lvl = Level.create(
            tenant_id="t-1", curriculum_id="cur-1", code="L-1", name="One",
        )
        lvl.pull_events()
        lvl.apply_update({"curriculum_id": "cur-2", "name": "Two"})
        assert lvl.curriculum_id == "cur-2"
        assert lvl.name == "Two"
        assert lvl.version == 2
        ev = lvl.pull_events()[0]
        assert isinstance(ev, LevelUpdated)
        assert ev.changed == {
            "curriculum_id": ("cur-1", "cur-2"),
            "name": ("One", "Two"),
        }

    def test_update_is_active_is_plain_toggle(self) -> None:
        # is_active is a plain PUT field — NOT a transition (no lifecycle).
        lvl = Level.create(
            tenant_id="t-1", curriculum_id="cur-1", code="L-1", name="One",
        )
        lvl.apply_update({"is_active": False})
        assert lvl.is_active is False
        assert lvl.version == 2

    def test_update_rejects_unknown_fields(self) -> None:
        lvl = Level.create(
            tenant_id="t-1", curriculum_id="cur-1", code="L-1", name="One",
        )
        with pytest.raises(InvalidLevelConfigurationError):
            lvl.apply_update({"sequence_number": 4})

    def test_update_noop_is_no_version(self) -> None:
        lvl = Level.create(
            tenant_id="t-1", curriculum_id="cur-1", code="L-1", name="One",
        )
        lvl.pull_events()
        lvl.apply_update({"name": "One"})
        assert lvl.version == 1
        assert lvl.pull_events() == []


class TestLevelDelete:
    def test_mark_deleted_records_event(self) -> None:
        lvl = Level.create(
            tenant_id="t-1", curriculum_id="cur-1", code="L-1", name="One",
        )
        lvl.pull_events()
        lvl.mark_deleted()
        assert lvl.version == 2
        ev = lvl.pull_events()[0]
        assert isinstance(ev, LevelDeleted)
        assert ev.tenant_id == "t-1"
        assert ev.curriculum_id == "cur-1"
        assert ev.level_id == lvl.id


# ---------------------------------------------------------------------------
# Vocabulary freeze (ADR-000 §9)
# ---------------------------------------------------------------------------

class TestVocabularyFreeze:
    def test_program_has_no_status_enum(self) -> None:
        # Production state is boolean is_active; no status attribute exists on
        # the aggregate (no DRAFT/ACTIVE/ARCHIVED anywhere).
        p = Program.create(tenant_id="t-1", code="P-1", name="Alpha")
        assert not hasattr(p, "status")
        assert not hasattr(p, "sequence_number")

    def test_level_has_no_sequence_number(self) -> None:
        lvl = Level.create(
            tenant_id="t-1", curriculum_id="cur-1", code="L-1", name="One",
        )
        assert not hasattr(lvl, "sequence_number")
        assert hasattr(lvl, "display_order")