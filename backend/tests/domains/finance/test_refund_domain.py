"""BCMP-014 (Finance v1.1) — Refund domain tests (ADR-040 §7/§8).

Covers the ratified Refund aggregate: creation records the single
status token RECORDED (RT-2 single-step — no status machine) and emits
RefundRecorded; A-1 (amount > 0) and RT-3 (reason required free text —
audit-integrity under A-9) are enforced at the domain; the A-2 cap
(amount <= refundable) is intentionally NOT in the aggregate (it needs
the referenced payments + prior refunds — application layer); the
aggregate is an immutable money-out fact (no mutation surface — A-5/A-6
extended; version stays 1); optional RT-4 data fields are recorded
verbatim; the aggregate carries no legacy school_id mirror (new table,
ADR-040 §7).
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from app.domains.finance.entities.refund import (
    REFUND_STATUS_RECORDED,
    Refund,
)
from app.domains.finance.events.refund_recorded import RefundRecorded
from app.domains.finance.exceptions import InvalidFinanceResultError

TENANT = "school-1"


def _refund(**kw) -> Refund:
    base = {
        "tenant_id": TENANT,
        "contract_id": "ctr-1",
        "invoice_id": "inv-1",
        "amount": Decimal("100.00"),
        "reason": "Enrollment cancelled (BCMP-014)",
        "idempotency_key": "key-1",
    }
    base.update(kw)
    return Refund.create(**base)


class TestRefundCreation:
    def test_create_records_status_token_and_event(self) -> None:
        refund = _refund()
        assert refund.status == REFUND_STATUS_RECORDED
        assert refund.tenant_id == TENANT
        assert refund.contract_id == "ctr-1"
        assert refund.invoice_id == "inv-1"
        assert refund.amount == Decimal("100.00")
        assert refund.reason == "Enrollment cancelled (BCMP-014)"
        assert refund.idempotency_key == "key-1"
        assert refund.payment_id is None
        assert refund.return_method is None
        assert refund.external_reference is None
        assert refund.created_at is not None
        events = refund.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, RefundRecorded)
        assert event.refund_id == str(refund.id)
        assert event.tenant_id == TENANT
        assert event.contract_id == "ctr-1"
        assert event.invoice_id == "inv-1"
        assert event.payment_id is None
        assert event.amount == Decimal("100.00")
        assert event.reason == "Enrollment cancelled (BCMP-014)"
        assert event.status == REFUND_STATUS_RECORDED
        assert event.return_method is None
        assert event.external_reference is None
        assert event.idempotency_key == "key-1"
        assert event.created_at == refund.created_at

    def test_create_accepts_explicit_identifier(self) -> None:
        from app.domains.finance.identifiers import RefundId

        refund = _refund(refund_id=RefundId("rid-1"))
        assert str(refund.id) == "rid-1"

    def test_create_records_optional_rt4_data(self) -> None:
        refund = _refund(
            return_method="BANK_TRANSFER", external_reference="REF-42"
        )
        assert refund.return_method == "BANK_TRANSFER"
        assert refund.external_reference == "REF-42"

    def test_create_stamps_utc_created_at(self) -> None:
        before = datetime.now(UTC)
        refund = _refund()
        after = datetime.now(UTC)
        assert refund.created_at is not None
        assert before <= refund.created_at <= after


class TestRefundDomainGuards:
    @pytest.mark.parametrize("amount", [Decimal("0.00"), Decimal("-1.00")])
    def test_create_rejects_non_positive_amount(self, amount) -> None:
        with pytest.raises(InvalidFinanceResultError):
            _refund(amount=amount)

    @pytest.mark.parametrize("reason", ["", "   "])
    def test_create_requires_reason_free_text(self, reason) -> None:
        with pytest.raises(InvalidFinanceResultError):
            _refund(reason=reason)


class TestRefundImmutability:
    def test_no_mutation_surface(self) -> None:
        # ADR-040 §7: refunds are immutable money-out facts — the
        # aggregate exposes NO update/delete/cancel methods (A-5/A-6
        # extended; A-8 holds vacuously: version never advances).
        refund = _refund()
        assert not hasattr(refund, "update")
        assert not hasattr(refund, "delete")
        assert refund.version == 1
        assert refund._base_version == 0

    def test_refund_is_plain_dataclass_fact(self) -> None:
        refund = _refund()
        # No behavior beyond creation guards: a refund never changes
        # its referenced facts (payment/invoice immutability, A-6).
        assert refund.payment_id is None
