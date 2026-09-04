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

from typing import Protocol

from app.application.finance.dtos import StudentAccountDTO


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
