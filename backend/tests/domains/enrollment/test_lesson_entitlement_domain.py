"""I-002 — LessonEntitlement domain tests.

Covers: entity creation, validation, invariants (ADR-046, ADR-047).
Standard paid-entitlement path only (SD-026-A/B/C).
"""

from __future__ import annotations

import pytest

from app.domains.enrollment.entities.lesson_entitlement import LessonEntitlement
from app.domains.enrollment.exceptions import InvalidEnrollmentStateError
from app.domains.shared.identifier import LessonEntitlementId

TENANT = "school-1"
ENROLLMENT_ID = "enr-1"


def _entitlement(**kw) -> LessonEntitlement:
    base = {
        "enrollment_id": ENROLLMENT_ID,
        "total_lessons": 8,
    }
    base.update(kw)
    return LessonEntitlement.create(**base)


class TestLessonEntitlementCreation:
    """ADR-046 §19 — Enrollment owns Lesson Entitlement."""

    def test_create_default(self) -> None:
        e = _entitlement()
        assert e.enrollment_id == ENROLLMENT_ID
        assert e.total_lessons == 8
        assert e.consumed_lessons == 0
        assert e.created_at is not None
        assert e.updated_at is not None

    def test_create_with_custom_id(self) -> None:
        custom_id = LessonEntitlementId("custom-id-1")
        e = _entitlement(entitlement_id=custom_id)
        assert str(e.id) == "custom-id-1"

    def test_create_with_different_total(self) -> None:
        e = _entitlement(total_lessons=12)
        assert e.total_lessons == 12

    def test_event_emitted_on_create(self) -> None:
        """Verify that creation records domain events (future use)."""
        e = _entitlement()
        # For I-002 minimum scope, no events are emitted on creation.
        # Events will be added when consumption/carry-over is implemented.
        assert len(e._events) == 0


class TestLessonEntitlementValidation:
    """Invariant: total_lessons must be positive."""

    def test_zero_total_lessons_rejected(self) -> None:
        with pytest.raises(InvalidEnrollmentStateError, match="total_lessons must be positive"):
            _entitlement(total_lessons=0)

    def test_negative_total_lessons_rejected(self) -> None:
        with pytest.raises(InvalidEnrollmentStateError, match="total_lessons must be positive"):
            _entitlement(total_lessons=-1)

    def test_one_total_lessons_accepted(self) -> None:
        e = _entitlement(total_lessons=1)
        assert e.total_lessons == 1


class TestLessonEntitlementIdentity:
    """SD-013 / SD-014 — entitlement scoped to subject enrollment."""

    def test_enrollment_id_stored(self) -> None:
        e = _entitlement(enrollment_id="enr-42")
        assert e.enrollment_id == "enr-42"

    def test_lesson_entitlement_id_is_unique_type(self) -> None:
        id1 = LessonEntitlementId("id-1")
        id2 = LessonEntitlementId("id-2")
        assert id1 != id2
        assert hash(id1) != hash(id2)

    def test_lesson_entitlement_id_equality(self) -> None:
        id1 = LessonEntitlementId("id-1")
        id2 = LessonEntitlementId("id-1")
        assert id1 == id2
        assert hash(id1) == hash(id2)
