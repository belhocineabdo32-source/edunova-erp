from __future__ import annotations

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.domains.finance.entities.payment_allocation import PaymentAllocation
from app.domains.finance.identifiers import PaymentAllocationId
from app.domains.finance.repositories import PaymentAllocationRepository
from app.infrastructure.persistence.finance.finance_mapper import (
    payment_allocation_to_row,
    row_to_payment_allocation,
)
from app.infrastructure.persistence.finance.finance_tables import (
    payment_allocations_table,
)


class SqlAlchemyPaymentAllocationRepository(PaymentAllocationRepository):
    """Tenant-scoped allocation repository (ADR-050) — add-only:
    allocations are audited facts (``A-5``; no update/delete path)."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(
                payment_allocations_table.c.tenant_id == self._tenant_id
            )
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(
        self, id: PaymentAllocationId
    ) -> PaymentAllocation | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(payment_allocations_table).where(
                        payment_allocations_table.c.id == str(id)
                    )
                )
            )
            .mappings()
            .first()
        )
        return row_to_payment_allocation(row) if row is not None else None

    def exists_by_id(self, id: PaymentAllocationId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_account(
        self, tenant_id: str, billing_account_id: str
    ) -> list[PaymentAllocation]:
        rows = (
            self._session.execute(
                select(payment_allocations_table)
                .where(payment_allocations_table.c.tenant_id == tenant_id)
                .where(
                    payment_allocations_table.c.billing_account_id
                    == billing_account_id
                )
                .order_by(payment_allocations_table.c.created_at)
            )
            .mappings()
            .all()
        )
        return [row_to_payment_allocation(row) for row in rows]

    def find_reversal_of(
        self, tenant_id: str, allocation_id: str
    ) -> PaymentAllocation | None:
        row = (
            self._session.execute(
                select(payment_allocations_table)
                .where(payment_allocations_table.c.tenant_id == tenant_id)
                .where(
                    payment_allocations_table.c.reversal_of_id
                    == allocation_id
                )
            )
            .mappings()
            .first()
        )
        return row_to_payment_allocation(row) if row is not None else None

    # ---- writes ----------------------------------------------------------

    def add(self, allocation: PaymentAllocation) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(payment_allocations_table).values(
                **payment_allocation_to_row(
                    allocation, tenant_id=self._tenant_id
                )
            )
        )
