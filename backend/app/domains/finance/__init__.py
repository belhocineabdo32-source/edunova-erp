"""Finance domain package (ADR-035; ADR-049; ADR-050).

Production-aligned Accounts Receivable catalog — FinancialContract +
Invoice + Payment aggregates, 1:1 with the live ``financial_contracts`` /
``invoices`` / ``payments`` tables (zero translation, D1 — NO ACL,
ADR-035 §12). Ratified lifecycle = production state enums verbatim
(``contractstatus`` DRAFT/ACTIVE/COMPLETED/CANCELLED,
``invoicestatus`` PENDING/PARTIALLY_PAID/PAID/CANCELLED,
``paymentmethod`` ×6); 6 events v1 (ContractCreated / ContractActivated /
ContractCancelled / InvoiceIssued / PaymentRecorded / InvoiceSettled —
``tenant_id`` mandatory, post-commit only); tenant-by-construction
(ADR-027); Enrollment reference-only identity anchor (``enrollment_id`` —
ADR-035 §6; Finance never writes enrollments).

ADR-049 adds the collection-side aggregates: ``BillingAccount`` (no stored
balance; derived credit only; members are students) and the account
payment anchor on ``Payment`` (invoice XOR billing account). ADR-050 adds
``PaymentAllocation`` (account credit → one invoice, append-only, reversal
by a new audited row). Events added: BillingAccountOpened /
BillingAccountClosed / BillingAccountPaymentRecorded / PaymentAllocated /
PaymentAllocationReversed.

Still rejected (ADR-035 §3/§11 as amended): no CashSession, no ledger, no
general ledger, no accounting, no payment requests, no credit transfers,
no family invoice, no guardian financial field, no receipts for account
payments, no account refunds (out of scope, ADR-049 §3.5).
"""

from app.domains.finance.identifiers import (
    BillingAccountId,
    FinancialContractId,
    InvoiceId,
    PaymentAllocationId,
    PaymentId,
)

__all__ = [
    "BillingAccountId",
    "FinancialContractId",
    "InvoiceId",
    "PaymentAllocationId",
    "PaymentId",
]
