from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from app.domains.finance.value_objects.billing_account_status import (
    BillingAccountStatus,
)
from app.domains.finance.value_objects.contract_status import ContractStatus
from app.domains.finance.value_objects.invoice_line_type import InvoiceLineType
from app.domains.finance.value_objects.invoice_status import InvoiceStatus
from app.domains.finance.value_objects.payment_method import PaymentMethod


@dataclass(frozen=True)
class ContractDTO:
    """Ratified read model (ADR-035 §4 — no version exposed at the API
    boundary, ADR-028 P4; tenant_id carried on every DTO, ADR-027).
    Carries the contract's invoices (``invoices``) — legacy
    ContractResponse parity."""

    id: str
    tenant_id: str
    enrollment_id: str
    currency: str
    base_amount: Decimal
    discount_amount: Decimal
    registration_fee: Decimal
    status: ContractStatus
    created_at: datetime | None = None
    version: int = 1
    invoices: tuple["InvoiceDTO", ...] = ()
    # ADR-048 (GC-1 = B) — the explicit monthly fee; ``None`` on legacy
    # contracts (never billed monthly).
    monthly_amount: Decimal | None = None
    # P2 — the audited discount (GC-8, bounded). ``None`` on legacy rows.
    discount_reason: str | None = None
    discount_actor_id: str | None = None
    # S4 (F-DP-03) — the captured book-package fee and version provenance.
    book_fee: Decimal | None = None
    book_package_version_id: str | None = None


@dataclass(frozen=True)
class InvoiceLineDTO:
    """P2 — one money component of an invoice (BR-FIN-007)."""

    id: str
    tenant_id: str
    invoice_id: str
    line_type: InvoiceLineType
    amount: Decimal
    description: str | None = None
    created_at: datetime | None = None


@dataclass(frozen=True)
class InvoiceDTO:
    """Ratified read model (ADR-035 §4) — carries the recorded payments
    (``payments``) and, since ADR-048, the optional billing period. Since
    P2 it also carries the invoice lines."""

    id: str
    tenant_id: str
    contract_id: str
    number: str
    due_date: date
    amount: Decimal
    balance: Decimal
    status: InvoiceStatus
    created_at: datetime | None = None
    version: int = 1
    payments: tuple["PaymentDTO", ...] = ()
    period_start: date | None = None
    period_end: date | None = None
    lines: tuple[InvoiceLineDTO, ...] = ()


@dataclass(frozen=True)
class PaymentDTO:
    """Ratified read model (ADR-035 §4; ADR-049 §3.3 — exactly one
    anchor: ``invoice_id`` or ``billing_account_id``)."""

    id: str
    tenant_id: str
    amount: Decimal
    method: PaymentMethod
    invoice_id: str | None = None
    billing_account_id: str | None = None
    reference: str | None = None
    paid_at: datetime | None = None


@dataclass(frozen=True)
class RefundDTO:
    """Ratified read model (ADR-040 §13 — no version exposed at the API
    boundary, ADR-028 P4; tenant_id carried, ADR-027)."""

    id: str
    tenant_id: str
    contract_id: str
    invoice_id: str
    amount: Decimal
    reason: str
    status: str
    payment_id: str | None = None
    reason_code: str | None = None
    created_by: str | None = None
    return_method: str | None = None
    external_reference: str | None = None
    created_at: datetime | None = None


@dataclass(frozen=True)
class StudentAccountDTO:
    """ACT-11 read model - the per-contract money roll-up the Student
    Accounts screen used to assemble on the client.

    The grain is the CONTRACT, because the financial obligation belongs
    to the enrollment (F-2). There is deliberately no grain above it: no
    per-student, per-guardian or per-family total exists, and none may be
    added (GOV-02, GOV-10, OD-8).

    Carries three figures and nothing derived from a date. ``due_date``
    is not read at all - an overdue or aging column would implement one
    side of GD-1, which GOV-04 leaves open. No status is carried either:
    UNPAID/PARTIALLY_PAID/PAID stays a client presentation concern, not a
    field this frozen context now owns.
    """

    contract_id: str
    tenant_id: str
    enrollment_id: str
    currency: str
    contract_status: str
    total_amount: Decimal
    paid_amount: Decimal
    remaining_amount: Decimal
    # The invoice the payment action is recorded against - the contract's
    # most recent, matching what the client previously read as
    # ``contract.invoices[0]``. ``None`` when the contract has no invoice.
    invoice_id: str | None = None
    invoice_balance: Decimal | None = None
    created_at: datetime | None = None


@dataclass(frozen=True)
class CreateRefundResult:
    """CreateRefund outcome — carries the ``replayed`` flag so the API
    can answer 200 (idempotency-key replay, ADR-040 §13) vs 201."""

    dto: RefundDTO
    replayed: bool


@dataclass(frozen=True)
class GroupPackagePriceDTO:
    """S4 — the package version effective for an enrollment at a date.

    ``amount``/``currency`` are the captured values written onto the
    contract; ``version_id`` is the provenance. ``None`` is returned by
    the read model when no priced version applies."""

    package_entity_id: str
    version_id: str
    amount: Decimal
    currency: str


@dataclass(frozen=True)
class BookProductInfoDTO:
    """S5 — the product version valid at sale time (reference-only)."""

    product_entity_id: str
    version_id: str
    name: str
    level_id: str


@dataclass(frozen=True)
class BookSaleItemDTO:
    """S5 — one captured sale line (price frozen at sale time)."""

    product_entity_id: str
    product_name: str
    quantity: int
    unit_amount: Decimal
    line_amount: Decimal
    product_version_id: str | None = None


@dataclass(frozen=True)
class BookSaleDTO:
    """S5 — one recorded sale plus its BOOKS invoice anchor."""

    id: str
    tenant_id: str
    student_id: str
    enrollment_id: str
    contract_id: str
    invoice_id: str
    currency: str
    total_amount: Decimal
    sold_at: datetime
    sold_by: str | None = None
    created_at: datetime | None = None
    items: tuple[BookSaleItemDTO, ...] = ()


@dataclass(frozen=True)
class BillingPeriodPreviewDTO:
    """ADR-048 — one would-be invoice in a ``dry_run`` preview (BQ-6).
    Nothing is persisted for these rows."""

    contract_id: str
    number: str
    amount: Decimal
    due_date: date
    period_start: date
    period_end: date


@dataclass(frozen=True)
class BillingPeriodSummaryDTO:
    """ADR-048 — the outcome of ``IssuePeriodInvoices``.

    ``invoices`` carries the rows actually persisted (fresh run); it is
    empty on ``dry_run``, where ``preview`` carries the would-be rows.
    ``skipped_*`` counts are always populated so an operator can see why a
    contract was not billed.
    """

    period: str
    period_start: date
    period_end: date
    dry_run: bool
    issued: int
    skipped_existing: int
    skipped_not_active: int
    invoices: tuple[InvoiceDTO, ...] = ()
    preview: tuple[BillingPeriodPreviewDTO, ...] = ()


@dataclass(frozen=True)
class BillingAccountDTO:
    """ADR-049 read model — the account plus its student members and the
    DERIVED credit. ``derived_credit`` is explicitly not AR
    (ADR-049 §3.4/§3.7) and must not be summed with invoice balances."""

    id: str
    tenant_id: str
    currency: str
    label: str
    status: BillingAccountStatus
    members: tuple[str, ...] = ()
    derived_credit: Decimal = Decimal("0")
    created_at: datetime | None = None
    closed_at: datetime | None = None


@dataclass(frozen=True)
class PaymentAllocationDTO:
    """ADR-050 read model — one audited allocation or reversal row."""

    id: str
    tenant_id: str
    billing_account_id: str
    invoice_id: str
    amount: Decimal
    actor_id: str
    reason: str
    created_at: datetime | None = None
    reversal_of_id: str | None = None


@dataclass(frozen=True)
class AllocationCandidateDTO:
    """ADR-050 read-model row — one open invoice eligible for FIFO."""

    invoice_id: str
    number: str
    due_date: date
    balance: Decimal


@dataclass(frozen=True)
class AllocationProposalLineDTO:
    """One proposed allocation line (read-only)."""

    invoice_id: str
    number: str
    due_date: date
    balance: Decimal
    proposed_amount: Decimal


@dataclass(frozen=True)
class AllocationProposalDTO:
    """ADR-050 ``A-7`` proposal — FIFO lines plus the unallocated
    remainder of the account credit. Nothing here has been written."""

    billing_account_id: str
    available_credit: Decimal
    remaining_credit: Decimal
    lines: tuple[AllocationProposalLineDTO, ...] = ()