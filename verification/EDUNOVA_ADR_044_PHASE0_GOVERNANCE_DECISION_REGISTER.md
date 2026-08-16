# EDUNOVA ADR-044 PHASE 0 — GOVERNANCE PREREQUISITES & DECISION REGISTER

**Act:** Governance analysis + decision preparation only (no implementation)
**Date:** 2026-08-15
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · scale 10.79.0
**Status:** ARCHITECTURE RATIFIED (ADR-044) · OPEN QUESTIONS NOT RESOLVED · IMPLEMENTATION NOT AUTHORIZED · PHASE 1 MUST NOT START until foundational decisions are ratified

---

## A. Executive Summary
ADR-044 ratified the configuration-driven academic direction. The post-ratification gap analysis identified Phase 0 (governance prerequisites) as the binding dependency for any implementation. This register reviews the **exact 17 open governance questions** from ADR-044 §9, classifies them, maps their dependencies and backend impacts, and prepares decision options for the product owner/Board. **No question is answered by this act; no recommendation is made where the Source of Truth does not support one.**

## B. ADR-044 Ratified Context
Ratified (architecture direction only): configurable academic structure at tenant level via explicitly authorized surfaces; domain invariants/policies/workflows/RBAC remain authoritative; MAS profiles ratified school-specific; Group owns operational pricing (Finance consumes); assessment lifecycle preserved; implementation NOT authorized.

## C. Source-of-Truth Documents
ADR-044 (ratified; §9 = the 17 questions) · Ratification report · Post-ratification gap analysis · Master Matrix · Master Scenarios · UX Blueprint · Configurable Curriculum & Assessment Model doc (Y = question-form list, same 17) · ADR-031/034/043 · blueprint BD registry + PROGRAM_DOMAIN_SPEC · current erp source (Program/Level/Assessment verified).

## D. Exact 17 Open Questions (ADR-044 §9 — canonical wording preserved)
Q1 Program→Curriculum cardinality · Q2 Curriculum→Level cardinality · Q3 Level→Scope cardinality · Q4 Level→Book cardinality · Q5 Book→Level cardinality · Q6 Book Package semantics · Q7 Book-pricing ownership details · Q8 Assessment-Type customization · Q9 Skill customization · Q10 Assessment-Plan versioning · Q11 effective dating · Q12 historical assessment preservation · Q13 CEFR mapping · Q14 custom levels (supported) · Q15 non-language programs · Q16 curriculum permissions (who may configure) · Q17 configuration ownership.

*Count verification: ADR-044 §9 = 17; the Configurable Curriculum doc §Y = 17 (question-form equivalents). No discrepancy in count or grouping.*

## E. Question Classification
Q1–Q2 FOUNDATIONAL · Q3 FOUNDATIONAL · Q4–Q5 FOUNDATIONAL · Q6 CONFIGURATION · Q7 FINANCE · Q8–Q9 ASSESSMENT · Q10 HISTORICAL · Q11 HISTORICAL · Q12 HISTORICAL · Q13 OPEN DOMAIN · Q14 CONFIGURATION (already supported) · Q15 OPEN DOMAIN · Q16 RBAC · Q17 RBAC.

## F. Foundational Relationship Analysis (edges)
- Program→Level: **RATIFIED + IMPLEMENTED** (FK; ADR-031/BD-001).
- Program→Curriculum: **OPEN** (Q1).
- Curriculum→Level: **OPEN** (Q2).
- Level→Scope: **OPEN** (Q3).
- Level→Book Product: **OPEN** (Q4/Q5).
- Publisher Source Book→School Book Product: **RATIFIED** (distinction; ADR-044 §8bis) — generic cardinality OPEN (Q4/Q5/Q6).
- Book Product→Assessment Plan: **OPEN** (Q8/Q9/P).
- Assessment Plan→Assessment: **PROPOSED** (configuration surface direction ratified; surface OPEN).

## G. Program ↔ Curriculum (Q1)
- SOURCE: no Curriculum concept exists; no cardinality defined anywhere.
- ADR-044: first-class Curriculum direction ratified; cardinality not decided.
- DECISION REQUIRED: one Program ↔ many Curricula? one Curriculum ↔ many Programs? optional? tenant-specific? can a Program exist without Curriculum?
- DEPENDENCIES: none (foundational). PRIORITY: P0 (blocks Curriculum domain architecture). CLASSIFICATION: FOUNDATIONAL.
- OPTIONS: A) Program 1→N Curricula, Curriculum optional (MAS: one curriculum per program; School B: per-program curricula) · B) Curriculum shared across Programs (1 Curriculum → N Programs) · C) 1:1 Program↔Curriculum. RECOMMENDATION: NO RECOMMENDATION — BUSINESS DECISION REQUIRED (source does not support one).

## H. Curriculum ↔ Level (Q2)
- SOURCE: Level currently owned by Program (ratified). No Curriculum→Level edge exists.
- ADR-044: direction only.
- DECISION REQUIRED: can a Curriculum span multiple Levels (MAS: yes — Starter..12)? can a Level belong to multiple Curricula? does Level stay Program-owned, Curriculum-owned, or both?
- DEPENDENCIES: Q1. PRIORITY: P0. CLASSIFICATION: FOUNDATIONAL.
- OPTIONS: A) Curriculum → N Levels (Level owned by Program; Curriculum references Levels) · B) Curriculum owns Levels (reparent) · C) shared Level membership. RECOMMENDATION: NO RECOMMENDATION.

## I. Level ↔ Scope (Q3)
- SOURCE: no Scope entity; `unit_number` = lesson label only. MAS/Beehive scope examples documented (Units 1–7/8–15; 1–5/6–10) as configuration examples.
- DECISION REQUIRED: should Scope be a first-class configurable concept attached to Level (per-tenant), or a free-text/segment label? one scope per Level or many?
- DEPENDENCIES: Q2. PRIORITY: P0 (Scope domain design). CLASSIFICATION: FOUNDATIONAL.
- OPTIONS: A) Scope = configured segment list per Level (units as ordered items) · B) Scope = free-form label · C) no Scope concept (scope implied by Book Product). RECOMMENDATION: NO RECOMMENDATION.

## J. Level ↔ Book Product (Q4/Q5)
- SOURCE: MAS ratified profile: one operational product per Level (L1→Book L1; L2→Book L2 — distinct). Generic cardinality undecided.
- DECISION REQUIRED: mandatory vs optional book per Level? one vs multiple products per Level? primary vs supplementary? replacement products? historical assignment?
- DEPENDENCIES: Q3 (scope), Q6 (package). PRIORITY: P0/P1. CLASSIFICATION: FOUNDATIONAL.
- OPTIONS: A) 1 Level → 0..N Book Products (optional, multiple allowed) · B) 1 Level → exactly 1 Product (MAS-like) · C) hybrid (primary + supplementary). RECOMMENDATION: MAS profile supports A-with-minimum-1 for its levels; generic source insufficient — NO RECOMMENDATION.

## K. Publisher Source Book ↔ Book Product (ratified distinction; generic edges OPEN)
- RATIFIED: Source Book ≠ School Operational Book Product (ADR-044 §8bis). MAS: 1 source → 2 products.
- OPEN: can one source book yield N products generically (N≥2)? can a product reference multiple sources? is the source relationship mandatory?
- DEPENDENCIES: Q4/Q5. PRIORITY: P1. CLASSIFICATION: FOUNDATIONAL (edge) — direction ratified.

## L. Book Product ↔ Book Package (Q6)
- SOURCE: Book Package vocabulary frozen (ADR-031); ADR-044 ratified reopen as configuration. No package semantics defined.
- DECISION REQUIRED: package = collection of products? per-level? mandatory? independent pricing? sold as one unit?
- DEPENDENCIES: Q4/Q5. PRIORITY: P1. CLASSIFICATION: CONFIGURATION.
- OPTIONS: A) Package = named set of products (per Level) · B) Package = commercial unit with own price · C) no package concept (products only). RECOMMENDATION: NO RECOMMENDATION.

## M. Book Pricing (Q7)
- RATIFIED (unchanged): Group owns operational pricing; Finance consumes (BR-FIN-035). No new Book pricing owner.
- OPEN: do Book Products have prices? do packages? level-specific? group-specific? price snapshots? do book sales use Finance contracts/invoices?
- DEPENDENCIES: Q6, group-price capability (BACKEND_MISSING). PRIORITY: P1. CLASSIFICATION: FINANCE.
- OPTIONS: A) Book pricing = product-level configuration consumed by Finance · B) Book pricing = group-level (like tuition) · C) deferred (snapshot-first). RECOMMENDATION: ownership principle RATIFIED; the surface options require a business decision — NO RECOMMENDATION.

## N. Assessment Type (Q8)
- SOURCE: `assessment_type` rejected (ADR-034). MAS examples (Unit/Progress/Skills/Mid-Year/Final) = school-specific configuration, not universal enums.
- DECISION REQUIRED: configurable types? school-defined? per plan? can types carry semantics (weight/passing criteria)?
- DEPENDENCIES: P (Assessment Plan surface). PRIORITY: P1. CLASSIFICATION: ASSESSMENT.
- OPTIONS: A) Type = configurable label on plan items (no lifecycle semantics) · B) Type = first-class configured entity with governed attributes · C) deferred. RECOMMENDATION: NO RECOMMENDATION (ADR-034 freeze discipline requires explicit ratification).

## O. Skill (Q9)
- SOURCE: skill machinery + `skill_results` rejected (ADR-034). Examples are illustrative only.
- DECISION REQUIRED: configurable skills? school-specific? multiple skills per assessment? skills across plans? required?
- DEPENDENCIES: P. PRIORITY: P1. CLASSIFICATION: ASSESSMENT.
- OPTIONS: A) Skill = configurable label on plan items · B) Skill = configured dimension with results · C) deferred. RECOMMENDATION: NO RECOMMENDATION.

## P. Assessment Plan (Q8/Q9/P base)
- RATIFIED direction: Assessment Plan → items (Type/Skill/Scope/Sequence). Lifecycle preserved (SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED).
- OPEN: plan ownership (Program? Curriculum? Level?), plan-version linkage, per-Program/Level differentiation (curriculum-doc Y9/Y10).
- DEPENDENCIES: Q1/Q2 (plan scope), Q3 (scope items). PRIORITY: P0/P1. CLASSIFICATION: ASSESSMENT.
- RECOMMENDATION: lifecycle semantics RATIFIED-unchanged; plan structure requires a business decision — NO RECOMMENDATION.

## Q. Assessment Plan Versioning (Q10)
- SOURCE: no plans exist; no versioning for configuration. Version tokens exist on aggregates (concurrency, not config versioning).
- DECISION REQUIRED: when a school changes a plan, do historical results preserve the plan version used?
- DEPENDENCIES: Q11/Q12, P. PRIORITY: P1. CLASSIFICATION: HISTORICAL.
- OPTIONS: A) snapshot plan into results · B) reference plan version · C) no preservation (results carry raw values). RECOMMENDATION: NO RECOMMENDATION (presented for business consequence only).

## R. Historical Configuration (Q12 + book-history principle)
- RATIFIED (MAS business principle): Level-2 Book Purchase must not overwrite Level-1 Purchase History.
- OPEN (general): historical preservation for Curriculum/Level/Scope/Book Product/Assessment Plan/Type/Skill changes.
- DEPENDENCIES: Q10/Q11. PRIORITY: P1. CLASSIFICATION: HISTORICAL.

## S. Effective Dating (Q11)
- SOURCE: no `effective_from`/`effective_to` concept defined; finance PriceSnapshot deferred (BD-026). Blueprint architecture reviews: no policy requires effective dating (admission/assessment certified; finance snapshot deferred).
- STATUS: **OPEN** (not defined). No dates/versioning invented.

## T. Configuration Ownership (Q17)
- SOURCE: RBAC runtime custom roles exist (mechanism IMPLEMENTED); no configuration surface exists; ownership of configuration administration undecided.
- DECISION REQUIRED: which role/persona configures Curriculum/Scope/Books/Plans/Types/Skills.
- PRIORITY: P2. CLASSIFICATION: RBAC. RECOMMENDATION: NO RECOMMENDATION (depends on surfaces existing).

## U. Configuration Permissions (Q16)
- SOURCE: no `curriculum.*`/`book.*`/`assessment-plan.*` permission family exists (not invented). Runtime roles can host future families.
- DECISION REQUIRED: Super-Admin-only vs School-Admin vs delegated custom role vs combination.
- PRIORITY: P2. CLASSIFICATION: RBAC. RECOMMENDATION: NO RECOMMENDATION.

## V. CEFR (Q13)
- SOURCE: CEFR appears in blueprint placement context only (A1/A2/B1/B2/C1 examples); no mapping ratified; **Level naming is already tenant-configurable** (custom levels supported — Q14 CONFIGURABLE/RATIFIED-EXISTING).
- STATUS: **OPEN** — no CEFR fields, no A1=MAS-1 assumption, no mandatory CEFR. MAS-specific CEFR mapping (Édito profile) remains school-specific.

## W. Non-Language Programs (Q15)
- STATUS: **OPEN** — Mathematics/Cooking/Pastry structure undecided; the generic architecture (configurable Level naming + future Curriculum/Scope) must remain capable of hosting them without language assumptions. No model invented.

## X. Configuration vs Policy
Every open question classified per §E and §29: cardinalities/preservation are CONFIGURATION or FOUNDATIONAL decisions (governance-ratified before configurability); pricing ownership is a DOMAIN INVARIANT (BR-FIN-035 — not configurable); lifecycle semantics are DOMAIN INVARIANT (ADR-034 — not configurable); permissions are RBAC; CEFR/non-language are OPEN DOMAIN. **Policy is not made configurable by ADR-044.**

## Y. Decision Dependency Graph (QUESTION DEPENDENCY — not implementation order)
```
Q1 (Program↔Curriculum)
 └─► Q2 (Curriculum↔Level)
      └─► Q3 (Level↔Scope)
           ├─► Q4/Q5 (Level↔Book Product) ──► Q6 (Book Package) ──► Q7 (Book Pricing)
           └─► Q8/Q9 (Assessment Type/Skill) ──► P (Assessment Plan) ──► Q10 (Plan versioning)
                                                     └─► Q11/Q12 (effective dating / historical preservation)
Q13 (CEFR) — independent (OPEN)          Q14 (custom levels) — RATIFIED-EXISTING
Q15 (non-language) — independent (OPEN)  Q16/Q17 (permissions/ownership) — after surfaces
```

## Z. Priority Matrix
| ID | Question | Priority | Justification |
|---|---|---|---|
| Q1 | Program↔Curriculum | P0 | blocks Curriculum domain |
| Q2 | Curriculum↔Level | P0 | blocks Curriculum/Level design |
| Q3 | Level↔Scope | P0 | blocks Scope domain |
| Q4/Q5 | Level↔Book Product | P1 | blocks Book domain (MAS representable only after) |
| Q6 | Book Package | P1 | depends on Q4/Q5 |
| Q7 | Book Pricing | P1 | depends on Q6 + group-price gap |
| Q8 | Assessment Type | P1 | depends on Plan surface |
| Q9 | Skill | P1 | depends on Plan surface |
| Q10 | Plan versioning | P1 | depends on Plan |
| Q11 | Effective dating | P1 | depends on Q10/Q12 |
| Q12 | Historical preservation | P1 | depends on Q10/Q11 |
| Q13 | CEFR | P3 | independent; not required |
| Q14 | Custom levels | RATIFIED-EXISTING | no decision needed |
| Q15 | Non-language | P3 | independent; OPEN |
| Q16 | Config permissions | P2 | after surfaces |
| Q17 | Config ownership | P2 | after surfaces |

## AA. Decision Options
Options presented for Q1–Q3, Q4/Q5, Q6, Q7, Q8, Q9, Q10, Q11/Q12 (see per-question records above) with business/technical/historical consequences. **Recommendations: only where the Source of Truth grounds them** (e.g., Q14 = already supported; pricing ownership = RATIFIED; lifecycle = RATIFIED). All other options: **NO RECOMMENDATION — BUSINESS DECISION REQUIRED.**

## AB. MAS Validation
The generic model must eventually represent: F&F (Publisher Book 1 → MAS Book Product L1 Units 1–7; → MAS Book Product L2 Units 8–15; Books 1–6 → Levels 1–12) · Beehive (L1→Units 1–5; L2→Units 6–10) · Édito (L1–2→A1 … L9–10→C1; L11–12→C2/DELF-DALF). Decisions affected: Q2 (curriculum spans levels), Q3 (unit scopes), Q4/Q5 (one product per level), Q8/Q9 (per-curriculum test/skill sets), Q6 (package), Q7 (pricing). **MAS remains a validation scenario — not a universal rule.**

## AC. Alternative School Validation (School B)
A1/A2/B1/B2/C1 with per-level book(s)/no-book/assessment types/skills: Q1/Q2 must allow a non-MAS curriculum; Q4/Q5 must allow zero/multiple books per level; Q8/Q9 must allow school-specific types/skills. **The decisions must not hard-code MAS.**

## AD. Backend Gap Connections
Q1/Q2 → Curriculum domain design · Q3 → Scope domain · Q4/Q5/Q6 → Book Product/Package domain · Q7 → Finance consumption + group-price gap · Q8/Q9/P → Assessment configuration surface · Q10/Q11/Q12 → persistence/history architecture · Q16/Q17 → RBAC/permission family · Q13/Q15 → no backend impact until decided.

## AE. Decision Register
| ID | Question | Domain | Status | Priority | Dependencies | Decision Required | Backend Impact |
|---|---|---|---|---|---|---|---|
| Q1 | Program↔Curriculum cardinality | Academic | DECIDED | P0 | — | yes | Curriculum domain |
| Q2 | Curriculum↔Level cardinality | Academic | DECIDED | P0 | Q1 | yes | Curriculum/Level design |
| Q3 | Level↔Scope cardinality | Academic | DECIDED | P0 | Q2 | yes | Scope domain |
| Q4/Q5 | Level↔Book / Book↔Level | Books | DECIDED | P1 | Q3 | yes | Book Product domain |
| Q6 | Book Package semantics | Books | DECIDED | P1 | Q4/Q5 | yes | Package domain |
| Q7 | Book-pricing ownership details | Finance | DECIDED | P1 | Q6 | yes | Finance/price surface |
| Q8 | Assessment-Type customization | Assessment | DECIDED | P1 | P | yes | Config surface |
| Q9 | Skill customization | Assessment | DECIDED | P1 | P | yes | Config surface |
| Q10 | Assessment-Plan versioning | History | DECIDED | P1 | P | yes | Versioning |
| Q11 | Effective dating | History | DECIDED | P1 | Q10/Q12 | yes | Versioning |
| Q12 | Historical assessment preservation | History | DECIDED | P1 | Q10/Q11 | yes | History |
| Q13 | CEFR mapping | Domain | DECIDED | P3 | — | later | none yet |
| Q14 | Custom levels | Academic | RATIFIED-EXISTING | — | — | no | none |
| Q15 | Non-language programs | Domain | DECIDED | P3 | — | later | none yet |
| Q16 | Curriculum permissions | RBAC | DECIDED | P2 | surfaces | yes | Permission family |
| Q17 | Configuration ownership | RBAC | DECIDED | P2 | surfaces | yes | RBAC |

## AF. Already Decided (verified)
EduNova is configuration-driven (ADR-044 RATIFIED) · MAS is school-specific (ratified) · Level code/name/display_order configurable (RATIFIED-EXISTING, source-verified) · Group owns operational pricing / Finance consumes (BR-FIN-035) · Assessment lifecycle unchanged (ADR-034) · MAS L1/L2 books are distinct operational products (ratified) · L2 purchase never overwrites L1 history (ratified business requirement) · tenant isolation server-side (ADR-027) · no universal MAS enums (ratified).

## AG. Do Not Decide Yet (source insufficient)
CEFR (Q13) · non-language program semantics (Q15) · versioning/effective-dating strategy (Q10/Q11/Q12) · configuration permission family (Q16) · unresolved pricing surface details (Q7) · package commercial semantics (Q6) — all listed with their status; no assumptions made.

## AH. Implementation Gate

**Can Phase 1 (Academic Configuration foundation) begin now? — NO (implementation not authorized).**

The P0 foundational decisions (Q1–Q3) are now **DECIDED** (2026-08-15) — the governance prerequisite is satisfied. Phase 1 STILL must not begin: **implementation requires a separate explicit implementation authorization Act** (per-capability ratified schema/API decisions + Board authorization).

Exact questions that must be decided (ratified) first:
1. **Q1** — Program↔Curriculum cardinality (P0)
2. **Q2** — Curriculum↔Level cardinality (P0)
3. **Q3** — Level↔Scope cardinality (P0)
(Optionally Q4/Q5 before any Book-domain phase; Q8/Q9/P before any Assessment-configuration phase; Q10/Q11/Q12 before any history/versioning design.)

## AI. Final Status

# EDUNOVA ADR-044 PHASE 0 — GOVERNANCE PREREQUISITES & DECISION REGISTER = COMPLETE

**ARCHITECTURE: RATIFIED**
**BUSINESS GOVERNANCE: Q1–Q17 DECIDED (2026-08-15 — see Part B)**
**OPEN GOVERNANCE QUESTIONS: RESOLVED (direction)**
**IMPLEMENTATION: NOT AUTHORIZED — NOT IMPLEMENTED**
**PHASE 1: DO NOT START — requires a separate explicit implementation authorization Act.**

**STOP.** No models, APIs, migrations, frontend, or backend changes. Part A of this register records the Phase-0 analysis (historical OPEN statuses preserved above); Part B records the resolved decisions.

---

# PART B — Q1–Q17 RESOLUTION RECORD (DECIDED 2026-08-15; Q1–Q3 IMPLEMENTED 2026-08-16)

**Supersedes Part A statuses. DECIDED / RATIFIED DIRECTION ≠ IMPLEMENTED.** No capability below exists in the application; every one requires a separate explicit implementation authorization Act. Authoritative source: ADR-044 §11 + `verification/EDUNOVA_ADR_044_PHASE0_GOVERNANCE_DECISIONS_RATIFICATION_REPORT.md`.

## B1. Q1 — Program → Curriculum: Program → 0..N Curricula
Zero or many; never assume exactly one. DECIDED → **IMPLEMENTED (Phase 1, 2026-08-16 — ADR-044 §12; /curricula API + curricula table + migration e7a4b2c1d5f6).**

## B2. Q2 — Curriculum → Level: Curriculum → 0..N Levels; Level belongs to exactly ONE Curriculum
Level is Curriculum-scoped; tenant-configurable code/name/display_order preserved. DECIDED → **IMPLEMENTED (Phase 1, 2026-08-16 — levels.curriculum_id NOT NULL, uq_level_code_per_curriculum; program_id removed; data-preserving DEFAULT-curriculum migration).**

## B3. Q3 — Level → Scope/Unit: Level → 0..N Scopes/Units; each belongs to exactly ONE Level; optional
Distinct from the existing lesson `unit_number` label concept (which remains unchanged). DECIDED → **IMPLEMENTED (Phase 1, 2026-08-16 — /scopes API + scopes table; school-specific labels via code/name).**

## B4. Q4 — Level → Book Product: Level → 0..N Book Products
Zero or many; bookless programs supported (language/support schools without books). DECIDED (not implemented).

## B5. Q5 — Book Product → Level: each Book Product belongs to exactly ONE Level
Book Product = operational school product; Publisher Source Book ≠ School Operational Book Product preserved. DECIDED (not implemented).

## B6. Q6 — Level ↔ Book Package: Level → 0..N Book Packages; each package belongs to exactly ONE Level
Package = commercial grouping of Book Products (e.g., F&F L1: Class Book + Workbook + Grammar Book); does NOT replace individual products; MAS: Package L1 ≠ Package L2 (separate operational packages). DECIDED (not implemented).

## B7. Q7 — Book Pricing
Book Products AND Book Packages may have operational pricing; **Group owns operational pricing; Finance consumes** (BR-FIN-035 preserved); Finance never becomes pricing-policy owner; package price may differ from the sum of its products. DECIDED (not implemented).

## B8. Q8 — Assessment Type
School/Tenant owns the Assessment Type Catalog; Curriculum/Assessment Plan selects types; NOT universal enums (MAS examples Unit Test/Progress Test/Skills Test/Mid-Year/Final illustrative only); ratified lifecycle SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED preserved; ADR-034 rejected machinery not resurrected. DECIDED (not implemented).

## B9. Q9 — Skill
School/Tenant owns the Skill Catalog; Curriculum/Assessment Plan selects skills; NOT universal enums; optional per curriculum/assessment; no hard-coded language skills. DECIDED (not implemented).

## B10. Q10 — Assessment Plan Versioning
Plan editable before use/history; once used, the historical version is preserved; substantive change after historical use → new version; old Assessments remain associated with the old version. DECIDED (not implemented).

## B11. Q11 — Effective Dating
User explicitly sets Effective From per plan version; future versions may be prepared before activation (V1 2026-09-01, V2 2027-09-01); V2 must NOT auto-replace V1 merely because it was created. DECIDED (not implemented).

## B12. Q12 — Historical Preservation
**Past events must retain the configuration context that gave them their meaning.** Applies across relevant domains; Level-2 book purchase never overwrites Level-1 purchase history; assessment history retains the governing plan version. DECIDED (not implemented).

## B13. Q13 — CEFR
CEFR = optional per-Level metadata/mapping; NOT mandatory; does NOT define level count; does NOT replace school Level structure (MAS L1→A1, L2→A1, L3→A2, L4→A2 …; non-language → none). No universal CEFR enum/model in this act. DECIDED (not implemented).

## B14. Q14 — Custom Levels: RATIFIED-EXISTING (no new decision)
Level code/name/display_order already tenant-configurable (A1–C1 / Beginner–Advanced / MAS 1–12 expressible). No additional decision.

## B15. Q15 — Support School / Non-Language Academic Structure
Support School/Support Center (دروس الدعم) DEFAULT profile = GRADE/SCHOOL-YEAR-based: Educational System → Stage → School Year/Grade → Track/Stream (optional) → Subject → Curriculum/Scope. Algerian examples: Primary 1–5, Middle 1–4, Secondary 1–3; optional streams (2nd Secondary → Sciences / Literature). **Algerian structure = school/profile configuration — never a universal enum.** EduNova must support BOTH level-based AND grade/year-based structures. Detailed subject models (Mathematics/Physics/Natural Sciences/Arabic/French/English/Cooking/Pastry) remain separately configurable/open. DECIDED (not implemented).

## B16. Q16 — Workforce / User Accounts / Configuration Access
Employee/Worker and User Account are conceptually separate; a worker may exist without an account (Cleaner → no login, no permissions); optional account → optional role → permissions only when an account exists; no fixed user-count cap (Receptionist A/B/C each = Employee + Account); configuration administration = School Admin + Custom Roles/Permissions (Academic Coordinator, Financial Administrator, Receptionists per granted permissions); RBAC governs accounts; existing runtime custom-role mechanism preserved; **Employee/Worker CRUD, HR, Payroll NOT authorized**. DECIDED (not implemented).

## B17. Q17 — Configuration Ownership
School Owner = ultimate business owner / final authority for school Configuration; may delegate administration of specific surfaces to School Admin / Custom Roles / coordinators; RBAC determines what delegated users may modify; **ownership never overrides domain-specific ownership rules** (Group owns operational pricing; Finance consumes; domain invariants/policies/workflows/RBAC authoritative); no School Owner model / ownership API in this act. DECIDED (not implemented).

## B18. Reconciliation Statements (verified)
- Q1–Q17 no longer marked OPEN (15 newly DECIDED + Q14 RATIFIED-EXISTING).
- Decided ≠ implemented: every direction above remains BACKEND_MISSING/CONFIGURATION_MISSING per the gap analysis; zero application changes.
- MAS semantics preserved (one source book → two distinct products; product per Level; package separate; purchase history never overwritten).
- Support-school default profile not universalized; no AlgerianGrade/MASLevel/UniversalCEFR/UniversalSupportSubject enums.
- Workforce decision does not authorize HR/payroll.
- ADR-031 / ADR-034 historical text untouched; assessment lifecycle unchanged; tenant isolation unchanged; RBAC unchanged.
