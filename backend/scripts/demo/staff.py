"""ACT-16 demo staffing — the teacher who takes the demo group (§3, §5).

§3 authorizes "teachers (Teacher records, identity only where required,
group teacher assignments)", and the shipped creation path for a teacher is
``POST /api/v1/teachers`` (ADR-041 §7): exactly ONE Identity principal, ONE
legacy ``users`` anchor row, ONE ``teachers`` row, in ONE transaction. This
module replays that chain in the same order with the same collaborators; it
does not shortcut it, because ``teachers.user_id`` is an FK onto the anchor
and the anchor is only meaningful once Identity owns the credential.

**Identity is "where required" (§3).** A Teacher row cannot exist without a
``user_id``, so the ID-008 chain runs. It stops there: one principal, the
one shipped ``Teacher`` role, nothing else (§4 — no new role/permission).

**The one unavoidable direct persistence (§5).** The legacy ``users`` anchor
row has no handler — the router inserts it with ``session.add`` through
``_TeacherAnchor`` (ADR-041 RT-4, retained). Nothing authenticates against
it (``LEGACY_AUTH_DISABLED_HASH``); it exists to satisfy the FK and the NOT
NULL ``password_hash`` column. The seed reuses the router's own adapter
rather than re-implementing the insert, so there is one implementation of
that row in the codebase and not two.

**The ``Teacher`` role is NOT provisioned here.** ``scripts/seed_identity_
roles.py`` is the shipped bootstrap for the baseline roles, and the demo
seed must not become a second one (§5 — "Do NOT create a parallel database
initialization architecture"). A missing role raises ``SeedFailure`` naming
that script, mirroring the router's ``ROLE_NOT_PROVISIONED`` refusal.

**Not seeded, deliberately:** ``teacher_subject_capability``. GOV-11 §3
records capability as a record and not a gate, the table ships empty, and
nothing in the demo reads it — seeding it would imply an eligibility
mapping R13 forbids. ``salary`` stays ``None`` (§4 — no payroll).

**Idempotency (§7)** reuses gates the router already enforces: the
tenant-scoped ``employee_code`` probe for the Teacher row, the global
Identity email probe for the principal, ``exists_active_by_user_and_role``
for the membership, the anchor's own email probe for the legacy row, and
``list_by_group`` for the assignment. No new uniqueness rule is added.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.api.v1.teachers import _TeacherAnchor
from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.identity.commands import (
    ActivateUserCommand,
    AssignRoleCommand,
    CreateUserCommand,
)
from app.application.identity.handlers import (
    ActivateUserHandler,
    AssignRoleHandler,
    CreateUserHandler,
)
from app.application.teacher_assignment.commands import AssignGroupTeacherCommand
from app.application.teacher_assignment.handlers import (
    AssignGroupTeacherHandler,
    _ReferenceValidator,
)
from app.application.teachers.commands import CreateTeacherCommand
from app.application.teachers.handlers import CreateTeacherHandler
from app.domains.identity.entities.user import UserStatus
from app.domains.identity.value_objects.email import Email
from app.infrastructure.identity import Argon2Hasher
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.group.group_repository import (
    SqlAlchemyGroupRepository,
)
from app.infrastructure.persistence.identity.role_assignment_repository import (
    SqlAlchemyRoleAssignmentRepository,
)
from app.infrastructure.persistence.identity.role_repository import (
    SqlAlchemyRoleRepository,
)
from app.infrastructure.persistence.identity.user_repository import (
    SqlAlchemyUserRepository,
)
from app.infrastructure.persistence.teacher_assignment.repositories import (
    SqlAlchemyGroupTeacherAssignmentRepository,
)
from app.infrastructure.persistence.teachers.teacher_repository import (
    SqlAlchemyTeacherRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.models.user import User as LegacyUser
from app.schemas.teacher import TeacherCreate
from scripts.demo.academic import PlacementPath
from scripts.demo.context import DemoContext, SeedFailure, run

# The demo teacher. One person, one employee code, one group.
TEACHER_EMPLOYEE_CODE = "EMP-DEMO1"
TEACHER_FIRST_NAME = "Nabil"
TEACHER_LAST_NAME = "Saadi"
TEACHER_EMAIL = "nabil.saadi@demo.edunova.com"
TEACHER_PHONE = "0550100010"
TEACHER_SPECIALIZATION = "English Language"
TEACHER_QUALIFICATION = "MA English — CELTA"
TEACHER_HIRE_DATE = date(2026, 8, 24)

# A demo credential on the demo tenant, in the shape the shipped policy
# accepts. It is not a production secret and nothing outside the demo
# tenant can authenticate with it.
TEACHER_PASSWORD = "Teacher123!"

# The shipped baseline role (scripts/seed_identity_roles.py). Never created
# here — §4 forbids new roles and §5 forbids a second bootstrap.
TEACHER_ROLE_NAME = "Teacher"

# The assignment. PRIMARY, open-ended, starting with the academic year.
ASSIGNMENT_ROLE = "PRIMARY"
ASSIGNMENT_FROM = date(2026, 9, 1)
ASSIGNMENT_NOTES = "ACT-16 demo — primary teacher for the placement group."


@dataclass(frozen=True)
class StaffSet:
    """What the demo staffing step produced, for the later steps to use."""

    teacher_id: str
    assignment_id: str


# ---------------------------------------------------------------------------
# Collaborators — composed exactly as the two routers compose them
# ---------------------------------------------------------------------------


def _teachers(ctx: DemoContext) -> SqlAlchemyTeacherRepository:
    return SqlAlchemyTeacherRepository(ctx.session, tenant_id=ctx.tenant_id)


def _assignments(ctx: DemoContext) -> SqlAlchemyGroupTeacherAssignmentRepository:
    return SqlAlchemyGroupTeacherAssignmentRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _assignment_validator(ctx: DemoContext) -> _ReferenceValidator:
    """Teacher + Group probes, and ``None`` for subjects — GOV-11 §3.

    The router passes ``None`` deliberately: capability is not a
    precondition, and wiring a subject repository here would be the first
    half of an eligibility rule no ratification establishes. The seed keeps
    the same wiring so it exercises the shipped rule, not a stricter one.
    """
    return _ReferenceValidator(
        SqlAlchemyTeacherRepository(ctx.session, tenant_id=ctx.tenant_id),
        SqlAlchemyGroupRepository(ctx.session, tenant_id=ctx.tenant_id),
        None,
    )


def _payload() -> TeacherCreate:
    """The router's request model — one payload feeds both the anchor row and
    the ``CreateTeacherCommand``, as in ``POST /teachers``.

    ``salary`` is omitted rather than set: §4 forbids payroll, and the D-3B
    compensation surface must stay empty in the demo tenant.
    """
    return TeacherCreate(
        first_name=TEACHER_FIRST_NAME,
        last_name=TEACHER_LAST_NAME,
        email=TEACHER_EMAIL,
        phone=TEACHER_PHONE,
        password=TEACHER_PASSWORD,
        employee_code=TEACHER_EMPLOYEE_CODE,
        specialization=TEACHER_SPECIALIZATION,
        qualification=TEACHER_QUALIFICATION,
        hire_date=TEACHER_HIRE_DATE,
    )


# ---------------------------------------------------------------------------
# Identity (ID-008) — one principal, probed step by step
# ---------------------------------------------------------------------------


def _provision_identity(ctx: DemoContext) -> str:
    """CreateUser -> Activate -> AssignRole('Teacher', tenant); returns the id.

    Each step is probed on the gate the shipped surface already owns, so a
    half-finished run resumes rather than replaying into a conflict (§7):
    the email for the principal, ``status == PENDING`` for activation, and
    ``exists_active_by_user_and_role`` for tenant membership (ADR-027 §4).
    """
    user_repo = SqlAlchemyUserRepository(ctx.session)
    role_repo = SqlAlchemyRoleRepository(ctx.session)
    assignment_repo = SqlAlchemyRoleAssignmentRepository(ctx.session)
    email = Email(value=TEACHER_EMAIL)
    uow = SessionUnitOfWork(ctx.session)

    if user_repo.get_by_email(email) is None:
        run(
            CreateUserHandler(
                repository=user_repo,
                uow=uow,
                event_publisher=InMemoryEventPublisher(),
                dispatcher=DomainEventDispatcher(),
                current_user=ctx.actor,
            ),
            CreateUserCommand(
                email=TEACHER_EMAIL,
                # Hashed at the boundary, exactly as the router does — the
                # handler never sees a plaintext password.
                password_hash=str(Argon2Hasher().hash(TEACHER_PASSWORD)),
            ),
            f"Identity principal for {TEACHER_EMAIL}",
        )

    user = user_repo.get_by_email(email)
    if user is None:
        raise SeedFailure(
            f"Identity principal {TEACHER_EMAIL} is missing after CreateUser"
        )

    if user.status == UserStatus.PENDING:
        run(
            ActivateUserHandler(
                repository=user_repo,
                uow=uow,
                event_publisher=InMemoryEventPublisher(),
                dispatcher=DomainEventDispatcher(),
            ),
            ActivateUserCommand(user_id=str(user.id)),
            f"Activation of {TEACHER_EMAIL}",
        )

    role = role_repo.get_by_name(TEACHER_ROLE_NAME)
    if role is None:
        raise SeedFailure(
            f"The '{TEACHER_ROLE_NAME}' role is not provisioned in Identity. "
            "Run scripts/seed_identity_roles.py first — the demo seed never "
            "creates roles or permissions (ACT-16 §4) and must not become a "
            "second identity bootstrap (§5)."
        )

    if not assignment_repo.exists_active_by_user_and_role(user.id, role.id):
        run(
            AssignRoleHandler(
                user_repository=user_repo,
                role_repository=role_repo,
                assignment_repository=assignment_repo,
                uow=uow,
                event_publisher=InMemoryEventPublisher(),
                dispatcher=DomainEventDispatcher(),
                current_user=ctx.actor,
            ),
            AssignRoleCommand(
                user_id=str(user.id),
                role_id=str(role.id),
                tenant_id=ctx.tenant_id,
            ),
            f"'{TEACHER_ROLE_NAME}' membership for {TEACHER_EMAIL}",
        )

    return str(user.id)


# ---------------------------------------------------------------------------
# Teacher — ONE principal + ONE anchor + ONE teacher row (ADR-041 §7)
# ---------------------------------------------------------------------------


def seed_teacher(ctx: DemoContext) -> str:
    """The demo teacher, through the certified chain. Returns the Teacher id.

    Gate order is the router's: employee code first, then Identity, then the
    legacy anchor, then the Teacher row — so a duplicate employee code costs
    zero identity rows, which is the shipped contract.

    Where the seed differs from the router, it differs by *resuming* instead
    of refusing. The router answers an existing anchor row with 409
    ``DUPLICATE_EMAIL``, because a second HTTP caller asking for the same
    teacher is a conflict. A second seed run is not a second caller: it is
    the same run continuing, so an anchor left behind by an interrupted run
    is reused (``create_admin.py`` sets that script-side precedent). The
    employee-code probe above is what makes this safe — it returns before
    here whenever the Teacher row already exists.
    """
    existing = _teachers(ctx).find_by_employee_code(
        ctx.tenant_id, TEACHER_EMPLOYEE_CODE
    )
    if existing is not None:
        return str(existing.id)

    _provision_identity(ctx)

    data = _payload()

    # DIRECT PERSISTENCE, documented per §5: the legacy ``users`` anchor row.
    # There is no handler for it — the router's own adapter is the only
    # implementation, and it is reused here rather than copied. The row
    # carries a non-verifiable sentinel hash; Identity owns the credential.
    anchor_row = (
        ctx.session.query(LegacyUser)
        .filter(LegacyUser.email == TEACHER_EMAIL)
        .first()
    )
    if anchor_row is None:
        anchor_row = _TeacherAnchor(ctx.session).create_anchor_user(
            ctx.tenant_id, data
        )

    dto = run(
        CreateTeacherHandler(
            _teachers(ctx),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
        ),
        CreateTeacherCommand(
            tenant_id=ctx.tenant_id,
            user_id=str(anchor_row.id),
            employee_code=data.employee_code,
            first_name=data.first_name,
            last_name=data.last_name,
            email=str(data.email),
            phone=data.phone,
            specialization=data.specialization,
            qualification=data.qualification,
            hire_date=data.hire_date,
            salary=data.salary,
        ),
        f"Teacher {TEACHER_EMPLOYEE_CODE}",
    )
    return dto.id


# ---------------------------------------------------------------------------
# Group staffing (ACT-28 / GOV-11) — "Who teaches Group A?"
# ---------------------------------------------------------------------------


def assign_group_teacher(
    ctx: DemoContext, group_id: str, teacher_id: str
) -> str:
    """One open-ended PRIMARY assignment. Returns the assignment id.

    Idempotent on ``list_by_group`` — the seed recognises the row it wrote
    (this teacher on this group) and issues no command. It does not lean on
    R12's single-active-PRIMARY rule to deduplicate for it: R12 would answer
    a re-run with 409, and a conflict is not idempotency.

    No interval is closed and nothing is ended (GOV-11 §4.1 — "unassign"
    closes an interval and the demo has nothing to unassign).
    """
    for assignment in _assignments(ctx).list_by_group(ctx.tenant_id, group_id):
        if assignment.teacher_id == teacher_id:
            return str(assignment.id)

    dto = run(
        AssignGroupTeacherHandler(
            _assignments(ctx),
            SessionUnitOfWork(ctx.session),
            _assignment_validator(ctx),
        ),
        AssignGroupTeacherCommand(
            tenant_id=ctx.tenant_id,
            group_id=group_id,
            teacher_id=teacher_id,
            effective_from=ASSIGNMENT_FROM,
            effective_to=None,
            role=ASSIGNMENT_ROLE,
            notes=ASSIGNMENT_NOTES,
        ),
        f"{ASSIGNMENT_ROLE} teacher on group {group_id}",
    )
    return dto.id


def seed_staff(ctx: DemoContext, path: PlacementPath) -> StaffSet:
    """Staff the demo group: one teacher, one PRIMARY assignment.

    ``teacher_subject_capability`` stays empty on purpose — see the module
    docstring. No second teacher, no SUPPORT role, no closed interval: §8
    asks for a compact scenario, and one staffed group answers the question
    GOV-11 §4.6 exists to answer.
    """
    teacher_id = seed_teacher(ctx)
    assignment_id = assign_group_teacher(ctx, path.group_id, teacher_id)
    return StaffSet(teacher_id=teacher_id, assignment_id=assignment_id)
