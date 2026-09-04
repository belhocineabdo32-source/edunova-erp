from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PlacementTestScheduled(DomainEvent):
    """ADR-033 §20.8 (Amendment A2) — v1, published post-commit by
    ``SchedulePlacementTest``.

    One of exactly three events §20.8 releases, and — like every other
    admission event (§19.4) — it carries ``tenant_id``, is published
    post-commit, and has **no in-tree consumer**. Nothing subscribes, so
    scheduling a test starts no workflow, sends no notification (§20.10 item 6
    keeps notification of any kind undecided) and touches no enrollment.

    ``requires_flag_at_scheduling`` travels with the event because it is the
    fact that was true at scheduling — precedence rule 2 (§20.5). A subscriber
    that re-read ``programs.requires_placement_test`` later could see a
    different value; that is exactly the re-derivation the column exists to
    prevent.

    The applicant is reached through ``admission_request_id`` and never copied
    (R-4): no name, phone or guardian field appears in this payload."""

    placement_test_id: str
    tenant_id: str
    admission_request_id: str
    program_id: str
    requires_flag_at_scheduling: bool
    scheduled_date: date | None = None
