from __future__ import annotations

from dataclasses import dataclass

from app.application.query import Query


@dataclass(frozen=True)
class ListContractsQuery(Query):
    """Ratified query (ADR-035 §5) — GET /finance/contracts.

    Tenant-scoped list ordered ``created_at`` desc."""

    tenant_id: str


@dataclass(frozen=True)
class GetContractByIdQuery(Query):
    """Ratified query (ADR-035 §5) — GET /finance/contracts/{id}.

    Tenant ownership probe happens at the API layer (403) and in the
    handler (404 parity)."""

    tenant_id: str
    contract_id: str


@dataclass(frozen=True)
class GetContractByEnrollmentQuery(Query):
    """Ratified query (ADR-035 §5) — GET /finance/enrollments/{id}/contract
    (legacy router parity)."""

    tenant_id: str
    enrollment_id: str


@dataclass(frozen=True)
class ListInvoicesQuery(Query):
    """Ratified query (ADR-035 §5) — GET /finance/invoices.

    Tenant-scoped list ordered ``created_at`` desc."""

    tenant_id: str


@dataclass(frozen=True)
class GetInvoiceByIdQuery(Query):
    """Ratified query (ADR-035 §5) — GET /finance/invoices/{id}."""

    tenant_id: str
    invoice_id: str


@dataclass(frozen=True)
class ListInvoicesByContractQuery(Query):
    """Ratified query (ADR-035 §5) —
    GET /finance/contracts/{id}/invoices."""

    tenant_id: str
    contract_id: str


@dataclass(frozen=True)
class ListPaymentsByInvoiceQuery(Query):
    """Ratified query (ADR-035 §5) —
    GET /finance/invoices/{id}/payments."""

    tenant_id: str
    invoice_id: str


@dataclass(frozen=True)
class ListStudentAccountsQuery(Query):
    """ACT-11 read model — GET /finance/student-accounts.

    Tenant-scoped roll-up of the contract/invoice rows the caller may
    already read. Carries no filter beyond the tenant: a date window, an
    ageing bucket or an "overdue only" flag would each implement one side
    of GD-1 (GOV-04) and is out of scope for this act."""

    tenant_id: str


@dataclass(frozen=True)
class GetRefundByIdQuery(Query):
    """Ratified query (ADR-040 §13) — GET /finance/refunds/{id}.

    Tenant ownership probe happens at the API layer (403) and in the
    handler (404 parity)."""

    tenant_id: str
    refund_id: str


@dataclass(frozen=True)
class ListRefundsByInvoiceQuery(Query):
    """Ratified query (ADR-040 §13) —
    GET /finance/invoices/{id}/refunds."""

    tenant_id: str
    invoice_id: str


@dataclass(frozen=True)
class ListRefundsByContractQuery(Query):
    """Ratified query (ADR-040 §13) —
    GET /finance/contracts/{id}/refunds."""

    tenant_id: str
    contract_id: str


@dataclass(frozen=True)
class ListBillingAccountsQuery(Query):
    """ADR-049 — GET /finance/accounts."""

    tenant_id: str


@dataclass(frozen=True)
class GetBillingAccountByIdQuery(Query):
    """ADR-049 — GET /finance/accounts/{id}."""

    tenant_id: str
    billing_account_id: str


@dataclass(frozen=True)
class GetAllocationProposalQuery(Query):
    """ADR-050 ``A-7`` — GET /finance/accounts/{id}/allocation-proposal.

    Read-only: the proposal reserves nothing and writes nothing."""

    tenant_id: str
    billing_account_id: str


@dataclass(frozen=True)
class ListAllocationsByAccountQuery(Query):
    """ADR-050 — GET /finance/accounts/{id}/allocations."""

    tenant_id: str
    billing_account_id: str


@dataclass(frozen=True)
class GetBookSaleByIdQuery(Query):
    """S5 — GET /finance/book-sales/{id}."""

    tenant_id: str
    book_sale_id: str


@dataclass(frozen=True)
class ListBookSalesQuery(Query):
    """S5 — GET /finance/book-sales (optional enrollment filter)."""

    tenant_id: str
    enrollment_id: str | None = None