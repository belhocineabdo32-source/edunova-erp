from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.admission.entities.admission_note import AdmissionNote
from app.domains.admission.identifiers import AdmissionNoteId
from app.domains.shared.read_repository import IReadRepository


class AdmissionNoteRepository(
    IReadRepository[AdmissionNote, AdmissionNoteId], ABC
):
    """AdmissionNote repository contract (ADR-033 §5.3/§11).

    Supporting leaf: tenant-scoped, commit-free, delete-safe (empty
    reference inventory). ``admission_notes`` has no version column — no
    optimistic locking (ADR-033 §11)."""

    @abstractmethod
    def add(self, note: AdmissionNote) -> None: ...

    @abstractmethod
    def remove(self, note: AdmissionNote) -> None: ...

    @abstractmethod
    def list_by_request(
        self, tenant_id: str, admission_request_id: str
    ) -> list[AdmissionNote]: ...