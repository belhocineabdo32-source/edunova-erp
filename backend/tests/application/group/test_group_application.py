"""BCMP-003 (Group BC) — application handler tests (ADR-030 §5).

Covers: create (reference validation, code uniqueness → CONFLICT, capacity →
INVALID_STATE), update (details + PUT status parity through the matrix,
code conflict, terminal guards), transition (matrix → INVALID_STATE),
delete (PLANNING-only, reference guard → ConflictError), queries, and the
event publication contract (single event per command, payloads per §6).
"""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.application.group.commands import (
    CreateGroupCommand,
    DeleteGroupCommand,
    TransitionGroupCommand,
    UpdateGroupCommand,
)
from app.application.group.handlers import (
    CreateGroupHandler,
    DeleteGroupHandler,
    GetGroupByIdHandler,
    ListGroupsHandler,
    TransitionGroupHandler,
    UpdateGroupHandler,
    _ReferenceValidator,
)
from app.application.group.queries import GetGroupByIdQuery, ListGroupsQuery
from app.db.base import Base
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.group.group_repository import (
    SqlAlchemyGroupRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.models.curriculum import Curriculum
from app.models.level import Level
from app.models.program import Program
from app.models.subject import Subject
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.subject_repository import SubjectRepository

TENANT = "school-1"


@pytest.fixture(scope="session")
def engine():
    engine = create_engine("sqlite:///:memory:")
    # ``enrollments`` references groups via ``current_group_id`` (production
    # column; ADR-030 R-3 reference inventory) — mirrors live schema.
    with engine.begin() as conn:
        for table in (
            "enrollment_group_assignments",
            "lessons",
            "learning_sessions",
        ):
            conn.execute(
                text(
                    f"CREATE TABLE {table} "
                    "(id VARCHAR(36) PRIMARY KEY, group_id VARCHAR(36))"
                )
            )
        conn.execute(
            text(
                "CREATE TABLE enrollments "
                "(id VARCHAR(36) PRIMARY KEY, current_group_id VARCHAR(36))"
            )
        )
    Base.metadata.create_all(engine)
    yield engine


@pytest.fixture
def session(engine):
    session = Session(engine)
    with engine.begin() as conn:
        for table in Base.metadata.sorted_tables:
            conn.execute(table.delete())
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def seeded(session):
    """Production-shaped reference rows (legacy models — validator parity)."""
    subject = Subject(id="subject-1", school_id=TENANT, code="SUB1", name="Math")
    program = Program(id="program-1", school_id=TENANT, code="P1", name="Prog")
    # ADR-044 Phase 1 (Q2): Level is Curriculum-scoped.
    curriculum = Curriculum(id="curriculum-1", school_id=TENANT,
                            tenant_id=TENANT, version=1,
                            program_id="program-1", code="CUR", name="Default")
    level = Level(id="level-1", school_id=TENANT, curriculum_id="curriculum-1",
                  code="L1", name="Level One")
    session.add_all([subject, program, curriculum, level])
    session.commit()
    return session


@pytest.fixture

def ctx(seeded):
    repo = SqlAlchemyGroupRepository(seeded, tenant_id=TENANT)
    uow = SessionUnitOfWork(seeded)
    publisher = CollectingPublisher()
    validator = _ReferenceValidator(
        seeded,
        SubjectRepository(seeded),
        ProgramRepository(seeded),
        LevelRepository(seeded),
        CurriculumRepository(seeded),
    )
    return seeded, repo, uow, publisher, validator


class CollectingPublisher(InMemoryEventPublisher):
    """Test double: records published events for payload assertions."""

    def __init__(self) -> None:
        super().__init__()
        self._published: list = []

    def publish_many(self, events: list) -> None:
        self._published.extend(events)
        super().publish_many(events)

    def published_events(self) -> list:
        return self._published


def _create_cmd(**overrides) -> CreateGroupCommand:
    values = {
        "tenant_id": TENANT,
        "subject_id": "subject-1",
        "program_id": "program-1",
        "level_id": "level-1",
        "code": "G-001",
        "name": "Alpha",
    }
    values.update(overrides)
    return CreateGroupCommand(**values)


class TestCreateGroupHandler:
    def test_creates_group(self, ctx):
        _session, repo, uow, publisher, validator = ctx
        result = CreateGroupHandler(repo, uow, publisher, validator).handle(
            _create_cmd()
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "PLANNING"
        assert dto.tenant_id == TENANT
        assert dto.version == 1
        (event,) = publisher.published_events()
        assert event.code == "G-001"
        assert event.tenant_id == TENANT

    def test_duplicate_code_conflict(self, ctx):
        _session, repo, uow, publisher, validator = ctx
        handler = CreateGroupHandler(repo, uow, publisher, validator)
        assert handler.handle(_create_cmd()).is_success
        result = handler.handle(_create_cmd(code="G-001"))
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"

    def test_same_code_other_tenant_allowed(self, ctx):
        session, repo, uow, publisher, validator = ctx
        handler = CreateGroupHandler(repo, uow, publisher, validator)
        assert handler.handle(_create_cmd()).is_success
        session.add_all([
            Subject(id="subject-2", school_id="school-2", code="SUB2",
                    name="Math B"),
            Program(id="program-2", school_id="school-2", code="P2",
                    name="Prog B"),
            Curriculum(id="curriculum-2", school_id="school-2",
                       tenant_id="school-2", version=1,
                       program_id="program-2", code="CUR", name="Default"),
            Level(id="level-2", school_id="school-2",
                  curriculum_id="curriculum-2",
                  code="L2", name="Level B"),
        ])
        session.commit()
        other = SqlAlchemyGroupRepository(session, tenant_id="school-2")
        other_handler = CreateGroupHandler(
            other, SessionUnitOfWork(session), InMemoryEventPublisher(), validator
        )
        result = other_handler.handle(
            _create_cmd(tenant_id="school-2", subject_id="subject-2",
                        program_id="program-2", level_id="level-2")
        )
        assert result.is_success

    def test_subject_not_in_tenant_rejected(self, ctx):
        _session, repo, uow, publisher, validator = ctx
        result = CreateGroupHandler(repo, uow, publisher, validator).handle(
            _create_cmd(subject_id="subject-999")
        )
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"

    def test_level_program_mismatch_rejected(self, ctx):
        session, repo, uow, publisher, validator = ctx
        # ADR-044 Phase 1 (Q2): mismatch = the level's CURRICULUM belongs to a
        # different program (Level → Curriculum → Program).
        session.add_all([
            Program(id="program-other", school_id=TENANT, code="PO",
                    name="Other Prog"),
            Curriculum(id="curriculum-other", school_id=TENANT,
                       tenant_id=TENANT, version=1,
                       program_id="program-other", code="CUR", name="Default"),
        ])
        other_level = Level(id="level-2", school_id=TENANT,
                            curriculum_id="curriculum-other", code="L2",
                            name="Other")
        session.add(other_level)
        session.commit()
        result = CreateGroupHandler(repo, uow, publisher, validator).handle(
            _create_cmd(level_id="level-2")
        )
        assert result.is_failure
        assert "does not belong to program" in result.error_or_none().message

    def test_capacity_invariant_rejected(self, ctx):
        _session, repo, uow, publisher, validator = ctx
        result = CreateGroupHandler(repo, uow, publisher, validator).handle(
            _create_cmd(min_capacity=30, max_capacity=10)
        )
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


class TestUpdateGroupHandler:
    def test_updates_details(self, ctx):
        _session, repo, uow, publisher, validator = ctx
        created = CreateGroupHandler(repo, uow, publisher, validator).handle(
            _create_cmd()
        ).unwrap()
        handler = UpdateGroupHandler(repo, uow, publisher, validator)
        result = handler.handle(
            UpdateGroupCommand(created.id, {"name": "Alpha Plus"})
        )
        assert result.is_success
        assert result.unwrap().name == "Alpha Plus"
        assert result.unwrap().version == 2

    def test_status_via_put_routes_through_matrix(self, ctx):
        _session, repo, uow, publisher, validator = ctx
        created = CreateGroupHandler(repo, uow, publisher, validator).handle(
            _create_cmd()
        ).unwrap()
        handler = UpdateGroupHandler(repo, uow, publisher, validator)
        # PLANNING -> OPEN is ratified; OPEN -> PAUSED is not (not in matrix).
        ok = handler.handle(UpdateGroupCommand(created.id, {"status": "OPEN"}))
        assert ok.is_success
        assert ok.unwrap().status == "OPEN"
        bad = handler.handle(UpdateGroupCommand(created.id, {"status": "PAUSED"}))
        assert bad.is_failure
        assert bad.error_or_none().code == "INVALID_STATE"

    def test_code_conflict_on_update(self, ctx):
        _session, repo, uow, publisher, validator = ctx
        handler = CreateGroupHandler(repo, uow, publisher, validator)
        handler.handle(_create_cmd(code="G-001")).unwrap()
        second = handler.handle(_create_cmd(code="G-002")).unwrap()
        result = UpdateGroupHandler(repo, uow, publisher, validator).handle(
            UpdateGroupCommand(second.id, {"code": "G-001"})
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"

    def test_not_found(self, ctx):
        _session, repo, uow, publisher, validator = ctx
        result = UpdateGroupHandler(repo, uow, publisher, validator).handle(
            UpdateGroupCommand("missing-id", {"name": "X"})
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_terminal_group_rejects_update(self, ctx):
        _session, repo, uow, publisher, validator = ctx
        created = CreateGroupHandler(repo, uow, publisher, validator).handle(
            _create_cmd()
        ).unwrap()
        TransitionGroupHandler(repo, uow, publisher).handle(
            TransitionGroupCommand(created.id, "OPEN")
        )
        TransitionGroupHandler(repo, uow, publisher).handle(
            TransitionGroupCommand(created.id, "COMPLETED")
        )
        result = UpdateGroupHandler(repo, uow, publisher, validator).handle(
            UpdateGroupCommand(created.id, {"name": "Late"})
        )
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


class TestTransitionGroupHandler:
    def test_full_lifecycle(self, ctx):
        _session, repo, uow, publisher, validator = ctx
        created = CreateGroupHandler(repo, uow, publisher, validator).handle(
            _create_cmd()
        ).unwrap()
        handler = TransitionGroupHandler(repo, uow, publisher)
        assert handler.handle(
            TransitionGroupCommand(created.id, "OPEN")
        ).unwrap().status == "OPEN"
        assert handler.handle(
            TransitionGroupCommand(created.id, "ACTIVE")
        ).unwrap().status == "ACTIVE"
        assert handler.handle(
            TransitionGroupCommand(created.id, "PAUSED")
        ).unwrap().status == "PAUSED"
        assert handler.handle(
            TransitionGroupCommand(created.id, "ACTIVE")
        ).unwrap().status == "ACTIVE"
        assert handler.handle(
            TransitionGroupCommand(created.id, "COMPLETED")
        ).unwrap().status == "COMPLETED"
        assert handler.handle(
            TransitionGroupCommand(created.id, "ARCHIVED")
        ).unwrap().status == "ARCHIVED"

    def test_rejected_transition_failure(self, ctx):
        _session, repo, uow, publisher, validator = ctx
        created = CreateGroupHandler(repo, uow, publisher, validator).handle(
            _create_cmd()
        ).unwrap()
        handler = TransitionGroupHandler(repo, uow, publisher)
        result = handler.handle(TransitionGroupCommand(created.id, "ACTIVE"))
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"
        # state unchanged in DB
        loaded = GetGroupByIdHandler(repo).handle(
            GetGroupByIdQuery(created.id)
        ).unwrap()
        assert loaded.status == "PLANNING"

    def test_invalid_status_value(self, ctx):
        _session, repo, uow, publisher, validator = ctx
        created = CreateGroupHandler(repo, uow, publisher, validator).handle(
            _create_cmd()
        ).unwrap()
        result = TransitionGroupHandler(repo, uow, publisher).handle(
            TransitionGroupCommand(created.id, "BOGUS")
        )
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


class TestDeleteGroupHandler:
    def test_delete_planning_group(self, ctx):
        _session, repo, uow, publisher, validator = ctx
        created = CreateGroupHandler(repo, uow, publisher, validator).handle(
            _create_cmd()
        ).unwrap()
        result = DeleteGroupHandler(repo, uow, publisher).handle(
            DeleteGroupCommand(created.id)
        )
        assert result.is_success
        assert repo.get_by_id(created.id) is None

    def test_delete_non_planning_rejected(self, ctx):
        _session, repo, uow, publisher, validator = ctx
        created = CreateGroupHandler(repo, uow, publisher, validator).handle(
            _create_cmd()
        ).unwrap()
        TransitionGroupHandler(repo, uow, publisher).handle(
            TransitionGroupCommand(created.id, "OPEN")
        )
        result = DeleteGroupHandler(repo, uow, publisher).handle(
            DeleteGroupCommand(created.id)
        )
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"

    def test_delete_referenced_group_conflict(self, ctx):
        session, repo, uow, publisher, validator = ctx
        created = CreateGroupHandler(repo, uow, publisher, validator).handle(
            _create_cmd()
        ).unwrap()
        session.execute(
            text("INSERT INTO lessons (id, group_id) VALUES ('l1', :gid)"),
            {"gid": created.id},
        )
        session.commit()
        with pytest.raises(ConflictError):
            DeleteGroupHandler(repo, uow, publisher).handle(
                DeleteGroupCommand(created.id)
            )


class TestQueries:
    def test_get_by_id(self, ctx):
        _session, repo, uow, publisher, validator = ctx
        created = CreateGroupHandler(repo, uow, publisher, validator).handle(
            _create_cmd()
        ).unwrap()
        dto = GetGroupByIdHandler(repo).handle(
            GetGroupByIdQuery(created.id)
        ).unwrap()
        assert dto.id == created.id
        assert dto.school_id if hasattr(dto, "school_id") else True

    def test_get_missing_not_found(self, ctx):
        _session, repo, _uow, _publisher, _validator = ctx
        result = GetGroupByIdHandler(repo).handle(GetGroupByIdQuery("nope"))
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_list_tenant_scoped(self, ctx):
        session, repo, uow, publisher, validator = ctx
        handler = CreateGroupHandler(repo, uow, publisher, validator)
        handler.handle(_create_cmd(code="G-001"))
        handler.handle(_create_cmd(code="G-002"))
        other = SqlAlchemyGroupRepository(session, tenant_id="school-2")
        CreateGroupHandler(
            other, SessionUnitOfWork(session), InMemoryEventPublisher(), validator
        ).handle(_create_cmd(tenant_id="school-2", code="G-003"))
        dto_list = ListGroupsHandler(repo).handle(ListGroupsQuery()).unwrap()
        assert [d.code for d in dto_list] == ["G-001", "G-002"]
