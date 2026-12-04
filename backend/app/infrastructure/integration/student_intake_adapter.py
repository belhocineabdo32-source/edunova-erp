"""ACT-01 — the student materialization adapter (ADR-033 §4; E-1; OWNER
DECISION 1 and 2).

The sibling of ``enrollment_intake_adapter`` one link earlier in the chain, and
it exists for the same reason: this is the one place in the tree where
Admission's need and the Student BC's write surface are in the same file, and
it belongs to neither. It implements ``StudentIntakePort``, which Admission
declared, by calling ``CreateStudentHandler`` and
``LinkGuardianToStudentHandler``, which the Student BC owns.

**What "the Student BC creates it" is made to mean here.** The adapter composes
the wiring ``POST /students`` composes — ``SqlAlchemyStudentRepository``, the
in-memory publisher and the ratified ``STU-YYYY-NNNNNN`` identifier service —
and ``POST /students/{id}/guardians`` for the link. Nothing is bypassed and
nothing is special-cased, so a student materialized through Admission is
byte-for-byte a student created through the Student BC's own route: same
``ACTIVE`` default, same ``student_code`` series, same ``uq_students_school_id_
student_code`` conflict semantics, same ``StudentCreated`` event, same
``uq_student_guardian_pair`` link rules. **Admission gains no privilege by
asking** — in particular it cannot choose a ``student_code``, a ``status``, or
a gender the operator did not supply.

**The one deliberate difference: who commits.** ACT-22's boundary, unchanged.
The routes hand these handlers a ``SessionUnitOfWork``; the adapter hands them
a ``CallerCommittedUnitOfWork`` over the same request-scoped ``Session``. Both
handlers are untouched and still end with ``commit()`` — on this path that call
flushes, and the commit belongs to the Admission handler that opened the
operation. Two commits would mean a committed Student could outlive a failed
confirmation: a person in ``students`` no admission request points at, the
mirror of the orphan enrollment ADR-033 R-3 forbids and exactly the partial
state ACT-01 test 16 asserts against. One commit makes the Student, the
guardian link, the status transition, the history row and the ``student_id``
linkage land or vanish together.

**Both enum translations live here, and nowhere else.** ``ApplicantGender`` and
``AdmissionGuardianRelationship`` are Admission's vocabulary; ``Gender`` and
``GuardianRelationship`` are the Student BC's. E-1 forbids either context from
importing the other, so the port's arguments are plain ``str`` — the PG label
verbatim, which ADR-037 R-8 makes identical on both sides — and this module is
where the string becomes the receiving context's member. There is no mapping
table because there is nothing to map: one vocabulary, restated per layer.
Unsupported input is refused, never coerced (Product Truth §4 / the ratified
import mapping §4: *"Do NOT silently fabricate a gender value"*).
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.application.admission.ports import StudentIntakePort
from app.application.identifier.sequence_service import IdentifierSequenceService
from app.application.student.commands import (
    CreateStudentCommand,
    LinkGuardianToStudentCommand,
)
from app.application.student.handlers import (
    CreateStudentHandler,
    LinkGuardianToStudentHandler,
)
from app.domains.shared.result import Failure, Result
from app.domains.student.entities.student import Gender
from app.domains.student.value_objects.guardian_relationship import (
    GuardianRelationship,
)
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.identifier.identifier_sequence_repository import (
    IdentifierSequenceRepository,
)
from app.infrastructure.persistence.student.guardian_repository import (
    SqlAlchemyGuardianRepository,
)
from app.infrastructure.persistence.student.student_guardian_repository import (
    SqlAlchemyStudentGuardianRepository,
)
from app.infrastructure.persistence.student.student_repository import (
    SqlAlchemyStudentRepository,
)
from app.infrastructure.persistence.unit_of_work import CallerCommittedUnitOfWork


class StudentBcIntakeAdapter(StudentIntakePort):
    """Materialize the Student through the Student BC's own surface."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def materialize_for_admission(
        self,
        *,
        tenant_id: str,
        first_name: str,
        last_name: str,
        gender: str,
        first_name_ar: str | None = None,
        last_name_ar: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        guardian_name: str | None = None,
        guardian_phone: str | None = None,
    ) -> Result[str, Failure]:
        try:
            domain_gender = Gender(gender)
        except ValueError:
            # An unrecognized label is refused here rather than mapped to a
            # member: the ratified import mapping §4 sends unsupported source
            # values to MANUAL_REVIEW and forbids fabricating one.
            return Result.failure(
                Failure(
                    code="VALIDATION",
                    message=f"Unsupported gender value: {gender}",
                )
            )
        # RATIFIED identifier system: STU-YYYY-NNNNNN, generated inside the
        # create operation exactly as the Student BC's own route does. No
        # ``legacy_source_code`` — an admission request is not a legacy import,
        # and it carries no prior code to preserve.
        student_code = IdentifierSequenceService(
            IdentifierSequenceRepository(self._db)
        ).next_student_code(tenant_id)
        result = CreateStudentHandler(
            SqlAlchemyStudentRepository(self._db, tenant_id=tenant_id),
            # Not ``SessionUnitOfWork``: the caller's transaction is already
            # open and the caller commits it. See the module docstring.
            CallerCommittedUnitOfWork(self._db),
            InMemoryEventPublisher(),
        ).handle(
            CreateStudentCommand(
                tenant_id=tenant_id,
                student_code=student_code,
                first_name=first_name,
                last_name=last_name,
                first_name_ar=first_name_ar,
                last_name_ar=last_name_ar,
                gender=domain_gender,
                email=email,
                phone=phone,
                # The two legacy-parity ``students`` columns the admission
                # request's ``GuardianData`` mirrors (ADR-033 §5.2). Copied,
                # not synchronised: §18.6 keeps them independent of the
                # structured guardian link created below.
                guardian_name=guardian_name,
                guardian_phone=guardian_phone,
                # No ``birth_date``, ``address`` or ``enrollment_date``:
                # intake captures none of the three (ADR-033 §9 — the
                # admission side is identity-only), and the Student BC's own
                # defaults are not Admission's to choose.
            )
        )
        failure = result.error_or_none()
        if failure is not None:
            # Reported as the Student BC produced it: Admission does not
            # reinterpret another context's refusal.
            return Result.failure(failure)
        return Result.success(result.unwrap().id)

    def link_guardian(
        self,
        *,
        tenant_id: str,
        student_id: str,
        guardian_id: str,
        relationship: str,
        created_by: str | None = None,
    ) -> Result[str, Failure]:
        try:
            domain_relationship = GuardianRelationship(relationship)
        except ValueError:
            return Result.failure(
                Failure(
                    code="VALIDATION",
                    message=(
                        f"Unsupported guardian relationship value: "
                        f"{relationship}"
                    ),
                )
            )
        links = SqlAlchemyStudentGuardianRepository(self._db, tenant_id=tenant_id)
        existing = links.find_by_pair(tenant_id, student_id, guardian_id)
        if existing is not None and existing.relationship is domain_relationship:
            # **The idempotency probe.** The Student BC's handler answers 409
            # for an identical re-link — correct for an operator clicking
            # "link" twice, wrong for a retried materialization, which OWNER
            # DECISION 2 requires to leave "exactly one" link and no error.
            # The probe is the pair's own uniqueness rule (§18.5) read rather
            # than violated: no second row, no UPDATE, no event, no version
            # bump. A *different* stored relationship is NOT absorbed here —
            # it goes to the handler, which performs §18.5's authorized
            # in-place correction.
            return Result.success(str(existing.id))
        result = LinkGuardianToStudentHandler(
            links,
            SqlAlchemyGuardianRepository(self._db, tenant_id=tenant_id),
            SqlAlchemyStudentRepository(self._db, tenant_id=tenant_id),
            CallerCommittedUnitOfWork(self._db),
            InMemoryEventPublisher(),
        ).handle(
            LinkGuardianToStudentCommand(
                tenant_id=tenant_id,
                student_id=student_id,
                guardian_id=guardian_id,
                relationship=domain_relationship,
                created_by=created_by,
            )
        )
        failure = result.error_or_none()
        if failure is not None:
            return Result.failure(failure)
        return Result.success(result.unwrap().id)
