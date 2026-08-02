from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import GroupId


@dataclass(frozen=True, kw_only=True)
class GroupDeleted(DomainEvent):
    """ADR-030 §6 v1 — published by the delete flow (PLANNING-only + reference
    guard at repository level; R-3 → 409)."""

    group_id: GroupId
    tenant_id: str
