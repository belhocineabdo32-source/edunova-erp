from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from app.domains.finance.events.book_sale_recorded import BookSaleRecorded
from app.domains.finance.exceptions import InvalidFinanceResultError
from app.domains.finance.identifiers import BookSaleId
from app.domains.shared.aggregate_root import AggregateRoot


@dataclass(frozen=True)
class BookSaleItem:
    """One sold product line: the price is captured here, at sale time.

    ``line_amount`` is derived (quantity x unit) and stored so later
    catalogue changes cannot rewrite what was charged.
    """

    product_entity_id: str
    product_name: str
    quantity: int
    unit_amount: Decimal
    product_version_id: str | None = None

    @property
    def line_amount(self) -> Decimal:
        return (self.unit_amount * self.quantity).quantize(Decimal("0.01"))


@dataclass(kw_only=True)
class BookSale(AggregateRoot[BookSaleId]):
    """S5 (F-DP-04) — books sold to a student on their existing contract.

    One sale is one financial obligation: it references the enrollment and
    its (ACTIVE) contract and is expressed as a BOOKS-only invoice. There
    is no stock movement and no catalogue price lookup — the unit price is
    the one captured on the sale line. The sale is an immutable fact
    (no update/delete surface).
    """

    tenant_id: str
    student_id: str
    enrollment_id: str
    contract_id: str
    invoice_id: str
    currency: str
    total_amount: Decimal
    sold_at: datetime
    sold_by: str | None = None
    items: tuple[BookSaleItem, ...] = ()
    created_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        student_id: str,
        enrollment_id: str,
        contract_id: str,
        invoice_id: str,
        currency: str,
        items: tuple[BookSaleItem, ...],
        sold_by: str | None = None,
        book_sale_id: BookSaleId | None = None,
    ) -> "BookSale":
        if not items:
            raise InvalidFinanceResultError(
                "a book sale needs at least one item"
            )
        for item in items:
            if item.quantity < 1:
                raise InvalidFinanceResultError(
                    "book sale quantity must be at least 1"
                )
            if item.unit_amount < 0:
                raise InvalidFinanceResultError(
                    "book sale unit amount cannot be negative"
                )
        total = sum(
            (item.line_amount for item in items), Decimal("0")
        ).quantize(Decimal("0.01"))
        if total <= 0:
            raise InvalidFinanceResultError(
                "a book sale total must be positive"
            )
        now = datetime.now(UTC)
        sale = BookSale(
            id=book_sale_id or BookSaleId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            student_id=student_id,
            enrollment_id=enrollment_id,
            contract_id=contract_id,
            invoice_id=invoice_id,
            currency=currency,
            total_amount=total,
            sold_at=now,
            sold_by=sold_by,
            items=items,
            created_at=now,
        )
        sale.record_event(
            BookSaleRecorded(
                aggregate_id=str(sale.id),
                aggregate_type="BookSale",
                book_sale_id=str(sale.id),
                tenant_id=tenant_id,
                student_id=student_id,
                enrollment_id=enrollment_id,
                contract_id=contract_id,
                invoice_id=invoice_id,
                currency=currency,
                total_amount=total,
                sold_at=now,
            )
        )
        return sale
