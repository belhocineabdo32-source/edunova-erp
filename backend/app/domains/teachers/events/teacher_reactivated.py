from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class TeacherReactivated(DomainEvent):
    """ADR-041 RT-5 — same-record reactivation event.

    Published post-commit when ``PUT is_active=true`` restores the
    Teacher on the SAME record (no re-provisioning, no forced password
    reset). The Identity principal is reactivated via the existing
    ``User.reactivate()`` machinery (SUSPENDED -> ACTIVE + all
    credentials re-activated + UserReactivated) — the business row and
    the Identity principal are coordinated by the application layer.
    ``version`` is the post-reactivation aggregate version."""

    teacher_id: str
    tenant_id: str
    user_id: str
    employee_code: str
    version: int
