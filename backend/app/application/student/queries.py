from __future__ import annotations

from dataclasses import dataclass

from app.application.query import Query


@dataclass(frozen=True)
class ListStudentsQuery(Query):
    """Ratified query (ADR-037 §5) — GET /students.

    Tenant-scoped list ordered ``created_at`` desc."""

    tenant_id: str


@dataclass(frozen=True)
class GetStudentByIdQuery(Query):
    """Ratified query (ADR-037 §5) — GET /students/{id}.

    Tenant ownership probe happens at the API layer (403) and in the
    handler (404 parity)."""

    tenant_id: str
    student_id: str