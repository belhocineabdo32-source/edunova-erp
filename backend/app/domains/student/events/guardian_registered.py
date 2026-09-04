from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class GuardianRegistered(DomainEvent):
    """**ADR-037 §18.8** — released event, published post-commit by the
    ``RegisterGuardianHandler``.

    §18.8: *"Events follow §7's discipline without exception:
    ``tenant_id`` mandatory, published post-commit only, catalog-only
    until subscribers exist — and this amendment introduces no
    subscriber."*

    The payload is the authorized column set of §18.5 table (1) and
    nothing more: **no ``email``** (R-9 names it), no address, no
    national id, no occupation, no status, and no payer, billing,
    account, balance or discount field (§18.7 — OD-8 in terms). It
    carries no student either: registering a guardian links nobody, and
    the link has its own event.
    """

    guardian_id: str
    tenant_id: str
    full_name: str
    full_name_ar: str | None = None
    phone: str | None = None
