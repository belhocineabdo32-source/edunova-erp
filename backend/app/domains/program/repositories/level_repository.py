from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.program.entities.level import Level
from app.domains.program.identifiers import LevelId
from app.domains.shared.read_repository import IReadRepository


class LevelRepository(IReadRepository[Level, LevelId], ABC):
    """Level repository contract (ADR-031 §4.3/§5). Tenant-scoped (P3),
    commit-free (UoW-owned), version-guarded (P4), delete-guarded (R-3:
    referenced levels -> ConflictError -> 409). Uniqueness is per-program
    (``uq_level_code_per_program`` — production invariant)."""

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
    def list_by_program(self, tenant_id: str, program_id: str) -> list[Level]: ...

    @abstractmethod
    def get_by_code(self, program_id: str, code: str) -> Level | None: ...

    @abstractmethod
    def exists_code(self, program_id: str, code: str) -> bool: ...