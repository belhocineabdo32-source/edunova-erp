from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.admission.entities.admission_contact_attempt import (
    AdmissionContactAttempt,
)
from app.domains.admission.identifiers import AdmissionContactAttemptId
from app.domains.shared.read_repository import IReadRepository


class AdmissionContactAttemptRepository(
    IReadRepository[AdmissionContactAttempt, AdmissionContactAttemptId],
    ABC,
):
    """``admission_contact_attempts`` contract — **ADR-033 §19.5
    (Amendment A1)**, the withdrawn §11 refusal.

    Append-only by construction: this interface declares ``add`` and reads,
    and it declares **no ``update`` and no ``remove``**. §19.5 marks the
    table append-only and OD-1 item 5 requires that history is never
    silently deleted, so the absence here is the enforcement, not an
    oversight — an attempt that was made cannot be un-made, and a changed
    follow-up date is a NEW attempt (§19.5).

    Tenant-scoped (P3 — unscoped writes refused), commit-free (UoW owns the
    transaction), and un-versioned: the table has no ``version`` column
    because an append-only log is never concurrently modified (ADR-033 §11
    leaf precedent)."""

    @abstractmethod
    def add(self, attempt: AdmissionContactAttempt) -> None: ...

    @abstractmethod
    def list_by_request(
        self, tenant_id: str, admission_request_id: str
    ) -> list[AdmissionContactAttempt]: ...
