from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime

from app.domains.admission.entities.admission_contact_attempt import (
    AdmissionContactAttempt,
)
from app.domains.admission.entities.admission_note import AdmissionNote
from app.domains.admission.entities.admission_request_status_history_entry import (
    AdmissionRequestStatusHistoryEntry,
)
from app.domains.admission.events.admission_contact_recorded import (
    AdmissionContactRecorded,
)
from app.domains.admission.events.admission_contact_scheduled import (
    AdmissionContactScheduled,
)
from app.domains.admission.events.admission_request_cancelled import (
    AdmissionRequestCancelled,
)
from app.domains.admission.events.admission_request_created import (
    AdmissionRequestCreated,
)
from app.domains.admission.events.admission_request_status_changed import (
    AdmissionRequestStatusChanged,
)
from app.domains.admission.events.enrollment_requested import EnrollmentRequested
from app.domains.admission.exceptions import (
    InvalidAdmissionConfigurationError,
    InvalidAdmissionStateError,
)
from app.domains.admission.identifiers import AdmissionRequestId
from app.domains.admission.value_objects.admission_status import AdmissionStatus
from app.domains.admission.value_objects.applicant import Applicant
from app.domains.admission.value_objects.guardian_data import GuardianData
from app.domains.admission.value_objects.guardian_relationship import (
    AdmissionGuardianRelationship,
)
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.domain_event import DomainEvent


@dataclass(kw_only=True)
class AdmissionRequest(AggregateRoot[AdmissionRequestId]):
    """Production-aligned AdmissionRequest aggregate (ADR-033 §5.2) — 1:1
    with the new ``admission_requests`` table.

    Tenant-by-construction (R-1): ``tenant_id`` on every row. Program/Level
    are REFERENCE IDENTITY only (``program_id`` -> ``programs.id``,
    ``level_id`` -> ``levels.id`` — R-2; no snapshots, no duplicated
    vocabulary). Applicant/guardian are embedded VOs shaped to the
    production ``students`` columns (R-4 — no Person/Guardian entities).
    ``student_id`` is empty-safe — captured when the applicant already
    exists as a student or at enrollment confirmation (ADR-033 §8).

    Lifecycle — **ADR-033 §19.3/§19.4 (Amendment A1, 2026-08-24)**, which
    SUPERSEDES the three-state model of §7: nine states, the exhaustive
    §19.4 edge matrix, `ENROLLED`/`DECLINED`/`CANCELLED` terminal,
    `WAITING`/`DEFERRED` non-terminal, and **no reopen edge** — a returning
    declined applicant is a NEW request (OD-1 item 5). Every transition
    appends an `AdmissionRequestStatusHistoryEntry` (§19.5, append-only) and
    publishes `AdmissionRequestStatusChanged`; no transition writes an
    enrollment row or creates a group (E-1, §19.4 `Confirm` guard).

    `ScheduleContact` and `RecordContact` additionally append an
    `AdmissionContactAttempt` (§19.5, BR-105/109 — ACT-18): those two
    commands own the attempt record, so there is no path that reaches
    `CONTACT_SCHEDULED` or `CONTACTED` without recording one. They are also
    the only two commands that write `next_follow_up_date` (§19.5 — ACT-19):
    the column is a stored projection of the attempt they just appended, so
    the projection cannot drift from the history that owns it.
    """

    tenant_id: str
    applicant: Applicant
    program_id: str
    level_id: str
    # Registration UX-01 D1 (RATIFIED 2026-08-19) — the Subject selected
    # during the registration journey; reference identity to `subjects.id`
    # (no snapshot, no token copy). Optional so historical/legacy requests
    # remain valid; when present it must match the eventual enrollment's
    # subject (enforced at admission confirmation).
    subject_id: str | None = None
    status: AdmissionStatus = AdmissionStatus.NEW
    guardian: GuardianData | None = None
    # ACT-27 (ADR-037 §18.6): the nullable identity-only reference to a
    # real guardian owned by the Students BC. A stored id — "a reference,
    # not ownership and not a copy" — so ADR-033 R-4 stands verbatim: there
    # is still no Guardian entity here and nothing navigates into guardian
    # data as a domain object. The ``guardian`` VO above keeps capturing
    # what the applicant said at the desk, and the two never synchronise in
    # either direction (§18.6): referencing a guardian does not rewrite the
    # seed fields, and typing a seed name does not produce a reference.
    guardian_id: str | None = None
    # ACT-01 (OWNER DECISION 2): the relationship the eventual
    # ``student_guardians`` link will carry. It sits HERE, beside
    # ``guardian_id``, because ADR-037 §18.5 makes ``relationship`` an
    # attribute of the (student, guardian) PAIR — so it belongs to the
    # structured reference above, not to the free-text ``GuardianData`` VO,
    # which mirrors two ``students`` columns and takes part in no link. §18.6's
    # "the two never synchronise in either direction" is therefore untouched.
    #
    # Optional, and it gates only the structured link: no ``guardian_id`` means
    # no relationship is owed, and a ``guardian_id`` without one materializes
    # the Student and reports the missing input rather than defaulting to
    # OTHER — the three labels are a vocabulary, not a ranking (§18.10).
    guardian_relationship: AdmissionGuardianRelationship | None = None
    student_id: str | None = None
    # ACT-05 (E-4): the enrollment this request produced. Set ONLY by the
    # par.8 confirmation intake - Admission never writes enrollment
    # persistence (E-1); this is a reference, not ownership.
    enrollment_id: str | None = None
    # ACT-19 (ADR-033 §19.5): the CURRENT OPEN follow-up date — a stored
    # projection of the latest contact attempt, never a second source of
    # truth. §19.5 rules that "the contact attempt is the source of truth;
    # ``admission_requests.next_follow_up_date`` is a stored projection of
    # the latest open attempt … written only by ``ScheduleContact`` and
    # ``RecordContact``, and **never** the place a correction is made — a
    # changed follow-up date is a new attempt, because the history is
    # append-only". Only those two commands assign it; ``_transition`` does
    # not, so no other command may clear or set it.
    next_follow_up_date: date | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    # ADR-033 §19.5 — transitions accumulated in this unit of work, drained
    # by the handler with ``pull_status_history()`` and appended to
    # ``admission_request_status_history``. NOT a persisted column on
    # ``admission_requests``; mirrors the ``pull_events()`` contract.
    _pending_status_history: list[AdmissionRequestStatusHistoryEntry] = field(
        default_factory=list, repr=False
    )

    @staticmethod
    def create(
        *,
        tenant_id: str,
        applicant: Applicant,
        program_id: str,
        level_id: str,
        subject_id: str | None = None,
        guardian: GuardianData | None = None,
        guardian_id: str | None = None,
        guardian_relationship: AdmissionGuardianRelationship | None = None,
        student_id: str | None = None,
        request_id: AdmissionRequestId | None = None,
    ) -> "AdmissionRequest":
        """Create a NEW admission request (CreateAdmissionRequest).

        Program/level/subject/student same-tenant existence probes happen at
        the application layer (``_AdmissionReferenceValidator``, ADR-033
        §5.4 — parity 404). The status is NEW by construction; no
        transitions happen here.

        ``guardian_id`` (ACT-27, ADR-037 §18.6) is probed the same way and
        is optional in the same sense: a request may name a guardian, type
        the free-text pair, do both, or do neither.

        ``guardian_relationship`` (ACT-01, OWNER DECISION 2) is the one
        guardian input that is **not** independent: it describes the (student,
        guardian) pair (ADR-037 §18.5), so without ``guardian_id`` there is no
        pair for it to describe and it is refused rather than stored. The
        converse is allowed — a request may reference a guardian and have the
        relationship supplied later — because that is precisely the gap OWNER
        DECISION 3 has the operator fill, and it is reported by
        ``missing_intake_data`` in the meantime."""
        if guardian_relationship is not None and guardian_id is None:
            raise InvalidAdmissionConfigurationError(
                "A guardian relationship requires a guardian: none was "
                "referenced"
            )
        now = datetime.now(UTC)
        request = AdmissionRequest(
            id=request_id or AdmissionRequestId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            applicant=applicant,
            program_id=program_id,
            level_id=level_id,
            subject_id=subject_id,
            guardian=guardian,
            guardian_id=guardian_id,
            guardian_relationship=guardian_relationship,
            student_id=student_id,
            created_at=now,
            updated_at=now,
        )
        request.record_event(
            AdmissionRequestCreated(
                aggregate_id=str(request.id),
                aggregate_type="AdmissionRequest",
                admission_id=str(request.id),
                tenant_id=tenant_id,
                program_id=program_id,
                level_id=level_id,
                first_name=applicant.first_name,
                last_name=applicant.last_name,
                first_name_ar=applicant.first_name_ar,
                last_name_ar=applicant.last_name_ar,
                email=applicant.email,
                phone=applicant.phone,
                guardian_name=guardian.guardian_name if guardian else None,
                guardian_phone=guardian.guardian_phone if guardian else None,
                student_id=student_id,
            )
        )
        return request

    # ---- ADR-033 §19.4 transition commands -------------------------------

    def queue_for_follow_up(
        self,
        *,
        changed_by: str | None = None,
        reason: str | None = None,
    ) -> None:
        """``QueueForFollowUp`` — NEW/CONTACT_SCHEDULED/CONTACTED/DEFERRED ->
        WAITING (§19.4). A request may stay in WAITING indefinitely
        (BR-107); nothing expires it (no auto-defer — §19.8)."""
        self._transition(
            target=AdmissionStatus.WAITING,
            changed_by=changed_by,
            reason=reason,
        )

    def schedule_contact(
        self,
        *,
        next_follow_up_date: date,
        notes: str | None = None,
        changed_by: str | None = None,
        reason: str | None = None,
    ) -> AdmissionContactAttempt:
        """``ScheduleContact`` -> CONTACT_SCHEDULED (§19.4), **and** the
        BR-105/109 attempt record the command owns (§19.5 — ACT-18).

        The §19.4 guard is "*a scheduled date is required*", so
        ``next_follow_up_date`` is mandatory; §19.5 makes the attempt the
        source of truth for it. There is exactly ONE way to reach
        ``CONTACT_SCHEDULED``, and it appends an attempt — a path that
        changed the state without recording the attempt would break BR-105
        ("every contact attempt is recorded").

        The attempt is built BEFORE the transition so that a rejected
        payload never leaves a half-applied transition behind; ``result``
        stays NULL because the contact has not happened yet.

        The projection column is assigned from the attempt (ACT-19, §19.5) —
        from the attempt, not from the argument, so that the stored value is
        by construction the value the history records — and only AFTER the
        §19.4 guard has accepted the edge, so a refused transition still
        changes nothing at all."""
        attempt = AdmissionContactAttempt.schedule(
            tenant_id=self.tenant_id,
            admission_request_id=str(self.id),
            next_follow_up_date=next_follow_up_date,
            notes=notes,
            attempted_by=changed_by,
        )
        self._transition(
            target=AdmissionStatus.CONTACT_SCHEDULED,
            changed_by=changed_by,
            reason=reason,
            event_factory=lambda: AdmissionContactScheduled(
                aggregate_id=str(self.id),
                aggregate_type="AdmissionRequest",
                admission_id=str(self.id),
                tenant_id=self.tenant_id,
                contact_attempt_id=str(attempt.id),
                attempted_at=attempt.attempted_at,
                attempted_by=attempt.attempted_by,
                next_follow_up_date=next_follow_up_date,
            ),
        )
        self.next_follow_up_date = attempt.next_follow_up_date
        return attempt

    def record_contact(
        self,
        *,
        result: str,
        notes: str | None = None,
        next_follow_up_date: date | None = None,
        changed_by: str | None = None,
        reason: str | None = None,
    ) -> AdmissionContactAttempt:
        """``RecordContact`` -> CONTACTED (§19.4), **and** the BR-105/109
        attempt record the command owns (§19.5 — ACT-18): "*records date,
        user, result, notes, next follow-up*".

        ``result`` is required — BR-105 records the result of every attempt.
        ``next_follow_up_date`` is optional: a contact that concludes the
        follow-up leaves none open.

        The projection column (ACT-19, §19.5) is assigned from the appended
        attempt, which means a concluding contact **clears** it: "the current
        open follow-up date" is exactly what the latest attempt left open, so
        a request that needs no further call drops out of the follow-up queue
        rather than lingering on yesterday's date.

        **BR-109 ("a person may be contacted multiple times") is served by
        the authorized cycle, not by a new edge.** §19.4 has no
        ``CONTACTED`` -> ``CONTACTED`` edge and the matrix is exhaustive, so
        a second call is recorded by scheduling the next contact first
        (``CONTACTED`` -> ``CONTACT_SCHEDULED`` -> ``CONTACTED``, both edges
        legal) or by requeueing (``CONTACTED`` -> ``WAITING`` -> ...). Each
        pass appends its own attempt row, which is what BR-109 asks for.
        Widening the matrix to allow a same-state repeat would be an
        amendment, not an implementation decision (§19.4)."""
        attempt = AdmissionContactAttempt.record(
            tenant_id=self.tenant_id,
            admission_request_id=str(self.id),
            result=result,
            notes=notes,
            next_follow_up_date=next_follow_up_date,
            attempted_by=changed_by,
        )
        self._transition(
            target=AdmissionStatus.CONTACTED,
            changed_by=changed_by,
            reason=reason,
            event_factory=lambda: AdmissionContactRecorded(
                aggregate_id=str(self.id),
                aggregate_type="AdmissionRequest",
                admission_id=str(self.id),
                tenant_id=self.tenant_id,
                contact_attempt_id=str(attempt.id),
                attempted_at=attempt.attempted_at,
                attempted_by=attempt.attempted_by,
                result=result,
                next_follow_up_date=next_follow_up_date,
            ),
        )
        self.next_follow_up_date = attempt.next_follow_up_date
        return attempt

    def confirm(
        self,
        *,
        changed_by: str | None = None,
        reason: str | None = None,
    ) -> None:
        """``Confirm`` — NEW/WAITING/CONTACTED -> CONFIRMED (§19.4).

        Management has accepted. This writes **no** enrollment row and
        creates **no** group: CONFIRMED precedes the enrollment request, and
        ENROLLED still fires only when the ADR-033 §8 intake confirms an
        enrollment row exists."""
        self._transition(
            target=AdmissionStatus.CONFIRMED,
            changed_by=changed_by,
            reason=reason,
        )

    def defer(
        self,
        *,
        changed_by: str | None = None,
        reason: str | None = None,
    ) -> None:
        """``Defer`` -> DEFERRED (§19.4). NON-terminal — the record stays in
        history and may be requeued (OD-1 item 4). No auto-expiry and no
        90-day rule: PR-7 has no parameters and stays NOT_DECIDED
        (§19.8)."""
        self._transition(
            target=AdmissionStatus.DEFERRED,
            changed_by=changed_by,
            reason=reason,
        )

    def decline(
        self,
        *,
        changed_by: str | None = None,
        reason: str | None = None,
    ) -> None:
        """``Decline`` -> DECLINED (§19.4). TERMINAL, and the record stays in
        history — a declined applicant who returns is a NEW request, which
        preserves the earlier record instead of overwriting it (OD-1 item
        5). There is no reopen edge."""
        self._transition(
            target=AdmissionStatus.DECLINED,
            changed_by=changed_by,
            reason=reason,
        )

    def cancel(self, cancelled_by: str | None = None) -> None:
        """``CancelAdmissionRequest`` -> CANCELLED (TERMINAL).

        **Widened by ADR-033 §19.4** from NEW-only to every non-terminal
        state; the version guard and the ratified
        ``AdmissionRequestCancelled`` payload are unchanged (§19.2 — the §7
        commands keep their guards, only the accepted source states
        widen)."""
        self._transition(
            target=AdmissionStatus.CANCELLED,
            changed_by=cancelled_by,
            event_factory=lambda: AdmissionRequestCancelled(
                aggregate_id=str(self.id),
                aggregate_type="AdmissionRequest",
                admission_id=str(self.id),
                tenant_id=self.tenant_id,
                cancelled_by=cancelled_by,
            ),
        )

    def request_enrollment(
        self,
        *,
        student_id: str,
        enrollment_id: str,
        enrolled_by: str | None = None,
    ) -> None:
        """CONFIRMED -> ENROLLED (TERMINAL — ADR-033 §19.4/§8).

        **Narrowed by ADR-033 §19.4** from NEW -> ENROLLED: the owner's
        chain places confirmation before the enrollment request, so the only
        legal source state is CONFIRMED. §8 is otherwise untouched —
        Admission still writes no enrollment row (E-1) and ENROLLED still
        fires only after the confirmation probes pass: the handler probes
        the enrollment row (exists + same-tenant + student/program/level
        match) BEFORE invoking this transition, so there is no dead ENROLLED
        (R-3). ``student_id`` is the produced link captured at confirmation
        (§8 — set from the enrollment row); the Enrollment BC owns the row.
        """
        self.student_id = student_id
        self.enrollment_id = enrollment_id
        self._transition(
            target=AdmissionStatus.ENROLLED,
            changed_by=enrolled_by,
            event_factory=lambda: EnrollmentRequested(
                aggregate_id=str(self.id),
                aggregate_type="AdmissionRequest",
                admission_id=str(self.id),
                tenant_id=self.tenant_id,
                program_id=self.program_id,
                level_id=self.level_id,
                student_id=student_id,
                enrollment_id=enrollment_id,
                first_name=self.applicant.first_name,
                last_name=self.applicant.last_name,
                email=self.applicant.email,
                phone=self.applicant.phone,
                guardian_name=(
                    self.guardian.guardian_name if self.guardian else None
                ),
                guardian_phone=(
                    self.guardian.guardian_phone if self.guardian else None
                ),
            ),
        )

    def record_materialized_student(self, student_id: str) -> None:
        """ACT-01 — capture the Student this request materialized.

        **Not a transition.** ``student_id`` is a reference, and §19.4's matrix
        is exhaustive: materialization adds no state, no edge and no label, so
        this method touches ``status`` not at all and appends no history row. A
        CONFIRMED request that gains its Student is still CONFIRMED, and
        ``CONFIRMED -> ENROLLED`` remains the only enrollment-adjacent edge.

        **Idempotent by refusal, not by overwrite.** Assigning a second, other
        Student to a request that already has one is the duplicate ACT-01
        exists to prevent, so it raises rather than silently re-pointing the
        reference; assigning the SAME id again is a no-op, which is what makes
        a retried materialization safe. The caller checks first — this guard is
        the backstop that makes "exactly one Student after successful
        materialization" hold even if a caller forgets to.

        E-1 is intact: the ``students`` row is written by the Student BC's own
        application surface, reached through ``StudentIntakePort``. What
        Admission writes here is its own column.
        """
        if not student_id or not student_id.strip():
            raise InvalidAdmissionConfigurationError("student_id is required")
        if self.student_id is not None and self.student_id != student_id:
            raise InvalidAdmissionStateError(
                f"This admission request is already associated with student "
                f"{self.student_id}"
            )
        if self.student_id == student_id:
            return
        self.student_id = student_id
        self._increment_version()
        self.updated_at = datetime.now(UTC)

    def supply_intake_data(
        self,
        *,
        gender: ApplicantGender | None = None,
        guardian_relationship: AdmissionGuardianRelationship | None = None,
    ) -> None:
        """ACT-01 (OWNER DECISION 3) — the operator fills in what intake never
        captured, before a Student can be materialized.

        **This is not a backfill and it is deliberately not shaped like one.**
        A backfill is a bulk act that decides values for records nobody looked
        at; this takes one record, one operator and values that operator
        supplied. Nothing is inferred from a name, a title, a sibling, a
        guardian or a prior request; nothing is defaulted; and no request is
        touched unless somebody asks for this one by id. That is the whole
        distinction OWNER DECISION 3 draws — *"operator supplies missing
        data"*, never *"the system decides"*.

        **Also not a transition** (§19.4's matrix is exhaustive and unchanged),
        and not a correction facility either: a value that CONTRADICTS one the
        request already captured is refused, never substituted — Registration
        UX-01 D1's "no silent substitution" rule, applied here for the same
        reason ``RequestEnrollment`` applies it to ``subject_id``. Supplying a
        value identical to the stored one is a no-op, so a retried
        materialization that re-sends what it sent before writes nothing. This
        is also what makes the method safe *after* materialization: once a
        Student exists the gender is stored, so any later value either matches
        or is refused, and the ``students`` row can never drift from the
        Admission record it came from.

        A relationship without a guardian is a configuration error, not a
        missing value: ADR-037 §18.5 makes ``relationship`` an attribute of the
        (student, guardian) pair, and there is no pair to describe when the
        request references no guardian.

        **All-or-nothing.** Every check runs before any assignment, so a call
        that supplies two values and is refused for the second leaves the first
        unwritten too. The transaction would have rolled the row back anyway;
        this makes the in-memory aggregate agree with the row, which matters
        because a refusal is answered over a live session the caller may keep
        reading from.
        """
        set_gender = gender is not None and self.applicant.gender != gender
        if set_gender and self.applicant.gender is not None:
            raise InvalidAdmissionStateError(
                f"This admission request already captured the gender "
                f"{self.applicant.gender.value}"
            )
        set_relationship = (
            guardian_relationship is not None
            and self.guardian_relationship != guardian_relationship
        )
        if set_relationship:
            if self.guardian_id is None:
                raise InvalidAdmissionConfigurationError(
                    "A guardian relationship requires a guardian: this "
                    "admission request references none"
                )
            if self.guardian_relationship is not None:
                raise InvalidAdmissionStateError(
                    f"This admission request already captured the guardian "
                    f"relationship {self.guardian_relationship.value}"
                )
        if not (set_gender or set_relationship):
            return
        if set_gender:
            self.applicant = replace(self.applicant, gender=gender)
        if set_relationship:
            self.guardian_relationship = guardian_relationship
        self._increment_version()
        self.updated_at = datetime.now(UTC)

    def add_note(
        self,
        content: str,
        created_at: datetime | None = None,
        created_by: str | None = None,
    ) -> AdmissionNote:
        """Attach a lifecycle-neutral note (ADR-033 §7 AddAdmissionNote —
        no status change, no event in the ratified catalog)."""
        return AdmissionNote.create(
            tenant_id=self.tenant_id,
            admission_request_id=str(self.id),
            content=content,
            created_at=created_at,
            created_by=created_by,
        )

    def pull_status_history(self) -> list[AdmissionRequestStatusHistoryEntry]:
        """Drain the transitions recorded in this unit of work so the handler
        can append them to ``admission_request_status_history`` (§19.5).

        Mirrors ``pull_events()``: the aggregate builds the records, the
        repository writes them, and the write is an INSERT only — there is
        no update or delete path at any layer."""
        entries = list(self._pending_status_history)
        self._pending_status_history.clear()
        return entries

    def _transition(
        self,
        target: AdmissionStatus,
        event_factory: Callable[[], DomainEvent] | None = None,
        *,
        changed_by: str | None = None,
        reason: str | None = None,
    ) -> None:
        """The single lifecycle guard (ADR-033 §19.4).

        The §19.4 matrix is exhaustive: an absent edge — including every
        edge out of a terminal state — raises ``InvalidAdmissionStateError``,
        which the application layer maps to CONFLICT -> **409** (§5.4
        invariant 4, restated by §19.4).

        Every accepted transition, without exception, appends one
        ``AdmissionRequestStatusHistoryEntry`` and publishes
        ``AdmissionRequestStatusChanged`` — that is how "every transition
        records actor and timestamp" is guaranteed structurally rather than
        per command. Commands that also have a ratified v1 event of their own
        (``cancel``, ``request_enrollment``) pass it as ``event_factory``;
        §19.4 extends the catalog, it does not replace those payloads."""
        if not self.status.can_transition_to(target):
            raise InvalidAdmissionStateError(
                f"Cannot transition from {self.status.value} to {target.value}"
            )
        from_status = self.status
        changed_at = datetime.now(UTC)
        self.status = target
        self._increment_version()
        self.updated_at = changed_at
        self._pending_status_history.append(
            AdmissionRequestStatusHistoryEntry.record(
                tenant_id=self.tenant_id,
                admission_request_id=str(self.id),
                from_status=from_status,
                to_status=target,
                changed_at=changed_at,
                changed_by=changed_by,
                reason=reason,
            )
        )
        self.record_event(
            AdmissionRequestStatusChanged(
                aggregate_id=str(self.id),
                aggregate_type="AdmissionRequest",
                admission_id=str(self.id),
                tenant_id=self.tenant_id,
                from_status=from_status.value,
                to_status=target.value,
                changed_at=changed_at,
                changed_by=changed_by,
                reason=reason,
            )
        )
        if event_factory is not None:
            self.record_event(event_factory())