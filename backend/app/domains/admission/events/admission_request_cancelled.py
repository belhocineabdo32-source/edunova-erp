from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AdmissionRequestCancelled(DomainEvent):
    """ADR-033 §10 v1 — ratified payload (admission_id + tenant_id ambient
    context). Published post-commit by the CancelAdmissionRequest handler.
    ``cancelled_by`` is the ambient ICurrentUser identity (empty-safe — no
    production actor column)."""

    admission_id: str
    tenant_id: str
    cancelled_by: str | None = None