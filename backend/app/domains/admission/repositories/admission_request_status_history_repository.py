from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.admission.entities.admission_request_status_history_entry import (
    AdmissionRequestStatusHistoryEntry,
)
from app.domains.admission.identifiers import AdmissionRequestStatusHistoryEntryId
from app.domains.shared.read_repository import IReadRepository


class AdmissionRequestStatusHistoryRepository(
    IReadRepository[
        AdmissionRequestStatusHistoryEntry, AdmissionRequestStatusHistoryEntryId
    ],
    ABC,
):
    """``admission_request_status_history`` contract — **ADR-033 §19.5
    (Amendment A1)**.

    Append-only by construction: this interface declares ``add`` and reads,
    and it declares **no ``update`` and no ``remove``**. That is the whole
    point — OD-1 item 5 requires that history is never silently deleted, and
    §19.5 states that no UPDATE and no DELETE path may exist at *any* layer,
    so the absence here is the enforcement, not an oversight.

    Tenant-scoped (P3 — unscoped writes refused), commit-free (UoW owns the
    transaction), and un-versioned: the table has no ``version`` column
    because an append-only log is never concurrently modified (ADR-033 §11
    leaf precedent)."""

    @abstractmethod
    def add(self, entry: AdmissionRequestStatusHistoryEntry) -> None: ...

    @abstractmethod
    def list_by_request(
        self, tenant_id: str, admission_request_id: str
    ) -> list[AdmissionRequestStatusHistoryEntry]: ...
