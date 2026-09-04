# ADR-044 — Configuration-Driven Academic Model (Curriculum · Level · Scope · Book · Assessment Plan)

| | |
|---|---|
| **Status** | **PROPOSED → RATIFIED — 2026-08-15** (created PROPOSED after the governance analysis; final pre-ratification review returned READY FOR RATIFICATION — `verification/EDUNOVA_ADR_044_FINAL_PRE_RATIFICATION_REVIEW.md`; ratification authorized by the user/Board and recorded in `verification/EDUNOVA_ADR_044_RATIFICATION_REPORT.md`; **architecture direction ratified — implementation NOT authorized by this ADR**) |
| **Date** | 2026-08-15 |
| **Governing** | BCMP Constitution v1.0 (FROZEN) — §12 chain (Decision Matrix → ADR → ARB → authorized implementation); ADR-031 (Program Domain Modernization — vocabulary freeze); ADR-034 (Assessment Domain Modernization — vocabulary freeze); ADR-021 (Core Domain Freeze); ADR-027 (tenancy = school 1:1); `governance/EDUNOVA_CONFIGURABLE_CURRICULUM_ASSESSMENT_MODEL.md` (documentation base) |
| **Sequence** | ADR-043 → **ADR-044 (PROPOSED)** |
| **Precedes** | ARB/Board review and ratification (separate governance act); then authorized implementation |
| **Type** | Governance/architecture decision — proposed reconciliation of the configuration-driven academic model with the ADR-031/034 freezes |

**Mode: GOVERNANCE ONLY.** This document contains no code, no schema changes, no migrations, no tests, no API changes, no permission changes, no frontend files, no commits. It proposes a decision for the governance chain. **Nothing in this ADR authorizes implementation. Ratification is PENDING.**

---

## 1. Status

**RATIFIED — 2026-08-15.** Created PROPOSED per the governance sequence; final pre-ratification review returned READY FOR RATIFICATION (no blocking issues; two documentary corrections applied); ratified by the authorized governance act. **Ratification covers the architectural/product direction ONLY — implementation is NOT authorized by this ADR and requires separate authorization.**

## 2. Context

The product direction is: **EduNova is a configurable school management platform — NOT an MAS-specific curriculum system.** MAS Académie is one possible school configuration. Four governance documents (Master Matrix, Master Scenarios, UX Blueprint, Configurable Curriculum & Assessment Model) document the generic conceptual model:

```
School/Tenant → Program → [Curriculum] → Level → [Unit/Scope] → [Book/Book Package] → [Assessment Plan]
```

Verified facts (prior audits):
- **A.** Level `code`/`name`/`display_order` are already school-configurable per tenant (LevelBase; `uq_level_code_per_program`).
- **B.** No Curriculum concept exists anywhere in the repository.
- **C.** `BookPackage`/`AssessmentPlan`/`BookPrice`/`AssignBookPackageToLevel`/`AssignAssessmentPlanToLevel` vocabulary was **frozen by ADR-031** ("may never reappear in any layer, docs, or future ADR without a new ADR").
- **D.** Assessment types/skills/plans/`unit_number` were **rejected by ADR-034** (R-3; same future-ADR clause).
- **E.** The MAS book-product case cannot be represented today: one **publisher source book** is transformed by MAS production into **two distinct school-specific operational book products** (MAS Book A1 — Level 1 → Units 1–7; MAS Book A1 — Level 2 → Units 8–15), each product belonging to ONE MAS Level with its own scope and its own independent sale. These are two operational books — NOT one book shared by two levels.
- **F.** The MAS methodology is USER-PROVIDED → PROPOSED/PENDING RATIFICATION.
- **G.** Mathematics/Cooking/Pastry remain OPEN.

## 3. Decision (PROPOSED)

1. **Ratify the configuration-driven principle:** EduNova's academic structure is configuration-driven at the tenant/school level, while domain invariants and governance-controlled policies remain non-configurable unless explicitly authorized.
2. **Introduce a first-class conceptual Curriculum** (ownership/cardinality per §9 — most questions remain OPEN).
3. **Reopen the ADR-031 `BookPackage`/`BookPrice` vocabulary via THIS new ADR** (as the freezes explicitly permit: "without a new ADR") — Book/Book Package as configuration; **Group remains the owner of operational pricing; Finance consumes — no new pricing owner** (BR-FIN-035 preserved).
4. **Partially supersede ADR-034:** keep the ratified Assessment/AssessmentResult/AssessmentNote catalog and its lifecycle; reopen the *configuration surface* for Assessment Plans (types/skills/scope/sequence as configurable plan items) — explicitly NOT the rejected island machinery (no 6-type lifecycle, no recommendation/skill_results semantics).
5. **MAS 1–12, Family & Friends, Beehive, Édito = MAS-specific configuration profiles** (preserved verbatim), ratified only as school profiles — never universal EduNova behavior.
6. **Non-language programs stay OPEN** (no structure decided).

## 4. What Remains Frozen (NOT reopened)

- ADR-031: `program`/`level` production vocabulary, `display_order`, boolean `is_active`, per-school uniqueness, delete-guard; the four island tables (`program_aggregates`/`program_levels`/`book_packages`/`assessment_plans`) are NOT resurrected as-is — new tables/surfaces require new ratified schema decisions.
- ADR-034: the single-catalog lifecycle (SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED), Assessment/AssessmentResult/AssessmentNote shapes, `teacher_comments` no-lifecycle semantics, the 28 dead events stay retired; `skill_results` NOT created by this ADR.
- Attendance actor decision (Reception/Admission records) — untouched.
- Teaching v2 / TEACH-002 / ADR-042/043 — untouched.
- Tenant isolation, JWT, RBAC semantics — untouched; any future configuration is tenant-scoped.

## 5. Decision Drivers

1. Configurable platform principle (product direction; documented, not yet ratified).
2. Level naming is already tenant-configurable — the lowest-cost confirmation of the configurable principle.
3. ADR-031/034 freezes are explicitly openable "with a new ADR" — this is that mechanism.
4. MAS requirement (one publisher source book → two distinct MAS book products, each assigned to one MAS Level and one content scope — e.g., Book 1 → MAS Book Level 1 (Units 1–7) and MAS Book Level 2 (Units 8–15); per-curriculum assessment sets) is not representable under the freeze — a genuine conflict, not a cosmetic one.
5. Group-owns-pricing (BR-FIN-035) must be preserved; the Book/Book-Package model must not create a second pricing owner.

## 6. ADR-031 Reconciliation (analysis)

| Aspect | Finding |
|---|---|
| What was frozen | `book_package`, `assessment_plan`, `BookPrice`, `AssignBookPackageToLevel`, `AssignAssessmentPlanToLevel`, island tables, fabricated lifecycle commands, `PromotionPolicy`/`PlacementPolicy` skeletons |
| Why | Island built on a fictional schema (4 tables absent from live PG); zero production artifact; vocabulary freeze to prevent divergence |
| Conflict | Configurable-platform direction requires Book/Book Package/Assessment Plan as configuration concepts; the MAS derivation of two distinct operational book products from one publisher source book (each product → one Level, one scope) is unrepresentable |
| Still valid | `program`/`level` production vocabulary, `display_order`, boolean `is_active`, per-school uniqueness, delete-guard, two-aggregate shape |
| To reopen | Only the `book_package`/`assessment_plan`/`BookPrice` configuration vocabulary — via this new ADR, with new ratified schema decisions required separately |
| Proposed action | Ratify the reopen; keep the frozen production vocabulary for programs/levels |

**Clarifying note — 2026-08-24 (act GOV-03; authority ADR-033 §20, Amendment A2).** This ADR's re-affirmation of the ADR-031 §9 freeze is narrowed by **exactly one column and nothing more**: `programs.requires_placement_test` (`BOOLEAN NOT NULL DEFAULT false`, additive, on `programs`). `PlacementPolicy` in the row above **remains forbidden** — a flag declares *whether* placement is required, a policy would decide *how*, and ADR-033 §20.2 rules the *how* Admission-owned. The configuration surface this ADR introduces acquires **no** placement dimension: `curricula`, `scopes` and `levels` gain nothing, and the §7 reopening of the Assessment *configuration* surface is neither relied on nor extended by that ruling (the six assessment types, `PLACEMENT` among them, and `assessment_type` stay forbidden — ADR-034 §13 as clarified on the same date).

## 7. ADR-034 Reconciliation (analysis)

| Aspect | Finding |
|---|---|
| What was frozen/rejected | 6 assessment types (PLACEMENT/UNIT_TEST/PROGRESS_TEST/MID_PROGRAM_REVIEW/FINAL_ASSESSMENT/CERTIFICATE_EVALUATION), 5 policies, skill machinery, `unit_number`, `student_ids` roster column, `skill_results` table |
| Why | Fabricated island machinery with no production counterpart; invented lifecycle; vocabulary freeze (ADR-031 precedent) |
| Conflict | Configurable assessment structures (per-curriculum plans/types/skills/scope) are the product direction |
| Still valid | Single-catalog lifecycle (SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED), Assessment/Result/Note shapes, dead-event retirement, no lifecycle semantics on `teacher_comments` |
| To reopen | ONLY the configuration surface: Assessment Plan → items (type/skill/scope/sequence + governed attributes) as school-configured data — NOT the rejected 6-type lifecycle or recommendation machinery |
| Proposed action | Ratify a *partial* supersession: configuration surface opens; ratified lifecycle/catalog semantics remain |

## 8. Decision Matrix (proposed)

| Concept | Current State | Conflict | Proposed Decision | Governance Status |
|---|---|---|---|---|
| Curriculum | Absent (no concept) | Product direction requires it | First-class conceptual Curriculum | PROPOSED / GOVERNANCE_REQUIRED (cardinality OPEN) |
| Level | Configurable code/name/order ✅ | none | Confirmed sufficient (A1…C1, MAS 1–12 expressible) | RATIFIED ALREADY (existing capability) |
| Scope / Units | No unit entity; `unit_number` free-text | MAS book products with distinct content scopes (Units 1–7 / Units 8–15 per level) | Scope/Unit config surface | PROPOSED / OPEN |
| Book | None | Publisher source book → two distinct MAS book products (one per Level/scope) | **Publisher Source Book** and **School Operational Book Product** as first-class configuration concepts | PROPOSED / GOVERNANCE_REQUIRED |
| Book Package | Frozen (ADR-031) | MAS books per level pair | Reopen as configuration | PROPOSED (reopen via this ADR) |
| Book Price | Frozen (ADR-031) | Pricing needs a surface | Configuration; **Group owns operational pricing; Finance consumes (BR-FIN-035)** | PROPOSED |
| Assessment Type | Rejected (ADR-034) | Configurable plans | Configurable types (no 6-type lifecycle) | PROPOSED / GOVERNANCE_REQUIRED |
| Skill | Rejected (ADR-034) | Skills tests (MAS) | Configurable skill dimensions | PROPOSED / OPEN |
| Assessment Plan | Frozen (ADR-031); single catalog (ADR-034) | Per-curriculum plans | Reopen as configuration surface | PROPOSED (partial supersession) |
| MAS 1–12 | PROPOSED/PENDING (user-provided) | — | Ratify as MAS school profile only | PENDING RATIFICATION |
| CEFR | Examples in blueprint context only | Mapping need | CEFR mapping helper | OPEN |
| Program | Ratified (ADR-031/BD-001) | none | Unchanged | RATIFIED (unchanged) |
| Group Pricing | Design: Group owns (BR-FIN-035); no price field | pricing surface | Preserve ownership; add surface under new ratified schema | PROPOSED (ownership RATIFIED-design) |

## 8bis. MAS Book Product Semantics — Correction (before ratification)

The earlier shorthand "one publisher book → two MAS levels" is withdrawn as an operational meaning. The corrected MAS operational model:

```
ONE ORIGINAL PUBLISHER SOURCE BOOK
        ↓  MAS-specific book production
TWO DISTINCT MAS BOOK PRODUCTS
        ↓  each product belongs to ONE MAS Level
        ↓  each product has its own scope
        ↓  each product can be sold separately
```

- **Publisher Source Book** — the original publisher material (e.g., Family & Friends Book 1).
- **MAS Book Product** — the school-specific operational product (e.g., MAS A1 Level 1; MAS A1 Level 2) — separately produced, identified, assigned, sold, and recorded in student purchase history.
- **Book Scope** — the units/content in the product (MAS A1 Level 1 → Units 1–7; MAS A1 Level 2 → Units 8–15).
- **Level Assignment** — each MAS Book Product belongs to ONE MAS Level.
- **Book Sale** — the sale of the actual operational product (Level 2 requires a NEW product and a NEW sale; the Level 1 purchase remains distinct in history).

The generic model must therefore distinguish **Publisher Source Book** from **School Operational Book Product**; it must NOT model the two MAS products as one operational book shared by two levels. (Whether the current backend can represent this is a separate question — it cannot today; the freeze analysis in §6 stands.)

### MAS Book Product Matrix (proposal)

| Publisher Source | MAS Book Product | MAS Level | Scope | Operationally separate? |
|---|---|---|---|---|
| Book 1 | MAS Book Level 1 | L1 | Units 1–7 | YES |
| Book 1 | MAS Book Level 2 | L2 | Units 8–15 | YES |
| Book 2 | MAS Book Level 3 | L3 | Units 1–7 | YES |
| Book 2 | MAS Book Level 4 | L4 | Units 8–15 | YES |
| Book 3 | MAS Book Level 5 | L5 | Units 1–7 | YES |
| Book 3 | MAS Book Level 6 | L6 | Units 8–15 | YES |
| Book 4 | MAS Book Level 7 | L7 | Units 1–7 | YES |
| Book 4 | MAS Book Level 8 | L8 | Units 8–15 | YES |
| Book 5 | MAS Book Level 9 | L9 | Units 1–7 | YES |
| Book 5 | MAS Book Level 10 | L10 | Units 8–15 | YES |
| Book 6 | MAS Book Level 11 | L11 | Units 1–7 | YES |
| Book 6 | MAS Book Level 12 | L12 | Units 8–15 | YES |

### Level Transition Scenario (conceptual)

Student at MAS Level 1 → receives/purchases MAS Book Level 1 (Units 1–7) → progresses to MAS Level 2 → requires MAS Book Level 2 (Units 8–15) → new book sale. The historical Level 1 purchase remains unchanged. (Conceptual; the current application does not implement book sales — do not claim implementation.)

## 9. Open Governance Questions (NOT answered; classified)

Program→Curriculum cardinality · Curriculum→Level cardinality · Level→Scope cardinality · Level→Book cardinality · Book→Level cardinality · Book Package semantics · Book-pricing ownership details · Assessment-Type customization · Skill customization · Assessment-Plan versioning · effective dating · historical assessment preservation · CEFR mapping · custom levels (supported) · non-language programs · curriculum permissions (who may configure) · configuration ownership — all **OPEN/PROPOSED/GOVERNANCE_REQUIRED** as classified in the governance report.

## 10. Consequences

- **RATIFIED (architecture direction)** — the Master Matrix / Master Scenarios / UX Blueprint / Configurable Curriculum & Assessment Model documents are updated to reflect the ratified direction (governance synchronization act).
- **Implementation remains unauthorized**: no schema, no migration, no endpoint, no permission, no configuration table, no book-sale/curriculum/assessment-configuration capability is authorized by this ADR.
- No implementation, no schema, no migration, no endpoint, no permission, no configuration table is authorized by this ADR.
- Any subsequent implementation requires: (1) ARB/Board ratification of this ADR; (2) separate ratified schema/API decisions for each reopened concept; (3) the MAS profile ratification.

**RATIFIED — 2026-08-15 (architecture direction only).** Nothing in this document authorizes implementation; implementation requires a separate authorization act.

## 11. Phase 0 Governance Decisions Q1–Q17 (DECIDED 2026-08-15)

**Supersedes §9 as the governance record: the 17 open questions are now RESOLVED by explicit business/governance decisions recorded in `verification/EDUNOVA_ADR_044_PHASE0_GOVERNANCE_DECISIONS_RATIFICATION_REPORT.md` and the Phase 0 Decision Register (Part B).** §9 remains the historical open-state record (append-only preservation).

1. **Q1 — Program → Curriculum:** Program → 0..N Curricula (zero or many; never exactly-one assumed).
2. **Q2 — Curriculum → Level:** Curriculum → 0..N Levels; each Level belongs to exactly ONE Curriculum (Level is Curriculum-scoped; tenant-configurable code/name/display_order preserved).
3. **Q3 — Level → Scope/Unit:** Level → 0..N Scopes/Units; each Scope/Unit belongs to exactly ONE Level; optional; distinct from the existing lesson/unit_number label.
4. **Q4 — Level → Book Product:** Level → 0..N Book Products (zero or many; programs without books supported).
5. **Q5 — Book Product → Level:** Each Book Product belongs to exactly ONE Level; Book Product is an operational school product (Publisher Source Book ≠ School Operational Book Product preserved).
6. **Q6 — Level ↔ Book Package:** Level → 0..N Book Packages; each Book Package belongs to exactly ONE Level; a package is a commercial grouping of Book Products and does NOT replace them (F&F L1: Class Book + Workbook + Grammar Book; MAS: Package L1 vs Package L2 = separate operational products).
7. **Q7 — Book Pricing:** Book Products AND Book Packages may have operational pricing; **Group owns operational pricing; Finance consumes pricing** (BR-FIN-035 preserved; no new pricing owner; package price may differ from the sum of its products).
8. **Q8 — Assessment Type:** School/Tenant owns the Assessment Type Catalog; Curriculum/Assessment Plan selects types; NOT universal enums (MAS examples Unit/Progress/Skills/Mid-Year/Final illustrative only); ratified lifecycle preserved.
9. **Q9 — Skill:** School/Tenant owns the Skill Catalog; Curriculum/Assessment Plan selects skills; NOT universal enums; skills optional per curriculum/assessment.
10. **Q10 — Assessment Plan Versioning:** editable before use/history; once used, the historical version is preserved; substantive change after use → new version; old assessments remain on the old version.
11. **Q11 — Effective Dating:** user explicitly determines Effective From of a new plan version; future versions may be prepared in advance; a new version does NOT auto-replace the active one.
12. **Q12 — Historical Preservation:** every historical record must preserve the configuration context valid at event time (PAST EVENTS RETAIN THE CONFIGURATION CONTEXT THAT GAVE THEM MEANING); Level-2 book purchase never overwrites Level-1 purchase history; assessment history retains the governing plan version.
13. **Q13 — CEFR:** optional metadata/mapping per Level; NOT mandatory; does NOT define level count or replace school structure (MAS L1→A1, L2→A1, L3→A2, L4→A2 …; non-language programs → none); no universal CEFR model in this Act.
14. **Q14 — Custom Levels:** RATIFIED-EXISTING (no new decision): Level code/name/display_order already tenant-configurable (A1–C1 / Beginner-Advanced / MAS 1–12 expressible).
15. **Q15 — Support School / Non-Language Academic Structure:** Support School/Support Center (دروس الدعم) DEFAULT profile = GRADE/SCHOOL-YEAR-based (Educational System → Stage → School Year/Grade → Track/Stream optional → Subject → Curriculum/Scope; Algerian examples Primary 1–5 / Middle 1–4 / Secondary 1–3 with optional streams, e.g., 2nd Secondary → Sciences/Literature); the Algerian structure is a school/profile configuration — NEVER a universal enum; EduNova must support BOTH level-based and grade/year-based structures; detailed business models (Mathematics/Physics/Natural Sciences/Arabic/French/English/Cooking/Pastry) remain separately configurable/open.
16. **Q16 — Workforce / User Accounts / Configuration Access:** Employee/Worker and User Account are conceptually separate; a worker may exist without a User Account (Cleaner → no login/no permissions); optional User Account → optional Role → permissions only when an account exists; no fixed user-count limit; configuration administration = School Admin + Custom Roles/Permissions (e.g., Academic Coordinator, Financial Administrator, Receptionists per granted permissions); RBAC governs accounts; Employee/Worker CRUD, HR and Payroll remain NOT authorized.
17. **Q17 — Configuration Ownership:** School Owner = ultimate business owner/final authority for school Configuration; may delegate administration of specific configuration surfaces to School Admin / Custom Roles / coordinators; RBAC determines what each delegated user may modify; ownership does NOT override domain-specific ownership rules (Group owns operational pricing; Finance consumes; domain invariants/policies/workflows/RBAC remain authoritative); no School Owner model or ownership API in this Act.

**PHASE 0 COMPLETE — 2026-08-15 (governance decisions; architecture/business governance RATIFIED/DECIDED).** Decisions are direction only: **IMPLEMENTATION NOT AUTHORIZED**; Phase 1 (Academic Configuration foundation) and every other capability require a separate explicit implementation authorization Act.

## 12. Phase 1 Implementation Record — Q1–Q3 IMPLEMENTED (2026-08-16)

**Implementation authorization Act: ADR-044 PHASE 1 — ACADEMIC CONFIGURATION FOUNDATION (Q1–Q3 only).** Completion report: `verification/EDUNOVA_ADR_044_PHASE1_ACADEMIC_CONFIGURATION_FOUNDATION_REPORT.md`.

- **Q1 IMPLEMENTED — Program → 0..N Curriculum.** New `Curriculum` aggregate/table/API (`GET/POST/PUT/DELETE /curricula`, `?program_id=` filter), tenant-scoped, code unique per program (`uq_curriculum_code_per_program`), delete guard (curricula with levels → 409), permission codes `curriculum.view/create/update/delete` (canonical matrix 56 → 64).
- **Q2 IMPLEMENTED — Curriculum → 0..N Level; Level belongs to exactly ONE Curriculum.** `levels.program_id` removed; `levels.curriculum_id` NOT NULL with `uq_level_code_per_curriculum`; Level aggregate/events/DTOs carry `curriculum_id` (supersedes the ADR-031 §6 program_id event payload — historical ADR-031 text byte-preserved). Migration `e7a4b2c1d5f6` preserves existing data deterministically: each existing Program receives one DEFAULT curriculum (`code='DEFAULT'`) and every existing Level is attached to it (no orphans, no cross-tenant links, no level ids changed) — operators can rename/split curricula afterwards through the new surface. Downstream pairing validators (Admission/Assessment/Group) now resolve Level → Curriculum → Program; Program delete guard fires on curricula.
- **Q3 IMPLEMENTED — Level → 0..N Scope/Unit; Scope belongs to exactly ONE Level.** New `Scope` aggregate/table/API (`GET/POST/PUT/DELETE /scopes`, `?level_id=` filter), tenant-scoped, code unique per level (`uq_scope_code_per_level`), school-specific labels via configured code/name (Unit/Chapter/Scope), permission codes `scopes.view/create/update/delete`. The lesson-level `unit_number` label is unchanged — the Scope domain is a separate concept.
- **Frontend:** Programs → Curricula → Levels → Scopes drill-down screens + create/edit forms; selector cascades in Group/Lesson/Assessment/Enrollment/Admission forms reconciled to the Program → Curriculum → Level chain.
- **Preserved:** Level code/name/display_order/is_active configurability, tenant isolation, RBAC model (no new roles), Assessment lifecycle, Finance/pricing ownership (Group owns), ADR-031/034 historical texts, v2.0.0.
- **NOT implemented (Q4–Q17):** Books (products/packages/sales/pricing/history), Assessment Configuration (types/skills/plans/versioning/effective dating), Employee/Payroll, Support-School Grade profile, CEFR, MAS-specific behavior.
- Test baseline: backend 2,563 → **2,633 passed**; frontend 97 → **105 passed**; typecheck/build/lint clean; live PG migration + API smoke validated (throwaway DB, dropped).

**Q4–Q17 remain RATIFIED / DECIDED — implementation NOT authorized in this Act.**


