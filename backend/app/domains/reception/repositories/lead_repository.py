from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.reception.entities.lead import Lead


class LeadRepository(ABC):
    @abstractmethod
    def find_by_id(self, lead_id: str) -> Lead | None: ...

    @abstractmethod
    def find_by_school(self, school_id: str) -> list[Lead]: ...

    @abstractmethod
    def find_by_phone(self, school_id: str, phone: str) -> list[Lead]: ...

    @abstractmethod
    def save(self, lead: Lead) -> Lead: ...

    @abstractmethod
    def delete(self, lead: Lead) -> None: ...
