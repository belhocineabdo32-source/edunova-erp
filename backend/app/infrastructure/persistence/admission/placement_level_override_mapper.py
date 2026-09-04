from __future__ import annotations

from datetime import UTC, datetime

from app.domains.admission.entities.placement_level_override import (
    PlacementLevelOverride,
)
from app.domains.admission.identifiers import PlacementLevelOverrideId


def row_to_placement_level_override(row) -> PlacementLevelOverride:
    return PlacementLevelOverride(
        id=PlacementLevelOverrideId(row["id"]),
        tenant_id=row["tenant_id"],
        placement_result_id=row["placement_result_id"],
        overridden_to_level_id=row["overridden_to_level_id"],
        reason=row["reason"],
        decided_by=row["decided_by"],
        decided_at=row["decided_at"],
        created_at=row["created_at"],
    )


def placement_level_override_to_row(
    override: PlacementLevelOverride, *, tenant_id: str
) -> dict:
    """Entity -> storage row. Zero-translation mapper (ADR-033 §12).

    Eight keys, matching the eight authorized columns of §20.6 item 4 — and no
    ``version``, because the row has none (append-only, never concurrently
    modified).

    Notably absent: any key that would carry the recommendation. The override
    row records the level management chose and nothing about the level placement
    recommended, because §20.6 rules that an override "never rewrites
    ``recommended_level_id``; it is recorded *beside* it". A mapper that copied
    the recommendation here would make the two values look like a diff to
    reconcile, and reconciling them is the derivation this act may not write."""
    return {
        "id": str(override.id),
        "tenant_id": tenant_id,
        "placement_result_id": override.placement_result_id,
        "overridden_to_level_id": override.overridden_to_level_id,
        "reason": override.reason,
        "decided_by": override.decided_by,
        "decided_at": override.decided_at,
        "created_at": override.created_at or datetime.now(UTC),
    }
