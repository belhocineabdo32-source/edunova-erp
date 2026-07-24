from abc import ABC, abstractmethod
from datetime import date

from app.domains.scheduling.entities.holiday import Holiday
from app.domains.scheduling.entities.schedule import Schedule
from app.domains.scheduling.entities.session import Session


class SchedulingDomainService(ABC):
    @abstractmethod
    def create_schedule(self, schedule_id: str, group_id: str) -> Schedule: ...

    @abstractmethod
    def generate_sessions(
        self,
        schedule_id: str,
        start_date: date,
        end_date: date,
        group_id: str,
        teacher_id: str,
        room: str,
    ) -> list[Session]: ...

    @abstractmethod
    def cancel_session(
        self, schedule_id: str, session_id: object, reason: str
    ) -> None: ...

    @abstractmethod
    def replace_teacher(
        self,
        schedule_id: str,
        session_id: object,
        new_teacher_id: str,
        reason: str,
    ) -> None: ...

    @abstractmethod
    def replace_room(
        self,
        schedule_id: str,
        session_id: object,
        new_room: str,
        reason: str,
    ) -> None: ...

    @abstractmethod
    def add_holiday(
        self, schedule_id: str, holiday_date: date, name: str
    ) -> Holiday: ...

    @abstractmethod
    def create_makeup_session(
        self,
        schedule_id: str,
        original_session_id: object,
        new_date: date,
        reason: str,
    ) -> Session: ...

    @abstractmethod
    def create_carry_forward(
        self,
        schedule_id: str,
        original_session_id: object,
        reason: str,
    ) -> Session: ...

    @abstractmethod
    def get_upcoming_sessions(self, group_id: str) -> list[Session]: ...

    @abstractmethod
    def deactivate_schedule(self, schedule_id: str) -> None: ...
