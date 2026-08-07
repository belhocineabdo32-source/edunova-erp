from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from app.domains.academic_year.entities.academic_year import AcademicYear
from app.domains.academic_year.identifiers import AcademicYearId
from app.domains.shared.read_repository import IReadRepository


class AcademicYearRepository(
    IReadRepository[AcademicYear, AcademicYearId], ABC
):
    """AcademicYear repository — tenant-scoped, commit-free,
    version-guarded (ADR-038 §8; ADR-028 P4). The deactivate-guard
    (``count_references``) probes the legacy Classes consumer
    read-only (reference-anchor contract, ADR-038 §6): a year referenced
    by any tenant-scoped Class row cannot be deactivated through the
    explicit PUT status path (ConflictError -> 409, R-3). The
    current-year switch probes (``get_current``) and the name/overlap
    probes (``find_by_name`` / ``find_overlapping``) serve the ratified
    single rule (R-7) and dual enforcement (R-2)."""

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[AcademicYear]: ...

    @abstractmethod
    def get_current(self, tenant_id: str) -> AcademicYear | None: ...

    @abstractmethod
    def find_by_name(
        self, tenant_id: str, name: str
    ) -> AcademicYear | None: ...

    @abstractmethod
    def find_overlapping(
        self,
        tenant_id: str,
        start_date: date,
        end_date: date,
        exclude_id: AcademicYearId | None = None,
    ) -> AcademicYear | None: ...

    @abstractmethod
    def count_references(self, tenant_id: str, academic_year_id: str) -> int: ...

    @abstractmethod
    def add(self, year: AcademicYear) -> None: ...

    @abstractmethod
    def update(self, year: AcademicYear) -> None: ...
