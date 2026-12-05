from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ContractCreated(DomainEvent):
    """ADR-035 §7 v1 — ratified payload. Published post-commit by the
    CreateContract handler (no phantom events on failed operations).
    ``enrollment_id`` is the reference-only FK identity anchor (ADR-035
    §6 — no snapshot of the enrollment). Created contracts land ACTIVE
    (legacy ``BillingService.create_contract`` production truth)."""

    contract_id: str
    tenant_id: str
    enrollment_id: str
    currency: str
    base_amount: Decimal
    discount_amount: Decimal
    registration_fee: Decimal
    status: str
    # S4 (F-DP-03) — the captured book-package fee and its version
    # provenance; both None on contracts without a priced package.
    book_fee: Decimal | None = None
    book_package_version_id: str | None = None