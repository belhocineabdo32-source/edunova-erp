from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AdmissionRequestStatusChanged(DomainEvent):
    """ADR-033 §19.4 (Amendment A1) — v1, published post-commit by every
    transition handler. Carries ``from_status``, ``to_status``, the actor
    and the timestamp, exactly as §19.4 specifies, plus the ambient
    ``tenant_id``/``admission_id`` every ratified admission event carries.

    ``changed_by`` is the ambient ICurrentUser identity (empty-safe — the
    production actor column is nullable). Like every other admission event
    it has **no in-tree consumer**: the outbox-ready posture of §10 is
    unchanged (§19.4)."""

    admission_id: str
    tenant_id: str
    from_status: str
    to_status: str
    changed_at: datetime
    changed_by: str | None = None
    reason: str | None = None
