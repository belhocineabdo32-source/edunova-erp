"""BCMP-004 (Program BC) — application handler tests (ADR-031 §5/§6).

Covers: Create/Update/DeleteProgram + Create/Update/DeleteLevel handlers,
per-tenant program-code uniqueness (CONFLICT), per-program level-code
uniqueness (CONFLICT), parent-program same-tenant validation (VALIDATION),
unknown-field rejection (VALIDATION), version advance, and post-commit
event publication.

ACT-23 adds the ``requires_placement_test`` pass-through: one released column
(ADR-033 §20.8), no new command, and the unknown-field rejection above is what
keeps ``PlacementPolicy`` and the scoring vocabulary out.
"""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.domains.program.identifiers import LevelId
from app.domains.shared.identifier import ProgramId
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.program.level_repository import (
    SqlAlchemyLevelRepository,
)
from app.infrastructure.persistence.program.program_repository import (
    SqlAlchemyProgramRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.curriculum_repository import (
    CurriculumRepository as LegacyCurriculumRepository,
)


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE enrollments (id VARCHAR(36) PRIMARY KEY, "
                "program_id VARCHAR(36), level_id VARCHAR(36))"
            )
        )
        conn.execute(
            text(
                "CREATE TABLE groups (id VARCHAR(36) PRIMARY KEY, "
                "program_id VARCHAR(36), level_id VARCHAR(36))"
            )
        )
    Base.metadata.create_all(engine)
    s = Session(engine)
    try:
        yield s
    finally:
        s.close()
        engine.dispose()


@pytest.fixture
def publisher():
    return InMemoryEventPublisher()


@pytest.fixture
def app_layer(session, publisher):
    from app.application.program.commands import (
        CreateLevelCommand,
        CreateProgramCommand,
        DeleteLevelCommand,
        DeleteProgramCommand,
        UpdateLevelCommand,
        UpdateProgramCommand,
    )
    from app.application.program.handlers import (
        CreateLevelHandler,
        CreateProgramHandler,
        DeleteLevelHandler,
        DeleteProgramHandler,
        UpdateLevelHandler,
        UpdateProgramHandler,
        _LevelReferenceValidator,
        _ProgramReferenceValidator,
    )

    program_repo = SqlAlchemyProgramRepository(session, tenant_id="tenant-a")
    level_repo = SqlAlchemyLevelRepository(session, tenant_id="tenant-a")
    uow = SessionUnitOfWork(session)
    pv = _ProgramReferenceValidator(program_repo)
    lv = _LevelReferenceValidator(LegacyCurriculumRepository(session))
    return {
        "create_program": CreateProgramHandler(program_repo, uow, publisher, pv),
        "update_program": UpdateProgramHandler(program_repo, uow, publisher, pv),
        "delete_program": DeleteProgramHandler(program_repo, uow, publisher),
        "create_level": CreateLevelHandler(level_repo, uow, publisher, lv),
        "update_level": UpdateLevelHandler(level_repo, uow, publisher, lv),
        "delete_level": DeleteLevelHandler(level_repo, uow, publisher),
        "commands": {
            "create_program": CreateProgramCommand,
            "update_program": UpdateProgramCommand,
            "delete_program": DeleteProgramCommand,
            "create_level": CreateLevelCommand,
            "update_level": UpdateLevelCommand,
            "delete_level": DeleteLevelCommand,
        },
    }


def _seed_legacy_program(session, program_id="prog-parent", tenant="tenant-a", code="PARENT"):
    from app.models.program import Program as LegacyProgram

    s = Session(session.get_bind())
    try:
        s.add(
            LegacyProgram(
                id=program_id, school_id=tenant, tenant_id=tenant, version=1,
                code=code, name="Parent",
            )
        )
        s.commit()
    finally:
        s.close()


def _seed_legacy_curriculum(session, curriculum_id="cur-parent", program_id="prog-parent", tenant="tenant-a"):
    """ADR-044 Phase 1 (Q2): the Level parent is a Curriculum (created under
    a legacy Program row)."""
    from app.models.curriculum import Curriculum as LegacyCurriculum

    s = Session(session.get_bind())
    try:
        s.add(
            LegacyCurriculum(
                id=curriculum_id, school_id=tenant, tenant_id=tenant, version=1,
                program_id=program_id, code="CUR", name="Default",
            )
        )
        s.commit()
    finally:
        s.close()


def _tenant_app(session, publisher, tenant):
    from app.application.program.handlers import (
        CreateLevelHandler,
        CreateProgramHandler,
        _LevelReferenceValidator,
        _ProgramReferenceValidator,
    )

    program_repo = SqlAlchemyProgramRepository(session, tenant_id=tenant)
    pv = _ProgramReferenceValidator(program_repo)
    return {
        "create_program": CreateProgramHandler(
            program_repo, SessionUnitOfWork(session), publisher, pv
        ),
        "create_level": CreateLevelHandler(
            SqlAlchemyLevelRepository(session, tenant_id=tenant),
            SessionUnitOfWork(session),
            publisher,
            _LevelReferenceValidator(LegacyCurriculumRepository(session)),
        ),
    }


class TestCreateProgram:
    def test_creates_program(self, app_layer) -> None:
        from app.application.program.commands import CreateProgramCommand

        res = app_layer["create_program"].handle(
            CreateProgramCommand(tenant_id="tenant-a", code="P-1", name="Alpha")
        )
        assert res.is_success
        dto = res.unwrap()
        assert dto.code == "P-1"
        assert dto.tenant_id == "tenant-a"
        assert dto.version == 1

    def test_publishes_program_created_event(self, app_layer, publisher):
        from app.domains.program.events import ProgramCreated

        captured = []
        publisher.subscribe(ProgramCreated, captured.append)
        app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha"
            )
        )
        assert len(captured) == 1
        assert captured[0].tenant_id == "tenant-a"

    def test_duplicate_code_conflict_same_tenant(self, app_layer):
        first = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A"
            )
        )
        assert first.is_success
        second = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="B"
            )
        )
        assert second.is_failure
        assert second.error_or_none().code == "CONFLICT"

    def test_same_code_ok_different_tenant(self, app_layer, publisher, session):
        # per-tenant uniqueness (uq_program_code_per_school)
        b = _tenant_app(session, publisher, "tenant-b")
        a = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A"
            )
        )
        res = b["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-b", code="P-1", name="B"
            )
        )
        assert a.is_success and res.is_success

    def test_rejects_invalid_code(self, app_layer):
        res = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="X" * 21, name="A"
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "VALIDATION"


class TestUpdateProgram:
    def test_updates_details_and_versions(self, app_layer):
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A"
            )
        ).unwrap()
        res = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                ProgramId(created.id), {"name": "Beta", "is_active": False}
            )
        )
        assert res.is_success
        dto = res.unwrap()
        assert dto.name == "Beta"
        assert dto.is_active is False
        assert dto.version == 2

    def test_update_duplicate_code_conflict(self, app_layer):
        app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A"
            )
        )
        other = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-2", name="B"
            )
        ).unwrap()
        res = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                ProgramId(other.id), {"code": "P-1"}
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "CONFLICT"

    def test_update_unknown_field_rejected(self, app_layer):
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A"
            )
        ).unwrap()
        res = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                ProgramId(created.id), {"status": "ACTIVE"}
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "VALIDATION"

    def test_update_missing_program_not_found(self, app_layer):
        res = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                ProgramId("nope"), {"name": "X"}
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "NOT_FOUND"


class TestProgramRequiresPlacementTest:
    """ACT-23 — ``requires_placement_test`` through the application layer.

    ADR-033 §20.8 releases one column and **no command**: there is no
    ``SetPlacementRequirement`` handler, because a boolean detail is written by
    the existing create/update handlers under ``programs.update`` (§20.9).
    """

    def test_create_defaults_the_flag_to_false(self, app_layer):
        res = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha"
            )
        )
        assert res.is_success
        assert res.unwrap().requires_placement_test is False

    def test_create_honors_the_flag_and_persists_it(self, app_layer, session):
        from app.application.program.handlers import GetProgramByIdHandler
        from app.application.program.queries import GetProgramByIdQuery

        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha",
                requires_placement_test=True,
            )
        ).unwrap()
        assert created.requires_placement_test is True
        # Re-read through the query side: the flag round-trips the mapper, so
        # it is stored rather than merely echoed back by the command handler.
        fetched = GetProgramByIdHandler(
            SqlAlchemyProgramRepository(session, tenant_id="tenant-a")
        ).handle(GetProgramByIdQuery(ProgramId(created.id))).unwrap()
        assert fetched.requires_placement_test is True

    def test_created_event_carries_the_flag(self, app_layer, publisher):
        from app.domains.program.events import ProgramCreated

        captured = []
        publisher.subscribe(ProgramCreated, captured.append)
        app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha",
                requires_placement_test=True,
            )
        )
        assert len(captured) == 1
        assert captured[0].requires_placement_test is True

    def test_update_sets_and_clears_the_flag(self, app_layer):
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha"
            )
        ).unwrap()

        turned_on = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                ProgramId(created.id), {"requires_placement_test": True}
            )
        )
        assert turned_on.is_success
        assert turned_on.unwrap().requires_placement_test is True
        assert turned_on.unwrap().version == 2

        # Clearing is unguarded (§20.2): any placement record already taken
        # lives in Admission and is never rewritten from Program.
        turned_off = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                ProgramId(created.id), {"requires_placement_test": False}
            )
        )
        assert turned_off.is_success
        assert turned_off.unwrap().requires_placement_test is False
        assert turned_off.unwrap().version == 3

    def test_update_leaves_the_flag_untouched_when_omitted(self, app_layer):
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha",
                requires_placement_test=True,
            )
        ).unwrap()
        res = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                ProgramId(created.id), {"name": "Beta"}
            )
        )
        assert res.is_success
        assert res.unwrap().requires_placement_test is True

    def test_a_placement_policy_field_is_still_rejected(self, app_layer):
        """§20.8: exactly one column is released and ``PlacementPolicy``
        remains forbidden. The mutable-detail allowlist is the enforcement
        point, so a policy-shaped field is a VALIDATION failure, not a silent
        no-op."""
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha"
            )
        ).unwrap()
        for forbidden in (
            "placement_policy",
            "placement_score",
            "placement_band",
            "placement_grade",
            "recommended_level_id",
            "placement_fee",
        ):
            res = app_layer["update_program"].handle(
                app_layer["commands"]["update_program"](
                    ProgramId(created.id), {forbidden: True}
                )
            )
            assert res.is_failure, forbidden
            assert res.error_or_none().code == "VALIDATION", forbidden

    def test_the_flag_does_not_gate_deletion(self, app_layer):
        """Plan ACT-23 field 12: the flag alone gates nothing. An unreferenced
        program that requires a placement test still deletes — the gate §20.7
        authorizes is on Admission's ``Confirm`` command (ACT-25), not here."""
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha",
                requires_placement_test=True,
            )
        ).unwrap()
        res = app_layer["delete_program"].handle(
            app_layer["commands"]["delete_program"](ProgramId(created.id))
        )
        assert res.is_success


class TestDeleteProgram:
    def test_delete_unreferenced_program(self, app_layer, publisher):
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A"
            )
        ).unwrap()
        res = app_layer["delete_program"].handle(
            app_layer["commands"]["delete_program"](ProgramId(created.id))
        )
        assert res.is_success

    def test_delete_missing_program_not_found(self, app_layer):
        res = app_layer["delete_program"].handle(
            app_layer["commands"]["delete_program"](ProgramId("nope"))
        )
        assert res.is_failure
        assert res.error_or_none().code == "NOT_FOUND"


class TestCreateLevel:
    def test_creates_level_under_program(self, app_layer, session):
        _seed_legacy_curriculum(session)
        res = app_layer["create_level"].handle(
            app_layer["commands"]["create_level"](
                tenant_id="tenant-a", curriculum_id="cur-parent",
                code="L-1", name="One",
            )
        )
        assert res.is_success
        dto = res.unwrap()
        assert dto.curriculum_id == "cur-parent"
        assert dto.tenant_id == "tenant-a"
        assert dto.version == 1

    def test_publishes_level_created_event(self, app_layer, publisher, session):
        from app.domains.program.events import LevelCreated

        _seed_legacy_curriculum(session)
        captured = []
        publisher.subscribe(LevelCreated, captured.append)
        app_layer["create_level"].handle(
            app_layer["commands"]["create_level"](
                tenant_id="tenant-a", curriculum_id="cur-parent",
                code="L-1", name="One",
            )
        )
        assert len(captured) == 1
        assert captured[0].curriculum_id == "cur-parent"
        assert captured[0].tenant_id == "tenant-a"

    def test_missing_parent_program_validation(self, app_layer):
        res = app_layer["create_level"].handle(
            app_layer["commands"]["create_level"](
                tenant_id="tenant-a", curriculum_id="ghost",
                code="L-1", name="One",
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "VALIDATION"

    def test_parent_curriculum_other_tenant_validation(self, app_layer, session):
        _seed_legacy_program(session, tenant="tenant-b")
        _seed_legacy_curriculum(session, tenant="tenant-b")
        res = app_layer["create_level"].handle(
            app_layer["commands"]["create_level"](
                tenant_id="tenant-a", curriculum_id="cur-parent",
                code="L-1", name="One",
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "VALIDATION"

    def test_duplicate_code_in_curriculum_conflict(self, app_layer, session):
        _seed_legacy_curriculum(session)
        app_layer["create_level"].handle(
            app_layer["commands"]["create_level"](
                tenant_id="tenant-a", curriculum_id="cur-parent",
                code="L-1", name="One",
            )
        )
        res = app_layer["create_level"].handle(
            app_layer["commands"]["create_level"](
                tenant_id="tenant-a", curriculum_id="cur-parent",
                code="L-1", name="Again",
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "CONFLICT"

    def test_same_code_ok_in_other_curriculum(self, app_layer, session):
        _seed_legacy_program(session, program_id="prog-1")
        _seed_legacy_program(session, program_id="prog-2", code="PARENT_2")
        _seed_legacy_curriculum(session, curriculum_id="cur-1", program_id="prog-1")
        _seed_legacy_curriculum(session, curriculum_id="cur-2", program_id="prog-2")
        a = app_layer["create_level"].handle(
            app_layer["commands"]["create_level"](
                tenant_id="tenant-a", curriculum_id="cur-1", code="L-1", name="One",
            )
        )
        b = app_layer["create_level"].handle(
            app_layer["commands"]["create_level"](
                tenant_id="tenant-a", curriculum_id="cur-2", code="L-1", name="Two",
            )
        )
        assert a.is_success and b.is_success


class TestUpdateLevel:
    def test_updates_and_versions(self, app_layer, session):
        _seed_legacy_curriculum(session)
        created = app_layer["create_level"].handle(
            app_layer["commands"]["create_level"](
                tenant_id="tenant-a", curriculum_id="cur-parent",
                code="L-1", name="One",
            )
        ).unwrap()
        res = app_layer["update_level"].handle(
            app_layer["commands"]["update_level"](
                LevelId(created.id), {"name": "Two"}
            )
        )
        assert res.is_success
        assert res.unwrap().name == "Two"
        assert res.unwrap().version == 2

    def test_update_reparent_validates_parent(self, app_layer, session):
        _seed_legacy_program(session, program_id="prog-1")
        _seed_legacy_program(session, program_id="prog-2", code="PARENT_2")
        _seed_legacy_curriculum(session, curriculum_id="cur-1", program_id="prog-1")
        _seed_legacy_curriculum(session, curriculum_id="cur-2", program_id="prog-2")
        created = app_layer["create_level"].handle(
            app_layer["commands"]["create_level"](
                tenant_id="tenant-a", curriculum_id="cur-1",
                code="L-1", name="One",
            )
        ).unwrap()
        res = app_layer["update_level"].handle(
            app_layer["commands"]["update_level"](
                LevelId(created.id), {"curriculum_id": "cur-2"}
            )
        )
        assert res.is_success
        assert res.unwrap().curriculum_id == "cur-2"

    def test_update_reparent_to_ghost_validation(self, app_layer, session):
        _seed_legacy_curriculum(session)
        created = app_layer["create_level"].handle(
            app_layer["commands"]["create_level"](
                tenant_id="tenant-a", curriculum_id="cur-parent",
                code="L-1", name="One",
            )
        ).unwrap()
        res = app_layer["update_level"].handle(
            app_layer["commands"]["update_level"](
                LevelId(created.id), {"program_id": "ghost"}
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "VALIDATION"

    def test_update_unknown_field_rejected(self, app_layer, session):
        _seed_legacy_curriculum(session)
        created = app_layer["create_level"].handle(
            app_layer["commands"]["create_level"](
                tenant_id="tenant-a", curriculum_id="cur-parent",
                code="L-1", name="One",
            )
        ).unwrap()
        res = app_layer["update_level"].handle(
            app_layer["commands"]["update_level"](
                LevelId(created.id), {"sequence_number": 3}
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "VALIDATION"

    def test_update_duplicate_code_in_curriculum_conflict(self, app_layer, session):
        _seed_legacy_curriculum(session)
        app_layer["create_level"].handle(
            app_layer["commands"]["create_level"](
                tenant_id="tenant-a", curriculum_id="cur-parent",
                code="L-1", name="One",
            )
        )
        created = app_layer["create_level"].handle(
            app_layer["commands"]["create_level"](
                tenant_id="tenant-a", curriculum_id="cur-parent",
                code="L-2", name="Two",
            )
        ).unwrap()
        res = app_layer["update_level"].handle(
            app_layer["commands"]["update_level"](
                LevelId(created.id), {"code": "L-1"}
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "CONFLICT"

    def test_update_missing_level_not_found(self, app_layer):
        res = app_layer["update_level"].handle(
            app_layer["commands"]["update_level"](LevelId("nope"), {"name": "X"})
        )
        assert res.is_failure
        assert res.error_or_none().code == "NOT_FOUND"


class TestDeleteLevel:
    def test_delete_unreferenced_level(self, app_layer, session):
        _seed_legacy_curriculum(session)
        created = app_layer["create_level"].handle(
            app_layer["commands"]["create_level"](
                tenant_id="tenant-a", curriculum_id="cur-parent",
                code="L-1", name="One",
            )
        ).unwrap()
        res = app_layer["delete_level"].handle(
            app_layer["commands"]["delete_level"](LevelId(created.id))
        )
        assert res.is_success


class TestTenantIsolation:
    def test_create_program_only_visible_to_own_tenant(
        self, app_layer, session,
    ):
        res = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A"
            )
        )
        assert res.is_success
        from app.application.program.handlers import ListProgramsHandler

        other_repo = SqlAlchemyProgramRepository(session, tenant_id="tenant-b")
        other = ListProgramsHandler(other_repo).handle(
            __import__(
                "app.application.program.queries", fromlist=["ListProgramsQuery"]
            ).ListProgramsQuery()
        )
        assert other.unwrap() == []