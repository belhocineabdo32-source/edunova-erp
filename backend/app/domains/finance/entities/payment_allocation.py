from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from app.domains.finance.events.payment_allocated import PaymentAllocated
from app.domains.finance.events.payment_allocation_reversed import (
    PaymentAllocationReversed,
)
from app.domains.finance.exceptions import InvalidFinanceResultError
from app.domains.finance.identifiers import PaymentAllocationId
from app.domains.shared.aggregate_root import AggregateRoot


@dataclass(kw_only=True)
class PaymentAllocation(AggregateRoot[PaymentAllocationId]):
    """One audited movement of billing-account credit onto an invoice
    (ADR-050).

    The row is append-only: there is no update and no delete. A mistake is
    corrected by a second row whose ``reversal_of_id`` points at the
    original (``A-5``). ``amount`` is always positive; direction comes
    from the relation, never from the sign.
    """

    tenant_id: str
    billing_account_id: str
    invoice_id: str
    amount: Decimal
    actor_id: str
    reason: str
    created_at: datetime | None = None
    reversal_of_id: str | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        billing_account_id: str,
        invoice_id: str,
        amount: Decimal,
        actor_id: str,
        reason: str,
        allocation_id: PaymentAllocationId | None = None,
        created_at: datetime | None = None,
    ) -> "PaymentAllocation":
        if amount <= 0:
            raise InvalidFinanceResultError(
                "allocation amount must be positive"
            )
        final_reason = (reason or "").strip()
        if not final_reason:
            raise InvalidFinanceResultError(
                "allocation reason is required"
            )
        final_id = allocation_id or PaymentAllocationId(str(uuid.uuid4()))
        now = created_at or datetime.now(UTC)
        allocation = PaymentAllocation(
            id=final_id,
            tenant_id=tenant_id,
            billing_account_id=billing_account_id,
            invoice_id=invoice_id,
            amount=amount,
            actor_id=actor_id,
            reason=final_reason,
            created_at=now,
        )
        allocation.record_event(
            PaymentAllocated(
                aggregate_id=str(allocation.id),
                aggregate_type="PaymentAllocation",
                allocation_id=str(allocation.id),
                tenant_id=tenant_id,
                billing_account_id=billing_account_id,
                invoice_id=invoice_id,
                amount=amount,
                actor_id=actor_id,
                reason=final_reason,
                created_at=now,
            )
        )
        return allocation

    @staticmethod
    def create_reversal(
        original: "PaymentAllocation",
        *,
        actor_id: str,
        reason: str,
        allocation_id: PaymentAllocationId | None = None,
        created_at: datetime | None = None,
    ) -> "PaymentAllocation":
        """Build the reversing row for ``original`` (``A-5`` — no edit,
        no delete: a reversal is a new audited fact)."""
        if original.reversal_of_id is not None:
            raise InvalidFinanceResultError(
                "a reversal cannot itself be reversed; reverse the "
                "original allocation instead"
            )
        final_reason = (reason or "").strip()
        if not final_reason:
            raise InvalidFinanceResultError(
                "reversal reason is required"
            )
        final_id = allocation_id or PaymentAllocationId(str(uuid.uuid4()))
        now = created_at or datetime.now(UTC)
        reversal = PaymentAllocation(
            id=final_id,
            tenant_id=original.tenant_id,
            billing_account_id=original.billing_account_id,
            invoice_id=original.invoice_id,
            amount=original.amount,
            actor_id=actor_id,
            reason=final_reason,
            created_at=now,
            reversal_of_id=str(original.id),
        )
        reversal.record_event(
            PaymentAllocationReversed(
                aggregate_id=str(reversal.id),
                aggregate_type="PaymentAllocation",
                allocation_id=str(original.id),
                reversal_id=str(reversal.id),
                tenant_id=original.tenant_id,
                billing_account_id=original.billing_account_id,
                invoice_id=original.invoice_id,
                amount=original.amount,
                actor_id=actor_id,
                reason=final_reason,
                created_at=now,
            )
        )
        return reversal
