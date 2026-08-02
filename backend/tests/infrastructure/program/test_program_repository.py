from __future__ import annotations

from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from app.domains.academic.entities.assessment_plan import AssessmentPlan
from app.domains.academic.entities.book_package import BookPackage
from app.domains.academic.entities.level import Level
from app.domains.academic.entities.program import Program
from app.domains.academic.value_objects.book_price import BookPrice
from app.domains.academic.value_objects.level_code import LevelCode
from app.domains.academic.value_objects.program_code import ProgramCode
from app.domains.academic.value_objects.program_status import ProgramStatus
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.program.program_repository import (
    SqlAlchemyProgramRepository,
)


def _create_program(
    code: str = "ENG",
    name: str = "English",
) -> Program:
    return Program.create(
        code=ProgramCode(value=code),
        name=name,
    )


def _create_program_with_level(
    code: str = "ENG",
    name: str = "English",
) -> Program:
    program = _create_program(code, name)
    level = Level(
        id=uuid4(),
        sequence_number=1,
        name="Beginner",
        code=LevelCode(value="L1"),
    )
    program.add_level(level)
    return program


class TestSqlAlchemyProgramRepository:
    def test_add_and_get_by_id(self, repo: SqlAlchemyProgramRepository, session):
        program = _create_program("ENG", "English")
        repo.add(program)
        session.flush()

        loaded = repo.get_by_id(program.id)
        assert loaded is not None
        assert str(loaded.code) == "ENG"
        assert loaded.name == "English"
        assert loaded.status == ProgramStatus.DRAFT
        assert loaded.version == 1

    def test_get_by_id_returns_none_when_not_found(
        self, repo: SqlAlchemyProgramRepository
    ):
        loaded = repo.get_by_id("nonexistent")
        assert loaded is None

    def test_get_by_code(self, repo: SqlAlchemyProgramRepository, session):
        program = _create_program("FR", "French")
        repo.add(program)
        session.flush()

        loaded = repo.get_by_code(ProgramCode(value="FR"))
        assert loaded is not None
        assert loaded.name == "French"

    def test_get_by_code_returns_none_when_not_found(
        self, repo: SqlAlchemyProgramRepository
    ):
        loaded = repo.get_by_code(ProgramCode(value="NONEXISTENT"))
        assert loaded is None

    def test_exists_by_code_returns_true(
        self, repo: SqlAlchemyProgramRepository, session
    ):
        program = _create_program("ENG")
        repo.add(program)
        session.flush()
        assert repo.exists_by_code(ProgramCode(value="ENG")) is True

    def test_exists_by_code_returns_false(
        self, repo: SqlAlchemyProgramRepository
    ):
        assert repo.exists_by_code(ProgramCode(value="NONEXISTENT")) is False

    def test_exists_by_id(self, repo: SqlAlchemyProgramRepository, session):
        program = _create_program("ENG")
        repo.add(program)
        session.flush()

        assert repo.exists_by_id(program.id) is True
        assert repo.exists_by_id("not-found") is False

    def test_update_scalar_fields(self, repo: SqlAlchemyProgramRepository, session):
        program = _create_program_with_level("ENG", "English")
        repo.add(program)
        session.flush()

        loaded = repo.get_by_id(program.id)
        assert loaded is not None
        loaded.activate()
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(program.id)
        assert reloaded is not None
        assert reloaded.status == ProgramStatus.ACTIVE
        assert reloaded.version == 3  # 1(create) + 1(add_level) + 1(activate)

    def test_add_with_levels(self, repo: SqlAlchemyProgramRepository, session):
        program = _create_program_with_level("ENG", "English")
        repo.add(program)
        session.flush()

        loaded = repo.get_by_id(program.id)
        assert loaded is not None
        assert len(loaded.levels) == 1
        assert loaded.levels[0].sequence_number == 1
        assert loaded.levels[0].name == "Beginner"

    def test_update_with_levels(self, repo: SqlAlchemyProgramRepository, session):
        program = _create_program_with_level("ENG", "English")
        repo.add(program)
        session.flush()

        loaded = repo.get_by_id(program.id)
        assert loaded is not None
        assert len(loaded.levels) == 1

        new_level = Level(id=uuid4(), sequence_number=2, name="Intermediate")
        loaded.add_level(new_level)
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(program.id)
        assert reloaded is not None
        assert len(reloaded.levels) == 2

    def test_add_with_book_package(self, repo: SqlAlchemyProgramRepository, session):
        program = _create_program_with_level("ENG", "English")
        program.activate()
        level = program.levels[0]
        package = BookPackage(
            id=uuid4(),
            name="Book Set 1",
            description="Beginner books",
            price=BookPrice(amount=Decimal(500)),
        )
        program.assign_book_package_to_level(str(level.id), package)
        repo.add(program)
        session.flush()

        loaded = repo.get_by_id(program.id)
        assert loaded is not None
        assert len(loaded.levels) == 1
        assert loaded.levels[0].book_package is not None
        assert loaded.levels[0].book_package.name == "Book Set 1"
        assert loaded.levels[0].book_package.price is not None
        assert float(loaded.levels[0].book_package.price.amount) == 500

    def test_add_with_assessment_plan(
        self, repo: SqlAlchemyProgramRepository, session
    ):
        program = _create_program_with_level("ENG", "English")
        program.activate()
        level = program.levels[0]
        plan = AssessmentPlan(id=uuid4(), name="Final Exam", description="End of year")
        program.assign_assessment_plan_to_level(str(level.id), plan)
        repo.add(program)
        session.flush()

        loaded = repo.get_by_id(program.id)
        assert loaded is not None
        assert len(loaded.levels) == 1
        assert loaded.levels[0].assessment_plan is not None
        assert loaded.levels[0].assessment_plan.name == "Final Exam"

    def test_optimistic_locking_conflict(
        self, repo: SqlAlchemyProgramRepository, session
    ):
        program = _create_program_with_level("ENG", "English")
        repo.add(program)
        session.flush()

        session.expire_all()

        obj1 = repo.get_by_id(program.id)
        obj2 = repo.get_by_id(program.id)
        assert obj1 is not None
        assert obj2 is not None

        obj1.activate()
        repo.update(obj1)
        session.flush()

        obj2.activate()
        with pytest.raises(ConflictError):
            repo.update(obj2)

    def test_list_all(self, repo: SqlAlchemyProgramRepository, session):
        repo.add(_create_program("ENG", "English"))
        repo.add(_create_program("FR", "French"))
        session.flush()

        programs = repo.list_all()
        assert len(programs) == 2
        codes = {str(p.code) for p in programs}
        assert codes == {"ENG", "FR"}

    def test_list_all_returns_empty(
        self, repo: SqlAlchemyProgramRepository
    ):
        programs = repo.list_all()
        assert programs == []

    def test_get_active(self, repo: SqlAlchemyProgramRepository, session):
        p1 = _create_program_with_level("ENG", "English")
        p1.activate()
        p2 = _create_program_with_level("FR", "French")
        repo.add(p1)
        repo.add(p2)
        session.flush()

        active = repo.get_active()
        assert len(active) == 1
        assert str(active[0].code) == "ENG"

    def test_remove(self, repo: SqlAlchemyProgramRepository, session):
        program = _create_program("ENG", "English")
        repo.add(program)
        session.flush()

        repo.remove(program)
        session.flush()

        assert repo.get_by_id(program.id) is None

    def test_next_id_returns_uuid_string(
        self, repo: SqlAlchemyProgramRepository
    ):
        id1 = repo.next_id()
        id2 = repo.next_id()
        assert id1 != id2
        UUID(id1)
        UUID(id2)
