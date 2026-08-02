from abc import ABC, abstractmethod

from app.domains.group.entities.group import Group
from app.domains.shared.identifier import GroupId
from app.domains.shared.read_repository import IReadRepository


class GroupRepository(IReadRepository[Group, GroupId], ABC):
    """Repository contract (ADR-030 §4/§5). Implementations must be
    tenant-scoped (P3), commit-free (UoW-owned), and version-guarded (P4)."""

    @abstractmethod
    def add(self, group: Group) -> None: ...

    @abstractmethod
    def update(self, group: Group) -> None: ...

    @abstractmethod
    def remove(self, group: Group) -> None: ...

    @abstractmethod
    def list_all(self) -> list[Group]: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[Group]: ...

    @abstractmethod
    def get_by_code(self, tenant_id: str, code: str) -> Group | None: ...

    @abstractmethod
    def exists_code(self, tenant_id: str, code: str) -> bool: ...
