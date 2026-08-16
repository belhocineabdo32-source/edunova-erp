from app.models.curriculum import Curriculum
from app.models.level import Level
from app.models.program import Program
from app.repositories.level_repository import LevelRepository
from tests.factories.school_factory import SchoolFactory


def test_get_by_code_is_scoped_to_curriculum(db):
    """ADR-044 Phase 1 (Q2): legacy get_by_code is now curriculum-scoped."""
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

    first_curriculum = Curriculum(
        school_id=school.id,
        program_id=first_program.id,
        code="CUR",
        name="Default",
    )
    second_curriculum = Curriculum(
        school_id=school.id,
        program_id=second_program.id,
        code="CUR",
        name="Default",
    )
    db.add_all([first_curriculum, second_curriculum])
    db.commit()

    level = Level(
        school_id=school.id,
        curriculum_id=first_curriculum.id,
        code="A1",
        name="Beginner",
    )
    db.add(level)
    db.commit()

    repository = LevelRepository(db)

    assert repository.get_by_code(first_curriculum.id, "A1") == level
    assert repository.get_by_code(second_curriculum.id, "A1") is None
    assert repository.exists_code(first_curriculum.id, "A1") is True
