from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class SubjectActivated(DomainEvent):
    """ADR-036 §7 v1 — reactivation (legacy ``activate()`` parity; the
    is_active lifecycle is a toggle, ADR-036 §5). No guard — restoring a
    soft-terminated subject is always permitted. Published post-commit."""

    subject_id: str
    tenant_id: str