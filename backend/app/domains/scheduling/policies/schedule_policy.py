from abc import ABC, abstractmethod
from datetime import date

from app.domains.scheduling.entities.schedule import Schedule
from app.domains.scheduling.entities.session import Session


class SchedulePolicy(ABC):
    @abstractmethod
    def can_create_schedule(self, group_id: str) -> bool: ...

    @abstractmethod
    def can_generate_sessions(
        self, schedule: Schedule, start_date: date, end_date: date
    ) -> bool: ...

    @abstractmethod
    def can_cancel_session(self, session: Session) -> bool: ...

    @abstractmethod
    def can_create_makeup(self, original_session: Session, new_date: date) -> bool: ...

    @abstractmethod
    def can_create_carry_forward(self, session: Session) -> bool: ...
