# EDUNOVA — IMPLEMENTATION AUTHORIZATION ACT — IDENTIFIER SYSTEM + RECEPTION ENROLLMENT PREREQUISITES

**Status: AUTHORIZATION ONLY — implementation NOT started**
**Date:** 2026-08-18
**Baseline:** `b506d9d0ab37460da4a2221a9a9ec3d4d6631019` (branch `feat/frontend-ux-01`)
**Mode:** Governance authorization only. **NO implementation, NO staging, NO commit.**

**Authoritative documents (binding)**
1. `governance/EDUNOVA_OPERATIONAL_AUTHORIZATION_TEACHER_ASSIGNMENT_IDENTIFIER_RATIFICATION.md` (incl. FINAL IDENTIFIER RATIFICATION CORRECTION 2026-08-18)
2. `verification/EDUNOVA_OPERATIONAL_AUTHORIZATION_TEACHER_ASSIGNMENT_IDENTIFIER_RATIFICATION_REPORT.md`
3. `governance/EDUNOVA_OPERATIONAL_AUTHORIZATION_TEACHER_ASSIGNMENT_IDENTIFIER_DECISION_PROPOSAL.md`
4. `governance/EDUNOVA_IDENTIFIER_AND_GROUP_CODE_STRATEGY_PROPOSAL.md`
5. Existing ADR/governance docs + repository current state (authoritative for what exists today)

**Standing rules**
- Do **not** reopen already RATIFIED decisions.
- Do **not** promote any OPEN decision to RATIFIED.
- Do **not** invent implementation details unsupported by ratified decisions or existing repository conventions.
- Any authorized item whose implementation would require an OPEN decision → **STOP and report** (see §4 Stop Conditions).

---

## 1. Binding ratified decisions (may be implemented)

- **A. Student operational reference** — `STU-YYYY-NNNNNN`, system-generated, unique within the required tenant scope, concurrency-safe; staff do not manually enter the operational reference during normal registration; UUID remains the internal identity; historical values immutable; imports preserve legitimate historical references.
- **B. Enrollment convention** — `ENR-YYYY-NNNNNN` (existing confirmed value object convention `^ENR-\d{4}-\d{6}$`); its implementation/wiring into the enrollment creation flow is now authorized within this bounded act. No different format; no parallel enrollment identifiers; no Finance numbering change.
- **C. Group operational code** — `EN-K-L2-G02` (`EN`=Subject, `K`=Educational Segment, `L2`=Language Level, `G02`=Group sequence), system-generated, concurrency-safe, unique within the sequence scope, immutable, never manually constructed by normal staff flow, historical group codes preserved, material identity change → archive + new group.
- **D. Group sequence scope** — `Tenant + Subject + Educational Segment + Language Level`; sequence resets per scope; not global across the tenant.
- **E. Group-code mutability** — IMMUTABLE; material semantic identity change → **archive old group + create new group**.
- **F. Concurrency** — generated identifiers concurrency-safe (requirement ratified; primitive left to technical design, and a naive app-only `max+1` is forbidden).
- **G. Historical preservation** — imports preserve historical/source-system identifiers (e.g., legacy `En-en2/2`); never auto-rewrite to the new convention.

> These are RATIFIED. A future implementation agent must not downgrade them.

## 2. Critical OPEN items — MUST NOT be invented

- exact **Educational Segment** data model
- exact **Government Grade** data model
- exact **concurrency primitive**
- exact **import mapping**
- **legacy-code storage** implementation
- **student year/sequence** implementation mechanics
- **tenant/year concurrency** mechanics
- **Teacher `employee_code`** semantics
- **substitute-teacher** authorization/mechanism
- **attendance correction**
- **Teacher attendance recording**

If implementation requires one of these, **STOP and report** the blocker; do not invent a solution.

## 3. Scope of this authorization

### A. Student identifier generation
Authorized: server-side automatic generation of `STU-YYYY-NNNNNN` meeting A/F/G, integrated into the existing student create flow. **Year/sequence mechanics must follow existing repository conventions where available** — if no safe existing convention exists, **STOP** before inventing one (see Stop condition 3).

### B. Enrollment number wiring
Authorized: wire the existing `ENR-YYYY-NNNNNN` value object/convention into the enrollment creation flow. No format change; no Finance impact; no parallel identifier.

### C. Group code generation
Authorized: automatic generation of `EN-K-L2-G02` under the ratified sequence scope and immutability policy.
**Precondition / stop condition:** the sequence scope includes **Educational Segment**, whose data model is **OPEN**. Generation is authorized **only if** a legitimate Educational Segment representation already exists (or can be supplied through existing configuration without inventing a schema). If a schema must be invented → **STOP and report** (Stop condition 1). The same applies to any Government Grade dependency in the registration prerequisites.

### D. Registration prerequisites
Authorized: only the **backend/domain data** required to support the registration chain:
```
Student ↓ Government Grade ↓ Educational Segment ↓ Subject ↓ Program ↓ Curriculum ↓ Level ↓ Group ↓ Enrollment
```
- The Subject / Program / Curriculum / Level / Group / Enrollment chain **already exists** and requires no schema invention.
- **Do NOT invent Government Grade or Educational Segment schemas.** If the system lacks the required domain model for either and the ratification did not authorize its exact structure, **STOP and report** the gap (Stop conditions 1, 2).

## 4. Implementation stop conditions — STOP + REPORT (never guess)

1. Educational Segment requires an invented schema.
2. Government Grade requires an invented schema.
3. Year/sequence policy cannot be implemented safely from existing conventions.
4. Concurrency cannot be guaranteed.
5. Existing historical Student/Group codes would be destroyed.
6. Finance numbering would be affected.
7. Books would be affected.
8. A new permission/role appears necessary.
9. Teacher assignment becomes necessary.
10. Attendance behavior would need to change.
11. The implementation requires a decision not covered by this act.

## 5. UX-05 boundary

This act **authorizes ONLY backend/domain prerequisites** for UX-05. It does **NOT** authorize: Reception UI redesign, a registration wizard, new frontend screens/navigation, Student 360 changes, attendance UI, or teacher-assignment UI. Those require a **separate UX-05 implementation authorization**.

## 6. Teacher assignment — NOT authorized

No Teacher ↔ Subject, Teacher ↔ Group assignment, assignment tables, assignment APIs, or substitute-teacher APIs. The conceptual model is ratified; its technical design is separate.

## 7. Attendance — NOT authorized / unchanged

Do not modify attendance. Preserve: Reception/Admin record; Teacher view-only. No `attendance.update`, no teacher recording, no bulk attendance, no correction workflow.

## 8. Books / Finance — untouched / unchanged

No modification to Books, Book Sales, Pricing, Inventory, Finance numbering, invoices, payments, or receipts.

## 9. Permissions / roles — unchanged

No new permissions, no new roles, no RBAC matrix changes. Reuse existing permissions for any authorized identifier work; do not invent identifier-specific permissions.

## 10. API boundary

Prefer wiring automatic generation **into existing create flows**; do not create new public APIs merely to generate identifiers. If an existing endpoint contract must change to support generation, the implementation report must document the exact change before applying it.

## 11. Database boundary

Database changes only where required for the ratified identifier behavior. Any future migration must preserve existing data and historical identifiers, enforce uniqueness correctly, support concurrency, avoid destructive changes, and avoid Finance/Books/unrelated schema. **A migration is NOT created by this act** — the future implementation agent must first produce and verify the migration plan against the actual schema.

## 12. Imports

Never rewrite legacy MAS identifiers (e.g., `En-en2/2`); treat them as historical/source-system identifiers; no automatic conversion to `EN-K-L2-G02` without a separately designed and approved import mapping.

## 13. Test requirements (future implementation)

- **Student:** automatic generation, uniqueness, concurrency, historical immutability, tenant isolation.
- **Enrollment:** `ENR` format, automatic generation, uniqueness, existing records preserved.
- **Group:** automatic code generation, sequence scope, uniqueness, concurrency, immutability, archive/create behavior, tenant isolation, historical preservation.
- **Registration:** identifier generation occurs without staff entering codes; invalid/incomplete academic configuration rejected honestly; no invented Educational Segment/Government Grade behavior.

## 14. Exclusive file scope (future implementation)

May modify only files directly required by the authorized identifier implementation, and each changed file must be justified in the implementation report. Expected areas: Student / Enrollment / Group domain, application, persistence; relevant schemas; relevant create handlers; relevant tests; a migration if strictly required.
**Never modify:** `backend/_t4_pgval.py`, `backend/storage/`, `frontend/_fe_patch1.py`, Finance files, Books files, the committed UX-01/02/03 implementation, the UX-04 implementation, or governance history records (except this authorized act).

## 15. Git rule

Authorization only: NO implementation, staging, commit, reset, rebase, merge, or cherry-pick by this act.

## 16. Required authorization table

| Capability | Status | Implementation Authorized |
|------------|--------|----------------------------|
| Student STU reference | RATIFIED | YES (conditional on safe year/sequence convention — Stop 3) |
| Enrollment ENR wiring | CONFIRMED | YES |
| Group auto-code | RATIFIED | YES (conditional on an existing legitimate Educational Segment representation — Stop 1) |
| Group sequence scope | RATIFIED | YES (same condition) |
| Group immutability | RATIFIED | YES |
| Identifier concurrency | RATIFIED requirement | YES (primitive = technical design) |
| Historical preservation | RATIFIED principle | YES |
| Educational Segment model | OPEN | NO |
| Government Grade model | OPEN | NO |
| Teacher assignment | OUT OF SCOPE | NO |
| Substitute teacher mechanism | OPEN | NO |
| Attendance changes | OUT OF SCOPE | NO |
| Books | OUT OF SCOPE | NO |
| Finance | OUT OF SCOPE | NO |
| UX-05 frontend | SEPARATE AUTHORIZATION | NO |

> **Implementation Authorized = YES on the seven identifier capabilities only, and conditioned on the stop conditions not firing. Everything else = NO.**

---

*End of Implementation Authorization Act. No code was implemented. The identifier system and UX-05 require a separate explicit "GO — EXECUTE" implementation instruction referencing this Act.*
