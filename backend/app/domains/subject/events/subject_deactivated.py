from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class SubjectDeactivated(DomainEvent):
    """ADR-036 §7 v1 — soft-terminal deactivation (ADR-036 R-1 — delete
    rejected; deactivation is the replacement). Guarded at the
    application/repository layer: 409 ConflictError when the subject is
    referenced by any non-terminal Enrollment or any Group. Published
    post-commit."""

    subject_id: str
    tenant_id: str