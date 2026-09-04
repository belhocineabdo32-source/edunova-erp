from __future__ import annotations

from datetime import UTC, datetime

from app.domains.admission.entities.placement_result import PlacementResult
from app.domains.admission.identifiers import PlacementResultId


def row_to_placement_result(row) -> PlacementResult:
    result = PlacementResult(
        id=PlacementResultId(row["id"]),
        tenant_id=row["tenant_id"],
        placement_test_id=row["placement_test_id"],
        # Read back verbatim. Nothing here parses ``raw_outcome`` and nothing
        # re-computes ``recommended_level_id`` — §20.6 rules the recommendation
        # entered, never derived, and a mapper that "interpreted" either column
        # would be the first derivation in the tree.
        raw_outcome=row["raw_outcome"],
        recommended_level_id=row["recommended_level_id"],
        recorded_by=row["recorded_by"],
        recorded_at=row["recorded_at"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
    # ConcurrencyToken (P4) — restored for completeness because §20.6 tables the
    # column. No write path consumes it: the repository offers ``add`` and reads
    # only, so a recorded result is never revised (an override is recorded
    # beside it instead).
    result._version = row["version"]
    result._base_version = row["version"]
    return result


def placement_result_to_row(result: PlacementResult, *, tenant_id: str) -> dict:
    """Entity -> storage row. Zero-translation mapper (ADR-033 §12).

    Ten keys, matching the ten authorized columns of §20.6 item 3. There is no
    score, band, grade, threshold, weight or pass/fail key, and there never may
    be: those names are forbidden vocabulary (§20.8) and the values behind them
    would need the mapping §20.6 refuses to authorize."""
    now = datetime.now(UTC)
    return {
        "id": str(result.id),
        "tenant_id": tenant_id,
        "placement_test_id": result.placement_test_id,
        "raw_outcome": result.raw_outcome,
        "recommended_level_id": result.recommended_level_id,
        "recorded_by": result.recorded_by,
        "recorded_at": result.recorded_at,
        "version": result.version,
        "created_at": result.created_at or now,
        "updated_at": result.updated_at or now,
    }
