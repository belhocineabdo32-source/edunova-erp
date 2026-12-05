"""ACT-11 — server-side student-account aggregate (ADR-035 §9, read-only).

Replaces the client-side join `StudentAccounts.tsx` used to perform over
the nested invoice arrays of ``GET /finance/contracts``. The arithmetic is
unchanged; only the place it runs is.

Read-only by construction: this module contains no ``insert``, ``update``
or ``delete``, opens no unit of work and publishes no event. Finance stays
single-writer over its own tables.

What is deliberately absent is as much a part of the contract as what is
here — see
``verification/ACT_11_ENGINEERING_AUTHORIZATION_STUDENT_ACCOUNT_AGGREGATE.md``
§3. In particular ``invoices.due_date`` is never selected: an overdue,
ageing or delinquency figure derived from it would implement one side of
GD-1, which GOV-04 leaves open. There is likewise no grain above the
contract, so no family or sibling total can be expressed here (OD-8).

ADR-048 (monthly billing): for a contract with ``monthly_amount`` the
total is the sum of the invoices actually issued, not the legacy
``base - discount + fee`` contract price. The latter describes a one-shot
contract; a monthly contract has no single total to show.
"""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import and_, case, func, select
from sqlalchemy.orm import Session

from app.application.finance.dtos import StudentAccountDTO
from app.infrastructure.persistence.finance.finance_tables import (
    book_sales_table,
    financial_contracts_table,
    invoices_table,
)


def _money(value: object) -> Decimal:
    """Numeric(12,2) parity. SQLite hands back a float for an aggregate;
    the legacy PG types are exact, so normalize before the DTO."""
    if isinstance(value, Decimal):
        return value
    if value is None:
        return Decimal("0")
    return Decimal(str(value))


class SqlAlchemyStudentAccountReadModel:
    """Tenant-scoped read model — the tenant filter is not optional here.

    Unlike the write-side repositories there is no unscoped mode: an
    aggregate that could be built without a tenant would be a cross-tenant
    total, which ADR-027 does not admit.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def list_by_tenant(self, tenant_id: str) -> list[StudentAccountDTO]:
        # Monthly contracts (ADR-048) have no single contract total: what the
        # account owes is what has actually been invoiced so far. Legacy
        # contracts keep the contract price (base - discount + fee) even
        # before anything is invoiced, exactly as before.
        # S5 — book-sale invoices are separate BOOKS-only invoices on the
        # same contract. For a monthly contract they are already inside
        # SUM(invoices.amount); for a legacy one-shot contract they must be
        # added explicitly, otherwise the total would omit them.
        book_sale_total = (
            select(func.coalesce(func.sum(book_sales_table.c.total_amount), 0))
            .where(
                book_sales_table.c.tenant_id
                == financial_contracts_table.c.tenant_id,
                book_sales_table.c.contract_id
                == financial_contracts_table.c.id,
            )
            .correlate(financial_contracts_table)
            .scalar_subquery()
        )
        total_amount = case(
            (
                financial_contracts_table.c.monthly_amount.is_not(None),
                func.coalesce(func.sum(invoices_table.c.amount), 0),
            ),
            else_=(
                financial_contracts_table.c.base_amount
                - financial_contracts_table.c.discount_amount
                + financial_contracts_table.c.registration_fee
                + func.coalesce(financial_contracts_table.c.book_fee, 0)
                + book_sale_total
            ),
        )
        # Paid is clamped per invoice, exactly as the client join clamped
        # it: a single invoice can never contribute a negative amount, so
        # the unreachable OVERPAID case stays unreachable (F-4).
        invoice_paid = case(
            (
                invoices_table.c.amount - invoices_table.c.balance > 0,
                invoices_table.c.amount - invoices_table.c.balance,
            ),
            else_=0,
        )
        grouped = (
            financial_contracts_table.c.id,
            financial_contracts_table.c.tenant_id,
            financial_contracts_table.c.enrollment_id,
            financial_contracts_table.c.currency,
            financial_contracts_table.c.status,
            financial_contracts_table.c.created_at,
            financial_contracts_table.c.base_amount,
            financial_contracts_table.c.discount_amount,
            financial_contracts_table.c.registration_fee,
            financial_contracts_table.c.book_fee,
            financial_contracts_table.c.monthly_amount,
        )
        stmt = (
            select(
                financial_contracts_table.c.id.label("contract_id"),
                financial_contracts_table.c.tenant_id,
                financial_contracts_table.c.enrollment_id,
                financial_contracts_table.c.currency,
                financial_contracts_table.c.status,
                financial_contracts_table.c.created_at,
                total_amount.label("total_amount"),
                func.coalesce(
                    func.sum(invoices_table.c.balance), 0
                ).label("remaining_amount"),
                func.coalesce(
                    func.sum(invoice_paid), 0
                ).label("paid_amount"),
            )
            .select_from(
                financial_contracts_table.outerjoin(
                    invoices_table,
                    and_(
                        invoices_table.c.contract_id
                        == financial_contracts_table.c.id,
                        invoices_table.c.tenant_id
                        == financial_contracts_table.c.tenant_id,
                    ),
                )
            )
            .where(financial_contracts_table.c.tenant_id == tenant_id)
            .group_by(*grouped)
            .order_by(financial_contracts_table.c.created_at.desc())
        )
        rows = self._session.execute(stmt).mappings().all()
        anchors = self._invoice_anchors(tenant_id)
        return [
            StudentAccountDTO(
                contract_id=row["contract_id"],
                tenant_id=row["tenant_id"],
                enrollment_id=row["enrollment_id"],
                currency=row["currency"],
                contract_status=str(row["status"]),
                total_amount=_money(row["total_amount"]),
                paid_amount=_money(row["paid_amount"]),
                remaining_amount=_money(row["remaining_amount"]),
                invoice_id=anchors.get(row["contract_id"], (None, None))[0],
                invoice_balance=anchors.get(
                    row["contract_id"], (None, None)
                )[1],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def _invoice_anchors(
        self, tenant_id: str
    ) -> dict[str, tuple[str, Decimal]]:
        """The invoice a payment is recorded against, per contract.

        This is row selection, not aggregation: the client previously read
        ``contract.invoices[0]``, which the contract-invoice list orders
        ``created_at`` descending. Picking the same row keeps the payment
        action pointed where it was.
        """
        stmt = (
            select(
                invoices_table.c.id,
                invoices_table.c.contract_id,
                invoices_table.c.balance,
            )
            .where(invoices_table.c.tenant_id == tenant_id)
            .order_by(invoices_table.c.created_at.desc())
        )
        anchors: dict[str, tuple[str, Decimal]] = {}
        for row in self._session.execute(stmt).mappings():
            anchors.setdefault(
                row["contract_id"], (row["id"], _money(row["balance"]))
            )
        return anchors
