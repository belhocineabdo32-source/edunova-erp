from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import GroupId


@dataclass(frozen=True, kw_only=True)
class GroupCreated(DomainEvent):
    """ADR-030 §6 v1 — ratified payload (group_id + tenant_id ambient context)."""

    group_id: GroupId
    tenant_id: str
    subject_id: str
    program_id: str
    level_id: str
    code: str
    # RATIFIED identifier system — additive defaults keep legacy
    # instantiations/consumers compatible.
    segment: str | None = None
    legacy_source_code: str | None = None
    name: str
    branch: str | None
    min_capacity: int
    max_capacity: int
    status: str
