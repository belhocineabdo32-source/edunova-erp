from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.reception.entities.admission import Admission


class AdmissionRepository(ABC):
    @abstractmethod
    def find_by_id(self, admission_id: str) -> Admission | None: ...

    @abstractmethod
    def find_by_school(self, school_id: str) -> list[Admission]: ...

    @abstractmethod
    def find_by_lead(self, lead_id: str) -> Admission | None: ...

    @abstractmethod
    def find_waitlisted(self, school_id: str) -> list[Admission]: ...

    @abstractmethod
    def save(self, admission: Admission) -> Admission: ...

    @abstractmethod
    def delete(self, admission: Admission) -> None: ...
