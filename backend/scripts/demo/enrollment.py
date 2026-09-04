"""ACT-16 §3 — enrollments, their lifecycle states and group assignment.

Two creation paths exist in the shipped system and the demo shows both:

* the **admission handoff** — ``RequestEnrollment`` asks the Enrollment BC to
  create the row through ``EnrollmentIntakePort`` (ACT-22). That happens in
  ``scripts/demo/admission.py``; this module only takes the resulting
  enrollment onward through its own lifecycle;
* the **Enrollment BC's own surface** — ``CreateEnrollmentHandler`` composed
  exactly as ``POST /enrollments`` composes it, for the two cohort students
  ``scripts/demo/people.py`` created. A demo group with a single student
  teaches nothing about attendance.

**Order is the domain's, not the seed's.** ``Enrollment.activate`` refuses
while ``group_id`` is ``None``, so every enrollment here is assigned its
group first and activated second. That is also what makes the group's
occupancy real in the OD-G7 sense — ACTIVE enrollment + ``current_group_id``
— without anything here computing, storing or enforcing an occupancy number.

**Idempotency (§7)** uses the repository probes the BC already ships:
``has_open_for_student_subject`` (the ADR-029 §6.5 open-enrollment invariant)
decides whether a student needs an enrollment at all, and the persisted
``group_id`` / ``status`` decide whether the two lifecycle commands have
anything left to do. A matching open row is reused only when it is the demo's
own — same program — because the invariant is per subject and would otherwise
hand the seed a stranger's enrollment to activate.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.application.enrollment.commands import (
    ActivateEnrollmentCommand,
    AssignGroupEnrollmentCommand,
    CreateEnrollmentCommand,
)
from app.application.enrollment.handlers import (
    ActivateEnrollmentHandler,
    AssignGroupEnrollmentHandler,
    CreateEnrollmentHandler,
    _EnrollmentReferenceValidator,
)
from app.application.identifier.sequence_service import IdentifierSequenceService
from app.domains.enrollment.value_objects.enrollment_status import EnrollmentStatus
from app.domains.shared.identifier import EnrollmentId
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.enrollment.enrollment_repository import (
    SqlAlchemyEnrollmentRepository,
)
from app.infrastructure.persistence.identifier.identifier_sequence_repository import (
    IdentifierSequenceRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.group_repository import GroupRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.subject_repository import SubjectRepository
from scripts.demo.academic import PlacementPath
from scripts.demo.context import DemoContext, SeedFailure, run

# The two states an activated demo enrollment may already be in when the seed
# re-runs. Anything else means a human moved the row, and the seed leaves it
# where they put it rather than dragging it back to the demo narrative.
_PRE_ACTIVE = frozenset(
    {
        EnrollmentStatus.PENDING,
        EnrollmentStatus.WAITING_PLACEMENT,
        EnrollmentStatus.WAITING_PAYMENT,
    }
)


@dataclass(frozen=True)
class EnrollmentSet:
    """The enrollments the learning, attendance and finance steps use."""

    admission_enrollment_id: str
    direct_enrollment_ids: tuple[str, ...]

    @property
    def all_ids(self) -> tuple[str, ...]:
        return (self.admission_enrollment_id, *self.direct_enrollment_ids)


def _repo(ctx: DemoContext) -> SqlAlchemyEnrollmentRepository:
    return SqlAlchemyEnrollmentRepository(ctx.session, tenant_id=ctx.tenant_id)


def _validator(ctx: DemoContext) -> _EnrollmentReferenceValidator:
    """ACADEMIC-01 — the wiring ``app.api.v1.enrollments`` uses, unchanged."""
    session = ctx.session
    return _EnrollmentReferenceValidator(
        StudentRepository(session),
        SubjectRepository(session),
        ProgramRepository(session),
        LevelRepository(session),
        CurriculumRepository(session),
        GroupRepository(session),
    )


def get_enrollment(ctx: DemoContext, enrollment_id: str):
    enrollment = _repo(ctx).get_by_id(EnrollmentId(enrollment_id))
    if enrollment is None:
        raise RuntimeError(f"Enrollment {enrollment_id} not found in demo tenant")
    return enrollment


def create_enrollment(ctx: DemoContext, *, student_id: str, path: PlacementPath) -> str:
    """Create one enrollment through the Enrollment BC's own surface.

    Probed on ``has_open_for_student_subject``: ADR-029 §6.5 allows a student
    only one open enrollment per subject, so an existing open row is returned
    instead of a duplicate — but only after checking it is the demo's own row.
    The invariant is per *subject*, so an open enrollment in another program
    would also block this one; adopting it would mean assigning and activating
    a record the seed did not create. The seed stops instead: closing someone
    else's enrollment to make room is not something §8 authorizes.
    """
    repo = _repo(ctx)
    if repo.has_open_for_student_subject(ctx.tenant_id, student_id, path.subject_id):
        open_rows = [
            e
            for e in repo.list_by_student(student_id)
            if e.subject_id == path.subject_id
            and e.status not in EnrollmentStatus.terminal_statuses()
        ]
        if not open_rows:
            raise RuntimeError(
                f"has_open_for_student_subject says student {student_id} has an "
                f"open enrollment in subject {path.subject_id}, but none was "
                "readable — refusing to create a second one."
            )
        foreign = [e for e in open_rows if e.program_id != path.program_id]
        if foreign:
            raise SeedFailure(
                f"Student {student_id} already has an open enrollment in "
                f"subject {path.subject_id} under program "
                f"{foreign[0].program_id}, not the demo's {path.program_id} "
                f"(enrollment {foreign[0].id}, status {foreign[0].status}). "
                "ADR-029 §6.5 allows only one open enrollment per subject, and "
                "the seed will not take over or close a row it did not create."
            )
        return str(open_rows[0].id)
    # The ratified ENR-YYYY-NNNNNN series, generated inside the same
    # transaction as the insert — the identifier path the route uses.
    enrollment_number = IdentifierSequenceService(
        IdentifierSequenceRepository(ctx.session)
    ).next_enrollment_number(ctx.tenant_id)
    level = LevelRepository(ctx.session).get_by_id(path.level_id)
    if level is None:
        raise RuntimeError(f"Level {path.level_id} vanished before enrollment")
    dto = run(
        CreateEnrollmentHandler(
            repo,
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
            _validator(ctx),
        ),
        CreateEnrollmentCommand(
            student_id=student_id,
            subject_id=path.subject_id,
            program_id=path.program_id,
            level_id=path.level_id,
            # The Enrollment BC's denormalized snapshot, resolved from the
            # level itself: its validator refuses a value that disagrees.
            level_code=level.code or "",
            level_name=level.name or "",
            tenant_id=ctx.tenant_id,
            # No group at creation and no explicit initial status — the group
            # is assigned by its own command below, and the BC's ratified
            # default state stands.
            group_id=None,
            enrollment_number=enrollment_number,
        ),
        f"Enrollment for student {student_id}",
    )
    return dto.id


def assign_group(ctx: DemoContext, enrollment_id: str, group_id: str) -> None:
    """Assign the demo group (ADR-029 §6.2 — status unchanged).

    Skipped when the enrollment already sits in that group: the aggregate
    refuses a no-op reassignment, and a re-run must not append a second
    ``GroupAssignment`` history record for the same group.
    """
    enrollment = get_enrollment(ctx, enrollment_id)
    if enrollment.group_id == group_id:
        return
    run(
        AssignGroupEnrollmentHandler(
            _repo(ctx),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
            _validator(ctx),
        ),
        AssignGroupEnrollmentCommand(
            enrollment_id=EnrollmentId(enrollment_id), group_id=group_id
        ),
        f"Assign enrollment {enrollment_id} to group {group_id}",
    )


def activate(ctx: DemoContext, enrollment_id: str) -> None:
    """Take the enrollment to ACTIVE, and only from a state that may go there.

    Already ACTIVE is a no-op; a terminal or PAUSED row is left untouched
    rather than forced — the seed does not re-open lifecycles.
    """
    enrollment = get_enrollment(ctx, enrollment_id)
    if enrollment.status == EnrollmentStatus.ACTIVE:
        return
    if enrollment.status not in _PRE_ACTIVE:
        return
    run(
        ActivateEnrollmentHandler(
            _repo(ctx), SessionUnitOfWork(ctx.session), InMemoryEventPublisher()
        ),
        ActivateEnrollmentCommand(enrollment_id=EnrollmentId(enrollment_id)),
        f"Activate enrollment {enrollment_id}",
    )


def seed_enrollments(
    ctx: DemoContext,
    path: PlacementPath,
    *,
    admission_enrollment_id: str,
    student_ids: tuple[str, ...],
) -> EnrollmentSet:
    """Group-assign and activate the whole demo cohort.

    ``admission_enrollment_id`` is the row the Enrollment BC created for the
    confirmed admission request; ``student_ids`` are the base seed's students,
    enrolled here through the Enrollment BC's own command.
    """
    direct: list[str] = []
    for student_id in student_ids:
        direct.append(create_enrollment(ctx, student_id=student_id, path=path))
    for enrollment_id in (admission_enrollment_id, *direct):
        # Group first: ``activate`` refuses an enrollment with no group.
        assign_group(ctx, enrollment_id, path.group_id)
        activate(ctx, enrollment_id)
    return EnrollmentSet(
        admission_enrollment_id=admission_enrollment_id,
        direct_enrollment_ids=tuple(direct),
    )
