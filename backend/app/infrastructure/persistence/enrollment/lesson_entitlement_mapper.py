"""Lesson Entitlement persistence mapping — ADR-046 (RATIFIED), I-002.

Domain <-> storage mapping for the LessonEntitlement aggregate.
No status translation needed — the entity uses plain integer counters.
"""

from datetime import UTC, datetime

from sqlalchemy.engine import RowMapping

from app.domains.enrollment.entities.lesson_entitlement import LessonEntitlement
from app.domains.shared.identifier import LessonEntitlementId


def entitlement_to_row(
    entitlement: LessonEntitlement, tenant_id: str,
) -> dict:
    return {
        "id": str(entitlement.id),
        "tenant_id": tenant_id,
        "enrollment_id": entitlement.enrollment_id,
        "total_lessons": entitlement.total_lessons,
        "consumed_lessons": entitlement.consumed_lessons,
        "version": entitlement._version,
        "created_at": entitlement.created_at or datetime.now(UTC),
        "updated_at": entitlement.updated_at or datetime.now(UTC),
    }


def row_to_entitlement(row: RowMapping) -> LessonEntitlement:
    entitlement = LessonEntitlement(
        id=LessonEntitlementId(row["id"]),
        enrollment_id=row["enrollment_id"],
        total_lessons=row["total_lessons"],
        consumed_lessons=row["consumed_lessons"],
        created_at=row.get("created_at"),
        updated_at=row.get("updated_at"),
    )
    # Set version directly on the aggregate root (ADR-029 §9 precedent).
    object.__setattr__(entitlement, "_version", row["version"])
    return entitlement
