"""Classes domain package (ADR-039).

Production-aligned Classes catalog — the ``Class`` aggregate, 1:1 with
the live ``classes`` table (zero translation, D1 — storage-is-the-
contract; ADR-039 §12; NO ACL needed — the mapper is a zero-
translation mapping of the same attributes). Ratified lifecycle =
``is_active`` boolean only (ADR-039 §5 R-07 — no invented status
machine, no enum — R-8 N/A); soft-terminal deactivation replaces
delete (R-1); 4 events v1 (ClassCreated / ClassUpdated /
ClassDeactivated / ClassActivated — ``tenant_id`` mandatory,
post-commit only, catalog-only: zero subscribers today — the only
existing consumer of the catalog is the Academic Years close-guard
(ADR-038 R-3), a repository COUNT probe that never emits domain
events; ADR-039 §7); tenant-by-construction (ADR-027). Identity-only
anchors (R-9): ``program_id`` / ``academic_year_id`` reference Program
and Academic Year identities WITHOUT duplicating their data and
without navigating their tables (same-tenant parity probes live at the
repository layer, read-only).

Unsupported vocabulary is intentionally absent (ADR-039 §13/OQ-2/3/9):
no room, no timetable, no shift, no level anchor, no teacher
assignment, no roster, no status enum — zero production evidence
(E-1/E-2/E-10); Class never merges with Group (D-1 Option C rejected).
"""

from app.domains.classes.identifiers import ClassId

__all__ = ["ClassId"]