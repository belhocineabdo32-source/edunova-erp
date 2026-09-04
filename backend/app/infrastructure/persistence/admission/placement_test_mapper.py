from __future__ import annotations

from datetime import UTC, datetime

from app.domains.admission.entities.placement_test import PlacementTest
from app.domains.admission.identifiers import PlacementTestId
from app.domains.admission.value_objects.placement_test_status import (
    PlacementTestStatus,
)


def row_to_placement_test(row) -> PlacementTest:
    test = PlacementTest(
        id=PlacementTestId(row["id"]),
        tenant_id=row["tenant_id"],
        admission_request_id=row["admission_request_id"],
        program_id=row["program_id"],
        # Recorded, never re-derived (§20.5 rule 2): the flag comes back off
        # this row and is NOT re-read from ``programs``. ``bool()`` because
        # sqlite hands booleans back as 0/1.
        requires_flag_at_scheduling=bool(row["requires_flag_at_scheduling"]),
        status=PlacementTestStatus(row["status"]),
        scheduled_date=row["scheduled_date"],
        created_by=row["created_by"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
    # ConcurrencyToken (P4): restore BOTH the current version and the base
    # version the row was read at (BCMP-002..006 mapper precedent).
    test._version = row["version"]
    test._base_version = row["version"]
    return test


def placement_test_to_row(test: PlacementTest, *, tenant_id: str) -> dict:
    """Aggregate -> storage row. Zero-translation mapper (ADR-033 §12):
    ``tenant_id`` is written from the scope, ``status`` is the
    ``placementteststatus`` label verbatim, and reference columns are identity
    only — no program name and no applicant field (R-2, R-4).

    Eleven keys, matching the eleven authorized columns of §20.6 item 2. A
    twelfth would be a column the amendment does not authorize; in particular
    there is no ``author``, no ``category``, no score, no band and no fee."""
    return {
        "id": str(test.id),
        "tenant_id": tenant_id,
        "admission_request_id": test.admission_request_id,
        "program_id": test.program_id,
        "requires_flag_at_scheduling": test.requires_flag_at_scheduling,
        "status": test.status.value,
        "scheduled_date": test.scheduled_date,
        "version": test.version,
        "created_at": test.created_at or datetime.now(UTC),
        "updated_at": test.updated_at or datetime.now(UTC),
        "created_by": test.created_by,
    }
