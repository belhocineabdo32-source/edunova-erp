from abc import ABC, abstractmethod
from decimal import Decimal

from app.domains.academic.group.entities.group import Group
from app.domains.academic.group.entities.schedule_configuration import (
    ScheduleConfiguration,
)
from app.domains.academic.group.value_objects.group_code import GroupCode


class GroupDomainService(ABC):
    @abstractmethod
    def create_group(
        self,
        group_id: str,
        code: GroupCode,
        name: str,
        program_id: str,
        level_id: str,
    ) -> Group: ...

    @abstractmethod
    def assign_teacher(self, group_id: str, teacher_id: str) -> None: ...

    @abstractmethod
    def configure_schedule(
        self, group_id: str, schedule: ScheduleConfiguration
    ) -> None: ...

    @abstractmethod
    def set_pricing(
        self,
        group_id: str,
        monthly_price: Decimal,
        book_price: Decimal,
        currency: str = "DZD",
    ) -> None: ...

    @abstractmethod
    def set_capacity(self, group_id: str, max_students: int) -> None: ...

    @abstractmethod
    def configure_assessment(
        self,
        group_id: str,
        assessment_types: list[str],
        trigger_unit_interval: int,
    ) -> None: ...

    @abstractmethod
    def open_registration(self, group_id: str) -> None: ...

    @abstractmethod
    def start_teaching(self, group_id: str) -> None: ...

    @abstractmethod
    def advance_unit(self, group_id: str) -> None: ...

    @abstractmethod
    def advance_lesson(self, group_id: str) -> None: ...

    @abstractmethod
    def complete_group(self, group_id: str) -> None: ...

    @abstractmethod
    def archive_group(self, group_id: str) -> None: ...
