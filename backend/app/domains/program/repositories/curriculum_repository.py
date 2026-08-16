from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.program.entities.curriculum import Curriculum
from app.domains.program.identifiers import CurriculumId
from app.domains.shared.read_repository import IReadRepository


class CurriculumRepository(IReadRepository[Curriculum, CurriculumId], ABC):
    """Curriculum repository contract (ADR-044 Phase 1 Q1). Tenant-scoped,
    commit-free (UoW-owned), version-guarded, delete-guarded (a curriculum
    with levels → ConflictError → 409). Uniqueness is per-program
    (``uq_curriculum_code_per_program``)."""

    @abstractmethod
    def add(self, curriculum: Curriculum) -> None: ...

    @abstractmethod
    def update(self, curriculum: Curriculum) -> None: ...

    @abstractmethod
    def remove(self, curriculum: Curriculum) -> None: ...

    @abstractmethod
    def list_all(self) -> list[Curriculum]: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[Curriculum]: ...

    @abstractmethod
    def list_by_program(
        self, tenant_id: str, program_id: str,
    ) -> list[Curriculum]: ...

    @abstractmethod
    def get_by_code(
        self, tenant_id: str, program_id: str, code: str,
    ) -> Curriculum | None: ...

    @abstractmethod
    def exists_code(
        self, tenant_id: str, program_id: str, code: str,
    ) -> bool: ...
