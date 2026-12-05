from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import GroupId


@dataclass(frozen=True, kw_only=True)
class GroupCreated(DomainEvent):
    """ADR-030 §6 v1 — ratified payload (group_id + tenant_id ambient context)."""

    group_id: GroupId
    tenant_id: str
    subject_id: str
    # D2 optional academic depth — NULL means the real structure has no
    # Program/Level; it is never replaced by a placeholder.
    program_id: str | None = None
    level_id: str | None = None
    # S4 (F-DP-03) — additive: the assigned logical book package, if any.
    book_package_id: str | None = None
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
