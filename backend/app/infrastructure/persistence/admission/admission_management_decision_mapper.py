from __future__ import annotations

from app.domains.admission.entities.admission_management_decision import (
    AdmissionManagementDecision,
)
from app.domains.admission.identifiers import AdmissionManagementDecisionId
from app.domains.admission.value_objects.admission_management_decision_value import (
    AdmissionManagementDecisionValue,
)


def row_to_management_decision(row) -> AdmissionManagementDecision:
    return AdmissionManagementDecision(
        id=AdmissionManagementDecisionId(row["id"]),
        tenant_id=row["tenant_id"],
        admission_request_id=row["admission_request_id"],
        # The column is a VARCHAR (no new PG enum — §19.5 authorizes only the
        # ``admissionstatus`` extension), so the six-value vocabulary is
        # re-asserted here on the way back in.
        decision=AdmissionManagementDecisionValue(row["decision"]),
        decided_by=row["decided_by"],
        decided_at=row["decided_at"],
        rationale=row["rationale"],
        program_id=row["program_id"],
        level_id=row["level_id"],
        pending_demand_count=row["pending_demand_count"],
    )


def management_decision_to_row(
    decision: AdmissionManagementDecision, *, tenant_id: str
) -> dict:
    """Zero-translation mapper (ADR-033 §12/§19.5) — the decision's tenant is
    written from the scope; every other column is the §19.5 field verbatim.
    Ten keys, matching the ten authorized columns: an eleventh key would be a
    field §19.5 does not authorize — and specifically, there is no
    ``recommendation_id``, because §19.8 refuses that table (ACT-21 field 13).
    """
    return {
        "id": str(decision.id),
        "tenant_id": tenant_id,
        "admission_request_id": decision.admission_request_id,
        "decision": decision.decision.value,
        "decided_by": decision.decided_by,
        "decided_at": decision.decided_at,
        "rationale": decision.rationale,
        "program_id": decision.program_id,
        "level_id": decision.level_id,
        "pending_demand_count": decision.pending_demand_count,
    }
