from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.assessment.entities.assessment import Assessment
from app.domains.assessment.identifiers import AssessmentId
from app.domains.shared.read_repository import IReadRepository


class AssessmentRepository(
    IReadRepository[Assessment, AssessmentId], ABC
):
    """AssessmentRepository contract (ADR-034 §5/§6/§11).

    Implementations must be tenant-scoped (P3 — ``_scoped()``; unscoped
    writes refused), commit-free (UoW-owned), version-guarded (P4 — UPDATE
    ... WHERE version = base -> ConflictError -> 409), and delete-guarded
    (ADR-034 §5.6 — raw COUNT over results/notes -> ConflictError -> 409;
    no delete command exists in the ratified surface)."""

    @abstractmethod
    def add(self, assessment: Assessment) -> None: ...

    @abstractmethod
    def update(self, assessment: Assessment) -> None: ...

    @abstractmethod
    def remove(self, assessment: Assessment) -> None: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[Assessment]: ...

    @abstractmethod
    def list_by_status(
        self, tenant_id: str, status: str
    ) -> list[Assessment]: ...

    @abstractmethod
    def list_by_group(
        self, tenant_id: str, group_id: str
    ) -> list[Assessment]: ...

    @abstractmethod
    def list_by_student(
        self, tenant_id: str, student_id: str
    ) -> list[Assessment]: ...
