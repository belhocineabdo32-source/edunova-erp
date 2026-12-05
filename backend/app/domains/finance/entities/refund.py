from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from app.domains.finance.events.refund_recorded import RefundRecorded
from app.domains.finance.exceptions import InvalidFinanceResultError
from app.domains.finance.identifiers import RefundId
from app.domains.shared.aggregate_root import AggregateRoot

# ADR-040 §7 — the refund status is a single ratified token (no status
# machine; two-step/approval machinery ratified out by RT-2). No enum is
# introduced (ADR-040 §15 — enums are ratified verbatim from live PG or
# not at all); the status column carries this token with a server default.
REFUND_STATUS_RECORDED = "RECORDED"

# S7 — the recorded cause token. A CHECK constraint in the database
# carries the same closed set; the free-text ``reason`` stays required.
REFUND_REASON_CODES = (
    "DUPLICATE",
    "WITHDRAWAL",
    "OVERPAYMENT",
    "ERROR",
    "GOODWILL",
    "OTHER",
)


@dataclass(kw_only=True)
class Refund(AggregateRoot[RefundId]):
    """ADR-040 §7 Refund aggregate (BCMP-014) — the money-out AR fact.

    A refund is a separate immutable financial fact inside the certified
    Accounts Receivable BC (ADR-035/ADR-040 §3/§4): it references
    existing financial facts (contract/invoice; payment optional) and
    never rewrites or deletes payment/invoice history (A-5/A-6).

    Tenant-by-construction: ``tenant_id`` on every row (ADR-027).
    ``contract_id``/``invoice_id`` are reference-only FK anchors
    (single-writer: Finance owns refunds; the referenced facts stay
    owned by their aggregates). ``amount`` is Numeric(12,2) parity
    (Payment precedent). ``status`` is the single ratified token
    REFUND_STATUS_RECORDED — the aggregate has NO mutation surface
    (immutable fact; no update/delete path exists anywhere).

    The amount cap (amount <= refundable, A-2) and the refundable
    calculation live at the application layer (they require the
    referenced payments + prior refunds); the aggregate enforces
    amount > 0 (A-1) and the required reason (RT-3 — audit-integrity
    under A-9).
    """

    tenant_id: str
    contract_id: str
    invoice_id: str
    payment_id: str | None = None
    amount: Decimal
    reason: str
    # S7 — the recorded cause token alongside the free text; the actor is
    # the API identity that recorded the fact. Both are NULL on rows
    # written before this version (no actor is invented for history).
    reason_code: str | None = None
    created_by: str | None = None
    status: str = REFUND_STATUS_RECORDED
    return_method: str | None = None
    external_reference: str | None = None
    idempotency_key: str
    created_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        contract_id: str,
        invoice_id: str,
        amount: Decimal,
        reason: str,
        idempotency_key: str,
        reason_code: str | None = None,
        created_by: str | None = None,
        payment_id: str | None = None,
        return_method: str | None = None,
        external_reference: str | None = None,
        refund_id: RefundId | None = None,
    ) -> "Refund":
        """Record a refund fact (CreateRefund — ADR-040 §11).

        Domain-level guards (ADR-040 §8): A-1 amount > 0; RT-3 reason is
        required free text (audit-integrity — an auditable money-out
        fact must carry its reason, A-9). S7 adds the optional closed-set
        ``reason_code``; the A-2 cap (amount <= refundable) is enforced by
        the application handler against the referenced payments and prior
        refunds."""
        if amount <= 0:
            raise InvalidFinanceResultError(
                "refund amount must be positive"
            )
        if reason is None or not reason.strip():
            raise InvalidFinanceResultError(
                "refund reason is required"
            )
        if reason_code is not None and reason_code not in REFUND_REASON_CODES:
            raise InvalidFinanceResultError(
                f"Unsupported refund reason code {reason_code!r}"
            )
        final_id = refund_id or RefundId(str(uuid.uuid4()))
        now = datetime.now(UTC)
        refund = Refund(
            id=final_id,
            tenant_id=tenant_id,
            contract_id=contract_id,
            invoice_id=invoice_id,
            payment_id=payment_id,
            amount=amount,
            reason=reason,
            reason_code=reason_code,
            created_by=created_by,
            status=REFUND_STATUS_RECORDED,
            return_method=return_method,
            external_reference=external_reference,
            idempotency_key=idempotency_key,
            created_at=now,
        )
        refund.record_event(
            RefundRecorded(
                aggregate_id=str(refund.id),
                aggregate_type="Refund",
                refund_id=str(refund.id),
                tenant_id=tenant_id,
                contract_id=contract_id,
                invoice_id=invoice_id,
                payment_id=payment_id,
                amount=amount,
                reason=reason,
                reason_code=reason_code,
                created_by=created_by,
                status=REFUND_STATUS_RECORDED,
                return_method=return_method,
                external_reference=external_reference,
                idempotency_key=idempotency_key,
                created_at=now,
            )
        )
        return refund
