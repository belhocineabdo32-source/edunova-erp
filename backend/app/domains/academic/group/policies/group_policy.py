from abc import ABC, abstractmethod

from app.domains.academic.group.entities.group import Group


class GroupPolicy(ABC):
    @abstractmethod
    def can_create_group(self, program_id: str, level_id: str, name: str) -> bool: ...

    @abstractmethod
    def can_assign_teacher(self, group: Group, teacher_id: str) -> bool: ...

    @abstractmethod
    def can_enroll_student(self, group: Group) -> bool: ...

    @abstractmethod
    def can_change_price(self, group: Group) -> bool: ...
