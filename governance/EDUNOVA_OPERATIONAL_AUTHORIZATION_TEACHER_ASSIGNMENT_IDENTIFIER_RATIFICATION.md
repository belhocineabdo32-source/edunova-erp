# EDUNOVA — OPERATIONAL AUTHORIZATION & TEACHER ASSIGNMENT + IDENTIFIER STRATEGY — RATIFICATION ACT

**Status: RATIFIED (governance ratification only — NO implementation authorization)**
**Date:** 2026-08-18
**Correction Act note:** This document incorporates **FINAL IDENTIFIER RATIFICATION CORRECTION (2026-08-18)**. Following the project owner's **explicit review and approval**, four identifier decisions are promoted from RECOMMENDED/OPEN to **RATIFIED** (Student reference format, Group code format, Group sequence scope, Group code mutability). All other statuses are unchanged; no implementation authorization is granted.
**Baseline:** `b506d9d0ab37460da4a2221a9a9ec3d4d6631019` (branch `feat/frontend-ux-01`)
**Mode:** Governance ratification only. **NO code, NO database, NO API, NO frontend, NO migration, NO commit.**

**Source documents**
- `governance/EDUNOVA_OPERATIONAL_AUTHORIZATION_TEACHER_ASSIGNMENT_IDENTIFIER_DECISION_PROPOSAL.md` (2026-08-18, PROPOSED — NOT RATIFIED → superseded in status by this Act)
- `verification/EDUNOVA_OPERATIONAL_AUTHORIZATION_TEACHER_ASSIGNMENT_IDENTIFIER_DECISION_PROPOSAL_REPORT.md`
- `governance/EDUNOVA_IDENTIFIER_AND_GROUP_CODE_STRATEGY_PROPOSAL.md`
- UX-04 Final Report; ADR-043 (ARB-RATIFIED); the ratified attendance-actor decision of 2026-08-15; `PROJECT_STATUS.yaml`; `HANDOFF.md`; `ADR_INDEX.md`; `CHANGELOG.md`; repository current-state verification.

**Rule applied throughout:** only decisions explicitly authorized by this Ratification Act are ratified. A `PROPOSED`/`RECOMMENDED`/`OPEN` status from the Decision Proposal is preserved unless this Act explicitly upgrades it. No OPEN decision is silently ratified; no recommendation is silently converted to fact.

---

## 1. Attendance actor — RATIFIED — PRESERVED (no change)

The existing ratified decision of **2026-08-15** is preserved unchanged and itself re-affirmed:

- **Reception/Admin** hold attendance recording authority (`attendance.view + create + record`).
- **Teacher**: `attendance.view` **only**. Teacher direct `POST /attendance` → 403.
- This decision supersedes the ADR-021 teacher-primary recording tier.
- **Do NOT grant Teacher `attendance.record`.**
- **Do NOT introduce `attendance.update`.**
- **Do NOT create new attendance permissions.**

Any future change to Teacher attendance recording requires a **separate governance act**.

- Status: **RATIFIED — PRESERVED**

## 2. Teacher ↔ Subject capability — RATIFIED

Ratified conceptual (domain) model:

- A teacher is associated with the **Subjects they are capable of teaching** (e.g., Teacher Ahmed ↔ Subject English).
- **Teacher → Program is NOT the primary capability relationship.**
- Therefore Ahmed may teach English across Beehive, Family and Friends, and other English programs, **unless a future school configuration explicitly restricts this**.

This is a **domain decision**. It does **not** authorize implementation (see Implementation Authorization Boundary); the model/primitives are left to technical design.
- Status: **RATIFIED** (domain decision)

## 3. Teacher ↔ Group assignment — RATIFIED CONCEPTUALLY

Ratified conceptual model:

- A teacher may be assigned to a Group **operationally**.
- The model must support **historical changes** rather than a permanent single-teacher field.
- Conceptually: **Group → Teacher assignment(s) → effective period**.
- The design must be able to represent **primary teacher**, **replacement/substitute teacher**, and **assignment changes over time**.

Implementation details remain subject to **technical design**.
- Status: **RATIFIED CONCEPTUALLY**

## 4. Lesson ≠ Learning Session — RATIFIED

- Preserve the distinction **Lesson ≠ Learning Session**.
- **Do NOT collapse** these domain concepts merely to simplify UX.
- Teacher assignment may be reflected operationally at lesson/session level where required.
- **Historical records must not be rewritten when assignments change.**

- Status: **RATIFIED**

## 5. Substitute teacher — REPRESENTATION RATIFIED / MECHANISM OPEN

Ratified **requirement**: the model must be capable of representing a substitute teacher **without destroying the regular teacher history** (e.g., Group EN-K-L2-G02, regular teacher Ahmed, a specific lesson taken by substitute Sara) — historical meaning must be preserved.

**Not ratified / OPEN / TECHNICAL DESIGN REQUIRED:** the exact **authorization and implementation mechanism** for substitute teachers. Not implemented in this Act.
- Status:
  - Substitute-teacher representation requirement: **RATIFIED**
  - Substitute-teacher authorization/mechanism: **OPEN / REQUIRES TECHNICAL DESIGN**

## 6. Attendance correction — OPEN / REQUIRES SEPARATE GOVERNANCE

- Do **not** ratify a new correction capability.
- Current state: attendance recording exists; **no `attendance.update` permission**; no dedicated correction workflow.
- **Do not invent a correction permission.**

- Status: **OPEN / REQUIRES SEPARATE GOVERNANCE**

## 7. Student identifier — PRINCIPLE RATIFIED · FORMAT RATIFIED (correction)

- **PRINCIPLE RATIFIED:** the Student **operational reference** should be **system-generated**; staff must **not manually invent** a Student reference during normal registration.
- Keep separate:
  - **Internal ID** = UUID/database identity
  - **Operational reference** = human-readable generated identifier
  - **Display** = student's human-readable name
- **FORMAT RATIFIED (explicit owner approval, 2026-08-18):** `STU-YYYY-NNNNNN` (e.g., `STU-2026-000001`, `STU-2026-000002`). This supersedes the previous "FORMAT OPEN" reading.
- Tenant scope, concurrency (transaction-safe), import behavior, and year/reset policy remain **OPEN** (not ratified here); their implementation details are part of a future implementation/technical design.

- Status: **PRINCIPLE RATIFIED · FORMAT `STU-YYYY-NNNNNN` RATIFIED**

## 8. Enrollment identifier — FORMAT CONFIRMED / WIRING NOT IMPLEMENTED

- The existing confirmed convention **`ENR-YYYY-NNNNNN`** is preserved (matches `enrollment_number.py` `^ENR-\d{4}-\d{6}$`).
- **Format: CONFIRMED.**
- Implementation/wiring remains a **separate implementation task** — not authorized by this Act.

- Status: **FORMAT CONFIRMED** (wiring = implementation task, not granted)

## 9. Group identifier (auto-code principle) — RATIFIED

- The Group **operational code is system-generated**.
- Staff must **not manually construct** the operational Group code.
- The internal database ID remains separate.
- This is a **principle**; the exact generated format and sequence are addressed separately below.

- Status: **RATIFIED** (principle)

## 10. Group code format — RATIFIED (correction)

- **RATIFIED (explicit owner approval, 2026-08-18):** format **`EN-K-L2-G02`** where `EN` = Subject, `K` = Educational Segment, `L2` = Language Level, `G02` = Group sequence.
- **The exact abbreviations must be implemented according to the ratified mapping/table in the technical design** (the `EN/K/L2/G` set is the ratified structure; exact abbreviation tokens are defined in technical design, not invented by implementers).
- **Separation (RATIFIED):** the Group code must **not** encode Program, Curriculum, Government Grade, Publisher, age, or textbook unless separately ratified. Good: `EN-K-L2-G02`; NOT: `EN-BEEHIVE-PRIMARY-6-11-L2-G02`.
- The Educational **Segment model itself remains OPEN** (§13) and is a prerequisite before any implementation.

- Status: **RATIFIED** (format `EN-K-L2-G02`; abbreviations per technical design)

## 11. Group sequence scope — RATIFIED (correction)

- **RATIFIED (explicit owner approval, 2026-08-18):** the Group sequence is scoped by **Tenant + Subject + Educational Segment + Language Level** — e.g., English+Kids+Level 2 → `G01..G03`; English+Kids+Level 3 → own `G01..G02`; English+Teens+Level 2 → own `G01..G02`.
- **The sequence is NOT global across the entire tenant**; it resets for a different Subject + Educational Segment + Language Level scope.
- (This supersedes the previous "RECOMMENDED — AWAITING EXPLICIT RATIFICATION" reading; the tenant component was already grounded in the existing per-school uniqueness rule.)
- Implementation (including the concurrency primitive) remains subject to technical design and the (OPEN) Educational Segment model.

- Status: **RATIFIED** (scope = Tenant + Subject + Educational Segment + Language Level)

## 12. Group code mutability — RATIFIED (correction)

- **RATIFIED (explicit owner approval, 2026-08-18):** the **Operational Group Code is IMMUTABLE**.
- If the group's semantic identity changes materially, **do NOT rewrite** the existing operational group code; instead **archive the old group + create a new group**.
- This protects historical enrollments, attendance, lessons, sessions, assessments, reports, and financial references.
- (This supersedes the previous "RECOMMENDED — AWAITING EXPLICIT RATIFICATION" reading; implementation mechanics remain technical design.)

- Status: **RATIFIED** (immutable; archive + create on material identity change)

## 12a. What remains OPEN — unchanged by the correction (do NOT close)

The correction ratifies **only** the four identifier formats/scopes/mutability decisions. The following remain **OPEN** (unless separately ratified elsewhere) and are **not promoted** by this document:

- Exact **Educational Segment** data model
- Exact **Government Grade** data model
- **Concurrency primitive** (requirement ratified; implementation primitive = technical design)
- **Import** implementation mapping
- **Legacy-code storage** implementation
- **Student year-generation** implementation details
- **Student sequence** implementation details
- **Tenant/year concurrency mechanics** implementation details
- **Teacher `employee_code`** semantics
- **Substitute-teacher** authorization
- **Attendance correction**
- **Teacher attendance recording**

- Status: **OPEN** (unchanged)

## 13. Educational Segment — SEPARATION RATIFIED / MODEL OPEN

- **Ratified (separation principle):** keep distinct and never merge: **Educational Segment**, **Publisher Target Audience**, **Government Grade**, **Language Level**, **Program**.
- Known school segmentation reference: Kids/Children ≈6–11, Teens ≈12–16, Senior/older students.
- Publisher audience recommendations (Beehive→Kids, Family & Friends→Teen/Senior, Édito→Adolescent/Grand Adolescent, Imagine→Adolescent/Grand Adolescent, Les Loustics→Children) remain **NON-BLOCKING recommendations**; a school may configure a Program differently.
- **Do NOT enforce publisher audience as a hard restriction.**
- **Educational Segment itself remains OPEN** in the Decision Proposal (no field/entity exists) → marked **OPEN**. No database implementation is invented.

- Status: **SEPARATION PRINCIPLE RATIFIED · EDUCATIONAL SEGMENT MODEL OPEN · PUBLISHER AUDIENCE NON-BLOCKING (RATIFIED PRINCIPLE)**

## 14. Government school grade — SEPARATION PRINCIPLE RATIFIED — MODEL OPEN

- **RATIFY ONLY the separation principle:** Government Grade is separate from Educational Segment, Language Level, Program, Curriculum, and Publisher Target Audience.
- Primary / Middle School / Secondary School must **not automatically determine** the language program; it may provide a useful **recommendation/default** only.
- The exact data model remains **OPEN** (not ratified).

- Status: **SEPARATION PRINCIPLE RATIFIED · DATA MODEL OPEN**

## 15. Concurrency — REQUIREMENT RATIFIED

- Generated identifiers must be **concurrency-safe**: two reception users creating groups simultaneously must **never** generate the same sequence value (e.g., same `G02`) within the same sequence scope.
- **Requirement ratified.**
- The exact implementation primitive remains **TECHNICAL DESIGN REQUIRED** (e.g., DB uniqueness + atomic allocation / row-lock / dedicated sequence; naive app-only `max+1` is forbidden).

- Status: **REQUIREMENT RATIFIED** (primitive = REQUIRES TECHNICAL DESIGN)

## 16. Imports / historical preservation — PRINCIPLE RATIFIED

- Imported historical MAS data may contain legacy identifiers such as **`En-en2/2`**.
- **Do NOT rewrite** historical source identifiers merely to fit the new generated-code convention; the implementation must preserve historical identity.
- Legacy codes may remain as **historical/external references** if the technical design supports it.
- **Historical preservation principle ratified.** Exact import mapping remains **technical design**; the legacy code is user-provided context, **not a repository-discovered canonical format** (labelled `legacy/source-system group code`).

- Status: **HISTORICAL PRESERVATION PRINCIPLE RATIFIED · MAPPING = TECHNICAL DESIGN**

## 17. Publisher audience — RATIFIED PRINCIPLE

- Publisher audience is **metadata / recommendation** (e.g., Family & Friends → recommended Teen/Senior).
- School configuration **may differ**.
- **warning = possible · blocking restriction = NO.**
- Status: **RATIFIED PRINCIPLE**

---

## 18. Non-goals (this Act does NOT authorize)

- UX-05 / UX-06 / UX-07 implementation
- Teacher attendance recording
- Attendance correction
- A bulk attendance API
- New permissions or roles
- Finance changes · Books changes · Book Sales · Pricing · Inventory
- Dashboard redesign · notification engine · task engine

## 19. Implementation authorization boundary

**CRITICAL:** This document is a **RATIFICATION ACT — not an Implementation Authorization Act.** Unless separately and explicitly authorized by the user/project governance:

- **NO implementation authorization is granted** by this Act.
- Any implementation (teacher↔subject normalization, group assignment tables, identifier generators, educational-segment/grade fields, group-code generation) must be covered by a **separate implementation plan/authorization**, respecting the statuses below.
- Items marked RECOMMENDED / OPEN / REQUIRES GOVERNANCE / REQUIRES TECHNICAL DESIGN must be explicitly ratified or designed before any implementation.

---

## 20. Required decision table

| Area | Decision | Status | Implementation Authorized? |
|---|---|---|---|
| Attendance actor | Reception/Admin records; Teacher view-only (2026-08-15) | RATIFIED — PRESERVED | NO |
| Attendance correction | no new capability | OPEN / REQUIRES GOVERNANCE | NO |
| Teacher ↔ Subject | teacher ↔ Subject capability (not Program-led) | RATIFIED (domain decision) | NO |
| Teacher ↔ Group | group → teacher assignment(s) → effective period | RATIFIED CONCEPTUALLY | NO |
| Teacher ↔ Lesson/Session | Lesson ≠ Learning Session preserved; operational teacher reflection at lesson/session where required | RATIFIED | NO |
| Substitute teacher | representation + history preservation | RATIFIED (representation) / OPEN (authorization & mechanism) | NO |
| Student reference principle | system-generated operational reference; staff not invent | RATIFIED (principle) | NO |
| Student reference format | `STU-YYYY-NNNNNN` | RATIFIED (explicit approval 2026-08-18) | NO |
| Enrollment format | `ENR-YYYY-NNNNNN` | FORMAT CONFIRMED (wiring = implementation task) | NO |
| Group auto-code principle | operational code system-generated; staff not construct | RATIFIED (principle) | NO |
| Group code format | `EN-K-L2-G02` (Subject · Segment · Level · sequence) | RATIFIED (explicit approval 2026-08-18; abbreviations per technical design) | NO |
| Sequence scope | Tenant + Subject + Educational Segment + Language Level | RATIFIED (explicit approval 2026-08-18; resets per scope) | NO |
| Group mutability | immutable; archive + create on semantic change | RATIFIED (explicit approval 2026-08-18) | NO |
| Educational Segment | separation principle; model absent | SEPARATION RATIFIED / MODEL OPEN | NO |
| Publisher audience | metadata/recommendation; non-blocking; school may differ | RATIFIED PRINCIPLE | NO |
| Government Grade | separation principle; model absent | SEPARATION RATIFIED / MODEL OPEN | NO |
| Concurrency | generated identifiers concurrency-safe | REQUIREMENT RATIFIED (primitive = TECHNICAL DESIGN) | NO |
| Import behavior | historical preservation; legacy code preserved as historical ref | PRINCIPLE RATIFIED / MAPPING = TECHNICAL DESIGN | NO |

**Across every row: Implementation Authorized = NO.**

---

## 21. Implementation prerequisites (explicit notes, not decisions)

- **Post-correction ratified formats:** `STU-YYYY-NNNNNN` (student), `ENR-YYYY-NNNNNN` (enrollment format), `EN-K-L2-G02` (group), sequence scope Tenant+Subject+Segment+Level, and immutable group codes (archive+create) are **RATIFIED as decisions with Implementation Authorized = NO** — they are inputs to a future implementation/technical design, not an implementation.
- Any segment-derived group code requires the **Educational Segment** decision first (still OPEN).
- Any teacher-recording capability requires a **separate governance act** (supersedes the 2026-08-15 attendance-actor decision).
- Any identifier generator must satisfy the **concurrency requirement** (RATIFIED) and preserve historical identity (RATIFIED).

*End of Ratification Act (incorporating the 2026-08-18 FINAL IDENTIFIER RATIFICATION CORRECTION) — awaits review. No implementation is authorized by this document.*
