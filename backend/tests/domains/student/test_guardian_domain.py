"""ACT-26 — Guardian domain tests (**ADR-037 §18, Amendment A1**).

Covers the two aggregates §18.5 authorizes and, just as deliberately, the
shapes it forbids: no guardian lifecycle, no uniqueness or matching rule in
the aggregate (§18.10 item 1), no ranking on the link (§18.10 item 4), no
financial surface anywhere (§18.7 — OD-8 in terms), the independence of
``full_name_ar`` (P-07), the eventless in-place ``relationship`` correction,
and the fact that unlinking touches no person (§18.10 item 2).
"""

from __future__ import annotations

import pytest

from app.domains.shared.exceptions import ValidationError
from app.domains.student.entities.guardian import Guardian
from app.domains.student.entities.student_guardian import StudentGuardian
from app.domains.student.value_objects.guardian_relationship import (
    GuardianRelationship,
)

TENANT = "school-1"


def _guardian(**overrides) -> Guardian:
    kwargs = {"tenant_id": TENANT, "full_name": "Mary Byron"}
    kwargs.update(overrides)
    return Guardian.register(**kwargs)


def _link(**overrides) -> StudentGuardian:
    kwargs = {
        "tenant_id": TENANT,
        "student_id": "stu-1",
        "guardian_id": "grd-1",
        "relationship": GuardianRelationship.MOTHER,
    }
    kwargs.update(overrides)
    return StudentGuardian.link(**kwargs)


class TestGuardianRegistration:
    def test_register_sets_version_one_and_records_the_event(self) -> None:
        guardian = _guardian(full_name_ar="ماري", phone="+213-555")
        assert guardian.tenant_id == TENANT
        assert guardian.full_name == "Mary Byron"
        assert guardian.full_name_ar == "ماري"
        assert guardian.phone == "+213-555"
        assert guardian.version == 1
        assert guardian.created_at is not None
        assert guardian.updated_at is not None
        events = guardian.pull_events()
        assert [type(e).__name__ for e in events] == ["GuardianRegistered"]
        assert events[0].tenant_id == TENANT
        assert events[0].guardian_id == str(guardian.id)

    def test_tenant_and_name_are_required(self) -> None:
        with pytest.raises(ValidationError):
            _guardian(tenant_id="")
        with pytest.raises(ValidationError):
            _guardian(full_name="")

    def test_arabic_name_and_phone_are_optional_and_never_derived(self) -> None:
        """§18.5 / P-07 — ``full_name_ar`` is independent: a missing Arabic
        name stays an explicit NULL and is never transliterated from
        ``full_name``."""
        guardian = _guardian()
        assert guardian.full_name_ar is None
        assert guardian.phone is None

    def test_two_guardians_may_share_a_name_and_a_phone(self) -> None:
        """§18.5 — "Two guardians may share a name and a phone. A uniqueness
        rule here would be an invented deduplication policy (§18.10 item 1)."
        The aggregate holds no matching rule, so this is two people."""
        first = _guardian(phone="+213-555")
        second = _guardian(phone="+213-555")
        assert first.id != second.id
        assert first.full_name == second.full_name
        assert first.phone == second.phone


class TestGuardianUpdate:
    def test_update_bumps_version_and_records_the_event(self) -> None:
        guardian = _guardian()
        guardian.pull_events()
        guardian.update(full_name="Mary Somerville")
        assert guardian.full_name == "Mary Somerville"
        assert guardian.version == 2
        events = guardian.pull_events()
        assert [type(e).__name__ for e in events] == ["GuardianUpdated"]
        assert events[0].full_name == "Mary Somerville"

    def test_omitted_fields_are_unchanged(self) -> None:
        guardian = _guardian(full_name_ar="ماري", phone="+213-555")
        guardian.update(phone="+213-777")
        assert guardian.phone == "+213-777"
        assert guardian.full_name == "Mary Byron"
        assert guardian.full_name_ar == "ماري"

    def test_editing_one_name_never_touches_the_other(self) -> None:
        """P-07 (§18.5) — neither name is derived from the other, in either
        direction."""
        guardian = _guardian(full_name_ar="ماري")
        guardian.update(full_name="Mary Somerville")
        assert guardian.full_name_ar == "ماري"
        guardian.update(full_name_ar="ماري سومرفيل")
        assert guardian.full_name == "Mary Somerville"

    def test_update_rejects_an_empty_name(self) -> None:
        guardian = _guardian()
        with pytest.raises(ValidationError):
            guardian.update(full_name="")

    def test_guardian_has_no_lifecycle_and_no_delete(self) -> None:
        """§18.5 — a guardian has no ``status``/``is_active``; §18.10 item 2
        leaves deletion undecided, so no aggregate edge may offer one."""
        guardian = _guardian()
        for forbidden in (
            "status",
            "is_active",
            "deactivate",
            "activate",
            "archive",
            "delete",
            "remove",
            "merge",
        ):
            assert not hasattr(guardian, forbidden), forbidden


class TestGuardianRelationshipEnum:
    def test_three_labels_and_nothing_else(self) -> None:
        """§18.5 — "three labels; nothing else may be added to the type under
        this authorization"; Product Truth §4 verbatim (R-8)."""
        assert [m.value for m in GuardianRelationship] == [
            "FATHER",
            "MOTHER",
            "OTHER",
        ]

    def test_no_label_is_a_rank(self) -> None:
        """§18.10 item 4 leaves a primary guardian undecided, so no label may
        stand in for one."""
        labels = {m.value for m in GuardianRelationship}
        assert not (
            labels
            & {"PRIMARY", "SECONDARY", "EMERGENCY", "GUARDIAN", "PAYER"}
        )


class TestStudentGuardianLink:
    def test_link_records_the_event_at_version_one(self) -> None:
        link = _link(created_by="user-1")
        assert link.tenant_id == TENANT
        assert link.student_id == "stu-1"
        assert link.guardian_id == "grd-1"
        assert link.relationship is GuardianRelationship.MOTHER
        assert link.created_by == "user-1"
        assert link.version == 1
        events = link.pull_events()
        assert [type(e).__name__ for e in events] == ["GuardianLinkedToStudent"]
        assert events[0].relationship == "MOTHER"
        assert events[0].tenant_id == TENANT

    def test_both_sides_and_the_tenant_are_required(self) -> None:
        with pytest.raises(ValidationError):
            _link(tenant_id="")
        with pytest.raises(ValidationError):
            _link(student_id="")
        with pytest.raises(ValidationError):
            _link(guardian_id="")


    def test_relationship_correction_bumps_version_and_is_eventless(
        self,
    ) -> None:
        """§18.5 — "a mis-entered ``relationship`` is corrected by UPDATE, so
        P4 applies". §18.8 releases four events and a
        ``GuardianRelationshipChanged`` is not one of them, so the correction
        publishes nothing."""
        link = _link()
        link.pull_events()
        link.change_relationship(GuardianRelationship.OTHER)
        assert link.relationship is GuardianRelationship.OTHER
        assert link.version == 2
        assert link.pull_events() == []

    def test_unlink_records_the_event_and_names_both_sides(self) -> None:
        link = _link()
        link.pull_events()
        link.unlink()
        events = link.pull_events()
        assert [type(e).__name__ for e in events] == [
            "GuardianUnlinkedFromStudent"
        ]
        assert events[0].student_id == "stu-1"
        assert events[0].guardian_id == "grd-1"
        assert events[0].tenant_id == TENANT

    def test_unlink_removes_no_person(self) -> None:
        """§18.10 item 2 — "no cascade from ``students``, no orphan cleanup. An
        unlinked guardian row is retained." The aggregate exposes no edge that
        could remove one, and ``unlink`` leaves the link's own fields intact
        for the repository to key its DELETE on."""
        link = _link()
        link.unlink()
        assert link.guardian_id == "grd-1"
        assert link.student_id == "stu-1"
        assert not hasattr(link, "delete_guardian")
        assert not hasattr(link, "cascade")


class TestRatifiedFieldSets:
    """§18.5's "and nothing else", asserted field by field."""

    def test_guardian_carries_exactly_the_authorized_fields(self) -> None:
        guardian = _guardian()
        assert set(vars(guardian)) == {
            "id",
            "tenant_id",
            "full_name",
            "full_name_ar",
            "phone",
            "created_at",
            "updated_at",
            "_events",
            "_version",
            "_base_version",
        }

    def test_link_carries_exactly_the_authorized_fields(self) -> None:
        link = _link()
        assert set(vars(link)) == {
            "id",
            "tenant_id",
            "student_id",
            "guardian_id",
            "relationship",
            "created_by",
            "created_at",
            "updated_at",
            "_events",
            "_version",
            "_base_version",
        }

    def test_no_email_on_the_guardian(self) -> None:
        """R-9 — "no guardian machinery (email etc.)" names it."""
        assert not hasattr(_guardian(), "email")

    def test_no_ranking_or_pickup_flag_on_the_link(self) -> None:
        """§18.10 item 4 — primary guardian, emergency contact and pickup
        authority are all undecided."""
        link = _link()
        for forbidden in (
            "is_primary",
            "is_emergency_contact",
            "can_pick_up",
            "custody_status",
            "ordinal",
            "position",
            "rank",
        ):
            assert not hasattr(link, forbidden), forbidden

    def test_no_financial_field_on_either_aggregate(self) -> None:
        """**§18.7 — OD-8 in terms.** "No ``payer_id``, ``is_payer``,
        ``payer_type``, ``billing_*``, ``account_*``, ``balance`` or
        ``discount_*``", and not even nullable "for later". §18.7 discharges
        §16.2 blocker 1 only: family billing and the sibling discount stay
        NOT_DECIDED (GD-12, E-14, OD-8, GOV-10)."""
        forbidden = (
            "payer_id",
            "is_payer",
            "payer_type",
            "payer",
            "billing_id",
            "billing_account",
            "account_id",
            "account_number",
            "balance",
            "discount_id",
            "discount_percent",
            "family_id",
            "household",
            "household_id",
            "invoice_id",
        )
        for aggregate in (_guardian(), _link()):
            for name in forbidden:
                assert not hasattr(aggregate, name), (
                    f"{type(aggregate).__name__}.{name} — forbidden by "
                    "ADR-037 §18.7"
                )

    def test_no_sibling_or_family_object_exists(self) -> None:
        """§18.6 — siblings are a read over ``student_guardians``. §18.8 keeps
        ``Sibling*``, ``family*`` and ``household`` forbidden as names."""
        import app.domains.student.entities as entities

        assert not [
            name
            for name in dir(entities)
            if name.startswith(("Sibling", "Family", "Household", "Parent"))
        ]
