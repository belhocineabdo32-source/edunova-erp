from __future__ import annotations

from dataclasses import dataclass

from app.application.query import Query


@dataclass(frozen=True)
class ListAcademicYearsQuery(Query):
    """Ratified query (ADR-038 §5) — GET /academic-years.

    Tenant-scoped list ordered ``start_date`` desc (legacy list
    parity)."""

    tenant_id: str


@dataclass(frozen=True)
class GetAcademicYearByIdQuery(Query):
    """Ratified query (ADR-038 §5) — GET /academic-years/{id}.

    Tenant ownership probe happens at the API layer (403) and in the
    handler (404 parity)."""

    tenant_id: str
    academic_year_id: str