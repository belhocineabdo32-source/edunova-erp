from __future__ import annotations

from datetime import date

from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from app.domains.finance.entities.invoice import Invoice
from app.domains.finance.identifiers import InvoiceId
from app.domains.finance.repositories import InvoiceRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.finance.finance_mapper import (
    invoice_to_row,
    row_to_invoice,
)
from app.infrastructure.persistence.finance.finance_tables import invoices_table


class SqlAlchemyInvoiceRepository(InvoiceRepository):
    """Tenant-scoped Invoice repository (ADR-035 §9, P3) — same certified
    contract as the FinancialContract repository: ``_scoped`` reads,
    unscoped writes refused, version-guarded UPDATE -> ConflictError (P4),
    commit-free (UoW owns transactions), single writer (Finance writes
    ``invoices`` only)."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(invoices_table.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: InvoiceId) -> Invoice | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(invoices_table).where(
                        invoices_table.c.id == str(id)
                    )
                )
            )
            .mappings()
            .first()
        )
        return row_to_invoice(row) if row is not None else None

    def exists_by_id(self, id: InvoiceId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str) -> list[Invoice]:
        rows = (
            self._session.execute(
                select(invoices_table)
                .where(invoices_table.c.tenant_id == tenant_id)
                .order_by(invoices_table.c.created_at.desc())
            )
            .mappings()
            .all()
        )
        return [row_to_invoice(r) for r in rows]

    def list_by_contract(
        self, tenant_id: str, contract_id: str
    ) -> list[Invoice]:
        rows = (
            self._session.execute(
                select(invoices_table)
                .where(invoices_table.c.tenant_id == tenant_id)
                .where(invoices_table.c.contract_id == contract_id)
                .order_by(invoices_table.c.created_at.desc())
            )
            .mappings()
            .all()
        )
        return [row_to_invoice(r) for r in rows]

    def find_by_contract_period(
        self, tenant_id: str, contract_id: str, period_start: date
    ) -> Invoice | None:
        """ADR-048 idempotency read — the invoice for one contract period."""
        row = (
            self._session.execute(
                select(invoices_table)
                .where(invoices_table.c.tenant_id == tenant_id)
                .where(invoices_table.c.contract_id == contract_id)
                .where(invoices_table.c.period_start == period_start)
            )
            .mappings()
            .first()
        )
        return row_to_invoice(row) if row is not None else None

    # ---- writes ----------------------------------------------------------

    def add(self, invoice: Invoice) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(invoices_table).values(
                **invoice_to_row(invoice, tenant_id=self._tenant_id)
            )
        )

    def update(self, invoice: Invoice) -> None:
        """Version-guarded aggregate UPDATE (P4) — balance/status changes
        from payment application (RecordPayment)."""
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = invoice._base_version
        result = self._session.execute(
            self._scoped(
                update(invoices_table)
                .where(invoices_table.c.id == str(invoice.id))
                .where(invoices_table.c.version == expected_version)
            ).values(
                **invoice_to_row(invoice, tenant_id=self._tenant_id)
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Invoice",
                detail=(
                    f"Invoice {invoice.id} was modified by another "
                    "transaction"
                ),
            )
        invoice._base_version = invoice.version