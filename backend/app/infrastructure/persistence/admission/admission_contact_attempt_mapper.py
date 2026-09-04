from __future__ import annotations

from app.domains.admission.entities.admission_contact_attempt import (
    AdmissionContactAttempt,
)
from app.domains.admission.identifiers import AdmissionContactAttemptId


def row_to_contact_attempt(row) -> AdmissionContactAttempt:
    return AdmissionContactAttempt(
        id=AdmissionContactAttemptId(row["id"]),
        tenant_id=row["tenant_id"],
        admission_request_id=row["admission_request_id"],
        attempted_at=row["attempted_at"],
        attempted_by=row["attempted_by"],
        result=row["result"],
        notes=row["notes"],
        next_follow_up_date=row["next_follow_up_date"],
    )


def contact_attempt_to_row(
    attempt: AdmissionContactAttempt, *, tenant_id: str
) -> dict:
    """Zero-translation mapper (ADR-033 §12/§19.5) — the attempt's tenant is
    written from the aggregate's tenant; every other column is the BR-105/109
    field verbatim. Eight keys, matching the eight authorized columns: a
    ninth key would be a field §19.5 does not authorize."""
    return {
        "id": str(attempt.id),
        "tenant_id": tenant_id,
        "admission_request_id": attempt.admission_request_id,
        "attempted_at": attempt.attempted_at,
        "attempted_by": attempt.attempted_by,
        "result": attempt.result,
        "notes": attempt.notes,
        "next_follow_up_date": attempt.next_follow_up_date,
    }
