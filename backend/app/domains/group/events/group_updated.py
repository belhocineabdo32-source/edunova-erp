from dataclasses import dataclass, field
from typing import Any

from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import GroupId


@dataclass(frozen=True, kw_only=True)
class GroupUpdated(DomainEvent):
    """ADR-030 §6 v1 — detail changes (name/branch/capacity/code/refs).

    ``changed`` maps field name -> (old_value, new_value).
    """

    group_id: GroupId
    tenant_id: str
    changed: dict[str, tuple[Any, Any]] = field(default_factory=dict)
