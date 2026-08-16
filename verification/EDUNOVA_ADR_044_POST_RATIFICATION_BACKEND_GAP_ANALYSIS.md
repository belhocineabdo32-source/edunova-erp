# EDUNOVA ADR-044 POST-RATIFICATION BACKEND CAPABILITY & GAP ANALYSIS

**Act:** Audit-only (no implementation) · ADR-044 RATIFIED (architecture direction)
**Date:** 2026-08-15
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · scale 10.79.0
**Classification vocabulary:** IMPLEMENTED · PARTIAL · UX_ONLY · BACKEND_MISSING · CONFIGURATION_MISSING · POLICY_UNDEFINED · GOVERNANCE_REQUIRED · DEFERRED · OPEN · SUPERSEDED

---

## A. Executive Summary
ADR-044 ratified the configuration-driven academic model as **architecture direction only**. This audit verifies the current ERP backend: **Program and Level are IMPLEMENTED (Level code/name/display_order tenant-configurable); Assessment is IMPLEMENTED as a single ratified catalog; everything else in the ratified direction (Curriculum, Scope/Unit, Publisher Source Book, School Operational Book Product, Book Package, Book Price, Book Sale/History, Assessment configuration surface) is absent** — BACKEND_MISSING/CONFIGURATION_MISSING with GOVERNANCE_REQUIRED prerequisites (new schema/API decisions; ADR-031/034 freeze reopen). **No gap is implemented by this act.**

## B. ADR-044 Ratified Scope
Architecture direction ratified: configurable academic structure (tenant-level) through explicitly authorized surfaces; domain invariants/policies/workflows/RBAC remain authoritative; MAS profiles ratified school-specific only; Group owns operational pricing (Finance consumes); assessment lifecycle preserved; 17 governance questions remain OPEN.

## C. Source-of-Truth Documents
ADR-044 (ratified) + ratification report + pre-ratification review · Master Matrix · Master Scenarios · UX Blueprint · Configurable Curriculum & Assessment Model doc · ADR-031/034/043 · blueprint BD registry + PROGRAM_DOMAIN_SPEC · current erp source (verified below).

## D. Current Backend Inventory (verified against source)
- **Domains (18):** academic, academic_year, admission, assessment, attendance, classes, enrollment, finance, group, identity, program, scheduling, shared, student, subject, teachers, teaching, workflow (workflow = domain entities only; **no application layer; 0 main.py references** → DEFERRED).
- **Routers:** students, teachers, academic_years, programs, classes, levels, groups, enrollments, attendance (+sessions), admission-requests, assessments, finance (contracts/invoices/payments/refunds), subjects, lessons + identity (/api/v1 auth/users/roles/sessions/authorization/tenants).
- **No curriculum/book/scope/plan/skill entities or tables** (verified: greps hit only freeze-list comments).
- **unit_number** exists only as an optional int on lessons (`LessonCreate`/LessonDTO) — a teaching position label, NOT a Scope domain.
- Permissions: canonical seed 56/56/6 (super_admin/School Admin/Teacher); identity roles API `POST /api/v1/roles` (super_admin only) — runtime role customization IMPLEMENTED.
- Tenant: school 1:1 (ADR-027); all modern aggregates tenant-scoped.

## E. Program Capability — IMPLEMENTED
`Program` aggregate (ADR-031), `GET/POST/PUT/DELETE /programs` (delete guarded 409), code/name/description/display_order/is_active, tenant-owned, per-school uniqueness (`uq_program_code_per_school`), programs.view/create/update/delete. Frontend: selectors + reference lists (partial CRUD UI — programs create/edit exists via form? — programs are reference-managed; frontend has selectors + forms where used). Classification: **IMPLEMENTED**.

## F. Level Capability — IMPLEMENTED
`Level` aggregate (ADR-031), `GET/POST/PUT/DELETE /levels`, code (≤20)/name (≤100)/display_order (ge 1)/is_active, program_id relationship, per-program uniqueness (`uq_level_code_per_program`), tenant-scoped, delete constraints. **Confirms school-specific naming**: A1…C1, Beginner…Advanced, MAS Starter/1…12 are all expressible today as tenant-configured Level codes/names/order — without new implementation. CEFR: NOT added (OPEN). Classification: **IMPLEMENTED**.

## G. Curriculum Gap — BACKEND_MISSING / CONFIGURATION_MISSING
Verified absent: no model/schema/router/service/repository/permission/migration/test. Word appears only in freeze-list comments (subject domain). ADR-044 direction: first-class Curriculum — **not implemented**. Required surface: a Curriculum configuration concept (definitional); dependencies: Program/Level config patterns (reusable); governance: cardinality questions OPEN (see §AB). Classification: **BACKEND_MISSING + CONFIGURATION_MISSING + GOVERNANCE_REQUIRED**.

## H. Scope/Unit Gap — BACKEND_MISSING (with a partial teaching label)
`unit_number` on lessons = free-text teaching position (int, ge 1) — NOT a Scope domain. No syllabus-segment/scope configuration exists. The MAS scope examples (Units 1–7 / 8–15 / 1–5 / 6–10) are NOT representable as configuration. Classification: **BACKEND_MISSING + CONFIGURATION_MISSING**.

## I. Publisher Source Book Gap — BACKEND_MISSING
Absent everywhere (models/schemas/routes/tables/migrations/permissions). Must remain distinct from Book Package/Book Price/Assessment Plan (none of which exist either). Classification: **BACKEND_MISSING + GOVERNANCE_REQUIRED** (ADR-031 freeze reopen — ratified direction; schema/API decisions still required).

## J. School Operational Book Product Gap — BACKEND_MISSING
No product identity/level assignment/scope/ownership/active/historical/saleability representation. The MAS two-product derivation (source Book 1 → MAS Book Product L1 Units 1–7; L2 Units 8–15) is not representable. Classification: **BACKEND_MISSING + CONFIGURATION_MISSING**.

## K. Book Package Gap — BACKEND_MISSING (frozen)
`book_package` vocabulary frozen by ADR-031 (forbidden terms list); no production table/ORM/API/migration. ADR-044 ratified the architectural reopen; the surface itself is not implemented and requires new ratified schema/API decisions. Classification: **BACKEND_MISSING + GOVERNANCE_REQUIRED** (reopen ratified as direction).

## L. Book Pricing Analysis
- Group operational pricing: **NOT implemented** (no price column on groups; BR-FIN-035 design; R-7 future work).
- Book pricing: absent.
- Finance consumption: contract amounts (base/discount/fee) entered manually at contract creation — Finance does NOT read a group/book price.
- Reusable abstraction: contract amount fields + PaymentCreate balance rule (no price entity). Classification: **BACKEND_MISSING** (group price) + **DEFERRED** (PriceSnapshot, BD-026). **No new pricing owner introduced.**

## M. Book Sales Gap — MISSING
No sales/purchase/inventory/product/receipt capability. Finance Contract/Invoice ≠ Book Sale (contracts are enrollment-anchored; invoice items are contract-level amounts). MAS future requirement (L1 sale → progress → L2 new sale) not representable. Classification: **BACKEND_MISSING + GOVERNANCE_REQUIRED** (new capability family).

## N. Book Purchase History Gap — MISSING
No purchase-history capability; no mechanism to preserve a Level-1 purchase distinct from a Level-2 purchase (the ratified business requirement). Version tokens exist on modern aggregates but no sales history. Classification: **BACKEND_MISSING** (history) + **GOVERNANCE_REQUIRED** (schema/API).

## O. Current Assessment Capability — IMPLEMENTED (single ratified catalog)
Verified: Assessment/AssessmentResult/AssessmentNote schemas + 10 endpoints (list/create/get/start/complete/publish/reschedule/reopen/results/notes); lifecycle SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED; result recording (score Decimal(6,2), grade ≤2, PASS|FAIL); roster via student_ids on create; publishing terminal; reopen/reschedule edges; notes. Tenant-scoped; assessment.view/create/update/grade/result permissions. Classification: **IMPLEMENTED**.

## P. Assessment Configuration Gap — BACKEND_MISSING/CONFIGURATION_MISSING
ADR-044 direction (Assessment Plan → items: Type/Skill/Scope/Sequence) is ratified as direction only. No plan/item entities exist. ADR-034 rejected machinery (6 types, 5 policies, skills, unit_number-as-assessment, skill_results) must NOT be resurrected; the ratified lifecycle stays. Minimum missing capability (analysis only): a school-configured plan/item definition surface decoupled from lifecycle execution. Classification: **BACKEND_MISSING + CONFIGURATION_MISSING + GOVERNANCE_REQUIRED** (new ADR-level schema decisions).

## Q. Assessment Type — ABSENT (rejected vocabulary)
No type field on Assessment (ADR-034: `assessment_type` rejected). MAS types (Unit Test, Progress Test, Skills Test, Mid-Year, Final) remain school-specific configuration — not invented, not implemented. Classification: **GOVERNANCE_REQUIRED** (to ratify a configurable-type surface) + **BACKEND_MISSING**.

## R. Skill — ABSENT (rejected vocabulary)
No skill capability; `skill_results` table NOT created (ADR-034 R-3). Generic skill dimensions (English/French examples) remain conceptual. Classification: **BACKEND_MISSING + GOVERNANCE_REQUIRED**.

## S. Assessment Plan — ABSENT (frozen vocabulary)
`assessment_plan` frozen by ADR-031; no production table/ORM/API/migration. ADR-044 ratified the reopen direction. Classification: **BACKEND_MISSING + GOVERNANCE_REQUIRED**.

## T. Assessment Scope — ABSENT
No association of assessments to Level/Scope/Unit/Book Product/Curriculum (assessment anchors: program_id/level_id + optional group_id; roster = students). No scope/unit/plan relationships. Classification: **BACKEND_MISSING**.

## U–W. MAS Family & Friends / Beehive / Édito (ratified school-specific profiles)
Analysis input — required backend capabilities to represent them: (1) Level configuration ✅ exists; (2) Publisher Source Book + School Book Product + Scope (missing — §I/J/H); (3) per-curriculum Assessment Plan/Type/Skill configuration (missing — §P/Q/R); (4) Book Sale/History (missing — §M/N). **No capability is implemented for these profiles; they are configuration data once the missing surfaces exist.** Profiles preserved verbatim (F&F: Starter + Books 1–6 → Levels 1–12, Units 1–7/8–15; Beehive: odd → Units 1–5, even → Units 6–10; Édito: L1–2→A1 … L11–12→C2/DELF-DALF).

## X. Non-Language Programs — OPEN
Mathematics/Cooking/Pastry: no structure decided; the generic architecture (configurable Level naming + future Curriculum/Scope surfaces) would be structurally capable of hosting them later without language assumptions — but this is analysis only; the business model stays OPEN.

## Y. Configuration Ownership / RBAC
Current RBAC: runtime custom roles + tenant-scoped assignments + effective permissions — IMPLEMENTED and reusable for future configuration administration (a school could grant a "curriculum admin" custom role once surfaces exist). No `curriculum.*`/`book.*` permission family exists (not invented). Classification: mechanism **IMPLEMENTED**; family **GOVERNANCE_REQUIRED** (future).

## Z. Tenant Isolation
All candidate future configuration capabilities must be tenant-scoped (school 1:1, ADR-027). Current architecture is tenant-scoped throughout (verified); no cross-tenant configuration exists or is proposed. **Unchanged.**

## AA. Historical Configuration
Current backend supports version tokens on modern aggregates (optimistic concurrency) but no configuration versioning/effective dating. Financial snapshots deferred (BD-026). Historical assessment preservation: OPEN (no plans exist). Ratified requirement (book purchase history preserved across level transitions): not implementable today (no sales). Classification: **OPEN / GOVERNANCE_REQUIRED** for versioning strategy.

## AB. Cross-Domain Dependencies

| Relationship | Status |
|---|---|
| Program → Curriculum | OPEN (cardinality undefined; Curriculum absent) |
| Curriculum → Level | OPEN (undefined) |
| Program → Level | EXISTS (FK, ratified ADR-031) |
| Level → Scope | MISSING (Scope absent) |
| Scope → Book Product | MISSING |
| Publisher Source Book → School Book Product | MISSING |
| Level → Book Product (MAS) | MISSING (direction ratified) |
| Book Product → Assessment Plan | MISSING |
| Assessment Plan → Assessment | MISSING (plan absent; assessment exists standalone) |
| Group → Operational Pricing → Finance | PARTIAL (ownership design ratified; no price field; contract amounts manual) |
| Student → Enrollment → Level → Book Product → Book Sale | PARTIAL→MISSING (enrollment→level exists; book chain missing) |
| Assessment → Student (results) | EXISTS (result rows) |

## AC. Reuse Analysis (opportunities only — no implementation)
- **Program/Level**: reusable config pattern (tenant-scoped CRUD + per-school uniqueness + display_order) — template for Curriculum/Scope surfaces.
- **Enrollment/Group**: reusable for Level assignment relationships.
- **Finance Contract/Invoice/Payment/Refund**: reusable money-flow base; contract amount fields could host future price consumption; NOT a book-sale engine.
- **Assessment**: reusable lifecycle engine; a configuration surface could sit beside it without touching lifecycle.
- **RBAC**: reusable for configuration administration (custom roles).
- **Tenant-scoped repositories + version tokens**: reusable for future config/history surfaces.
- **Workflow domain entities**: reusable only if workflow wiring is ever ratified (DEFERRED).

## AD. Capability Matrix

| Capability | Current Backend | Existing Surface | Ratified ADR-044 Direction | Gap | Dependencies | Governance Needed |
|---|---|---|---|---|---|---|
| Program | ✅ | /programs | unchanged | — | — | none |
| Level | ✅ | /levels (code/name/order) | confirmed | — | — | none |
| Curriculum | ❌ | — | first-class concept | BACKEND_MISSING/CONFIGURATION_MISSING | Program config pattern | cardinality OPEN |
| Scope | ❌ (unit_number label only) | — | content-scope config | BACKEND_MISSING/CONFIGURATION_MISSING | Curriculum/Level | OPEN |
| Publisher Source Book | ❌ | — | first-class config | BACKEND_MISSING | new schema | ADR-031 reopen (direction ratified) |
| School Book Product | ❌ | — | first-class config (one per Level/scope) | BACKEND_MISSING | Source Book, Scope, Level | new schema/API |
| Book Package | ❌ (frozen) | — | reopen as configuration | BACKEND_MISSING | Source/Product | new ADR-level schema |
| Book Price | ❌ (frozen) | contract amounts only | config; Group owns pricing | BACKEND_MISSING/DEFERRED | Group price + snapshot | ownership preserved (BR-FIN-035) |
| Book Sale | ❌ | — | direction only | BACKEND_MISSING | Product, History, Finance | GOVERNANCE_REQUIRED (new capability) |
| Book Purchase History | ❌ | version tokens only | ratified requirement (no overwrite) | BACKEND_MISSING | Sale, versioning | versioning strategy OPEN |
| Assessment | ✅ | 10 endpoints | unchanged | — | — | none |
| Assessment Type | ❌ (rejected vocab) | — | configurable types (no 6-type lifecycle) | BACKEND_MISSING | Plan surface | GOVERNANCE_REQUIRED |
| Skill | ❌ (rejected vocab) | — | configurable dimensions | BACKEND_MISSING | Plan surface | GOVERNANCE_REQUIRED |
| Assessment Plan | ❌ (frozen vocab) | — | reopen as config surface | BACKEND_MISSING | new schema | ADR-031/034 reopen (direction ratified) |
| Assessment Scope | ❌ | — | plan items scope | BACKEND_MISSING | Plan, Scope | OPEN |
| Configuration Ownership | ✅ mechanism | roles API | — | surface per capability | RBAC | permission family future |
| Historical Configuration | ⚠️ version tokens | — | preservation questions | PARTIAL/OPEN | versioning | OPEN |
| MAS Profile | ❌ data | — | ratified school-specific profile | all above | all above | profile ratified (implementation separate) |

## AE. Domain Gap Matrix

| Domain | Current State | ADR-044 Requirement | Backend Gap | Risk | Recommended Future Act (NOT executed) |
|---|---|---|---|---|---|
| Program | IMPLEMENTED | unchanged | — | low | — |
| Level | IMPLEMENTED | confirmed | — | low | — |
| Academic (Curriculum/Scope) | absent | configurable curriculum/scope | BACKEND_MISSING | medium (cardinality open) | Ratified ADR-level schema act (curriculum+scope) |
| Book/Materials | absent (frozen vocab) | source book + book product + package | BACKEND_MISSING | medium | Ratified schema/API act (book model) + sales act |
| Assessment | IMPLEMENTED (catalog) | config surface beside lifecycle | CONFIGURATION_MISSING | low-medium (freeze discipline) | Ratified config-surface act (plans/types/skills) |
| Finance | IMPLEMENTED | consume group pricing (future); no new owner | PARTIAL (no price source) | medium | Group-price + snapshot act (deferred) |
| Identity/RBAC | IMPLEMENTED | configuration administration | mechanism-ready | low | permission-family act (future) |

## AF. Dependency Graph (derived; DEPENDENCY ≠ IMPLEMENTATION ORDER)
```
Level (exists) ──► Curriculum ──► Scope ──► Publisher Source Book ──► School Book Product
                                                                        │
Assessment (exists) ◄── Assessment Plan ◄── (Type/Skill) ◄── Scope/Book Product
                                                                        │
                                                              Book Sale ◄── Book Product
                                                                        │
                                                              Book Purchase History
Group (exists) ──► Group Operational Price ──► Finance consumption (contract/invoice)
```

## AG. Future Implementation Phasing (PROPOSED SEQUENCE ONLY — not executed)
- **Phase 0 — Governance prerequisites:** ratify the 17 open questions that block schema design (cardinalities, versioning/effective-dating, book-pricing ownership details, configuration permission family); per-capability schema/API ratification ADRs.
- **Phase 1 — Academic configuration foundation:** Curriculum + Scope/Unit surfaces (reusing Program/Level patterns).
- **Phase 2 — Book/Product configuration:** Publisher Source Book + School Operational Book Product + Book Package (ADR-031 reopen realization).
- **Phase 3 — Assessment configuration:** Assessment Plan/Type/Skill configuration surface beside the preserved lifecycle.
- **Phase 4 — Book Sales + Purchase History** (with the no-overwrite history requirement).
- **Phase 5 — UX** (Configuration workspaces per the UX Blueprint's IMPLEMENTATION GAP / FUTURE ACT).
- **Phase 6 — MAS operational rollout** (profiles as configuration data; implementation separate from profile ratification).
(Order derived from the dependency graph; do not force if Board decides otherwise.)

## AH. Do-Not-Build-Yet
CEFR implementation (OPEN) · non-language program models (OPEN) · book pricing ownership changes (BR-FIN-035) · configuration permission family before a configuration surface exists · versioning/effective-dating strategy (OPEN) · any assessment type/skill/plan enums (rejected vocabulary; governance required) · workflow-engine wiring (DEFERRED) · any MAS-specific enum/rule as universal · book sales before the product/schema surface is ratified.

## AI. Governance Prerequisites
New ratified schema/API decisions per reopened surface (ADR-031/034 reopen) · resolution (or explicit deferral) of the 17 open questions · configuration permission family ratification · versioning/history strategy · book-sales capability authorization (new capability family — no BCMP today).

## AJ. Security Audit
No tenant-isolation/JWT/permission/role change; no secrets; no hardcoded credentials; no manual DB edits; no application files touched.

## AK. Git Audit
See validation: **ZERO application changes**; only this audit report + append-only state docs.

## AL. Test Baseline
Frontend **97 passed (14 files)** · Backend **2,563 passed** · Typecheck PASS · Build PASS (last verified baselines; no tests modified by this act).

## AM. Final Recommendations (analysis only)
1. Board: schedule the governance prerequisites (Phase 0) — the 17 open questions are the binding dependency.
2. Ratify per-capability schema/API decisions before any implementation Act.
3. Reuse Program/Level/RBAC/tenant patterns; preserve BR-FIN-035; never resurrect ADR-034 rejected machinery.
4. Keep MAS profiles as configuration data; never universalize.

## AN. Final Status

# EDUNOVA ADR-044 POST-RATIFICATION BACKEND CAPABILITY & GAP ANALYSIS = COMPLETE

**ARCHITECTURE: RATIFIED**
**IMPLEMENTATION: NOT AUTHORIZED BY THIS ACT**
**NO APPLICATION CHANGES.**

**STOP.** No gap is implemented. No implementation branch is created. No application file is modified. A separate implementation authorization Act is required before any backend work begins.
