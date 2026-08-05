from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.shared.read_repository import IReadRepository
from app.domains.subject.entities.subject import Subject
from app.domains.subject.identifiers import SubjectId


class SubjectRepository(
    IReadRepository[Subject, SubjectId], ABC
):
    """Subject repository — tenant-scoped, commit-free, version-guarded
    (ADR-036 §9; ADR-028 P4). The deactivate-guard (``count_references``)
    probes the certified consumers read-only (identity-anchor contract,
    ADR-036 §6): a subject referenced by any non-terminal Enrollment or
    any Group cannot be deactivated (ConflictError -> 409)."""

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[Subject]: ...

    @abstractmethod
    def find_by_code(self, tenant_id: str, code: str) -> Subject | None: ...

    @abstractmethod
    def find_by_name(self, tenant_id: str, name: str) -> Subject | None: ...

    @abstractmethod
    def count_references(self, tenant_id: str, subject_id: str) -> int: ...

    @abstractmethod
    def add(self, subject: Subject) -> None: ...

    @abstractmethod
    def update(self, subject: Subject) -> None: ...