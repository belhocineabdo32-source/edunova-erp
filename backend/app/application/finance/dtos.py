from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class LineItemDTO:
    fee_type: str
    description: str
    amount: float
    quantity: int = 1


@dataclass(frozen=True)
class FinancialDiscountDTO:
    discount_id: str
    type: str
    value: float
    reason: str
    authorized_by: str
    applied_at: datetime | None = None


@dataclass(frozen=True)
class PaymentAllocationDTO:
    allocation_id: str
    payment_id: str
    amount: float
    allocated_at: datetime | None = None


@dataclass(frozen=True)
class PaymentRequestDTO:
    id: str
    enrollment_id: str
    group_id: str
    period_start: datetime | None = None
    period_end: datetime | None = None
    due_date: datetime | None = None
    status: str = "DRAFT"
    subtotal: float = 0.0
    discount_total: float = 0.0
    line_items: list[LineItemDTO] = field(default_factory=list)
    discounts: list[FinancialDiscountDTO] = field(default_factory=list)
    allocations: list[PaymentAllocationDTO] = field(default_factory=list)


@dataclass(frozen=True)
class PaymentDTO:
    id: str
    amount: float
    method: str
    received_by: str
    received_at: datetime | None = None
    receipt_number: str = ""


@dataclass(frozen=True)
class RefundDTO:
    id: str
    amount: float
    type: str
    reason: str
    authorized_by: str
    processed_at: datetime | None = None


@dataclass(frozen=True)
class CreditTransferDTO:
    id: str
    target_billing_account_id: str
    amount: float
    authorized_by: str
    transferred_at: datetime | None = None


@dataclass(frozen=True)
class LedgerEntryDTO:
    id: str
    entry_type: str
    amount: float
    description: str
    reference_id: str | None = None
    reference_type: str | None = None
    recorded_at: datetime | None = None


@dataclass(frozen=True)
class BillingAccountDTO:
    id: str
    student_id: str
    status: str = "ACTIVE"
    derived_balance: float = 0.0
    derived_outstanding: float = 0.0
    derived_credit: float = 0.0
    payment_requests: list[PaymentRequestDTO] = field(default_factory=list)
    payments: list[PaymentDTO] = field(default_factory=list)
    refunds: list[RefundDTO] = field(default_factory=list)
    credit_transfers: list[CreditTransferDTO] = field(default_factory=list)
    ledger_entries: list[LedgerEntryDTO] = field(default_factory=list)


@dataclass(frozen=True)
class CashMovementDTO:
    id: str
    type: str
    amount: float
    payment_id: str | None = None
    recorded_at: datetime | None = None
    recorded_by: str = ""
    notes: str | None = None


@dataclass(frozen=True)
class CashSessionDTO:
    id: str
    cashier_id: str
    status: str = "OPEN"
    opening_balance: float = 0.0
    closing_balance: float | None = None
    opened_at: datetime | None = None
    closed_at: datetime | None = None
    expected_balance: float = 0.0
    variance: float = 0.0
    movements: list[CashMovementDTO] = field(default_factory=list)


@dataclass(frozen=True)
class PaymentResultDTO:
    payment_id: str
    receipt_number: str
    billing_account_id: str
