# EDUNOVA CONFIGURABLE CURRICULUM & ASSESSMENT MODEL

**Type:** Governance + business-model documentation (documentation-only; no capability change) · **ADR-044 RATIFIED 2026-08-15 (architecture direction only)** — see W-matrix statuses and the ratification note below
**Date:** 2026-08-15
**Primary inputs:** `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md` · `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md` · `governance/EDUNOVA_OPERATIONAL_UX_BLUEPRINT.md` + their sources (BD registry, ADR-002/031/034, PROGRAM_DOMAIN_SPEC, ASSESSMENT_DOMAIN_SPEC, policy catalogs) + current erp backend/frontend evidence
**Rule:** no implementation; no invented capability/endpoint/permission/DTO/model/enum; the supplied MAS methodology is USER-PROVIDED and classified PROPOSED/PENDING RATIFICATION unless repository evidence already ratifies it (it does not).

---

## A. Purpose
Establish the generic EduNova curriculum/level/scope/book/assessment configuration model and document the MAS-specific configuration proposal as one possible school configuration — never as universal EduNova behavior.

## B. Product Principle
- EduNova is a **configurable school management platform**, not an MAS-specific curriculum system.
- MAS Académie is one possible school/curriculum configuration.
- No curriculum name (Family & Friends, Beehive, Édito), no level scheme (MAS 1–12), no book structure, and no assessment structure is universal.
- Classification mandate: GENERIC EDUNOVA MODEL vs MAS-SPECIFIC CONFIGURATION vs OPEN/PROPOSED — per section and never conflated.

## C. Source-of-Truth Hierarchy
1. Ratified governance decisions (ADR-031/034 vocabulary freezes; attendance actor decision) → 2. Blueprint BD registry + PROGRAM_DOMAIN_SPEC → 3. Policy catalogs → 4. Master Matrix/Scenarios/UX Blueprint → 5. erp implementation evidence. **Conflicts:** historical preserved; current ratified marked; ADR-031 explicitly forbids `BookPackage`/`AssessmentPlan` terms "without a new ADR".

## D. Generic Academic Model (repository-derived)

```
School/Tenant → Program → [Curriculum*] → Level → [Unit/Scope*] → [Book/Book Package*] → [Assessment Plan*]
```
`*` = designed in the Blueprint, frozen/rejected or absent in erp (see E–K).

## E. Program
- Blueprint: Program is the top academic container (BD-001/BR-021); owns Level definitions; per PROGRAM_DOMAIN_SPEC owns Book Packages + Assessment Plans (design).
- erp: `programs` aggregate (ADR-031; code/name/description/display_order/is_active); `GET/POST/PUT/DELETE /programs` (delete guarded 409).
- Frontend: program selectors + reference lists. STATUS: GENERIC MODEL IMPLEMENTED (structural); curriculum/books/plans NOT implemented.

## F. Curriculum
- **No "Curriculum" concept exists anywhere in the repository** (blueprint grep: zero; erp grep: zero).
- Program does NOT reference Curriculum; Level does NOT reference Curriculum.
- Whether a curriculum can span/split levels, or multiple curricula coexist in one tenant: **OPEN** (no source).
- STATUS: **PROPOSED/OPEN** — a Curriculum node would be a NEW capability requiring governance.

## G. Level
- Blueprint: Level = progression stage within a Program (PROGRAM_DOMAIN_SPEC); per-Level Book Package + Assessment Plan (design).
- erp: `levels` aggregate (ADR-031); **`code` (≤20) + `name` (≤100) + `display_order` (ge 1) are school-configurable per tenant** — the generic architecture already supports arbitrary level naming schemes (A1…C1, Beginner…Advanced, Starter/1…12) without source changes.
- BR-061: Program owns one-or-more Levels (certified invariant).
- STATUS: GENERIC LEVEL MODEL IMPLEMENTED (configurable naming/ordering). MAS 1–12 = one possible configuration (PROPOSED).

## H. Scope / Units
- Blueprint: UnitDefinition (Program-owned) vs UnitProgress (Group-owned) — BD-004; Unit = topical division within a Level.
- erp: **no Unit entity**; lessons carry `unit_number` as free-text (Teaching BC); no unit completion signal (BD-022 DESIGNED).
- "Scope" (first/second half of a book per level) as a configuration concept: **OPEN** (no source).
- STATUS: DESIGNED (units) / OPEN (scope); erp absent.

## I. Books
- Blueprint: Book = publisher material; Book Package = set of books at a Level (PROGRAM_DOMAIN_SPEC; BD-002/003 — links at Level, not Program; Book Price design).
- erp: **no book entities/tables**; ADR-031 **froze** `book_package`/`BookPrice`/`AssignBookPackageToLevel` as FORBIDDEN vocabulary (may not reappear without a new ADR).
- STATUS: DESIGNED (blueprint) · **NOT IMPLEMENTED** · reintroduction = GOVERNANCE_REQUIRED (new ADR).
- **Book ≠ Level; Publisher Source Book ≠ School Operational Book Product**: the MAS case — one publisher source book transformed into TWO distinct operational book products (MAS Book Level 1 → Units 1–7; MAS Book Level 2 → Units 8–15), each assigned to ONE MAS Level with its own scope and its own independent sale — CANNOT be represented today (no scope/book model) — documented gap (CONFIGURATION_MISSING/BACKEND_MISSING). The two MAS products are NOT one operational book shared by two levels.

## J. Book Packages
- Same frozen status as Books (ADR-031 §R-5/§9/§13; forbidden terms list includes `book_package`, `assessment_plan`).
- Generic model to be decided (Book→Scope→Level vs BookPackage→Level): **OPEN/PROPOSED** — do not invent the final data model.

## K. Assessment Plans
- Blueprint: Assessment Plan = template of assessments per Level (PROGRAM_DOMAIN_SPEC); BD-019 assessments configurable by curriculum.
- erp: ADR-034 ratified a **single catalog** — Assessment/AssessmentResult/AssessmentNote only; **no `assessment_type`, no `unit_number`, no skills, no plans** (R-3 rejected all 6 types + 5 policies + skill machinery; `skill_results` table NOT created). ADR-031 froze `assessment_plan` vocabulary.
- STATUS: **SUPERSEDED/DEFERRED** — configurable assessment plans require a NEW ADR (governance).

## L. Skills / Competencies
- Blueprint: AssessmentResult carries pass_fail/grade/score (single-record); no skill dimensions ratified.
- erp: skill vocabulary REJECTED (ADR-034 R-3; no `skill_results` table).
- English/French skill lists (Reading/Writing/Listening/Speaking/Grammar/Vocabulary; Compréhension/Expression) — generic configurable dimensions: **PROPOSED/OPEN**; NOT representable today.
- STATUS: CONFIGURATION_MISSING + GOVERNANCE_REQUIRED.

## M. Generic School Examples (conceptual — NOT implemented)
- School A (English; A1/A2/B1/B2/C1 with per-level book package + unit/final tests): representable at the LEVEL level today (configurable codes); books/assessment plans NOT implementable (frozen).
- School B (Beginner/Elementary/Intermediate/Advanced with different package structure): same.
- School C (French; Édito A1…B2): same.
- Explicit statement: these are conceptual demonstrations of the generic model's intent — none is an implemented capability beyond the configurable Level surface.

## N. MAS Configuration Profile (RATIFIED AS SCHOOL-SPECIFIC CONFIGURATION PROFILE — ADR-044, 2026-08-15)
Status: the supplied MAS methodology was USER-PROVIDED and is now **ratified as a school-specific configuration profile** (ADR-044 §3.5: MAS 1–12, Family & Friends, Beehive, Édito = MAS-specific configuration profiles, ratified only as school profiles — **never universal EduNova behavior**). It is documented verbatim. Ratification covers the configuration profile as architecture direction; implementation of any MAS surface remains a separate authorization.

## O. Family & Friends Mapping (supplied — preserved exactly)
- MAS Starter: standalone full book.
- Core books: Book 1→Levels 1+2 · Book 2→Levels 3+4 · Book 3→Levels 5+6 · Book 4→Levels 7+8 · Book 5→Levels 9+10 · Book 6→Levels 11+12.
- Odd levels (1,3,5,7,9,11) — scope: first half of publisher book; supplied methodology: unit coverage, continuous assessment, initial/starter assessment, unit tests, progress tests, skills tests, MAS mid-year evaluation.
- Even levels (2,4,6,8,10,12) — scope: second half of publisher book; supplied methodology: continuous assessment, unit tests, progress tests, skills tests, official Oxford end-of-year test.
- Counts/names/ranges preserved exactly; not reinterpreted.

## P. Beehive Mapping (supplied — preserved exactly)
- MAS Starter: standalone full book.
- Odd levels (1,3,5,7,9,11) → Units 1–5; Even levels (2,4,6,8,10,12) → Units 6–10.
- Supplied methodology: continuous assessment, unit tests, progress tests, final evaluation.

## Q. Édito Mapping (supplied — preserved exactly)
- Levels 1–2: Édito A1 · 3–4: A2 · 5–6: B1 · 7–8: B2 · 9–10: C1 · 11–12: reserved for C2 or specialized DELF/DALF intensive preparation.
- Supplied odd/even assessment structure documented; not claimed as universal EduNova behavior.

## R. Non-Language Programs
- Mathematics / Cooking / Pastry: **OPEN** (no authoritative structure; do not force language-specific structure).
- Examples (Mathematics → no book/configurable price; Cooking → modules/recipes/practical assessments): **PROPOSED/OPEN** unless governance ratifies.

## S. Configuration Boundaries

| What exists | Classification |
|---|---|
| Level code/name/order (per tenant) · group capacity/status · contract currency/discount/fee · payment methods · roles/permissions (runtime) | CONFIGURABLE (implemented) |
| pricing (group), books, schedules, assessment plans, skills, curriculum | CONFIGURATION_MISSING / BACKEND_MISSING / GOVERNANCE_REQUIRED |

## T. Policy Boundaries

| Policy area | Classification |
|---|---|
| POLICY_CATALOG: Program 2 / Enrollment 2 / Admission 1 / Finance 3 — partial (parameters undefined) | POLICY_UNDEFINED |
| Teaching / Assessment / Attendance — 0 policies | POLICY_UNDEFINED (no parameters defined anywhere) |
| Book/assessment-plan policies (PricePolicy, Assessment Plan semantics) | frozen vocabulary (ADR-031/034) — reintroduction GOVERNANCE_REQUIRED |

## U. Workflow Boundaries

| Workflow aspect | Classification |
|---|---|
| Workflow Engine (BD-012…014; ADR-015/016) — blueprint ratified | EXISTING (design) |
| erp implementation: domain entities only (WorkflowDefinition/Version/Execution/Step); no application layer, no API | DEFERRED (not wired) |
| Curriculum/assessment-plan sequencing (unit → test → level completion) | DESIGNED (BD-018/022) / not implemented |

## V. RBAC Boundaries

| RBAC aspect | Classification |
|---|---|
| Identity APIs: tenants/users/roles/permissions/tenant-scoped assignments/effective permissions | IMPLEMENTED |
| Runtime role customization (POST /api/v1/roles + assignments) | IMPLEMENTED |
| Canonical seed (post Attendance-Actor): super_admin 56 / School Admin 56 / Teacher 6 | IMPLEMENTED |
| Curriculum/book/assessment-plan configuration authorization (who may change) | OPEN (no surface; question Y15) |
| Frontend UX gating (permission-driven; backend authoritative) | IMPLEMENTED |

## W. Current Implementation (audit matrix)

| Concept | Generic Rule | MAS Config | Backend | Frontend | Configurable | Status | Gap |
|---|---|---|---|---|---|---|---|
| Program | BD-001/BR-061 | MAS uses Programs | ✅ /programs | ✅ | structural | IMPLEMENTED | — |
| Level (code/name/order) | BD-001 | MAS 1–12 (PROPOSED) | ✅ /levels | ✅ | ✅ per tenant | IMPLEMENTED | — |
| Curriculum | — | — | ❌ | ❌ | ❌ | RATIFIED DIRECTION (ADR-044) — implementation gap OPEN | BACKEND_MISSING/GOVERNANCE |
| Unit/Scope | BD-004 | Beehive units (PROPOSED) | ❌ (unit_number free-text) | ⚠️ | ❌ | DESIGNED/OPEN | BACKEND_MISSING |
| Book/Book Package | BD-002/003 | F&F books 1–6 (MAS profile RATIFIED school-specific) | ❌ (frozen ADR-031) | ❌ | ❌ | RATIFIED DIRECTION (ADR-044) — NOT-IMPLEMENTED | GOVERNANCE_REQUIRED |
| Assessment Plan | BD-019 | F&F/Beehive/Édito tests (MAS profile RATIFIED school-specific) | ❌ (frozen ADR-031/034) | ❌ | ❌ | RATIFIED DIRECTION (ADR-044) — SUPERSEDED/DEFERRED | GOVERNANCE_REQUIRED |
| Skills | — | skills tests (PROPOSED) | ❌ (rejected ADR-034) | ❌ | ❌ | REJECTED | GOVERNANCE_REQUIRED |
| Assessment (single catalog) | ADR-034 | — | ✅ /assessments | ✅ | ❌ | IMPLEMENTED | — |
| Attendance | actor decision | — | ✅ | ✅ | RBAC | IMPLEMENTED | — |
| Finance | ADR-035/040 | — | ✅ | ✅ | currency/fee/method | IMPLEMENTED | — |

## X. UX Implications (relates to the UX Blueprint)
- **Configuration Workspace**: currently only Program/Level/AY/Classes CRUD + group capacity/status; curriculum/books/assessment-plan configuration would need new surfaces (BACKEND_MISSING/GOVERNANCE_REQUIRED) — the UX Blueprint already classifies these CONFIGURATION_MISSING.
- **Assessment Workspace**: single-catalog UX (no plan/type/skill selectors) — any plan-driven UX is blocked by the ADR-034 freeze.
- **Student 360 / Group Workspace / Level progression / Book visibility**: book/plan sections cannot exist (frozen vocabulary); level progression UX stays enrollment-promote only (promotion params OPEN).
- **School setup**: per-tenant level naming is ALREADY expressible — a setup wizard could use the existing Program/Level CRUD (UX_ONLY opportunity; not implemented).

## Y. Open Decisions (classified — NOT answered)

**SUPERSEDED 2026-08-15 by ADR-044 Phase 0 decisions (§BB below) — historical OPEN status preserved; items remain the question-form record. DECIDED ≠ IMPLEMENTED.**
1. Can a Program have multiple Curricula? — OPEN
2. Can a Curriculum span multiple Levels? — OPEN
3. Can one Publisher Book serve multiple Levels? — OPEN (MAS case implies yes; no model)
4. Can a Level use only part of a Book (scope)? — OPEN
5. Can a Level have no Book? — OPEN (MAS Mathematics example PROPOSED)
6. Can a Level have multiple Books? — OPEN
7. Can a school define custom Skills? — OPEN (rejected today)
8. Can a school define custom Assessment Types? — OPEN (rejected today)
9. Can assessment plans differ by Level? — OPEN (blueprint design; frozen)
10. Can assessment plans differ by Program? — OPEN
11. Can one tenant have multiple curriculum systems? — OPEN
12. CEFR ↔ custom level mapping — OPEN (CEFR examples exist in blueprint placement context only)
13. Levels named independently of CEFR — CONFIGURABLE ✅ (level code/name/order) — the naming is supported; CEFR semantics OPEN
14. Non-language program modeling — OPEN
15. Who may change curriculum configuration — OPEN (roles exist; no surface)
16. Effective-dating of curriculum configuration — OPEN (only finance PriceSnapshot deferred)
17. Historical results preserving old assessment plan — OPEN (no plans; versioning exists)

## Z. Proposed Future Capabilities (not ratified)
- Curriculum node · Scope/unit-per-level coverage · Book/Book Package + Level-scope mapping · Configurable Assessment Plans (types/skills/weights/triggers/passing criteria per plan) · per-tenant curriculum profiles (MAS F&F/Beehive/Édito as configurations) · non-language program templates · CEFR mapping helper. All require new ADRs (ADR-031/034 freezes) + Board authorization.

## AA. Governance Requirements (before any implementation)
1. **New ADR(s)** to lift the ADR-031 forbidden vocabulary (`book_package`, `assessment_plan`, `BookPrice`) and the ADR-034 assessment freeze (types/skills/plans) — explicitly required by the freezes ("no future ADR may reintroduce them without a new ADR").
2. Ratification of the generic Curriculum/Scope/Book/Assessment-Plan model (this document's PROPOSED shape).
3. Ratification of the MAS configuration profile (F&F/Beehive/Édito mappings + MAS 1–12 + assessment structure) as a school configuration — PENDING RATIFICATION.
4. Decisions on Y1–Y17 (Open).
5. Resource/capability authorization (books/materials/curriculum engines are new capabilities — no BCMP today).

---

## Validation Notes
- MAS methodology preserved verbatim (counts/names/ranges) and explicitly classified PROPOSED/PENDING RATIFICATION — zero repository evidence of MAS/F&F/Beehive/Édito (grep-verified).
- ADR-031/034 freezes cited exactly (BookPackage/AssessmentPlan/assessment types/skills forbidden).
- Level code/name/display_order configurability verified from `app/schemas/level.py`.
- No endpoint/permission/DTO/model/enum invented; no application file modified.

## BB. ADR-044 PHASE 0 DECISIONS Q1–Q17 (DECIDED 2026-08-15 — supersedes §Y statuses)

Answers to the §Y questions (direction only — no implementation):

1. Can a Program have multiple Curricula? → **YES — Program → 0..N Curriculum (Q1).**
2. Can a Curriculum span multiple Levels? → **YES — Curriculum → 0..N Levels; each Level belongs to exactly ONE Curriculum (Q2).**
3. Can one Publisher Book serve multiple Levels? → **Source-Book level is not modeled as ownership; each School Operational Book Product belongs to exactly ONE Level; one source may yield multiple products (Q5; MAS: Book 1 → Product L1 + Product L2).**
4. Can a Level use only part of a Book (scope)? → **Scope/Unit is a Level-owned configurable concept (Level → 0..N Scopes/Units); product content-scope relationship is a future surface decision (Q3).**
5. Can a Level have no Book? → **YES (Q4).**
6. Can a Level have multiple Books? → **YES (Q4; e.g., Class Book + Workbook + Grammar Book), optionally grouped as a Book Package per Level (Q6).**
7. Can a school define custom Skills? → **YES — school/tenant Skill Catalog; plan selects; no universal enums (Q9).**
8. Can a school define custom Assessment Types? → **YES — school/tenant Assessment Type Catalog; plan selects; no universal enums; lifecycle preserved (Q8).**
9. Can assessment plans differ by Level? → **YES — plan structure is curriculum/plan-scoped; plan versions per school (Q8/Q10).**
10. Can assessment plans differ by Program? → **YES — plans are school-owned; curriculum/program selection is configuration (Q1/Q8).**
11. Can one tenant have multiple curriculum systems? → **YES — Program → 0..N Curricula; tenant-scoped (Q1).**
12. CEFR ↔ custom level mapping → **CEFR = optional per-Level metadata, never mandatory, no universal model (Q13; MAS L1→A1, L2→A1, L3→A2, L4→A2 …).**
13. Levels named independently of CEFR → **RATIFIED-EXISTING (Q14) — code/name/display_order configurable.**
14. Non-language program modeling → **Support School default profile = GRADE/SCHOOL-YEAR-based (Q15); detailed subject models (Mathematics/Physics/Natural Sciences/Arabic/French/English/Cooking/Pastry) remain open; architecture must host both profiles without hard-coding.**
15. Who may change curriculum configuration → **School Owner owns/authorizes; delegates via School Admin + Custom Roles; RBAC determines actual modification rights (Q16/Q17).**
16. Effective-dating of curriculum configuration → **User-set Effective From per Assessment Plan version; future versions preparable; no auto-replace (Q11).**
17. Historical results preserving old assessment plan → **RATIFIED principle: past events retain the configuration context that gave them meaning; plan versions preserved once used; L2 book purchase never overwrites L1 purchase (Q10/Q12).**

**Status: DECIDED (direction) — nothing above exists in the application; each capability requires separate ratified schema/API decisions + implementation authorization.**

