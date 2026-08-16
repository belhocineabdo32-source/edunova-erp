from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.program.entities.scope import Scope
from app.domains.program.identifiers import ScopeId
from app.domains.shared.read_repository import IReadRepository


class ScopeRepository(IReadRepository[Scope, ScopeId], ABC):
    """Scope repository contract (ADR-044 Phase 1 Q3). Tenant-scoped,
    commit-free (UoW-owned), version-guarded. Scopes have no children —
    no reference gate. Uniqueness is per-level (``uq_scope_code_per_level``)."""

    @abstractmethod
    def add(self, scope: Scope) -> None: ...

    @abstractmethod
    def update(self, scope: Scope) -> None: ...

    @abstractmethod
    def remove(self, scope: Scope) -> None: ...

    @abstractmethod
    def list_all(self) -> list[Scope]: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[Scope]: ...

    @abstractmethod
    def list_by_level(self, tenant_id: str, level_id: str) -> list[Scope]: ...

    @abstractmethod
    def get_by_code(self, level_id: str, code: str) -> Scope | None: ...

    @abstractmethod
    def exists_code(self, level_id: str, code: str) -> bool: ...
