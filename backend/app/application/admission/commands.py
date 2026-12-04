from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.command import Command
from app.domains.admission.value_objects.applicant_gender import ApplicantGender
from app.domains.admission.value_objects.guardian_relationship import (
    AdmissionGuardianRelationship,
)


@dataclass(frozen=True)
class CreateAdmissionRequestCommand(Command):
    """Ratified command (ADR-033 §7) — POST /admission-requests.

    Tenant comes from the ambient ICurrentUser (ADR-027). Program/level
    (and optional student) same-tenant existence is enforced by
    ``_AdmissionReferenceValidator`` (ADR-033 §5.4 — parity 404).
    Applicant/guardian fields are capture-only seed data shaped to the
    production ``students`` columns (ADR-033 §5.2) — no Person/Guardian
    entities, no program/level snapshots (R-2/R-4)."""

    tenant_id: str
    first_name: str
    last_name: str
    program_id: str
    level_id: str
    email: str | None = None
    phone: str | None = None
    first_name_ar: str | None = None
    last_name_ar: str | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    # ACT-01 (OWNER DECISION 1) — captured, never derived. Optional on the
    # command for one reason only: a caller that predates ACT-01 keeps working
    # and its request is created without a gender, exactly as before. The
    # operational intake (the Admission form) requires it, and materialization
    # refuses without it — so "optional here" never becomes "defaulted
    # anywhere".
    gender: ApplicantGender | None = None
    # ACT-27 (ADR-037 §18.6): the optional identity-only reference to a
    # guardian the operator selected. Probed for same-tenant existence by
    # ``_AdmissionReferenceValidator`` like every other reference on this
    # command (parity 404). It neither replaces nor fills the two free-text
    # fields above, and they neither produce nor imply it (§18.6).
    guardian_id: str | None = None
    # ACT-01 (OWNER DECISION 2) — the relationship the eventual
    # ``student_guardians`` link will carry, owed exactly when ``guardian_id``
    # is present. Optional on the same terms as ``gender`` above.
    guardian_relationship: AdmissionGuardianRelationship | None = None
    subject_id: str | None = None
    student_id: str | None = None


@dataclass(frozen=True)
class CancelAdmissionRequestCommand(Command):
    """Ratified command (ADR-033 §7) — POST /admission-requests/{id}/cancel.

    -> CANCELLED (terminal). **Widened by ADR-033 §19.4 (Amendment A1)**
    from NEW-only to every non-terminal state; the version guard and the
    ``AdmissionRequestCancelled`` payload are unchanged. ``cancelled_by`` is
    the ambient ICurrentUser identity (empty-safe)."""

    tenant_id: str
    request_id: str
    cancelled_by: str | None = None


@dataclass(frozen=True)
class QueueForFollowUpCommand(Command):
    """ADR-033 §19.4 (Amendment A1) — POST
    /admission-requests/{id}/queue-for-follow-up.

    NEW/CONTACT_SCHEDULED/CONTACTED/DEFERRED -> WAITING. The reception desk
    recording its own work, so it is gated by the existing
    ``admission.create`` (§19.7). A request may stay in WAITING indefinitely
    (BR-107) — nothing expires it."""

    tenant_id: str
    request_id: str
    changed_by: str | None = None
    reason: str | None = None


@dataclass(frozen=True)
class ScheduleContactCommand(Command):
    """ADR-033 §19.4 (Amendment A1) — POST
    /admission-requests/{id}/schedule-contact.

    -> CONTACT_SCHEDULED, **and** it appends the BR-105/109 attempt record
    the command owns (§19.5 — ACT-18). The §19.4 guard is "*a scheduled date
    is required*", so ``next_follow_up_date`` is mandatory; the attempt is
    the source of truth for it (§19.5).

    ``result`` is deliberately absent: the contact has not happened yet.
    Gated by ``admission.create`` — scheduling a call is the receptionist's
    job in the owner's own account of it (§19.7). ``changed_by`` is the
    ambient ICurrentUser identity, written to the attempt's ``attempted_by``
    (empty-safe)."""

    tenant_id: str
    request_id: str
    next_follow_up_date: date
    notes: str | None = None
    changed_by: str | None = None


@dataclass(frozen=True)
class RecordContactCommand(Command):
    """ADR-033 §19.4 (Amendment A1) — POST
    /admission-requests/{id}/record-contact.

    -> CONTACTED, **and** it appends the BR-105/109 attempt record: "*records
    date, user, result, notes, next follow-up*" (§19.4). ``result`` is
    required — BR-105 records the result of every attempt.
    ``next_follow_up_date`` is optional: a contact that concludes the
    follow-up leaves none open.

    Append-only (§19.5): a correction is a new attempt, never a rewrite, so
    no update or delete counterpart to this command exists. BR-109 ("a
    person may be contacted multiple times") is served by the authorized
    ``CONTACTED`` -> ``CONTACT_SCHEDULED`` -> ``CONTACTED`` cycle — §19.4 has
    no same-state edge and the matrix is exhaustive. Gated by
    ``admission.create`` (§19.7)."""

    tenant_id: str
    request_id: str
    result: str
    notes: str | None = None
    next_follow_up_date: date | None = None
    changed_by: str | None = None


@dataclass(frozen=True)
class ConfirmAdmissionRequestCommand(Command):
    """ADR-033 §19.4 (Amendment A1) — POST /admission-requests/{id}/confirm.

    NEW/WAITING/CONTACTED -> CONFIRMED. Writes **no** enrollment row and
    creates **no** group (E-1): CONFIRMED precedes the enrollment request.
    A management act, gated by ``admission.decide`` (§19.7)."""

    tenant_id: str
    request_id: str
    changed_by: str | None = None
    reason: str | None = None


@dataclass(frozen=True)
class DeferAdmissionRequestCommand(Command):
    """ADR-033 §19.4 (Amendment A1) — POST /admission-requests/{id}/defer.

    -> DEFERRED, which is **not** terminal: the record stays in history and
    may be requeued (OD-1 item 4). No auto-expiry and no 90-day rule — PR-7
    has no parameters and stays NOT_DECIDED (§19.8). Gated by
    ``admission.decide`` (§19.7)."""

    tenant_id: str
    request_id: str
    changed_by: str | None = None
    reason: str | None = None


@dataclass(frozen=True)
class DeclineAdmissionRequestCommand(Command):
    """ADR-033 §19.4 (Amendment A1) — POST /admission-requests/{id}/decline.

    -> DECLINED (terminal); the record stays in history. There is no reopen
    edge — a declined applicant who returns is a NEW request (OD-1 item 5).
    Gated by ``admission.decide`` (§19.7)."""

    tenant_id: str
    request_id: str
    changed_by: str | None = None
    reason: str | None = None


@dataclass(frozen=True)
class RecordManagementDecisionCommand(Command):
    """ADR-033 §19.5 (Amendment A1) — POST
    /admission-requests/{id}/management-decisions.

    Appends one ``admission_management_decisions`` row and **executes
    nothing**: §19.5 and §19.9 both rule that recording a decision has no
    effect, so this command creates no group, writes no enrollment, moves no
    status and appends no status history. That gap is deliberate — wiring it
    to automatic group creation would collapse the recommend/decide separation
    (plan ACT-21 field 15).

    ``decision`` is one of the six §19.5 values (open_group / delay / reject /
    merge / open_multiple / split), validated at the schema boundary and again
    by the domain enum. ``rationale`` is optional because §19.5 makes it
    nullable.

    The **demand context is not carried on the command**: ``program_id``,
    ``level_id`` and ``pending_demand_count`` are resolved server-side from the
    request and a COUNT over the pre-decision pool. A client cannot assert its
    own count, so the snapshot on the row is a fact rather than a claim — and
    there is no ``recommendation_id`` to carry, because §19.8 refuses that
    table (plan ACT-21 field 13).

    A management act, gated by ``admission.decide`` — the one new permission
    code §19.7 authorizes, "the same authority applied to a group
    recommendation. One code, five surfaces". ``decided_by`` is the ambient
    ICurrentUser identity (empty-safe)."""

    tenant_id: str
    request_id: str
    decision: str
    rationale: str | None = None
    decided_by: str | None = None


@dataclass(frozen=True)
class RequestEnrollmentCommand(Command):
    """Ratified terminal command (ADR-033 §7/§8) —
    POST /admission-requests/{id}/enroll.

    **Narrowed by ADR-033 §19.4 (Amendment A1)** from NEW -> ENROLLED to
    CONFIRMED -> ENROLLED: the owner's chain places confirmation before the
    enrollment request. §8 is otherwise untouched — the transition fires
    ONLY on confirmed enrollment intake: the handler probes the enrollment
    row (exists + same-tenant + student/program/level match) before the
    transition; the enrollment row is created through the Enrollment BC's OWN
    ratified surface (never by Admission — no duplicated ownership).
    ``student_id`` is empty-safe: the enrollment row's student is the source
    of truth (the request's captured student_id must match when present).

    **ACT-22 restores the documented ordering** (§8; Product Truth §26, §29
    OD-1 item 7) without adding a command: §19.4 freezes the command set, so
    the request step is this same ``RequestEnrollment``, taking one more
    shape rather than a new name.

    * ``enrollment_id`` is now **optional**. Omitted — the ordinary case —
      Admission *requests* the enrollment and the Enrollment BC creates it
      through ``EnrollmentIntakePort``; the handler then verifies the row it
      was handed exactly as it verifies one it was given. Supplied, the
      pre-ACT-22 confirm-an-existing-row intake runs unchanged, so a caller
      that already created the enrollment is not broken (field 12).
    * ``subject_id`` is the one input the request may genuinely lack:
      ``admission_requests.subject_id`` is nullable, and the Enrollment BC
      requires a subject. Supplied only when the request captured none; a
      value that contradicts a captured one is refused rather than
      substituted (Registration UX-01 D1 parity).
    * ``student_id`` keeps its meaning and gains a second use: on the request
      path it names the student the enrollment is for, because Admission
      never materializes one (E-1 — ``students`` is Student BC territory)."""

    tenant_id: str
    request_id: str
    enrollment_id: str | None = None
    student_id: str | None = None
    subject_id: str | None = None
    enrolled_by: str | None = None


@dataclass(frozen=True)
class AddAdmissionNoteCommand(Command):
    """Ratified supporting command (ADR-033 §7) —
    POST /admission-requests/{id}/notes.

    Lifecycle-neutral (no status change); no event in the ratified catalog
    (ADR-033 §10). Content <= 2000."""

    tenant_id: str
    request_id: str
    content: str
    created_by: str | None = None


@dataclass(frozen=True)
class SchedulePlacementTestCommand(Command):
    """ACT-24 — ADR-033 §20.8 (Amendment A2), released command name —
    POST /admission-requests/{id}/placement-tests.

    Records that a placement test is to be taken for one admission request.
    The applicant is reached through the request and never copied (R-4), which
    is why there is no applicant field here and none may be added.

    **Two inputs are resolved server-side and cannot be supplied by a client:**

    * ``program_id`` — read off the request. The test records the Program whose
      flag was evaluated (§20.6), so a client-asserted program could name one
      the applicant never applied to.
    * ``requires_flag_at_scheduling`` — read through a **Program-side query**,
      never a direct table read (§20.5 rule 1, the ACT-25 discipline applied
      here too), and stored as the value actually used (rule 2). A client that
      could assert it would be asserting the state of Program configuration,
      which is not its to state.

    ``scheduled_date`` is optional and has **no default**: a test may be
    recorded as required before a date is agreed, and inventing "today" or
    "in a week" would be scheduling policy no source ratifies.

    Gated by ``admission.create`` (§20.9 — zero new permission codes).
    ``created_by`` is the ambient ICurrentUser identity (empty-safe)."""

    tenant_id: str
    request_id: str
    scheduled_date: date | None = None
    created_by: str | None = None


@dataclass(frozen=True)
class RecordPlacementResultCommand(Command):
    """ACT-24 — ADR-033 §20.8 (Amendment A2), released command name —
    POST /placement-tests/{id}/result.

    Records the outcome of one placement test and completes it. At most one
    result per test (``uq_placement_result_per_test``), so a second call is
    refused — 409 from the test's SCHEDULED guard.

    **``recommended_level_id`` is an input, not an output.** §20.6: the
    recommended level "is chosen by whoever records the result ... and **no
    derivation logic may be written** — not a band table, not a threshold
    constant, not a mapping function, not a default". It is therefore required
    on this command, and the handler computes nothing from ``raw_outcome`` to
    fill it. Level existence and same-tenant ownership are probed the
    established way (404 parity).

    ``raw_outcome`` is optional free text — "**Not a score, not a grade, not a
    band**" (§20.6). Nothing parses it. There is no ``score``, ``band``,
    ``grade``, ``threshold`` or ``mapping`` field on this command, and those
    names are forbidden vocabulary (§20.8).

    **Recording changes no enrollment** (ACT-24 field 12): the handler writes
    two admission tables and stops. E-1 forbids Admission to write enrollment
    persistence at all.

    Gated by ``admission.create`` (§20.9). ``recorded_by`` is the ambient
    ICurrentUser identity (empty-safe)."""

    tenant_id: str
    placement_test_id: str
    recommended_level_id: str
    raw_outcome: str | None = None
    recorded_by: str | None = None


@dataclass(frozen=True)
class OverridePlacementLevelCommand(Command):
    """ACT-24 — ADR-033 §20.8 (Amendment A2), released command name —
    POST /placement-results/{id}/level-overrides.

    OD-2's "management may override" the recommended level, implemented exactly
    as §20.6 requires: **an append beside the recommendation, never a rewrite of
    it.** The command names the result being overridden and the level management
    chose; it carries no field that could reach ``recommended_level_id``, and the
    handler holds no repository able to update the result row.

    ``overridden_to_level_id`` is required — an override that names no level
    overrides nothing. Level existence and same-tenant ownership are probed the
    established way (404 parity).

    ``reason`` is optional free text: §20.6 tables it nullable, so an override is
    valid without one and a mandatory justification would invent a rule the owner
    has not ratified.

    A management act, gated by ``admission.decide`` (§20.9 — already authorized
    by A1 §19.7 and seeded in ACT-21; zero new codes). ``decided_by`` is the
    ambient ICurrentUser identity (empty-safe).

    Nothing executes. The override enrolls nobody, moves no group and mutates no
    enrollment (ACT-24 field 14, E-1). Whether an override may itself be
    overridden is NOT_DECIDED (§20.10 item 5), so no surface presents that as an
    operation."""

    tenant_id: str
    placement_result_id: str
    overridden_to_level_id: str
    reason: str | None = None
    decided_by: str | None = None
    created_by: str | None = None


@dataclass(frozen=True)
class MaterializeAdmissionStudentCommand(Command):
    """ACT-01 — POST /admission-requests/{id}/student.

    **Not a transition, so §19.4's frozen matrix is untouched.** Materializing
    the Student adds no state, no edge and no status label: a CONFIRMED request
    that gains its Student is still CONFIRMED. That is precisely why this is a
    command of its own rather than a new shape of ``RequestEnrollment`` (the
    move ACT-22 made, correctly, because *that* step is a transition) — folding
    it into the terminal command would make the Student a side effect of
    enrolling, and OWNER DECISION 3 needs it reachable *before* enrollment,
    from a request that is already confirmed.

    **Idempotent.** A request that already has a Student returns it unchanged
    and creates nothing — "exactly one Student after successful
    materialization", however many times the operator retries, refreshes or
    double-submits.

    **The two optional inputs are the OWNER DECISION 3 path and nothing
    else.** A request created through the ACT-01 intake already carries its
    gender and, where a guardian is referenced, its relationship; for those,
    both fields are omitted and the captured values are used. A request that
    predates ACT-01 carries neither, and rather than being backfilled by
    inference it stays as it is until an operator supplies the missing value
    *here*, on the way to enrollment. Supplying a value that CONTRADICTS one
    the request already captured is refused, never substituted — the same rule
    ``RequestEnrollment`` applies to ``subject_id``.
    """

    tenant_id: str
    request_id: str
    gender: ApplicantGender | None = None
    guardian_relationship: AdmissionGuardianRelationship | None = None
    created_by: str | None = None