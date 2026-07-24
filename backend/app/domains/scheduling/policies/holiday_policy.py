from abc import ABC, abstractmethod
from datetime import date


class HolidayPolicy(ABC):
    @abstractmethod
    def can_add_holiday(self, schedule_id: str, holiday_date: date) -> bool: ...

    @abstractmethod
    def is_working_day(self, schedule_id: str, target_date: date) -> bool: ...
