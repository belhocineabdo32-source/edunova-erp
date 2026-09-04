"""ACT-22 — the enrollment handoff adapter (ADR-033 §8; E-1).

This is the one place in the tree where Admission's need and the Enrollment
BC's write surface are in the same file, and it belongs to neither: it
implements ``EnrollmentIntakePort``, which Admission declared, by calling
``CreateEnrollmentHandler``, which Enrollment owns.

**What "the Enrollment BC creates it" is made to mean here.** The adapter
composes the wiring ``POST /enrollments`` composes —
``SqlAlchemyEnrollmentRepository``, the in-memory publisher, the ACADEMIC-01
reference validator and the ratified ``ENR-YYYY-NNNNNN`` identifier service.
Nothing is bypassed and nothing is special-cased, so an enrollment created
through the admission handoff is byte-for-byte an enrollment created through
the Enrollment BC's own route: same invariants, same conflict semantics, same
identifier series, same events, same initial state. Admission gains no
privilege by asking.

**The one deliberate difference: who commits.** The route hands
``CreateEnrollmentHandler`` a ``SessionUnitOfWork``; the adapter hands it a
``CallerCommittedUnitOfWork`` over the same request-scoped ``Session``. The
handler is unchanged and still ends with ``commit()`` — but on this path that
call flushes and the commit belongs to the Admission handler that opened the
operation. Two commits would mean a committed enrollment could outlive a
failed admission transition, an orphan the mirror of the dead ``ENROLLED``
ADR-033 R-3 forbids; one commit makes the enrollment, the transition, the
status-history row and the ``enrollment_id`` linkage land or vanish together.
The enrollment's *content* is identical either way — only the transaction
boundary differs, and it differs because the composition, not the command,
is what changed.

**What the adapter supplies that Admission cannot.** ``level_code`` and
``level_name`` are the Enrollment BC's denormalized snapshot and its
validator refuses a value that disagrees with the linked level. ADR-033 §13
forbids Admission from carrying either (no ``desired_level_*`` snapshot
fields — the admission side is identity-only, §9). So the adapter resolves
them from the level itself, at handoff time, from the tenant-scoped read the
Enrollment BC would have used anyway. The client never sends them, which
means the snapshot cannot be spoofed through this path either.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.application.admission.ports import EnrollmentIntakePort
from app.application.enrollment.commands import CreateEnrollmentCommand
from app.application.enrollment.handlers import (
    CreateEnrollmentHandler,
    _EnrollmentReferenceValidator,
)
from app.application.identifier.sequence_service import IdentifierSequenceService
from app.domains.shared.result import Failure, Result
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.enrollment.enrollment_repository import (
    SqlAlchemyEnrollmentRepository,
)
from app.infrastructure.persistence.identifier.identifier_sequence_repository import (
    IdentifierSequenceRepository,
)
from app.infrastructure.persistence.unit_of_work import CallerCommittedUnitOfWork
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.group_repository import GroupRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.subject_repository import SubjectRepository


class EnrollmentBcIntakeAdapter(EnrollmentIntakePort):
    """Create the enrollment through the Enrollment BC's own surface."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def create_for_admission(
        self,
        *,
        tenant_id: str,
        student_id: str,
        subject_id: str,
        program_id: str,
        level_id: str,
    ) -> Result[str, Failure]:
        level = LevelRepository(self._db).get_by_id(level_id)
        if level is None or level.school_id != tenant_id:
            # Same shape the Enrollment validator uses for an out-of-tenant
            # reference — a foreign level matches nothing rather than
            # confirming it exists (ID-008A F4).
            return Result.failure(
                Failure(code="VALIDATION", message=f"Level {level_id} not found in tenant")
            )
        # RATIFIED identifier system: ENR-YYYY-NNNNNN, generated inside the
        # create operation exactly as the Enrollment BC's own route does.
        enrollment_number = IdentifierSequenceService(
            IdentifierSequenceRepository(self._db)
        ).next_enrollment_number(tenant_id)
        result = CreateEnrollmentHandler(
            SqlAlchemyEnrollmentRepository(self._db, tenant_id=tenant_id),
            # Not ``SessionUnitOfWork``: the caller's transaction is already
            # open and the caller commits it. See the module docstring.
            CallerCommittedUnitOfWork(self._db),
            InMemoryEventPublisher(),
            self._validator(),
        ).handle(
            CreateEnrollmentCommand(
                student_id=student_id,
                subject_id=subject_id,
                program_id=program_id,
                level_id=level_id,
                level_code=level.code or "",
                level_name=level.name or "",
                tenant_id=tenant_id,
                # No group (E-5 / field 14) and no explicit initial status —
                # the Enrollment BC's ratified default stands.
                group_id=None,
                enrollment_number=enrollment_number,
            )
        )
        failure = result.error_or_none()
        if failure is not None:
            # Reported as the Enrollment BC produced it: Admission does not
            # reinterpret another context's refusal.
            return Result.failure(failure)
        return Result.success(result.unwrap().id)

    def _validator(self) -> _EnrollmentReferenceValidator:
        """ACADEMIC-01 — the same validator wiring as
        ``app.api.v1.enrollments._enrollment_validator``."""
        return _EnrollmentReferenceValidator(
            StudentRepository(self._db),
            SubjectRepository(self._db),
            ProgramRepository(self._db),
            LevelRepository(self._db),
            CurriculumRepository(self._db),
            GroupRepository(self._db),
        )
