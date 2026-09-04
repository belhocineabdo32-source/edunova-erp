"""ACT-16 §3 — students, guardians and student↔guardian relationships.

Every row is written through the certified Students BC handlers
(``CreateStudentHandler``, ``RegisterGuardianHandler``,
``LinkGuardianToStudentHandler``) — the same handlers ``POST /students``,
``POST /guardians`` and ``POST /students/{id}/guardians`` invoke.

**Idempotency (§7)** uses the repositories' own probes:
``find_by_student_code`` for students, ``find_by_pair`` for a link. Guardians
have **no** unique constraint by ratification (ADR-037 §18.5 — "two guardians
may share a name and phone"), so the probe is a demo-name match over
``list_by_tenant``: a probe, not a new global uniqueness rule.

A probe that matches is not, by itself, permission to write: a student code is
unique per tenant, so a matching row might be someone else's. Every student
here is therefore proved by identity (name and birth date) before it is reused,
and a mismatch stops the seed instead of annexing the record.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.student.commands import (
    CreateStudentCommand,
    LinkGuardianToStudentCommand,
    RegisterGuardianCommand,
)
from app.application.student.handlers import (
    CreateStudentHandler,
    LinkGuardianToStudentHandler,
    RegisterGuardianHandler,
)
from app.domains.student.entities.student import Gender
from app.domains.student.value_objects.guardian_relationship import (
    GuardianRelationship,
)
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.student.guardian_repository import (
    SqlAlchemyGuardianRepository,
)
from app.infrastructure.persistence.student.student_guardian_repository import (
    SqlAlchemyStudentGuardianRepository,
)
from app.infrastructure.persistence.student.student_repository import (
    SqlAlchemyStudentRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from scripts.demo.context import DemoContext, SeedFailure, run


@dataclass(frozen=True)
class StudentSpec:
    """One demo student, spelled out so a re-run recreates the same person."""

    code: str
    first_name: str
    last_name: str
    gender: Gender
    birth_date: date
    phone: str


# ACT-16 owns its people. The codes are namespaced rather than continuing the
# A1 ``STU-DEMO1..n`` series, and the reason is not tidiness: in the
# development database ``STU-DEMO3`` already belonged to an unrelated person
# who carried an open English enrollment, and the pipeline's first run adopted
# that row because a code match was read as proof of identity. §2's discipline
# applies one level down — never write against a row merely because it exists
# — so every student here is probed by code *and* proved by identity before
# being reused, and the codes cannot collide with the A1 pair.
#
# The applicant is the student the admission pipeline enrolls: Admission never
# materializes a student (ADR-033 E-1 — ``students`` is Student BC territory),
# so the handoff needs one to exist first.
APPLICANT = StudentSpec(
    code="STU-DEMO-ADM1",
    first_name="Amina",
    last_name="Benali",
    gender=Gender.FEMALE,
    birth_date=date(2014, 4, 18),
    phone="0550100002",  # her guardian's — one family, one number
)

# The rest of the cohort, enrolled through the Enrollment BC's own surface.
# A register with one student teaches nothing about attendance, and three is
# what the demo's three attendance statuses need.
COHORT = (
    StudentSpec(
        code="STU-DEMO-PL1",
        first_name="Yacine",
        last_name="Haddad",
        gender=Gender.MALE,
        birth_date=date(2014, 2, 11),
        phone="0550100001",
    ),
    StudentSpec(
        code="STU-DEMO-PL2",
        first_name="Nour",
        last_name="Haddad",
        gender=Gender.FEMALE,
        birth_date=date(2015, 6, 30),
        phone="0550100001",
    ),
)

APPLICANT_STUDENT_CODE = APPLICANT.code

# Two demo families. Guardian A holds both cohort students, which is the §8
# "at least one guardian with multiple students" case.
GUARDIAN_A_NAME = "Kamel Haddad"
GUARDIAN_A_PHONE = "0550100001"
GUARDIAN_B_NAME = "Farida Benali"
GUARDIAN_B_PHONE = "0550100002"


def _student_repo(ctx: DemoContext) -> SqlAlchemyStudentRepository:
    return SqlAlchemyStudentRepository(ctx.session, tenant_id=ctx.tenant_id)


def _guardian_repo(ctx: DemoContext) -> SqlAlchemyGuardianRepository:
    return SqlAlchemyGuardianRepository(ctx.session, tenant_id=ctx.tenant_id)


def _link_repo(ctx: DemoContext) -> SqlAlchemyStudentGuardianRepository:
    return SqlAlchemyStudentGuardianRepository(ctx.session, tenant_id=ctx.tenant_id)


def student_id_by_code(ctx: DemoContext, student_code: str) -> str | None:
    """The demo student's id, or None when that code is not seeded yet."""
    student = _student_repo(ctx).find_by_student_code(ctx.tenant_id, student_code)
    return str(student.id) if student is not None else None


def _ensure_student(ctx: DemoContext, spec: StudentSpec) -> str:
    """Create one demo student, or return the one already seeded.

    §7's probe is the student code, but a code match alone is not proof that
    the row is *this* person: codes are unique per tenant, so a row someone
    else created under the same code would otherwise be silently adopted — and
    then enrolled, invoiced and certificated by the rest of the pipeline. When
    the code is taken by a different person the seed stops and says so; the
    demo never edits or annexes a record it did not create.
    """
    existing = _student_repo(ctx).find_by_student_code(ctx.tenant_id, spec.code)
    if existing is not None:
        if (
            existing.first_name != spec.first_name
            or existing.last_name != spec.last_name
            or existing.birth_date != spec.birth_date
        ):
            raise SeedFailure(
                f"Student code {spec.code!r} in tenant {ctx.tenant_id} belongs "
                f"to {existing.first_name} {existing.last_name} "
                f"(born {existing.birth_date}), not to the demo student "
                f"{spec.first_name} {spec.last_name} (born {spec.birth_date}). "
                "Refusing to seed against someone else's record."
            )
        return str(existing.id)
    dto = run(
        CreateStudentHandler(
            _student_repo(ctx), SessionUnitOfWork(ctx.session), InMemoryEventPublisher()
        ),
        CreateStudentCommand(
            tenant_id=ctx.tenant_id,
            student_code=spec.code,
            first_name=spec.first_name,
            last_name=spec.last_name,
            gender=spec.gender,
            birth_date=spec.birth_date,
            phone=spec.phone,
            enrollment_date=date(2026, 9, 6),
        ),
        f"Student {spec.code}",
    )
    return dto.id


def seed_applicant_student(ctx: DemoContext) -> str:
    """The student the confirmed admission request is enrolled for."""
    return _ensure_student(ctx, APPLICANT)


def seed_cohort_students(ctx: DemoContext) -> tuple[str, ...]:
    """The students enrolled through the Enrollment BC's own surface."""
    return tuple(_ensure_student(ctx, spec) for spec in COHORT)


def seed_guardian(ctx: DemoContext, full_name: str, phone: str) -> str:
    """Register one demo guardian, or return the one already seeded."""
    for guardian in _guardian_repo(ctx).list_by_tenant(ctx.tenant_id):
        if guardian.full_name == full_name:
            return str(guardian.id)
    dto = run(
        RegisterGuardianHandler(
            _guardian_repo(ctx), SessionUnitOfWork(ctx.session), InMemoryEventPublisher()
        ),
        RegisterGuardianCommand(
            tenant_id=ctx.tenant_id, full_name=full_name, phone=phone
        ),
        f"Guardian {full_name!r}",
    )
    return dto.id


def link_guardian(
    ctx: DemoContext,
    student_id: str,
    guardian_id: str,
    relationship: GuardianRelationship,
) -> str:
    """Link a guardian to a student (idempotent via ``find_by_pair``)."""
    existing = _link_repo(ctx).find_by_pair(ctx.tenant_id, student_id, guardian_id)
    if existing is not None:
        return str(existing.id)
    dto = run(
        LinkGuardianToStudentHandler(
            _link_repo(ctx),
            _guardian_repo(ctx),
            _student_repo(ctx),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
        ),
        LinkGuardianToStudentCommand(
            tenant_id=ctx.tenant_id,
            student_id=student_id,
            guardian_id=guardian_id,
            relationship=relationship,
            created_by=ctx.actor_id,
        ),
        f"Student {student_id} ↔ guardian {guardian_id} link",
    )
    return dto.id
