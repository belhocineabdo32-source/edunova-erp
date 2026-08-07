from __future__ import annotations

from dataclasses import dataclass

from app.application.query import Query


@dataclass(frozen=True)
class ListClassesQuery(Query):
    """Ratified query (ADR-039 §5) — GET /classes.

    Tenant-scoped list ordered by ``display_order`` then ``created_at``
    desc (OQ-8: deterministic presentation — parity with the schema's
    intended sort; the legacy list's missing explicit order is a parity
    bug fixed here)."""

    tenant_id: str


@dataclass(frozen=True)
class GetClassByIdQuery(Query):
    """Ratified query (ADR-039 §5) — GET /classes/{class_id}.

    Tenant ownership probe happens at the API layer (403/404) and in
    the handler (404 parity)."""

    tenant_id: str
    class_id: str