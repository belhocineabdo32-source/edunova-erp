"""BCMP-014 (Finance v1.1) — refund repository tests (ADR-040 §15).

Covers the add-only SqlAlchemyRefundRepository: tenant-scoped reads
(cross-tenant get_by_id/list -> empty via ``_scoped``), unscoped-write
refusal (add requires a tenant — ADR-028 §9), the zero-translation
round-trip (version + base_version restoration, RECORDED status token,
optional RT-4 data, idempotency_key), the read surface (get_by_id /
list_by_invoice / list_by_contract / find_by_idempotency_key), the
DB-level idempotency unique constraint (tenant_id, idempotency_key) —
duplicate (tenant, key) raises IntegrityError even across concurrent
duplicate submissions (A-7), the tenant-scoped variant of the unique
constraint (same key under a different tenant is legal), and the
immutable-fact surface (no update/delete repository path exists).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domains.finance.entities.financial_contract import FinancialContract
from app.domains.finance.entities.invoice import Invoice
from app.domains.finance.entities.payment import Payment
from app.domains.finance.entities.refund import (
    REFUND_STATUS_RECORDED,
    Refund,
)
from app.domains.finance.value_objects.payment_method import PaymentMethod
from app.infrastructure.persistence.finance.finance_tables import (
    financial_contracts_table,
    invoice_lines_table,
    invoices_table,
    payments_table,
    refunds_table,
)
from app.infrastructure.persistence.finance.refund_repository import (
    SqlAlchemyRefundRepository,
)


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    # ADR-040 §15 core shapes — the refunds table plus its referenced
    # certified tables (single-writer anchors; sqlite FK-less mirror).
    financial_contracts_table.create(engine)
    invoices_table.create(engine)
    invoice_lines_table.create(engine)
    payments_table.create(engine)
    refunds_table.create(engine)
    yield engine
    refunds_table.drop(engine)
    payments_table.drop(engine)
    invoice_lines_table.drop(engine)
    invoices_table.drop(engine)
    financial_contracts_table.drop(engine)


@pytest.fixture
def session(engine):
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()


def _seed_refund(
    session: Session,
    *,
    tenant_id: str = "school-1",
    amount: Decimal = Decimal("100.00"),
    idempotency_key: str = "key-1",
    reason: str = "Enrollment cancelled (BCMP-014)",
) -> Refund:
    """Contract + invoice + payment + refund through the repos (the
    test owns commit — UoW parity)."""
    from app.infrastructure.persistence.finance.financial_contract_repository import (
        SqlAlchemyFinancialContractRepository,
    )
    from app.infrastructure.persistence.finance.invoice_repository import (
        SqlAlchemyInvoiceRepository,
    )
    from app.infrastructure.persistence.finance.payment_repository import (
        SqlAlchemyPaymentRepository,
    )

    c_repo = SqlAlchemyFinancialContractRepository(
        session, tenant_id=tenant_id
    )
    i_repo = SqlAlchemyInvoiceRepository(session, tenant_id=tenant_id)
    p_repo = SqlAlchemyPaymentRepository(session, tenant_id=tenant_id)
    r_repo = SqlAlchemyRefundRepository(session, tenant_id=tenant_id)
    contract = FinancialContract.create(
        tenant_id=tenant_id,
        enrollment_id="enr-1",
        currency="DZD",
        base_amount=Decimal("1000.00"),
        discount_amount=Decimal("100.00"),
        registration_fee=Decimal("50.00"),
        discount_reason="P2 test discount",
    )
    invoice = Invoice.create(
        tenant_id=tenant_id,
        contract_id=str(contract.id),
        number=f"INV-{str(contract.id)[:8].upper()}",
        due_date=date(2026, 9, 1),
        amount=Decimal("950.00"),
    )
    payment = Payment.create(
        tenant_id=tenant_id,
        invoice_id=str(invoice.id),
        enrollment_id="enr-1",
        amount=amount,
        method=PaymentMethod.CASH,
    )
    refund = Refund.create(
        tenant_id=tenant_id,
        contract_id=str(contract.id),
        invoice_id=str(invoice.id),
        amount=amount,
        reason=reason,
        idempotency_key=idempotency_key,
    )
    c_repo.add(contract)
    i_repo.add(invoice)
    p_repo.add(payment)
    r_repo.add(refund)
    session.commit()
    return r_repo.get_by_id(refund.id)


class TestRefundRoundTrip:
    def test_add_and_get_by_id_round_trip(self, session) -> None:
        refund = _seed_refund(session)
        assert refund is not None
        assert refund.tenant_id == "school-1"
        assert refund.status == REFUND_STATUS_RECORDED
        assert refund.amount == Decimal("100.00")
        assert refund.reason == "Enrollment cancelled (BCMP-014)"
        assert refund.idempotency_key == "key-1"
        assert refund.version == 1
        assert refund._base_version == 1

    def test_optional_rt4_data_round_trip(self, session) -> None:
        refund = _seed_refund(session)
        refund_id = refund.id
        from app.infrastructure.persistence.finance.refund_repository import (
            SqlAlchemyRefundRepository,
        )

        repo = SqlAlchemyRefundRepository(session, tenant_id="school-1")
        repo.add(
            Refund.create(
                tenant_id="school-1",
                contract_id=refund.contract_id,
                invoice_id=refund.invoice_id,
                amount=Decimal("20.00"),
                reason="Partial (RT-4)",
                idempotency_key="key-2",
                return_method="BANK_TRANSFER",
                external_reference="REF-7",
            )
        )
        session.commit()
        loaded = repo.get_by_id(refund_id)
        assert loaded is not None
        second = repo.find_by_idempotency_key("school-1", "key-2")
        assert second is not None
        assert second.return_method == "BANK_TRANSFER"
        assert second.external_reference == "REF-7"

    def test_list_by_invoice_and_contract(self, session) -> None:
        first = _seed_refund(session, idempotency_key="key-1")
        repo = SqlAlchemyRefundRepository(session, tenant_id="school-1")
        repo.add(
            Refund.create(
                tenant_id="school-1",
                contract_id=first.contract_id,
                invoice_id=first.invoice_id,
                amount=Decimal("20.00"),
                reason="Second refund",
                idempotency_key="key-2",
            )
        )
        session.commit()
        by_invoice = repo.list_by_invoice("school-1", first.invoice_id)
        assert len(by_invoice) == 2
        by_contract = repo.list_by_contract("school-1", first.contract_id)
        assert len(by_contract) == 2


class TestRefundIdempotency:
    def test_duplicate_tenant_key_rejected(self, session) -> None:
        _seed_refund(session, idempotency_key="key-1")
        repo = SqlAlchemyRefundRepository(session, tenant_id="school-1")
        first = repo.find_by_idempotency_key("school-1", "key-1")
        assert first is not None
        # A concurrent duplicate submission (same tenant + key) is
        # rejected at the DB level — A-7 can never double-refund.
        with pytest.raises(IntegrityError):
            repo.add(
                Refund.create(
                    tenant_id="school-1",
                    contract_id=first.contract_id,
                    invoice_id=first.invoice_id,
                    amount=Decimal("100.00"),
                    reason="Duplicate",
                    idempotency_key="key-1",
                )
            )
        session.rollback()

    def test_same_key_different_tenant_is_legal(self, session) -> None:
        _seed_refund(session, tenant_id="school-1", idempotency_key="key-1")
        repo_b = SqlAlchemyRefundRepository(session, tenant_id="school-2")
        repo_b.add(
            Refund.create(
                tenant_id="school-2",
                contract_id="ctr-x",
                invoice_id="inv-x",
                amount=Decimal("50.00"),
                reason="Tenant B refund",
                idempotency_key="key-1",
            )
        )
        session.commit()
        assert repo_b.find_by_idempotency_key("school-2", "key-1") is not None


class TestRefundTenantScoping:
    def test_cross_tenant_get_returns_none(self, session) -> None:
        refund = _seed_refund(session)
        foreign = SqlAlchemyRefundRepository(
            session, tenant_id="school-2"
        )
        assert foreign.get_by_id(refund.id) is None
        assert (
            foreign.list_by_invoice("school-2", refund.invoice_id) == []
        )
        assert (
            foreign.list_by_contract("school-2", refund.contract_id) == []
        )
        assert (
            foreign.find_by_idempotency_key("school-2", "key-1") is None
        )

    def test_unscoped_get_by_id_returns_row(self, session) -> None:
        """Reads stay legal without a tenant scope (P3 — the ownership
        probe path reads unscoped)."""
        refund = _seed_refund(session)
        unscoped = SqlAlchemyRefundRepository(session)
        assert unscoped.get_by_id(refund.id) is not None

    def test_unscoped_add_refused(self, session) -> None:
        unscoped = SqlAlchemyRefundRepository(session)
        with pytest.raises(ValueError):
            unscoped.add(
                Refund.create(
                    tenant_id="school-1",
                    contract_id="ctr-1",
                    invoice_id="inv-1",
                    amount=Decimal("10.00"),
                    reason="No scope",
                    idempotency_key="key-9",
                )
            )


class TestRefundImmutabilitySurface:
    def test_no_update_or_delete_repository_path(self, session) -> None:
        repo = SqlAlchemyRefundRepository(session, tenant_id="school-1")
        assert not hasattr(repo, "update")
        assert not hasattr(repo, "delete")

    def test_row_has_no_version_mutation_surface(self, session) -> None:
        _seed_refund(session)
        rows = session.execute(
            select(refunds_table.c.version)
        ).scalars().all()
        assert rows == [1]
