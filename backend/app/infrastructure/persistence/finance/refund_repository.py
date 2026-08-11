from __future__ import annotations

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.domains.finance.entities.refund import Refund
from app.domains.finance.identifiers import RefundId
from app.domains.finance.repositories import RefundRepository
from app.infrastructure.persistence.finance.finance_mapper import (
    refund_to_row,
    row_to_refund,
)
from app.infrastructure.persistence.finance.finance_tables import refunds_table


class SqlAlchemyRefundRepository(RefundRepository):
    """Tenant-scoped Refund repository (ADR-040 §15).

    - every query/write filtered by ``tenant_id`` (``_scoped``); unscoped
      writes refused (ADR-028 §9)
    - commit-free: no commit/rollback here — UoW owns transactions
    - ADD-ONLY: refunds are immutable financial facts (A-5/A-6 extended)
      — no update/delete path exists; ``version`` is stored per ADR-040
      §7 (A-8 holds vacuously until a ratified mutation)
    - idempotency: ``uq_refund_idempotency_per_tenant`` (tenant_id,
      idempotency_key) — DB-level uniqueness so a concurrent duplicate
      submission can never double-refund (A-7; ADR-040 §15
      implementation-review resolution)
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(refunds_table.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: RefundId) -> Refund | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(refunds_table).where(refunds_table.c.id == str(id))
                )
            )
            .mappings()
            .first()
        )
        return row_to_refund(row) if row is not None else None

    def exists_by_id(self, id: RefundId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_invoice(
        self, tenant_id: str, invoice_id: str
    ) -> list[Refund]:
        rows = (
            self._session.execute(
                select(refunds_table)
                .where(refunds_table.c.tenant_id == tenant_id)
                .where(refunds_table.c.invoice_id == invoice_id)
                .order_by(refunds_table.c.created_at.asc())
            )
            .mappings()
            .all()
        )
        return [row_to_refund(r) for r in rows]

    def list_by_contract(
        self, tenant_id: str, contract_id: str
    ) -> list[Refund]:
        rows = (
            self._session.execute(
                select(refunds_table)
                .where(refunds_table.c.tenant_id == tenant_id)
                .where(refunds_table.c.contract_id == contract_id)
                .order_by(refunds_table.c.created_at.asc())
            )
            .mappings()
            .all()
        )
        return [row_to_refund(r) for r in rows]

    def find_by_idempotency_key(
        self, tenant_id: str, idempotency_key: str
    ) -> Refund | None:
        row = (
            self._session.execute(
                select(refunds_table)
                .where(refunds_table.c.tenant_id == tenant_id)
                .where(refunds_table.c.idempotency_key == idempotency_key)
            )
            .mappings()
            .first()
        )
        return row_to_refund(row) if row is not None else None

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, refund: Refund) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(refunds_table).values(
                **refund_to_row(refund, tenant_id=self._tenant_id)
            )
        )
