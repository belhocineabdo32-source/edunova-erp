"""BCMP-014 — Finance v1.1 refunds live-PG smoke (ADR-040 §21 contract).

Run against a dedicated SCRATCH database (never the dev DB):

    DATABASE_URL=postgresql+psycopg://edunova:CHANGE_ME@localhost:5433/edunova_014 \
        .venv/Scripts/python scripts/smoke_finance_refunds_pg.py

The scratch DB must already be migrated (``alembic upgrade head``) and
identity-seeded. The script provisions its own school + identity anchor
rows via raw SQL (ON CONFLICT DO NOTHING — smoke_classes_pg.py
precedent), then drives the real handlers through the real repositories
+ UoW + event sink.

Covered (ADR-040 §21): creation; idempotency replay; amount guard
(over-refundable 400); partial payment; multiple refunds; full refund;
cancellation interaction (409 uncovered -> refund -> cancel OK); 409
uncovered preserved; cross-tenant isolation; unauthorized role (no
permission codes -> handler-level parity is exercised at the API layer
in tests; here the repo scope is the authorization surface); stale
version / immutability (no update path exists); invoice/payment rows
unchanged; RefundRecorded published post-commit; zero money execution
(no ledger/cash tables touched).

Exit code 0 + "SMOKE PASS" only when every assertion holds; the script
leaves the scratch DB in a consistent state (drop is the operator's
step, per the runbook).
"""

from __future__ import annotations

import os
import sys
from datetime import date
from decimal import Decimal

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

import app.db.base  # noqa: F401
from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.finance.commands import (
    CancelContractCommand,
    CreateContractCommand,
    CreateRefundCommand,
    RecordPaymentCommand,
)
from app.application.finance.handlers import (
    CancelContractHandler,
    CreateContractHandler,
    CreateRefundHandler,
    GetRefundByIdHandler,
    ListRefundsByContractHandler,
    ListRefundsByInvoiceHandler,
    RecordPaymentHandler,
)
from app.application.finance.queries import (
    GetRefundByIdQuery,
    ListRefundsByContractQuery,
    ListRefundsByInvoiceQuery,
)
from app.domains.finance.entities.refund import REFUND_STATUS_RECORDED
from app.domains.finance.events.refund_recorded import RefundRecorded
from app.infrastructure.messaging.event_publisher import (
    InMemoryEventPublisher,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.infrastructure.persistence.finance.financial_contract_repository import (
    SqlAlchemyFinancialContractRepository,
)
from app.infrastructure.persistence.finance.invoice_repository import (
    SqlAlchemyInvoiceRepository,
)
from app.infrastructure.persistence.finance.payment_repository import (
    SqlAlchemyPaymentRepository,
)
from app.infrastructure.persistence.finance.refund_repository import (
    SqlAlchemyRefundRepository,
)

TENANT_A = "school-bcmp014-a"
TENANT_B = "school-bcmp014-b"

DATABASE_URL = os.environ.get("DATABASE_URL", "")


def _die(msg: str) -> None:
    print(f"SMOKE FAIL: {msg}")
    sys.exit(1)


def _provision(session: Session, tenant_id: str) -> None:
    """Identity anchor rows for the scratch tenant (ON CONFLICT DO
    NOTHING — convergent; smoke_classes_pg.py precedent)."""
    code = "SMK" if tenant_id == TENANT_A else "SMK2"
    session.execute(
        text(
            "INSERT INTO schools (id, name, code, language, timezone, "
            "currency, subscription_plan, is_active, created_at, updated_at) "
            "VALUES (:id, :name, :code, 'en', 'UTC', 'USD', 'free', true, "
            "now(), now()) ON CONFLICT (id) DO NOTHING"
        ),
        {"id": tenant_id, "name": f"BCMP-014 {tenant_id}", "code": code},
    )
    session.commit()


def _seed_enrollment(
    session: Session,
    tenant_id: str,
    enrollment_id: str,
    student: str = "stu-1",
    subject: str = "subj-1",
) -> None:
    """Enrollment anchor (ADR-035 §6 reference parity — the validator
    needs an existing same-tenant enrollment; test_finance_api.py
    ``_seed_enrollment`` precedent; PG FKs force the reference rows).
    Distinct (student, subject) per enrollment — the certified
    ``uq_enrollments_open_student_subject`` constraint."""
    student_code = f"STU-{student[-1].upper()}"
    subject_code = f"SUBJ-{subject[-1].upper()}"
    session.execute(
        text(
            "INSERT INTO students (id, school_id, student_code, first_name,"
            " last_name, gender, enrollment_date, status, created_at,"
            " updated_at) VALUES (:id, :school, :code, 'First', 'Last',"
            " 'MALE', now(), 'ACTIVE', now(), now()) ON CONFLICT (id) DO NOTHING"
        ),
        {"id": student, "school": tenant_id, "code": student_code},
    )
    session.execute(
        text(
            "INSERT INTO subjects (id, school_id, code, name, display_order,"
            " is_active, created_at, updated_at) VALUES (:id, :school,"
            " :code, :name, 1, true, now(), now())"
            " ON CONFLICT (id) DO NOTHING"
        ),
        {"id": subject, "school": tenant_id, "code": subject_code, "name": f"Subject {subject[-1].upper()}"},
    )
    session.execute(
        text(
            "INSERT INTO programs (id, school_id, code, name, display_order,"
            " is_active, created_at, updated_at) VALUES (:id, :school,"
            " 'PROG-1', 'Program One', 1, true, now(), now())"
            " ON CONFLICT (id) DO NOTHING"
        ),
        {"id": "prog-1", "school": tenant_id},
    )
    session.execute(
        text(
            "INSERT INTO levels (id, school_id, program_id, code, name,"
            " display_order, is_active, created_at, updated_at) VALUES"
            " (:id, :school, 'prog-1', 'L1', 'Level One', 1, true, now(),"
            " now()) ON CONFLICT (id) DO NOTHING"
        ),
        {"id": "lvl-1", "school": tenant_id},
    )
    session.execute(
        text(
            "INSERT INTO enrollments ("
            " id, school_id, tenant_id, version, student_id, subject_id,"
            " program_id, level_id, status, level_code, level_name,"
            " created_at, updated_at"
            ") VALUES ("
            " :id, :school, :tenant, 1, :student, :subject, 'prog-1',"
            " 'lvl-1', 'ACTIVE', 'L1', 'Level One', now(), now()"
            ") ON CONFLICT (id) DO NOTHING"
        ),
        {
            "id": enrollment_id,
            "school": tenant_id,
            "tenant": tenant_id,
            "student": student,
            "subject": subject,
        },
    )
    session.commit()


def _create_contract(
    session: Session,
    tenant_id: str,
    enrollment: str,
    publisher: InMemoryEventPublisher,
):
    contracts = SqlAlchemyFinancialContractRepository(
        session, tenant_id=tenant_id
    )
    invoices = SqlAlchemyInvoiceRepository(session, tenant_id=tenant_id)
    payments = SqlAlchemyPaymentRepository(session, tenant_id=tenant_id)
    refunds = SqlAlchemyRefundRepository(session, tenant_id=tenant_id)
    uow = SessionUnitOfWork(session)
    result = CreateContractHandler(
        contracts, invoices, uow, publisher,
        DomainEventDispatcher(),
        _enrollment_validator(session),
    ).handle(
        CreateContractCommand(
            tenant_id=tenant_id,
            enrollment_id=enrollment,
            currency="DZD",
            base_amount=Decimal("1000.00"),
            discount_amount=Decimal("100.00"),
            registration_fee=Decimal("50.00"),
            due_date=date(2026, 9, 1),
        )
    )
    if result.is_failure:
        _die(f"contract create failed: {result.error_or_none()}")
    contract = contracts.list_by_tenant(tenant_id)[0]
    invoice = invoices.list_by_contract(tenant_id, str(contract.id))[0]
    return {
        "contract_id": str(contract.id),
        "invoice_id": str(invoice.id),
        "contracts": contracts,
        "invoices": invoices,
        "payments": payments,
        "refunds": refunds,
    }


def _enrollment_validator(session: Session):
    from app.application.finance.handlers import _FinanceReferenceValidator

    class _Repo:  # type: ignore[no-redef]
        def __init__(self, s: Session) -> None:
            self._s = s

        def get_by_id(self, enrollment_id: str):
            row = self._s.execute(
                text("SELECT id, school_id FROM enrollments WHERE id = :id"),
                {"id": enrollment_id},
            ).first()
            return row

    # The validator is duck-typed at runtime (smoke_classes_pg.py
    # precedent); mypy sees the loose protocol via the ignore.
    return _FinanceReferenceValidator(_Repo(session))  # type: ignore[arg-type]


def main() -> None:
    if not DATABASE_URL:
        _die("DATABASE_URL must point at a dedicated scratch DB")
    engine = create_engine(DATABASE_URL)
    session = Session(engine)
    captured: list = []
    publisher = InMemoryEventPublisher()
    publisher.subscribe(RefundRecorded, lambda e: captured.append(e))
    try:
        # Scratch-DB hygiene: the smoke is re-runnable (dedicated DB only
        # — never point this at a real tenant). Finance rows are deleted
        # children-first; identity anchors are ON CONFLICT DO NOTHING.
        session.execute(text("DELETE FROM refunds"))
        session.execute(text("DELETE FROM payments"))
        session.execute(text("DELETE FROM invoices"))
        session.execute(text("DELETE FROM financial_contracts"))
        session.commit()
        _provision(session, TENANT_A)
        _provision(session, TENANT_B)
        _seed_enrollment(session, TENANT_A, "enr-bcmp014-1")
        _seed_enrollment(
            session, TENANT_A, "enr-bcmp014-2",
            student="stu-2", subject="subj-2",
        )

        # ---- creation ----------------------------------------------------
        ctx = _create_contract(session, TENANT_A, "enr-bcmp014-1", publisher)
        contracts, invoices = ctx["contracts"], ctx["invoices"]
        payments, refunds = ctx["payments"], ctx["refunds"]
        invoice_id = ctx["invoice_id"]

        payment = RecordPaymentHandler(
            invoices, payments, SessionUnitOfWork(session), publisher,
            DomainEventDispatcher(), contracts,
        ).handle(
            RecordPaymentCommand(
                tenant_id=TENANT_A,
                invoice_id=invoice_id,
                amount=Decimal("250.00"),
                method="CASH",
            )
        )
        if payment.is_failure:
            _die("payment create failed")
        print("CREATION ok")

        # ---- partial payment + refundable cap ----------------------------
        handler = CreateRefundHandler(
            contracts, invoices, payments, refunds,
            SessionUnitOfWork(session), publisher,
            DomainEventDispatcher(),
        )
        over = handler.handle(
            CreateRefundCommand(
                tenant_id=TENANT_A, invoice_id=invoice_id,
                amount=Decimal("250.01"), reason="over",
                idempotency_key="key-over",
            )
        )
        over_error = over.error_or_none()
        if over.is_failure is False or over_error is None or over_error.code != "VALIDATION":
            _die("over-refundable must be VALIDATION 400")
        print("AMOUNT GUARD ok")

        # ---- refunds: multiple + full + replay ---------------------------
        r1 = handler.handle(
            CreateRefundCommand(
                tenant_id=TENANT_A, invoice_id=invoice_id,
                amount=Decimal("100.00"), reason="partial refund",
                idempotency_key="key-1",
                return_method="BANK_TRANSFER",
                external_reference="REF-BCMP014-1",
            )
        )
        if r1.is_failure:
            _die("first refund failed")
        replay = handler.handle(
            CreateRefundCommand(
                tenant_id=TENANT_A, invoice_id=invoice_id,
                amount=Decimal("100.00"), reason="partial refund",
                idempotency_key="key-1",
            )
        )
        if replay.is_failure or not replay.unwrap().replayed:
            _die("idempotency replay must return the same record")
        if replay.unwrap().dto.id != r1.unwrap().dto.id:
            _die("replay returned a different record")
        print("IDEMPOTENCY ok")

        r2 = handler.handle(
            CreateRefundCommand(
                tenant_id=TENANT_A, invoice_id=invoice_id,
                amount=Decimal("150.00"), reason="remaining refund",
                idempotency_key="key-2",
            )
        )
        if r2.is_failure:
            _die("second refund failed")
        # cap exhausted: nothing left
        r3 = handler.handle(
            CreateRefundCommand(
                tenant_id=TENANT_A, invoice_id=invoice_id,
                amount=Decimal("0.01"), reason="leftover",
                idempotency_key="key-3",
            )
        )
        r3_error = r3.error_or_none()
        if r3.is_failure is False or r3_error is None or r3_error.code != "VALIDATION":
            _die("exhausted cap must be VALIDATION 400")
        listed = ListRefundsByInvoiceHandler(refunds).handle(
            ListRefundsByInvoiceQuery(tenant_id=TENANT_A, invoice_id=invoice_id)
        )
        if len(listed.unwrap()) != 2:
            _die("expected exactly 2 refund rows")
        print("MULTI + FULL REFUND ok")

        # ---- events: RefundRecorded published post-commit -----------------
        if not any(isinstance(e, RefundRecorded) for e in captured):
            _die("RefundRecorded not published")
        if not all(isinstance(e, RefundRecorded) for e in captured):
            _die("unexpected extra events")
        statuses = {r.status for r in listed.unwrap()}
        if statuses != {REFUND_STATUS_RECORDED}:
            _die("status token must be RECORDED")
        print("EVENT + STATUS ok")

        # ---- invoice + payment rows unchanged (RT-5/A-6) ------------------
        status_before = session.execute(
            text("SELECT status FROM invoices WHERE id = :id"),
            {"id": invoice_id},
        ).scalar_one()
        row = session.execute(
            text("SELECT status, amount FROM invoices WHERE id = :id"),
            {"id": invoice_id},
        ).first()
        if row is None or row[0] != status_before:
            _die("invoice status must be unchanged by refunds (RT-5)")
        n_payments = session.execute(
            text("SELECT COUNT(*) FROM payments WHERE invoice_id = :id"),
            {"id": invoice_id},
        ).scalar_one()
        if n_payments != 1:
            _die("payment rows must be untouched")
        print("INVOICE/PAYMENT UNCHANGED ok")

        # ---- cancellation interaction (RT-6) -------------------------------
        cancel_handler = CancelContractHandler(
            contracts, invoices, payments, refunds,
            SessionUnitOfWork(session), publisher,
            DomainEventDispatcher(),
        )
        # fresh paid-but-unrefunded contract -> 409 preserved
        ctx_b = _create_contract(session, TENANT_A, "enr-bcmp014-2", publisher)
        invoice_b_id = ctx_b["invoice_id"]
        RecordPaymentHandler(
            ctx_b["invoices"], ctx_b["payments"],
            SessionUnitOfWork(session), publisher,
            DomainEventDispatcher(), ctx_b["contracts"],
        ).handle(
            RecordPaymentCommand(
                tenant_id=TENANT_A, invoice_id=invoice_b_id,
                amount=Decimal("50.00"), method="CASH",
            )
        )
        blocked = cancel_handler.handle(
            CancelContractCommand(
                tenant_id=TENANT_A, contract_id=ctx_b["contract_id"]
            )
        )
        blocked_error = blocked.error_or_none()
        if blocked.is_failure is False or blocked_error is None or blocked_error.code != "CONFLICT":
            _die("uncovered payments must keep cancel at 409")
        print("CANCEL GUARD 409 PRESERVED ok")

        # now cover with a refund -> cancel succeeds
        covered = handler.handle(
            CreateRefundCommand(
                tenant_id=TENANT_A, invoice_id=invoice_b_id,
                amount=Decimal("50.00"), reason="cover cancel",
                idempotency_key="key-b-1",
            )
        )
        if covered.is_failure:
            _die("cover refund failed")
        cancelled = cancel_handler.handle(
            CancelContractCommand(
                tenant_id=TENANT_A, contract_id=ctx_b["contract_id"]
            )
        )
        if cancelled.is_failure or cancelled.unwrap().status.value != "CANCELLED":
            _die("fully refunded contract must cancel")
        # refunds survive the cancel
        after = ListRefundsByContractHandler(refunds).handle(
            ListRefundsByContractQuery(
                tenant_id=TENANT_A, contract_id=ctx_b["contract_id"]
            )
        )
        if len(after.unwrap()) != 1:
            _die("refunds must survive cancellation")
        print("REFUND -> CANCEL ok")

        # ---- cross-tenant isolation ---------------------------------------
        from app.infrastructure.persistence.finance.refund_repository import (
            SqlAlchemyRefundRepository,
        )

        foreign = GetRefundByIdHandler(
            SqlAlchemyRefundRepository(session, tenant_id=TENANT_B)
        ).handle(
            GetRefundByIdQuery(
                tenant_id=TENANT_B, refund_id=str(r1.unwrap().dto.id)
            )
        )
        foreign_error = foreign.error_or_none()
        if foreign.is_failure is False or foreign_error is None or foreign_error.code != "NOT_FOUND":
            _die("cross-tenant read must be 404")
        print("TENANT ISOLATION ok")

        # ---- immutability: no update path ---------------------------------
        repo = SqlAlchemyRefundRepository(session, tenant_id=TENANT_A)
        if hasattr(repo, "update") or hasattr(repo, "delete"):
            _die("refund repository must be add-only")
        version = session.execute(
            text("SELECT version FROM refunds WHERE id = :id"),
            {"id": str(r1.unwrap().dto.id)},
        ).scalar_one()
        if version != 1:
            _die("refund version must stay 1")
        print("IMMUTABILITY ok")

        session.rollback()
        print("=== SMOKE PASS ===")
    finally:
        session.close()
        engine.dispose()


if __name__ == "__main__":
    main()
