from abc import ABC, abstractmethod
from datetime import date

from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.enrollment.entities.group_assignment import GroupAssignment
from app.domains.enrollment.value_objects.enrollment_number import EnrollmentNumber


class EnrollmentDomainService(ABC):
    @abstractmethod
    def create_enrollment(
        self,
        enrollment_id: str,
        enrollment_number: EnrollmentNumber,
        student_id: str,
        program_id: str,
        level_id: str,
        academic_year_id: str,
        group_id: str,
        enrollment_date: date | None = None,
        notes: str = "",
    ) -> Enrollment: ...

    @abstractmethod
    def cancel_enrollment(self, enrollment_id: str, reason: str) -> None: ...

    @abstractmethod
    def complete_enrollment(self, enrollment_id: str) -> None: ...

    @abstractmethod
    def change_group(
        self, enrollment_id: str, new_group_id: str
    ) -> GroupAssignment: ...
