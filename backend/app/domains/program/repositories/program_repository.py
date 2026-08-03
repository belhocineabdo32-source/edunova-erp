from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.program.entities.program import Program
from app.domains.shared.identifier import ProgramId
from app.domains.shared.read_repository import IReadRepository


class ProgramRepository(IReadRepository[Program, ProgramId], ABC):
    """Program repository contract (ADR-031 §4.2/§13). Implementations must
    be tenant-scoped (P3), commit-free (UoW-owned), version-guarded (P4), and
    delete-guarded (R-3: referenced programs -> ConflictError -> 409)."""

    @abstractmethod
    def add(self, program: Program) -> None: ...

    @abstractmethod
    def update(self, program: Program) -> None: ...

    @abstractmethod
    def remove(self, program: Program) -> None: ...

    @abstractmethod
    def list_all(self) -> list[Program]: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[Program]: ...

    @abstractmethod
    def get_by_code(self, tenant_id: str, code: str) -> Program | None: ...

    @abstractmethod
    def exists_code(self, tenant_id: str, code: str) -> bool: ...