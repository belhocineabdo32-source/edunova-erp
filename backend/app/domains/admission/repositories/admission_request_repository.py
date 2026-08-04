from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.identifiers import AdmissionRequestId
from app.domains.shared.read_repository import IReadRepository


class AdmissionRequestRepository(
    IReadRepository[AdmissionRequest, AdmissionRequestId], ABC
):
    """AdmissionRequest repository contract (ADR-033 §5/§6/§11).

    Implementations must be tenant-scoped (P3 — ``_scoped()``; unscoped
    writes refused), commit-free (UoW-owned), version-guarded (P4 — UPDATE
    ... WHERE version = base -> ConflictError -> 409), and delete-guarded
    (ADR-033 §5.5 — referenced by ``admission_notes`` -> ConflictError
    -> 409)."""

    @abstractmethod
    def add(self, request: AdmissionRequest) -> None: ...

    @abstractmethod
    def update(self, request: AdmissionRequest) -> None: ...

    @abstractmethod
    def remove(self, request: AdmissionRequest) -> None: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[AdmissionRequest]: ...