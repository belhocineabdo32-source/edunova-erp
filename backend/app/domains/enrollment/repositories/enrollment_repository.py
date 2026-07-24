from abc import ABC, abstractmethod

from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.enrollment.value_objects.enrollment_number import EnrollmentNumber


class EnrollmentRepository(ABC):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def add(self, enrollment: Enrollment) -> None: ...

    @abstractmethod
    def get_by_id(self, enrollment_id: str) -> Enrollment | None: ...

    @abstractmethod
    def get_by_number(self, number: EnrollmentNumber) -> Enrollment | None: ...

    @abstractmethod
    def exists_for_student_in_academic_year(
        self, student_id: str, academic_year_id: str
    ) -> bool: ...

    @abstractmethod
    def update(self, enrollment: Enrollment) -> None: ...

    @abstractmethod
    def list_by_student(self, student_id: str) -> list[Enrollment]: ...

    @abstractmethod
    def list_by_program(self, program_id: str) -> list[Enrollment]: ...
