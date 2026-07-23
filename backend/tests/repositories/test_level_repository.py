from app.models.level import Level
from app.models.program import Program
from app.repositories.level_repository import LevelRepository
from tests.factories.school_factory import SchoolFactory


def test_get_by_code_is_scoped_to_program(db):
    school = SchoolFactory.create(db)
    first_program = Program(
        school_id=school.id,
        code="ENG",
        name="English",
    )
    second_program = Program(
        school_id=school.id,
        code="FRE",
        name="French",
    )
    db.add_all([first_program, second_program])
    db.commit()

    level = Level(
        school_id=school.id,
        program_id=first_program.id,
        code="A1",
        name="Beginner",
    )
    db.add(level)
    db.commit()

    repository = LevelRepository(db)

    assert repository.get_by_code(first_program.id, "A1") == level
    assert repository.get_by_code(second_program.id, "A1") is None
    assert repository.exists_code(first_program.id, "A1") is True
