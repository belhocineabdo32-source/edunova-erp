"""BCMP-004 (Program BC) — application handler tests (ADR-031 §5/§6).

Covers: Create/Update/DeleteProgram + Create/Update/DeleteLevel handlers,
per-tenant program-code uniqueness (CONFLICT), per-program level-code
uniqueness (CONFLICT), parent-program same-tenant validation (VALIDATION),
unknown-field rejection (VALIDATION), version advance, and post-commit
event publication.

ACT-23 adds the ``requires_placement_test`` pass-through: one released column
(ADR-033 §20.8), no new command, and the unknown-field rejection above is what
keeps ``PlacementPolicy`` and the scoring vocabulary out.

R-2.2 adds the ``subject_id`` pass-through and its same-tenant Subject
existence check (VALIDATION), asserted in ``TestProgramSubjectReference``.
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
from app.repositories.subject_repository import (
    SubjectRepository as LegacySubjectRepository,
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
    pv = _ProgramReferenceValidator(program_repo, LegacySubjectRepository(session))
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
    pv = _ProgramReferenceValidator(program_repo, LegacySubjectRepository(session))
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


def _seed_legacy_subject(
    session,
    subject_id="subj-en",
    tenant="tenant-a",
    code="Eng",
    name="ENGLISH",
    token="EN",
    is_active=True,
):
    """R-2.2: the reference target. Subjects are read through the frozen legacy
    ``SubjectRepository`` (ADR-036), so the fixture writes the legacy row."""
    from app.models.subject import Subject as LegacySubject

    s = Session(session.get_bind())
    try:
        s.add(
            LegacySubject(
                id=subject_id, school_id=tenant, tenant_id=tenant, version=1,
                code=code, name=name, token=token, is_active=is_active,
            )
        )
        s.commit()
    finally:
        s.close()
    return subject_id


class TestProgramSubjectReference:
    """R-2.2 — ``subject_id`` through the application layer.

    PA-01 established the intended relationship ``Subject 1 ─── * Program``.
    The repair adds a nullable reference and **no command**: the existing
    create/update handlers write it under ``programs.update``, exactly as
    ACT-23 did for its one released column. ``_ProgramReferenceValidator``
    checks *existence and tenant* at the application boundary because the
    aggregate holds no repository (ADR-036 R-4).
    """

    def test_create_defaults_the_reference_to_none(self, app_layer):
        res = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha"
            )
        )
        assert res.is_success
        assert res.unwrap().subject_id is None

    def test_create_honors_the_reference_and_persists_it(
        self, app_layer, session,
    ):
        from app.application.program.handlers import GetProgramByIdHandler
        from app.application.program.queries import GetProgramByIdQuery

        _seed_legacy_subject(session)
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha",
                subject_id="subj-en",
            )
        ).unwrap()
        assert created.subject_id == "subj-en"
        # Re-read through the query side: the reference round-trips the mapper,
        # so it is stored rather than merely echoed back by the command handler.
        fetched = GetProgramByIdHandler(
            SqlAlchemyProgramRepository(session, tenant_id="tenant-a")
        ).handle(GetProgramByIdQuery(ProgramId(created.id))).unwrap()
        assert fetched.subject_id == "subj-en"

    def test_created_event_carries_the_reference(
        self, app_layer, publisher, session,
    ):
        from app.domains.program.events import ProgramCreated

        _seed_legacy_subject(session)
        captured = []
        publisher.subscribe(ProgramCreated, captured.append)
        app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha",
                subject_id="subj-en",
            )
        )
        assert len(captured) == 1
        assert captured[0].subject_id == "subj-en"

    def test_the_created_event_carries_the_id_and_no_subject_vocabulary(
        self, app_layer, publisher, session,
    ):
        """The event carries the reference id only — never a Subject code, name
        or token, which would duplicate a domain fact into the event stream."""
        from app.domains.program.events import ProgramCreated

        _seed_legacy_subject(session)
        captured = []
        publisher.subscribe(ProgramCreated, captured.append)
        app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha",
                subject_id="subj-en",
            )
        )
        payload = vars(captured[0])
        assert "subject_id" in payload
        for forbidden in ("subject_code", "subject_name", "subject_token", "subject"):
            assert forbidden not in payload, forbidden

    def test_update_assigns_and_retracts_the_reference(self, app_layer, session):
        _seed_legacy_subject(session)
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha"
            )
        ).unwrap()

        assigned = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                ProgramId(created.id), {"subject_id": "subj-en"}
            )
        )
        assert assigned.is_success, assigned.error_or_none()
        assert assigned.unwrap().subject_id == "subj-en"
        assert assigned.unwrap().version == 2

        # ``None`` is a permitted value, not a missing one: an assignment made
        # in error must be retractable without deleting the Program.
        retracted = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                ProgramId(created.id), {"subject_id": None}
            )
        )
        assert retracted.is_success, retracted.error_or_none()
        assert retracted.unwrap().subject_id is None
        assert retracted.unwrap().version == 3

    def test_update_leaves_the_reference_untouched_when_omitted(
        self, app_layer, session,
    ):
        _seed_legacy_subject(session)
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha",
                subject_id="subj-en",
            )
        ).unwrap()
        res = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                ProgramId(created.id), {"name": "Beta"}
            )
        )
        assert res.is_success
        assert res.unwrap().name == "Beta"
        assert res.unwrap().subject_id == "subj-en"

    def test_an_unrelated_update_does_not_revalidate_a_stored_reference(
        self, app_layer, session,
    ):
        """The handler guards on key *presence*, so editing a Program's name
        never re-checks a reference recorded earlier. Proven by removing the
        Subject row after assignment: an unrelated edit still succeeds."""
        _seed_legacy_subject(session)
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha",
                subject_id="subj-en",
            )
        ).unwrap()
        with session.get_bind().begin() as conn:
            conn.execute(text("DELETE FROM subjects WHERE id = 'subj-en'"))
        res = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                ProgramId(created.id), {"display_order": 7}
            )
        )
        assert res.is_success, res.error_or_none()
        assert res.unwrap().display_order == 7
        assert res.unwrap().subject_id == "subj-en"

    def test_unknown_subject_is_a_validation_failure_on_create(self, app_layer):
        res = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha",
                subject_id="ghost",
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "VALIDATION"
        assert res.error_or_none().message == "Subject ghost not found in tenant"

    def test_unknown_subject_is_a_validation_failure_on_update(self, app_layer):
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha"
            )
        ).unwrap()
        res = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                ProgramId(created.id), {"subject_id": "ghost"}
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "VALIDATION"
        assert res.error_or_none().message == "Subject ghost not found in tenant"

    def test_a_subject_from_another_tenant_is_a_validation_failure(
        self, app_layer, session,
    ):
        """Tenant safety. The Subject exists; it just is not this school's, so
        existence alone must not be enough to accept the reference."""
        _seed_legacy_subject(session, subject_id="subj-b", tenant="tenant-b")
        res = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha",
                subject_id="subj-b",
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "VALIDATION"
        assert res.error_or_none().message == "Subject subj-b not found in tenant"

    def test_each_tenant_references_its_own_subject(
        self, app_layer, publisher, session,
    ):
        _seed_legacy_subject(session, subject_id="subj-a-en", tenant="tenant-a")
        _seed_legacy_subject(session, subject_id="subj-b-en", tenant="tenant-b")
        other = _tenant_app(session, publisher, "tenant-b")

        a = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha",
                subject_id="subj-a-en",
            )
        )
        b = other["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-b", code="P-1", name="Alpha",
                subject_id="subj-b-en",
            )
        )
        assert a.is_success and b.is_success, (a.error_or_none(), b.error_or_none())
        assert a.unwrap().subject_id == "subj-a-en"
        assert b.unwrap().subject_id == "subj-b-en"

        # Crossing over is rejected in both directions.
        cross = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-2", name="Beta",
                subject_id="subj-b-en",
            )
        )
        assert cross.is_failure
        assert cross.error_or_none().code == "VALIDATION"

    def test_an_inactive_subject_is_still_a_valid_reference_target(
        self, app_layer, session,
    ):
        """R-2.3 boundary: the validator checks existence and tenant, never
        lifecycle. Hiding inactive records is a *point-of-offering* concern in
        the creation selectors; making it a rejection here would make existing
        historical references unrepresentable."""
        _seed_legacy_subject(
            session, subject_id="subj-math", code="MATH", name="Mathematics",
            token=None, is_active=False,
        )
        res = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha",
                subject_id="subj-math",
            )
        )
        assert res.is_success, res.error_or_none()
        assert res.unwrap().subject_id == "subj-math"

    def test_the_reference_is_never_inferred_from_the_program_name(
        self, app_layer, session,
    ):
        """"Do not infer relationships from names." A Program whose name matches
        a Subject's canonical vocabulary still has no reference unless one was
        given explicitly."""
        _seed_legacy_subject(session)
        res = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="ENGLISH", name="ENGLISH"
            )
        )
        assert res.is_success
        assert res.unwrap().subject_id is None

    def test_the_reference_does_not_gate_deletion(self, app_layer, session):
        """``REFERENCE_TABLES`` is untouched: ``subject_id`` points *out of* the
        Program, so an unreferenced Program with a Subject still deletes."""
        _seed_legacy_subject(session)
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="Alpha",
                subject_id="subj-en",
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


def _seed_legacy_subject(
    session,
    *,
    subject_id="subj-en",
    tenant="tenant-a",
    code="Eng",
    name="ENGLISH",
    token="EN",
    is_active=True,
):
    """R-2.2: the reference target. Subjects are read through the frozen legacy
    ``SubjectRepository`` — the Program BC adds no Subject-writing command — so
    the row is seeded directly, exactly as ``_seed_legacy_program`` does."""
    from app.models.subject import Subject as LegacySubject

    s = Session(session.get_bind())
    try:
        s.add(
            LegacySubject(
                id=subject_id, school_id=tenant, tenant_id=tenant, version=1,
                code=code, name=name, token=token, is_active=is_active,
            )
        )
        s.commit()
    finally:
        s.close()
    return subject_id


class TestProgramSubjectReferenceAdditional:
    """R-2.2 — ``subject_id`` pass-through and same-tenant existence check.

    The aggregate holds no repository, so the *tenant* half of the reference
    contract lives here at the application boundary: an id that does not exist,
    or that exists in another school, is a ``VALIDATION`` failure and nothing is
    written. ``None`` is a first-class value — "not recorded" — and is never
    derived from ``name`` or any other column.
    """

    def test_create_without_a_subject_leaves_the_reference_null(self, app_layer):
        dto = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A",
            )
        ).unwrap()
        assert dto.subject_id is None

    def test_create_carries_the_reference_into_the_dto(self, app_layer, session):
        _seed_legacy_subject(session)
        dto = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A", subject_id="subj-en",
            )
        ).unwrap()
        assert dto.subject_id == "subj-en"

    def test_create_publishes_the_reference_on_the_created_event(
        self, app_layer, session, publisher,
    ):
        """The event is additive: ``ProgramCreated`` carries the reference id
        only — never a Subject code, name or token."""
        from app.domains.program.events import ProgramCreated

        _seed_legacy_subject(session)
        captured = []
        publisher.subscribe(ProgramCreated, captured.append)
        app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A", subject_id="subj-en",
            )
        ).unwrap()
        assert len(captured) == 1
        assert captured[0].subject_id == "subj-en"
        assert not hasattr(captured[0], "subject_code")
        assert not hasattr(captured[0], "subject_name")

    def test_unknown_subject_fails_validation_and_writes_nothing(
        self, app_layer, session,
    ):
        from app.application.program.handlers import ListProgramsHandler
        from app.application.program.queries import ListProgramsQuery

        res = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A", subject_id="nope",
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "VALIDATION"
        assert res.error_or_none().message == "Subject nope not found in tenant"
        repo = SqlAlchemyProgramRepository(session, tenant_id="tenant-a")
        assert ListProgramsHandler(repo).handle(ListProgramsQuery()).unwrap() == []

    def test_cross_tenant_subject_fails_validation(self, app_layer, session):
        """Existence is not enough: the Subject must belong to the caller's
        school. Same check, same code as the Group BC's ratified validator."""
        _seed_legacy_subject(
            session, subject_id="subj-b", tenant="tenant-b",
        )
        res = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A", subject_id="subj-b",
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "VALIDATION"
        assert res.error_or_none().message == "Subject subj-b not found in tenant"

    def test_update_assigns_and_advances_the_version(self, app_layer, session):
        from app.domains.shared.identifier import ProgramId as PId

        _seed_legacy_subject(session)
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A",
            )
        ).unwrap()
        assert created.version == 1
        res = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                PId(created.id), {"subject_id": "subj-en"},
            )
        )
        assert res.is_success
        assert res.unwrap().subject_id == "subj-en"
        assert res.unwrap().version == 2

    def test_update_can_retract_the_reference_with_none(self, app_layer, session):
        """``subject_id`` is in ``_MUTABLE_DETAILS``, and ``None`` is a legal
        value there — retraction is an update, not a delete."""
        from app.domains.shared.identifier import ProgramId as PId

        _seed_legacy_subject(session)
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A", subject_id="subj-en",
            )
        ).unwrap()
        res = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                PId(created.id), {"subject_id": None},
            )
        )
        assert res.is_success
        assert res.unwrap().subject_id is None

    def test_update_of_an_unrelated_field_does_not_revalidate_the_reference(
        self, app_layer, session,
    ):
        """The stored reference is not re-checked when the change set does not
        mention it — a Subject deactivated (or a row removed out of band) after
        assignment must not make every later PUT fail."""
        from app.domains.shared.identifier import ProgramId as PId

        _seed_legacy_subject(session)
        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A", subject_id="subj-en",
            )
        ).unwrap()
        s = Session(session.get_bind())
        try:
            s.execute(text("DELETE FROM subjects WHERE id = 'subj-en'"))
            s.commit()
        finally:
            s.close()
        res = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                PId(created.id), {"name": "A Plus"},
            )
        )
        assert res.is_success
        assert res.unwrap().name == "A Plus"
        assert res.unwrap().subject_id == "subj-en"

    def test_update_to_an_unknown_subject_fails_validation(
        self, app_layer, session,
    ):
        from app.domains.shared.identifier import ProgramId as PId

        created = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A",
            )
        ).unwrap()
        res = app_layer["update_program"].handle(
            app_layer["commands"]["update_program"](
                PId(created.id), {"subject_id": "nope"},
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "VALIDATION"

    def test_an_inactive_subject_is_still_assignable(self, app_layer, session):
        """R-2.3 boundary: the check is existence + tenant, never lifecycle.
        Hiding inactive records is the job of the *creation selectors*; the
        application boundary must keep them representable so historical rows
        and edit forms stay valid."""
        _seed_legacy_subject(
            session, subject_id="subj-math", code="MATH", name="Mathematics",
            token=None, is_active=False,
        )
        res = app_layer["create_program"].handle(
            app_layer["commands"]["create_program"](
                tenant_id="tenant-a", code="P-1", name="A",
                subject_id="subj-math",
            )
        )
        assert res.is_success
        assert res.unwrap().subject_id == "subj-math"

    def test_two_tenants_reference_their_own_subject(
        self, session, publisher,
    ):
        """Tenant-safe by construction: each tenant's validator resolves the id
        against its own school, so the same canonical Subject in two schools
        yields two distinct references and neither can borrow the other's."""
        _seed_legacy_subject(session, subject_id="subj-a-en", tenant="tenant-a")
        _seed_legacy_subject(session, subject_id="subj-b-en", tenant="tenant-b")
        a = _tenant_app(session, publisher, "tenant-a")
        b = _tenant_app(session, publisher, "tenant-b")
        from app.application.program.commands import CreateProgramCommand

        ra = a["create_program"].handle(
            CreateProgramCommand(
                tenant_id="tenant-a", code="P-1", name="A",
                subject_id="subj-a-en",
            )
        )
        rb = b["create_program"].handle(
            CreateProgramCommand(
                tenant_id="tenant-b", code="P-1", name="A",
                subject_id="subj-b-en",
            )
        )
        assert (ra.is_success, rb.is_success) == (True, True)
        assert ra.unwrap().subject_id == "subj-a-en"
        assert rb.unwrap().subject_id == "subj-b-en"
        borrowed = a["create_program"].handle(
            CreateProgramCommand(
                tenant_id="tenant-a", code="P-2", name="B",
                subject_id="subj-b-en",
            )
        )
        assert borrowed.is_failure
        assert borrowed.error_or_none().code == "VALIDATION"
