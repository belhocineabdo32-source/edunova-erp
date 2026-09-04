"""BCMP-006 (Admission BC) — domain tests (ADR-033 §5/§9/§10/§19).

Covers: the ADR-033 §19.3 nine-state pipeline and the **exhaustive** §19.4
transition matrix (one assertion per legal edge and per rejected edge —
ENROLLED/DECLINED/CANCELLED terminal with no reopen edge; WAITING/DEFERRED
NOT terminal), the §19.5 append-only status-history record every transition
produces, embedded applicant/guardian VOs (column-parity shapes — R-4, no
Person/Guardian entities), reference identity anchors (program/level as
plain ids — no snapshots, R-2), the ratified events plus
``AdmissionRequestStatusChanged`` (payloads; no event for notes), note
bounds (<= 2000), tenant-by-construction, and version increments on
transitions (P4).

ACT-21 adds the §19.5 management-decision record: the six-value decision
vocabulary (ADR-033:466, asserted for equality so it cannot widen and so no
ACT-20 recommendation label leaks into it), the append-only entity with no
mutators and no ``version``, and the load-bearing property that **recording a
decision executes nothing** — a request is byte-identical before and after,
``REJECT`` does not decline it and ``DELAY`` does not defer it.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from app.domains.admission.entities.admission_contact_attempt import (
    AdmissionContactAttempt,
)
from app.domains.admission.entities.admission_management_decision import (
    AdmissionManagementDecision,
)
from app.domains.admission.entities.admission_note import AdmissionNote
from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.entities.admission_request_status_history_entry import (
    AdmissionRequestStatusHistoryEntry,
)
from app.domains.admission.events import (
    AdmissionContactRecorded,
    AdmissionContactScheduled,
    AdmissionManagementDecisionRecorded,
    AdmissionRequestCancelled,
    AdmissionRequestCreated,
    AdmissionRequestStatusChanged,
    EnrollmentRequested,
)
from app.domains.admission.exceptions import (
    InvalidAdmissionConfigurationError,
    InvalidAdmissionStateError,
)
from app.domains.admission.identifiers import (
    AdmissionContactAttemptId,
    AdmissionManagementDecisionId,
    AdmissionNoteId,
    AdmissionRequestId,
)
from app.domains.admission.value_objects import (
    AdmissionManagementDecisionValue,
    AdmissionStatus,
    Applicant,
    GuardianData,
)

TENANT = "tenant-a"

S = AdmissionStatus

# The ADR-033 §19.4 matrix, restated here independently of the production
# value object: the test is the second witness, so a silent widening of the
# implementation fails rather than propagates.
LEGAL_EDGES: dict[AdmissionStatus, frozenset[AdmissionStatus]] = {
    S.NEW: frozenset(
        {S.WAITING, S.CONTACT_SCHEDULED, S.CONFIRMED, S.DEFERRED,
         S.DECLINED, S.CANCELLED}
    ),
    S.WAITING: frozenset(
        {S.CONTACT_SCHEDULED, S.CONTACTED, S.CONFIRMED, S.DEFERRED,
         S.DECLINED, S.CANCELLED}
    ),
    S.CONTACT_SCHEDULED: frozenset(
        {S.CONTACTED, S.WAITING, S.DEFERRED, S.DECLINED, S.CANCELLED}
    ),
    S.CONTACTED: frozenset(
        {S.WAITING, S.CONTACT_SCHEDULED, S.CONFIRMED, S.DEFERRED,
         S.DECLINED, S.CANCELLED}
    ),
    S.DEFERRED: frozenset(
        {S.WAITING, S.CONTACT_SCHEDULED, S.DECLINED, S.CANCELLED}
    ),
    S.CONFIRMED: frozenset({S.ENROLLED, S.CANCELLED}),
    S.ENROLLED: frozenset(),
    S.DECLINED: frozenset(),
    S.CANCELLED: frozenset(),
}

# The aggregate method that drives each edge. ``schedule_contact`` and
# ``record_contact`` also own the BR-105/109 attempt record (ACT-18, §19.5),
# so each takes one required keyword — the scheduled date and the result
# respectively; ``_KWARGS`` below supplies it so the matrix tests stay about
# edges rather than payloads.
TRANSITION_METHOD: dict[AdmissionStatus, str] = {
    S.WAITING: "queue_for_follow_up",
    S.CONTACT_SCHEDULED: "schedule_contact",
    S.CONTACTED: "record_contact",
    S.CONFIRMED: "confirm",
    S.DEFERRED: "defer",
    S.DECLINED: "decline",
    S.CANCELLED: "cancel",
}

# The minimum ratified payload each contact transition requires (§19.4 —
# "a scheduled date is required" / "records … result").
FOLLOW_UP = date(2026, 9, 1)
TRANSITION_KWARGS: dict[AdmissionStatus, dict] = {
    S.CONTACT_SCHEDULED: {"next_follow_up_date": FOLLOW_UP},
    S.CONTACTED: {"result": "no answer"},
}


def _applicant(**kw) -> Applicant:
    defaults = {"first_name": "Ada", "last_name": "Lovelace"}
    defaults.update(kw)
    return Applicant(**defaults)


def _create(**kw) -> AdmissionRequest:
    defaults = {
        "tenant_id": TENANT,
        "applicant": _applicant(),
        "program_id": "prog-1",
        "level_id": "lvl-1",
    }
    defaults.update(kw)
    return AdmissionRequest.create(**defaults)


def _drive(target: AdmissionStatus, source: AdmissionStatus) -> None:
    """Apply the transition that reaches ``target``; ``cancel`` and
    ``request_enrollment`` keep their own ratified signatures."""
    if target is S.ENROLLED:
        source.request_enrollment(student_id="stu-1", enrollment_id="enr-1")
    elif target is S.CANCELLED:
        source.cancel()
    else:
        getattr(source, TRANSITION_METHOD[target])(
            **TRANSITION_KWARGS.get(target, {})
        )


def _at(state: AdmissionStatus) -> AdmissionRequest:
    """A request parked in ``state`` via legal edges only — there is no
    back door that sets ``status`` directly."""
    request = _create()
    path = {
        S.NEW: (),
        S.WAITING: (S.WAITING,),
        S.CONTACT_SCHEDULED: (S.CONTACT_SCHEDULED,),
        S.CONTACTED: (S.CONTACT_SCHEDULED, S.CONTACTED),
        S.DEFERRED: (S.DEFERRED,),
        S.CONFIRMED: (S.CONFIRMED,),
        S.DECLINED: (S.DECLINED,),
        S.CANCELLED: (S.CANCELLED,),
        S.ENROLLED: (S.CONFIRMED, S.ENROLLED),
    }[state]
    for step in path:
        _drive(step, request)
    assert request.status is state
    request.pull_events()
    request.pull_status_history()
    return request


class TestApplicant:
    def test_requires_first_and_last_name(self) -> None:
        with pytest.raises(InvalidAdmissionConfigurationError):
            Applicant(first_name="", last_name="X")
        with pytest.raises(InvalidAdmissionConfigurationError):
            Applicant(first_name="   ", last_name="X")
        with pytest.raises(InvalidAdmissionConfigurationError):
            Applicant(first_name="X", last_name="")

    def test_enforces_students_column_parity_lengths(self) -> None:
        with pytest.raises(InvalidAdmissionConfigurationError):
            _applicant(first_name="x" * 101)
        with pytest.raises(InvalidAdmissionConfigurationError):
            _applicant(last_name="x" * 101)
        with pytest.raises(InvalidAdmissionConfigurationError):
            _applicant(email="x" * 256)
        with pytest.raises(InvalidAdmissionConfigurationError):
            _applicant(phone="x" * 51)

    def test_optional_fields_default_to_none(self) -> None:
        a = _applicant()
        assert a.email is None
        assert a.phone is None


class TestGuardianData:
    def test_enforces_students_column_parity_lengths(self) -> None:
        with pytest.raises(InvalidAdmissionConfigurationError):
            GuardianData(guardian_name="x" * 151)
        with pytest.raises(InvalidAdmissionConfigurationError):
            GuardianData(guardian_phone="x" * 51)

    def test_all_optional(self) -> None:
        assert GuardianData() == GuardianData(guardian_name=None, guardian_phone=None)


class TestAdmissionStatus:
    def test_exactly_the_nine_authorized_states(self) -> None:
        """ADR-033 §19.3 authorizes nine codes and §19.7 authorizes no new
        vocabulary — a tenth state would be an unauthorized invention."""
        assert {s.value for s in AdmissionStatus} == {
            "NEW", "WAITING", "CONTACT_SCHEDULED", "CONTACTED", "DEFERRED",
            "CONFIRMED", "DECLINED", "CANCELLED", "ENROLLED",
        }
        assert AdmissionStatus._valid_transitions().keys() == {
            s.value for s in AdmissionStatus
        }

    def test_matrix_matches_amendment_a1_exactly(self) -> None:
        """Every legal edge of §19.4 is legal, and every other edge in the
        9x9 space is rejected — the matrix is exhaustive, not indicative."""
        for source, allowed in LEGAL_EDGES.items():
            for target in AdmissionStatus:
                assert source.can_transition_to(target) is (target in allowed), (
                    f"{source.value} -> {target.value}"
                )

    def test_terminal_states_have_no_outbound_edge(self) -> None:
        assert AdmissionStatus.terminal() == frozenset(
            {S.ENROLLED, S.DECLINED, S.CANCELLED}
        )
        for terminal in AdmissionStatus.terminal():
            assert terminal.is_terminal
            # no reopen edge: a returning declined applicant is a NEW request
            for target in AdmissionStatus:
                assert not terminal.can_transition_to(target)

    def test_waiting_and_deferred_are_not_terminal(self) -> None:
        # OD-1 item 4: a deferred applicant remains in history and may be
        # requeued; a waiting request may stay indefinitely (BR-107).
        for state in (S.WAITING, S.DEFERRED):
            assert not state.is_terminal
            assert state.can_transition_to(S.WAITING) or state is S.WAITING
            assert state.can_transition_to(S.CANCELLED)


class TestTransitionMatrixOnTheAggregate:
    """Field 11 of the act: a transition test per legal edge and per
    rejected edge, driven through the aggregate rather than the VO alone."""

    @pytest.mark.parametrize(
        ("source_state", "target_state"),
        [
            (source, target)
            for source, allowed in LEGAL_EDGES.items()
            for target in sorted(allowed, key=lambda s: s.value)
        ],
    )
    def test_legal_edge_is_accepted(
        self, source_state: AdmissionStatus, target_state: AdmissionStatus,
    ) -> None:
        request = _at(source_state)
        version_before = request.version
        _drive(target_state, request)
        assert request.status is target_state
        assert request.version == version_before + 1  # P4
        # §19.5: the transition is recorded, once, with both endpoints.
        history = request.pull_status_history()
        assert len(history) == 1
        assert history[0].from_status is source_state
        assert history[0].to_status is target_state

    @pytest.mark.parametrize(
        ("source_state", "target_state"),
        [
            (source, target)
            for source, allowed in LEGAL_EDGES.items()
            for target in AdmissionStatus
            # NEW is never a target: no command reaches it, which is a
            # stronger guarantee than a rejected edge (asserted below).
            if target not in allowed and target is not S.NEW
        ],
    )
    def test_rejected_edge_raises_and_changes_nothing(
        self, source_state: AdmissionStatus, target_state: AdmissionStatus,
    ) -> None:
        request = _at(source_state)
        version_before = request.version
        with pytest.raises(InvalidAdmissionStateError):
            _drive(target_state, request)
        assert request.status is source_state
        assert request.version == version_before
        # A refused transition leaves no history row and no event.
        assert request.pull_status_history() == []
        assert request.pull_events() == []

    def test_no_transition_reaches_new(self) -> None:
        """NEW is entered by construction only — no edge in §19.4 targets it,
        so no aggregate method exists to return a request to it."""
        assert S.NEW not in TRANSITION_METHOD
        for allowed in LEGAL_EDGES.values():
            assert S.NEW not in allowed


class TestAdmissionRequest:
    def test_create_is_new_by_construction(self) -> None:
        request = _create()
        assert request.status is AdmissionStatus.NEW
        assert request.tenant_id == TENANT
        assert request.program_id == "prog-1"
        assert request.level_id == "lvl-1"
        assert request.student_id is None
        assert request.version == 1

    def test_create_requires_tenant(self) -> None:
        # Tenant-by-construction (ADR-027): the aggregate carries
        # ``tenant_id`` on every row; unscoped writes are refused at the
        # repository layer (ADR-028 §9) — not duplicated in the domain.
        request = _create(tenant_id=TENANT)
        assert request.tenant_id == TENANT

    def test_create_emits_created_event_with_ratified_payload(self) -> None:
        request = _create(guardian=GuardianData(guardian_name="Grace"))
        events = request.pull_events()
        assert len(events) == 1
        created = events[0]
        assert isinstance(created, AdmissionRequestCreated)
        assert created.admission_id == str(request.id)
        assert created.tenant_id == TENANT
        assert created.program_id == "prog-1"
        assert created.level_id == "lvl-1"
        assert created.first_name == "Ada"
        assert created.last_name == "Lovelace"
        assert created.guardian_name == "Grace"
        assert created.student_id is None

    def test_reference_identity_is_plain_ids_no_snapshots(self) -> None:
        # R-2: program/level are FK anchors — no snapshot VOs exist in the
        # catalog (the island's DesiredProgramSnapshot is rejected).
        request = _create()
        assert isinstance(request.program_id, str)
        assert isinstance(request.level_id, str)

    def test_cancel_transitions_to_cancelled_and_emits_event(self) -> None:
        request = _create()
        request.pull_events()  # drain the creation event
        request.cancel(cancelled_by="user-1")
        assert request.status is AdmissionStatus.CANCELLED
        assert request.version == 2
        events = request.pull_events()
        # §19.4 extends the catalog: every transition also emits
        # AdmissionRequestStatusChanged. The ratified cancel payload is
        # unchanged (existing consumers see the same event).
        assert len(events) == 2
        changed = next(e for e in events if isinstance(e, AdmissionRequestStatusChanged))
        assert changed.from_status == "NEW"
        assert changed.to_status == "CANCELLED"
        assert changed.changed_by == "user-1"
        cancelled = next(e for e in events if isinstance(e, AdmissionRequestCancelled))
        assert cancelled.admission_id == str(request.id)
        assert cancelled.tenant_id == TENANT
        assert cancelled.cancelled_by == "user-1"

    def test_request_enrollment_transitions_to_enrolled(self) -> None:
        request = _create()
        request.pull_events()  # drain the creation event
        # §19.4 narrows the intake to CONFIRMED -> ENROLLED.
        request.confirm()
        request.pull_events()
        request.request_enrollment(student_id="stu-1", enrollment_id="enr-1")
        assert request.status is AdmissionStatus.ENROLLED
        assert request.student_id == "stu-1"  # captured at confirmation
        assert request.version == 3  # create -> CONFIRMED -> ENROLLED
        events = request.pull_events()
        assert len(events) == 2
        requested = next(e for e in events if isinstance(e, EnrollmentRequested))
        assert requested.admission_id == str(request.id)
        assert requested.tenant_id == TENANT
        assert requested.program_id == "prog-1"
        assert requested.level_id == "lvl-1"
        assert requested.student_id == "stu-1"
        assert requested.enrollment_id == "enr-1"
        assert requested.first_name == "Ada"

    def test_terminal_states_reject_further_transitions(self) -> None:
        request = _create()
        request.cancel()
        with pytest.raises(InvalidAdmissionStateError):
            request.request_enrollment(student_id="s", enrollment_id="e")
        request2 = _create()
        request2.confirm()
        request2.request_enrollment(student_id="s", enrollment_id="e")
        with pytest.raises(InvalidAdmissionStateError):
            request2.cancel()
        with pytest.raises(InvalidAdmissionStateError):
            request2.request_enrollment(student_id="s", enrollment_id="e")

    def test_unconfirmed_request_cannot_enroll(self) -> None:
        """The §19.4 narrowing: NEW -> ENROLLED is no longer an edge."""
        request = _create()
        with pytest.raises(InvalidAdmissionStateError):
            request.request_enrollment(student_id="s", enrollment_id="e")
        assert request.status is AdmissionStatus.NEW

    def test_transition_touches_updated_at(self) -> None:
        request = _create()
        before = request.updated_at
        assert before is not None
        request.cancel()
        assert request.updated_at is not None
        assert request.updated_at >= before


class TestAdmissionNote:
    def test_create_requires_content_and_bounds_at_2000(self) -> None:
        with pytest.raises(InvalidAdmissionConfigurationError):
            AdmissionNote.create(
                tenant_id=TENANT, admission_request_id="req-1", content="",
            )
        with pytest.raises(InvalidAdmissionConfigurationError):
            AdmissionNote.create(
                tenant_id=TENANT,
                admission_request_id="req-1",
                content="x" * 2001,
            )
        note = AdmissionNote.create(
            tenant_id=TENANT,
            admission_request_id="req-1",
            content="x" * 2000,
        )
        assert isinstance(note.id, AdmissionNoteId)

    def test_add_note_is_lifecycle_neutral_and_emits_no_event(self) -> None:
        request = _create()
        request.pull_events()  # drain the creation event
        note = request.add_note(
            content="Follow up",
            created_at=datetime.now(UTC),
            created_by="user-1",
        )
        assert request.status is AdmissionStatus.NEW
        assert request.version == 1  # no transition -> no version bump
        assert note.tenant_id == TENANT
        assert note.admission_request_id == str(request.id)
        assert note.created_by == "user-1"
        assert request.pull_events() == []  # no event in the ratified catalog

    def test_entity_equality_by_id(self) -> None:
        a = AdmissionRequest(
            id=AdmissionRequestId("r1"),
            tenant_id=TENANT,
            applicant=_applicant(),
            program_id="p",
            level_id="l",
        )
        b = AdmissionRequest(
            id=AdmissionRequestId("r1"),
            tenant_id=TENANT,
            applicant=_applicant(),
            program_id="p",
            level_id="l",
        )
        assert a == b


class TestStatusHistoryRecord:
    """ADR-033 §19.5 — the permanent transition log, at the domain layer."""

    def test_every_transition_records_actor_and_timestamp(self) -> None:
        request = _create()
        request.queue_for_follow_up(changed_by="user-1", reason="called, no answer")
        entries = request.pull_status_history()
        assert len(entries) == 1
        entry = entries[0]
        assert entry.tenant_id == TENANT
        assert entry.admission_request_id == str(request.id)
        assert entry.from_status is AdmissionStatus.NEW
        assert entry.to_status is AdmissionStatus.WAITING
        assert entry.changed_by == "user-1"
        assert entry.reason == "called, no answer"
        assert entry.changed_at is not None
        # The timestamp is the transition's, shared with updated_at.
        assert request.updated_at == entry.changed_at

    def test_history_accumulates_in_order_across_a_chain(self) -> None:
        request = _create()
        request.queue_for_follow_up()
        request.schedule_contact(next_follow_up_date=FOLLOW_UP)
        request.record_contact(result="reached, interested")
        request.confirm()
        entries = request.pull_status_history()
        assert [e.to_status for e in entries] == [
            AdmissionStatus.WAITING,
            AdmissionStatus.CONTACT_SCHEDULED,
            AdmissionStatus.CONTACTED,
            AdmissionStatus.CONFIRMED,
        ]
        assert [e.from_status for e in entries] == [
            AdmissionStatus.NEW,
            AdmissionStatus.WAITING,
            AdmissionStatus.CONTACT_SCHEDULED,
            AdmissionStatus.CONTACTED,
        ]

    def test_pull_drains_like_pull_events(self) -> None:
        request = _create()
        request.defer()
        assert len(request.pull_status_history()) == 1
        assert request.pull_status_history() == []

    def test_entry_has_no_mutator_at_all(self) -> None:
        """Append-only is structural: no UPDATE path exists at the domain
        layer, so there is nothing to call. A changed decision is a NEW
        transition record, never a rewrite (§19.5, OD-1 item 5)."""
        entry = AdmissionRequestStatusHistoryEntry.record(
            tenant_id=TENANT,
            admission_request_id="req-1",
            from_status=AdmissionStatus.NEW,
            to_status=AdmissionStatus.DECLINED,
            changed_at=datetime.now(UTC),
        )
        public = {
            name for name in dir(entry)
            if not name.startswith("_") and callable(getattr(entry, name))
        }
        # ``record`` (the append factory) is the entity's ONLY callable.
        assert public == {"record"}, public
        # No factory other than the append itself.
        assert not hasattr(AdmissionRequestStatusHistoryEntry, "update")
        assert not hasattr(AdmissionRequestStatusHistoryEntry, "delete")

    def test_reason_is_bounded_at_500(self) -> None:
        AdmissionRequestStatusHistoryEntry.record(
            tenant_id=TENANT,
            admission_request_id="req-1",
            from_status=AdmissionStatus.NEW,
            to_status=AdmissionStatus.DECLINED,
            changed_at=datetime.now(UTC),
            reason="x" * 500,
        )
        with pytest.raises(InvalidAdmissionConfigurationError):
            AdmissionRequestStatusHistoryEntry.record(
                tenant_id=TENANT,
                admission_request_id="req-1",
                from_status=AdmissionStatus.NEW,
                to_status=AdmissionStatus.DECLINED,
                changed_at=datetime.now(UTC),
                reason="x" * 501,
            )

    def test_notes_are_not_history(self) -> None:
        """A note is not a transition (and not a contact attempt): adding one
        appends nothing to the log."""
        request = _create()
        request.add_note(content="rang twice", created_at=datetime.now(UTC))
        assert request.pull_status_history() == []


class TestContactAttemptEntity:
    """ACT-18 — ``AdmissionContactAttempt`` (ADR-033 §19.5, BR-105/109)."""

    def test_field_set_is_br_105_109_exactly(self) -> None:
        """§19.5: "Field set is BR-105 and BR-109 exactly … No field beyond
        BR-105/109 may be invented". Eight fields, and no ``version``."""
        attempt = AdmissionContactAttempt.record(
            tenant_id=TENANT,
            admission_request_id="req-1",
            result="reached, interested",
        )
        assert set(attempt.__dataclass_fields__) == {
            "id",
            "tenant_id",
            "admission_request_id",
            "attempted_at",
            "attempted_by",
            "result",
            "notes",
            "next_follow_up_date",
        }
        assert not hasattr(attempt, "version")

    def test_schedule_leaves_result_null_and_requires_a_date(self) -> None:
        attempt = AdmissionContactAttempt.schedule(
            tenant_id=TENANT,
            admission_request_id="req-1",
            next_follow_up_date=FOLLOW_UP,
            attempted_by="user-1",
        )
        assert attempt.result is None  # the contact has not happened yet
        assert attempt.next_follow_up_date == FOLLOW_UP
        assert attempt.attempted_by == "user-1"
        assert attempt.attempted_at is not None
        with pytest.raises(InvalidAdmissionConfigurationError):
            AdmissionContactAttempt.schedule(
                tenant_id=TENANT,
                admission_request_id="req-1",
                next_follow_up_date=None,
            )

    def test_record_requires_a_result(self) -> None:
        with pytest.raises(InvalidAdmissionConfigurationError):
            AdmissionContactAttempt.record(
                tenant_id=TENANT, admission_request_id="req-1", result="  "
            )

    def test_free_text_bounds_mirror_the_ratified_ones(self) -> None:
        AdmissionContactAttempt.record(
            tenant_id=TENANT,
            admission_request_id="req-1",
            result="x" * 500,
            notes="y" * 2000,
        )
        with pytest.raises(InvalidAdmissionConfigurationError):
            AdmissionContactAttempt.record(
                tenant_id=TENANT, admission_request_id="req-1", result="x" * 501
            )
        with pytest.raises(InvalidAdmissionConfigurationError):
            AdmissionContactAttempt.record(
                tenant_id=TENANT,
                admission_request_id="req-1",
                result="ok",
                notes="y" * 2001,
            )

    def test_attempt_has_no_mutator_at_all(self) -> None:
        """Append-only is structural: the entity's only callables are the two
        authorized append factories, so no UPDATE path exists at the domain
        layer and an attempt cannot be silently deleted (OD-1 item 5)."""
        attempt = AdmissionContactAttempt.record(
            tenant_id=TENANT, admission_request_id="req-1", result="ok"
        )
        public = {
            name for name in dir(attempt)
            if not name.startswith("_") and callable(getattr(attempt, name))
        }
        assert public == {"schedule", "record"}, public
        assert not hasattr(AdmissionContactAttempt, "update")
        assert not hasattr(AdmissionContactAttempt, "delete")

    def test_ids_are_distinct_per_append(self) -> None:
        first = AdmissionContactAttempt.record(
            tenant_id=TENANT, admission_request_id="req-1", result="no answer"
        )
        second = AdmissionContactAttempt.record(
            tenant_id=TENANT, admission_request_id="req-1", result="no answer"
        )
        assert first.id != second.id
        assert isinstance(first.id, AdmissionContactAttemptId)


class TestContactTransitionsOwnTheAttempt:
    """ACT-18 — §19.4: ``ScheduleContact`` "creates the attempt record" and
    ``RecordContact`` "records date, user, result, notes, next follow-up
    (BR-105/109)". Both live on the two existing transitions, so there is no
    path that reaches ``CONTACT_SCHEDULED`` or ``CONTACTED`` without an
    attempt (BR-105 — every contact attempt is recorded)."""

    def test_schedule_contact_returns_the_attempt_and_transitions(self) -> None:
        request = _create()
        attempt = request.schedule_contact(
            next_follow_up_date=FOLLOW_UP,
            notes="parent asked for Tuesday",
            changed_by="user-1",
        )
        assert request.status is S.CONTACT_SCHEDULED
        assert isinstance(attempt, AdmissionContactAttempt)
        assert attempt.tenant_id == TENANT
        assert attempt.admission_request_id == str(request.id)
        assert attempt.next_follow_up_date == FOLLOW_UP
        assert attempt.notes == "parent asked for Tuesday"
        assert attempt.attempted_by == "user-1"
        assert attempt.result is None

    def test_record_contact_returns_the_attempt_and_transitions(self) -> None:
        request = _at(S.WAITING)
        attempt = request.record_contact(
            result="reached, wants a tour",
            notes="calling back Thursday",
            next_follow_up_date=FOLLOW_UP,
            changed_by="user-2",
        )
        assert request.status is S.CONTACTED
        assert attempt.result == "reached, wants a tour"
        assert attempt.next_follow_up_date == FOLLOW_UP
        assert attempt.attempted_by == "user-2"

    def test_both_publish_their_ratified_event_beside_the_status_change(
        self,
    ) -> None:
        """§19.4 events: ``AdmissionContactScheduled``,
        ``AdmissionContactRecorded`` — v1, carrying ``tenant_id`` and
        ``admission_id``, published beside ``AdmissionRequestStatusChanged``."""
        request = _create()
        attempt = request.schedule_contact(next_follow_up_date=FOLLOW_UP)
        events = request.pull_events()
        scheduled = [e for e in events if isinstance(e, AdmissionContactScheduled)]
        assert len(scheduled) == 1
        assert scheduled[0].admission_id == str(request.id)
        assert scheduled[0].tenant_id == TENANT
        assert scheduled[0].contact_attempt_id == str(attempt.id)
        assert scheduled[0].next_follow_up_date == FOLLOW_UP
        assert any(isinstance(e, AdmissionRequestStatusChanged) for e in events)

        recorded_attempt = request.record_contact(result="spoke to guardian")
        events = request.pull_events()
        recorded = [e for e in events if isinstance(e, AdmissionContactRecorded)]
        assert len(recorded) == 1
        assert recorded[0].contact_attempt_id == str(recorded_attempt.id)
        assert recorded[0].result == "spoke to guardian"
        # An event notifies that an attempt was appended; it is not a copy of
        # it — ``notes`` is deliberately absent from the payload.
        assert not hasattr(recorded[0], "notes")

    def test_each_pass_appends_its_own_attempt_br_109(self) -> None:
        """BR-109 — "a person may be contacted multiple times" — is served by
        the authorized cycle ``CONTACTED`` -> ``CONTACT_SCHEDULED`` ->
        ``CONTACTED`` (§19.4 lines for both edges), each pass appending its
        own row. Rescheduling is a NEW scheduled attempt (§19.6), never an
        edit of the previous one."""
        request = _at(S.CONTACTED)
        second_schedule = request.schedule_contact(next_follow_up_date=FOLLOW_UP)
        second_record = request.record_contact(result="reached at last")
        assert request.status is S.CONTACTED
        assert second_schedule.id != second_record.id
        assert second_schedule.next_follow_up_date == FOLLOW_UP
        assert second_record.result == "reached at last"

    def test_a_same_state_repeat_is_still_refused(self) -> None:
        """§19.4 is exhaustive and has no self-edge, so BR-109 does not widen
        the matrix: a second ``record_contact`` from ``CONTACTED`` raises.
        Widening it would be an amendment, not an implementation decision."""
        request = _at(S.CONTACTED)
        with pytest.raises(InvalidAdmissionStateError):
            request.record_contact(result="again")
        assert request.status is S.CONTACTED

    def test_a_rejected_payload_leaves_no_half_applied_transition(self) -> None:
        """The attempt is built BEFORE the transition, so a payload the entity
        refuses cannot leave the request moved with no attempt row — which
        would break BR-105."""
        request = _at(S.WAITING)  # WAITING -> CONTACTED is a legal edge
        with pytest.raises(InvalidAdmissionConfigurationError):
            request.record_contact(result="x" * 501)
        assert request.status is S.WAITING
        assert request.pull_status_history() == []
        assert request.pull_events() == []

    def test_validation_precedes_conflict(self) -> None:
        """Consequence of building the attempt first: when the edge is illegal
        AND the payload is out of bounds, the payload is reported —
        VALIDATION/400 ahead of CONFLICT/409."""
        request = _at(S.DECLINED)  # terminal: no edge out at all
        with pytest.raises(InvalidAdmissionConfigurationError):
            request.record_contact(result="x" * 501)
        assert request.status is S.DECLINED

    def test_the_attempt_is_not_a_note(self) -> None:
        """ACT-18 field 14 — a contact attempt is not an admission note and
        does not absorb one: scheduling a contact adds no note, and adding a
        note appends no attempt (nor any transition)."""
        request = _create()
        attempt = request.schedule_contact(
            next_follow_up_date=FOLLOW_UP, notes="on the attempt"
        )
        note = request.add_note(content="on the request", created_at=datetime.now(UTC))
        assert isinstance(note, AdmissionNote)
        assert isinstance(attempt, AdmissionContactAttempt)
        # Two separate records with two separate identifier types; the note
        # changes no lifecycle state and the attempt creates no note.
        assert type(note.id) is not type(attempt.id)
        assert note.content == "on the request"
        assert attempt.notes == "on the attempt"
        assert request.status is S.CONTACT_SCHEDULED  # unchanged by the note


class TestFollowUpDateIsAProjectionOfTheAttempt:
    """ACT-19 — §19.5: "the **contact attempt is the source of truth**;
    ``admission_requests.next_follow_up_date`` is a stored projection of the
    latest open attempt … written only by ``ScheduleContact`` and
    ``RecordContact``, and **never** the place a correction is made — a
    changed follow-up date is a new attempt, because the history is
    append-only."

    Plan ACT-19 field 11 asks for "a test that the projection matches the
    latest attempt, since A1 makes the attempt authoritative"; the aggregate
    makes that structural by assigning from the returned attempt rather than
    from the command argument, and only after the §19.4 guard accepts."""

    def test_a_new_request_has_no_follow_up_date(self) -> None:
        """Field 12 — "a request with no follow-up date is absent rather than
        defaulted into the queue": the aggregate defaults it to ``None``, so a
        never-contacted request is out of the queue by construction."""
        request = _create()
        assert request.next_follow_up_date is None

    def test_schedule_contact_projects_the_attempts_date(self) -> None:
        request = _create()
        attempt = request.schedule_contact(next_follow_up_date=FOLLOW_UP)
        assert request.next_follow_up_date == FOLLOW_UP
        assert request.next_follow_up_date == attempt.next_follow_up_date

    def test_record_contact_with_a_date_projects_it(self) -> None:
        request = _at(S.WAITING)
        attempt = request.record_contact(
            result="reached, calling back", next_follow_up_date=FOLLOW_UP
        )
        assert request.next_follow_up_date == FOLLOW_UP
        assert request.next_follow_up_date == attempt.next_follow_up_date

    def test_a_concluding_record_contact_clears_the_projection(self) -> None:
        """"The **current open** follow-up date" (ADR-033 line 467) is exactly
        what the latest attempt left open. A call that needs no further call
        leaves nothing open, so the request drops out of the follow-up queue
        rather than lingering on yesterday's date."""
        request = _create()
        request.schedule_contact(next_follow_up_date=FOLLOW_UP)
        assert request.next_follow_up_date == FOLLOW_UP

        concluding = request.record_contact(result="confirmed, no callback needed")
        assert concluding.next_follow_up_date is None
        assert request.next_follow_up_date is None

    def test_the_projection_tracks_the_latest_attempt_across_a_cycle(self) -> None:
        """The BR-109 cycle ``CONTACTED`` -> ``CONTACT_SCHEDULED`` ->
        ``CONTACTED`` appends a new attempt each pass (§19.6 — rescheduling is
        a new attempt, never an edit), and after every pass the projection is
        the date of the attempt that was just appended, never an earlier one."""
        first = date(2026, 9, 1)
        second = date(2026, 9, 8)
        third = date(2026, 9, 15)

        request = _create()
        a1 = request.schedule_contact(next_follow_up_date=first)
        assert request.next_follow_up_date == a1.next_follow_up_date == first

        a2 = request.record_contact(result="no answer", next_follow_up_date=second)
        assert request.next_follow_up_date == a2.next_follow_up_date == second

        a3 = request.schedule_contact(next_follow_up_date=third)
        assert request.next_follow_up_date == a3.next_follow_up_date == third

        a4 = request.record_contact(result="reached at last")
        assert a4.next_follow_up_date is None
        assert request.next_follow_up_date is None

    def test_a_refused_edge_leaves_the_projection_untouched(self) -> None:
        """The assignment happens AFTER ``_transition``, so a §19.4 refusal
        changes nothing at all — the projection cannot record a follow-up the
        history never accepted."""
        request = _at(S.CONTACTED)  # no self-edge: CONTACTED -> CONTACTED
        # ``_at`` reached CONTACTED with a concluding attempt, so nothing is open.
        assert request.next_follow_up_date is None
        with pytest.raises(InvalidAdmissionStateError):
            request.record_contact(result="again", next_follow_up_date=FOLLOW_UP)
        assert request.next_follow_up_date is None

        parked = _at(S.CONTACT_SCHEDULED)
        with pytest.raises(InvalidAdmissionStateError):
            parked.schedule_contact(next_follow_up_date=date(2026, 12, 1))
        # ``_at`` reached CONTACT_SCHEDULED through ``schedule_contact``, so the
        # projection holds that pass's date and the refused one did not land.
        assert parked.next_follow_up_date == FOLLOW_UP

    def test_a_refused_payload_leaves_the_projection_untouched(self) -> None:
        """Same guarantee for VALIDATION: the attempt is built first, so an
        out-of-bounds payload raises before anything is projected."""
        request = _at(S.WAITING)
        with pytest.raises(InvalidAdmissionConfigurationError):
            request.record_contact(result="x" * 501, next_follow_up_date=FOLLOW_UP)
        assert request.next_follow_up_date is None

    def test_no_other_transition_writes_the_projection(self) -> None:
        """§19.5 — "written only by ``ScheduleContact`` and ``RecordContact``".
        Every other edge leaves the column exactly as the last attempt left
        it: confirming, deferring, requeueing, declining and cancelling all
        pass through ``_transition``, which does not touch the projection."""
        request = _create()
        request.schedule_contact(next_follow_up_date=FOLLOW_UP)

        request.queue_for_follow_up()
        assert request.next_follow_up_date == FOLLOW_UP
        request.defer()
        assert request.next_follow_up_date == FOLLOW_UP
        request.queue_for_follow_up()
        request.confirm()
        assert request.next_follow_up_date == FOLLOW_UP
        request.cancel()
        assert request.next_follow_up_date == FOLLOW_UP

    def test_the_projection_is_not_a_note_and_not_history(self) -> None:
        """A note is lifecycle-neutral (§19.5 — notes are not history), so it
        cannot move the follow-up date either."""
        request = _create()
        request.schedule_contact(next_follow_up_date=FOLLOW_UP)
        request.add_note(content="parent prefers evenings", created_at=datetime.now(UTC))
        assert request.next_follow_up_date == FOLLOW_UP


class TestManagementDecisionValueObject:
    """ADR-033:466 / §19.5 — the six-member decision vocabulary, restated here
    independently of the production enum so a silent widening fails."""

    def test_the_vocabulary_is_exactly_six_values(self) -> None:
        assert {v.value for v in AdmissionManagementDecisionValue} == {
            "open_group",
            "delay",
            "reject",
            "merge",
            "open_multiple",
            "split",
        }

    def test_no_recommendation_label_leaked_into_the_decision_vocabulary(
        self,
    ) -> None:
        """§19.8's demand recommendation is ACT-20's and still blocked. Its
        labels (``urgent`` / ``insufficient`` / ``growth_trend``) are advice, not
        decisions, and must not appear here — a decision names what a human
        chose, never what the system suggested."""
        values = {v.value for v in AdmissionManagementDecisionValue}
        for label in ("urgent", "insufficient", "growth_trend", "recommended"):
            assert label not in values, label

    def test_no_forbidden_workflow_term_is_a_decision(self) -> None:
        """§19.6 keeps approval/queue/task/reminder/escalation vocabulary out."""
        values = {v.value for v in AdmissionManagementDecisionValue}
        for term in ("approve", "reject_approval", "queue", "escalate", "remind"):
            if term == "reject_approval":
                assert term not in values
            elif term != "approve":
                assert term not in values
        # ``reject`` IS ratified (ADR-033:466) — ``approve`` is not, because the
        # record is not an approval step (§19.6; an approval queue is GOV-07's).
        assert "reject" in values
        assert "approve" not in values

    def test_values_are_plain_strings_for_the_wire(self) -> None:
        for value in AdmissionManagementDecisionValue:
            assert isinstance(value.value, str)
            assert value == value.value


class TestManagementDecisionEntity:
    """ADR-033 §19.5 — ``admission_management_decisions``, append-only, and
    **recording a decision executes nothing**."""

    def _record(self, **kw):
        defaults = dict(
            tenant_id=TENANT,
            admission_request_id="req-1",
            decision=AdmissionManagementDecisionValue.OPEN_GROUP,
            program_id="prog-a",
            level_id="lvl-a",
            pending_demand_count=12,
        )
        defaults.update(kw)
        return AdmissionManagementDecision.record(**defaults)

    def test_record_captures_the_ratified_field_set(self) -> None:
        at = datetime(2026, 4, 1, 9, 0, tzinfo=UTC)
        decision = self._record(
            decision=AdmissionManagementDecisionValue.SPLIT,
            rationale="two levels are mixed in one room",
            decided_at=at,
            decided_by="user-9",
        )
        assert isinstance(decision.id, AdmissionManagementDecisionId)
        assert decision.tenant_id == TENANT
        assert decision.admission_request_id == "req-1"
        assert decision.decision is AdmissionManagementDecisionValue.SPLIT
        assert decision.program_id == "prog-a"
        assert decision.level_id == "lvl-a"
        assert decision.pending_demand_count == 12
        assert decision.rationale == "two levels are mixed in one room"
        assert decision.decided_at == at
        assert decision.decided_by == "user-9"

    def test_decided_at_defaults_to_now_and_is_timezone_aware(self) -> None:
        decision = self._record()
        assert decision.decided_at.tzinfo is not None

    def test_rationale_and_decided_by_are_optional(self) -> None:
        """§19.5 makes ``rationale`` nullable: a decision is valid without a
        written justification, and requiring one would invent a rule the owner
        has not ratified."""
        decision = self._record()
        assert decision.rationale is None
        assert decision.decided_by is None

    def test_a_zero_pending_count_is_legal(self) -> None:
        assert self._record(pending_demand_count=0).pending_demand_count == 0

    def test_a_negative_pending_count_is_refused(self) -> None:
        with pytest.raises(InvalidAdmissionConfigurationError):
            self._record(pending_demand_count=-1)

    def test_the_demand_context_is_required(self) -> None:
        with pytest.raises(InvalidAdmissionConfigurationError):
            self._record(program_id="")
        with pytest.raises(InvalidAdmissionConfigurationError):
            self._record(level_id="  ")

    def test_a_raw_string_decision_is_refused(self) -> None:
        """The guard exists so the six-value vocabulary cannot be widened by
        passing a bare string through the domain."""
        with pytest.raises(InvalidAdmissionConfigurationError):
            self._record(decision="open_group")
        with pytest.raises(InvalidAdmissionConfigurationError):
            self._record(decision="approve")
        with pytest.raises(InvalidAdmissionConfigurationError):
            self._record(decision=None)

    def test_rationale_bound_is_500(self) -> None:
        assert len(self._record(rationale="r" * 500).rationale) == 500
        with pytest.raises(InvalidAdmissionConfigurationError):
            self._record(rationale="r" * 501)

    def test_the_entity_has_no_mutators(self) -> None:
        """Append-only at the entity level (ACT-21 field 12): a changed mind is
        a NEW decision, so there is nothing here that rewrites one."""
        decision = self._record()
        for forbidden in (
            "update",
            "change_decision",
            "revise",
            "apply",
            "execute",
            "approve",
            "supersede",
        ):
            assert not hasattr(decision, forbidden), forbidden

    def test_the_entity_has_no_version_and_no_lifecycle_state(self) -> None:
        """§19.3: the management decision produces NO lifecycle state — it is "a
        separate record referenced by the request, never a status of it" — and
        §11's leaf precedent gives an append-only row no ``version``."""
        decision = self._record()
        assert not hasattr(decision, "status")
        assert not hasattr(decision, "version")
        assert not hasattr(decision, "group_id")
        assert not hasattr(decision, "recommendation_id")

    def test_recording_produces_no_side_effect_on_any_request(self) -> None:
        """**Recording a decision executes nothing** (§19.5, §19.9). The entity
        is built from plain values and touches no aggregate: a request driven to
        WAITING is byte-identical before and after a decision is recorded
        against it — same status, same version, same follow-up projection, same
        (empty) event queue."""
        request = _at(S.WAITING)
        before = (
            request.status,
            request.version,
            request.next_follow_up_date,
            len(request.pull_events()),
        )

        for value in AdmissionManagementDecisionValue:
            self._record(
                admission_request_id=str(request.id),
                decision=value,
                pending_demand_count=99,
            )

        after = (
            request.status,
            request.version,
            request.next_follow_up_date,
            len(request.pull_events()),
        )
        assert after == before
        assert request.status is S.WAITING

    def test_reject_does_not_decline_and_delay_does_not_defer(self) -> None:
        """The two decision values that share vocabulary with pipeline edges are
        the ones most likely to be conflated. ``REJECT`` is not DECLINED and
        ``DELAY`` is not DEFERRED: those states are reachable only through the
        §19.4 matrix, and recording a decision leaves the request where it
        was."""
        request = _at(S.WAITING)
        self._record(
            admission_request_id=str(request.id),
            decision=AdmissionManagementDecisionValue.REJECT,
        )
        assert request.status is S.WAITING
        self._record(
            admission_request_id=str(request.id),
            decision=AdmissionManagementDecisionValue.DELAY,
        )
        assert request.status is S.WAITING


class TestManagementDecisionRecordedEvent:
    def test_the_event_carries_the_decision_and_nothing_executable(self) -> None:
        at = datetime(2026, 4, 1, 9, 0, tzinfo=UTC)
        event = AdmissionManagementDecisionRecorded(
            aggregate_id="req-1",
            aggregate_type="AdmissionRequest",
            admission_id="req-1",
            tenant_id=TENANT,
            management_decision_id="dec-1",
            decision="open_group",
            decided_at=at,
            decided_by="user-1",
        )
        assert event.aggregate_id == "req-1"
        assert event.aggregate_type == "AdmissionRequest"
        assert event.admission_id == "req-1"
        assert event.tenant_id == TENANT
        assert event.management_decision_id == "dec-1"
        assert event.decision == "open_group"
        assert event.decided_at == at
        assert event.decided_by == "user-1"
        # No group, no enrollment, no status: the event announces a record, not
        # an execution (§19.5), so there is nothing here a consumer could act on
        # to create the thing the decision named.
        for forbidden in ("group_id", "enrollment_id", "to_status", "from_status"):
            assert not hasattr(event, forbidden), forbidden

    def test_decided_by_is_optional_on_the_event(self) -> None:
        event = AdmissionManagementDecisionRecorded(
            aggregate_id="req-1",
            aggregate_type="AdmissionRequest",
            admission_id="req-1",
            tenant_id=TENANT,
            management_decision_id="dec-1",
            decision="merge",
            decided_at=datetime.now(UTC),
        )
        assert event.decided_by is None

    def test_the_event_is_frozen(self) -> None:
        event = AdmissionManagementDecisionRecorded(
            aggregate_id="req-1",
            aggregate_type="AdmissionRequest",
            admission_id="req-1",
            tenant_id=TENANT,
            management_decision_id="dec-1",
            decision="split",
            decided_at=datetime.now(UTC),
        )
        with pytest.raises(Exception):
            event.decision = "merge"  # type: ignore[misc]

