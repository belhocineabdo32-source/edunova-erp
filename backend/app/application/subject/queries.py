from __future__ import annotations

from dataclasses import dataclass

from app.application.query import Query


@dataclass(frozen=True)
class ListSubjectsQuery(Query):
    """Ratified query (ADR-036 §5) — GET /subjects.

    Tenant-scoped list ordered ``created_at`` desc."""

    tenant_id: str


@dataclass(frozen=True)
class GetSubjectByIdQuery(Query):
    """Ratified query (ADR-036 §5) — GET /subjects/{id}.

    Tenant ownership probe happens at the API layer (403) and in the
    handler (404 parity)."""

    tenant_id: str
    subject_id: str