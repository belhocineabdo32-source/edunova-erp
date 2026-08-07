"""Academic Year domain package (ADR-038).

Production-aligned Academic Years catalog — the ``AcademicYear``
aggregate, 1:1 with the live ``academic_years`` table (zero
translation, D1 — NO ACL, ADR-038 §12). Ratified lifecycle = ACTIVE
<-> INACTIVE only (ADR-038 §5 — no invented status machine; the stored
4-value ``academicyearstatus`` enum is ratified legacy-parity data,
R-8; soft-terminal deactivation replaces delete, R-1); the dual-flag
``status`` + ``is_current`` pair is governed by ONE rule
(``is_current=True => status ACTIVE``; switching current auto-closes
the previous current — ADR-038 R-7); 4 events v1 (AcademicYearCreated /
AcademicYearUpdated / AcademicYearClosed / AcademicYearReactivated —
``tenant_id`` mandatory, post-commit only, catalog-only: zero
subscribers today, ADR-038 §7); tenant-by-construction (ADR-027).
Reference-only anchor contract (ADR-038 §6): the certified Enrollment
BC (BCMP-002) consumes ``academic_year_id`` identity-only (no import,
no FK — Discovery E-7); the legacy Classes BC keeps the frozen legacy
``AcademicYearRepository`` reader (ADR-038 R-4) — this domain never
navigates nor writes those tables.

Unsupported vocabulary is intentionally absent (ADR-038 §13): no
date-based auto-close engine (v1.1 candidate), no status machine, no
second aggregate, no pagination, no classes/programs/levels/groups
ownership.
"""

from app.domains.academic_year.identifiers import AcademicYearId

__all__ = ["AcademicYearId"]
