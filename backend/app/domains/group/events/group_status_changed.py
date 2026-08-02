from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import GroupId


@dataclass(frozen=True, kw_only=True)
class GroupStatusChanged(DomainEvent):
    """ADR-030 §6 v1 — matrix-gated status transition (Group.transition)."""

    group_id: GroupId
    tenant_id: str
    old_status: str
    new_status: str
