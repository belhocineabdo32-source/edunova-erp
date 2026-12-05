"""BCMP-008 (Finance BC) — infrastructure repository tests (ADR-035 §8/§9).

Covers: tenant-scoped reads (cross-tenant get_by_id -> None via
``_scoped``), unscoped-write refusal (add/update require a tenant),
optimistic locking (version-guarded UPDATE -> ConflictError), the
contract/invoice/payment round-trip through the zero-translation mappers
(version + base_version restoration), find/list query parity, and the
legacy ``school_id`` <-> ``tenant_id`` mirror on every write (ADR-027 —
single writer, no drift).
"""

from __future__ import annotations

import pytest
from sqlalchemy import select

from app.domains.finance.identifiers import (
    FinancialContractId,
)
from app.domains.finance.value_objects.contract_status import ContractStatus
from app.domains.finance.value_objects.invoice_line_type import InvoiceLineType
from app.domains.finance.value_objects.invoice_status import InvoiceStatus
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.finance.finance_tables import (
    financial_contracts_table,
    invoices_table,
)
from app.infrastructure.persistence.finance.financial_contract_repository import (
    SqlAlchemyFinancialContractRepository,
)
from app.infrastructure.persistence.finance.invoice_repository import (
    SqlAlchemyInvoiceRepository,
)
from app.infrastructure.persistence.finance.payment_repository import (
    SqlAlchemyPaymentRepository,
)


class TestTenantScoping:
    def test_cross_tenant_get_returns_none(self, session, seed) -> None:
        seeded = seed()
        contract_id = seeded["contract"].id
        foreign = SqlAlchemyFinancialContractRepository(
            session, tenant_id="school-2"
        )
        assert foreign.get_by_id(contract_id) is None

    def test_cross_tenant_find_by_enrollment_returns_none(
        self, session, seed
    ) -> None:
        seed()
        foreign = SqlAlchemyFinancialContractRepository(
            session, tenant_id="school-2"
        )
        assert (
            foreign.find_by_enrollment("school-2", "enr-1") is None
        )

    def test_unscoped_get_by_id_returns_row(self, session, seed) -> None:
        """Reads stay legal without a tenant scope (P3 — the ownership
        probe path reads unscoped)."""
        seeded = seed()
        unscoped = SqlAlchemyFinancialContractRepository(session)
        found = unscoped.get_by_id(seeded["contract"].id)
        assert found is not None
        assert found.tenant_id == "school-1"

    def test_unscoped_add_refused(self, session) -> None:
        from decimal import Decimal

        from app.domains.finance.entities.financial_contract import (
            FinancialContract,
        )

        repo = SqlAlchemyFinancialContractRepository(session)
        contract = FinancialContract.create(
            tenant_id="school-1",
            enrollment_id="enr-x",
            currency="DZD",
            base_amount=Decimal("10.00"),
            discount_amount=Decimal("0.00"),
            registration_fee=Decimal("0.00"),
        )
        with pytest.raises(ValueError):
            repo.add(contract)

    def test_unscoped_update_refused(self, session, seed) -> None:
        seeded = seed()
        repo = SqlAlchemyFinancialContractRepository(session)
        with pytest.raises(ValueError):
            repo.update(seeded["contract"])


class TestMailboxRoundTrip:
    def test_contract_round_trip(self, session, seed) -> None:
        seeded = seed()
        contract = seeded["contract"]
        assert contract is not None
        assert contract.enrollment_id == "enr-1"
        assert contract.status is ContractStatus.ACTIVE
        assert contract.tenant_id == "school-1"
        assert contract.version == 1
        assert contract._base_version == 1

    def test_invoice_round_trip(self, session, seed) -> None:
        seeded = seed()
        invoice = seeded["invoice"]
        assert invoice is not None
        assert invoice.contract_id == str(seeded["contract"].id)
        assert invoice.amount == invoice.balance
        assert invoice.status is InvoiceStatus.PENDING

    def test_invoice_lines_round_trip(self, session, seed) -> None:
        seeded = seed()
        repo = SqlAlchemyInvoiceRepository(session, tenant_id="school-1")
        loaded = repo.get_by_id(seeded["invoice"].id)
        assert loaded is not None
        assert len(loaded.lines) == 1
        line = loaded.lines[0]
        assert line.line_type is InvoiceLineType.TUITION
        assert line.amount == loaded.amount
        assert line.tenant_id == "school-1"
        assert line.invoice_id == str(loaded.id)

    def test_payment_round_trip(self, session, seed) -> None:
        seeded = seed()
        payment = seeded["payment"]
        assert payment is not None
        assert payment.invoice_id == str(seeded["invoice"].id)
        assert payment.amount == 100
        assert payment.reference is None

    def test_school_id_mirrors_tenant_id(self, session, seed) -> None:
        """ADR-027: every write carries BOTH school_id and tenant_id from
        the aggregate tenant (legacy column NOT NULL — no drift)."""
        seeded = seed()
        rows = (
            session.execute(
                select(
                    financial_contracts_table.c.school_id,
                    financial_contracts_table.c.tenant_id,
                ).where(
                    financial_contracts_table.c.id
                    == str(seeded["contract"].id)
                )
            )
            .mappings()
            .one()
        )
        assert rows["school_id"] == "school-1"
        assert rows["tenant_id"] == "school-1"
        irows = (
            session.execute(
                select(
                    invoices_table.c.school_id, invoices_table.c.tenant_id
                )
            )
            .mappings()
            .all()
        )
        assert all(r["school_id"] == r["tenant_id"] for r in irows)


class TestVersionGuard:
    def test_update_conflict_raises(self, session, seed) -> None:
        seeded = seed()
        contract = seeded["contract"]
        repo = SqlAlchemyFinancialContractRepository(
            session, tenant_id="school-1"
        )
        # Simulate a concurrent modification (version bump behind the
        # aggregate's back).
        session.execute(
            financial_contracts_table.update()
            .where(financial_contracts_table.c.id == str(contract.id))
            .values(version=99)
        )
        session.commit()
        contract.status = ContractStatus.CANCELLED
        with pytest.raises(ConflictError):
            repo.update(contract)

    def test_invoice_version_guard(self, session, seed) -> None:
        seeded = seed()
        invoice = seeded["invoice"]
        repo = SqlAlchemyInvoiceRepository(session, tenant_id="school-1")
        session.execute(
            invoices_table.update()
            .where(invoices_table.c.id == str(invoice.id))
            .values(version=99)
        )
        session.commit()
        invoice.balance = 0
        with pytest.raises(ConflictError):
            repo.update(invoice)

    def test_happy_update_bumps_base_version(self, session, seed) -> None:
        seeded = seed()
        contract = seeded["contract"]
        repo = SqlAlchemyFinancialContractRepository(
            session, tenant_id="school-1"
        )
        contract.cancel()
        repo.update(contract)
        session.commit()
        assert contract._base_version == 2
        reloaded = repo.get_by_id(contract.id)
        assert reloaded is not None
        assert reloaded.status is ContractStatus.CANCELLED
        assert reloaded.version == 2


class TestListFind:
    def test_list_by_tenant(self, session, seed) -> None:
        seed()
        seed(tenant_id="school-2", enrollment="enr-9")
        repo = SqlAlchemyFinancialContractRepository(
            session, tenant_id="school-1"
        )
        rows = repo.list_by_tenant("school-1")
        assert len(rows) == 1
        assert rows[0].enrollment_id == "enr-1"

    def test_find_by_enrollment(self, session, seed) -> None:
        seeded = seed()
        repo = SqlAlchemyFinancialContractRepository(
            session, tenant_id="school-1"
        )
        found = repo.find_by_enrollment("school-1", "enr-1")
        assert found is not None
        assert found.id == seeded["contract"].id
        assert (
            repo.find_by_enrollment("school-1", "nope") is None
        )

    def test_invoice_and_payment_lists(self, session, seed) -> None:
        seeded = seed()
        i_repo = SqlAlchemyInvoiceRepository(session, tenant_id="school-1")
        p_repo = SqlAlchemyPaymentRepository(session, tenant_id="school-1")
        invoices = i_repo.list_by_contract(
            "school-1", str(seeded["contract"].id)
        )
        assert len(invoices) == 1
        assert i_repo.list_by_contract("school-1", "missing") == []
        payments = p_repo.list_by_invoice(
            "school-1", str(seeded["invoice"].id)
        )
        assert len(payments) == 1
        assert p_repo.list_by_invoice("school-1", "missing") == []

    def test_exists_by_id(self, session, seed) -> None:
        seeded = seed()
        repo = SqlAlchemyFinancialContractRepository(
            session, tenant_id="school-1"
        )
        assert repo.exists_by_id(seeded["contract"].id) is True
        assert repo.exists_by_id(FinancialContractId("missing")) is False