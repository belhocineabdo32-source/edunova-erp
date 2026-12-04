"""ACT-27 — Guardian context on the Admission record — domain tests.

Authority: **ADR-037 §18.6 (Amendment A1)**, whose ruling this suite holds to
its exact words:

    "A nullable ``admission_requests.guardian_id`` FK → ``guardians.id`` is a
    **reference, not ownership and not a copy** … R-4 forbids a Guardian
    *entity* in Admission and forbids copy and snapshot; a stored id is none
    of those, so field 6's 'exactly one ADR amended' holds and ADR-033 R-4
    stands verbatim."

So what the aggregate gains is one optional string, and the tests below are
mostly about what it does **not** gain:

* **no Guardian entity, no navigation.** ``guardian_id`` is an id. The
  aggregate cannot reach a guardian's name, phone or Arabic name through it,
  because ADR-033 R-4 rejects "fictional ``Person``/``Guardian`` entities"
  and §18.6 restates that Admission "may not navigate into guardian data as a
  domain object";
* **no guardian write of any kind.** §18.6: "Admission may not write, update
  or delete a ``guardians`` row through any admission route." The aggregate
  therefore has no register, link, unlink, merge or delete command — and
  §18.10 item 9 leaves registering a guardian from inside the admission flow
  undecided, so this act must not add one;
* **the two representations never synchronise.** The ``GuardianData`` VO
  keeps capturing what the applicant said at the desk (R-4 seed capture) and
  the reference names a real guardian; §18.6 forbids code that fills either
  from the other, "neither a trigger, nor a mapper side effect, nor a
  backfill". All four combinations are legal states;
* **no transition touches the reference.** The §19.4 lifecycle is about the
  request's status, and ``_transition`` assigns nothing else — so confirming,
  deferring, declining, cancelling or enrolling can neither set nor clear a
  guardian;
* **the ratified event payloads are unchanged.** ADR-033 §11's vocabulary
  freeze is still in force and §19.6 is the only thing that released anything
  from it; ADR-037 §18.8 releases guardian tokens for the **Students** BC's
  four events, not for Admission's. So ``AdmissionRequestCreated`` and
  ``EnrollmentRequested`` carry no ``guardian_id``, and adding one would be an
  amendment rather than an implementation decision.
"""
from __future__ import annotations

from datetime import date

from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.value_objects.admission_status import AdmissionStatus
from app.domains.admission.value_objects.applicant import Applicant
from app.domains.admission.value_objects.guardian_data import GuardianData

GUARDIAN_ID = "grd-1"
OTHER_GUARDIAN_ID = "grd-2"

# The free-text seed pair — deliberately values no one would mistake for a
# real guardian record, so a synchronisation bug shows up as these strings
# appearing where a reference belongs (or the reverse).
SEED = GuardianData(
    guardian_name="Mary (free text)",
    guardian_phone="0555-legacy",
)

# §18.7 ships the party model with no financial hook, and §18.10 item 4 leaves
# a primary guardian, an emergency contact and pickup authority undecided.
_FORBIDDEN_ATTRIBUTE_FRAGMENTS = (
    "payer",
    "billing",
    "balance",
    "discount",
    "invoice",
    "family",
    "household",
    "sibling",
    "is_primary",
    "emergency",
    "pick_up",
    "pickup",
    "custody",
)

# §18.6 / §18.10 items 2 and 9 — Admission is the consumer, never the owner.
_FORBIDDEN_METHOD_FRAGMENTS = (
    "register_guardian",
    "create_guardian",
    "update_guardian",
    "delete_guardian",
    "remove_guardian",
    "link_guardian",
    "unlink_guardian",
    "merge_guardian",
    "save_guardian",
    "upsert_guardian",
)


def _applicant(**kw) -> Applicant:
    return Applicant(
        first_name=kw.pop("first_name", "Yacine"),
        last_name=kw.pop("last_name", "Haddad"),
        **kw,
    )


def _create(**kw) -> AdmissionRequest:
    return AdmissionRequest.create(
        tenant_id=kw.pop("tenant_id", "school-a"),
        applicant=kw.pop("applicant", _applicant()),
        program_id=kw.pop("program_id", "prg-1"),
        level_id=kw.pop("level_id", "lvl-1"),
        **kw,
    )


# ---------------------------------------------------------------------------
# The reference itself
# ---------------------------------------------------------------------------
class TestGuardianReference:
    def test_it_defaults_to_none(self) -> None:
        """Nullable, and nullable by default: a request that names no guardian
        is the ordinary case, not a degraded one. ACT-27 field 15 names NOT
        NULL as the failure that moves ownership into Admission."""
        assert _create().guardian_id is None

    def test_it_carries_the_id_it_was_given(self) -> None:
        request = _create(guardian_id=GUARDIAN_ID)
        assert request.guardian_id == GUARDIAN_ID

    def test_it_is_an_id_and_not_a_guardian(self) -> None:
        """R-4 forbids a Guardian entity here, so the field holds a plain
        string. Nothing on the aggregate exposes the guardian's name, phone or
        Arabic name — reaching those is a read against the Students BC.

        ACT-01 (OWNER DECISION 2) added ``guardian_relationship`` beside the
        reference, and the distinction it keeps is the one this test is about:
        the relationship is an attribute of the **pair** (ADR-037 §18.5 — "an
        attribute of the pair, not part of its key"), not a copy of anything
        the Guardian record owns. The guardian's own attributes are still
        absent, which is what R-4 forbids duplicating."""
        request = _create(guardian_id=GUARDIAN_ID)
        assert isinstance(request.guardian_id, str)
        for absent in (
            "guardian_full_name",
            "guardian_full_name_ar",
            "guardian_record",
            "guardian_entity",
            "relationship",
            "guardians",
        ):
            assert not hasattr(request, absent), absent


class TestTheTwoRepresentationsAreIndependent:
    """§18.6: the seed pair is "likewise retained", and no code synchronises
    the two in either direction. All four combinations are legal."""

    def test_both_may_be_present(self) -> None:
        request = _create(guardian=SEED, guardian_id=GUARDIAN_ID)
        assert request.guardian == SEED
        assert request.guardian_id == GUARDIAN_ID

    def test_free_text_alone_is_legal(self) -> None:
        request = _create(guardian=SEED)
        assert request.guardian == SEED
        assert request.guardian_id is None

    def test_a_reference_alone_is_legal(self) -> None:
        """The loudest case: a real guardian is named and the seed fields stay
        empty, because referencing one does not write the free text."""
        request = _create(guardian_id=GUARDIAN_ID)
        assert request.guardian_id == GUARDIAN_ID
        assert request.guardian is None

    def test_neither_is_legal(self) -> None:
        request = _create()
        assert request.guardian is None
        assert request.guardian_id is None

    def test_a_reference_never_derives_the_seed_fields(self) -> None:
        request = _create(guardian_id=GUARDIAN_ID)
        assert request.guardian is None
        created = request.pull_events()[0]
        assert created.guardian_name is None
        assert created.guardian_phone is None

    def test_the_seed_fields_never_derive_a_reference(self) -> None:
        """A typed name is a string an applicant said, not a claim about which
        guardian record it is. Deciding that would be the deduplication rule
        §18.10 item 1 withholds."""
        request = _create(guardian=SEED)
        assert request.guardian_id is None

    def test_the_seed_values_are_carried_verbatim_beside_a_reference(self) -> None:
        request = _create(guardian=SEED, guardian_id=GUARDIAN_ID)
        assert request.guardian is not None
        assert request.guardian.guardian_name == "Mary (free text)"
        assert request.guardian.guardian_phone == "0555-legacy"
        # And the reference is not overwritten by the presence of the pair.
        assert request.guardian_id == GUARDIAN_ID

    def test_two_requests_may_share_one_guardian(self) -> None:
        """A returning family: the second child references the guardian the
        operator selected. §18.6's one-guardian-to-many direction, seen from
        Admission — and no guardian row is created by either request."""
        first = _create(guardian_id=GUARDIAN_ID)
        second = _create(
            applicant=_applicant(first_name="Nour"), guardian_id=GUARDIAN_ID
        )
        assert first.guardian_id == second.guardian_id == GUARDIAN_ID
        assert first.id != second.id


# ---------------------------------------------------------------------------
# Admission is the consumer, never the owner (§18.6)
# ---------------------------------------------------------------------------
class TestNoGuardianOwnership:
    def test_the_aggregate_offers_no_guardian_write_command(self) -> None:
        """§18.6: "Admission may not write, update or delete a ``guardians``
        row through any admission route." §18.10 item 9 additionally leaves
        registering a guardian from inside the admission flow undecided, and
        ACT-27 field 7 says the act "must not add one"."""
        members = dir(AdmissionRequest)
        for forbidden in _FORBIDDEN_METHOD_FRAGMENTS:
            assert forbidden not in members, forbidden

    def test_no_member_name_suggests_a_guardian_write(self) -> None:
        for member in dir(AdmissionRequest):
            if member.startswith("__"):
                continue
            lowered = member.lower()
            if "guardian" not in lowered:
                continue
            # The only three guardian members: the seed VO, the reference, and
            # ACT-01's captured relationship — an attribute of the (student,
            # guardian) pair (§18.5), not of the guardian. None of the three
            # writes a ``guardians`` row, which is what this guard is for.
            assert member in {
                "guardian", "guardian_id", "guardian_relationship",
            }, member

    def test_setting_the_reference_creates_no_guardian_and_no_event(self) -> None:
        """The reference is a stored id. Naming a guardian on a request emits
        no ``GuardianRegistered`` and no ``GuardianLinkedToStudent`` — those
        four events belong to the Students BC (§18.8), and Admission does not
        publish them."""
        request = _create(guardian_id=GUARDIAN_ID)
        events = request.pull_events()
        assert len(events) == 1
        assert type(events[0]).__name__ == "AdmissionRequestCreated"
        for forbidden in (
            "GuardianRegistered",
            "GuardianUpdated",
            "GuardianLinkedToStudent",
            "GuardianUnlinkedFromStudent",
        ):
            assert type(events[0]).__name__ != forbidden


class TestNoFinancialOrFamilyField:
    """§18.7 in terms — the mandatory OD-8 guard at the domain layer. Family
    billing and the sibling discount stay NOT_DECIDED (OD-8, GD-12, E-14,
    GOV-10), so no field anticipates them, "not even a nullable column 'for
    later'"."""

    def test_no_forbidden_attribute_on_a_referencing_request(self) -> None:
        request = _create(guardian=SEED, guardian_id=GUARDIAN_ID)
        for attribute in vars(request):
            lowered = attribute.lower()
            for fragment in _FORBIDDEN_ATTRIBUTE_FRAGMENTS:
                assert fragment not in lowered, (attribute, fragment)

    def test_no_forbidden_member_on_the_class(self) -> None:
        for member in dir(AdmissionRequest):
            lowered = member.lower()
            for fragment in _FORBIDDEN_ATTRIBUTE_FRAGMENTS:
                assert fragment not in lowered, (member, fragment)

    def test_the_scan_would_catch_a_real_payer_field(self) -> None:
        """Negative control: the two guards above can fail."""
        hits = [f for f in _FORBIDDEN_ATTRIBUTE_FRAGMENTS if f in "is_payer"]
        assert hits == ["payer"]


# ---------------------------------------------------------------------------
# The lifecycle does not touch the reference (ADR-033 §19.4)
# ---------------------------------------------------------------------------
class TestTransitionsLeaveTheReferenceAlone:
    """``_transition`` assigns the status, the version, the timestamp and the
    history entry — and nothing else. The guardian reference is not part of
    the lifecycle, so no edge may set or clear it."""

    def test_queue_for_follow_up_preserves_it(self) -> None:
        request = _create(guardian_id=GUARDIAN_ID)
        request.queue_for_follow_up()
        assert request.status is AdmissionStatus.WAITING
        assert request.guardian_id == GUARDIAN_ID

    def test_scheduling_and_recording_a_contact_preserve_it(self) -> None:
        request = _create(guardian_id=GUARDIAN_ID)
        request.schedule_contact(next_follow_up_date=date(2026, 9, 1))
        assert request.guardian_id == GUARDIAN_ID
        request.record_contact(result="reached")
        assert request.guardian_id == GUARDIAN_ID

    def test_confirm_preserves_it(self) -> None:
        request = _create(guardian_id=GUARDIAN_ID)
        request.confirm()
        assert request.status is AdmissionStatus.CONFIRMED
        assert request.guardian_id == GUARDIAN_ID

    def test_defer_preserves_it(self) -> None:
        request = _create(guardian_id=GUARDIAN_ID)
        request.defer()
        assert request.status is AdmissionStatus.DEFERRED
        assert request.guardian_id == GUARDIAN_ID

    def test_decline_preserves_it(self) -> None:
        request = _create(guardian_id=GUARDIAN_ID)
        request.decline()
        assert request.status is AdmissionStatus.DECLINED
        assert request.guardian_id == GUARDIAN_ID

    def test_cancel_preserves_it(self) -> None:
        request = _create(guardian_id=GUARDIAN_ID)
        request.cancel(cancelled_by="user-1")
        assert request.status is AdmissionStatus.CANCELLED
        assert request.guardian_id == GUARDIAN_ID

    def test_enrolling_preserves_it_and_links_no_student_to_the_guardian(
        self,
    ) -> None:
        """Confirmation captures ``student_id`` and ``enrollment_id`` (§8).
        It does **not** produce a ``student_guardians`` row: that link is the
        Students BC's own write (§18.5), and Admission cannot make it."""
        request = _create(guardian_id=GUARDIAN_ID)
        request.confirm()
        request.request_enrollment(student_id="stu-1", enrollment_id="enr-1")
        assert request.status is AdmissionStatus.ENROLLED
        assert request.guardian_id == GUARDIAN_ID
        assert request.student_id == "stu-1"

    def test_a_request_without_a_reference_stays_without_one(self) -> None:
        request = _create()
        request.confirm()
        request.request_enrollment(student_id="stu-1", enrollment_id="enr-1")
        assert request.guardian_id is None

    def test_transitions_leave_the_seed_pair_alone_too(self) -> None:
        request = _create(guardian=SEED, guardian_id=GUARDIAN_ID)
        request.confirm()
        assert request.guardian == SEED
        assert request.guardian_id == GUARDIAN_ID


# ---------------------------------------------------------------------------
# The ratified event payloads (ADR-033 §7/§11, §19.6)
# ---------------------------------------------------------------------------
class TestEventPayloadsAreUnchanged:
    """ADR-037 §18.8 releases the guardian tokens for the **Students** BC's
    four events. Admission's payloads are ratified by ADR-033 §7 and its §11
    freeze is still in force, so they gain nothing here: the reference is
    stored, not announced."""

    def test_created_carries_no_guardian_id(self) -> None:
        created = _create(guardian_id=GUARDIAN_ID).pull_events()[0]
        assert not hasattr(created, "guardian_id")

    def test_created_still_carries_the_free_text_pair(self) -> None:
        created = _create(guardian=SEED, guardian_id=GUARDIAN_ID).pull_events()[0]
        assert created.guardian_name == "Mary (free text)"
        assert created.guardian_phone == "0555-legacy"

    def test_enrollment_requested_carries_no_guardian_id(self) -> None:
        request = _create(guardian=SEED, guardian_id=GUARDIAN_ID)
        request.confirm()
        request.pull_events()
        request.request_enrollment(student_id="stu-1", enrollment_id="enr-1")
        requested = next(
            e
            for e in request.pull_events()
            if type(e).__name__ == "EnrollmentRequested"
        )
        assert not hasattr(requested, "guardian_id")
        # The seed pair it always carried is untouched.
        assert requested.guardian_name == "Mary (free text)"
        assert requested.guardian_phone == "0555-legacy"

    def test_no_event_carries_a_financial_or_family_field(self) -> None:
        request = _create(guardian=SEED, guardian_id=GUARDIAN_ID)
        request.confirm()
        request.request_enrollment(student_id="stu-1", enrollment_id="enr-1")
        for event in request.pull_events():
            for attribute in vars(event):
                lowered = attribute.lower()
                for fragment in _FORBIDDEN_ATTRIBUTE_FRAGMENTS:
                    assert fragment not in lowered, (attribute, fragment)
