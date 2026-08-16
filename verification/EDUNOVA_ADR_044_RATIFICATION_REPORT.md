# EDUNOVA ADR-044 — RATIFICATION REPORT

**Act:** Governance ratification (ADR-044 — Configuration-Driven Academic Model) · no implementation
**Date:** 2026-08-15
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · scale 10.79.0

---

## A. Ratification Authority/Context
The user/Board explicitly authorized ratification of ADR-044 after the completed final pre-ratification review. The review returned **READY FOR RATIFICATION** (`verification/EDUNOVA_ADR_044_FINAL_PRE_RATIFICATION_REVIEW.md`); two documentary corrections were applied during the review. Ratification is recorded per the repository's ADR convention (ADR-043 precedent: PROPOSED → RATIFIED + verification artifact + ADR_INDEX + governance-doc synchronization). No invented person/board-name/meeting/ticket identifiers were added.

## B. Pre-Ratification Review Reference
`verification/EDUNOVA_ADR_044_FINAL_PRE_RATIFICATION_REVIEW.md` — verdict READY FOR RATIFICATION; no blocking issues; 2 documentary corrections (reference fix; Scope-row wording).

## C. ADR-044 Final Status
**RATIFIED — 2026-08-15 (architecture direction only).** Status row updated; §1 and closing line updated; ADR_INDEX entry added (PROPOSED → RATIFIED). Implementation NOT authorized by this ADR.

## D. ADR-031 Relationship
ADR-031 historical text **unchanged** (byte-identical). ADR-044 provides the ratified architectural direction for the configuration surface that requires reopening (Book/Book Package/Book Price vocabulary — the freeze's own "without a new ADR" mechanism). Only the explicitly identified configuration surface is affected; program/level production vocabulary, display_order, boolean is_active, per-school uniqueness, delete-guard remain frozen.

## E. ADR-034 Relationship
ADR-034 historical text **unchanged** (byte-identical). ADR-044 ratifies the architectural direction for reopening ONLY the assessment configuration surface (plan items: type/skill/scope/sequence). The ratified lifecycle (SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED), Assessment/Result/Note shapes, and dead-event retirement remain valid; the rejected 6-type lifecycle and recommendation machinery are NOT resurrected.

## F. Generic Configuration-Driven Model (RATIFIED direction; not implemented)
School/Tenant → Program → [Curriculum] → Level → [Scope/Units] → [Publisher Source Book] → [School Operational Book Product] → [Assessment Plan]. Ratified as architecture direction; every bracketed node remains an implementation gap (PROPOSED/OPEN/BACKEND_MISSING/CONFIGURATION_MISSING per the Master Matrix — none implemented by this act).

## G. Level Configuration
Preserved ratified-existing fact: Level `code`/`name`/`display_order` are tenant-configurable (verified from source). A1…C1, Beginner…Advanced, and MAS 1–12 are conceptually expressible; MAS is NOT the universal level system. CEFR remains OPEN (no field/invariant created).

## H. Curriculum Direction
**RATIFIED ARCHITECTURAL DIRECTION** — first-class conceptual Curriculum proposed. NOT implemented; no model/table/endpoint/UI created. Cardinality questions remain OPEN.

## I. Scope Direction
**RATIFIED ARCHITECTURAL DIRECTION** — a future configuration model may represent a level's content scope (Units 1–7, 8–15, 1–5, 6–10 as configuration examples). NOT implemented.

## J. Publisher Source Book
**RATIFIED DIRECTION** — distinct from operational book products. NOT implemented.

## K. School Operational Book Product
**RATIFIED DIRECTION** — each product assigned to ONE Level with its own scope; may be sold independently. NOT implemented.

## L. MAS Book Product Semantics
Ratified corrected semantics: ONE original publisher source book → MAS-specific production → **TWO DISTINCT MAS book products** (MAS Book Level 1 → Units 1–7; MAS Book Level 2 → Units 8–15) — operationally separate products, NEVER one book shared by two levels. The 12-row MAS Book Product matrix (Book 1–6 → Levels 1–12) is preserved.

## M. Book Purchase History Requirement
**RATIFIED BUSINESS/PRODUCT REQUIREMENT**: a Level 2 purchase must NOT overwrite the Level 1 purchase (historical record preserved). This is a ratified requirement, NOT an implemented capability — Book Sales remain an implementation gap.

## N. Book Package Direction
**RATIFIED DIRECTION** (reopen the ADR-031 frozen vocabulary as configuration). NOT implemented.

## O. Assessment Configuration Direction
**RATIFIED DIRECTION**: future configuration may support Assessment Plan → Assessment Items (Type/Skill/Scope/Sequence). NOT implemented; no enums/models/APIs created.

## P. Assessment Lifecycle Preservation
Unchanged: SCHEDULED → IN_PROGRESS → COMPLETED → PUBLISHED (ADR-034 ratified semantics). Configuration (WHAT assessment exists) separated from lifecycle (HOW it transitions).

## Q. MAS Family & Friends (ratified school-specific profile — preserved exactly)
Starter standalone; Publisher Source Books 1–6 → MAS Book Products Levels 1–12; odd level = Units 1–7, even level = Units 8–15; documented assessment methodology preserved (unit/continuous/initial-starter/unit/progress/skills/mid-year; even: unit/progress/skills/Oxford end-of-year).

## R. MAS Beehive (ratified school-specific profile — preserved exactly)
Starter standalone; odd levels (1,3,5,7,9,11) → Units 1–5; even levels (2,4,6,8,10,12) → Units 6–10; continuous assessment, unit tests, progress tests, final evaluation.

## S. MAS Édito (ratified school-specific profile — preserved exactly)
L1–2→A1 · L3–4→A2 · L5–6→B1 · L7–8→B2 · L9–10→C1 · L11–12→C2/DELF-DALF intensive; documented assessment methodology preserved.

## T. Non-Language Programs
Mathematics / Cooking / Pastry remain **OPEN** — ratification of ADR-044 does not define their structure.

## U. Pricing Ownership
Preserved: **Group owns operational pricing; Finance consumes** (BR-FIN-035). ADR-044 creates NO new Book pricing owner; no Book pricing implemented.

## V. Open Governance Questions
All 17 questions (Program→Curriculum, Curriculum→Level, Level→Scope, Level→Book, Book→Level cardinalities; Book Package semantics; Book pricing; Assessment-Type/Skill customization; Assessment-Plan versioning; effective dating; historical assessment preservation; CEFR; custom levels; non-language programs; configuration ownership/permissions) remain **OPEN** — ratification does not resolve them.

## W. Implementation Gaps (explicitly NOT implemented by this act)
Curriculum · Scope/Unit configuration · Publisher Source Book model · School Operational Book Product model · Book Package · Book Sales · Assessment configuration surface · configurable Assessment Types/Skills/Plans · historical configuration/versioning mechanisms — all remain PROPOSED/DEFERRED/OPEN/BACKEND_MISSING/CONFIGURATION_MISSING/GOVERNANCE_REQUIRED per the documented classification.

## X. UX Impact
No UX implemented; no routes/screens added. Configuration UX for the ratified direction is marked **IMPLEMENTATION GAP / FUTURE ACT** in the UX Blueprint.

## Y. Files Changed
- `docs/architecture/adr/ADR-044-configuration-driven-academic-model.md` (status → RATIFIED; consequences updated)
- `ADR_INDEX.md` (ADR-044 entry added)
- `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md` (decision #20; affected classifications)
- `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md` (ratified-direction notes)
- `governance/EDUNOVA_OPERATIONAL_UX_BLUEPRINT.md` (ratified-direction notes)
- `governance/EDUNOVA_CONFIGURABLE_CURRICULUM_ASSESSMENT_MODEL.md` (MAS profile status; W-matrix statuses)
- `verification/EDUNOVA_ADR_044_RATIFICATION_REPORT.md` (this report)
- Append-only state docs (PROJECT_STATUS / HANDOFF / CHANGELOG)

## Z. Git Audit
Verified below: **ZERO application changes**; ADR-031/034 untouched; only governance docs + ADR-044 + ADR_INDEX + verification/state docs changed.

## AA. Security Confirmation
No permission/JWT/tenant/API change; no secrets; tenant isolation unchanged; no implementation.

## AB. No Application Implementation
Ratification only — no backend/frontend/database/migration/API/DTO/model/enum/permission/role change; no book-sale, curriculum, assessment-configuration, or configuration-UI capability created.

## AC. Final Status

# EDUNOVA ADR-044 — CONFIGURATION-DRIVEN ACADEMIC MODEL = RATIFIED

**Implementation status: ARCHITECTURE RATIFIED · IMPLEMENTATION NOT AUTHORIZED BY THIS ACT**

**STOP.** No identified gap is implemented. No backend/frontend implementation begins without a separate implementation authorization.
