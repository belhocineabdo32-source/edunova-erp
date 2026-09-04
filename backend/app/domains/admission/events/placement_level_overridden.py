from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PlacementLevelOverridden(DomainEvent):
    """ADR-033 §20.8 (Amendment A2) — v1, published post-commit by
    ``OverridePlacementLevel``.

    The third and last released event. Like the other two it carries
    ``tenant_id``, is published post-commit, and has **no in-tree consumer**:
    an override changes no enrollment and no group, because OD-2 makes the
    recommended level advisory whether or not management agrees with it.

    ``overridden_to_level_id`` is the level management chose. The level the
    result recommended is **not** carried and is **not** changed — §20.6 rules
    that an override "never rewrites ``recommended_level_id``; it is recorded
    *beside* it". A payload that carried both would invite a subscriber to
    treat the pair as a diff to apply, which is the audit trail this event
    exists to announce rather than to replace.

    ``reason`` is likewise absent: the free text lives on the override row, and
    an event is a notification that one was appended (§19.4 precedent —
    ``AdmissionManagementDecisionRecorded`` omits ``rationale`` for the same
    reason)."""

    placement_level_override_id: str
    tenant_id: str
    placement_result_id: str
    overridden_to_level_id: str
    decided_at: datetime
    decided_by: str | None = None
