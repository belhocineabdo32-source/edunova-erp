from __future__ import annotations

from decimal import Decimal
from unittest.mock import Mock, create_autospec
from uuid import uuid4

import pytest

from app.application.program.commands import (
    ActivateProgramCommand,
    AddLevelCommand,
    ArchiveProgramCommand,
    AssignAssessmentPlanCommand,
    AssignBookPackageCommand,
    CreateProgramCommand,
    RemoveLevelCommand,
    RestoreProgramCommand,
)
from app.application.program.handlers import (
    ActivateProgramHandler,
    AddLevelHandler,
    ArchiveProgramHandler,
    AssignAssessmentPlanHandler,
    AssignBookPackageHandler,
    CreateProgramHandler,
    GetProgramByIdHandler,
    GetProgramLevelsHandler,
    ListActiveProgramsHandler,
    ListProgramsHandler,
    RemoveLevelHandler,
    RestoreProgramHandler,
)
from app.application.program.queries import (
    GetProgramByIdQuery,
    GetProgramLevelsQuery,
    ListActiveProgramsQuery,
    ListProgramsQuery,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.academic.entities.level import Level
from app.domains.academic.entities.program import Program
from app.domains.academic.events import ProgramCreated
from app.domains.academic.repositories import ProgramRepository
from app.domains.academic.value_objects.program_code import ProgramCode
from app.domains.academic.value_objects.program_status import ProgramStatus

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _create_program_in_memory(
    code: str = "ENG",
    name: str = "English",
    program_id: str | None = None,
) -> Program:
    program = Program.create(
        code=ProgramCode(value=code),
        name=name,
        program_id=program_id,
    )
    level = Level(id=uuid4(), sequence_number=1)
    program.add_level(level)
    return program


class InMemoryProgramRepository(ProgramRepository):
    def __init__(self) -> None:
        self._store: dict[str, Program] = {}

    def next_id(self) -> str:
        return str(uuid4())

    def add(self, program: Program) -> None:
        self._store[program.id] = program

    def get_by_id(self, program_id: str) -> Program | None:
        return self._store.get(program_id)

    def exists_by_id(self, id: str) -> bool:
        return id in self._store

    def get_by_code(self, code: ProgramCode) -> Program | None:
        for p in self._store.values():
            if p.code == code:
                return p
        return None

    def exists_by_code(self, code: ProgramCode) -> bool:
        return self.get_by_code(code) is not None

    def update(self, program: Program) -> None:
        self._store[program.id] = program

    def list_all(self) -> list[Program]:
        return list(self._store.values())

    def get_active(self) -> list[Program]:
        return [p for p in self._store.values() if p.status == ProgramStatus.ACTIVE]

    def remove(self, obj: Program) -> None:
        self._store.pop(obj.id, None)

    def get(self, object_id: str) -> Program | None:
        return self._store.get(object_id)

    def exists(self, **filters: object) -> bool:
        return False


@pytest.fixture
def repo() -> InMemoryProgramRepository:
    return InMemoryProgramRepository()


@pytest.fixture
def uow() -> Mock:
    return create_autospec(UnitOfWork)


@pytest.fixture
def event_publisher() -> Mock:
    return Mock()


# ---------------------------------------------------------------------------
# CreateProgramCommand
# ---------------------------------------------------------------------------


class TestCreateProgramHandler:
    def test_creates_program(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = CreateProgramHandler(repo, uow, event_publisher)
        command = CreateProgramCommand(code="ENG", name="English")
        result = handler.handle(command)
        assert result.is_success
        dto = result.unwrap()
        assert dto.code == "ENG"
        assert dto.name == "English"
        assert dto.status == ProgramStatus.DRAFT
        uow.commit.assert_called_once()

    def test_publishes_events(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = CreateProgramHandler(repo, uow, event_publisher)
        command = CreateProgramCommand(code="FR", name="French")
        handler.handle(command)
        event_publisher.publish_many.assert_called_once()
        events = event_publisher.publish_many.call_args[0][0]
        assert len(events) == 1
        assert isinstance(events[0], ProgramCreated)

    def test_rejects_empty_code(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = CreateProgramHandler(repo, uow, event_publisher)
        command = CreateProgramCommand(code="", name="Empty")
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none() is not None
        assert result.error_or_none().code == "VALIDATION"
        uow.commit.assert_not_called()


# ---------------------------------------------------------------------------
# ActivateProgramCommand
# ---------------------------------------------------------------------------


class TestActivateProgramHandler:
    def test_activates_program(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        repo.add(program)
        handler = ActivateProgramHandler(repo, uow, event_publisher)
        result = handler.handle(ActivateProgramCommand(program_id=program.id))
        assert result.is_success
        assert result.unwrap().status == ProgramStatus.ACTIVE

    def test_not_found(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = ActivateProgramHandler(repo, uow, event_publisher)
        result = handler.handle(ActivateProgramCommand(program_id="missing"))
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_noop_when_already_active(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        program.activate()
        program.pull_events()
        repo.add(program)
        handler = ActivateProgramHandler(repo, uow, event_publisher)
        result = handler.handle(ActivateProgramCommand(program_id=program.id))
        assert result.is_success
        assert result.unwrap().status == ProgramStatus.ACTIVE


# ---------------------------------------------------------------------------
# ArchiveProgramCommand
# ---------------------------------------------------------------------------


class TestArchiveProgramHandler:
    def test_archives_program(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        program.activate()
        program.pull_events()
        repo.add(program)
        handler = ArchiveProgramHandler(repo, uow, event_publisher)
        result = handler.handle(ArchiveProgramCommand(program_id=program.id))
        assert result.is_success
        assert result.unwrap().status == ProgramStatus.ARCHIVED

    def test_not_found(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = ArchiveProgramHandler(repo, uow, event_publisher)
        result = handler.handle(ArchiveProgramCommand(program_id="missing"))
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_rejects_from_draft(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        repo.add(program)
        handler = ArchiveProgramHandler(repo, uow, event_publisher)
        result = handler.handle(ArchiveProgramCommand(program_id=program.id))
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


# ---------------------------------------------------------------------------
# RestoreProgramCommand
# ---------------------------------------------------------------------------


class TestRestoreProgramHandler:
    def test_restores_program(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        program.activate()
        program.archive()
        program.pull_events()
        repo.add(program)
        handler = RestoreProgramHandler(repo, uow, event_publisher)
        result = handler.handle(RestoreProgramCommand(program_id=program.id))
        assert result.is_success
        assert result.unwrap().status == ProgramStatus.ACTIVE

    def test_not_found(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = RestoreProgramHandler(repo, uow, event_publisher)
        result = handler.handle(RestoreProgramCommand(program_id="missing"))
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_rejects_from_active(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        program.activate()
        program.pull_events()
        repo.add(program)
        handler = RestoreProgramHandler(repo, uow, event_publisher)
        result = handler.handle(RestoreProgramCommand(program_id=program.id))
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


# ---------------------------------------------------------------------------
# AddLevelCommand
# ---------------------------------------------------------------------------


class TestAddLevelHandler:
    def test_adds_level(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        program.activate()
        program.pull_events()
        repo.add(program)
        handler = AddLevelHandler(repo, uow, event_publisher)
        result = handler.handle(AddLevelCommand(program_id=program.id, sequence_number=2))
        assert result.is_success
        assert len(result.unwrap().levels) == 2

    def test_not_found(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = AddLevelHandler(repo, uow, event_publisher)
        result = handler.handle(AddLevelCommand(program_id="missing", sequence_number=1))
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_rejects_long_code(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        program.activate()
        program.pull_events()
        repo.add(program)
        handler = AddLevelHandler(repo, uow, event_publisher)
        result = handler.handle(AddLevelCommand(program_id=program.id, sequence_number=2, code="A" * 11))
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"

    def test_rejects_duplicate_sequence(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        program.activate()
        repo.add(program)
        handler = AddLevelHandler(repo, uow, event_publisher)
        handler.handle(AddLevelCommand(program_id=program.id, sequence_number=2))
        program.pull_events()
        result = handler.handle(AddLevelCommand(program_id=program.id, sequence_number=2))
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


# ---------------------------------------------------------------------------
# RemoveLevelCommand
# ---------------------------------------------------------------------------


class TestRemoveLevelHandler:
    def test_removes_level(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        level = Level(id=uuid4(), sequence_number=2)
        program.add_level(level)
        program.activate()
        program.pull_events()
        repo.add(program)
        handler = RemoveLevelHandler(repo, uow, event_publisher)
        result = handler.handle(RemoveLevelCommand(program_id=program.id, level_id=str(level.id)))
        assert result.is_success
        assert len(result.unwrap().levels) == 1

    def test_not_found(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = RemoveLevelHandler(repo, uow, event_publisher)
        result = handler.handle(RemoveLevelCommand(program_id="missing", level_id="any"))
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_rejects_non_existent_level(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        program.activate()
        program.pull_events()
        repo.add(program)
        handler = RemoveLevelHandler(repo, uow, event_publisher)
        result = handler.handle(RemoveLevelCommand(program_id=program.id, level_id="nonexistent"))
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"

    def test_rejects_remove_from_archived(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        program.activate()
        program.archive()
        program.pull_events()
        repo.add(program)
        handler = RemoveLevelHandler(repo, uow, event_publisher)
        result = handler.handle(RemoveLevelCommand(program_id=program.id, level_id="any"))
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


# ---------------------------------------------------------------------------
# AssignBookPackageCommand
# ---------------------------------------------------------------------------


class TestAssignBookPackageHandler:
    def test_assigns_book_package(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        level = Level(id=uuid4(), sequence_number=2)
        program.add_level(level)
        program.activate()
        program.pull_events()
        repo.add(program)
        handler = AssignBookPackageHandler(repo, uow, event_publisher)
        result = handler.handle(
            AssignBookPackageCommand(
                program_id=program.id,
                level_id=str(level.id),
                name="Book 1",
                price_amount=Decimal(500),
            )
        )
        assert result.is_success
        level_dto = next(item for item in result.unwrap().levels if item.id == str(level.id))
        assert level_dto.book_package_name == "Book 1"

    def test_not_found(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = AssignBookPackageHandler(repo, uow, event_publisher)
        result = handler.handle(
            AssignBookPackageCommand(program_id="missing", level_id="any", name="Book")
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_rejects_archived(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        program.activate()
        program.archive()
        program.pull_events()
        repo.add(program)
        handler = AssignBookPackageHandler(repo, uow, event_publisher)
        result = handler.handle(
            AssignBookPackageCommand(program_id=program.id, level_id="any", name="Book")
        )
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


# ---------------------------------------------------------------------------
# AssignAssessmentPlanCommand
# ---------------------------------------------------------------------------


class TestAssignAssessmentPlanHandler:
    def test_assigns_assessment_plan(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        level = Level(id=uuid4(), sequence_number=2)
        program.add_level(level)
        program.activate()
        program.pull_events()
        repo.add(program)
        handler = AssignAssessmentPlanHandler(repo, uow, event_publisher)
        result = handler.handle(
            AssignAssessmentPlanCommand(
                program_id=program.id,
                level_id=str(level.id),
                name="Unit Tests",
            )
        )
        assert result.is_success
        level_dto = next(item for item in result.unwrap().levels if item.id == str(level.id))
        assert level_dto.assessment_plan_name == "Unit Tests"

    def test_not_found(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = AssignAssessmentPlanHandler(repo, uow, event_publisher)
        result = handler.handle(
            AssignAssessmentPlanCommand(program_id="missing", level_id="any", name="Plan")
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_rejects_archived(self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock) -> None:
        program = _create_program_in_memory("ENG", "English")
        program.activate()
        program.archive()
        program.pull_events()
        repo.add(program)
        handler = AssignAssessmentPlanHandler(repo, uow, event_publisher)
        result = handler.handle(
            AssignAssessmentPlanCommand(program_id=program.id, level_id="any", name="Plan")
        )
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


# ---------------------------------------------------------------------------
# Queries
# ---------------------------------------------------------------------------


class TestGetProgramByIdHandler:
    def test_returns_program(self, repo: InMemoryProgramRepository) -> None:
        program = _create_program_in_memory("ENG", "English")
        repo.add(program)
        handler = GetProgramByIdHandler(repo)
        result = handler.handle(GetProgramByIdQuery(program_id=program.id))
        assert result.is_success
        dto = result.unwrap()
        assert dto is not None
        assert dto.code == "ENG"

    def test_returns_failure_when_not_found(self, repo: InMemoryProgramRepository) -> None:
        handler = GetProgramByIdHandler(repo)
        result = handler.handle(GetProgramByIdQuery(program_id="missing"))
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestListProgramsHandler:
    def test_returns_all(self, repo: InMemoryProgramRepository) -> None:
        repo.add(_create_program_in_memory("ENG", "English"))
        repo.add(_create_program_in_memory("FR", "French"))
        handler = ListProgramsHandler(repo)
        result = handler.handle(ListProgramsQuery())
        assert result.is_success
        assert len(result.unwrap()) == 2

    def test_returns_empty(self, repo: InMemoryProgramRepository) -> None:
        handler = ListProgramsHandler(repo)
        result = handler.handle(ListProgramsQuery())
        assert result.is_success
        assert result.unwrap() == []


class TestListActiveProgramsHandler:
    def test_returns_active_only(self, repo: InMemoryProgramRepository) -> None:
        p1 = _create_program_in_memory("ENG", "English")
        p1.activate()
        p2 = _create_program_in_memory("FR", "French")
        repo.add(p1)
        repo.add(p2)
        handler = ListActiveProgramsHandler(repo)
        result = handler.handle(ListActiveProgramsQuery())
        assert result.is_success
        assert len(result.unwrap()) == 1
        assert result.unwrap()[0].code == "ENG"


class TestGetProgramLevelsHandler:
    def test_returns_levels(self, repo: InMemoryProgramRepository) -> None:
        program = _create_program_in_memory("ENG", "English")
        program.levels[0].name = "Default"
        program.activate()
        repo.add(program)
        handler = GetProgramLevelsHandler(repo)
        result = handler.handle(GetProgramLevelsQuery(program_id=program.id))
        assert result.is_success
        assert len(result.unwrap()) == 1
        assert result.unwrap()[0].sequence_number == 1

    def test_not_found(self, repo: InMemoryProgramRepository) -> None:
        handler = GetProgramLevelsHandler(repo)
        result = handler.handle(GetProgramLevelsQuery(program_id="missing"))
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


# ---------------------------------------------------------------------------
# Integration — Event Publishing After Commit
# ---------------------------------------------------------------------------


class TestEventPublishing:
    def test_events_published_only_after_commit(
        self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock
    ) -> None:
        handler = CreateProgramHandler(repo, uow, event_publisher)
        command = CreateProgramCommand(code="ENG", name="English")
        handler.handle(command)
        uow.commit.assert_called_once()
        event_publisher.publish_many.assert_called_once()

    def test_events_not_published_on_validation_failure(
        self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock
    ) -> None:
        handler = CreateProgramHandler(repo, uow, event_publisher)
        command = CreateProgramCommand(code="", name="Empty")
        handler.handle(command)
        uow.commit.assert_not_called()
        event_publisher.publish_many.assert_not_called()

    def test_events_not_published_on_domain_error(
        self, repo: InMemoryProgramRepository, uow: Mock, event_publisher: Mock
    ) -> None:
        program = _create_program_in_memory("ENG", "English")
        repo.add(program)
        handler = ArchiveProgramHandler(repo, uow, event_publisher)
        handler.handle(ArchiveProgramCommand(program_id=program.id))
        uow.commit.assert_not_called()
        event_publisher.publish_many.assert_not_called()
