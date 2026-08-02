from abc import abstractmethod

from app.domains.assessment.entities.assessment import Assessment
from app.domains.shared.read_repository import IReadRepository
from app.domains.shared.repository import Repository


class AssessmentRepository(Repository["Assessment"], IReadRepository[Assessment, str]):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def add(self, assessment: Assessment) -> None: ...

    @abstractmethod
    def get_by_id(self, assessment_id: str) -> Assessment | None: ...

    @abstractmethod
    def exists_by_id(self, id: str) -> bool: ...

    @abstractmethod
    def update(self, assessment: Assessment) -> None: ...

    @abstractmethod
    def list_all(self) -> list[Assessment]: ...

    @abstractmethod
    def list_by_status(self, status: str) -> list[Assessment]: ...

    @abstractmethod
    def list_by_type(self, assessment_type: str) -> list[Assessment]: ...

    @abstractmethod
    def list_by_group(self, group_id: str) -> list[Assessment]: ...

    @abstractmethod
    def list_by_student(self, student_id: str) -> list[Assessment]: ...
