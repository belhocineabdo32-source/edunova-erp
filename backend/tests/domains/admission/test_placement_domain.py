"""ACT-24 — placement test, result and level override: the domain layer.

ADR-033 §20.6 (Amendment A2) items 2-4 ratify three shapes and, more
importantly, rule out a whole class of code. The closing sentence of §20.6 is
what these tests exist to hold:

    "``recommended_level_id`` is chosen by whoever records the result,
    ``raw_outcome`` is free text beside it, and **no derivation logic may be
    written** — not a band table, not a threshold constant, not a mapping
    function, not a default."

So the tests below assert both directions: the entities record what they are
told (round-trip, guards, events), and they refuse to *compute* — there is no
mapping from ``raw_outcome`` to a level, no default level, no scoring anywhere,
and an override never touches the recommendation it stands beside.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from app.domains.admission.entities.placement_level_override import (
    PlacementLevelOverride,
)
from app.domains.admission.entities.placement_result import PlacementResult
from app.domains.admission.entities.placement_test import PlacementTest
from app.domains.admission.events.placement_level_overridden import (
    PlacementLevelOverridden,
)
from app.domains.admission.events.placement_test_completed import (
    PlacementTestCompleted,
)
from app.domains.admission.events.placement_test_scheduled import (
    PlacementTestScheduled,
)
from app.domains.admission.exceptions import (
    InvalidAdmissionConfigurationError,
    InvalidAdmissionStateError,
)
from app.domains.admission.value_objects.placement_test_status import (
    PlacementTestStatus,
)

TENANT = "school-a"
REQUEST = "req-1"
PROGRAM = "prog-1"
LEVEL_RECOMMENDED = "lvl-recommended"
LEVEL_OVERRIDE = "lvl-override"


def _schedule(**overrides) -> PlacementTest:
    kwargs = dict(
        tenant_id=TENANT,
        admission_request_id=REQUEST,
        program_id=PROGRAM,
        requires_flag_at_scheduling=True,
    )
    kwargs.update(overrides)
    return PlacementTest.schedule(**kwargs)


def _record(**overrides) -> PlacementResult:
    kwargs = dict(
        tenant_id=TENANT,
        placement_test_id="test-1",
        recommended_level_id=LEVEL_RECOMMENDED,
    )
    kwargs.update(overrides)
    return PlacementResult.record(**kwargs)


def _override(**overrides) -> PlacementLevelOverride:
    kwargs = dict(
        tenant_id=TENANT,
        placement_result_id="result-1",
        overridden_to_level_id=LEVEL_OVERRIDE,
    )
    kwargs.update(overrides)
    return PlacementLevelOverride.record(**kwargs)


class TestPlacementTestStatus:
    def test_exactly_three_states(self) -> None:
        """§20.6 — "three states, linear, no branch; a placement test is not a
        workflow". A fourth label would be vocabulary §20.8 does not release."""
        assert [s.value for s in PlacementTestStatus] == [
            "SCHEDULED",
            "COMPLETED",
            "CANCELLED",
        ]

    def test_no_rescheduled_or_retake_state(self) -> None:
        """``retake`` stays forbidden vocabulary (§20.8) and §20.10 item 1
        leaves retake semantics undecided, so no label anticipates one."""
        labels = {s.value for s in PlacementTestStatus}
        for forbidden in ("RESCHEDULED", "RETAKE", "REOPENED", "PENDING"):
            assert forbidden not in labels


class TestSchedulePlacementTest:
    def test_a_scheduled_test_starts_scheduled_at_version_one(self) -> None:
        test = _schedule()
        assert test.status is PlacementTestStatus.SCHEDULED
        assert test.version == 1
        assert test.tenant_id == TENANT
        assert test.admission_request_id == REQUEST
        assert test.program_id == PROGRAM

    def test_the_flag_is_recorded_as_given(self) -> None:
        """§20.5 rule 2 — the value actually used is stored, not re-derived.
        Both values are legal: a test on a program that does not require one is
        valid data (rule 4)."""
        assert _schedule(requires_flag_at_scheduling=True).requires_flag_at_scheduling is True
        assert _schedule(requires_flag_at_scheduling=False).requires_flag_at_scheduling is False

    def test_the_flag_must_be_a_bool_not_a_truthy_value(self) -> None:
        with pytest.raises(InvalidAdmissionConfigurationError):
            _schedule(requires_flag_at_scheduling="yes")

    def test_scheduled_date_is_optional_and_defaults_to_nothing(self) -> None:
        """§20.6 makes the column nullable. No date is invented — inventing
        "today" would assert a scheduling fact nobody stated."""
        assert _schedule().scheduled_date is None
        assert _schedule(scheduled_date=date(2026, 9, 1)).scheduled_date == date(
            2026, 9, 1
        )

    @pytest.mark.parametrize(
        "field", ["tenant_id", "admission_request_id", "program_id"]
    )
    def test_the_three_required_anchors_are_guarded(self, field) -> None:
        with pytest.raises(InvalidAdmissionConfigurationError):
            _schedule(**{field: ""})

    def test_scheduling_records_the_event(self) -> None:
        test = _schedule(scheduled_date=date(2026, 9, 1))
        [event] = test.pull_events()
        assert isinstance(event, PlacementTestScheduled)
        assert event.placement_test_id == str(test.id)
        assert event.tenant_id == TENANT
        assert event.admission_request_id == REQUEST
        assert event.requires_flag_at_scheduling is True

    def test_no_applicant_identity_is_copied_onto_the_test(self) -> None:
        """§20.6 — "the applicant identity is reached through the request,
        **never copied**". R-4 capture-only stands."""
        test = _schedule()
        for forbidden in (
            "first_name",
            "last_name",
            "email",
            "phone",
            "guardian_name",
            "guardian_phone",
            "student_id",
        ):
            assert not hasattr(test, forbidden)

    def test_the_test_carries_no_author_or_category(self) -> None:
        """§20.6 rules out both by name."""
        test = _schedule()
        assert not hasattr(test, "author")
        assert not hasattr(test, "category")


class TestCompletePlacementTest:
    def test_completing_moves_scheduled_to_completed_and_bumps_version(self) -> None:
        test = _schedule()
        test.pull_events()
        test.complete()
        assert test.status is PlacementTestStatus.COMPLETED
        assert test.version == 2
        [event] = test.pull_events()
        assert isinstance(event, PlacementTestCompleted)
        assert event.placement_test_id == str(test.id)

    def test_the_completion_event_carries_no_outcome_or_level(self) -> None:
        """Deliberate: the payload announces that a test finished, not what it
        concluded. A subscriber cannot act on a level it never receives."""
        test = _schedule()
        test.pull_events()
        test.complete()
        [event] = test.pull_events()
        assert not hasattr(event, "raw_outcome")
        assert not hasattr(event, "recommended_level_id")

    def test_completing_twice_is_an_invalid_state(self) -> None:
        test = _schedule()
        test.complete()
        with pytest.raises(InvalidAdmissionStateError):
            test.complete()

    def test_a_cancelled_test_cannot_be_completed(self) -> None:
        """§20.7 needs CANCELLED to be modelled as *not* COMPLETED: a cancelled
        test does not satisfy the gate, and it cannot be walked back into a
        state that would."""
        test = _schedule()
        test.cancel()
        assert test.status is PlacementTestStatus.CANCELLED
        with pytest.raises(InvalidAdmissionStateError):
            test.complete()


class TestRecordPlacementResult:
    def test_a_result_records_the_level_it_is_given(self) -> None:
        result = _record(raw_outcome="strong spoken French, weak writing")
        assert result.recommended_level_id == LEVEL_RECOMMENDED
        assert result.raw_outcome == "strong spoken French, weak writing"
        assert result.version == 1

    def test_the_recommended_level_is_required_with_no_default(self) -> None:
        """§20.6 forbids a default level explicitly. Absent means refused, not
        substituted."""
        with pytest.raises(InvalidAdmissionConfigurationError):
            _record(recommended_level_id="")

    def test_raw_outcome_is_optional_free_text(self) -> None:
        assert _record().raw_outcome is None
        assert _record(raw_outcome="  ").raw_outcome == "  "

    def test_raw_outcome_is_bounded_at_the_ratified_two_thousand(self) -> None:
        assert _record(raw_outcome="x" * 2000).raw_outcome is not None
        with pytest.raises(InvalidAdmissionConfigurationError):
            _record(raw_outcome="x" * 2001)

    def test_the_result_has_no_score_band_or_grade_attribute(self) -> None:
        """§20.6 — ``raw_outcome`` is "Not a score, not a grade, not a band";
        §20.8 keeps ``placement_score`` / ``placement_band`` /
        ``placement_grade`` forbidden and §20.10 item 2 leaves scoring
        undecided."""
        result = _record()
        for forbidden in (
            "score",
            "band",
            "grade",
            "mark",
            "points",
            "percentage",
            "threshold",
        ):
            assert not hasattr(result, forbidden)

    def test_no_method_derives_a_level_from_the_outcome(self) -> None:
        """The absence *is* the ruling. Nothing on the entity maps free text to
        a level, and nothing may be added that does."""
        names = dir(PlacementResult)
        for forbidden in (
            "derive_level",
            "derive_recommended_level",
            "compute_level",
            "map_outcome_to_level",
            "level_for_outcome",
            "score_to_level",
            "default_level",
        ):
            assert forbidden not in names

    def test_recording_a_result_touches_no_enrollment(self) -> None:
        """ACT-24 field 12 / E-1. The entity has no enrollment or group
        attribute, and no method that would apply the recommendation."""
        result = _record()
        for forbidden in (
            "enrollment_id",
            "group_id",
            "applied",
            "effective_level_id",
        ):
            assert not hasattr(result, forbidden)
        for forbidden in ("apply", "enroll", "promote", "assign_level"):
            assert forbidden not in dir(PlacementResult)


class TestPlacementLevelOverride:
    def test_an_override_records_the_level_management_chose(self) -> None:
        override = _override(reason="parent insists on the higher group")
        assert override.overridden_to_level_id == LEVEL_OVERRIDE
        assert override.reason == "parent insists on the higher group"
        assert override.decided_at is not None

    def test_the_override_is_not_an_aggregate_and_carries_no_version(self) -> None:
        """Append-only leaf (§11 precedent): nothing contends for a row that is
        only ever inserted, so there is no ConcurrencyToken to guard."""
        assert not hasattr(_override(), "version")

    def test_the_override_never_carries_the_recommendation(self) -> None:
        """§20.6 — "An override never rewrites ``recommended_level_id``; it is
        recorded *beside* it." Holding both on one row would make it a diff."""
        override = _override()
        assert not hasattr(override, "recommended_level_id")
        assert not hasattr(override, "previous_level_id")

    def test_the_overridden_level_is_required(self) -> None:
        with pytest.raises(InvalidAdmissionConfigurationError):
            _override(overridden_to_level_id="")

    def test_reason_is_optional_and_bounded(self) -> None:
        assert _override().reason is None
        with pytest.raises(InvalidAdmissionConfigurationError):
            _override(reason="x" * 2001)

    def test_overriding_to_the_recommended_level_is_permitted(self) -> None:
        """Rejecting it would require comparing the two levels, which means
        reading the recommendation to judge the override — a derivation §20.6
        does not authorize. Recording the same level is honest data."""
        override = _override(overridden_to_level_id=LEVEL_RECOMMENDED)
        assert override.overridden_to_level_id == LEVEL_RECOMMENDED

    def test_the_override_executes_nothing(self) -> None:
        """Field 14 / E-1: no enrollment, no group, no application step."""
        override = _override()
        for forbidden in ("enrollment_id", "group_id", "applied"):
            assert not hasattr(override, forbidden)
        for forbidden in ("apply", "enroll", "execute"):
            assert forbidden not in dir(PlacementLevelOverride)

    def test_the_event_carries_the_chosen_level_and_not_the_recommendation(
        self,
    ) -> None:
        override = _override()
        event = PlacementLevelOverridden(
            aggregate_id=override.placement_result_id,
            aggregate_type="PlacementResult",
            placement_level_override_id=str(override.id),
            tenant_id=TENANT,
            placement_result_id=override.placement_result_id,
            overridden_to_level_id=override.overridden_to_level_id,
            decided_at=override.decided_at or datetime.now(UTC),
        )
        assert event.overridden_to_level_id == LEVEL_OVERRIDE
        assert not hasattr(event, "recommended_level_id")
        assert not hasattr(event, "reason")
