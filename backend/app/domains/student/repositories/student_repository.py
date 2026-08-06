from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.shared.read_repository import IReadRepository
from app.domains.student.entities.student import Student
from app.domains.student.identifiers import StudentId


class StudentRepository(
    IReadRepository[Student, StudentId], ABC
):
    """Student repository — tenant-scoped, commit-free, version-guarded
    (ADR-037 §9; ADR-028 P4). The deactivate-guard (``count_references``)
    probes the certified consumers read-only (identity-anchor contract,
    ADR-037 §6): a student referenced by any non-terminal Enrollment,
    any Admission request, or any Assessment roster row cannot be
    deactivated (ConflictError -> 409, R-3)."""

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[Student]: ...

    @abstractmethod
    def find_by_student_code(
        self, tenant_id: str, student_code: str
    ) -> Student | None: ...

    @abstractmethod
    def count_references(self, tenant_id: str, student_id: str) -> int: ...

    @abstractmethod
    def add(self, student: Student) -> None: ...

    @abstractmethod
    def update(self, student: Student) -> None: ...