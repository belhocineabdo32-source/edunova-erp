"""ACT-16 §5/§8 — the one ordered demo pipeline.

§5 forbids a parallel database initialization architecture, so this module is
deliberately *not* a second seeder: it holds no command, no repository and no
table name. It orders the per-area steps, hands each one what the previous one
produced, and then asks :mod:`scripts.demo.verify` whether §6 held. Every row
is still written by the certified handler its own module calls.

**Order is the domain's, not a preference.** The academic path exists before an
admission request can name a level; a student exists before an admission
request can be enrolled for one (ADR-033 E-1 — Admission never materializes a
student); a cohort is ACTIVE in a group before a register can be filled; a
payment exists before it can be receipted. Each step therefore consumes the
previous step's ids rather than re-deriving them from codes.

**Resumability.** Every step commits through ``SessionUnitOfWork`` as it goes
and probes the shipped surface's own gate before writing (§7), so an
interrupted run resumes on the next execution instead of replaying into a
conflict. That is also what makes the whole pipeline re-runnable: §7's "a
second execution must not create duplicate demo records" is a property of the
steps, and this module only has to not defeat it — which it does by passing ids
forward rather than creating anything itself.

**The tenant is proved once.** ``resolve_demo_tenant`` runs before the first
write and its result is the only tenant id any step ever sees (§2). The
"before" fingerprint is taken in the same breath, because a snapshot taken
after the first write could not prove anything about it.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.domains.shared.clock import Clock
from app.domains.student.value_objects.guardian_relationship import (
    GuardianRelationship,
)
from scripts.demo.academic import PlacementPath, seed_placement_path
from scripts.demo.admission import AdmissionOutcome, seed_admission_pipeline
from scripts.demo.context import (
    DemoContext,
    resolve_demo_actor,
    resolve_demo_tenant,
)
from scripts.demo.documents import DocumentSet, seed_documents
from scripts.demo.enrollment import EnrollmentSet, seed_enrollments
from scripts.demo.finance import FinanceSet, seed_finance
from scripts.demo.learning import LearningSet, seed_learning
from scripts.demo.people import (
    GUARDIAN_A_NAME,
    GUARDIAN_A_PHONE,
    GUARDIAN_B_NAME,
    GUARDIAN_B_PHONE,
    link_guardian,
    seed_applicant_student,
    seed_cohort_students,
    seed_guardian,
)
from scripts.demo.staff import StaffSet, seed_staff
from scripts.demo.verify import Report, snapshot, verify


@dataclass(frozen=True)
class PeopleSet:
    """The students and guardians the rest of the pipeline refers to."""

    applicant_student_id: str
    cohort_student_ids: tuple[str, ...]
    guardian_ids: tuple[str, ...]
    link_ids: tuple[str, ...]

    @property
    def student_ids(self) -> tuple[str, ...]:
        return (self.applicant_student_id, *self.cohort_student_ids)


@dataclass(frozen=True)
class SeedResult:
    """Everything the pipeline produced, plus the §6 verdict on it."""

    tenant_id: str
    path: PlacementPath
    people: PeopleSet
    admission: AdmissionOutcome
    enrollments: EnrollmentSet
    staff: StaffSet
    learning: LearningSet
    finance: FinanceSet
    documents: DocumentSet
    report: Report

    def render(self) -> str:
        """The demo's shape in one screen, for the operator who ran it."""
        people = self.people
        return "\n".join(
            (
                "ACT-16 demo dataset (demo tenant only):",
                (
                    "  academic  : subject/program/curriculum + 2 levels + "
                    f"1 group {self.path.group_id}"
                ),
                (
                    f"  people    : {len(people.student_ids)} students, "
                    f"{len(people.guardian_ids)} guardians, "
                    f"{len(people.link_ids)} student↔guardian links"
                ),
                (
                    f"  admission : {len(self.admission.request_ids)} requests "
                    "across the reachable lifecycle states, 1 handed off to "
                    "Enrollment"
                ),
                (
                    f"  enrollment: {len(self.enrollments.all_ids)} ACTIVE, all "
                    "group-assigned"
                ),
                "  staff     : 1 teacher, 1 group teacher assignment",
                (
                    f"  learning  : {len(self.learning.lesson_ids)} lessons, "
                    f"{len(self.learning.session_ids)} sessions, "
                    f"{len(self.learning.attendance_ids)} attendance "
                    "records"
                ),
                (
                    f"  finance   : {len(self.finance.contract_ids)} contracts, "
                    f"{len(self.finance.invoice_ids)} invoices, "
                    f"{len(self.finance.payment_ids)} payments, "
                    f"{1 if self.finance.refund_id else 0} refund"
                ),
                (
                    f"  documents : {len(self.documents.template_ids)} templates, "
                    "2 definitions, 1 official document, 1 receipt, 1 certificate"
                ),
                "",
                self.report.render(),
            )
        )



def seed_people(ctx: DemoContext) -> PeopleSet:
    """The applicant, the cohort, two guardian families, and their links.

    Guardian A holds both cohort students, which is §8's "at least one guardian
    with multiple students". Guardian B holds the applicant — the same surname
    and the same phone the applicant record carries, so the demo reads as one
    family rather than as two unrelated rows.

    ``FATHER``/``MOTHER`` are two of the three labels ADR-037 §18.5 releases;
    nothing here ranks them, because nothing in the shipped model does.

    ACT-16 creates its own students rather than borrowing the A1 pair. That is
    not duplication of a creation path — one module, one certified handler — but
    ownership: the A1 students carry whatever history the development database
    has given them, and a demo that adopts an open enrollment it did not create
    cannot be re-run to the same shape.
    """
    applicant_id = seed_applicant_student(ctx)
    cohort_ids = seed_cohort_students(ctx)
    guardian_a = seed_guardian(ctx, GUARDIAN_A_NAME, GUARDIAN_A_PHONE)
    guardian_b = seed_guardian(ctx, GUARDIAN_B_NAME, GUARDIAN_B_PHONE)

    links = [
        link_guardian(ctx, student_id, guardian_a, GuardianRelationship.FATHER)
        for student_id in cohort_ids
    ]
    links.append(
        link_guardian(ctx, applicant_id, guardian_b, GuardianRelationship.MOTHER)
    )
    return PeopleSet(
        applicant_student_id=applicant_id,
        cohort_student_ids=cohort_ids,
        guardian_ids=(guardian_a, guardian_b),
        link_ids=tuple(links),
    )


def inventory(
    path: PlacementPath,
    people: PeopleSet,
    admission: AdmissionOutcome,
    enrollments: EnrollmentSet,
    staff: StaffSet,
    learning: LearningSet,
    finance: FinanceSet,
    documents: DocumentSet,
) -> dict[str, tuple[str, ...]]:
    """Where the seed says it put each id — the input to §6's positive check.

    This is the only place in the package that names a table, and it names one
    per id the steps returned. It is deliberately *not* exhaustive: the steps
    also write rows they never hand back (scope rows, admission status history,
    contact attempts, placement tests and results, management decisions, group
    assignments, template versions and definitions, document snapshots, audit
    events, generation requests, receipt and certificate configs). Those are
    covered by ``verify``'s complement fingerprint, which needs no inventory —
    a row is either in the demo tenant or it moved the complement.
    """
    entries: dict[str, tuple[str, ...]] = {
        "subjects": (path.subject_id,),
        "programs": (path.program_id,),
        "curricula": (path.curriculum_id,),
        "levels": (path.level_id, path.level_2_id),
        "groups": (path.group_id,),
        "students": people.student_ids,
        "guardians": people.guardian_ids,
        "student_guardians": people.link_ids,
        "admission_requests": tuple(admission.request_ids.values()),
        "enrollments": enrollments.all_ids,
        "teachers": (staff.teacher_id,),
        "group_teacher_assignment": (staff.assignment_id,),
        "lessons": learning.lesson_ids,
        "learning_sessions": learning.session_ids,
        "attendance_records": learning.attendance_ids,
        "financial_contracts": finance.contract_ids,
        "invoices": finance.invoice_ids,
        "payments": finance.payment_ids,
        "refunds": (finance.refund_id,),
        "templates": documents.template_ids,
        "report_definitions": (
            documents.report_definition_id,
            documents.form_definition_id,
        ),
        "official_documents": (
            documents.official_document_id,
            documents.receipt_document_id,
        ),
        "completion_policies": (documents.policy_id,),
        "certificates": (documents.certificate_id,),
    }
    # An optional row (a refund the finance surface declined to demo) is absent,
    # not empty: an empty id would be reported as a missing row.
    return {
        table: tuple(i for i in ids if i)
        for table, ids in entries.items()
        if any(ids)
    }


def seed_all(session: Session, *, clock: Clock | None = None) -> SeedResult:
    """Run every authorized area once, in domain order, then verify §6.

    Verification is not a parameter. §6 requires it, so there is no flag that
    turns it off, and :meth:`Report.raise_if_violated` is called here rather
    than returned for a caller to ignore: a tenancy violation stops the run.

    ``clock`` is passed through to the one step whose rows are placed in a date
    window (REPAIR-02). Unset, the shipped ``SystemClock`` decides, which is
    what the CLI entry point wants; a test pins it to assert exact instants.
    """
    tenant_id = resolve_demo_tenant(session)  # §2 — proved before any write
    ctx = DemoContext(
        session=session,
        tenant_id=tenant_id,
        actor_id=resolve_demo_actor(session),
    )
    before = snapshot(session, tenant_id)

    path = seed_placement_path(ctx)
    people = seed_people(ctx)
    admission = seed_admission_pipeline(
        ctx,
        path,
        applicant_student_id=people.applicant_student_id,
        applicant_guardian_id=people.guardian_ids[1],
    )
    enrollments = seed_enrollments(
        ctx,
        path,
        admission_enrollment_id=admission.enrollment_id,
        student_ids=people.cohort_student_ids,
    )
    staff = seed_staff(ctx, path)
    learning = seed_learning(ctx, path, staff, enrollments, clock=clock)
    finance = seed_finance(ctx, enrollments)
    documents = seed_documents(ctx, path, enrollments, finance)

    rows = inventory(
        path, people, admission, enrollments, staff, learning, finance, documents
    )
    report = verify(session, tenant_id, rows, before)
    report.raise_if_violated()
    return SeedResult(
        tenant_id=tenant_id,
        path=path,
        people=people,
        admission=admission,
        enrollments=enrollments,
        staff=staff,
        learning=learning,
        finance=finance,
        documents=documents,
        report=report,
    )

