from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.engine import RowMapping

from app.domains.finance.aggregates.billing_account import (
    BillingAccount,
    PaymentRequestEntity,
)
from app.domains.finance.entities.billing_contact import BillingContact
from app.domains.finance.entities.credit_transfer import CreditTransfer
from app.domains.finance.entities.financial_discount import FinancialDiscount
from app.domains.finance.entities.ledger_entry import LedgerEntry
from app.domains.finance.entities.payment import Payment
from app.domains.finance.entities.payment_allocation import PaymentAllocation
from app.domains.finance.entities.payment_request_line_item import (
    PaymentRequestLineItem,
)
from app.domains.finance.entities.refund import Refund
from app.domains.finance.value_objects.money import Money
from app.domains.shared.concurrency_token import ConcurrencyToken


def _money_to_float(m: Money) -> float:
    return float(m.amount)


def _float_to_money(v: float | None) -> Money:
    if v is None:
        return Money(amount=Decimal(0))
    return Money(amount=Decimal(str(v)))


def _line_item_to_dict(li: PaymentRequestLineItem) -> dict:
    return {
        "id": li.id,
        "fee_type": li.fee_type.value if hasattr(li.fee_type, "value") else li.fee_type,
        "description": li.description,
        "amount": _money_to_float(li.amount),
        "quantity": li.quantity,
    }


def _dict_to_line_item(d: dict) -> PaymentRequestLineItem:
    from app.domains.finance.value_objects.fee_type import FeeType
    return PaymentRequestLineItem(
        id=d["id"],
        fee_type=FeeType(d["fee_type"]),
        description=d["description"],
        amount=Money(amount=Decimal(str(d["amount"]))),
        quantity=d.get("quantity", 1),
    )


def _discount_to_dict(d: FinancialDiscount) -> dict:
    return {
        "id": d.id,
        "type": d.type.value if hasattr(d.type, "value") else d.type,
        "value": d.value,
        "reason": d.reason,
        "authorized_by": d.authorized_by,
        "applied_at": d.applied_at.isoformat() if d.applied_at else None,
    }


def _dict_to_discount(d: dict) -> FinancialDiscount:
    from app.domains.finance.value_objects.discount_type import DiscountType
    applied_at = datetime.fromisoformat(d["applied_at"]) if d.get("applied_at") else datetime.now(timezone.utc)
    return FinancialDiscount(
        id=d["id"],
        type=DiscountType(d["type"]),
        value=d["value"],
        reason=d["reason"],
        authorized_by=d["authorized_by"],
        applied_at=applied_at,
    )


def _allocation_to_dict(a: PaymentAllocation) -> dict:
    return {
        "id": a.id,
        "payment_id": a.payment_id,
        "amount": _money_to_float(a.amount),
        "allocated_at": a.allocated_at.isoformat() if a.allocated_at else None,
    }


def _dict_to_allocation(d: dict) -> PaymentAllocation:
    allocated_at = datetime.fromisoformat(d["allocated_at"]) if d.get("allocated_at") else datetime.now(timezone.utc)
    return PaymentAllocation(
        id=d["id"],
        payment_id=d["payment_id"],
        amount=Money(amount=Decimal(str(d["amount"]))),
        allocated_at=allocated_at,
    )


def billing_account_to_row(account: BillingAccount) -> dict:
    return {
        "id": account.id,
        "student_id": account.student_id,
        "billing_contact_id": account.billing_contact_id,
        "billing_contact": json.dumps(
            {
                "id": account.billing_contact.id,
                "name": account.billing_contact.name,
                "email": account.billing_contact.email,
                "phone": account.billing_contact.phone,
            }
        ) if account.billing_contact else None,
        "status": account.status,
        "receipt_counter": account._receipt_counter,
        "version": account.version,
    }


def row_to_billing_account(row: RowMapping) -> BillingAccount:
    account = BillingAccount(
        id=row["id"],
        student_id=row["student_id"],
        billing_contact_id=row.get("billing_contact_id"),
        status=row.get("status", "ACTIVE"),
    )
    if row.get("billing_contact"):
        bc_data = json.loads(row["billing_contact"])
        object.__setattr__(
            account, "billing_contact",
            BillingContact(
                id=bc_data["id"],
                name=bc_data["name"],
                email=bc_data["email"],
                phone=bc_data["phone"],
            ),
        )
    if row.get("receipt_counter"):
        object.__setattr__(account, "_receipt_counter", row["receipt_counter"])
    _set_version(account, row)
    return account


def _set_version(account: BillingAccount, row: RowMapping) -> None:
    object.__setattr__(account, "_concurrency_token", ConcurrencyToken(version=row["version"]))
    object.__setattr__(account, "_base_token", ConcurrencyToken(version=row["version"]))


def payment_request_to_row(pr: PaymentRequestEntity, billing_account_id: str) -> dict:
    return {
        "id": pr.payment_request_id,
        "billing_account_id": billing_account_id,
        "enrollment_id": pr.enrollment_id,
        "study_contract_id": pr.study_contract_id,
        "group_id": pr.group_id,
        "period_start": pr.period_start,
        "period_end": pr.period_end,
        "due_date": pr.due_date,
        "status": pr.status,
        "subtotal_amount": _money_to_float(pr.subtotal),
        "discount_total_amount": _money_to_float(pr.discount_total),
        "line_items_json": json.dumps([_line_item_to_dict(li) for li in pr.line_items]) if pr.line_items else "[]",
        "discounts_json": json.dumps([_discount_to_dict(d) for d in pr.discounts]) if pr.discounts else "[]",
        "allocations_json": json.dumps([_allocation_to_dict(a) for a in pr.allocations]) if pr.allocations else "[]",
        "version": 1,
    }


def row_to_payment_request(row: RowMapping) -> PaymentRequestEntity:
    pr = PaymentRequestEntity(
        payment_request_id=row["id"],
        enrollment_id=row.get("enrollment_id", ""),
        study_contract_id=row.get("study_contract_id"),
        group_id=row.get("group_id", ""),
        period_start=row.get("period_start"),
        period_end=row.get("period_end"),
        due_date=row.get("due_date"),
        status=row.get("status", "DRAFT"),
        subtotal=_float_to_money(row.get("subtotal_amount")),
        discount_total=_float_to_money(row.get("discount_total_amount")),
    )
    if row.get("line_items_json"):
        items = json.loads(row["line_items_json"])
        pr.line_items = [_dict_to_line_item(i) for i in items]
    if row.get("discounts_json"):
        discounts = json.loads(row["discounts_json"])
        pr.discounts = [_dict_to_discount(d) for d in discounts]
    if row.get("allocations_json"):
        allocs = json.loads(row["allocations_json"])
        pr.allocations = [_dict_to_allocation(a) for a in allocs]
    return pr


def payment_to_row(p: Payment, billing_account_id: str) -> dict:
    return {
        "id": p.id,
        "billing_account_id": billing_account_id,
        "amount": _money_to_float(p.amount),
        "method": p.method.value if hasattr(p.method, "value") else p.method,
        "cash_session_id": p.cash_session_id,
        "received_by": p.received_by,
        "received_at": p.received_at,
        "receipt_number": p.receipt_number,
        "version": 1,
    }


def row_to_payment(row: RowMapping) -> Payment:
    return Payment(
        id=row["id"],
        amount=_float_to_money(row["amount"]),
        method=row.get("method", "CASH"),
        cash_session_id=row.get("cash_session_id"),
        received_by=row.get("received_by", ""),
        receipt_number=row.get("receipt_number", ""),
        received_at=row.get("received_at") or datetime.now(timezone.utc),
    )


def refund_to_row(r: Refund, billing_account_id: str, payment_request_id: str) -> dict:
    return {
        "id": r.id,
        "billing_account_id": billing_account_id,
        "payment_request_id": payment_request_id,
        "amount": _money_to_float(r.amount),
        "type": r.type.value if hasattr(r.type, "value") else r.type,
        "reason": r.reason,
        "authorized_by": r.authorized_by,
        "processed_at": r.processed_at,
        "version": 1,
    }


def row_to_refund(row: RowMapping) -> Refund:
    from app.domains.finance.value_objects.refund_type import RefundType
    return Refund(
        id=row["id"],
        amount=_float_to_money(row["amount"]),
        type=RefundType(row["type"]),
        reason=row.get("reason", ""),
        authorized_by=row.get("authorized_by", ""),
        processed_at=row.get("processed_at") or datetime.now(timezone.utc),
    )


def credit_transfer_to_row(ct: CreditTransfer, billing_account_id: str) -> dict:
    return {
        "id": ct.id,
        "billing_account_id": billing_account_id,
        "target_billing_account_id": ct.target_billing_account_id,
        "amount": _money_to_float(ct.amount),
        "authorized_by": ct.authorized_by,
        "transferred_at": ct.transferred_at,
        "version": 1,
    }


def row_to_credit_transfer(row: RowMapping) -> CreditTransfer:
    return CreditTransfer(
        id=row["id"],
        target_billing_account_id=row["target_billing_account_id"],
        amount=_float_to_money(row["amount"]),
        authorized_by=row.get("authorized_by", ""),
        transferred_at=row.get("transferred_at") or datetime.now(timezone.utc),
    )


def ledger_entry_to_row(e: LedgerEntry, billing_account_id: str) -> dict:
    return {
        "id": e.id,
        "billing_account_id": billing_account_id,
        "entry_type": e.entry_type.value if hasattr(e.entry_type, "value") else e.entry_type,
        "amount": _money_to_float(e.amount),
        "description": e.description,
        "reference_id": e.reference_id,
        "reference_type": e.reference_type,
        "recorded_at": e.recorded_at,
    }


def row_to_ledger_entry(row: RowMapping) -> LedgerEntry:
    from app.domains.finance.value_objects.ledger_entry_type import LedgerEntryType
    return LedgerEntry(
        id=row["id"],
        entry_type=LedgerEntryType(row["entry_type"]),
        amount=_float_to_money(row["amount"]),
        description=row.get("description", ""),
        reference_id=row.get("reference_id"),
        reference_type=row.get("reference_type"),
        recorded_at=row.get("recorded_at") or datetime.now(timezone.utc),
    )
