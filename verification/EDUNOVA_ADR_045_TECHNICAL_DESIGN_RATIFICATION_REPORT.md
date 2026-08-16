# EDUNOVA ADR-045 — TECHNICAL DESIGN RATIFICATION REPORT

**Act:** Governance / documentation ratification only — zero application changes
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene`
**Status:** TECHNICAL DESIGN RATIFIED · TQ1–TQ18 RATIFIED TECHNICAL DIRECTION · CONSISTENCY PASS — 18/18 · IMPLEMENTATION NOT AUTHORIZED · NO APPLICATION CHANGES

---

## A. Ratification Scope
Ratifies the ADR-045 Technical Design (TQ1–TQ18) as recorded in the decision register, based on the Technical Design (A–AP), the consistency report (18/18 PASS), and the TQ decision register. **No reinterpretation, no new technical decisions, no TQ19+.** The annex (`governance/EDUNOVA_ADR_045_TECHNICAL_DESIGN_RATIFICATION.md`) is append-only — historical ADR-045/Technical Design/register text preserved.

## B. Baseline / Git Safety
HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` unchanged. Changed files this Act: `governance/EDUNOVA_ADR_045_TECHNICAL_DESIGN_RATIFICATION.md` (new), `verification/EDUNOVA_ADR_045_TECHNICAL_DESIGN_RATIFICATION_REPORT.md` (new), ADR_INDEX / PROJECT_STATUS / HANDOFF / CHANGELOG (append-only). **Zero application source files modified** (verified — no backend/app, backend/tests, frontend/src, alembic, requirements, docker-compose changes). No secrets; temp scripts removed.

## C. Ratification Basis Verification
- `governance/EDUNOVA_ADR_045_TECHNICAL_DESIGN.md` — present (A–AP complete).
- `verification/EDUNOVA_ADR_045_TQ1_TQ18_CONSISTENCY_REPORT.md` — present (18/18 PASS; no CONFLICT rows).
- `governance/EDUNOVA_ADR_045_TQ1_TQ18_DECISION_REGISTER.md` — present (TQ1–TQ18 recorded).

## D. Ratified Decisions (summary)
TQ1 Schema-driven TemplateDefinition · TQ2 Central Typed Data Source Catalog · TQ3 Completion Policy Schema + Evaluator · TQ4 Full Structured Historical Snapshot · TQ5 Explicit Original→Replacement reissue · TQ6 Independent sequence per Document Type · TQ7 Opaque High-Entropy Verification Token · TQ8 Tenant/Year/Type/Document-ID storage key · TQ9 Category-based retention · TQ10 HTML/CSS + Jinja2-class + WeasyPrint-class rendering · TQ11 Structured Excel Exporter · TQ12 Synchronous-first + background at thresholds · TQ13 Administrative/Sensitive Audit · TQ14 Template + Localization Variants · TQ15 Tenant Asset Library + Controlled References · TQ16 Schema-defined Excel Formulas · TQ17 Multi-factor Thresholds + Benchmarking · TQ18 Fine-grained Capability Permissions (design only).

## E. Safeguards Confirmed
- **ADR-044 Q12:** Template Version ≠ Historical Snapshot ≠ Rendered Immutable Document; Asset/Completion-Policy/Template versions preserved — historical documents retain their configuration context.
- **BR-FIN-035:** Finance confirms payment → receipt generation → immutable receipt → manual print; rendering failure never mutates/rolls back a committed payment; generation retryable + idempotent.
- **RBAC:** TQ18 design-only — no permissions/roles/matrix changes; future creation requires separate authorization.
- **Domain ownership:** Document Engine never owns domain truth (Academic/Enrollment/Group/Attendance/Finance/Completion authoritative).
- **Tenant isolation:** preserved (all TQ surfaces tenant-scoped per the consistency verification).

## F. Open Implementation-Level Details
Exact numbering format · exact QR payload beyond opaque-token principle · final storage backend within the abstraction · exact numeric thresholds · API contracts · DB schema · renderer configuration — intentionally open, NOT governance conflicts, do not reopen ratified decisions.

## G. Zero Implementation
No backend/frontend/database/migrations/models/APIs/dependencies/Docker/Redis/Postgres/storage/templates/certificates/receipts/reports/attendance-sheets/permissions/roles changes. Documentation only.

## H. Final Status

# ADR-045: RATIFIED · Q1–Q17: RATIFIED DIRECTION
# TECHNICAL DESIGN: RATIFIED · TQ1–TQ18: RATIFIED TECHNICAL DIRECTION · CONSISTENCY: PASS — 18/18
# IMPLEMENTATION: NOT AUTHORIZED · APPLICATION CHANGES: NONE
# DEPENDENCIES: NOT INSTALLED · MIGRATIONS: NOT CREATED · APIS: NOT CREATED · PERMISSIONS: NOT CREATED
# ADR-044: PRESERVED · BR-FIN-035: PRESERVED · TENANT ISOLATION: PRESERVED

**STOP.** Do NOT begin implementation. Wait for a separate explicit IMPLEMENTATION AUTHORIZATION ACT.
