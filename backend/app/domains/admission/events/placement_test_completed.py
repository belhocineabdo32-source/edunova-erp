from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PlacementTestCompleted(DomainEvent):
    """ADR-033 §20.8 (Amendment A2) — v1, published post-commit by
    ``RecordPlacementResult``.

    **No in-tree consumer, and that is the acceptance criterion.** ACT-24 field
    12 requires that a result never automatically mutates enrollment; nothing
    subscribes to this event, so nothing places a student, moves a group, or
    clears ``WAITING_PLACEMENT`` (§20.7 leaves that to nobody until a source
    says who). The recommended level the result carries is advisory, and
    applying it stays a separate, deliberate human act.

    §20.3 keeps this event as the natural integration shape *if* a future act
    ever builds placement for an already-enrolled student — §20.10 item 3 keeps
    that undecided, and leaving the event unconsumed is what keeps it open
    rather than pre-empted.

    The payload is a notification that a result was recorded, not a copy of it:
    ``raw_outcome`` and ``recommended_level_id`` deliberately do not travel. A
    reader that needs the outcome reads the row — which also means no
    subscriber can be tempted to map a level out of an event payload."""

    placement_test_id: str
    tenant_id: str
    admission_request_id: str
    completed_at: datetime
