from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.query import Query


@dataclass(frozen=True)
class GetAdmissionRequestByIdQuery(Query):
    """Ratified query (ADR-033 §7) — GET /admission-requests/{id}.

    Tenant ownership probe happens at the API layer (403) and in the
    handler (404 parity)."""

    tenant_id: str
    request_id: str


@dataclass(frozen=True)
class ListAdmissionNotesQuery(Query):
    """ACT-06 - GET /admission-requests/{id}/notes.

    Read half of the shipped notes capability (BR-108): notes were
    write-only. Tenant ownership probe happens at the API layer (403)
    and in the handler (404 parity). Ordering: created_at asc
    (repository contract - deterministic)."""

    tenant_id: str
    request_id: str


@dataclass(frozen=True)
class ListAdmissionStatusHistoryQuery(Query):
    """ADR-033 §19.5 (Amendment A1) — GET
    /admission-requests/{id}/status-history.

    The permanent transition log for one request. Read-only by construction:
    the repository exposes no update and no delete (§19.5), so this query is
    the *only* surface the log has. Tenant ownership probe happens at the API
    layer (403) and in the handler (404 parity). Ordering: ``changed_at``
    asc, ``id`` asc as the deterministic tie-break."""

    tenant_id: str
    request_id: str


@dataclass(frozen=True)
class ListAdmissionContactAttemptsQuery(Query):
    """ADR-033 §19.5 (Amendment A1) — GET
    /admission-requests/{id}/contact-attempts.

    The BR-105/109 contact history for one request. Read-only by
    construction: the table is append-only and the repository exposes no
    update and no delete (§19.5), so this query is the *only* read surface
    the attempt log has — an attempt is never silently deleted (OD-1 item
    5). Tenant ownership probe happens at the API layer (403) and in the
    handler (404 parity). Ordering: ``attempted_at`` asc, ``id`` asc as the
    deterministic tie-break."""

    tenant_id: str
    request_id: str


@dataclass(frozen=True)
class ListAdmissionManagementDecisionsQuery(Query):
    """ADR-033 §19.5 (Amendment A1) — GET
    /admission-requests/{id}/management-decisions.

    The decision history for one request (plan ACT-21 field 8: "the decision
    history on the request"; field 12: "history is preserved"). Read-only by
    construction: the table is append-only and the repository exposes no update
    and no delete, so this query is the *only* read surface the record has and a
    superseded decision stays visible rather than being overwritten.

    Scoped to one request deliberately. There is no cross-request or
    per-program aggregate here: aggregating decisions over a demand group is
    the shape of the recommendation table §19.8 refuses, and ACT-20 owns demand
    aggregation.

    Gated by ``admission.view``, not ``admission.decide`` — reading what was
    decided is a read (§19.7: "reads → ``admission.view``"). Tenant ownership
    probe happens at the API layer (403) and in the handler (404 parity).
    Ordering: ``decided_at`` asc, ``id`` asc as the deterministic tie-break."""

    tenant_id: str
    request_id: str


@dataclass(frozen=True)
class ListAdmissionFollowUpsQuery(Query):
    """ACT-19 — GET /admission-requests/follow-ups?due_on=YYYY-MM-DD.

    The reception follow-up queue (ADR-033 §19.5): the requests whose
    **current open** follow-up date is ``due_on``. One indexed equality on
    the stored projection, not a per-request aggregate over the append-only
    attempt history — the same principle that motivated ACT-09/ACT-10.

    ``due_on`` is required and carries no default. "Today" is a business-day
    judgment and no source ratifies a school timezone, so the caller — which
    knows its own local date — states which day it means; the server never
    guesses one. Equality, not ``<=``: "due or overdue" is Operations Center
    vocabulary that §19.6 keeps forbidden.

    Tenant-scoped; a request with a NULL follow-up date never matches.
    Ordering: ``created_at`` asc, ``id`` asc."""

    tenant_id: str
    due_on: date


@dataclass(frozen=True)
class ListAdmissionRequestsQuery(Query):
    """Ratified query (ADR-033 §7) — GET /admission-requests.

    Tenant-scoped list ordered ``created_at`` desc.

    ACT-29 (Enrollment V2): ``student_id`` optionally narrows the list to the
    requests that name one student, so a student workspace can show "how this
    student arrived" without reading every request in the tenant and filtering
    in the browser. It reads the identity-only link ACT-05/ACT-22 already
    write; it adds no state, no ordering rule and no vocabulary. Omitted, this
    is the list that shipped."""

    tenant_id: str
    student_id: str | None = None


@dataclass(frozen=True)
class ListPlacementTestsQuery(Query):
    """ACT-24 — GET /admission-requests/{id}/placement-tests (ADR-033 §20.6,
    Amendment A2).

    Every placement test scheduled for one request, oldest first. Scoped to one
    request deliberately: a cross-request or per-program read would be the
    "how many COMPLETED tests exist" shape a retake rule needs, and §20.10 item
    1 leaves retake semantics undecided.

    Nothing is reduced on the way out — no "current" test is selected and no
    satisfaction flag is computed. §20.7 gives the gate to ACT-25; answering it
    here would be doing that act's work without its authorization.

    Gated by ``admission.view`` (§20.9 — reads create no code). Tenant ownership
    probe happens at the API layer (403) and in the handler (404 parity)."""

    tenant_id: str
    request_id: str


@dataclass(frozen=True)
class GetPlacementResultQuery(Query):
    """ACT-24 — GET /placement-tests/{id}/result (ADR-033 §20.6 item 3).

    The one result of one test, or 404 when none was recorded. Single-valued by
    ``uq_placement_result_per_test``, so there is no list and no "latest"
    selection.

    ``recommended_level_id`` comes back exactly as recorded, never replaced by
    the level of a later override (§20.6 — an override is recorded beside the
    recommendation, not over it). The override trail is a separate read.

    Gated by ``admission.view`` (§20.9). Tenant ownership probe happens at the
    API layer (403) and in the handler (404 parity)."""

    tenant_id: str
    placement_test_id: str


@dataclass(frozen=True)
class ListPlacementLevelOverridesQuery(Query):
    """ACT-24 — GET /placement-results/{id}/level-overrides (ADR-033 §20.6
    item 4).

    The override trail for one result, oldest first. Read-only by construction:
    the table is append-only and the repository exposes no update and no delete
    (§20.6 — "no UPDATE and no DELETE path may exist at any layer"), so this
    query is the *only* surface the trail has and a superseded override stays
    visible beside the one that followed it.

    Returned unreduced: no effective level is computed from the trail (§20.6
    forbids derivation in every form) and no ordering is presented as
    precedence, because §20.10 item 5 has not ruled whether overriding an
    override is legitimate.

    Gated by ``admission.view``, not ``admission.decide`` — reading what was
    decided is a read (§19.7, §20.9). Ordering: ``decided_at`` asc, ``id`` asc
    as the deterministic tie-break."""

    tenant_id: str
    placement_result_id: str