from abc import ABC, abstractmethod

from app.domains.shared.identifier import EnrollmentId


class EnrollmentPolicy(ABC):
    @abstractmethod
    def can_create_enrollment(self, student_id: str, program_id: str) -> bool: ...

    @abstractmethod
    def can_cancel_enrollment(self, enrollment_id: EnrollmentId) -> bool: ...

    @abstractmethod
    def can_complete_enrollment(self, enrollment_id: EnrollmentId) -> bool: ...
