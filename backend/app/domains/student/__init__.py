"""Students domain package (ADR-037).

Production-aligned Students catalog — the ``Student`` aggregate, 1:1 with
the live ``students`` table (zero translation, D1 — NO ACL, ADR-037 §12).
Ratified lifecycle = ACTIVE <-> INACTIVE only (ADR-037 §5 — no invented
status machine; the stored 4-value ``studentstatus`` enum is ratified
legacy-parity data, R-8; soft-terminal deactivation replaces delete,
R-1); 4 events v1 (StudentCreated / StudentUpdated / StudentDeactivated /
StudentActivated — ``tenant_id`` mandatory, post-commit only,
catalog-only: zero subscribers today, certified consumers are repo
readers, ADR-037 §7); tenant-by-construction (ADR-027). Reference-only
anchor contract (ADR-037 §6): Enrollment (BCMP-002), Admission (BCMP-006)
and Assessment (BCMP-007) consume ``students.id`` identity-only — this
domain never navigates nor writes those tables.

Unsupported vocabulary is intentionally absent (ADR-037 §11): no
classroom, no cohort, no attendance-policy, no fee-schedule, no
discipline-record, no guardian-machinery — zero production evidence
(the frozen legacy ``StudentRepository`` remains the read path for the
certified admission/assessment validators, ADR-037 R-4).
"""

from app.domains.student.identifiers import StudentId

__all__ = ["StudentId"]