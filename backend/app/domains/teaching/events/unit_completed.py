from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class UnitCompleted(DomainEvent):
    lesson_id: str
    program_code: str
    level_code: str
    unit_number: int
    completed_at: datetime
    # Event Contract v2 (TEACH-002): added payload field `tenant_id` is a
    # non-breaking minor bump (event_version 1 -> 2). Tenant is attached via
    # application-layer enrichment from the authenticated tenant context
    # (ICurrentUser.tenant_id); the Lesson aggregate stays tenant-free.
    event_version: int = 2
    tenant_id: str = ""
