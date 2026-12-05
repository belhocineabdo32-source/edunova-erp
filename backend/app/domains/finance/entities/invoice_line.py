from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from app.domains.finance.exceptions import InvalidFinanceResultError
from app.domains.finance.value_objects.invoice_line_type import InvoiceLineType


@dataclass(frozen=True)
class InvoiceLineItem:
    """A would-be line, before it belongs to a persisted invoice.

    The handler builds one of these per money component; ``Invoice.create``
    turns them into :class:`InvoiceLine` rows anchored to the new invoice
    id, and refuses the invoice unless the components sum to ``amount``.
    """

    line_type: InvoiceLineType
    amount: Decimal
    description: str | None = None


@dataclass(kw_only=True)
class InvoiceLine:
    """P2 — one money component of an invoice (BR-FIN-007).

    Not an aggregate root: a line has no lifecycle of its own and is
    written/read with its invoice. ``amount`` is non-negative; the
    discount reduces the tuition component before the line is built, so
    ``SUM(lines.amount) == invoice.amount`` always holds.
    """

    tenant_id: str
    invoice_id: str
    line_type: InvoiceLineType
    amount: Decimal
    description: str | None = None
    id: str = ""
    created_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        invoice_id: str,
        item: InvoiceLineItem,
        line_id: str | None = None,
    ) -> "InvoiceLine":
        if item.amount < 0:
            raise InvalidFinanceResultError(
                "invoice line amount cannot be negative"
            )
        return InvoiceLine(
            id=line_id or str(uuid.uuid4()),
            tenant_id=tenant_id,
            invoice_id=invoice_id,
            line_type=item.line_type,
            description=item.description,
            amount=item.amount,
            created_at=datetime.now(UTC),
        )
