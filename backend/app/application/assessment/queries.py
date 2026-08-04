from __future__ import annotations

from dataclasses import dataclass

from app.application.query import Query


@dataclass(frozen=True)
class ListAssessmentsQuery(Query):
    """Ratified query (ADR-034 §7) — GET /assessments.

    Tenant-scoped list ordered ``created_at`` desc."""

    tenant_id: str


@dataclass(frozen=True)
class GetAssessmentByIdQuery(Query):
    """Ratified query (ADR-034 §7) — GET /assessments/{id}.

    Tenant ownership probe happens at the API layer (403) and in the
    handler (404 parity)."""

    tenant_id: str
    assessment_id: str


@dataclass(frozen=True)
class ListAssessmentsByStatusQuery(Query):
    """Ratified query (ADR-034 §7) — GET /assessments?status=...

    Tenant-scoped status filter over the ratified lifecycle."""

    tenant_id: str
    status: str


@dataclass(frozen=True)
class ListAssessmentsByGroupQuery(Query):
    """Ratified query (ADR-034 §7) — GET /assessments?group_id=...

    Tenant-scoped group filter (``group_id`` is empty-safe on the
    aggregate — program/level-wide assessments have none)."""

    tenant_id: str
    group_id: str


@dataclass(frozen=True)
class ListAssessmentsByStudentQuery(Query):
    """Ratified query (ADR-034 §7) — GET /assessments?student_id=...

    Tenant-scoped student filter through the per-student roster rows.
    (ListAssessmentsByType is NOT ratified — the type dimension is
    rejected, ADR-034 §5.2/R-3.)"""

    tenant_id: str
    student_id: str