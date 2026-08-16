"""Seed a deterministic demo business dataset for pilot evaluation (A1).

TECH pilot-readiness act (Board decision 2026-08-14 — Decision A).

This script creates a small, deterministic, repeatable demo dataset on top of
the certified v2.0.0 backend by reusing the CERTIFIED application handlers
(the same handlers the API adapters invoke) — no parallel initialization
architecture is invented.

Reuses:
  * scripts/create_school.py   -> school/tenant (must run first)
  * scripts/create_admin.py    -> super_admin principal (must run first)
  * scripts/seed_identity_roles.py -> canonical RBAC (must run first)

Design rules (per the A1 authorization):
  * DEMO-ONLY — never run against production; no real personal data.
  * Deterministic — fixed codes/names; idempotent (existing rows are
    detected via the certified repository probes and skipped).
  * Respects the existing domain model and tenancy boundaries
    (tenant_id from the demo school; every command is tenant-scoped).
  * Does NOT modify Teaching Event Contract v2, TEACH-002, ADR-042,
    events, the Lesson aggregate, DomainEvent, or tenant propagation.
  * Does NOT create Scheduling/Workflow data, Assessment consumers,
    Finance expansion, Reports, or BCMP-016 artifacts.

Seeded reference data (certified command handlers):
  * Subject   (MATH)
  * Program   (PRG-B1) + Level (L1)
  * AcademicYear (AY2026)
  * Group     (G-A1) — re-enabled after the group-status PG enum fix
    (Board decision 2026-08-14, OPTION A)
  * Student   (STU-DEMO1, STU-DEMO2)

NOT seeded (exercised by the pilot user through the API):
  * Teacher (identity provisioning), Enrollment, Lessons, Attendance.

Demo identity (development/demo-only — NOT production secrets):
  * school : code EDU001 "EduNova Demo School" (create_school.py)
  * admin  : admin@edunova.com (create_admin.py)
"""

from __future__ import annotations

import sys
from datetime import date

from sqlalchemy.orm import Session

from app.application.academic_year.commands import CreateAcademicYearCommand
from app.application.academic_year.handlers import CreateAcademicYearHandler
from app.application.program.commands import (
    CreateCurriculumCommand,
    CreateLevelCommand,
    CreateProgramCommand,
)
from app.application.program.handlers import (
    _CurriculumReferenceValidator,
    CreateCurriculumHandler,
    CreateLevelHandler,
    CreateProgramHandler,
    _LevelReferenceValidator,
    _ProgramReferenceValidator,
)
from app.application.student.commands import CreateStudentCommand
from app.application.student.handlers import CreateStudentHandler
from app.application.subject.commands import CreateSubjectCommand
from app.application.subject.handlers import CreateSubjectHandler
from app.db.session import SessionLocal
from app.db.base import Base  # noqa: F401 — registers all ORM models (School/User registry)
from app.domains.shared.result import Result
from app.domains.student.entities.student import Gender
from app.models.school import School
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.academic_year.academic_year_repository import (
    SqlAlchemyAcademicYearRepository,
)
from app.infrastructure.persistence.program.curriculum_repository import (
    SqlAlchemyCurriculumRepository,
)
from app.infrastructure.persistence.program.level_repository import (
    SqlAlchemyLevelRepository,
)
from app.infrastructure.persistence.program.program_repository import (
    SqlAlchemyProgramRepository,
)
from app.infrastructure.persistence.student.student_repository import (
    SqlAlchemyStudentRepository,
)
from app.infrastructure.persistence.subject.subject_repository import (
    SqlAlchemySubjectRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.curriculum_repository import (
    CurriculumRepository as LegacyCurriculumRepository,
)
from app.repositories.program_repository import ProgramRepository as LegacyProgramRepository

DEMO_SCHOOL_CODE = "EDU001"  # create_school.py fixed code

_TENANT_CACHE: dict[str, str] = {}


def _tenant(session: Session) -> str:
    """Resolve the demo school's id as the tenant (ADR-027: tenant = school
    id, 1:1 — create_admin.py precedent ``tenant_id=school.id``), cached."""
    if not _TENANT_CACHE:
        school = session.query(School).filter_by(code=DEMO_SCHOOL_CODE).first()
        if school is None:
            raise RuntimeError(
                f"Demo school '{DEMO_SCHOOL_CODE}' not found — run scripts/create_school.py first"
            )
        _TENANT_CACHE["tenant"] = str(school.id)
    return _TENANT_CACHE["tenant"]


def _run(handler, command) -> Result:
    return handler.handle(command)


def _codes(repo, tenant_id: str, attr: str = "code") -> set[str]:
    """Probe existing rows by code attr via the certified list_by_tenant."""
    codes: set[str] = set()
    for row in repo.list_by_tenant(tenant_id):
        code = getattr(row, attr)
        codes.add(getattr(code, "value", code) if not isinstance(code, str) else code)
    return codes


def _code_of(row) -> str:
    """Return the plain-string code for a row whose code may be a VO."""
    code = getattr(row, "code")
    return getattr(code, "value", code) if not isinstance(code, str) else code


def seed_subject(session: Session) -> str:
    repo = SqlAlchemySubjectRepository(session, tenant_id=_tenant(session))
    if "MATH" in _codes(repo, _tenant(session)):
        return "MATH"
    result = _run(
        CreateSubjectHandler(repo, SessionUnitOfWork(session), InMemoryEventPublisher()),
        CreateSubjectCommand(
            tenant_id=_tenant(session), code="MATH", name="Mathematics",
        ),
    )
    if result.is_failure:
        raise RuntimeError(f"Subject seed failed: {result.error_or_none()}")
    return "MATH"


def seed_program(session: Session) -> str:
    repo = SqlAlchemyProgramRepository(session, tenant_id=_tenant(session))
    if "PRG-B1" in _codes(repo, _tenant(session)):
        return "PRG-B1"
    result = _run(
        CreateProgramHandler(
            repo,
            SessionUnitOfWork(session),
            InMemoryEventPublisher(),
            _ProgramReferenceValidator(repo),
        ),
        CreateProgramCommand(tenant_id=_tenant(session), code="PRG-B1", name="Beginner Track"),
    )
    if result.is_failure:
        raise RuntimeError(f"Program seed failed: {result.error_or_none()}")
    return "PRG-B1"


def seed_curriculum(session: Session, program_code: str) -> str:
    repo = SqlAlchemyCurriculumRepository(session, tenant_id=_tenant(session))
    if "CUR-B1" in _codes(repo, _tenant(session)):
        return "CUR-B1"
    prog_repo = SqlAlchemyProgramRepository(session, tenant_id=_tenant(session))
    program = next((p for p in prog_repo.list_by_tenant(_tenant(session)) if _code_of(p) == program_code), None)
    if program is None:
        raise RuntimeError(f"Program {program_code} not found for curriculum seed")
    result = _run(
        CreateCurriculumHandler(
            repo,
            SessionUnitOfWork(session),
            InMemoryEventPublisher(),
            _CurriculumReferenceValidator(LegacyProgramRepository(session)),
        ),
        CreateCurriculumCommand(
            tenant_id=_tenant(session), program_id=str(program.id),
            code="CUR-B1", name="Beginner Curriculum",
        ),
    )
    if result.is_failure:
        raise RuntimeError(f"Curriculum seed failed: {result.error_or_none()}")
    return "CUR-B1"


def seed_level(session: Session, curriculum_code: str) -> str:
    repo = SqlAlchemyLevelRepository(session, tenant_id=_tenant(session))
    if "L1" in _codes(repo, _tenant(session)):
        return "L1"
    cur_repo = SqlAlchemyCurriculumRepository(session, tenant_id=_tenant(session))
    curriculum = next((c for c in cur_repo.list_by_tenant(_tenant(session)) if _code_of(c) == curriculum_code), None)
    if curriculum is None:
        raise RuntimeError(f"Curriculum {curriculum_code} not found for level seed")
    result = _run(
        CreateLevelHandler(
            repo,
            SessionUnitOfWork(session),
            InMemoryEventPublisher(),
            _LevelReferenceValidator(LegacyCurriculumRepository(session)),
        ),
        CreateLevelCommand(
            tenant_id=_tenant(session), curriculum_id=str(curriculum.id),
            code="L1", name="Level 1",
        ),
    )
    if result.is_failure:
        raise RuntimeError(f"Level seed failed: {result.error_or_none()}")
    return "L1"


def seed_academic_year(session: Session) -> str:
    repo = SqlAlchemyAcademicYearRepository(session, tenant_id=_tenant(session))
    existing = repo.list_by_tenant(_tenant(session))
    if any(getattr(y, "name", None) == "Academic Year 2026" for y in existing):
        return "AY2026"
    result = _run(
        CreateAcademicYearHandler(repo, SessionUnitOfWork(session), InMemoryEventPublisher()),
        CreateAcademicYearCommand(
            tenant_id=_tenant(session),
            name="Academic Year 2026",
            start_date=date(2026, 9, 1),
            end_date=date(2027, 6, 30),
            is_current=True,
        ),
    )
    if result.is_failure:
        raise RuntimeError(f"AcademicYear seed failed: {result.error_or_none()}")
    return "AY2026"


def seed_group(session: Session) -> str:
    """Seed the demo Group via the certified CreateGroupHandler.
    Re-enabled after the group-status PG enum fix (Board decision
    2026-08-14 — OPTION A)."""
    from app.application.group.commands import CreateGroupCommand
    from app.application.group.handlers import CreateGroupHandler, _ReferenceValidator
    from app.infrastructure.persistence.group.group_repository import (
        SqlAlchemyGroupRepository,
    )
    from app.repositories.level_repository import LevelRepository as LegacyLevelRepository
    from app.repositories.program_repository import ProgramRepository as LegacyProgramRepository
    from app.repositories.subject_repository import SubjectRepository as LegacySubjectRepository

    repo = SqlAlchemyGroupRepository(session, tenant_id=_tenant(session))
    if "G-A1" in _codes(repo, _tenant(session)):
        return "G-A1"
    subj_repo = SqlAlchemySubjectRepository(session, tenant_id=_tenant(session))
    prog_repo = SqlAlchemyProgramRepository(session, tenant_id=_tenant(session))
    lvl_repo = SqlAlchemyLevelRepository(session, tenant_id=_tenant(session))
    subject = next((s for s in subj_repo.list_by_tenant(_tenant(session)) if _code_of(s) == "MATH"), None)
    program = next((p for p in prog_repo.list_by_tenant(_tenant(session)) if _code_of(p) == "PRG-B1"), None)
    level = next(
        (lv for lv in lvl_repo.list_by_tenant(_tenant(session)) if _code_of(lv) == "L1"),
        None,
    )
    if subject is None or program is None or level is None:
        raise RuntimeError("Group seed dependencies missing (subject/program/level)")
    result = _run(
        CreateGroupHandler(
            repo,
            SessionUnitOfWork(session),
            InMemoryEventPublisher(),
            _ReferenceValidator(
                session,
                LegacySubjectRepository(session),
                LegacyProgramRepository(session),
                LegacyLevelRepository(session),
                LegacyCurriculumRepository(session),
            ),
        ),
        CreateGroupCommand(
            tenant_id=_tenant(session),
            subject_id=str(subject.id),
            program_id=str(program.id),
            level_id=str(level.id),
            code="G-A1",
            name="Group A1",
        ),
    )
    if result.is_failure:
        raise RuntimeError(f"Group seed failed: {result.error_or_none()}")
    return "G-A1"


def seed_student(session: Session, code: str, first: str, last: str) -> str:
    repo = SqlAlchemyStudentRepository(session, tenant_id=_tenant(session))
    if code in _codes(repo, _tenant(session), attr="student_code"):
        return code
    result = _run(
        CreateStudentHandler(repo, SessionUnitOfWork(session), InMemoryEventPublisher()),
        CreateStudentCommand(
            tenant_id=_tenant(session),
            student_code=code,
            first_name=first,
            last_name=last,
            gender=Gender.MALE,
        ),
    )
    if result.is_failure:
        raise RuntimeError(f"Student seed failed ({code}): {result.error_or_none()}")
    return code


def main() -> None:
    session: Session = SessionLocal()
    try:
        _tenant(session)  # resolve + cache the demo tenant
        subject_code = seed_subject(session)
        session.commit()
        program_code = seed_program(session)
        session.commit()
        curriculum_code = seed_curriculum(session, program_code)
        session.commit()
        level_code = seed_level(session, curriculum_code)
        session.commit()
        year_code = seed_academic_year(session)
        session.commit()
        group_code = seed_group(session)
        session.commit()
        student1 = seed_student(session, "STU-DEMO1", "Demo", "Student One")
        session.commit()
        student2 = seed_student(session, "STU-DEMO2", "Demo", "Student Two")
        session.commit()
        print("✅ Demo business dataset created (deterministic, idempotent).")
        print(f"  subject : {subject_code}")
        print(f"  program : {program_code} / curriculum {curriculum_code} / level {level_code}")
        print(f"  year    : {year_code}")
        print(f"  group   : {group_code}")
        print(f"  students: {student1}, {student2}")
        print("NOT seeded (exercised by the pilot user via the API):")
        print("  Teacher (identity provisioning), Enrollment, Lessons, Attendance")
    except Exception as exc:  # pragma: no cover
        session.rollback()
        print(f"❌ Demo seed failed: {exc}", file=sys.stderr)
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
