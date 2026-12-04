from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domains.enrollment.exceptions import InvalidEnrollmentStateError
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.identifier import LessonEntitlementId


@dataclass(kw_only=True)
class LessonEntitlement(AggregateRoot[LessonEntitlementId]):
    """Lesson Entitlement — ADR-046 (RATIFIED), ADR-047 (RATIFIED).

    Enrollment BC owns Lesson Entitlement and its lifecycle (ADR-046 §19).
    This entity represents the student's right to attend a specific number
    of lessons for a subject enrollment.

    **I-002 scope (minimum):**
    - Standard paid-entitlement path only (ADR-047 SD-026-A/B/C)
    - No attendance consumption (SD-015 deferred)
    - No group/subject change transfer (SD-031/SD-033 deferred)
    - No carry-over (SD-022/SD-023 deferred)

    **I-003 scope:**
    - consume_lesson(): increment consumed_lessons (PRESENT/LATE)
    - release_lesson(): decrement consumed_lessons (EXCUSED/ABSENT correction)
    - consumed_lessons bounded by 0 <= consumed <= total (technical guard)

    **Ownership boundary (ADR-046 §12):**
    - Enrollment owns: entitlement lifecycle, scope, balance, truth
    - Finance owns: monetary truth (payment confirms financial basis)
    - Group owns: configuration inputs (session count for offering/period)

    **Entitlement creation rule (ADR-047 R-1, R-2):**
    The entitlement count for a standard paid subject enrollment is
    determined using the applicable Group session-configuration input
    for the relevant offering/period. Enrollment owns and applies the
    entitlement-creation rule. Group provides configuration inputs.
    Finance establishes authoritative financial facts.

    **SD-013 / SD-014:** Entitlement is scoped to the relevant subject
    enrollment, per-subject, not student-global.
    """

    enrollment_id: str
    total_lessons: int
    consumed_lessons: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @staticmethod
    def create(
        *,
        enrollment_id: str,
        total_lessons: int,
        entitlement_id: LessonEntitlementId | None = None,
    ) -> LessonEntitlement:
        """Create a lesson entitlement (I-002 standard paid-entitlement path).

        ``total_lessons`` is the session count resolved from the applicable
        Group session-configuration input for the relevant offering/period
        (ADR-047 R-1). The entitlement-creation rule is owned and applied
        by Enrollment (ADR-047 R-2).

        ``enrollment_id`` is the subject-enrollment correlation identity
        (SD-013, SD-014).
        """
        if total_lessons <= 0:
            raise InvalidEnrollmentStateError(
                f"total_lessons must be positive, got {total_lessons}"
            )
        now = datetime.now(UTC)
        entitlement = LessonEntitlement(
            id=entitlement_id or LessonEntitlementId(str(uuid.uuid4())),
            enrollment_id=enrollment_id,
            total_lessons=total_lessons,
            consumed_lessons=0,
            created_at=now,
            updated_at=now,
        )
        return entitlement

    def consume_lesson(self) -> None:
        """Consume one lesson entitlement (I-003).

        Called when an attendance fact carries a CONSUMING status
        (PRESENT or LATE) that was not previously applied.

        Increments consumed_lessons and the aggregate version for
        optimistic concurrency (ADR-029 §9 precedent).

        Technical guard: consumed_lessons must not exceed total_lessons.
        This is a RECOMMENDED invariant per the I-003 Technical Plan,
        not a new governance decision.
        """
        if self.consumed_lessons >= self.total_lessons:
            raise InvalidEnrollmentStateError(
                f"Cannot consume: consumed_lessons ({self.consumed_lessons}) "
                f"would exceed total_lessons ({self.total_lessons})"
            )
        self.consumed_lessons += 1
        self._increment_version()
        self.updated_at = datetime.now(UTC)

    def release_lesson(self) -> None:
        """Release one lesson entitlement (I-003).

        Called when an attendance correction changes from a CONSUMING
        status (PRESENT/LATE) to a NON-CONSUMING status (EXCUSED/ABSENT),
        restoring the previously consumed entitlement.

        Decrements consumed_lessons and increments the aggregate version
        for optimistic concurrency.

        Technical guard: consumed_lessons must not go below 0.
        """
        if self.consumed_lessons <= 0:
            raise InvalidEnrollmentStateError(
                f"Cannot release: consumed_lessons ({self.consumed_lessons}) "
                f"is already 0"
            )
        self.consumed_lessons -= 1
        self._increment_version()
        self.updated_at = datetime.now(UTC)
