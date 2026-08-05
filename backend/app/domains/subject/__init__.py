"""Subjects domain package (ADR-036).

Production-aligned Subjects catalog — the ``Subject`` aggregate, 1:1 with
the live ``subjects`` table (zero translation, D1 — NO ACL, ADR-036 §12).
Ratified lifecycle = ``is_active`` boolean only (ADR-036 §5 — no invented
status machine; soft-terminal deactivation replaces delete, ADR-036 R-1);
4 events v1 (SubjectCreated / SubjectUpdated / SubjectDeactivated /
SubjectActivated — ``tenant_id`` mandatory, post-commit only, catalog-only:
zero subscribers today, Enrollment/Group are repo readers, ADR-036 §7);
tenant-by-construction (ADR-027). Reference-only anchor contract (ADR-036
§6): Enrollment (BCMP-002) and Group (BCMP-003) consume ``subjects.id``
identity-only — this domain never navigates nor writes enrollments/groups.

Unsupported vocabulary is intentionally absent (ADR-036 §11): no course,
no curriculum, no subject-category, no discipline, no material, no
module, no subject-type — zero production evidence.
"""

from app.domains.subject.identifiers import SubjectId

__all__ = ["SubjectId"]