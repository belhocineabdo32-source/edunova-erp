from __future__ import annotations

from app.domains.admission.entities.admission_request_status_history_entry import (
    AdmissionRequestStatusHistoryEntry,
)
from app.domains.admission.identifiers import AdmissionRequestStatusHistoryEntryId
from app.domains.admission.value_objects.admission_status import AdmissionStatus


def row_to_status_history_entry(row) -> AdmissionRequestStatusHistoryEntry:
    return AdmissionRequestStatusHistoryEntry(
        id=AdmissionRequestStatusHistoryEntryId(row["id"]),
        tenant_id=row["tenant_id"],
        admission_request_id=row["admission_request_id"],
        from_status=(
            AdmissionStatus(row["from_status"])
            if row["from_status"] is not None
            else None
        ),
        to_status=AdmissionStatus(row["to_status"]),
        changed_by=row["changed_by"],
        changed_at=row["changed_at"],
        reason=row["reason"],
    )


def status_history_entry_to_row(
    entry: AdmissionRequestStatusHistoryEntry, *, tenant_id: str
) -> dict:
    """Zero-translation mapper (ADR-033 §12/§19.5) — the record's tenant is
    written from the aggregate's tenant; the status tokens are the
    ``admissionstatus`` names verbatim."""
    return {
        "id": str(entry.id),
        "tenant_id": tenant_id,
        "admission_request_id": entry.admission_request_id,
        "from_status": (
            entry.from_status.value if entry.from_status is not None else None
        ),
        "to_status": entry.to_status.value,
        "changed_by": entry.changed_by,
        "changed_at": entry.changed_at,
        "reason": entry.reason,
    }
