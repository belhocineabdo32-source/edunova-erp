from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class BookSaleRecorded(DomainEvent):
    """S5 (F-DP-04) — one book sale recorded against an enrollment's
    contract. Published post-commit by RecordBookSale; the invoice is an
    ordinary InvoiceIssued event of the same transaction."""

    book_sale_id: str
    tenant_id: str
    student_id: str
    enrollment_id: str
    contract_id: str
    invoice_id: str
    currency: str
    total_amount: Decimal
    sold_at: datetime
