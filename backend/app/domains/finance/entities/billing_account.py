from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from app.domains.finance.events.billing_account_closed import (
    BillingAccountClosed,
)
from app.domains.finance.events.billing_account_opened import (
    BillingAccountOpened,
)
from app.domains.finance.exceptions import (
    InvalidFinanceResultError,
    InvalidFinanceStateError,
)
from app.domains.finance.identifiers import BillingAccountId
from app.domains.finance.value_objects.billing_account_status import (
    BillingAccountStatus,
)
from app.domains.shared.aggregate_root import AggregateRoot


@dataclass(kw_only=True)
class BillingAccount(AggregateRoot[BillingAccountId]):
    """Finance-owned collection account (ADR-049 §2/§3).

    The account receives payments that name no invoice. It stores **no
    balance**: ``derived_credit`` is computed from payments, refunds and
    allocations at read time (ADR-049 D-4 / §3.4). It is therefore not an
    Accounts Receivable figure and must never be summed with
    ``SUM(invoices.balance)`` (ADR-049 §3.7).

    Membership lives in ``billing_account_members`` and is keyed by
    ``student_id`` (ADR-049 D-6). The aggregate itself carries no member
    list: adding or removing a member is a row operation that does not
    change the account's lifecycle.
    """

    tenant_id: str
    currency: str
    label: str
    status: BillingAccountStatus = BillingAccountStatus.OPEN
    created_at: datetime | None = None
    closed_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        label: str,
        currency: str = "DZD",
        account_id: BillingAccountId | None = None,
        created_at: datetime | None = None,
    ) -> "BillingAccount":
        final_label = (label or "").strip()
        if not final_label:
            raise InvalidFinanceResultError(
                "billing account label cannot be empty"
            )
        final_currency = (currency or "").strip()
        if not final_currency:
            raise InvalidFinanceResultError(
                "billing account currency cannot be empty"
            )
        final_id = account_id or BillingAccountId(str(uuid.uuid4()))
        now = created_at or datetime.now(UTC)
        account = BillingAccount(
            id=final_id,
            tenant_id=tenant_id,
            currency=final_currency,
            label=final_label,
            status=BillingAccountStatus.OPEN,
            created_at=now,
        )
        account.record_event(
            BillingAccountOpened(
                aggregate_id=str(account.id),
                aggregate_type="BillingAccount",
                billing_account_id=str(account.id),
                tenant_id=tenant_id,
                currency=final_currency,
                label=final_label,
            )
        )
        return account

    def close(self, *, derived_credit: Decimal) -> None:
        """OPEN -> CLOSED — terminal (ADR-049 §5).

        ``I-6``: closing is refused while any credit remains; the money
        must be allocated (or refunded through a future, separately
        authorized path) first. The guard is a state conflict so the API
        answers 409, matching the certified lifecycle convention.
        """
        if self.status is BillingAccountStatus.CLOSED:
            raise InvalidFinanceStateError(
                f"BillingAccount {self.id} is already CLOSED"
            )
        if derived_credit != 0:
            raise InvalidFinanceStateError(
                "billing account has a non-zero derived credit "
                f"{derived_credit}; allocate or refund it before closing"
            )
        now = datetime.now(UTC)
        self.status = BillingAccountStatus.CLOSED
        self.closed_at = now
        self._increment_version()
        self.record_event(
            BillingAccountClosed(
                aggregate_id=str(self.id),
                aggregate_type="BillingAccount",
                billing_account_id=str(self.id),
                tenant_id=self.tenant_id,
                closed_at=now,
            )
        )
