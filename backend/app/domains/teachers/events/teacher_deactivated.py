from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class TeacherDeactivated(DomainEvent):
    """ADR-041 RT-1/RT-2 — soft-terminal deactivation event.

    Published post-commit when ``PUT is_active=false`` retires the
    Teacher. The Identity principal is suspended via the existing
    DeactivateUserCommand machinery (SUSPENDED + credentials deactivated
    + auth blocked) BEFORE this event is emitted — the business row and
    the Identity principal are coordinated by the application layer
    (single operation, single-writer mapping — RT-6). ``version`` is the
    post-deactivation aggregate version."""

    teacher_id: str
    tenant_id: str
    user_id: str
    employee_code: str
    version: int
