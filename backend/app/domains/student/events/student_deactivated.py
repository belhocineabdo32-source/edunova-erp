from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class StudentDeactivated(DomainEvent):
    """ADR-037 §7 v1 — soft-terminal deactivation (ADR-037 R-1: delete
    REJECTED; deactivation is the replacement). Guarded at the
    application/repository layer: 409 ConflictError while the student is
    referenced by any non-terminal Enrollment, any Admission request, or
    any Assessment roster row (R-3). Published post-commit."""

    student_id: str
    tenant_id: str
    status: str