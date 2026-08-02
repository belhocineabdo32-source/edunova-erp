from abc import abstractmethod
from datetime import date

from app.domains.scheduling.entities.schedule import Schedule
from app.domains.scheduling.entities.session import Session
from app.domains.shared.read_repository import IReadRepository
from app.domains.shared.repository import Repository


class ScheduleRepository(Repository["Schedule"], IReadRepository[Schedule, str]):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def add(self, schedule: Schedule) -> None: ...

    @abstractmethod
    def get_by_id(self, schedule_id: str) -> Schedule | None: ...

    @abstractmethod
    def exists_by_id(self, id: str) -> bool: ...

    @abstractmethod
    def get_by_group(self, group_id: str) -> Schedule | None: ...

    @abstractmethod
    def update(self, schedule: Schedule) -> None: ...

    @abstractmethod
    def list_sessions_by_group(self, group_id: str) -> list[Session]: ...

    @abstractmethod
    def list_sessions_by_date(self, target_date: date) -> list[Session]: ...

    @abstractmethod
    def list_sessions_by_teacher(self, teacher_id: str) -> list[Session]: ...

    @abstractmethod
    def list_upcoming_sessions(self, group_id: str) -> list[Session]: ...

    @abstractmethod
    def check_room_availability(
        self, room: str, target_date: date, start_time: str, end_time: str
    ) -> bool: ...
