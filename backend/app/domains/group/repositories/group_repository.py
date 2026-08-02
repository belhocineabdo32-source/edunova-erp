from abc import abstractmethod

from app.domains.group.entities.group import Group
from app.domains.shared.read_repository import IReadRepository
from app.domains.shared.repository import Repository


class GroupRepository(Repository["Group"], IReadRepository[Group, str]):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def add(self, group: Group) -> None: ...

    @abstractmethod
    def get_by_id(self, group_id: str) -> Group | None: ...

    @abstractmethod
    def exists_by_id(self, id: str) -> bool: ...

    @abstractmethod
    def update(self, group: Group) -> None: ...

    @abstractmethod
    def list_all(self) -> list[Group]: ...

    @abstractmethod
    def list_by_status(self, status: str) -> list[Group]: ...

    @abstractmethod
    def exists_by_name(self, name: str) -> bool: ...
