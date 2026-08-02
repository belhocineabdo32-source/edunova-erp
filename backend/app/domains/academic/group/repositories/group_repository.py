from abc import abstractmethod

from app.domains.academic.group.entities.group import Group
from app.domains.academic.group.value_objects.group_code import GroupCode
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
    def get_by_code(self, code: GroupCode) -> Group | None: ...

    @abstractmethod
    def exists_by_code(self, code: GroupCode) -> bool: ...

    @abstractmethod
    def update(self, group: Group) -> None: ...

    @abstractmethod
    def list_by_program(self, program_id: str) -> list[Group]: ...

    @abstractmethod
    def list_by_level(self, level_id: str) -> list[Group]: ...

    @abstractmethod
    def list_by_teacher(self, teacher_id: str) -> list[Group]: ...

    @abstractmethod
    def list_by_status(self, status: str) -> list[Group]: ...

    @abstractmethod
    def list_with_available_capacity(self) -> list[Group]: ...

    @abstractmethod
    def check_teacher_schedule_conflict(
        self, teacher_id: str, days: list[str], start_time: str, end_time: str
    ) -> bool: ...
