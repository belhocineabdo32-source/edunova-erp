from __future__ import annotations

from dataclasses import dataclass

from app.application.query import Query


@dataclass(frozen=True)
class GetAdmissionRequestByIdQuery(Query):
    """Ratified query (ADR-033 §7) — GET /admission-requests/{id}.

    Tenant ownership probe happens at the API layer (403) and in the
    handler (404 parity)."""

    tenant_id: str
    request_id: str


@dataclass(frozen=True)
class ListAdmissionRequestsQuery(Query):
    """Ratified query (ADR-033 §7) — GET /admission-requests.

    Tenant-scoped list ordered ``created_at`` desc."""

    tenant_id: str