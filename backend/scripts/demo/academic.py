"""ACT-16 §3 — the academic structures the rest of the scenario stands on.

``scripts/seed_demo_data.py`` already seeds two subject → program →
curriculum → level → group paths (MATH/PRG-B1 and Eng/eng/FNF). This module
adds only what those paths cannot express:

* a program with ``requires_placement_test = True``, so the ACT-23/ACT-25
  placement precondition on ``ConfirmAdmissionRequest`` is a real gate in
  the demo rather than a dormant branch. The flag is set **at creation**
  through ``CreateProgramCommand`` — the field ACT-23 shipped — so no row
  is mutated to obtain it;
* two levels under that program's curriculum, because choosing a level is
  what a placement test is *for*;
* ``Scope`` rows — §3's "Scope/Unit where implemented"; ADR-044 Phase 1
  shipped Scope under Level;
* the group's ``PLANNING → OPEN → ACTIVE`` walk via the certified
  ``TransitionGroupHandler``, so the group hosting demo lessons is in a
  state a real one would be in.

Nothing here declares or enforces capacity: ``min_capacity`` /
``max_capacity`` keep their command defaults (OD-G7 — declarations only,
never enforced, never occupancy).
"""

from __future__ import annotations

from dataclasses import dataclass

from app.application.group.commands import CreateGroupCommand, TransitionGroupCommand
from app.application.group.handlers import (
    CreateGroupHandler,
    TransitionGroupHandler,
)
from app.application.group.handlers import (
    _ReferenceValidator as _GroupReferenceValidator,
)
from app.application.program.commands import (
    CreateCurriculumCommand,
    CreateLevelCommand,
    CreateProgramCommand,
    CreateScopeCommand,
)
from app.application.program.handlers import (
    CreateCurriculumHandler,
    CreateLevelHandler,
    CreateProgramHandler,
    CreateScopeHandler,
    _CurriculumReferenceValidator,
    _LevelReferenceValidator,
    _ProgramReferenceValidator,
    _ScopeReferenceValidator,
)
from app.domains.group.value_objects.group_status import GroupStatus
from app.domains.shared.identifier import GroupId
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.group.group_repository import (
    SqlAlchemyGroupRepository,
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
from app.infrastructure.persistence.program.scope_repository import (
    SqlAlchemyScopeRepository,
)
from app.infrastructure.persistence.subject.subject_repository import (
    SqlAlchemySubjectRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.curriculum_repository import (
    CurriculumRepository as LegacyCurriculumRepository,
)
from app.repositories.level_repository import LevelRepository as LegacyLevelRepository
from app.repositories.program_repository import (
    ProgramRepository as LegacyProgramRepository,
)
from app.repositories.subject_repository import (
    SubjectRepository as LegacySubjectRepository,
)
from scripts.demo.context import DemoContext, code_of, run

# The placement-gated path. English is the subject: a placement test that
# assigns a language level is the realistic case, and the "Eng" subject is
# already seeded by the existing entry point.
SUBJECT_CODE = "Eng"
PROGRAM_CODE = "PRG-PL1"
CURRICULUM_CODE = "CUR-PL1"
LEVEL_CODE = "L1"
LEVEL_2_CODE = "L2"
GROUP_CODE = "G-PL1"
SCOPE_CODES = ("U1", "U2")


@dataclass(frozen=True)
class PlacementPath:
    """The ids the admission → enrollment → learning steps need."""

    subject_id: str
    program_id: str
    curriculum_id: str
    level_id: str
    level_2_id: str
    group_id: str


def _first_by_code(rows: list, code: str, attr: str = "code"):
    return next((r for r in rows if code_of(r, attr) == code), None)


def seed_placement_path(ctx: DemoContext) -> PlacementPath:
    """Create (or find) the placement-gated academic path and return its ids."""
    tenant_id = ctx.tenant_id
    session = ctx.session

    subjects = SqlAlchemySubjectRepository(session, tenant_id=tenant_id)
    subject = _first_by_code(subjects.list_by_tenant(tenant_id), SUBJECT_CODE)
    if subject is None:
        raise RuntimeError(
            f"Subject {SUBJECT_CODE!r} is missing — scripts/seed_demo_data.py "
            "seeds it before this step runs."
        )

    programs = SqlAlchemyProgramRepository(session, tenant_id=tenant_id)
    program = _first_by_code(programs.list_by_tenant(tenant_id), PROGRAM_CODE)
    if program is None:
        run(
            CreateProgramHandler(
                programs,
                SessionUnitOfWork(session),
                InMemoryEventPublisher(),
                # R-2.2: the validator's Subject reader is a required
                # dependency. This seed passes no ``subject_id``, so the
                # reader is never probed — it is supplied because a validator
                # that could be built without one would accept a cross-tenant
                # reference from any other caller.
                _ProgramReferenceValidator(
                    programs, LegacySubjectRepository(session),
                ),
            ),
            CreateProgramCommand(
                tenant_id=tenant_id,
                code=PROGRAM_CODE,
                name="English Placement Track",
                description=(
                    "Applicants sit a placement test before their admission "
                    "request may be confirmed."
                ),
                display_order=2,
                # ACT-23's shipped field. Set at creation — there is no
                # SetPlacementRequirement command and none is invented here.
                requires_placement_test=True,
            ),
            f"Program {PROGRAM_CODE}",
        )
        program = _first_by_code(programs.list_by_tenant(tenant_id), PROGRAM_CODE)
    assert program is not None

    curricula = SqlAlchemyCurriculumRepository(session, tenant_id=tenant_id)
    curriculum = _first_by_code(curricula.list_by_tenant(tenant_id), CURRICULUM_CODE)
    if curriculum is None:
        run(
            CreateCurriculumHandler(
                curricula,
                SessionUnitOfWork(session),
                InMemoryEventPublisher(),
                _CurriculumReferenceValidator(LegacyProgramRepository(session)),
            ),
            CreateCurriculumCommand(
                tenant_id=tenant_id,
                program_id=str(program.id),
                code=CURRICULUM_CODE,
                name="Cambridge Pathway",
            ),
            f"Curriculum {CURRICULUM_CODE}",
        )
        curriculum = _first_by_code(
            curricula.list_by_tenant(tenant_id), CURRICULUM_CODE
        )
    assert curriculum is not None

    levels = SqlAlchemyLevelRepository(session, tenant_id=tenant_id)
    level_ids: dict[str, str] = {}
    for order, (code, name) in enumerate(
        ((LEVEL_CODE, "Starters"), (LEVEL_2_CODE, "Movers")), start=1
    ):
        # Level codes are unique per curriculum, so the probe must be
        # curriculum-scoped: a bare "L1" probe would match the sibling
        # curricula that already own an L1.
        level = next(
            (
                lv
                for lv in levels.list_by_tenant(tenant_id)
                if code_of(lv) == code
                and str(getattr(lv, "curriculum_id", "")) == str(curriculum.id)
            ),
            None,
        )
        if level is None:
            run(
                CreateLevelHandler(
                    levels,
                    SessionUnitOfWork(session),
                    InMemoryEventPublisher(),
                    _LevelReferenceValidator(LegacyCurriculumRepository(session)),
                ),
                CreateLevelCommand(
                    tenant_id=tenant_id,
                    curriculum_id=str(curriculum.id),
                    code=code,
                    name=name,
                    display_order=order,
                ),
                f"Level {CURRICULUM_CODE}/{code}",
            )
            level = next(
                (
                    lv
                    for lv in levels.list_by_tenant(tenant_id)
                    if code_of(lv) == code
                    and str(getattr(lv, "curriculum_id", "")) == str(curriculum.id)
                ),
                None,
            )
        assert level is not None
        level_ids[code] = str(level.id)

    seed_scopes(ctx, level_ids[LEVEL_CODE])

    group_id = seed_group(
        ctx,
        subject_id=str(subject.id),
        program_id=str(program.id),
        level_id=level_ids[LEVEL_CODE],
    )
    return PlacementPath(
        subject_id=str(subject.id),
        program_id=str(program.id),
        curriculum_id=str(curriculum.id),
        level_id=level_ids[LEVEL_CODE],
        level_2_id=level_ids[LEVEL_2_CODE],
        group_id=group_id,
    )


def seed_scopes(ctx: DemoContext, level_id: str) -> list[str]:
    """§3's "Scope/Unit where implemented" — ADR-044 Phase 1 Scope rows.

    ``exists_code(level_id, code)`` is the repository's own probe, and
    scope codes are unique per level, so re-running skips.
    """
    repo = SqlAlchemyScopeRepository(ctx.session, tenant_id=ctx.tenant_id)
    names = {"U1": "Unit 1 — Greetings", "U2": "Unit 2 — My Family"}
    created: list[str] = []
    for order, code in enumerate(SCOPE_CODES, start=1):
        if repo.exists_code(level_id, code):
            continue
        run(
            CreateScopeHandler(
                repo,
                SessionUnitOfWork(ctx.session),
                InMemoryEventPublisher(),
                _ScopeReferenceValidator(
                    SqlAlchemyLevelRepository(ctx.session, tenant_id=ctx.tenant_id)
                ),
            ),
            CreateScopeCommand(
                tenant_id=ctx.tenant_id,
                level_id=level_id,
                code=code,
                name=names[code],
                display_order=order,
            ),
            f"Scope {code}",
        )
        created.append(code)
    return created


def seed_group(
    ctx: DemoContext, *, subject_id: str, program_id: str, level_id: str
) -> str:
    """The group demo lessons are taught in, advanced to ACTIVE."""
    session = ctx.session
    tenant_id = ctx.tenant_id
    repo = SqlAlchemyGroupRepository(session, tenant_id=tenant_id)
    group = _first_by_code(repo.list_by_tenant(tenant_id), GROUP_CODE)
    if group is None:
        run(
            CreateGroupHandler(
                repo,
                SessionUnitOfWork(session),
                InMemoryEventPublisher(),
                _GroupReferenceValidator(
                    session,
                    LegacySubjectRepository(session),
                    LegacyProgramRepository(session),
                    LegacyLevelRepository(session),
                    LegacyCurriculumRepository(session),
                ),
            ),
            CreateGroupCommand(
                tenant_id=tenant_id,
                subject_id=subject_id,
                program_id=program_id,
                level_id=level_id,
                code=GROUP_CODE,
                name="English Placement — Starters A",
            ),
            f"Group {GROUP_CODE}",
        )
        group = _first_by_code(repo.list_by_tenant(tenant_id), GROUP_CODE)
    assert group is not None
    activate_group(ctx, str(group.id))
    return str(group.id)


def activate_group(ctx: DemoContext, group_id: str) -> None:
    """Walk PLANNING → OPEN → ACTIVE using only authorized edges.

    Idempotent because it re-reads the group's status and only issues the
    edges still missing; a group already ACTIVE (or past it) is left alone.
    Nothing in Enrollment, Learning or Attendance gates on group status —
    this is realism, not a precondition someone invented.
    """
    repo = SqlAlchemyGroupRepository(ctx.session, tenant_id=ctx.tenant_id)
    handler = TransitionGroupHandler(
        repo, SessionUnitOfWork(ctx.session), InMemoryEventPublisher()
    )
    for target in (GroupStatus.OPEN, GroupStatus.ACTIVE):
        group = repo.get_by_id(GroupId(group_id))
        if group is None:
            raise RuntimeError(f"Group {group_id} vanished mid-activation")
        if group.status is target:
            continue
        if not GroupStatus.can_transition_to(group.status, target):
            # Already past this edge (ACTIVE/PAUSED/COMPLETED/ARCHIVED) —
            # never force it: the matrix is the authority.
            continue
        run(
            handler,
            TransitionGroupCommand(
                group_id=GroupId(group_id), target_status=target.value
            ),
            f"Group {group_id} → {target.value}",
        )
