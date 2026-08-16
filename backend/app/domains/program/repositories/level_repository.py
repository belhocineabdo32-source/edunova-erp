from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.program.entities.level import Level
from app.domains.program.identifiers import LevelId
from app.domains.shared.read_repository import IReadRepository


class LevelRepository(IReadRepository[Level, LevelId], ABC):
    """Level repository contract (ADR-044 Phase 1 Q2 — supersedes ADR-031
    §4.3/§5 program-owned level; governance: ADR-044 §11 Q2). Tenant-scoped
    (P3), commit-free (UoW-owned), version-guarded (P4), delete-guarded
    (referenced levels -> ConflictError -> 409). Uniqueness is per-curriculum
    (``uq_level_code_per_curriculum``)."""

    @abstractmethod
    def add(self, level: Level) -> None: ...

    @abstractmethod
    def update(self, level: Level) -> None: ...

    @abstractmethod
    def remove(self, level: Level) -> None: ...

    @abstractmethod
    def list_all(self) -> list[Level]: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[Level]: ...

    @abstractmethod
    def list_by_curriculum(
        self, tenant_id: str, curriculum_id: str,
    ) -> list[Level]: ...

    @abstractmethod
    def get_by_code(self, curriculum_id: str, code: str) -> Level | None: ...

    @abstractmethod
    def exists_code(self, curriculum_id: str, code: str) -> bool: ...
