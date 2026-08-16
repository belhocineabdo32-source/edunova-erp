# EDUNOVA ADR-044 — FINAL PRE-RATIFICATION REVIEW

**Act:** Final governance review — internal + source consistency of PROPOSED ADR-044 (no implementation; no ratification)
**Date:** 2026-08-15
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · scale 10.79.0 · ADR-044 remains **PROPOSED / PENDING RATIFICATION**

---

## A. Review Objective
Determine whether ADR-044 accurately expresses the Configuration-Driven EduNova product direction without contradicting ratified decisions and without turning MAS-specific rules into universal EduNova rules.

## B. Documents Inspected
`docs/architecture/adr/ADR-044-…md` (full) · ADR-031 · ADR-034 · ADR-043 (format/ratification precedent) · `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md` · `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md` · `governance/EDUNOVA_OPERATIONAL_UX_BLUEPRINT.md` · `governance/EDUNOVA_CONFIGURABLE_CURRICULUM_ASSESSMENT_MODEL.md` · blueprint BUSINESS_DECISIONS/PROGRAM_DOMAIN_SPEC · current source (`app/schemas/level.py`, `app/infrastructure/persistence/program/level_table.py`, subject/domain freeze lists) · PROJECT_STATUS/HANDOFF/CHANGELOG.

## C. Source-of-Truth Hierarchy
Applied: ratified decisions → BD/blueprint → ADRs/domain specs → Master Matrix → Scenarios → UX Blueprint → erp source. Historical/superseded items kept identifiable; nothing rewritten.

## D. ADR-031 Review (verified against the actual ADR text)
- Froze: `book_package`, `assessment_plan`, `BookPrice`, `AssignBookPackageToLevel`, `AssignAssessmentPlanToLevel`, island tables, fabricated lifecycle commands, `PromotionPolicy`/`PlacementPolicy` skeletons — VERIFIED verbatim.
- Why: island on a fictional schema (tables absent from live PG); zero production artifact; divergence prevention.
- Remains valid: `program`/`level` vocabulary, `display_order`, boolean `is_active`, per-school uniqueness, delete-guard, two-aggregate shape.
- Tension: configurable-platform direction + MAS two-distinct-book-products derivation are unrepresentable under the freeze.
- Reopen surface: only the book/assessment-plan configuration vocabulary, via a NEW ADR (the freeze explicitly permits it).
- **Verdict: ADR-031 PRESERVED (historical text unchanged) + PARTIALLY SUPERSEDED BY PROPOSED ADR-044 (proposed direction only — supersession NOT ratified).**

## E. ADR-034 Review (verified against the actual ADR text)
- Rejected/froze: 6 assessment types, 5 policies, skill machinery, `unit_number`, `student_ids` roster column, `skill_results` table, recommendation machinery — VERIFIED verbatim (R-3; `skill_results` NOT created).
- Why: fabricated island machinery with no production counterpart; invented lifecycle.
- Remains valid: single-catalog lifecycle (SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED), Assessment/Result/Note shapes, dead-event retirement, no lifecycle semantics on `teacher_comments`.
- Proposal scope: ONLY the configuration surface (plan items: type/skill/scope/sequence) — explicitly NOT the 6-type lifecycle/recommendation machinery.
- **Verdict: ADR-034 PRESERVED (historical text unchanged) + PROPOSED partial supersession of the configuration surface only (NOT ratified).**

## F. ADR-044 Internal Consistency
Checked contradictions:
- MAS book: corrected model (two distinct products) consistent throughout; the only "shared by two levels" occurrences are NEGATIVE statements ("NOT one book shared by two levels") ✓
- Curriculum: described consistently as ABSENT today + PROPOSED future concept (never existing/implemented) ✓
- Assessment Plan: frozen (ADR-031) + single catalog (ADR-034) + PROPOSED configuration-surface reopen — no "already configurable" claim ✓
- MAS universality: explicitly school-specific in §3.5, §8bis, §9 ✓
- Group pricing ownership: preserved everywhere (BR-FIN-035; no new pricing owner) ✓
- Proposed-as-implemented: none found; explicit "does not implement book sales" notes ✓
- Open questions: listed as OPEN (§9), not resolved ✓
- Reference error found + corrected: §3.2 "per §7" → "per §9" ✓ (documentary)
- Wording refined: §8 Scope row "MAS half-book scopes" → "MAS book products with distinct content scopes (Units 1–7 / Units 8–15 per level)" ✓ (documentary)

## G–T. Concept-by-Concept (current vs proposed, per ADR-044)
- G Generic model: School/Tenant → Program → [Curriculum] → Level → [Unit/Scope] → [Publisher Source Book] → [School Book Product] → [Assessment Plan] — every bracketed node explicitly CURRENT-absent / PROPOSED / OPEN; no node claimed implemented beyond Program/Level.
- H Curriculum: PROPOSED/GOVERNANCE_REQUIRED (cardinality OPEN) — never claimed existing (repo grep: word appears only in subject-domain freeze lists) ✓
- I Level: configurable code/name/display_order VERIFIED from source (`display_order` in LevelBase; `uq_level_code_per_program`); A1…C1 and MAS Starter/1…12 conceptually expressible WITHOUT new implementation; CEFR NOT introduced as invariant (OPEN) ✓
- J Scope: no unit entity; `unit_number` free-text; scope config PROPOSED/OPEN ✓
- K Publisher Source Book: correctly distinguished from operational products ✓
- L MAS Book Product: two distinct products per source book; one per level; own scope; independent sale — consistent with the correction ✓
- M Book Package: frozen (ADR-031) → PROPOSED reopen; not collapsed with Source Book / Operational Product ✓
- N Pricing: Group owns operational pricing; Finance consumes (BR-FIN-035); no new pricing owner; Book pricing OPEN/GOVERNANCE_REQUIRED ✓
- O Assessment Configuration: PROPOSED surface (plan items: type/skill/scope/sequence) — not claimed existing ✓
- P Assessment Lifecycle: preserved verbatim (SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED); configuration separated from lifecycle ✓
- Q/R/S MAS F&F/Beehive/Édito: preserved exactly (Starter; Books 1–6 → Levels 1+2…11+12; odd = Units 1–7, even = Units 8–15 for F&F; Beehive odd → Units 1–5 / even → Units 6–10; Édito L1–2→A1 … L11–12→C2/DELF-DALF) — consistent with the curriculum model doc; MAS-specific only ✓
- T Non-language programs: Mathematics/Cooking/Pastry OPEN; no structure invented ✓

## U. Historical Data
Versioning/effective-dating/historical-preservation questions identified as OPEN (§9) — the conceptual Level-transition scenario explicitly states L1 purchase remains unchanged and that the backend does not implement book sales ✓.

## V. RBAC
No permission invented; who-may-configure-curriculum/books/plans/skills/types = OPEN/GOVERNANCE_REQUIRED ✓.

## W. Tenant Isolation
ADR-044 states future configuration is tenant-scoped; no cross-tenant authority; no frontend tenant authority; no JWT change ✓.

## X. Governance Conflict Matrix

| Area | Current Ratified State | ADR-044 Proposal | Conflict? | Resolution | Status |
|---|---|---|---|---|---|
| Program | Ratified (ADR-031/BD-001) | Unchanged | No | — | RATIFIED (unchanged) |
| Curriculum | Absent | First-class concept | Directional | New concept (cardinality OPEN) | PROPOSED/GOVERNANCE_REQUIRED |
| Level | Configurable code/name/order | Confirmed sufficient | No | — | RATIFIED (existing) |
| Scope | No unit entity; free-text unit_number | Config surface | Directional | New surface | PROPOSED/OPEN |
| Publisher Source Book | None | First-class configuration | Directional | Reopen | PROPOSED |
| School Book Product | None | First-class configuration (two per source book in MAS) | Directional | Reopen | PROPOSED |
| Book Package | Frozen (ADR-031) | Reopen as configuration | Yes (freeze) | New ADR mechanism | PROPOSED (reopen) |
| Book Price | Frozen (ADR-031) | Configuration surface | Yes (freeze) | New ADR; ownership preserved | PROPOSED |
| Assessment Type | Rejected (ADR-034) | Configurable types (no 6-type lifecycle) | Yes (freeze) | Partial supersession | PROPOSED/GOVERNANCE_REQUIRED |
| Skill | Rejected (ADR-034) | Configurable dimensions | Yes (freeze) | Partial supersession | PROPOSED/OPEN |
| Assessment Plan | Frozen (ADR-031); single catalog (ADR-034) | Config surface | Yes (freeze) | Partial supersession | PROPOSED |
| Assessment Lifecycle | Ratified (ADR-034) | Unchanged | No | — | RATIFIED (unchanged) |
| MAS Levels | PENDING (user-provided) | School profile only | No (explicit) | Profile ratification | PENDING RATIFICATION |
| CEFR | Blueprint examples only | Mapping helper | Directional | — | OPEN |
| Group Pricing | Design: Group owns (BR-FIN-035) | Preserve ownership | No | — | RATIFIED-design (surface PROPOSED) |
| Historical Records | Version tokens; snapshots deferred | Preservation questions OPEN | No | — | OPEN/DEFERRED |
| Non-language Programs | OPEN | OPEN | No | — | OPEN |

## Y. Open Questions
All 17 from §9 (cardinalities, book semantics, pricing details, types/skills/plans customization, versioning, effective dating, historical preservation, CEFR, non-language, RBAC ownership) remain OPEN — none resolved by the review (by design of a proposal).

## Z. Blocking Issues
**None.** After the two documentary corrections (reference fix §3.2; wording refinement §8 Scope row), ADR-044 is internally consistent, source-consistent, and accurately separates current/proposed/open. Open governance questions are expected proposal content — they are explicitly open, not blockers to submission.

## AA. Documentary Corrections Applied (this review)
1. §3.2 reference: "per §7" → "per §9" (curriculum cardinality questions live in §9).
2. §8 Scope/Units row: "MAS half-book scopes" → "MAS book products with distinct content scopes (Units 1–7 / Units 8–15 per level)".
No other changes to ADR-044; status markers unchanged (PROPOSED/PENDING RATIFICATION ×5).

## AB. Application Change Audit
git audit below: **ZERO application changes** — no backend/frontend/schema/migration/API/permission/JWT/tenant modification. Only ADR-044 (documentary corrections), this review report, and append-only state docs.

## AC. Security Audit
No permission/JWT/tenant/API change; no secrets; tenant isolation unchanged; no implementation.

## AD. Final Verdict

# READY FOR RATIFICATION

ADR-044 is internally consistent and accurately expresses the Configuration-Driven product direction: MAS-specific rules remain MAS-specific (PENDING), freezes are documented with a legitimate reopen mechanism ("a new ADR"), pricing ownership is preserved, no capability is presented as implemented, and open questions remain explicitly open. The two documentary corrections (reference + wording) were applied. **Ratification itself remains PENDING — the ARB/Board decision is a separate governance act; the Coding Agent has not ratified and will not.**

# ADR-044 STATUS: PROPOSED / PENDING RATIFICATION

**STOP.** No ratification, no implementation, no backend gap analysis begins without explicit ARB/Board authorization.
