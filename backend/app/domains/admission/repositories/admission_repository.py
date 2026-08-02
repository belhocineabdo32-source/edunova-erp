from abc import abstractmethod

from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.shared.read_repository import IReadRepository
from app.domains.shared.repository import Repository


class AdmissionRepository(
    Repository["AdmissionRequest"], IReadRepository[AdmissionRequest, str]
):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def add(self, request: AdmissionRequest) -> None: ...

    @abstractmethod
    def get_by_id(self, request_id: str) -> AdmissionRequest | None: ...

    @abstractmethod
    def exists_by_id(self, id: str) -> bool: ...

    @abstractmethod
    def update(self, request: AdmissionRequest) -> None: ...

    @abstractmethod
    def list_by_status(self, status: str) -> list[AdmissionRequest]: ...

    @abstractmethod
    def list_all(self) -> list[AdmissionRequest]: ...

    @abstractmethod
    def exists_by_person_email(self, email: str) -> bool: ...
