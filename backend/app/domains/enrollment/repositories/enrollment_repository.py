from abc import abstractmethod

from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.enrollment.entities.group_assignment import GroupAssignment
from app.domains.shared.identifier import EnrollmentId
from app.domains.shared.read_repository import IReadRepository
from app.domains.shared.repository import Repository


class EnrollmentRepository(Repository["Enrollment"], IReadRepository[Enrollment, EnrollmentId]):
    @abstractmethod
    def next_id(self) -> EnrollmentId: ...

    @abstractmethod
    def add(self, enrollment: Enrollment) -> None: ...

    @abstractmethod
    def get_by_id(self, enrollment_id: EnrollmentId) -> Enrollment | None: ...

    @abstractmethod
    def exists_by_id(self, id: EnrollmentId) -> bool: ...

    @abstractmethod
    def update(self, enrollment: Enrollment) -> None: ...

    @abstractmethod
    def list_all(self) -> list[Enrollment]: ...

    @abstractmethod
    def list_by_status(self, status: str) -> list[Enrollment]: ...

    @abstractmethod
    def list_by_student(self, student_id: str) -> list[Enrollment]: ...

    @abstractmethod
    def list_by_group(self, group_id: str) -> list[Enrollment]: ...

    @abstractmethod
    def list_assignments(self, enrollment_id: EnrollmentId) -> list[GroupAssignment]: ...

    @abstractmethod
    def has_open_for_student_subject(
        self, tenant_id: str, student_id: str, subject_id: str
    ) -> bool:
        """True when the student already has an open (non-terminal) enrollment
        for the subject in the tenant — ADR-029 §6.5 invariant."""
        ...
