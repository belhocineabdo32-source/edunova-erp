"""ACT-11 — read-model ports for the Finance BC (ADR-035, FROZEN).

A read model is a query-side projection, not a domain repository: it owns
no aggregate, enforces no invariant and performs no write. It lives here,
in the application layer, so the handler depends on a port rather than on
SQLAlchemy — the certified layering (``app/domains`` -> ``app/application``
-> ``app/infrastructure``) is unchanged.

Finance remains single-writer over its own tables. Nothing in this module
can write, and no implementation of these ports may.
"""

from __future__ import annotations

from datetime import date
from typing import Protocol

from app.application.finance.dtos import (
    AllocationCandidateDTO,
    BookProductInfoDTO,
    GroupPackagePriceDTO,
    StudentAccountDTO,
)


class StudentAccountReadModel(Protocol):
    """Aggregates the money figures the Student Accounts screen shows.

    The grain is the contract (F-2). Implementations must compute the
    figures in SQL over Finance-owned rows only and must not read
    ``invoices.due_date`` — see
    ``verification/ACT_11_ENGINEERING_AUTHORIZATION_STUDENT_ACCOUNT_AGGREGATE.md``
    §3.
    """

    def list_by_tenant(self, tenant_id: str) -> list[StudentAccountDTO]:
        ...


class AllocationProposalReadModel(Protocol):
    """Read-only candidate list for FIFO allocation (ADR-050 ``A-7``).

    Returns the open invoices of the account's member students that the
    account currency can settle, ordered by ``due_date`` then invoice
    number. Nothing is written and no credit is reserved here.
    """

    def list_candidates(
        self,
        tenant_id: str,
        student_ids: list[str],
        currency: str,
    ) -> list[AllocationCandidateDTO]:
        ...


class StudentReferenceProbe(Protocol):
    """Same-tenant existence probe for a student identity (ADR-049 §3.2 —
    reference-only; Finance reads no academic state from Students BC)."""

    def exists(self, tenant_id: str, student_id: str) -> bool:
        ...


class GroupPackagePriceReadModel(Protocol):
    """S4 — resolves the book-package price assigned to an enrollment.

    The group carries the logical package (``entity_id``); the price lives
    on the version effective at contracting time. Returns ``None`` when
    the enrollment has no group, the group assigns no package, or no
    priced version is effective yet. Read-only."""

    def resolve(
        self, tenant_id: str, enrollment_id: str, as_of: date
    ) -> GroupPackagePriceDTO | None:
        ...


class BookSaleCatalogReadModel(Protocol):
    """S5 — the two reference lookups a book sale needs.

    ``group_level`` yields the enrollment's group level (the product must
    belong to it); ``resolve_product`` yields the product version valid at
    sale time. Both are read-only and tenant-scoped."""

    def group_level(
        self, tenant_id: str, enrollment_id: str
    ) -> str | None:
        ...

    def resolve_product(
        self, tenant_id: str, product_entity_id: str, as_of: date
    ) -> BookProductInfoDTO | None:
        ...
