from __future__ import annotations

from datetime import date

from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from app.domains.finance.entities.invoice import Invoice
from app.domains.finance.identifiers import InvoiceId
from app.domains.finance.repositories import InvoiceRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.finance.finance_mapper import (
    invoice_line_to_row,
    invoice_to_row,
    row_to_invoice,
    row_to_invoice_line,
)
from app.infrastructure.persistence.finance.finance_tables import (
    invoice_lines_table,
    invoices_table,
)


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

    def _lines_for(
        self, invoice_ids: list[str]
    ) -> dict[str, tuple]:
        """P2 — load the money components for a batch of invoices in one
        query (tenant-scoped), keyed by ``invoice_id``."""
        if not invoice_ids:
            return {}
        query = select(invoice_lines_table).where(
            invoice_lines_table.c.invoice_id.in_(invoice_ids)
        )
        if self._tenant_id is not None:
            query = query.where(
                invoice_lines_table.c.tenant_id == self._tenant_id
            )
        rows = (
            self._session.execute(
                query.order_by(invoice_lines_table.c.created_at)
            )
            .mappings()
            .all()
        )
        grouped: dict[str, list] = {}
        for row in rows:
            grouped.setdefault(row["invoice_id"], []).append(
                row_to_invoice_line(row)
            )
        return {key: tuple(value) for key, value in grouped.items()}

    def _attach_lines(self, invoices: list[Invoice]) -> list[Invoice]:
        grouped = self._lines_for([str(invoice.id) for invoice in invoices])
        for invoice in invoices:
            invoice.lines = grouped.get(str(invoice.id), ())
        return invoices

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
        if row is None:
            return None
        return self._attach_lines([row_to_invoice(row)])[0]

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
        return self._attach_lines([row_to_invoice(r) for r in rows])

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
        return self._attach_lines([row_to_invoice(r) for r in rows])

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
        if row is None:
            return None
        return self._attach_lines([row_to_invoice(row)])[0]

    # ---- writes ----------------------------------------------------------

    def add(self, invoice: Invoice) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(invoices_table).values(
                **invoice_to_row(invoice, tenant_id=self._tenant_id)
            )
        )
        for line in invoice.lines:
            self._session.execute(
                insert(invoice_lines_table).values(
                    **invoice_line_to_row(line, tenant_id=self._tenant_id)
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