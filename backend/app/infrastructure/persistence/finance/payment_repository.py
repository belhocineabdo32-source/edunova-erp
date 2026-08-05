from __future__ import annotations

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.domains.finance.entities.payment import Payment
from app.domains.finance.identifiers import PaymentId
from app.domains.finance.repositories import PaymentRepository
from app.infrastructure.persistence.finance.finance_mapper import (
    payment_to_row,
    row_to_payment,
)
from app.infrastructure.persistence.finance.finance_tables import payments_table


class SqlAlchemyPaymentRepository(PaymentRepository):
    """Tenant-scoped Payment repository (ADR-035 §9, P3) — payments are
    append-only in the ratified surface (no update path): ``_scoped``
    reads, unscoped writes refused, commit-free (UoW owns transactions),
    single writer (Finance writes ``payments`` only)."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(payments_table.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: PaymentId) -> Payment | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(payments_table).where(
                        payments_table.c.id == str(id)
                    )
                )
            )
            .mappings()
            .first()
        )
        return row_to_payment(row) if row is not None else None

    def exists_by_id(self, id: PaymentId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_invoice(
        self, tenant_id: str, invoice_id: str
    ) -> list[Payment]:
        rows = (
            self._session.execute(
                select(payments_table)
                .where(payments_table.c.tenant_id == tenant_id)
                .where(payments_table.c.invoice_id == invoice_id)
                .order_by(payments_table.c.paid_at.asc())
            )
            .mappings()
            .all()
        )
        return [row_to_payment(r) for r in rows]

    # ---- writes ----------------------------------------------------------

    def add(self, payment: Payment) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(payments_table).values(
                **payment_to_row(payment, tenant_id=self._tenant_id)
            )
        )