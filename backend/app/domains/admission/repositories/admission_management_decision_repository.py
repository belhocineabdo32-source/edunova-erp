from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.admission.entities.admission_management_decision import (
    AdmissionManagementDecision,
)
from app.domains.admission.identifiers import AdmissionManagementDecisionId
from app.domains.shared.read_repository import IReadRepository


class AdmissionManagementDecisionRepository(
    IReadRepository[AdmissionManagementDecision, AdmissionManagementDecisionId],
    ABC,
):
    """``admission_management_decisions`` contract — **ADR-033 §19.5
    (Amendment A1)**.

    Append-only by construction: this interface declares ``add`` and reads,
    and it declares **no ``update`` and no ``remove``**. ACT-21 field 12
    requires the decision be durable, attributed and preserved, and OD-1
    item 5 requires history is never silently deleted, so the absence here is
    the enforcement, not an oversight — a decision that was taken cannot be
    un-taken, and a changed mind is a NEW decision row.

    There is deliberately **no ``list_by_program_level``**. Aggregating
    decisions across a demand group is the shape a recommendation table would
    take, and §19.8 refuses that table; ACT-20 owns demand aggregation and
    remains blocked. Reads here answer one question only: what was decided
    about *this* request (ACT-21 field 8).

    Tenant-scoped (P3 — unscoped writes refused), commit-free (UoW owns the
    transaction), and un-versioned: the table has no ``version`` column
    because an append-only log is never concurrently modified (ADR-033 §11
    leaf precedent)."""

    @abstractmethod
    def add(self, decision: AdmissionManagementDecision) -> None: ...

    @abstractmethod
    def list_by_request(
        self, tenant_id: str, admission_request_id: str
    ) -> list[AdmissionManagementDecision]: ...
