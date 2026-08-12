from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.shared.read_repository import IReadRepository
from app.domains.teachers.entities.teacher import Teacher
from app.domains.teachers.identifiers import TeacherId


class TeacherRepository(IReadRepository[Teacher, TeacherId], ABC):
    """Teacher aggregate repository (ADR-041 §10).

    Commit-free by contract (the Unit of Work owns transactions);
    tenant-scoped by construction (ADR-027 — every read path filters on
    ``tenant_id``, every write carries the aggregate's tenant). Version
    guarded: ``update`` raises ConflictError when the base version no
    longer matches (optimistic concurrency — classes precedent,
    ADR-039 §11). ``employee_code`` uniqueness is enforced here
    (``find_by_employee_code``) at the application layer (409) AND by
    the pre-existing live PG unique constraint (dual enforcement).
    """

    @abstractmethod
    def list_by_tenant(
        self,
        tenant_id: str,
        *,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
    ) -> tuple[list[Teacher], int]:
        """Tenant-scoped paged listing ordered by ``employee_code``.
        ``search`` is an ``employee_code`` prefix/contains filter
        (legacy list parity). Returns ``(items, total)``."""

    @abstractmethod
    def find_by_employee_code(
        self, tenant_id: str, employee_code: str
    ) -> Teacher | None:
        """Tenant-scoped employee_code probe (duplicate -> 409)."""

    # ---- writes (commit-free by contract; the UoW owns transactions) ----

    @abstractmethod
    def add(self, entity: Teacher) -> None:
        """Insert the aggregate row (tenant-scoped repository only)."""

    @abstractmethod
    def update(self, entity: Teacher) -> None:
        """Version-guarded aggregate UPDATE (ConflictError on stale)."""
