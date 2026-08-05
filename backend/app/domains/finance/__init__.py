"""Finance domain package (ADR-035).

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

Rejected island concepts are intentionally absent (ADR-035 §3/§11): no
BillingAccount, no CashSession, no ledger, no general ledger, no
accounting, no refund workflow, no payment requests, no credit
transfers, no discounts, no receipts, no session accounting, no
``GroupPriceGateway`` coupling — zero production evidence.
"""

from app.domains.finance.identifiers import (
    FinancialContractId,
    InvoiceId,
    PaymentId,
)

__all__ = ["FinancialContractId", "InvoiceId", "PaymentId"]