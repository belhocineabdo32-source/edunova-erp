from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domains.admission.exceptions import InvalidAdmissionConfigurationError
from app.domains.admission.identifiers import AdmissionManagementDecisionId
from app.domains.admission.value_objects.admission_management_decision_value import (
    AdmissionManagementDecisionValue,
)
from app.domains.shared.entity import Entity

# No bound is ratified for ``rationale``, so it mirrors the nearest ratified
# one rather than inventing a number: ``admission_request_status_history
# .reason`` (500), which is likewise a short free-text justification of one
# recorded act. Same convention as ``AdmissionContactAttempt.result``.
_RATIONALE_MAX = 500


@dataclass(kw_only=True)
class AdmissionManagementDecision(Entity[AdmissionManagementDecisionId]):
    """One recorded management decision — **ADR-033 §19.5 (Amendment A1)**,
    table ``admission_management_decisions``:

        ``id``, ``tenant_id`` NOT NULL, ``decision`` (open_group / delay /
        reject / merge / open_multiple / split), ``decided_by``,
        ``decided_at``, ``rationale`` nullable, and the demand context the
        decision answers. **Recording a decision executes nothing**

    **Recording executes nothing.** This is the load-bearing property of the
    whole entity, stated by §19.5 and repeated by §19.9. A ``OPEN_GROUP``
    decision creates no group; ``MERGE`` merges nothing; ``SPLIT`` splits
    nothing; ``REJECT`` declines no request and ``DELAY`` defers none. The row
    is the durable record *that a human decided*, readable later by a human.
    Execution stays a separate, deliberate command in the domain that owns the
    thing being executed — and the recommend/decide separation depends on that
    gap staying open (ACT-21 field 15).

    **The demand context is the decision's own inputs, never a foreign key.**
    §19.8 rules that there is no recommendation table — demand aggregation is
    a read model over existing rows — so "the demand context the decision
    answers" is captured here as ``program_id``, ``level_id`` and
    ``pending_demand_count``: the three facts that were true when the decision
    was taken. A count is not a recommendation: it carries no threshold, no
    label and no advice, so nothing here anticipates ACT-20.

    ``pending_demand_count`` is a **point-in-time snapshot**, not a live
    figure. The pool it counted keeps moving after the decision; freezing the
    number is what makes the record explainable a year later.

    **Append-only.** OD-1 item 5 requires history is never silently deleted,
    and ACT-21 field 12 requires history is preserved, so — as with
    ``admission_request_status_history`` and ``admission_contact_attempts`` —
    **no UPDATE and no DELETE path exists at any layer**: this entity has no
    mutators and the repository contract exposes neither ``update`` nor
    ``remove``. A changed mind is a NEW decision, never a rewrite.

    Intentionally NOT an aggregate: the table has no ``version`` column — an
    append-only log cannot be concurrently modified (``admission_notes`` leaf
    precedent, ADR-033 §11).

    **Not a status.** §19.3 is explicit that the management decision produces
    NO lifecycle state: it is "a separate record referenced by the request,
    never a status of it". So a decision row never moves
    ``admission_requests.status``, never appends status history, and never
    bumps the request's ``version``.

    ``admission_request_id`` anchors the decision to the request it was taken
    against — that anchor is what makes ACT-21 field 8's "decision history on
    the request" a query rather than a scan, and it is the only reference this
    row holds. ``decided_by`` is the ambient ICurrentUser identity;
    ``rationale`` is nullable because §19.5 says so — a decision is valid
    without one, and a mandatory justification field invents a rule the owner
    has not ratified.
    """

    tenant_id: str
    admission_request_id: str
    decision: AdmissionManagementDecisionValue
    decided_at: datetime
    program_id: str
    level_id: str
    pending_demand_count: int
    decided_by: str | None = None
    rationale: str | None = None

    @staticmethod
    def record(
        *,
        tenant_id: str,
        admission_request_id: str,
        decision: AdmissionManagementDecisionValue,
        program_id: str,
        level_id: str,
        pending_demand_count: int,
        rationale: str | None = None,
        decided_at: datetime | None = None,
        decided_by: str | None = None,
    ) -> "AdmissionManagementDecision":
        """``RecordManagementDecision`` — the one authorized write.

        Named ``record`` rather than ``create`` because recording is the whole
        act: there is no follow-on effect to name. §19.6 keeps ``Queue`` and
        ``Reschedule`` out of the command vocabulary and forbids any
        approval/task/work-item term, so this is not an approval step and the
        row it appends enters no queue.

        Guards are the minimum the ratified field set implies — a decision
        must belong to a tenant, answer for a request, name a real demand
        context, and carry a count that is a count. Nothing validates
        *whether* the decision was wise: that judgement is the human's, and
        §19.5 authorizes no threshold against which to check it.
        """
        if decision is None:
            raise InvalidAdmissionConfigurationError("decision is required")
        if not isinstance(decision, AdmissionManagementDecisionValue):
            # A raw string would silently widen the §19.5 six-value
            # vocabulary, which is exactly what §19.6 forbids.
            raise InvalidAdmissionConfigurationError(
                "decision must be an AdmissionManagementDecisionValue"
            )
        if not program_id or not program_id.strip():
            raise InvalidAdmissionConfigurationError("program_id is required")
        if not level_id or not level_id.strip():
            raise InvalidAdmissionConfigurationError("level_id is required")
        if pending_demand_count is None or pending_demand_count < 0:
            raise InvalidAdmissionConfigurationError(
                "pending_demand_count must be zero or greater"
            )
        if rationale is not None and len(rationale) > _RATIONALE_MAX:
            raise InvalidAdmissionConfigurationError(
                f"rationale must be at most {_RATIONALE_MAX} characters"
            )
        return AdmissionManagementDecision(
            id=AdmissionManagementDecisionId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            admission_request_id=admission_request_id,
            decision=decision,
            decided_at=decided_at or datetime.now(UTC),
            program_id=program_id,
            level_id=level_id,
            pending_demand_count=pending_demand_count,
            decided_by=decided_by,
            rationale=rationale,
        )
