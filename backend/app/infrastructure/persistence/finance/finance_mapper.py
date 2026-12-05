from __future__ import annotations

import uuid
from datetime import UTC, datetime

from app.domains.finance.entities.billing_account import BillingAccount
from app.domains.finance.entities.book_sale import BookSale, BookSaleItem
from app.domains.finance.entities.financial_contract import FinancialContract
from app.domains.finance.entities.invoice import Invoice
from app.domains.finance.entities.invoice_line import InvoiceLine
from app.domains.finance.entities.payment import Payment
from app.domains.finance.entities.payment_allocation import PaymentAllocation
from app.domains.finance.entities.refund import Refund
from app.domains.finance.identifiers import (
    BillingAccountId,
    BookSaleId,
    FinancialContractId,
    InvoiceId,
    PaymentAllocationId,
    PaymentId,
    RefundId,
)
from app.domains.finance.value_objects.billing_account_status import (
    BillingAccountStatus,
)
from app.domains.finance.value_objects.contract_status import ContractStatus
from app.domains.finance.value_objects.invoice_line_type import InvoiceLineType
from app.domains.finance.value_objects.invoice_status import InvoiceStatus
from app.domains.finance.value_objects.payment_method import PaymentMethod


def row_to_contract(row) -> FinancialContract:
    """Zero-translation mapper (ADR-035 §12): the ratified columns map
    1:1 (status = ``contractstatus`` name-token verbatim; amounts are
    Numeric(12,2) parity). Restores BOTH the current version and the base
    version the row was read at (ConcurrencyToken P4 — BCMP-002/003/004/
    005/006/007 mapper precedent). ``school_id`` is not part of the
    aggregate (ADR-027 mirror; tenant_id is authoritative)."""
    contract = FinancialContract(
        id=FinancialContractId(row["id"]),
        tenant_id=row["tenant_id"],
        enrollment_id=row["enrollment_id"],
        currency=row["currency"],
        base_amount=row["base_amount"],
        discount_amount=row["discount_amount"],
        registration_fee=row["registration_fee"],
        status=ContractStatus(row["status"]),
        created_at=row["created_at"],
        monthly_amount=row["monthly_amount"],
        discount_reason=row["discount_reason"],
        discount_actor_id=row["discount_actor_id"],
        book_fee=row["book_fee"],
        book_package_version_id=row["book_package_version_id"],
    )
    contract._version = row["version"]
    contract._base_version = row["version"]
    return contract


def contract_to_row(contract: FinancialContract, *, tenant_id: str) -> dict:
    """Aggregate -> storage row. ``tenant_id`` AND the legacy ``school_id``
    are both written from the aggregate's tenant (ADR-027 — school_id IS
    tenant_id; single writer, no drift — BCMP-004 mapper precedent)."""
    return {
        "id": str(contract.id),
        "school_id": tenant_id,
        "enrollment_id": contract.enrollment_id,
        "currency": contract.currency,
        "base_amount": contract.base_amount,
        "discount_amount": contract.discount_amount,
        "registration_fee": contract.registration_fee,
        "status": contract.status.value,
        "created_at": contract.created_at or datetime.now(UTC),
        "tenant_id": tenant_id,
        "version": contract.version,
        "monthly_amount": contract.monthly_amount,
        "discount_reason": contract.discount_reason,
        "discount_actor_id": contract.discount_actor_id,
        "book_fee": contract.book_fee,
        "book_package_version_id": contract.book_package_version_id,
    }


def row_to_invoice(row) -> Invoice:
    invoice = Invoice(
        id=InvoiceId(row["id"]),
        tenant_id=row["tenant_id"],
        contract_id=row["contract_id"],
        number=row["number"],
        due_date=row["due_date"],
        amount=row["amount"],
        balance=row["balance"],
        status=InvoiceStatus(row["status"]),
        created_at=row["created_at"],
        period_start=row["period_start"],
        period_end=row["period_end"],
    )
    invoice._version = row["version"]
    invoice._base_version = row["version"]
    return invoice


def invoice_to_row(invoice: Invoice, *, tenant_id: str) -> dict:
    return {
        "id": str(invoice.id),
        "school_id": tenant_id,
        "contract_id": invoice.contract_id,
        "number": invoice.number,
        "due_date": invoice.due_date,
        "amount": invoice.amount,
        "balance": invoice.balance,
        "status": invoice.status.value,
        "created_at": invoice.created_at or datetime.now(UTC),
        "tenant_id": tenant_id,
        "version": invoice.version,
        "period_start": invoice.period_start,
        "period_end": invoice.period_end,
    }


def row_to_invoice_line(row) -> InvoiceLine:
    """P2 — zero-translation line mapper (BR-FIN-007)."""
    return InvoiceLine(
        id=row["id"],
        tenant_id=row["tenant_id"],
        invoice_id=row["invoice_id"],
        line_type=InvoiceLineType(row["line_type"]),
        description=row["description"],
        amount=row["amount"],
        created_at=row["created_at"],
    )


def invoice_line_to_row(line: InvoiceLine, *, tenant_id: str) -> dict:
    return {
        "id": line.id,
        "tenant_id": tenant_id,
        "invoice_id": line.invoice_id,
        "line_type": line.line_type.value,
        "description": line.description,
        "amount": line.amount,
        "created_at": line.created_at or datetime.now(UTC),
    }


def row_to_payment(row) -> Payment:
    payment = Payment(
        id=PaymentId(row["id"]),
        tenant_id=row["tenant_id"],
        invoice_id=row["invoice_id"],
        billing_account_id=row["billing_account_id"],
        amount=row["amount"],
        method=PaymentMethod(row["method"]),
        reference=row["reference"],
        paid_at=row["paid_at"],
    )
    payment._version = row["version"]
    payment._base_version = row["version"]
    return payment


def payment_to_row(payment: Payment, *, tenant_id: str) -> dict:
    return {
        "id": str(payment.id),
        "school_id": tenant_id,
        "invoice_id": payment.invoice_id,
        "billing_account_id": payment.billing_account_id,
        "amount": payment.amount,
        "method": payment.method.value,
        "reference": payment.reference,
        "paid_at": payment.paid_at or datetime.now(UTC),
        "tenant_id": tenant_id,
        "version": payment.version,
    }


def row_to_refund(row) -> Refund:
    """Zero-translation mapper (ADR-040 §15) — the ratified columns map
    1:1; ``status`` is the RECORDED token verbatim; amounts Numeric(12,2)
    parity. Restores version/base-version (certified mapper precedent).
    There is no legacy ``school_id`` to mirror (new table)."""
    refund = Refund(
        id=RefundId(row["id"]),
        tenant_id=row["tenant_id"],
        contract_id=row["contract_id"],
        invoice_id=row["invoice_id"],
        payment_id=row["payment_id"],
        amount=row["amount"],
        reason=row["reason"],
        reason_code=row["reason_code"],
        created_by=row["created_by"],
        status=row["status"],
        return_method=row["return_method"],
        external_reference=row["external_reference"],
        idempotency_key=row["idempotency_key"],
        created_at=row["created_at"],
    )
    refund._version = row["version"]
    refund._base_version = row["version"]
    return refund


def refund_to_row(refund: Refund, *, tenant_id: str) -> dict:
    """Aggregate -> storage row (ADR-040 §15). No school_id mirror:
    refunds is a new table without a legacy counterpart (ADR-040 §7)."""
    return {
        "id": str(refund.id),
        "tenant_id": tenant_id,
        "contract_id": refund.contract_id,
        "invoice_id": refund.invoice_id,
        "payment_id": refund.payment_id,
        "amount": refund.amount,
        "reason": refund.reason,
        "reason_code": refund.reason_code,
        "created_by": refund.created_by,
        "status": refund.status,
        "return_method": refund.return_method,
        "external_reference": refund.external_reference,
        "idempotency_key": refund.idempotency_key,
        "created_at": refund.created_at or datetime.now(UTC),
        "version": refund.version,
    }


def row_to_billing_account(row) -> BillingAccount:
    """ADR-049 §3.1 zero-translation mapper. Restores version/base
    version (certified mapper precedent). No stored balance exists."""
    account = BillingAccount(
        id=BillingAccountId(row["id"]),
        tenant_id=row["tenant_id"],
        currency=row["currency"],
        label=row["label"],
        status=BillingAccountStatus(row["status"]),
        created_at=row["created_at"],
        closed_at=row["closed_at"],
    )
    account._version = row["version"]
    account._base_version = row["version"]
    return account


def billing_account_to_row(
    account: BillingAccount, *, tenant_id: str
) -> dict:
    return {
        "id": str(account.id),
        "tenant_id": tenant_id,
        "currency": account.currency,
        "label": account.label,
        "status": account.status.value,
        "created_at": account.created_at or datetime.now(UTC),
        "closed_at": account.closed_at,
        "version": account.version,
    }


def row_to_payment_allocation(row) -> PaymentAllocation:
    """ADR-050 §3.1 zero-translation mapper — a reversal row carries
    ``reversal_of_id``; ``amount`` stays positive (direction from the
    relation, not the sign)."""
    allocation = PaymentAllocation(
        id=PaymentAllocationId(row["id"]),
        tenant_id=row["tenant_id"],
        billing_account_id=row["billing_account_id"],
        invoice_id=row["invoice_id"],
        amount=row["amount"],
        actor_id=row["actor_id"],
        reason=row["reason"],
        created_at=row["created_at"],
        reversal_of_id=row["reversal_of_id"],
    )
    allocation._version = row["version"]
    allocation._base_version = row["version"]
    return allocation


def payment_allocation_to_row(
    allocation: PaymentAllocation, *, tenant_id: str
) -> dict:
    return {
        "id": str(allocation.id),
        "tenant_id": tenant_id,
        "billing_account_id": allocation.billing_account_id,
        "invoice_id": allocation.invoice_id,
        "amount": allocation.amount,
        "actor_id": allocation.actor_id,
        "reason": allocation.reason,
        "created_at": allocation.created_at or datetime.now(UTC),
        "reversal_of_id": allocation.reversal_of_id,
        "version": allocation.version,
    }


def row_to_book_sale(row, items) -> BookSale:
    """S5 zero-translation mapper — the sale row plus its captured lines.

    Restores version/base version (certified mapper precedent). Lines are
    read separately and passed in; they have no lifecycle of their own.
    """
    sale = BookSale(
        id=BookSaleId(row["id"]),
        tenant_id=row["tenant_id"],
        student_id=row["student_id"],
        enrollment_id=row["enrollment_id"],
        contract_id=row["contract_id"],
        invoice_id=row["invoice_id"],
        currency=row["currency"],
        total_amount=row["total_amount"],
        sold_at=row["sold_at"],
        sold_by=row["sold_by"],
        items=tuple(
            BookSaleItem(
                product_entity_id=item["product_entity_id"],
                product_version_id=item["product_version_id"],
                product_name=item["product_name"],
                quantity=item["quantity"],
                unit_amount=item["unit_amount"],
            )
            for item in items
        ),
        created_at=row["created_at"],
    )
    sale._version = row["version"]
    sale._base_version = row["version"]
    return sale


def book_sale_to_row(sale: BookSale, *, tenant_id: str) -> dict:
    return {
        "id": str(sale.id),
        "tenant_id": tenant_id,
        "student_id": sale.student_id,
        "enrollment_id": sale.enrollment_id,
        "contract_id": sale.contract_id,
        "invoice_id": sale.invoice_id,
        "currency": sale.currency,
        "total_amount": sale.total_amount,
        "sold_at": sale.sold_at,
        "sold_by": sale.sold_by,
        "created_at": sale.created_at or datetime.now(UTC),
        "version": sale.version,
    }


def book_sale_item_to_row(
    item: BookSaleItem, *, tenant_id: str, book_sale_id: str
) -> dict:
    return {
        "id": str(uuid.uuid4()),
        "tenant_id": tenant_id,
        "book_sale_id": book_sale_id,
        "product_entity_id": item.product_entity_id,
        "product_version_id": item.product_version_id,
        "product_name": item.product_name,
        "quantity": item.quantity,
        "unit_amount": item.unit_amount,
        "line_amount": item.line_amount,
        "created_at": datetime.now(UTC),
    }