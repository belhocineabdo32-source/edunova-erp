# EDUNOVA CONFIGURATION-DRIVEN ACADEMIC MODEL — GOVERNANCE REPORT

**Act:** Governance/architecture decision (ADR reconciliation) — documentation only; no implementation
**Date:** 2026-08-15
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene` · scale 10.79.0

---

## A. Baseline
HEAD `f0793947` (= v2.0.0) · backend 2,563 tests · frontend 97 tests · dev DB head `c2a3b4c5d6e7` · four governance docs complete (Master Matrix, Master Scenarios, UX Blueprint, Configurable Curriculum & Assessment Model).

## B. Source Documents
All four primary governance docs + ADR-031 (verbatim freeze clauses), ADR-034 (verbatim rejected list + future-ADR enforcement clause), ADR-043 (ADR format/ratification precedent), BUSINESS_DECISIONS (BD-001/002/003/019/021), PROGRAM_DOMAIN_SPEC, blueprint curriculum grep (zero), erp `app/schemas/{program,level,assessment}.py`, `ADR_INDEX.md`, PROJECT_STATUS/HANDOFF/CHANGELOG.

## C. ADR-031 Analysis
- **Froze:** `book_package`, `assessment_plan`, `BookPrice`, `AssignBookPackageToLevel`, `AssignAssessmentPlanToLevel`, island tables (`book_packages`/`assessment_plans`/…), fabricated lifecycle commands, `PromotionPolicy`/`PlacementPolicy` skeletons.
- **Why:** island on a fictional schema (tables absent from live PG); zero production artifact; divergence prevention.
- **Conflict:** configurable-platform direction needs Book/Book Package/Assessment Plan as configuration; the MAS derivation of two distinct operational book products from one publisher source book (each product → one Level, one scope) is unrepresentable.
- **Still valid:** `program`/`level` production vocabulary, `display_order`, boolean `is_active`, per-school uniqueness, delete-guard, two-aggregate shape.
- **To reopen:** ONLY the book/assessment-plan configuration vocabulary — the freeze itself permits "a new ADR".
- **Proposed action:** reopen via PROPOSED ADR-044; new ratified schema decisions required separately.

## D. ADR-034 Analysis
- **Froze/rejected:** 6 assessment types, 5 policies, skill machinery, `unit_number`, `student_ids` roster column, `skill_results` table, recommendation machinery.
- **Why:** fabricated island machinery with no production counterpart; invented lifecycle; vocabulary-freeze precedent.
- **Conflict:** configurable assessment structures (per-curriculum plans/types/skills) are the product direction.
- **Still valid:** single-catalog lifecycle (SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED), Assessment/Result/Note shapes, dead-event retirement, no lifecycle semantics on `teacher_comments`.
- **To reopen:** ONLY the configuration surface (plan items: type/skill/scope/sequence + governed attributes) — NOT the rejected 6-type lifecycle.
- **Proposed action:** partial supersession via PROPOSED ADR-044.

## E. Generic Model Decision
Conceptual model School/Tenant → Program → [Curriculum] → Level → [Unit/Scope] → [Book/Book Package] → [Assessment Plan] is **PROPOSED** — nodes marked by the freeze/absence status; nothing ratified by this act.

## F. Curriculum Decision
**PROPOSED/GOVERNANCE_REQUIRED** — first-class conceptual Curriculum proposed; cardinality questions (Program→Curriculum, Curriculum→Level, multiple curricula per tenant) all OPEN.

## G. Level Decision
**CONFIRMED RATIFIED-EXISTING** — `code`/`name`/`display_order` tenant-configurable (verified from LevelBase + `uq_level_code_per_program`); sufficient for A1…C1, Beginner…Advanced, and MAS 1–12 WITHOUT implementation. No missing concept identified for naming/ordering.

## H. Book Decision
**PROPOSED/GOVERNANCE_REQUIRED** — **Publisher Source Book** and **School Operational Book Product** as first-class configuration concepts; the MAS case (one source book → two distinct operational products, one per Level/scope) requires the reopened vocabulary + a new schema decision.

## I. Book Package Decision
**PROPOSED** — reopen the ADR-031 frozen vocabulary via ADR-044; package/level/scope cardinality OPEN.

## J. Assessment Decision
**PROPOSED (partial supersession of ADR-034)** — configurable Assessment Plans (items: type/skill/scope/sequence + governed attributes); ratified lifecycle/catalog semantics preserved.

## K. Skills Decision
**PROPOSED/OPEN** — configurable skill dimensions (English/French examples); `skill_results`/skill machinery NOT resurrected by this act.

## L. MAS Decision
**MAS-SPECIFIC CONFIGURATION PROPOSAL — PENDING RATIFICATION.** Family & Friends (Starter; Books 1–6 → Levels 1+2…11+12; odd = first half + unit/continuous/initial-starter/unit/progress/skills/mid-year; even = second half + unit/progress/skills/Oxford end-of-year) · Beehive (Starter; odd → Units 1–5; even → Units 6–10; continuous/unit/progress/final) · Édito (L1–2→A1 … 9–10→C1; 11–12→C2/DELF-DALF) — preserved verbatim; NOT universal EduNova policy.

## M. Non-Language Program Decision
**OPEN** — Mathematics/Cooking/Pastry structures not decided; not forced into language-like models.

## N. Pricing Ownership Decision
**Preserved: Group owns operational pricing; Finance consumes (BR-FIN-035).** Book Price, if reopened, is configuration owned by the curriculum/academic configuration — NOT a Finance pricing owner. No new pricing owner created.

## O. Configuration Boundaries
CONFIGURABLE (tenant-level naming, group capacity/status, contract fields, payment methods, roles) · POLICY (policy-catalog parameters — POLICY_UNDEFINED) · WORKFLOW (engine DEFERRED) · RBAC (implemented; who-may-configure-curriculum OPEN) · DOMAIN INVARIANT (BR-061 one-or-more levels; attendance invariants; BR-FIN-035) · DEFERRED (PriceSnapshot, scheduling, workflow wiring) · OPEN/PROPOSED (curriculum/books/plans/skills/scope).

## P. Open Governance Questions
Program→Curriculum cardinality · Curriculum→Level cardinality · Level→Scope cardinality · Level→Book cardinality · Book→Level cardinality · Book Package semantics · Book-pricing ownership details · Assessment-Type customization · Skill customization · Assessment-Plan versioning · effective dating · historical assessment preservation · CEFR mapping · custom levels (supported) · non-language programs · curriculum permissions · configuration ownership — **all classified OPEN/PROPOSED/GOVERNANCE_REQUIRED; none answered.**

## Q. Proposed ADR
**`docs/architecture/adr/ADR-044-configuration-driven-academic-model.md` — PROPOSED / PENDING RATIFICATION** (created per the repo ADR format and the ADR-043 precedent: the Coding Agent does not ratify; ARB/Board ratification is a separate act). No matrix/scenario/UX doc updated as ratified.

## R. Matrix Impact
**None applied** (per convention: not ratified → Master Matrix NOT updated as if ratified). If ADR-044 is ratified, the Matrix's Curriculum/Books/Plans rows would move from PROPOSED/OPEN to RATIFIED-configurable in a subsequent act.

## S. Scenario Impact
**None applied** (not ratified). Future ratification would update the Master Scenarios' book/assessment/level-progression rows.

## T. UX Impact
**None applied.** Relates to the UX Blueprint: Configuration Workspace and Assessment Workspace would gain surfaces ONLY after ratification + schema decisions; Student 360 book sections remain blocked meanwhile.

## U. Files Changed
- NEW `docs/architecture/adr/ADR-044-configuration-driven-academic-model.md` (PROPOSED/PENDING RATIFICATION)
- NEW `verification/EDUNOVA_CONFIG_DRIVEN_ACADEMIC_MODEL_GOVERNANCE_REPORT.md` (this report)
- Append-only state docs (PROJECT_STATUS / HANDOFF / CHANGELOG)
- No other files.

## V. Git Audit
Verified below: zero application changes; ADR-031/034 preserved byte-identical (untouched); only the two artifacts + state docs.

## W. Security Confirmation
No permission/JWT/tenant/API change; no secrets; tenant isolation unchanged; no application files touched.

## X. No Application Implementation
Governance only: no model/endpoint/DTO/enum/table; no configuration surface; no gap implemented; no ADR ratified by this act.

## Y. MAS BOOK PRODUCT SEMANTICS — CORRECTION (applied before ratification)

**Correction applied to ADR-044** (and to the framing lines above): the shorthand "one publisher book → two MAS levels" is withdrawn as an operational meaning.

**Corrected operational model:** ONE ORIGINAL PUBLISHER SOURCE BOOK → MAS-SPECIFIC BOOK PRODUCTION → TWO DISTINCT MAS BOOK PRODUCTS → each product belongs to ONE MAS Level → each product has its own scope (Units 1–7 / Units 8–15) → each product is sold separately and recorded separately in student purchase history.

**Terminology:** Publisher Source Book (e.g., Family & Friends Book 1) · MAS Book Product (e.g., MAS A1 Level 1; MAS A1 Level 2) · Book Scope (units/content in the product) · Level Assignment (one product per Level) · Book Sale (sale of the actual operational product) · Book Purchase History (Level 2 purchase must NOT overwrite the Level 1 purchase — conceptually separate; current backend does not implement book sales).

**MAS Book Product matrix (mandatory, proposal):** Book 1 → MAS Book L1 (L1, Units 1–7, YES) + MAS Book L2 (L2, Units 8–15, YES) · Book 2 → L3 (Units 1–7) + L4 (Units 8–15) · Book 3 → L5 + L6 · Book 4 → L7 + L8 · Book 5 → L9 + L10 · Book 6 → L11 + L12 — every row operationally separate.

**Level transition scenario (conceptual):** Student at L1 purchases MAS Book Level 1 → progresses to L2 → requires MAS Book Level 2 → new sale; historical L1 purchase unchanged. Not implemented; do not claim implementation.

**Generic model implication:** the generic model must distinguish Publisher Source Book from School Operational Book Product; it must NOT model the two MAS products as one operational book shared by two levels.

## Y. Final Status

# EDUNOVA CONFIGURATION-DRIVEN ACADEMIC MODEL GOVERNANCE ANALYSIS = COMPLETE

**PENDING GOVERNANCE RATIFICATION** — ADR-044 is PROPOSED, not ratified. No implementation is authorized. Wait for explicit ARB/Board authorization before any backend gap implementation begins.
