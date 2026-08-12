from __future__ import annotations

from dataclasses import dataclass

from app.application.query import Query


@dataclass(frozen=True)
class ListTeachersQuery(Query):
    """Ratified query (ADR-041 §11) — GET /teachers/.

    Tenant-scoped paged listing ordered by ``employee_code`` with an
    optional ``employee_code`` search filter (legacy list parity —
    page/page_size/total/pages preserved verbatim)."""

    tenant_id: str
    page: int = 1
    page_size: int = 20
    search: str | None = None


@dataclass(frozen=True)
class GetTeacherByIdQuery(Query):
    """Ratified query (ADR-041 §11) — GET /teachers/{teacher_id}.

    Tenant ownership probe happens at the API layer (403/404) and the
    handler re-checks tenant scope (404 parity, no disclosure)."""

    tenant_id: str
    teacher_id: str
