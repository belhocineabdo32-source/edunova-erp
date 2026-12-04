from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import ProgramId


@dataclass(frozen=True, kw_only=True)
class ProgramCreated(DomainEvent):
    """ADR-031 §6 v1 — ratified payload (program_id + tenant_id ambient
    context; ADR-029 §7.3 analog). No fabricated concepts: boolean is_active
    is the only state field.

    ACT-23 adds ``requires_placement_test`` to the existing v1 payload rather
    than minting a v2 or a second event: ADR-033 §20.8 releases a *column* on
    an existing aggregate and no new Program event (§20.8's released list has
    no Program event on it). The field is additive and defaulted, so no
    published shape is broken — and, as with every event in this BC, there is
    no in-tree consumer, so nothing observes the flag here. Admission reads
    the flag through the Program read side and records the value it used on
    its own row (``requires_flag_at_scheduling``, ACT-24) instead.

    R-2.2 adds ``subject_id`` on that identical footing: additive, defaulted to
    ``None``, no v2, no second event, still no in-tree consumer. It carries the
    reference id only — never a Subject code, name or token, which would copy a
    domain fact this event does not own."""

    program_id: ProgramId
    tenant_id: str
    code: str
    name: str
    description: str | None
    display_order: int
    is_active: bool
    requires_placement_test: bool = False
    subject_id: str | None = None