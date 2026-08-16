# EDUNOVA ADR-044 PHASE 0 — GOVERNANCE DECISIONS Q1–Q17 RATIFICATION REPORT

**Act:** Documentation & governance synchronization only (Q1–Q17 decisions recorded; no implementation)
**Date:** 2026-08-15
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · scale 10.79.0
**Status:** ARCHITECTURE RATIFIED · Q1–Q17 DECIDED/RATIFIED DIRECTION · IMPLEMENTATION NOT AUTHORIZED · ZERO APPLICATION CHANGES

---

## A. Baseline / HEAD
Repository `edunova-erp` @ `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (tag v2.0.0, immutable). Working branch `chore/tech-003-repository-hygiene` (pre-existing). No tag/release/migration/schema changes.

## B. Source-of-Truth Documents Inspected
ADR-044 (ratified; §9 open questions + new §11 decisions) · Ratification report · Post-ratification gap analysis · Phase 0 Decision Register · Master Matrix · Master Scenarios · UX Blueprint · Configurable Curriculum & Assessment Model doc · ADR-031 · ADR-034 · ADR-043 · PROJECT_STATUS · HANDOFF · CHANGELOG · current backend source (Program/Level/Assessment verification carried from prior acts).

## C. Q1–Q17 Decision Table

| Q | Decision (ratified direction) | Domain | Status |
|---|---|---|---|
| Q1 | Program → 0..N Curricula | Academic | DECIDED (not implemented) |
| Q2 | Curriculum → 0..N Levels; Level belongs to exactly ONE Curriculum (Curriculum-scoped; code/name/display_order preserved) | Academic | DECIDED (not implemented) |
| Q3 | Level → 0..N Scopes/Units; each belongs to exactly ONE Level; optional; distinct from lesson unit_number | Academic | DECIDED (not implemented) |
| Q4 | Level → 0..N Book Products (zero/many; bookless programs supported) | Books | DECIDED (not implemented) |
| Q5 | Book Product belongs to exactly ONE Level; operational school product (Source Book ≠ School Product preserved) | Books | DECIDED (not implemented) |
| Q6 | Level → 0..N Book Packages; each belongs to exactly ONE Level; commercial grouping, does not replace products (F&F L1: Class+Workbook+Grammar; MAS Package L1 ≠ Package L2) | Books | DECIDED (not implemented) |
| Q7 | Book Product + Book Package may have operational pricing; **Group owns pricing; Finance consumes (BR-FIN-035)**; package price may differ from product sum | Finance | DECIDED (not implemented) |
| Q8 | Assessment Type catalog school/tenant-owned; plan selects types; no universal enums; ratified lifecycle preserved | Assessment | DECIDED (not implemented) |
| Q9 | Skill catalog school/tenant-owned; plan selects skills; optional; no universal enums | Assessment | DECIDED (not implemented) |
| Q10 | Plan versioning: editable pre-use; version preserved once used; substantive change → new version; old assessments stay on old version | History | DECIDED (not implemented) |
| Q11 | User-set Effective From per plan version; future versions preparable; no auto-replace | History | DECIDED (not implemented) |
| Q12 | Historical preservation: past events retain the configuration context that gave them meaning; L2 purchase never overwrites L1; assessment history retains governing plan version | History | DECIDED (not implemented) |
| Q13 | CEFR = optional per-Level metadata; never mandatory; no universal model; does not define level count | Domain | DECIDED (not implemented) |
| Q14 | Custom levels = RATIFIED-EXISTING (code/name/display_order configurable) | Academic | DECIDED-EXISTING (implemented) |
| Q15 | Support School DEFAULT profile = GRADE/SCHOOL-YEAR-based (Algerian structure = school configuration, never universal); EduNova supports level-based AND grade-based structures; subject models open | Domain | DECIDED (not implemented) |
| Q16 | Employee/Worker ≠ User Account (worker without account possible); permissions only with account; RBAC governs; config admin via School Admin + Custom Roles; HR/Payroll NOT authorized | RBAC | DECIDED (not implemented) |
| Q17 | School Owner = ultimate config owner; delegates via School Admin/Custom Roles; ownership never overrides domain rules (Group owns pricing) | RBAC | DECIDED (not implemented) |

## D. Decision Dependencies
Q1 (Program→Curriculum) precedes Q2 (Curriculum→Level) precedes Q3 (Level→Scope). Q4/Q5 (Level↔Book Product) depends on Q3 conceptually (scope context); Q6 (Package) depends on Q4/Q5; Q7 (Pricing) depends on Q6 + preserved BR-FIN-035 ownership. Q8/Q9 (Type/Skill) depend on the Assessment Plan surface; Q10 (versioning) depends on Q8/Q9/P; Q11 (effective dating) on Q10; Q12 (historical preservation) on Q10/Q11. Q13 (CEFR) independent. Q14 ratified-existing. Q15 independent (profile). Q16/Q17 depend on the existence of configuration surfaces (future). **Dependency = conceptual ordering of direction; NOT an implementation order** (implementation requires per-capability authorization).

## E. Configuration Model Reconciliation
Chain ratified: **Program → 0..N Curriculum → 0..N Levels (Level Curriculum-scoped) → 0..N Scopes/Units (Level-scoped)**. Levels additionally host **0..N Book Products** and **0..N Book Packages** (both Level-scoped, exactly-one Level). Assessment Plan selects school-owned Type/Skill catalogs; plan versions carry user-set Effective From; historical records preserve the governing configuration context. Both academic profiles (level-based; grade/school-year-based) are first-class configuration directions. All concepts remain direction-only.

## F. Book/Product/Package Semantics (preserved & ratified)
One Publisher Source Book → school-specific production → **two distinct School Operational Book Products when content is split** (each belongs to ONE Level, own content scope, operationally separate, independently salable; purchase history never overwrites earlier Level history — e.g., MAS Book 1 → Product L1 Units 1–7; Product L2 Units 8–15). A Level may hold multiple products (Class Book + Workbook + Grammar Book) — **never described as one Book Product**. A Book Package is a separate commercial grouping per Level (Package L1 ≠ Package L2); a package does not replace its products; package price may differ from the product sum. No book capability exists in the application.

## G. Assessment Type / Skill Decisions
School/Tenant owns both catalogs; Curriculum/Assessment Plan selects from them; **no universal EduNova enums** (MAS examples Unit Test/Progress Test/Skills Test/Mid-Year/Final; generic Reading/Writing/Listening/Speaking/Grammar/Vocabulary — all illustrative only); skills optional; no hard-coded language skills. Ratified lifecycle SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED preserved; ADR-034 rejected machinery (6 types, 5 policies, skill_results, unit_number-as-assessment-engine) NOT resurrected. No enums/endpoints created.

## H. Versioning / Effective Dating / Historical Preservation
Q10: plans editable before use; once used, the historical version preserved; substantive change → new version; old assessments remain on the old version. Q11: user explicitly sets Effective From per version (V1 2026-09-01, V2 2027-09-01; V2 never auto-replaces V1). Q12: **PAST EVENTS MUST RETAIN THE CONFIGURATION CONTEXT THAT GAVE THEM THEIR MEANING** — including the already-decided book-purchase requirement (Level-2 purchase never overwrites Level-1 purchase) and assessment plan-version retention. No versioning/snapshot/effective-dating mechanism implemented.

## I. CEFR Decision
CEFR = optional per-Level metadata/mapping; NOT mandatory; does not define the number of Levels; does not replace the school's Level structure. Examples: MAS L1→A1, L2→A1, L3→A2, L4→A2 …; non-language (Mathematics L1) → none. No universal CEFR enum/model created; A1=MAS-1 assumption NOT made.

## J. Support School Default Profile
Support School/Support Center (دروس الدعم) DEFAULT configuration profile = **GRADE/SCHOOL-YEAR-based**: Educational System → Stage → School Year/Grade → Track/Stream (optional) → Subject → Curriculum/Scope. Algerian examples (Primary 1st–5th, Middle 1st–4th, Secondary 1st–3rd; optional streams e.g., 2nd Secondary → Sciences / Literature) are **school/profile configuration — never a universal EduNova enum**. EduNova is capable of both level-based (MAS 1–12, A1–C1) and grade/year-based structures. No Grade/Stage/Track/Subject/Algerian domains implemented; no Algeria hard-coded; subject business models (Mathematics/Physics/Natural Sciences/Arabic/French/English/Cooking/Pastry) remain separately configurable/open.

## K. Workforce vs User Account Distinction
Employee/Worker and User Account are conceptually separate: multiple workers per function (Receptionist A/B/C → Employee + Account); a worker may exist without system access (Cleaner → Employee only, no login, no permissions); optional account → optional role → permissions only when an account exists; no fixed user-count cap; accounts governed by RBAC. **This is a governance/business distinction — it does NOT authorize HR module, payroll, salary engine, employee CRUD, or compensation (unchanged governance status).** Existing runtime custom-role/RBAC mechanism preserved.

## L. Configuration Ownership / RBAC Distinction
School Owner = ultimate business owner and final authority for school Configuration; delegates administration of specific configuration surfaces to School Admin / Custom Roles / coordinators (Academic Coordinator → academic config permissions; Financial Administrator → financial operational permissions; Receptionists → admission/attendance per granted permissions); RBAC determines actual modification rights. **Ownership never overrides domain-specific ownership rules** (Group owns operational pricing; Finance consumes; domain invariants/policies/workflows/RBAC authoritative). No School Owner model, ownership API, or configuration-authorization change; no new roles/permissions created.

## M. Master Matrix Synchronization
Added §11 (ADR-044 PHASE 0 DECISIONS Q1–Q17) with the 17-row decision table (classification + DECIDED-not-implemented statuses), MAS validation preservation note, profile-mechanism note, and workforce/no-HR note. Prior OPEN statuses for these items superseded in-place; historical text preserved.

## N. Master Scenarios Synchronization
Added §10 (scenario synchronization): MAS level-based scenario, Support School grade-based scenario (new — Q15), book purchase history scenario, workforce scenario (Receptionists/Cleaner) — all direction-only, non-implemented.

## O. UX Blueprint Synchronization
Added §14 (UX synchronization): configuration workspace anchors (academic, book/product, assessment), dual academic profiles, CEFR optional metadata, workforce distinction (no employee screens), historical-preservation UX communication requirement — direction only; do-not-build list unchanged.

## P. ADR-044 Synchronization
Added §11 (Phase 0 Governance Decisions Q1–Q17) with the full decision records; §9 remains byte-preserved as the historical open-state record with an explicit supersession note. Ratification closing line updated to record PHASE 0 COMPLETE (decisions; implementation still unauthorized).

## Q. ADR_INDEX Synchronization
Table row ADR-044 updated status chain (PROPOSED → RATIFIED → PHASE 0 Q1–Q17 DECIDED) and a full closing block appended following the index's existing conventions (Status/Date/description).

## R. State Document Synchronization
PROJECT_STATUS (10.79.0): decisions act row + next-tasks updated (Q1–Q17 DECIDED; next act = review + separate implementation authorization). HANDOFF: Current State rewritten (full decision summary; historical rows preserved). CHANGELOG: new entry prepended (historical entries preserved). Phase 0 Decision Register: AE table statuses OPEN→DECIDED (15 rows; Q14 already RATIFIED-EXISTING), AH gate + AI status updated, Part B (B1–B18) appended with the authoritative decision records and reconciliation statements.

## S. Historical ADR Preservation Verification
ADR-031: untouched (byte-preserved; frozen). ADR-034: untouched (byte-preserved; frozen). ADR-044 §9: preserved verbatim with supersession note. ADR-042/043 frozen texts: untouched. ADR_INDEX historical entries: preserved (append-only additions).

## T. Application-Change Audit
| Check | Result |
|---|---|
| backend application files | UNCHANGED (pre-existing working-tree set only) |
| migrations / schema | NONE |
| seed / PermissionCode catalog | UNCHANGED (56/56/6) |
| APIs / DTOs / ORM | NONE |
| frontend source | UNCHANGED |
| tests | UNCHANGED (frontend 97 · backend 2,563 · typecheck PASS · build PASS) |
| new artifacts | governance/verification docs only (listed in R) |
| ADR-031 / ADR-034 | PRESERVED |

## U. Security / Tenant-Isolation Audit
No JWT, tenant-isolation, permission, role, or seed change; no secrets; no hardcoded credentials; no manual DB edits; no new endpoints. Configuration-administration decisions are direction-only (Q16/Q17) and do not alter the current runtime RBAC mechanism.

## V. Final Status

# EDUNOVA ADR-044 PHASE 0 GOVERNANCE DECISIONS = COMPLETE

**Architecture: RATIFIED**
**Q1–Q17: DECIDED / RATIFIED DIRECTION** (Q14 RATIFIED-EXISTING)
**Implementation: NOT AUTHORIZED BY THIS ACT**
**Application Changes: NONE**
**Database/Migrations: NONE**
**New Permissions: NONE**
**New APIs: NONE**
**Frontend Changes: NONE**
**ADR-031: PRESERVED**
**ADR-034: PRESERVED**

**STOP.** Do not automatically start Phase 1. Do not implement Academic Configuration, Book Configuration, Assessment Configuration, Book Sales, Employee/Payroll, or Support School Grade domains. Wait for a separate explicit implementation authorization Act.
