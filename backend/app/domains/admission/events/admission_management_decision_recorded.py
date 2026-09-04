from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AdmissionManagementDecisionRecorded(DomainEvent):
    """ADR-033 §19.4 (Amendment A1) — v1, published post-commit by
    ``RecordManagementDecision``.

    §19.4 names this event explicitly and fixes its shape: "*New events follow
    the established ``Admission*`` naming ... All are v1, all carry
    ``tenant_id`` and ``admission_id``, all are published post-commit, and
    **none has an in-tree consumer**.*"

    It is published **alone**, without an ``AdmissionRequestStatusChanged``
    beside it — unlike ``AdmissionContactRecorded``. §19.3 gives the management
    decision no lifecycle state, so there is no transition to announce and the
    request aggregate is not touched at all by the command that emits this.

    Publishing this event is not executing the decision. §19.5 and §19.9 both
    rule that recording a decision executes nothing, and having no in-tree
    consumer is how that holds in code: nothing subscribes, so nothing opens a
    group, merges demand or splits a level in response. Should a consumer ever
    be wanted, it is a new act with its own authorization — wiring one here
    would collapse the recommend/decide separation (ACT-21 field 15).

    ``decision`` carries the §19.5 value as its string form so a subscriber
    outside this domain never needs to import the enum. ``rationale`` is
    deliberately absent: the free text lives on the decision row, and an event
    is a notification that one was appended, not a copy of it. The demand
    context is likewise not carried — a reader that needs it reads the row."""

    admission_id: str
    tenant_id: str
    management_decision_id: str
    decision: str
    decided_at: datetime
    decided_by: str | None = None
