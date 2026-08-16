from app.models.curriculum import Curriculum
from app.models.group import Group
from app.models.level import Level
from app.models.program import Program
from app.models.subject import Subject
from app.repositories.group_repository import GroupRepository
from tests.factories.school_factory import SchoolFactory


def test_get_by_code_is_scoped_to_school(db):
    school = SchoolFactory.create(db)
    program = Program(school_id=school.id, code="ENG", name="English")
    subject = Subject(school_id=school.id, code="EN", name="English")
    db.add_all([program, subject])
    db.commit()

    # ADR-044 Phase 1 (Q2): Level is Curriculum-scoped.
    curriculum = Curriculum(
        school_id=school.id,
        program_id=program.id,
        code="CUR",
        name="Default",
    )
    db.add(curriculum)
    db.commit()

    level = Level(
        school_id=school.id,
        curriculum_id=curriculum.id,
        code="A1",
        name="Beginner",
    )
    db.add(level)
    db.commit()

    group = Group(
        school_id=school.id,
        subject_id=subject.id,
        program_id=program.id,
        level_id=level.id,
        code="A1-A",
        name="A1 Morning",
    )
    db.add(group)
    db.commit()

    repository = GroupRepository(db)

    assert repository.get_by_code(school.id, "A1-A") == group
    assert repository.exists_code(school.id, "A1-A") is True
