from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.infrastructure.persistence.finance.financial_contract_repository import (
    SqlAlchemyFinancialContractRepository,
)
from app.infrastructure.persistence.finance.invoice_repository import (
    SqlAlchemyInvoiceRepository,
)
from app.infrastructure.persistence.finance.payment_repository import (
    SqlAlchemyPaymentRepository,
)


@pytest.fixture(scope="session")
def setup_database():
    yield


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    from app.infrastructure.persistence.finance.finance_tables import (
        financial_contracts_table,
        invoice_lines_table,
        invoices_table,
        payments_table,
    )

    # ADR-035 §8 core shapes — 1:1 with the live legacy tables + the
    # additive tenant_id/version columns (migration c9d4e5f6a7b8).
    financial_contracts_table.create(engine)
    invoices_table.create(engine)
    invoice_lines_table.create(engine)
    payments_table.create(engine)
    yield engine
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


@pytest.fixture
def repos(session):
    return {
        "contracts": SqlAlchemyFinancialContractRepository(
            session, tenant_id="school-1"
        ),
        "invoices": SqlAlchemyInvoiceRepository(session, tenant_id="school-1"),
        "payments": SqlAlchemyPaymentRepository(session, tenant_id="school-1"),
    }


@pytest.fixture
def seed(session, repos):
    """Contracts + invoices + payments seeded through the repositories
    (UoW-commit parity: the test owns commit)."""

    def _seed(*, tenant_id: str = "school-1", enrollment: str = "enr-1"):
        from datetime import date
        from decimal import Decimal

        from app.domains.finance.entities.financial_contract import (
            FinancialContract,
        )
        from app.domains.finance.entities.invoice import Invoice
        from app.domains.finance.entities.payment import Payment
        from app.domains.finance.value_objects.payment_method import (
            PaymentMethod,
        )

        c_repo = SqlAlchemyFinancialContractRepository(
            session, tenant_id=tenant_id
        )
        i_repo = SqlAlchemyInvoiceRepository(session, tenant_id=tenant_id)
        p_repo = SqlAlchemyPaymentRepository(session, tenant_id=tenant_id)
        contract = FinancialContract.create(
            tenant_id=tenant_id,
            enrollment_id=enrollment,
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
            enrollment_id=enrollment,
            amount=Decimal("100.00"),
            method=PaymentMethod.CASH,
        )
        c_repo.add(contract)
        i_repo.add(invoice)
        p_repo.add(payment)
        session.commit()
        # Reload through the repos (clean aggregates).
        return {
            "contract": c_repo.get_by_id(contract.id),
            "invoice": i_repo.get_by_id(invoice.id),
            "payment": p_repo.get_by_id(payment.id),
        }

    return _seed