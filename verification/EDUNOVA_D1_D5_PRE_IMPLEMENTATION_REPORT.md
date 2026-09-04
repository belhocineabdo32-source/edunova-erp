# EduNova — D-1 → D-5 PRE-IMPLEMENTATION REPORT

**Mandate:** OWNER DECISIONS D-1 → D-5 — FINAL GOVERNANCE RULING FOR IMPLEMENTATION (OWNER-APPROVED).
**Mode of this document:** Pre-implementation inspection + gap report. **No code written.**
**Repo state at authoring:** HEAD `b506d9d`, branch `feat/frontend-ux-01`, STAGED=0.
**Working tree:** 483 dirty entries (174 M / 303 ?? / 2 D + 4 `.mimosa`), all pre-existing churn — **0 source files touched by this act** (verified: no `*.py`/`*.tsx`/`*.ts` under `backend/app` or `frontend/src` modified in the last 4 h).
**Inputs read (mandate steps 1–2):** `verification/EDUNOVA_PRODUCT_TRUTH_V4.md`, `verification/EDUNOVA_IDENTITY_V2_DECISION_PACK.md`.

---

## 0. Executive verdict per phase

| Phase | Decision | Verdict | Reason |
|---|---|---|---|
| 1 | D-1 canonical roles | **STOP — BLOCKED** | Director / Manager-Financial-Officer / Receptionist permission sets are **NOT_DEFINED**; School Admin → Director migration changes live authorization data under ambiguity. |
| 2 | D-2 Principal→Person→Teacher | **STOP — BLOCKED** | **No `Person` aggregate exists.** Teacher anchors on the legacy `users.id` FK (`user_id`), not `person_id`. The canonical chain needs a new cross-BC ownership decision + schema + backfill. |
| 3A | D-3 teacher own-data boundary | **BLOCKED on D-2** | Enforcing "own lessons/groups" requires `teacher_id` in claims, which is exactly the D-2 mapping. |
| 3B | D-3 salary permission + leak fix | **PARTIAL — one owner micro-decision needed** | Gate is implementable and independent of D-2; but **who holds `teachers.compensation.view` in the transition (School Admin?)** is not covered by the ruling and removing it materially changes admin authorization. |
| 4 | D-4 workspace / union model | **ALREADY COMPLIANT (review only)** | Authorization is already permission-UNION with no deny/precedence/workspace-gating. One residual: the `super_admin` nav gate cannot be made permission-derived without inventing a code. |
| 5 | Guardian foundations | **NO-OP (preserve)** | `StudentGuardian` 1..N link table already exists; portal is FUTURE. |
| 6 | D-5 Operations Center | **NO-OP (confirm unimplemented)** | Owner: do not implement. |

**Net:** Only **D-3B** is even partially actionable, and it carries one unresolved holder-assignment decision that materially changes existing authorization. Per the mandate ("Do NOT implement if an unresolved ambiguity can materially change existing data or authorization" / "If implementation requires a decision not explicitly covered below, STOP and report the missing decision instead of guessing"), **no code is written pending owner resolution of the four gaps in §7.**

---

## 1. PHASE 1 — D-1 Canonical roles  → **STOP**

### Current state (evidence)
- Seed `backend/scripts/seed_identity_roles.py` `BASELINE_ROLES` defines exactly **three** roles:
  - `super_admin` — system role, 92-code full operational matrix (enumeration only; BR-AUTHZ-07 bypass).
  - `School Admin` — non-system, **same 92-code matrix**.
  - `Teacher` — non-system, **6 codes**: `students.view`, `students.update`, `teachers.view`, `attendance.view`, `teaching.view`, `teaching.update`.
- **No** `Director`, `Manager/Financial Officer`, or `Receptionist` role exists anywhere (seed or DB).
- Authorization is data-driven; grep confirms **no role-name branch** in `backend/app` business logic. `"School Admin"` appears only in the seed spec and tests, never in an `if role ==` gate.

### Owner ruling
Four canonical V1 roles = **Director, Manager/Financial Officer, Receptionist, Teacher**. Cashier is a **function, not a role**. `School Admin` is **not canonical**; migrate `School Admin → Director` **only if it can be done without ambiguity or risk to live business data — otherwise STOP and report**.

### Why this is a STOP (two independent blockers)
1. **Permission sets are NOT_DEFINED.** Creating `Director`, `Manager/Financial Officer`, `Receptionist` requires each role's canonical permission list. Neither the ruling nor Product Truth V4 defines them (V4 records `CONFLICT-R1` School-Admin-sourceless, `CONFLICT-R2` Cashier). The **NO INVENTION RULE** forbids me from inventing per-role permission matrices. → STOP.
2. **School Admin → Director migration changes live authorization.** `Director`'s permission set is undefined (blocker 1); and renaming/re-pointing existing `identity_role_assignments` from `School Admin` to `Director` mutates live business authorization. Any production tenant with `School Admin` assignments would have its access silently redefined. This is precisely "risk of changing live business data." → STOP.

### If unblocked — exact change surface (do NOT execute yet)
- **Files:** `backend/scripts/seed_identity_roles.py` (`BASELINE_ROLES` + a `Manager/Financial Officer` = one role, no separate `Accountant`).
- **DB:** new `identity_roles` rows; no schema change (roles are data). Migration **not** required for role rows (seed is the convergent source of truth).
- **Data-migration risk (HIGH):** re-pointing live `School Admin` assignments; `_reconcile_permissions` prunes any code absent from a role's canonical matrix, so an undefined Director matrix would **strip** permissions on reconcile.
- **RBAC:** none beyond role rows (no new codes for D-1 itself).
- **API/frontend:** none required by D-1 alone.

**BLOCKING DECISION → see §7 GAP-1.**

---

## 2. PHASE 2 — D-2 Principal → Person → Teacher  → **STOP**

### Current state (evidence)
- Identity domain entities: `credential`, `role`, `role_assignment`, `session`, `user`. **There is no `Person` entity/aggregate.** `PersonId` exists only as a value object (`app/domains/shared/identifier.py:34`).
- `User.person_id: PersonId | None = None` exists (`entities/user.py:72`) and the column exists (`infrastructure/persistence/identity/tables.py:26`, nullable) — but it is **unpopulated** in provisioning; `CreateUserCommand` in `api/v1/teachers.py` passes no `person_id`.
- `Teacher` aggregate (`domains/teachers/entities/teacher.py:62`) carries `user_id: str` = the **legacy `users` anchor FK** (ADR-041 RT-4), **not** a `person_id`. Teacher has no `person_id` field.
- Teacher provisioning (`api/v1/teachers.py`) creates: Identity `User` → activate → assign `Teacher` role → a **legacy `users` anchor row** (`_TeacherAnchor.create_anchor_user`, sentinel `LEGACY_AUTH_DISABLED_HASH`) → the `Teacher` row keyed to that anchor's id. So `Teacher.user_id` points at the **legacy `users` table**, which is a different id space from the Identity `User`.
- Claims: `TokenPayload` (`application/identity/services/token_service.py:59`) already carries `person_id` and it is propagated into the access token (`infrastructure/identity/authentication_service.py:219`) and into `InfrastructureCurrentUser` (`api/v1/identity/dependencies.py:187`). **`teacher_id` is NOT a claim** and there is no field for it.

### Owner ruling
Canonical target `Identity Principal → Person → Teacher`; principal gets `teacher_id` in claims; mapping stored once, resolved at login; **no** `teachers.user_id` for Identity, **no** legacy auth, **no** role-name inference, **no** per-request Identity→Teacher DB lookup. "If the existing architecture cannot support the exact mapping without a new cross-BC ownership decision, **STOP and report the precise gap.**"

### Why this is a STOP (the precise gap)
The canonical chain requires a **`Person`** that the Identity principal maps to and that the Teacher record hangs off. **That `Person` does not exist.** Today the only Identity↔Teacher linkage is `Teacher.user_id → legacy users.id`, which:
- is the **legacy `users` table**, and the owner forbids using `teachers.user_id` for Identity mapping;
- is **not** the Identity `User.id` (different id space — the anchor is a separate row).

To realize `Principal → Person → Teacher` we would need to decide **which BC owns `Person`** and how Identity `User`, the legacy anchor, and `Teacher` all reconcile onto one `person_id`. That is a **new cross-BC ownership decision** (ADR-020 territory) plus a schema addition (`teachers.person_id`) plus a **backfill** mapping every existing teacher's principal→person→teacher. This is exactly the "cannot support without a new cross-BC ownership decision → STOP" condition.

### If unblocked — exact change surface (do NOT execute yet)
- **New cross-BC decision (ADR-046+):** owner of `Person`; mapping rules for legacy anchor vs Identity `User` vs Teacher.
- **DB / migration:** add `teachers.person_id` (nullable→backfilled); populate `identity_users.person_id`; a data-migration to establish the 1:1 mapping for existing teachers. **HIGH data-migration risk** (existing teachers must map deterministically).
- **Claims:** add `teacher_id` to `TokenPayload`, resolve at login/session construction in `AuthenticationService._issue_access_token` (via the person→teacher map), propagate through `InfrastructureCurrentUser.from_claims` and `ICurrentUser`.
- **API:** teacher provisioning must create/attach the `Person` and set `person_id` on both the Identity `User` and the `Teacher`.
- **Tests:** identity token tests, teacher provisioning tests, claim-propagation tests.

**BLOCKING DECISION → see §7 GAP-2.**

---

## 3. PHASE 3 — D-3

### 3A. Teacher own-data boundary  → **BLOCKED on D-2**
- Owner: "Teacher sees only their own lessons/groups" is an **authorization** boundary; first target = Teacher → own **teaching** data; **no** generic scope framework; **"own students" must NOT be invented** — if required and undefined, STOP.
- Current: `Teacher` role holds `teaching.view`/`teaching.update`; authorization is a flat permission set with **no scope dimension**. Enforcing "own" requires knowing *which teacher the principal is* = `teacher_id` in claims = **the D-2 mapping**. The owner's own implementation order places Phase 3 after Phase 2. → **Blocked on GAP-2.**
- "Own students": no student-ownership rule is defined in Product Truth V4 (V4 keeps `T-6` MISSING). Per owner, I must **not invent** it. If a student-scope is later wanted → **GAP-3** (report, do not invent).

### 3B. Salary permission + leak fix  → **PARTIAL (one micro-decision)**
- Owner: create **`teachers.compensation.view`**; `teachers.view` **MUST NOT** authorize salary. **Director = YES, Manager/Financial Officer = YES, Receptionist = NO, Teacher = NO.** Fix the `TeacherDetail` leak. **Independent of D-2.**

**Current leak (evidence) — it is BOTH backend and frontend:**
- **Backend:** `TeacherResponse` (`backend/app/schemas/teacher.py:62`) includes `salary`; `GET /teachers/{id}` and `GET /teachers/` return it to **any `teachers.view` holder** (`api/v1/teachers.py` `get_teacher` / `list_teachers`, both gated only on `teachers.view`). The `Teacher` role holds `teachers.view` → a teacher currently sees salary via the API.
- **Frontend:** `frontend/src/screens/TeacherDetail.tsx:120` renders `teacher.salary`; the comment at :113-119 explicitly treats the salary permission as `NOT_DECIDED` — **this comment is now superseded by D-3B and must be updated.**

**Exact change surface (ready pending GAP-4):**
- **RBAC / seed** (`backend/scripts/seed_identity_roles.py`): add `teachers.compensation.view` to the canonical matrix; ensure the `Teacher` 6-code spec does **not** include it (Teacher = NO). `PermissionCode` is pattern-validated with no whitelist, so no catalog edit is needed.
- **API** (`backend/app/api/v1/teachers.py` + `schemas/teacher.py`): stop returning `salary` unless the principal holds `teachers.compensation.view` (e.g. `require_any_permission` companion check inside the handler, salary set to `None`/omitted otherwise). super_admin retains it via BR-AUTHZ-07 bypass. **Writes** (`PUT` salary) remain governed by `teachers.update` — unchanged, but consider whether salary *write* should also require compensation (owner ruled on *visibility*; write-gating is **not** covered → conservatively leave `teachers.update` as the write gate and note it).
- **Frontend** (`TeacherDetail.tsx`): render salary only when `permissions.includes('teachers.compensation.view')`; replace the `NOT_DECIDED` comment block with the D-3B ruling.
- **Migration:** none (permission rows are seed data).
- **Test impact:**
  - `backend/tests/api/business/test_teacher_anchor.py:357` asserts the admin update response `salary == "95000.00"` — the admin fixture must carry `teachers.compensation.view` or the assertion changes.
  - `backend/tests/api/business/test_business_authorization.py` uses salary in `PUT` payloads (write path) — unaffected if write stays on `teachers.update`, but the read-gate needs new coverage.
  - New tests required: teacher (view, no-compensation) → salary hidden; admin/finance (compensation) → salary shown; receptionist → hidden.

**Why the STOP-worthy ambiguity remains (GAP-4):** the owner defined holders in terms of the **canonical roles** (Director, Manager/Financial Officer = YES) — but those roles **do not exist yet** (Phase 1 blocked), and `School Admin` (the de-facto admin today, whose migration to Director is also blocked) is *not canonical*. If I gate salary on `teachers.compensation.view` and **grant it to no existing role**, `School Admin` **loses** salary visibility — a **material authorization change** made under ambiguity (and it breaks the test at `test_teacher_anchor.py:357`). If I grant it to `School Admin`, I am guessing a holder the ruling did not name. Either way I must not guess. → **GAP-4.**

---

## 4. PHASE 4 — D-4 Workspace / union model  → **ALREADY COMPLIANT (review only)**

- Owner: **EffectivePermissions = UNION** of active assigned roles; **no** subtraction, deny, precedence, "highest role wins", or workspace-based authorization. Workspace = navigation/UX only.
- **Current state matches the ruling already:**
  - Effective permissions are a flat UNION (`snapshot.permissions`, carried in claims; `RequirePermission`/`RequireAnyPermission` are pure subset/intersection tests in `authorization/policies.py`). **No deny policy exists. No precedence exists.**
  - Frontend authorization is claim-permission driven (`AppShell.isVisible` uses `permissions.includes` / any-of). Backend remains authoritative.
  - No workspace selector exists; the owner says one "may" be presented (optional, not required).
- **Residual item:** the Identity-admin nav items are gated on `systemRole: 'super_admin'` (`AppShell.tsx:101-103`, `isVisible` → `roles.includes`). This is a **role-name gate**. Owner: migrate super_admin nav "toward permission-derived behavior **where practical**; do not create new role-name gates." **There is no permission code for identity administration, and inventing one is forbidden (NO INVENTION).** Backend already enforces these routes via `require_system_role('super_admin')`. → It is **not practical** to make this permission-derived without inventing a governance code; **recommendation: leave as-is, documented.** No new role-name gate is being created (the existing one is retained). → **DEFER-with-note, no code change.**

**Change surface if owner still wants it:** none safe without a new `identity.admin`-style code = new governance = out of scope. Report only.

---

## 5. PHASE 5 — Guardian foundations  → **NO-OP (preserve)**

- `StudentGuardian` link table already exists (`domains/student/entities/student_guardian.py`; migration `act26_guardian_identity_and_link`): 1..N both directions, carries `GuardianRelationship`, **no `is_primary`/`family_id`/count**, no financial meaning (ADR-037 §18.7).
- Frontend guardian surface is gated on `students.view` (no guardian permission family — ADR-037 §18.9). Portal/account is **FUTURE**.
- Owner: preserve as the foundation; do not invent portal/authorization. → **No change. Preserve.**

---

## 6. PHASE 6 — D-5 Operations Center  → **NO-OP (confirm unimplemented)**

- Owner: **do NOT implement**; no work_item tables, Work Queue, task lifecycle, queue assignments, in-workspace task lists, or "what should I do today" dashboards; do not open GOV-07.
- Confirmed: the `workflow` domain is a generic `WorkflowDefinition/Execution` engine, **not** an Operations Center. No work-queue construct exists. → **No change. Nothing to implement. GOV-07 stays closed.**
- Attendance owner-correction confirmed honored: `Teacher` role has `attendance.view` only (seed), **not** `attendance.record`/`.manage` — Receptionist/Admission owns recording in V1.

---

## 7. UNRESOLVED DECISIONS (STOP — owner input required before any code)

- **GAP-1 (D-1):** Provide the **canonical permission set** for `Director`, `Manager/Financial Officer` (single role), and `Receptionist`; and confirm whether existing `School Admin` role-assignments should be **re-pointed to `Director`** (this rewrites live authorization). Without these, roles cannot be created and the migration cannot run.
- **GAP-2 (D-2):** A **new cross-BC ownership decision (ADR-046+)** is required: which BC owns `Person`, and how Identity `User` / the legacy `users` anchor / `Teacher` reconcile onto one `person_id`. **No `Person` aggregate exists today**; Teacher links only via the legacy `users.id` anchor, which the ruling forbids using for Identity mapping. This blocks the `teacher_id` claim and therefore D-3A.
- **GAP-3 (D-3A, conditional):** If a Teacher "own **students**" boundary is wanted, it is **NOT_DEFINED** in Product Truth V4 and must be specified by the owner — I will not invent it. (Teacher "own **lessons/groups**" is defined in intent but blocked on GAP-2.)
- **GAP-4 (D-3B):** Name the **transitional holder(s)** of `teachers.compensation.view` given the canonical roles don't exist yet. Specifically: should the current **`School Admin`** hold it (preserving today's admin salary visibility and the passing test), pending its blocked migration to `Director`? Removing salary from `School Admin` without this decision is a material authorization change I must not make by guessing.

---

## 8. FINAL SAFETY BLOCK

```
CODE CHANGED            = NO
DATABASE CHANGED        = NO
MIGRATION CREATED       = NO
SEED CHANGED            = NO
TESTS CHANGED           = NO
FILES STAGED            = 0
COMMIT                  = NO (HEAD b506d9d, unchanged)
UNRELATED DIRTY FILES TOUCHED = NO (483 pre-existing entries left untouched; 0 source files modified by this act)
```

```
IMPLEMENTED  : (none — pre-implementation gate)
BLOCKED      : D-1 (GAP-1), D-2 (GAP-2), D-3A (GAP-2/GAP-3), D-3B execution (GAP-4)
DEFERRED     : D-4 super_admin nav permission-derivation (no code exists to key it on; inventing one is out of scope), D-5 (owner-deferred), Guardian portal (FUTURE)
NOT_DECIDED  : Director/Manager-FO/Receptionist permission matrices; Person ownership + person_id mapping; teacher "own students" rule; transitional holder of teachers.compensation.view
```

**STOP.** Per the ruling, implementation does not proceed while unresolved ambiguities (GAP-1…GAP-4) would materially change existing data or authorization. Awaiting owner resolution of §7. The only near-ready slice is **D-3B** (salary leak), unblocked the moment **GAP-4** is answered.
