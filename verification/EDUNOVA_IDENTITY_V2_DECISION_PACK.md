# EDUNOVA — IDENTITY V2 DECISION PACK (D-1 → D-5)

**Document type:** Decision pack. Evidence + options only. This is **not** a governance ruling, **not** an ADR, and **not** an implementation plan.
**Mode:** READ-ONLY. NO IMPLEMENTATION.
**Date:** 2026-08-29
**Branch:** `feat/frontend-ux-01` · HEAD `b506d9d`
**Raised by:** `verification/EDUNOVA_IDENTITY_USERS_WORKSPACES_V2_RECONSTRUCTION_AUDIT.md` §26.1
**Blocks:** I-01 and every dependent act (I-02 … I-08). Nothing is implemented until the owner rules below.

---

## 0. HOW TO READ THIS PACK

### 0.1 Source priority applied

| # | Source class | Instances actually consulted |
|---|---|---|
| 1 | Owner's original decisions in chat | The exported conversation, decoded to `%TEMP%\_audit_chat.txt` (21,823,421 bytes, outside the repository). Byte offsets cited as `@offset` refer to that decode and are reproducible. |
| 2 | Explicit later owner decisions | The 10 ratified Identity/tenant decisions (`@14951200`+); the 2026-08-28 `admission.decide` decision recorded in `backend/scripts/seed_identity_roles.py`. |
| 3 | Ratified Product Truth | `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` (1619 lines). |
| 4 | Ratified ADRs / governance | `ADR_INDEX.md`; ADR-026, ADR-027, ADR-032, ADR-033, ADR-035, ADR-040, ADR-041, ADR-043. |
| 5 | Implementation reports | `EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md`, `EDUNOVA_V3_UX_RECONSTRUCTION.md`, `EDUNOVA_V3_FINANCE_DEEP_PRODUCT_AUDIT.md`, `EDUNOVA_SCHEDULE_INTERIM_IMPLEMENTATION_REPORT.md`, the Identity reconstruction audit. |
| 6 | Current code | Consulted **only** to establish current state, never to establish intent. |

Where a lower-priority source contradicts a higher one, the contradiction is **recorded as a conflict**, not silently reconciled.

### 0.2 Status vocabulary (no other values used)

`DECIDED` · `NOT_DECIDED` · `OUT_OF_SCOPE` · `CONFLICT` · `OWNER_DECIDED`

Gap classification, where reused from the audit: `EXACT` · `PARTIAL` · `MISSING` · `WRONG_MODEL` · `BLOCKED` · `UNKNOWN` · `CONFLICT`.

### 0.3 Distinctions held throughout (not collapsed anywhere in this pack)

- A **role** is not automatically a **workspace**.
- A **permission** is not automatically a **role**.
- A **workspace** is not an authorization mechanism.
- A **Teacher** is not automatically an **Identity Principal**.
- **Business Authorization** (who is *allowed* by school policy) is not the same as a **PermissionCode** (what the software checks). The chat states this explicitly — see E1-1.

### 0.4 Layout

Sections **`D-1` … `D-5`** are the five decisions in order, each with `EVIDENCE`, `CONFLICTS`, `OPTIONS` (with a per-dimension consequence matrix), `RECOMMENDATION` and `OWNER DECISION REQUIRED`. Then §6 cross-decision analysis, §7 factual corrections to prior documents, §8 the required decision table, §9 the non-actions. The closing blocks follow.

### 0.5 What this pack deliberately does not do

It does not decide. Every `RECOMMENDATION` section is an argued preference addressed to the owner and carries no authority. Where no source states a rule, the pack writes `NOT_DECIDED` rather than supplying one from general software-design practice.

---

## D-1 — THE CANONICAL ROLE SET

**Governance IDs:** `GD-5` (canonical roles) · `GC-11` (Cashier role) · `R-5` (Product Truth risk register)
**Question:** What is the canonical role set for a school tenant, and does role *definition* belong to the platform (seeded) or to each school (self-assembled)?
**Status:** `NOT_DECIDED` + `CONFLICT`

### D-1 EVIDENCE

| ID | Priority | Source | Evidence |
|---|---|---|---|
| E1-1 | 1 | chat `@11437600–11443200` | "الهيكل التنظيمي الرسمي لـ **MAS Academy**" with an org chart: `Director (School Owner) → { Receptionist, Manager (Financial Officer / Comptable) } → Teachers`. **Exactly four positions.** Duties enumerated per position: Director — manage the school, approve policies, approve salaries where policy requires, approve large expenses, view all reports, edit system settings. Financial Officer — manage الصندوق, pay salaries, pay expenses, record financial operations, prepare payslips, follow debts, execute Director-approved operations. Receptionist — receive students, record payments, give الفكة, record attendance, register new students, serve guardians, with the explicit line "> لا تدفع رواتب ولا تعتمد مصروفات". Teacher — teaching, follow student progress, record lesson progress "وليس الحضور حسب قراراتنا السابقة". |
| E1-2 | 1 | chat, same region | A **Financial Authorization Policy** matrix (Receptionist / Financial Officer / Director): تسجيل دفع طالب ✅✅✅ · إعطاء الفكة ✅✅✅ · تسجيل مصروف ❌✅✅ · دفع مصروف ❌✅✅ · إنشاء كشف راتب ❌✅✅ · دفع راتب ❌✅✅ · تعديل عملية مالية ❌❌✅ · اعتماد سياسات مالية ❌❌✅. Immediately followed by: "هذه ليست صلاحيات تقنية (Permissions)، بل **Business Authorization** سنحولها لاحقًا إلى Policies وWorkflows". |
| E1-3 | 1 | chat, same region | `BD-ORG-001` / `BD-ORG-002` / `BD-ORG-003` recorded in English directly after the org chart — the org model was captured as ratified business discovery. |
| E1-4 | 1 | chat (counter-evidence) | `School Admin` appears **only** inside technical RBAC illustrations — e.g. "دور **Teacher** يمتلك تلقائيًا صلاحيات `attendance.manage` و`grades.manage`، بينما **School Admin** يمتلك مجموعة أوسع", and a code sample `user=Depends(require_role("School Admin"))`. It never appears in the organisational structure. |
| E1-5 | 1 | chat (counter-evidence) | `Cashier` — 13 hits, every one of them a Finance bounded-context **actor** list ("Actors — Cashier · Administrator · Billing Contact · Guardian · System"). Never an Identity role, never in the org chart. |
| E1-6 | 3 | Product Truth `:1290` | `GD-5 — canonical roles | Seed Receptionist / Cashier / Coordinator, **or leave role definition to each school** | Role-specific workspaces beyond what ships`. The question is framed as platform-seeded vs school-defined. |
| E1-7 | 3 | Product Truth `:732` | `R-5` — canonical Cashier role `NOT_DECIDED (GD-5)`, "while FIN-000 §3 names Cashier the **primary** Finance actor". |
| E1-8 | 5 | Finance deep audit `:475`, `:552`, `:628`, `:682` | "3 roles exist… **No Cashier role** — while FINANCE_BUSINESS_DISCOVERY §3 names Cashier as the *primary* Finance actor"; "Every school must hand-assemble the role from a 91-code vocabulary… (*OPEN whether a canonical cashier role is needed — GOVERNANCE_REQUIRED if so*)"; `GC-11` Cashier role, governance required; remediation priority 2 = "Canonical Cashier role + salary-visibility fix". |
| E1-9 | 5 | UX reconstruction `:240` and R-sections | Personas R1 **Receptionist**, R3 **"Finance / Cashier"** — the latter annotated "**no canonical Cashier seed role** (governance OPEN). P1 seed gap". |
| E1-10 | 6 | `backend/scripts/seed_identity_roles.py:228–260` | `BASELINE_ROLES` seeds exactly **three** roles: `super_admin` (system, 92 codes), `School Admin` (non-system, 92 codes), `Teacher` (non-system, **6** codes: `students.view`, `students.update`, `teachers.view`, `attendance.view`, `teaching.view`, `teaching.update`). |
| E1-11 | 6 | `AUTH_STAKEHOLDERS.md` | Enumerates **11** stakeholder types — a third, larger and differently-shaped set. |
| E1-12 | 6 | code | `PermissionCode` is a pattern-validated `family.action` with **no whitelist**, and (ratified decision 5) roles are tenant-scoped by default with `null` tenant ⇒ system/global. Per-school role definition is therefore **already structurally possible** without any schema change. |

### D-1 CONFLICTS

| ID | Conflict | Sources | Class |
|---|---|---|---|
| C-D1-A | **Three mutually inconsistent role models coexist**: 4 org positions (E1-1, priority 1) vs 11 stakeholder types (E1-11, priority 6) vs 3 seeded roles (E1-10, priority 6). | chat vs `AUTH_STAKEHOLDERS.md` vs seed | `CONFLICT` |
| C-D1-B | **`School Admin` is implemented but sourceless.** The primary source's top position is **Director (School Owner)**; `School Admin` exists only in technical illustrations (E1-4). The seeded `School Admin` holds all 92 codes, i.e. it is a full-tenant superuser, whereas the chat's Director has *approval* authority, not necessarily all operational authority. | E1-1/E1-4 vs E1-10 | `CONFLICT` (with `WRONG_MODEL` risk) |
| C-D1-C | **Cashier: role or function?** FIN-000 §3 names Cashier the *primary* Finance actor (E1-7, E1-8), but the primary source splits exactly those duties across two other positions — Receptionist takes student payments and الفكة, Financial Officer takes the cash box, expenses and payroll (E1-1, E1-2). No third cash position exists in the org chart. | FIN-000 §3 vs chat org model | `CONFLICT` |
| C-D1-D | **Manager vs Accountant.** The chat equates `Manager = Financial Officer = Comptable` (one position). Product Truth and the work-queue design treat "Manager" as an *approver* persona (group recommendations, compensation approvals) and "Accountant" as a separate queue owner. Whether this is one position or two is not stated anywhere. | chat vs Product Truth / work-queue design | `UNKNOWN` |
| C-D1-E | The seed's own module docstring (lines 20–30) claims "super_admin — 27 canonical codes / School Admin — 55 / Teacher — 8" and that `AUTHORIZED_UNASSIGNED_CODES` holds `admission.decide`. All four figures are stale against the live constants (92 / 92 / 6 / `[]`). Documentation-only, no behavioural effect. | seed docstring vs seed constants | `CONFLICT` (stale doc — see §7 Correction 3) |

### D-1 OPTIONS

- **Option D1-A — Ratify the four org positions.** Canonical roles = `Director`, `Manager (Financial Officer)`, `Receptionist`, `Teacher`. `School Admin` is renamed to `Director` or retired. "Cashier" is treated as a **function**, split as E1-2 specifies, not as a role.
- **Option D1-B — Four positions plus Cashier.** As D1-A, but `Cashier` is seeded as a fifth role, honouring FIN-000 §3 literally. Requires deciding what Cashier holds that Receptionist does not.
- **Option D1-C — Platform baseline stays minimal; roles are a school responsibility.** Keep the 3 seeded roles as a bootstrap set, publish the four positions as *documentation-only templates*, and let each school assemble roles from the 92-code vocabulary via role management UI.
- **Option D1-D — Seed the four positions as editable per-tenant templates.** Roles are created per tenant at provisioning from a template set, then freely editable by the school; `School Admin` is retained only as a platform-support alias, not a school-facing role.

| Dimension | D1-A (4 positions) | D1-B (4 + Cashier) | D1-C (school-defined) | D1-D (editable templates) |
|---|---|---|---|---|
| Backend | Seed constant rewritten; role-name change path needed | As A, plus a fifth code set to define | None | Provisioning must create roles per tenant (new step) |
| API | None (no endpoint keys on role names) | None | Role-management endpoints become mandatory (audit: coverage unverified) | Same as C, plus template endpoint |
| Frontend | Role labels in Users screens change | As A | Role-editor UI becomes a V1 requirement | Role-editor UI + template picker |
| Database | No schema change; **data migration for existing `School Admin` assignments** | Same as A | None | None (rows only) |
| RBAC | Unchanged mechanism; only role→code mapping changes | Unchanged mechanism | Unchanged mechanism; per-school drift becomes possible | Unchanged mechanism; drift possible after edit |
| Navigation | Unchanged (nav is permission-derived) — except the one `super_admin` gate | Unchanged | Unchanged | Unchanged |
| Teacher | `Teacher` role kept as-is (6 codes) | Kept | Not guaranteed to exist by name — D-2/D-3 must not key on the name | Exists per tenant, name may be edited |
| Reception | `Receptionist` becomes a real seeded role (today: none) | Same, minus the payments overlap given to Cashier | Reception workspace cannot assume a role exists | Exists per tenant |
| Finance | Financial Officer covers cash box / expenses / payroll | Split of duties must be specified or the two roles overlap | Finance persona hand-assembled per school (audit: current pain) | Covered, editable |
| Operations Center | Queue personas map 1:1 onto the four positions | Fifth queue to define | Queue personas cannot be predefined at all | Maps 1:1 initially, drifts after edits |

### D-1 RECOMMENDATION

**Recommended: D1-A**, with "Cashier" recorded explicitly as a *function* rather than a role.

Reasoning: the only priority-1 evidence that describes the school as an organisation names **exactly four positions** (E1-1) and then splits every cash duty across two of them (E1-2), which is a direct answer to `GC-11` — a separate Cashier position does not exist in the owner's own org chart. D1-A is also the only option that removes `School Admin`, the one implemented role with **no provenance in any priority-1…5 source** (C-D1-B). D1-C is defensible on flexibility grounds but converts role management from an admin convenience into a V1 blocker and makes every downstream workspace decision (D-4) unpredictable, since no role name can be relied upon.

Two consequences the owner should weigh before choosing D1-A: renaming `School Admin` is a **data** operation on existing role assignments, not just a seed edit; and D1-A leaves `C-D1-D` (Manager vs Accountant) open — it must be answered as part of the same ruling.

This is a recommendation only. It has no authority and nothing is implemented on it.

### D-1 OWNER DECISION REQUIRED

- **Q1-a** — Is the canonical role set the four org positions (Director, Manager/Financial Officer, Receptionist, Teacher), or something else? Name the exact set.
- **Q1-b** — Is `Cashier` a role, or a function performed by Receptionist + Financial Officer per E1-2?
- **Q1-c** — What becomes of `School Admin`: renamed to Director, retained as a platform-support role, or retired? If renamed, is a data migration of existing assignments authorized (that authorization is **not** requested by this pack)?
- **Q1-d** — Are `Manager` and `Accountant` one position or two (C-D1-D)?
- **Q1-e** — Platform-seeded roles, school-defined roles, or seeded-but-editable templates?

---

## D-2 — THE IDENTITY PRINCIPAL → TEACHER RELATIONSHIP

**Governance IDs:** none yet. Related: `T-6`, `S-4`, `ACT-08`, ADR-020 (cross-BC ownership), ADR-041 RT-4.
**Question:** How does an authenticated Identity principal resolve to a `Teacher` record — and which bounded context owns that link?
**Status:** `NOT_DECIDED`; implementation state is `MISSING by construction` (a held boundary, not an oversight).

### D-2 EVIDENCE

| ID | Priority | Source | Evidence |
|---|---|---|---|
| E2-1 | 1 | chat `@11681100–11684000` | The account lifecycle as designed: `Person ↓ Admission / HR ↓ Create User ↓ Assign Role ↓ Activate Account ↓ First Login ↓ Use System ↓ Role Change (Optional) ↓ Deactivate ↓ Archive`. The **User is created from a Person** — a person-first model. |
| E2-2 | 2 | ratified 10 decisions, chat `@14951200`+ (restated `@16557132`) | Decision 3: "Multi-tenancy per user — YES, **Option B**: global `User`, membership only via `RoleAssignment(User × Tenant × Role)`; **cross-school via `person_id`**. Email globally unique — supersedes ID-001 D10/R6." So `person_id`'s **ratified purpose is cross-school person identity**. No source states it is the teacher-domain link. |
| E2-3 | 1 | chat, six proposed Identity decisions | Proposed under "إذا اتفقنا على هذه القرارات": (1) one account per person — recommend NO multiple accounts; (2) multiple roles per account — YES; (3) permissions only via roles, rare exceptions; (4) **a single login portal for student / parent / teacher** — YES; (5) audit-log every sensitive operation; (6) no user deletion — disable + archive. Both (1) and (4) presuppose a person concept spanning domains. **Owner assent to these six was not found in what was read** → they are `UNKNOWN`, not ratified. |
| E2-4 | 5 | `EDUNOVA_SCHEDULE_INTERIM_IMPLEMENTATION_REPORT.md` §5 "DEFECT 3 — TEACHER IDENTITY (BOUNDARY HELD)" | `teachers.user_id` is the **legacy anchor FK**; "The two identifier spaces are **disjoint**"; "**Decision: no principal → teacher relationship is manufactured. No default is** …"; the implementation "does not infer teacher identity". The absence is deliberate and previously recorded. |
| E2-5 | 6 | code (audit §) | `identity_users.person_id` exists but is **never populated at provisioning** and is **not exposed on `/users/me`**. The `Teacher` aggregate carries no Identity principal reference. |
| E2-6 | 5 | `EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` ACT-08 `:542–559` | "**Objective** Default a teacher's schedule view to their own lessons…"; "**Owner decisions required: None.**"; "**Backend changes: None.** `GET /lessons?teacher_id=` already exists"; "**Frontend changes** `frontend/src/screens/Schedule.tsx` — when the current principal **is a teacher**, default the filter to **their own id**"; "**Non-goals** Does not create a Teacher workspace… blocked by GOV-07." |
| E2-7 | 4 | ADR-041 RT-4 | The legacy `users` table retains an anchor row with the sentinel hash `!legacy-auth-disabled` — the legacy authentication path is deliberately dead. `teachers.user_id` points into that table. |
| E2-8 | 4 | ADR-027 §10 | Authorization is claims-only with **zero Identity lookups per request**; TECH-003 fixes a login-time claim snapshot. Any per-request resolution of principal→teacher must not violate this. |

### D-2 CONFLICTS

| ID | Conflict | Sources | Class |
|---|---|---|---|
| C-D2-A | **ACT-08 declares "Owner decisions required: None"** while its only stated change ("when the current principal is a teacher, default the filter to their own id") is **unimplementable** without the relationship this decision is about. The act is in fact blocked on D-2. | ACT-08 (E2-6) vs Schedule report §5 (E2-4) vs code (E2-5) | `CONFLICT` |
| C-D2-B | `person_id`'s ratified purpose is **cross-school identity** (E2-2). Reusing it as the teacher link is a scope extension no source authorizes — and also no source forbids. | E2-2 vs candidate design | `UNKNOWN` |
| C-D2-C | `teachers.user_id` already looks like the link, but it references the **frozen legacy** `users` table (E2-7). Populating or reading it as an identity link would revive a path ADR-041 deliberately killed. | E2-4/E2-7 vs the obvious-looking shortcut | `WRONG_MODEL` |
| C-D2-D | Teacher-facing product intent (T-6, ACT-08, the work-queue Teacher persona, "single login portal" E2-3 #4) consistently assumes teachers **log in**; yet the Attendance Actor decision removed attendance recording from teachers ("وليس الحضور حسب قراراتنا السابقة", E1-1), which was the strongest reason for a teacher to log in. Whether teachers are principals at all in V1 is unstated. | chat product intent vs Attendance Actor decision | `NOT_DECIDED` |

### D-2 OPTIONS

- **Option D2-A — Person-first (the designed model).** Introduce/populate a `Person` reference and resolve `Principal → Person → Teacher`. Matches E2-1 and reuses `person_id` (E2-2).
- **Option D2-B — Direct link owned by Teaching.** Add a nullable `teachers.identity_user_id`; Teaching BC owns the mapping and exposes "the teacher for this principal".
- **Option D2-C — Claim-based mapping owned by Identity.** Identity holds a principal→teacher mapping and emits a `teacher_id` claim in the login snapshot; no per-request lookup, consistent with E2-8.
- **Option D2-D — Do not create the relationship.** Teachers remain non-principals in V1. ACT-08, T-6 enforcement, and any Teacher workspace are formally dropped or deferred.

| Dimension | D2-A (Person-first) | D2-B (Teaching FK) | D2-C (claim + mapping) | D2-D (no link) |
|---|---|---|---|---|
| Backend | New/expanded Person concept; provisioning rewritten; cross-BC read path | Teaching repository gains a lookup; provisioning writes the FK | Identity gains a mapping table + claim assembly | None |
| API | `/users/me` exposes `person_id`; a resolver endpoint or embedded claim | `/users/me` or a Teaching endpoint returns `teacher_id` | `teacher_id` arrives in the token; no new endpoint | None |
| Frontend | Reads teacher id from `/users/me` | Reads teacher id from a Teaching call | Reads it from the decoded token/session | Cannot know; teacher features stay generic |
| Database | Migration: populate `person_id`, possibly a `persons` table | Migration: one nullable FK + backfill | Migration: mapping table | None |
| RBAC | Unchanged (still permission-driven); scope becomes *possible* | Unchanged | Unchanged; claim size grows slightly | Unchanged |
| Navigation | Enables a Teacher workspace (subject to D-4) | Same | Same | No Teacher workspace |
| Teacher | Full self-service becomes possible | Same | Same | Teacher remains a managed record, not a user |
| Reception | Unaffected | Unaffected | Unaffected | Reception keeps recording on teachers' behalf |
| Finance | Unaffected (payroll still keyed on `Teacher`) | Unaffected | Unaffected | Unaffected |
| Operations Center | Teacher queue addressable | Addressable | Addressable | Teacher queue impossible |

### D-2 RECOMMENDATION

**Recommended: D2-C layered on a single stored mapping** — store the link once (either as `person_id` per D2-A or a dedicated mapping per D2-C), then **snapshot `teacher_id` into the login claims**. Reasoning: it is the only option that satisfies ADR-027 §10 / TECH-003 (zero Identity lookups per request, login-time snapshot) without adding a cross-BC read on the hot path, and it does not touch the frozen legacy `teachers.user_id` column (C-D2-C). D2-A is the *designed* end state per E2-1 and should be recorded as the target; D2-C is the smallest step that does not contradict it.

Two points the owner must settle that this pack cannot: **which bounded context owns the mapping** (an ADR-020 cross-BC ownership question), and whether `person_id` may be extended beyond its ratified cross-school purpose (C-D2-B). If the answer to Q2-a is D2-D, then ACT-08 must be rewritten, because its "Owner decisions required: None" is then false in the opposite direction.

**No relationship is created by this pack.** Nothing was added to any schema, seed, or model.

### D-2 OWNER DECISION REQUIRED

- **Q2-a** — Do teachers log in at all in V1? (If no, D2-D and ACT-08 is withdrawn.)
- **Q2-b** — Which model: Person-first (D2-A), Teaching-owned FK (D2-B), or Identity-owned mapping + claim (D2-C)?
- **Q2-c** — Which bounded context owns the mapping, and is a cross-BC read authorized (ADR-020)?
- **Q2-d** — May `person_id` be used for this, given its ratified purpose is cross-school identity (E2-2)?
- **Q2-e** — Is `teachers.user_id` confirmed dead for this purpose (ADR-041 RT-4), or is repurposing it authorized?

---

## D-3 — THE DATA SCOPE MODEL (AND SALARY VISIBILITY)

**Governance IDs:** `GD-6` (salary visibility) · `T-6` · `T-8` · `S-4` · `R-7`
**Question:** Is "own data only" (teacher → own lessons/groups, parent → own children) an **authorization boundary** enforced server-side, or a **UX default**? And is compensation a distinct permission?
**Status:** `CONFLICT` (three-way) on the scope mechanism; `NOT_DECIDED` on salary visibility, **with a live defect already in production code**.

### D-3 EVIDENCE

| ID | Priority | Source | Evidence |
|---|---|---|---|
| E3-1 | 1 | chat, discovery questionnaire | "Permission Model Granularity — Module / Action / Resource / **Scope**: School / Campus / Academic Year / Department / **Student Group**". The answer table then records "Permissions ✓ Complete — Module + Action + Resource + **Scope** granularity" and "Role Management ✓ Complete — Multiple roles, temporary, inherited, delegated, default roles". **Scope was designed as a first-class permission dimension.** |
| E3-2 | 1 | chat, per-role capability lists | Possessive phrasing throughout: Teacher — "رؤية **مجموعاته** … الاطلاع على **جدوله**"; Parent — "رؤية **أبنائه فقط**"; Receptionist — "**ولا يستطيع رؤية الرواتب**". |
| E3-3 | 1 | chat (negative evidence) | Searches for `Data Scope` and `Row Level` in the full decode return **0 hits**. The scope *requirement* exists; a scope *enforcement mechanism* was never specified. |
| E3-4 | 3 | Product Truth `:416` | `T-6 | Teacher sees only their own lessons and groups | **DECIDED** (intent) / **MISSING** | GET /lessons?teacher_id= already exists; no default filter`. |
| E3-5 | 3 | Product Truth `:429` | `S-4 | Teacher default filter "my lessons" | **MISSING (UX only)** | No backend needed`. The ratified classification is **UX**. |
| E3-6 | 3 | Product Truth `:418`, `:734` | `T-8 | teachers.salary is visible to any holder of teachers.view — and Teacher holds teachers.view | **DEFECT + NOT_DECIDED (GD-6)**`; `R-7` — salary visibility as a distinct permission `NOT_DECIDED (GD-6)` + live defect. The defect site is `frontend/src/screens/TeacherDetail.tsx:120`. |
| E3-7 | 3 | Product Truth `:1290` | `GD-6 — salary visibility | Who may read compensation`. |
| E3-8 | 5 | Finance deep audit `:544–545` | The Receptionist and Cashier UX rows **both** explicitly exclude "teacher salary" / "payroll" — independent corroboration of E3-2. |
| E3-9 | 6 | code | Effective permissions = a flat `frozenset` **union** across active `RoleAssignment`s (`RepositoryEffectivePermissionProvider`): **no deny, no precedence, no scope**. Repository isolation is **tenant-level only** (ID-008A F4). `students.view` and `teachers.view` are unscoped. |
| E3-10 | 6 | seed | The `Teacher` baseline role holds `teachers.view` (E1-10) — which is exactly what makes T-8 exploitable by the persona least intended to have it. |

### D-3 CONFLICTS

| ID | Conflict | Sources | Class |
|---|---|---|---|
| C-D3-A | **Three-way on the scope mechanism**: designed as a first-class permission dimension (E3-1, priority 1) vs ratified as **UX-only, "no backend needed"** (E3-5, priority 3) vs **entirely absent** in code (E3-9, priority 6). | chat vs Product Truth vs code | `CONFLICT` |
| C-D3-B | **T-6 vs S-4 describe different security properties.** "Teacher **sees only** their own lessons" (E3-4) is exclusive — an authorization boundary. "Teacher **default filter**" (E3-5) is a changeable default the teacher can clear. Both are ratified, in the same document. | Product Truth `:416` vs `:429` | `CONFLICT` |
| C-D3-C | **Seed vs every documented persona on salary.** Every persona description excludes salary (E3-2, E3-8), yet the seeded `Teacher` role holds `teachers.view`, which the UI treats as sufficient to render salary (E3-6, E3-10). | seed + UI vs chat + Product Truth + Finance audit | live `DEFECT`, decision `NOT_DECIDED` |
| C-D3-D | The designed scope levels (Campus, Academic Year, Department — E3-1) have **no counterpart anywhere** in the product: no campus, no department concept was found. Scoping to them cannot be specified today. | E3-1 vs product surface | `UNKNOWN` |

### D-3 OPTIONS

Options A/B/C are mutually exclusive answers to the *scope mechanism*. **Option D is orthogonal** — it addresses `T-8`/`GD-6` only and can be combined with any of A/B/C.

- **Option D3-A — UX default only.** Ratify S-4 as written: the schedule defaults to "my lessons", the teacher may clear it, no server enforcement. T-6 is re-worded from "sees only" to "sees by default".
- **Option D3-B — Server-enforced scope for the decided cases only.** Handlers filter to the principal's own rows unless the principal holds a broader permission (e.g. `lessons.view.all`). Applies to teacher→lessons and parent→children. **Requires D-2.**
- **Option D3-C — General scope dimension.** Implement scope as designed in E3-1 (`PermissionCode` + scope, scope in the claim snapshot, scope-aware `require_*` factories). Largest change; touches the frozen core permission model.
- **Option D3-D — Split the sensitive field (answers GD-6).** Introduce a distinct compensation permission (e.g. `teachers.compensation.view`), remove salary from what `teachers.view` grants, and gate `TeacherDetail.tsx:120` on it.

| Dimension | D3-A (UX default) | D3-B (targeted enforcement) | D3-C (general scope) | D3-D (compensation permission) |
|---|---|---|---|---|
| Backend | None | Query filters in the affected handlers; a broader-permission escape hatch | `PermissionCode`, provider, all `require_*` factories, claim assembly | One new code; salary excluded from the `teachers.view` response or split into a sub-resource |
| API | None | Response sets narrow for scoped principals — a **behaviour change** for existing clients | Claim shape changes; every guarded endpoint re-specified | Salary field becomes conditional |
| Frontend | Default filter value in `Schedule.tsx` | Must handle "fewer rows than before" without treating it as an error | Scope-aware UI everywhere | `TeacherDetail.tsx:120` gated; salary hidden without the code |
| Database | None | None | Possibly a scope table / scope column on assignments | None |
| RBAC | Unchanged | Unchanged mechanism, new filter layer beside it | **Core model change** — the permission model is currently frozen | Additive; mechanism unchanged |
| Navigation | Unchanged | Unchanged | Unchanged | Unchanged |
| Teacher | Can still see all lessons by clearing the filter | Genuinely cannot see others' lessons | Same, plus group/student scoping | Teacher can no longer read salaries |
| Reception | Unaffected | Unaffected (holds broader codes) | Must be granted explicit school scope | Reception loses salary visibility — matches E3-8 |
| Finance | Unaffected | Unaffected | Scope interacts with AR-only boundary (ADR-035) | Payroll visibility becomes explicit rather than incidental |
| Operations Center | Unaffected | Queue items would inherit scope | Queue visibility becomes scope-driven as well as permission-driven | Compensation-approval items gated on the new code |

### D-3 RECOMMENDATION

**Recommended: D3-D now, D3-B after D-2, D3-C deferred.**

Reasoning: `D3-D` is the only part of D-3 where every source agrees on the *answer* and only the *mechanism* is unrecorded — the chat, Product Truth, the UX reconstruction and the Finance audit all state that non-payroll personas must not see salaries (E3-2, E3-8), and the code contradicts all four (C-D3-C). It is a live defect, it is remediation priority 2 in the Finance audit, and it is additive. `D3-B` answers C-D3-B honestly for the two cases the owner actually decided, and cannot proceed before D-2. `D3-C` implements a requirement (E3-1) whose enforcement mechanism has **0 specified hits** (E3-3) and whose scope levels have no product counterpart (C-D3-D) — changing the frozen permission model for that is disproportionate until a second real scope case exists.

The owner must still choose between the T-6 and S-4 readings (C-D3-B); they are not both satisfiable.

### D-3 OWNER DECISION REQUIRED

- **Q3-a** — Is "teacher sees only their own lessons" an **authorization boundary** (T-6) or a **UX default** (S-4)? One of the two ratified lines must be amended.
- **Q3-b** — Is a general scope dimension (School / Campus / Academic Year / Department / Group) in scope for V1, deferred, or abandoned?
- **Q3-c** — **GD-6:** who may read compensation? Is a distinct compensation permission authorized, and does the `Teacher` role keep `teachers.view` afterwards?
- **Q3-d** — Is the `TeacherDetail.tsx:120` defect authorized to be fixed **before** GD-6 is ruled (e.g. hide the field pending the ruling), or must it stay as-is?
- **Q3-e** — Does parent → own children follow the same mechanism as teacher → own lessons, or a different one?

---

## D-4 — MULTI-ROLE RESOLUTION: WORKSPACE SELECTION VS PERMISSION UNION

**Governance IDs:** none yet. Related: ratified Identity decisions 7 and 9 (tenant switching), `PT-C2`.
**Question:** When a principal holds more than one role, what does the system present after login — a workspace choice, or one adaptive surface over the union of permissions? And **is there any precedence between roles or permissions?**
**Status:** `CONFLICT` on the landing model. Precedence: **`NOT_DECIDED` — no source states any precedence or deny rule.**

### D-4 EVIDENCE

| ID | Priority | Source | Evidence |
|---|---|---|---|
| E4-1 | 1 | chat | "إذا كان للمستخدم أكثر من دور — مثال: الأستاذ أحمد هو أيضًا ولي أمر. عند الدخول: `Choose Workspace ○ Teacher ○ Parent` **أو يمكن للنظام دمج الصلاحيات إذا كان ذلك مناسبًا**." Both designs are offered in a single passage and the choice is left open. |
| E4-2 | 1 | chat, later passage | "المستخدم قد يمتلك أكثر من دور… وعند الدخول، يحسب النظام **جميع الصلاحيات** الناتجة عن هذه الأدوار" — the **union** model, stated without a workspace step. |
| E4-3 | 1 | chat, role-directed dashboards | "النظام يوجه المستخدم حسب **دوره**", with `Login ↓ Dashboard حسب الدور` and per-role content: Teacher (Today's Classes, Attendance, Assessments, Schedule), Parent (Children, Payments, Attendance, Results), Accountant (Payments, Receipts, Outstanding, Balances, Cash Session). Elsewhere a Teacher Dashboard (Today's Session, Current Lesson, Homework, Students needing attention, Unit Progress, Next Workflow Step) is contrasted with a Director Dashboard (All Groups Progress %, Delayed Groups, Teacher Performance, Program Completion, Upcoming Unit Tests). |
| E4-4 | 1 | chat, Operations Center region `@12050200–12053600` | Visibility is framed **حسب صلاحياته**, not حسب دوره: "Permission: Approve Group Creation … إذا لم تكن عندي هذه الصلاحية... **لن تظهر لي هذه المهمة أصلاً**". |
| E4-5 | 2 | ratified decisions 7 & 9 | Tenant context is **explicitly chosen** and switching **re-issues the JWT** (`POST /api/v1/tenants/switch`, ADR-027 §7 option C); the current tenant is "selected from active role assignments". The ratified precedent for an explicit "choose your context" step exists — but it is for **tenant**, not for **role**. |
| E4-6 | 6 | code | The **union is implemented** (`RepositoryEffectivePermissionProvider`, flat `frozenset`, no deny, no precedence). There is **no workspace system at all**: every principal lands on `/dashboard`; `RequireAuth` checks authentication only; the entire frontend contains **5** role-name references, all of them the by-design `super_admin` navigation gate. Navigation is otherwise permission-derived. |
| E4-7 | 6 | code | 234 `require_*` call sites across 26 files; **0** role-name gates in business logic. The "no `if role == "Teacher"`" property the target architecture demands is **currently satisfied** and would be put at risk by any role-keyed landing logic. |
| E4-8 | — | all sources | **No source anywhere states a precedence order between roles, a deny rule, or a conflict-resolution rule for overlapping permissions.** Per the mandate this is recorded as `NOT_DECIDED` and **not** supplied from general practice. |

### D-4 CONFLICTS

| ID | Conflict | Sources | Class |
|---|---|---|---|
| C-D4-A | **"Dashboard حسب الدور" vs "حسب صلاحياته".** The earlier design routes by **role** (E4-3); the later Operations Center design gates by **permission** (E4-4). The code implements neither routing nor role gating, only permission-derived navigation (E4-6). | chat early vs chat later vs code | `CONFLICT` |
| C-D4-B | **Choose Workspace vs permission union — same source, unresolved** (E4-1 offers both; E4-2 states only the union). The union is what shipped. | chat vs chat | `CONFLICT` |
| C-D4-C | **Precedence does not exist anywhere.** Options that require ranking roles (e.g. "land on the highest role's dashboard") are therefore unimplementable without a new owner decision. | E4-8 | `NOT_DECIDED` |
| C-D4-D | A **workspace is not an authorization mechanism** (§0.3), yet "Choose Workspace" is easy to read as one. Nothing in E4-1 says entering a workspace *reduces* permissions; nothing says it does not. | E4-1 | `UNKNOWN` |

### D-4 OPTIONS

- **Option D4-A — Union only, no workspace concept.** One adaptive dashboard whose sections are permission-gated. Extends the current state; nothing new is introduced.
- **Option D4-B — Union for authorization + workspace as a pure navigation layer.** The effective permission set is always the union (unchanged). A "workspace" is a saved presentation choice — a landing route and a filtered navigation set — that **never** alters what the principal is authorized to do.
- **Option D4-C — Workspace as an authorization scope.** Entering a workspace narrows the active permission set; a workspace claim is added to the token. Requires precedence/deny rules (C-D4-C) and contradicts the ratified union.
- **Option D4-D — Role-directed landing, no switcher.** The system picks the landing route from the principal's highest-priority role (E4-3). **Blocked**: requires a precedence rule that does not exist.

| Dimension | D4-A (union only) | D4-B (union + nav workspace) | D4-C (workspace as scope) | D4-D (role-directed landing) |
|---|---|---|---|---|
| Backend | None | None required; optionally persist a preference | Claim assembly, provider, and every guard change | Needs a role-priority rule (undecided) |
| API | None | Optional `PATCH /users/me/preferences` | Token shape changes; switch endpoint analogous to tenant switch | None, or a landing hint on `/users/me` |
| Frontend | Dashboard composed of permission-gated sections | Workspace picker + per-workspace routes and nav sets | As B **plus** re-authorization on switch | Landing redirect keyed on role name |
| Database | None | One preference column (or none, client-side) | Possibly workspace definitions | None |
| RBAC | Unchanged | **Unchanged — the key property** | Core change; introduces narrowing, needs deny/precedence | Unchanged mechanism, but role names re-enter logic |
| Navigation | Single `/dashboard`, sections appear/disappear | Multiple landing routes; nav scoped per workspace | As B, plus permissions differ per workspace | Multiple landing routes, chosen for the user |
| Teacher | Teacher sees a generic dashboard with teacher sections | Teacher workspace becomes possible (needs **D-2**) | Same, but teacher permissions shrink inside it | Teacher landing chosen automatically (needs D-2) |
| Reception | Reception sections on the shared dashboard | Reception workspace (audit: currently MISSING) | Same, narrowed | Reception landing |
| Finance | Finance sections gated by finance codes | Finance workspace; pairs with the D-1 Cashier ruling | Same, narrowed | Finance landing |
| Operations Center | Queue would be one dashboard section | Queue is the natural workspace home — matches E4-4 | Queue visibility becomes workspace-dependent | Queue per role |

### D-4 RECOMMENDATION

**Recommended: D4-B.**

Reasoning: it is the only option that honours **both** primary-source designs without contradicting either — the union stays the authorization model (E4-2, already ratified and implemented), while "Choose Workspace" (E4-1) is delivered as navigation. It preserves the property the audit confirmed as the system's genuine strength (E4-7: 234 permission checks, zero role gates in business logic), it needs **no precedence rule**, so it is the only workspace-bearing option not blocked by C-D4-C, and it directly fills the audit's largest structural gap — there is no workspace system at all today. E4-5 supplies the ratified precedent for an explicit context-selection step, so the interaction pattern is not novel to the product.

`D4-C` should be rejected on the specific ground stated in §0.3 — it converts a presentation concept into an authorization mechanism and would require inventing deny/precedence semantics. `D4-D` cannot be chosen today at all.

Caveats: D4-B still needs **D-1** (which workspaces exist) and, for a Teacher workspace, **D-2**. A workspace switcher is also *not* a Teacher workspace: the Teacher workspace content ("Teacher's day") is recorded MISSING and is Operations-Center-adjacent, hence entangled with **D-5**.

### D-4 OWNER DECISION REQUIRED

- **Q4-a** — Workspaces: none (D4-A), navigation-only (D4-B), or authorization-bearing (D4-C)?
- **Q4-b** — On login with multiple roles: land on one adaptive surface, or present a choice?
- **Q4-c** — **Is there any precedence or deny rule between roles/permissions?** Currently `NOT_DECIDED`. If the answer is "no precedence, union only", say so explicitly so D4-D can be formally closed.
- **Q4-d** — If workspaces exist, is the selection persisted per principal, and may a principal be pinned to a default workspace?
- **Q4-e** — Does the existing `super_admin` navigation gate (the only role-name check in the frontend) stay, or does it become permission-driven too?

---

## D-5 — THE OPERATIONS CENTER / WORK QUEUE

**Governance IDs:** `GOV-07` (authorization to open) · `OD-5` (authorization withheld) · `PT-C2` (the conflict record)
**Question:** Is the Operations Center **authorized for V1**, **deferred with a target release**, or **abandoned**?
**Status:** `NOT_DECIDED`, and explicitly **reserved to the owner** — `GOV-07` states no governance act may take this decision in the meantime. This pack therefore does **not** open it.

### D-5 EVIDENCE

| ID | Priority | Source | Evidence |
|---|---|---|---|
| E5-1 | 1 | chat `@12050200–12053600` | The full design. Premise: "كل مستخدم يدخل إلى النظام لا يرى Dashboard مليئة بالأرقام... بل يرى: > **ماذا يجب أن أفعل الآن؟**". Four persona queues with concrete examples — **Receptionist**: call Ahmed's guardian at 09:00; 11 preliminary registrations for Beehive Starter → recommend opening a new group; confirm Sarah's enrollment in G-102; a registration missing a phone number; call Mohamed's guardian Thursday. **Director**: approve opening a new group; split G-201; merge G-110 with G-115; raise teacher Ahmed's wage to 450 DZD from 1 October; approve a bonus for teacher Mohamed. **Accountant**: pay 5 teachers' wages; review two expenses; a student hasn't completed payment; review today's cash box. **Teacher**: record attendance for Group A; enter Quiz results; submit lesson report; complete Teaching Progress. Per-task attributes: الأولوية / السبب / الموعد / زر تم الإنجاز. |
| E5-2 | 1 | chat, same region | Lifecycle `NEW → ASSIGNED → IN_PROGRESS → COMPLETED → VERIFIED → CLOSED`. Event-driven generation: `RegistrationConfirmed → Task "أضف الطالب إلى المجموعة"`, `TeacherAbsent → "عيّن أستاذًا بديلاً"`, `PaymentOverdue → "اتصل بولي الأمر"`, under the principle "**Domain Events تولّد Work Items**". A proposed **Operations BC** containing Work Item / Queue / Assignment / Priority / Due Date / Completion / Verification / Comments. Provenance feature "**لماذا ظهرت هذه المهمة؟**" (reason, creating service, date). Proposed manifesto principle "**Every meaningful business event may produce actionable work.**" |
| E5-3 | 1 | chat, same region | Visibility is **permission-driven**: "Permission: Approve Group Creation … إذا لم تكن عندي هذه الصلاحية... لن تظهر لي هذه المهمة أصلاً" — the same evidence as E4-4. |
| E5-4 | 1 | chat, placement | "لن يكون Domain مستقلًا… بل سيكون **Cross-Cutting Operational Platform**", depending on Domain Events, Permissions, Workflow Engine, Notification, Decision Intelligence. Layering `Users → Operations Center → …` and `Operations Center ↓ Work Queue ↓ Assignments ↓ Completion ↓ Verification`; "Operations Center (Execution) • Work Queue • Tasks • Reminders • Assignments • Approvals • Daily Work" sits above "Decision Intelligence (Analysis)". An epic list records "Business Operations يشمل: Finance / Identity / Permissions / API / Frontend / **Operations Center** — Deliverable **EduNova v1 Pilot**". |
| E5-5 | 1 | chat, owner assent | "**فكرة عبقرية اعجبتني كتيرا**"; the capability is renamed **Operations Center**; declared "**مشروعًا استراتيجيًا داخل EduNova، وليس مجرد Dashboard**". |
| E5-6 | 3 | Product Truth `:763–764` (PT-C2) | Position A: the work queue is "the product's identity"; a follow-up document was planned — "**ADR-023 — Operational Work Management (192,206)**". Position B: "No ADR-023 exists in the ERP (the ADR sequence runs 025–045…). No governance document. No `work_item`, `work queue` or `operations center` symbol anywhere in `backend/app` or `frontend/src`. No table". |
| E5-7 | 3 | Product Truth `:768` | The three framed options: "(a) authorize the ADR-023 that was planned…; (b) formally record it as out of scope for V1 with a target release; (c) declare it abandoned. **Do not build any part of it before this ruling** — in particular, **do not add task lists to existing workspaces as an approximation**." |
| E5-8 | 3 | Product Truth `:770` | Scoping dependency: the Reception queue ≈ the Admission pipeline (blocked by `CR-A1`); the Manager queue ≈ group recommendations (`CR-A4`) + compensation approvals (`PT-C1`); the Accountant queue ≈ almost entirely `PT-C1`. "**It cannot be scoped before those rule.**" |
| E5-9 | 3 | Product Truth `:1505` (GOV-07) | "**Yes, and only the owner may open it.** OD-5 withheld authorization explicitly. **No governance act may take this decision in the meantime.**" |
| E5-10 | 3 | Product Truth `:1556` | "Locating ADR-023 resolves the **bibliographic** question (does the cited authority exist?) and **not the product question** (is the capability authorized, deferred, or abandoned?)." |
| E5-11 | 4 | `ADR_INDEX.md:14` | **`ADR-023 | Repository First Development (GOV-003) | ACCEPTED | 2026-07-30`.** The number is **already taken**. On-disk ADR files run 025–045; 020–024 exist as index-only records. In the chat, `ADR-023` is also separately cited in an Effective Dating / Temporal review context. |

### D-5 CONFLICTS

| ID | Conflict | Sources | Class |
|---|---|---|---|
| C-D5-A | **The epic list places the Operations Center inside the "EduNova v1 Pilot" deliverable** (E5-4) while `OD-5`/`GOV-07` explicitly withhold authorization (E5-9). A capability cannot be both a V1 deliverable and unauthorized. | chat epic list vs OD-5/GOV-07 | `CONFLICT` |
| C-D5-B | **ADR-023 number collision.** The planned "ADR-023 — Operational Work Management" was **never written**, and `ADR-023` is already occupied by *Repository First Development* (E5-11). The Identity reconstruction audit's statement that "ADR-023 does not exist in this repository" is imprecise: the *number* exists with a different subject. Authorizing the planned document requires a **new number** — the next free is **ADR-046** (025–045 on disk, 020–024 index-only). | audit + PT `:764` vs `ADR_INDEX.md:14` | `CONFLICT` → resolved as **Correction 1**, §7 |
| C-D5-C | **The chat's Teacher queue is already superseded.** E5-1's Teacher items lead with "record attendance for Group A", but the Attendance Actor decision moved attendance recording to Reception/Admission staff — stated in the same chat ("وليس الحضور حسب قراراتنا السابقة", E1-1) and ratified in ADR-032. Any future queue must not reinstate it. | chat E5-1 vs chat E1-1 / ADR-032 | `CONFLICT` (superseded by a later decision) |
| C-D5-D | The design depends on a **Workflow Engine**, **Notification**, and **Decision Intelligence** (E5-4), none of which were found in the product. The stated dependencies are themselves unbuilt. | E5-4 vs product surface | `UNKNOWN` |

### D-5 OPTIONS

These are exactly the three options Product Truth `:768` framed. Nothing is added, and **no queue items are invented** — every item quoted in E5-1 is from the primary source.

- **Option D5-A — Authorize.** Open `GOV-07`, write the Operational Work Management ADR under a **new number (ADR-046+)**, and sequence it after `CR-A1`, `CR-A4` and `PT-C1` rule, since E5-8 says it cannot be scoped before then.
- **Option D5-B — Defer with a target release.** Formally `OUT_OF_SCOPE` for V1 with a named target; the design record in the chat is preserved; the ADR is not written; the epic list is corrected to remove it from the V1 Pilot deliverable (C-D5-A).
- **Option D5-C — Abandon.** Record as not planned; remove the dangling references from Product Truth `PT-C2` and the UX reconstruction's W-items so no future act inherits a phantom dependency.
- **Explicit non-option** — a partial approximation (task lists bolted onto existing workspaces) is **forbidden** by E5-7 and is not offered here.

| Dimension | D5-A (authorize) | D5-B (defer) | D5-C (abandon) |
|---|---|---|---|
| Backend | New Operations BC or cross-cutting module; domain-event subscriptions across Admission/Finance/Teaching | None | None; remove references only |
| API | Work-item CRUD, assignment, completion, verification endpoints | None | None |
| Frontend | Queue becomes the primary landing surface — supersedes the D-4 dashboard question | None | None |
| Database | `work_item` and assignment tables; event-projection storage | None | None |
| RBAC | New permission family (approvals, verification); visibility strictly permission-driven per E5-3 | None | None |
| Navigation | The queue *is* the workspace home — interacts directly with **D-4** | Unchanged | Unchanged |
| Teacher | Teacher queue requires **D-2** and must exclude attendance recording (C-D5-C) | No teacher queue | No teacher queue |
| Reception | Requires the Admission pipeline — blocked by `CR-A1` (E5-8) | — | — |
| Finance | Requires compensation approvals — blocked by `PT-C1`; cash-box review sits beside the AR-only boundary (ADR-035) and refund-recording-only (ADR-040) | — | — |
| Operations Center | This *is* the Operations Center | Design preserved, unbuilt | Design retired |

### D-5 RECOMMENDATION

**Recommended: D5-B — defer with a named target release.**

Reasoning: `D5-A` cannot produce a buildable act today. E5-8 establishes that all three staff queues resolve into capabilities that are themselves unruled (`CR-A1`, `CR-A4`, `PT-C1`), and E5-4's stated dependencies — Workflow Engine, Notification, Decision Intelligence — do not exist (C-D5-D); authorizing now would open a governance track that immediately stalls. `D5-C` discards a design the owner assented to in the strongest terms recorded anywhere in the chat (E5-5, "فكرة عبقرية"; "مشروعًا استراتيجيًا") and would strand references in ratified documents. `D5-B` resolves `C-D5-A` (the V1-deliverable contradiction) at zero implementation cost and keeps the design recoverable.

Whichever option is chosen, two housekeeping consequences follow: the planned document needs a **new ADR number** (C-D5-B), and the chat's Teacher queue example must be re-derived rather than copied, because attendance recording was moved away from teachers (C-D5-C).

**`GOV-07` is not opened by this pack.** Only the owner may open it (E5-9).

### D-5 OWNER DECISION REQUIRED

- **Q5-a** — **GOV-07:** authorize, defer with a target release, or abandon?
- **Q5-b** — If authorized or deferred: confirm the new ADR number (ADR-046+), since ADR-023 is occupied by *Repository First Development*.
- **Q5-c** — Is the sequencing constraint accepted, i.e. that scoping waits on `CR-A1`, `CR-A4` and `PT-C1` (E5-8)?
- **Q5-d** — Is the epic list's placement of the Operations Center inside the "v1 Pilot" deliverable withdrawn (C-D5-A)?

---

## 6. CROSS-DECISION ANALYSIS

### 6.1 D-1 → D-2 (role set → principal/teacher relationship)

D-1 determines whether a role named `Teacher` reliably exists at all. Under **D1-C** (school-defined roles) no role name can be depended upon, which forces D-2 to be keyed on something other than a role name — and that is the correct outcome regardless of D-1: *a Teacher is not automatically an Identity Principal*, and a `Teacher` **role** on a principal is not evidence that the principal *is* a teacher (it is a permission bundle a receptionist could also be granted). So under every D-1 option, D-2 must resolve through an explicit link (D2-A/B/C) and never through `role == "Teacher"`. This is the concrete reason the mandate's "no `if role == \"Teacher\"`" rule and D-2 are the same requirement viewed from two sides.

Second-order effect: if D-1 retires `School Admin` and existing assignments are migrated, the migration touches the same `identity_role_assignments` rows that D-2's provisioning changes would touch. If both are authorized, they should be sequenced as one act, not two.

### 6.2 D-2 → Teacher scope (D-3)

Strictly gating: **no D-2 → no teacher scope, and no ACT-08.**

- `T-6` ("teacher sees only their own lessons") cannot be enforced server-side without knowing which teacher the caller is, so `D3-B` is unreachable while D-2 is unresolved.
- `S-4` / `ACT-08` cannot even set a **UX default** — "default the filter to their own id" requires the same id. ACT-08's "Owner decisions required: **None**" is therefore false (C-D2-A); its true dependency is Q2-a/Q2-b.
- Under **D2-D** (teachers are not principals), T-6 and S-4 are not merely MISSING but **moot**, and Product Truth's `T-6`/`S-4` rows need amending rather than implementing.
- `D3-D` (compensation permission) is the **only** part of D-3 that is *independent* of D-2 — it gates a field by permission, not by identity. That independence is why it is recommended first.

### 6.3 D-3 → Schedule / Attendance / Student 360

| Surface | Current behaviour | Effect of D3-A (UX) | Effect of D3-B (enforced) | Effect of D3-D (compensation) |
|---|---|---|---|---|
| **Schedule** | `GET /lessons?teacher_id=` exists; no default filter; any holder of the code sees all lessons | Default filter only; teacher may clear it and see everything | Teacher cannot retrieve others' lessons at all; ACT-08 becomes a backend change, contradicting its "Backend changes: None" | No effect |
| **Attendance** | Anchored to `learning_sessions` (ADR-032); teacher is **view-only** by the Attendance Actor decision | Teacher's session list defaults to their own sessions | Teacher can view attendance only for their own sessions — a real boundary, and the first place a scope leak would be user-visible | No effect |
| **Student 360** | `students.view` is unscoped — a teacher can read **every** student in the tenant | Unchanged (no filter is specified for students) | Requires deciding whether "own students" means students in the teacher's groups; that rule is **not stated in any source** → `NOT_DECIDED` | No effect |
| **Teacher detail** | `TeacherDetail.tsx:120` renders salary for any `teachers.view` holder | Unchanged — the defect survives | Unchanged — scope does not fix a field-level leak | **Fixes it**; Reception and Teacher both lose salary visibility, matching every persona description |

The last row is the load-bearing observation: **scope and field-level sensitivity are different problems.** Implementing D3-B would not close T-8, and implementing D3-D would not deliver T-6. Choosing only one and declaring the other solved would be a defect.

### 6.4 D-4 → Navigation / workspace selection

Today navigation is derived from effective permissions, with exactly one role-name gate (`super_admin`) and a single landing route `/dashboard` for every principal. Consequences of each D-4 option on that contract:

- **D4-A** keeps one route; the "workspace" gap the audit recorded as MISSING is closed by declaring it a non-requirement. Reception/Finance/Teacher "workspaces" become dashboard sections.
- **D4-B** introduces landing routes and per-workspace navigation sets while leaving the permission contract untouched — nav still *derives* from permissions, then gets *filtered* by the chosen workspace. The `super_admin` gate (Q4-e) becomes the one inconsistency worth revisiting at the same time.
- **D4-C** makes navigation and authorization co-vary, so a nav bug becomes an authorization bug. It also requires the token to carry workspace state, which interacts with the tenant-switch flow (E4-5): switching tenant would have to reconcile or reset the workspace.
- **D4-D** re-introduces role names into routing logic — the one property the audit found intact (E4-7) — and is blocked on precedence (C-D4-C).

Workspace *membership* is also not workspace *content*: even under D4-B, a Teacher workspace needs D-2 for identity and D-3 for what it shows, and its richest proposed content ("Teacher's day", today's session, next workflow step) is Operations-Center-adjacent and therefore entangled with **D-5**.

### 6.5 D-5 → Reception / Finance / Admission

E5-8 makes the entanglement explicit, and it runs in both directions:

- **Reception queue → Admission.** Every Receptionist item in E5-1 (confirm an enrollment, chase a missing phone number, act on 11 preliminary registrations) is an Admission-pipeline event. The pipeline is blocked by `CR-A1`, and `admission.decide` was only assigned to roles by the 2026-08-28 owner decision. A Reception queue cannot precede the pipeline it observes.
- **Finance queue → PT-C1 and the AR boundary.** "Pay 5 teachers' wages", "review two expenses", "approve a bonus" are compensation and expenditure operations. Finance is ratified **AR-only** (ADR-035) and refunds are **recording-only** (ADR-040); payroll and expenses are not in the built scope. So most Accountant/Director items point at capabilities that do not exist yet.
- **Cash box review → D-1.** "Review today's cash box" is the Financial Officer duty from E1-2, and whether its owner is `Cashier` or `Financial Officer` is exactly Q1-b. The queue cannot address a persona whose name is undecided.
- **Reverse direction:** if D-5 is authorized (D5-A), it supersedes part of D-4 — E5-1's premise is that the queue *replaces* the dashboard as the landing surface. Deciding D-4 first and D-5 later risks building a dashboard-shaped answer to a question that D-5 would re-open.

### 6.6 Dependency order

```
                 D-1  canonical role set  (GD-5, GC-11)
                  |
      +-----------+-----------------------------+
      |                                         |
      v                                         v
   D-2  principal -> teacher              D-4  workspace model
      |                                         |
      v                                         |
   D-3  data scope  ---- (D3-D independent) ----+
      |                                         |
      +--------------------+--------------------+
                           |
                           v
                 D-5  Operations Center  (GOV-07 - owner only)
                           ^
                           |
              CR-A1 / CR-A4 / PT-C1 must rule first
```

Reading: **D-1 gates everything** (it names the actors). **D-2 gates D-3's enforcement branch and ACT-08.** **D3-D alone is independent** and can be ruled immediately. **D-4 needs D-1** for its workspace list and **D-2** only for the Teacher workspace. **D-5 is last** and is additionally gated by decisions outside this pack.

Against the audit's act list: `I-01` waits on D-1; the principal→teacher act waits on D-2; the scope/salary acts wait on D-3; the workspace act waits on D-4; `I-08`-class work waits on D-5. **ACT-08 must be re-classified as blocked on D-2** whatever else is decided.

---

## 7. CORRECTIONS TO PRIOR DOCUMENTS

These are factual corrections established while assembling this pack. They are recorded, **not applied** — no prior document was edited.

**Correction 1 — ADR-023 (corrects this pack's own predecessor and Product Truth `:764`).**
The Identity reconstruction audit states that the Operations Center's planned follow-up "ADR-023" *does not exist in this repository*. More precisely: `ADR_INDEX.md:14` records **`ADR-023 | Repository First Development (GOV-003) | ACCEPTED | 2026-07-30`**. The number is occupied by a different, accepted subject; what does not exist is the *planned document* "ADR-023 — Operational Work Management". Consequence: authorizing that document requires a **new number (next free: ADR-046)**, and no future act should search for Operational Work Management under ADR-023. Also noted: on-disk ADR files run **025–045**, so ADR-020…024 are index-only records — a separate bookkeeping gap, not a subject of this pack.

**Correction 2 — the 91 vs 92 permission-code figure is a closed owner decision, not documentation drift.**
Product Truth `:1535` describes **91** codes in `OPERATIONAL_CANONICAL_CODES` plus **one** authorized-but-deliberately-unassigned code, `admission.decide`, held by no baseline role "pending GD-5". The live seed now has `admission.decide` **inside** `OPERATIONAL_CANONICAL_CODES` (line 163, total **92**) and `AUTHORIZED_UNASSIGNED_CODES: list[str] = []` (line 225), with an in-code comment attributing this to the **2026-08-28 owner decision**. So the code is ahead of Product Truth by one ratified decision. This refines `CONFLICT-3` in the audit from "drift" to "documentation lag behind a closed decision", and it narrows `GD-5` — the `admission.decide` holder question is settled; the canonical role set (D-1) is not.

**Correction 3 — the seed's module docstring is stale.**
`backend/scripts/seed_identity_roles.py` lines 20–30 claim "super_admin — 27 canonical codes", "School Admin — 55 canonical codes", "Teacher — 8 canonical codes", and that `AUTHORIZED_UNASSIGNED_CODES` currently holds `admission.decide`. The live constants give **92 / 92 / 6 / `[]`**. Documentation-only; no behavioural effect; recorded as `C-D1-E`.

**Correction 4 — ACT-08's "Owner decisions required: None" is incorrect.**
`EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md:542–559` declares no owner decision is required and no backend change is needed, while specifying a frontend change that depends on resolving the current principal to a teacher — a relationship the Schedule interim report deliberately did **not** create and which does not exist in the schema. ACT-08 is blocked on **D-2** (see §6.2, `C-D2-A`).

---

## 8. REQUIRED DECISION TABLE

| ID | Decision | Evidence | Current State | Options | Dependency | Owner Decision |
|---|---|---|---|---|---|---|
| **D-1** | Canonical role set for a school tenant; platform-seeded vs school-defined (`GD-5`, `GC-11`) | Chat org chart names exactly 4 positions — Director / Manager (Financial Officer) / Receptionist / Teacher — plus a Business-Authorization matrix that splits cash duties between Receptionist and Financial Officer (E1-1, E1-2, `BD-ORG-001..003`). `School Admin` appears only in technical RBAC illustrations (E1-4); `Cashier` only as a Finance BC actor (E1-5). FIN-000 §3 nonetheless calls Cashier the *primary* Finance actor (E1-7, E1-8). | 3 seeded roles: `super_admin` (92 codes), `School Admin` (92), `Teacher` (6). No Receptionist, no Director, no Cashier, no Manager. `AUTH_STAKEHOLDERS.md` lists 11 types. Roles are already tenant-scoped, so per-school definition is structurally possible. `NOT_DECIDED` + `CONFLICT` (C-D1-A…E) | **A** 4 org positions · **B** 4 + Cashier · **C** minimal baseline, school-defined · **D** editable per-tenant templates | None — **D-1 gates D-2, D-3, D-4, D-5** | Q1-a…Q1-e — name the canonical set; Cashier role or function; fate of `School Admin` (incl. whether an assignment migration is authorized); Manager vs Accountant; seeded vs school-defined |
| **D-2** | How an Identity principal resolves to a `Teacher`, and which BC owns the link | Designed lifecycle is person-first: `Person ↓ Admission/HR ↓ Create User ↓ Assign Role ↓ …` (E2-1). Ratified decision 3 gives `person_id` the purpose of **cross-school identity** (E2-2). Six proposed Identity decisions (one account per person; single login portal) presuppose a Person concept but **assent was not found** → `UNKNOWN` (E2-3). Schedule report §5 records the boundary as deliberately held (E2-4). | **MISSING by construction.** `teachers.user_id` is the ADR-041 RT-4 **legacy** anchor FK; the two identifier spaces are disjoint. `identity_users.person_id` exists but is never populated and is not exposed on `/users/me`. The `Teacher` aggregate has no principal reference. `NOT_DECIDED` | **A** Person-first (`Principal → Person → Teacher`) · **B** `teachers.identity_user_id`, Teaching owns it · **C** Identity-owned mapping + `teacher_id` login claim · **D** no link; teachers are not principals | **D-1** (actor set). Constrained by ADR-027 §10 / TECH-003 (zero Identity lookups per request) and ADR-020 (cross-BC ownership) | Q2-a…Q2-e — do teachers log in at all; which model; which BC owns the mapping; may `person_id` be reused; is `teachers.user_id` confirmed dead |
| **D-3** | Is "own data only" an authorization boundary or a UX default — and who may read compensation (`GD-6`) | Scope was designed as a first-class permission dimension: "Module / Action / Resource / **Scope**: School / Campus / Academic Year / Department / Student Group" (E3-1), with possessive persona lists ("مجموعاته", "أبنائه فقط", "ولا يستطيع رؤية الرواتب") (E3-2). But `Data Scope` / `Row Level` return **0 chat hits** (E3-3) — requirement without mechanism. `T-6` DECIDED-as-intent vs `S-4` "UX only, no backend needed" (E3-4, E3-5). `T-8`/`R-7` record salary exposure as `DEFECT + NOT_DECIDED` (E3-6); the Finance audit's Receptionist and Cashier rows both exclude teacher salary (E3-8). | Effective permissions are a flat union — **no deny, no precedence, no scope**; isolation is tenant-level only. `students.view`/`teachers.view` unscoped. `Teacher` holds `teachers.view`, and `frontend/src/screens/TeacherDetail.tsx:120` renders salary to any holder — **live defect**. Three-way `CONFLICT` (C-D3-A) + `NOT_DECIDED` (GD-6) | **A** UX default only · **B** enforced scope for the decided cases · **C** general scope dimension · **D** *(orthogonal)* distinct compensation permission | **D-2** for A/B/C (identity of "own"); **D-3-D is independent and can be ruled now** | Q3-a…Q3-e — boundary or default; is a general scope dimension in V1; GD-6 holder; may the `:120` defect be fixed before GD-6 rules; does parent→children use the same mechanism |
| **D-4** | On multi-role login: workspace selection vs permission union — and is there any precedence? | The same chat passage offers **both** "`Choose Workspace ○ Teacher ○ Parent`" and "دمج الصلاحيات" (E4-1); a later passage states the **union** only (E4-2). Early design routes "حسب **دوره**" with per-role dashboards (E4-3); the later Operations Center design gates "حسب **صلاحياته**" (E4-4). Ratified decisions 7/9 supply an explicit context-selection precedent — but for **tenant**, not role (E4-5). | Union implemented (flat `frozenset`, no deny/precedence). **No workspace system at all**: every principal lands on `/dashboard`; `RequireAuth` checks authentication only. 234 `require_*` sites / 26 files, **0** role gates in business logic; 5 frontend role-name references, all the `super_admin` nav gate. **Precedence: `NOT_DECIDED` — no source states any rule (E4-8).** `CONFLICT` (C-D4-A/B) | **A** union only, no workspaces · **B** union for authorization + workspace as pure navigation · **C** workspace as authorization scope · **D** role-directed landing *(blocked — needs precedence)* | **D-1** (which workspaces exist); **D-2** for a Teacher workspace; interacts with **D-5** (queue as landing surface) | Q4-a…Q4-e — workspaces none/nav-only/authorization-bearing; adaptive surface or a choice; **state explicitly whether any precedence or deny rule exists**; is selection persisted; does the `super_admin` nav gate stay |
| **D-5** | Is the Operations Center authorized for V1, deferred, or abandoned (`GOV-07`, `OD-5`, `PT-C2`) | Fully designed at concept level with four persona queues, a `NEW → … → CLOSED` lifecycle, event→work-item generation, a proposed Operations BC, permission-driven visibility and task provenance (E5-1…E5-3), placed as a **Cross-Cutting Operational Platform** and listed inside the "v1 Pilot" deliverable (E5-4). Strongest recorded owner assent: "فكرة عبقرية اعجبتني كتيرا", "مشروعًا استراتيجيًا… وليس مجرد Dashboard" (E5-5). Yet `GOV-07` states "only the owner may open it. OD-5 withheld authorization explicitly" (E5-9), and scoping waits on `CR-A1`/`CR-A4`/`PT-C1` (E5-8). | **Nothing exists.** No `work_item` / `work queue` / `operations center` symbol in `backend/app` or `frontend/src`; no table; no governance document. The planned "ADR-023 — Operational Work Management" was never written and **ADR-023 is occupied** by *Repository First Development* (E5-11). `NOT_DECIDED`, reserved to the owner | **A** authorize (new ADR number, sequenced after CR-A1/CR-A4/PT-C1) · **B** defer, `OUT_OF_SCOPE` for V1 with a target release · **C** abandon and remove dangling references. *Non-option:* task lists as an approximation — forbidden by E5-7 | **D-1** (persona names), **D-2** (Teacher queue), **D-4** (landing surface), plus `CR-A1`, `CR-A4`, `PT-C1` outside this pack | Q5-a…Q5-d — authorize / defer / abandon; confirm the new ADR number; accept the sequencing constraint; withdraw the "v1 Pilot" placement |

---

## 9. WHAT THIS PACK DELIBERATELY DID NOT DO

| Not done | Why |
|---|---|
| Did not decide any of D-1…D-5 | Every one is an owner decision; recommendations carry no authority |
| Did not open `GOV-07` | "Only the owner may open it… No governance act may take this decision in the meantime" (E5-9) |
| Did not create the principal → teacher relationship | Explicitly prohibited; the boundary recorded in the Schedule report §5 is left standing |
| Did not invent a precedence or deny rule for D-4 | No source states one → recorded as `NOT_DECIDED` (E4-8, C-D4-C) |
| Did not invent queue items for D-5 | Every quoted item comes verbatim from the primary source (E5-1) |
| Did not fill missing business decisions with general software-design practice | Where the sources are silent the pack says so (C-D1-D, C-D2-B, C-D3-D, C-D4-D, C-D5-D, and the Student-360 "own students" rule in §6.3) |
| Did not silently reconcile any contradiction | 21 conflicts are recorded across C-D1-A…C-D5-D; none was resolved by preferring a lower-priority source |
| Did not fix the `TeacherDetail.tsx:120` salary defect | Authorization to fix it is requested as Q3-d; it remains a live defect until then |
| Did not edit any prior document | The four corrections in §7 are recorded for the owner to apply, not applied |
| Did not reread the repository | Search-first throughout; only the named sources and targeted greps were used |

**Verification performed for this pack:** the ratified 10-decision block was re-extracted from the chat decode at `@14951200–14953100` to confirm that `person_id` is defined for cross-school identity (E2-2); `ADR_INDEX.md:14` was read to establish the ADR-023 collision (E5-11); and the git state below was re-checked after writing. No test suite was run, and none is claimed — this pack makes no behavioural claims that tests could confirm.

---

## DECISIONS REQUIRED FROM OWNER

**D-1 — Canonical role set (`GD-5`, `GC-11`).** Name the canonical role set for a school tenant. Is it the four org positions (Director, Manager/Financial Officer, Receptionist, Teacher), those four plus Cashier, or is role definition delegated to each school? Is `Cashier` a role or a function split between Receptionist and Financial Officer? What becomes of `School Admin` — and if it is renamed, is a data migration of existing role assignments authorized? Are `Manager` and `Accountant` one position or two?
*Recommended: the four org positions, with Cashier as a function. Not decided here.*

**D-2 — Principal → Teacher relationship.** Do teachers log in in V1 at all? If they do: Person-first, a Teaching-owned FK, or an Identity-owned mapping surfaced as a login claim? Which bounded context owns the mapping (ADR-020)? May `person_id` be used, given its ratified purpose is cross-school identity? Is `teachers.user_id` confirmed dead for this purpose (ADR-041 RT-4)?
*Recommended: a single stored mapping snapshotted into the login claims, with Person-first as the recorded target. Not decided here.*

**D-3 — Data scope and salary visibility (`GD-6`).** Is "teacher sees only their own lessons" an authorization boundary (`T-6`) or a UX default (`S-4`)? One of those two ratified lines must be amended. Is a general scope dimension in V1 scope, deferred, or abandoned? Who may read compensation, and does `Teacher` keep `teachers.view` afterwards? May the `TeacherDetail.tsx:120` defect be mitigated before `GD-6` rules? Does parent → own children use the same mechanism?
*Recommended: rule the compensation permission now, enforced scope for the decided cases after D-2, general scope deferred. Not decided here.*

**D-4 — Workspace model and precedence.** Workspaces: none, navigation-only, or authorization-bearing? On multi-role login: one adaptive surface or an explicit choice? **Is there any precedence or deny rule between roles or permissions — currently `NOT_DECIDED`?** Is workspace selection persisted per principal? Does the `super_admin` navigation gate remain the one role-name check in the frontend?
*Recommended: permission union for authorization plus workspace as a pure navigation layer. Not decided here.*

**D-5 — Operations Center (`GOV-07`, `OD-5`, `PT-C2`).** Authorize, defer with a named target release, or abandon? If authorized or deferred, confirm the new ADR number (ADR-046+), since ADR-023 is occupied. Is the sequencing constraint accepted — that scoping waits on `CR-A1`, `CR-A4` and `PT-C1`? Is the epic list's placement of the Operations Center inside the "v1 Pilot" deliverable withdrawn?
*Recommended: defer with a named target release. Not decided here. This pack does not open GOV-07.*

---

## IMPLEMENTATION BLOCKED UNTIL

- **D-1 is ruled** — `I-01` (canonical role seeding) and every act that names an actor stay blocked. Nothing may seed, rename or retire a role, and no workspace list may be fixed.
- **D-2 is ruled** — no principal → teacher relationship may be created in any bounded context; `ACT-08` stays blocked and its "Owner decisions required: None" stands corrected (§7 Correction 4).
- **D-3 is ruled** — no scope filter may be added to any handler, and `TeacherDetail.tsx:120` stays as-is pending Q3-d. `GD-6` remains the gate on any compensation permission.
- **D-4 is ruled** — no workspace, landing-route, or role-keyed navigation change may be made; the permission union stays the sole authorization model and no precedence or deny semantics may be introduced.
- **D-5 is ruled by the owner alone** — no work-item table, queue, task list, or "what should I do now" surface may be built, including as an approximation inside an existing workspace (E5-7). `GOV-07` remains closed.
- **Outside this pack:** `CR-A1`, `CR-A4` and `PT-C1` must also rule before D-5 can be scoped even if it is authorized.

---

## SAFETY

| Fact | Value |
|---|---|
| Git branch | `feat/frontend-ux-01` |
| HEAD | `b506d9d` (unchanged) |
| Files created this act | 1 — `verification/EDUNOVA_IDENTITY_V2_DECISION_PACK.md` |
| Files modified this act | 0 |
| Backend / frontend source touched **by this act** | none — 0 edits |
| Pre-existing dirty working tree | 356 entries under `backend/` + `frontend/`, all **pre-existing and untouched**. Nothing was reset, cleaned, stashed, checked out, staged or committed. |
| Repository re-read wholesale | no — search-first, named sources only |
| Chat decode location | `%TEMP%` — **outside** the repository; nothing was copied into it |

```
NO CODE CHANGED
NO DATABASE CHANGED
NO MIGRATION CHANGED
NO SEED CHANGED
NO TEST CHANGED
STAGED = NONE
COMMIT = NONE
```

STOP.

