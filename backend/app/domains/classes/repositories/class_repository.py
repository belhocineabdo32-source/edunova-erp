from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.classes.entities.classes import Class
from app.domains.classes.identifiers import ClassId
from app.domains.shared.read_repository import IReadRepository


class ClassRepository(IReadRepository[Class, ClassId], ABC):
    """Class repository — tenant-scoped, commit-free, version-guarded
    (ADR-039 §8; ADR-028 P4). Inherits ``get_by_id``/``exists_by_id``
    (read path, tenant-scoped). The delete-guard
    (``count_references``) is STRUCTURAL: the close-guard registry is
    empty today (E-2/E-10 — schema-wide 0 ``class_id`` columns); any
    future consumer is only legal via a ratified ADR that extends the
    registry at that moment (Constitution §2.3, R-1). Program and
    Academic Year parity probes (``program_exists`` /
    ``academic_year_exists``) are read-only identity-anchor checks
    over the certified BCs (R-02/R-03 -> 404; cross-tenant -> 404 no
    disclosure)."""

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[Class]: ...

    @abstractmethod
    def find_by_code(self, tenant_id: str, code: str) -> Class | None: ...

    @abstractmethod
    def program_exists(self, tenant_id: str, program_id: str) -> bool: ...

    @abstractmethod
    def academic_year_exists(
        self, tenant_id: str, academic_year_id: str
    ) -> bool: ...

    @abstractmethod
    def count_references(self, tenant_id: str, class_id: str) -> int: ...

    @abstractmethod
    def add(self, entity: Class) -> None: ...

    @abstractmethod
    def update(self, entity: Class) -> None: ...