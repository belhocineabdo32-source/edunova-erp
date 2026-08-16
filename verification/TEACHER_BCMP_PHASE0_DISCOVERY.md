# TEACHER BCMP — PHASE-0 DISCOVERY

## Read-Only Planning Instrument — ARB Discovery Controller

- **Baseline:** HEAD `a7672b66fc85657e89cc757c9b51be06ec5cfc1b` (unchanged throughout) · PROJECT_STATUS 10.68.0 · Constitution v1.0 FROZEN
- **Origin:** POST-BCMP-014 ROADMAP DISCOVERY (2026-08-11) — selected **Teacher BC Phase-0 Discovery** as the next planning milestone (named successor candidate in the POST-RELEASE decision; last tenant-less legacy table; INFO-03/R-02 operational gap)
- **Mode:** zero mutations — no code/models/schema/migrations/tests/API/seed/ADR/registers/commits. Deliverable only: this document.
- **Method:** every claim re-executed against the live repository + PostgreSQL catalog (dev DB read-only) + git history + certification reports.

---

## SECTION 1 — CURRENT TEACHER BOUNDARY

**What Teacher owns today (verified):**

| Aspect | Current state | Evidence |
|---|---|---|
| Aggregate/root | **NONE** — no DDD aggregate; a legacy ORM row + adapter-boundary anchor | `app/models/teacher.py` (plain `Base` model); no `app/domains/teaching/` Teacher aggregate (Teaching BC owns lessons only) |
| Tables | `teachers` (9 cols) + legacy `users` anchor row (12 cols) | PG catalog probed |
| Fields (teacher) | id, user_id (FK→users.id, unique), employee_code (unique), specialization, qualification, hire_date, salary, created_at, updated_at | `app/models/teacher.py` + PG |
| Fields (profile) | first_name, last_name, email, phone, is_active — **live on the legacy `users` row**, not on `teachers` | `TeacherResponse` maps from `teacher.user.*` |
| Lifecycle | implicit only: `users.is_active` bool toggled via PUT; no explicit state machine | `_TeacherAnchor.update` sets `is_active` on the user row |
| Tenant boundary | **via `users.school_id`** (join), NOT a `teachers.tenant_id` column | `_TeacherAnchor.get_owned/list_owned` filter `User.school_id` |
| Identity relationship | Identity principal (`identity_users`) created per POST; **no FK link** from teachers/users to identity_users (email-string coupling + separate identity session) | router provisioning code; PG FKs |
| School relationship | `users.school_id` FK→`schools.id` NOT NULL; School = Tenant 1:1 (ADR-027) | PG catalog; ADR-027 |
| Authorization ownership | Identity claim-based (`teachers.*` codes); tenant from `ICurrentUser.tenant_id` claim | `require_permission` + `get_current_tenant` |
| Audit/version | `teachers.created_at/updated_at` only; **no tenant_id, no version, no is_active on teachers** | PG catalog + model |
| Invariants | email unique (identity_users + legacy users), employee_code unique, user_id unique (1:1 teacher↔user) | PG uniques/indexes + router gates |

**Data classification:**
- **BUSINESS DATA:** employee_code, specialization, qualification, hire_date, salary (Teacher-owned, on `teachers`).
- **IDENTITY DATA:** email, password/credentials, roles, membership, status — Identity-owned (`identity_users`, `identity_credentials`, `identity_role_assignments`).
- **LEGACY ANCHOR DATA:** first_name, last_name, phone, is_active, password_hash sentinel — **profile fields live on the legacy `users` row only because Identity does not model them** (TECH-004: "profile fields that Identity does not model"). This is the anchor's raison d'être, NOT a deliberate business design.

## SECTION 2 — CURRENT DATA MODEL (live PG + ORM verified)

**teachers** (9 cols): `id` PK · `user_id` FK→users.id UNIQUE (ix_teachers_user_id) · `employee_code` UNIQUE (ix_teachers_employee_code) · specialization·qualification·hire_date·salary nullable · created_at·updated_at (Python-side defaults). **No tenant_id, no version, no is_active.**

**users** (12 cols): `id` PK · `school_id` FK→schools.id NOT NULL (ix) · first_name·last_name NOT NULL · email UNIQUE (ix) · phone · `password_hash` NOT NULL — **satisfied by `LEGACY_AUTH_DISABLED_HASH` sentinel; nothing authenticates against it** (auth service reads only identity tables — verified §4) · is_active · is_superuser · last_login · created_at·updated_at.

**schools** (14 cols): legacy school catalog; **no tenant_id column — `schools.id` IS the tenant anchor** (ADR-027 Tenant = School 1:1; `ICurrentUser.tenant_id` == school.id).

**Identity tables** (b7e5c2a94d31): `identity_users` (email/username UNIQUE, `status`, `person_id` nullable, `deleted_at/deleted_by` — soft-delete fields exist), `identity_credentials` (password_hash, is_active, locked_until, failed_attempts, password_version), `identity_role_assignments` (tenant_id, valid_from/valid_until, revoked_at, deleted_at/deleted_by), `identity_roles`.

**Why Teacher remains dependent on legacy `users` (verified, not assumed):**
1. **Profile carrier:** first/last/phone/is_active have no Identity carrier (Identity models email/username/status/credentials only). The API contract serves them from the anchor row.
2. **FK anchor:** `teachers.user_id` → `users.id` is the table's only FK; `users.school_id` is the ONLY tenant-identity path for Teacher.
3. **NOT for authentication** — the sentinel proves the auth dependency is gone (TECH-002 removed the legacy auth stack; TECH-003 claim-auth; TECH-004 sentinel relocation).

The dependency is **removable in principle** (additive tenant_id/version + profile columns to teachers, or Identity profile extension) but removal is a DESIGN decision for the Decision Matrix — this Discovery records the evidence, not the design.

## SECTION 3 — TENANT MODEL

| Probe | Result |
|---|---|
| Current tenant source | `ICurrentUser.tenant_id` JWT claim (403 when none) — `get_current_tenant` verified |
| Does `teachers` have tenant_id? | **NO** (PG-probed) |
| Tenant derivation | `teachers.user_id → users.school_id → schools.id` (join) |
| Client-supplied tenant field | **NONE** — `TeacherCreate/Update` schemas carry no school/tenant field (`extra="forbid"` not even needed; no field exists) |
| Cross-tenant GET | **403 FORBIDDEN** (`_TeacherAnchor.get_owned` → `ForbiddenHTTP`) — pinned by test + PG smoke |
| Cross-tenant UPDATE | 403 via same probe (verified in code path; test coverage in authz suite) |
| Cross-tenant DELETE | 403 via same probe |
| List isolation | `User.school_id == tenant` filter (verified) |
| Create tenant binding | `school_id=tenant_id` on the anchor row (verified) |

**Classification: CERTIFIED tenant behavior** (TECH-004-certified; ID-008A F4 parity) — but implemented via **legacy join-scoping**, not tenant-by-construction. The mechanism is certified; the *column placement* is legacy.

## SECTION 4 — IDENTITY INTEGRATION (TECH-003)

**Verified: Identity is ALREADY the authoritative owner of authentication, roles, and tenant membership.**

- **Login:** `AuthenticationService._authenticate` reads `identity_users` (email), `identity_credentials` (password hash, `is_active`, `locked_until`), and gates on `user.status == ACTIVE` (UserStatus PENDING/ACTIVE/SUSPENDED/LOCKED/TERMINATED with a ratified transition map: ACTIVE→(SUSPENDED, LOCKED, TERMINATED)). **The legacy `users.password_hash` sentinel is never consulted.**
- **Roles/membership:** `identity_role_assignments` (tenant_id, valid_from/valid_until, revoked_at) — `AssignRoleCommand('Teacher', tenant_id)` per POST; claim snapshot (TECH-003) carries permissions; authorization is claim-backed.
- **Principal lifecycle:** Identity models full lifecycle — status transitions + `deleted_at/deleted_by` on users + credential `is_active/locked_until` + assignment `revoked_at/valid_until`. **Deactivation/termination machinery EXISTS in Identity; the Teacher business DELETE simply does not invoke it.**
- **Relationship identity↔legacy:** string-level (email) + one-way provisioning; **no FK** from legacy `users`/`teachers` to `identity_users`.

**Answer: YES — Identity is authoritative (authentication + roles + membership).** The legacy users row is a business-FK/profile anchor with zero authentication role.

## SECTION 5 — TEACHER PROVISIONING (traced)

`POST /teachers/` (permission `teachers.create`, tenant from claim):
1. Identity email gate (`user_repo.exists_by_email` → 409 DUPLICATE_EMAIL).
2. Employee-code gate (`_TeacherAnchor.has_employee_code` → 409 DUPLICATE_EMPLOYEE_CODE).
3. Argon2 hash at boundary → `CreateUserCommand` (identity user, PENDING).
4. `ActivateUserCommand` (PENDING → ACTIVE).
5. `AssignRoleCommand('Teacher', tenant_id)` — tenant membership; 409 ROLE_NOT_PROVISIONED if role missing; 409 CONFLICT on duplicate assignment.
6. `_TeacherAnchor.create_anchor`: legacy `users` row (school_id=tenant, profile, sentinel, is_active=True) + `teachers` row (user_id FK, employee_code, business fields); one commit.

**Rows per POST: exactly ONE identity principal + ONE legacy anchor user + ONE teacher** — pinned by `test_create_provisions_exactly_one_identity_user_and_anchor` + t004 PG smoke counters. Duplicate email → 409 with **no identity row** (pinned by test). Error paths: identity failures abort before anchor creation (no orphan anchor); anchor IntegrityError corner handled (dup-check 409).

**Dual provisioning?** There is a **split-row model** (Identity row + legacy anchor + teacher row) — the "duplication" is provisioning *breadth* (3 rows), not *duplicated responsibility*: Identity owns identity, anchor carries profile+FK. This is the ratified TECH-004 architecture (ID-008), not an accident.

## SECTION 6 — DELETE / DEACTIVATION SEMANTICS (primary discovery question)

`DELETE /teachers/{id}` (permission `teachers.delete`, 403 cross-tenant, 404 missing):

| What | Survives? | Evidence |
|---|---|---|
| `teachers` row | **DELETED** (hard) | `_TeacherAnchor.delete`: `db.delete(teacher)` |
| legacy `users` row | **DELETED** (hard) | `db.delete(user)` |
| Identity principal | **SURVIVES — ACTIVE** | no identity call in delete path; t004 PG smoke: principal still logs in after delete |
| Teacher role membership | **SURVIVES** | `identity_role_assignments` untouched |
| Credentials | **SURVIVES, valid** | principal can still authenticate (PG smoke verified) |

**Classification: HARD DELETE of business+anchor rows + NOTHING on identity = business termination only, with an ACTIVE identity principal retaining live permissions** (Teacher role has students/attendance/classes view perms). This is the documented **R-02/INFO-03** asymmetry (TECH-004 audit MEDIUM-HIGH behavioral): an orphan principal with live perms can continue authenticating after the business record is gone.

**Not chosen here:** no semantic is selected — the Discovery records the existing behavior and the policy question (§15). The TECH-004 record explicitly deferred this: "a future lifecycle decision — e.g., deactivation on delete — would require an ADR".

## SECTION 7 — UPDATE / REACTIVATION

- **PUT /teachers/{id}** (`teachers.update`): updates profile fields on the legacy user (first/last/phone/is_active) + business fields on teacher; **is_active toggles `users.is_active`** — a bool on the ANCHOR row that **no authentication path reads** (login reads identity status/credentials only). So `is_active=false` on the anchor is a **reporting-only flag** today: it does NOT block authentication.
- **Reactivation:** PUT is_active=true restores the flag; no identity-side reactivation call exists (no status change, no credential touch).
- **Implicit lifecycle model:** effectively `is_active` bool (business-visible) ≠ identity status (authoritative). **Two disconnected flags — a verified semantic gap**: the API reports `is_active` from the anchor while Identity independently holds PENDING/ACTIVE/SUSPENDED/LOCKED/TERMINATED.
- No state machine is invented here — this is recorded as a policy question (§15).

## SECTION 8 — PROFILE OWNERSHIP

| Field | Current home | Identity models it? | Consumers |
|---|---|---|---|
| first_name / last_name | legacy `users` | NO (identity_users has no profile columns) | TeacherResponse/Update only |
| phone | legacy `users` | NO | TeacherResponse/Update only |
| email | legacy `users` (unique) + identity_users (unique) | YES (identity_users.email) | login + dup gates; **two separate unique columns, kept in sync by provisioning only** |
| is_active | legacy `users` | NO (identity uses status) | TeacherResponse/Update |
| employee_code/specialization/qualification/hire_date/salary | `teachers` | NO | Teacher CRUD only |

**Move impact analysis (read-only):** moving profile to a Teacher BC table would not affect Identity (no Identity model consumes first/last/phone/is_active), no FK consumers exist (PG: 0 FKs→teachers; lessons snapshot strings by design), and API compatibility requires only the response mapping seam. **BUT** — no migration is proposed; ownership is a Decision Matrix question (ADR-041 scope). Note: email dual-uniqueness is a **consistency risk** (two unique email columns; only provisioning keeps them aligned — no cross-check on identity-side changes).

## SECTION 9 — DEPENDENCY GRAPH (repository-first)

```
teachers ──user_id FK──▶ users ──school_id FK──▶ schools (Tenant 1:1, ADR-027)
   │                        │
   │ (0 FKs → teachers;     └─ sentinel password_hash (LEGACY_AUTH_DISABLED_HASH)
   │  lessons.teacher_id     ─ nothing authenticates
   │  = plain string snapshots, no FK — by design)
   ▼
identity_users ◀── provisioning (Create→Activate→AssignRole Teacher, tenant)
identity_credentials ◀── login/auth (authoritative)
identity_role_assignments ◀── membership (authoritative)
```

| Dependency | Classification | Evidence |
|---|---|---|
| teachers→users (FK) | **LOAD-BEARING** (FK anchor + profile + tenant path) | PG FK + anchor code |
| users→schools (FK) | **LOAD-BEARING** (tenant anchor) | PG FK |
| teachers→identity (provisioning) | **IDENTITY** (one-way, no FK) | router flow |
| lessons→teacher (strings) | **FROZEN** (snapshot by design, no FK) | `app/domains/teaching/entities/lesson.py` teacher_id/teacher_name |
| users→identity (email) | **LEGACY/IDENTITY boundary** (string coupling) | dup gates |
| `app/services/` teacher_service/repository | retired (0 importers) | TECH-004/005 |
| imports of `models.teacher`/`models.user` | 5 files: teachers router, create_admin, t004 smoke, 2 test files | grep verified |

**No delete/re-pointing occurs in this phase.**

## SECTION 10 — API CONTRACT

| Method | Path | Permission | Tenant | Status codes | Semantics |
|---|---|---|---|---|---|
| POST | `/teachers/` | teachers.create | claim→school_id | 200, 401, 403, 409 (dup email/employee-code/role), 422 | provision identity + anchor + teacher (3 rows) |
| GET | `/teachers/` | teachers.view | list scoped | 200, 401, 403 | paginated, search by employee_code |
| GET | `/teachers/{id}` | teachers.view | 403 cross-tenant | 200, 401, 403, 404 | joined profile |
| PUT | `/teachers/{id}` | teachers.update | 403 cross-tenant | 200, 401, 403, 404 | profile+business+is_active |
| DELETE | `/teachers/{id}` | teachers.delete | 403 cross-tenant | 200, 401, 403, 404 | hard-delete business+anchor; identity survives |

**Certified by TECH-004** (contract preservation verbatim from the retired layer; 85→89 paths delta includes only Finance refunds; teachers = 2 paths / 5 methods, unchanged). Compatibility constraints (evidence-backed): response shape (profile from anchor), DELETE survivor semantics, 403/404/409 parity, `is_active` reporting from anchor.

## SECTION 11 — RBAC

| Code | super_admin | School Admin | Teacher role |
|---|---|---|---|
| teachers.view | YES | YES | YES |
| teachers.create | YES | YES | — |
| teachers.update | YES | YES | — |
| teachers.delete | YES | YES | — |

(Verified in `seed_identity_roles.py`; canonical 94 matrix; `teachers.delete` deliberately preserved by the release-hardening convergence — the seed carries a forward comment "deactivation replaces delete", with delete retained because no deactivation path exists yet.)

**RBAC architectural need:** NO structural change required for any option — claim-based authz (TECH-003) already gates every Teacher endpoint; a future deactivation would reuse `teachers.update` or need a new code (policy question, §15). No seed modification in this phase.

## SECTION 12 — TEST EVIDENCE

| Suite | Tests | Covers |
|---|---|---|
| `tests/api/business/test_teacher_anchor.py` (5) | single-identity provisioning + anchor count + sentinel; dup employee code 409 with NO identity row; **R-02 delete semantics + surviving principal**; update contract fields; tenant-scoped list + cross-tenant 403 | provisioning, dup, delete, update, tenant |
| `tests/api/business/test_business_authorization.py` (13) | F3 authz matrix incl. teachers.create/view/update/delete 403/401 (POST provisions identity + role + membership) | authorization |
| `tests/infrastructure/identity/test_seed_identity_roles.py` (8) | canonical 94 matrix incl. teachers.* codes | RBAC |
| `tests/domains/teaching/test_teaching_domain.py` | Teaching BC (lessons) — teacher snapshot strings | unrelated (snapshot evidence) |
| t004 PG smoke + TECH-004 certification (57/57) | live provisioning/delete/auth-after-delete | runtime |

**Uncovered semantics (recorded, NOT filled by assumption):** no test asserts identity behavior on delete (beyond "survives"); no test for is_active=false blocking auth (it does NOT — verified in code); no reactivation test; no email-reuse-after-delete test (identity email unique → reuse blocked while principal alive).

## SECTION 13 — MIGRATION HISTORY

| Migration | Touches teachers/users/schools | Content |
|---|---|---|
| `ff5db1e83255` initial schema | YES | creates schools, users (12 cols), teachers (9 cols) — original legacy design; unique indexes employee_code/user_id |
| `b7e5c2a94d31` identity tables | identity tables only | Identity platform (no teachers change) |
| BCMP-009…012 modernization migrations | NO teachers/users | tenant_id/version/is_active additive columns applied to students/subjects/academic-years/classes — **teachers never received any modernization column** |
| BCMP-008/014 | NO | finance tables only |

**Verified:** teachers/users/schools are byte-original from the initial schema. **No historical constraint blocks additive modernization** (no triggers, no generated columns, no exotic constraints — PG-probed: only FKs + unique indexes). The tenant_id/version mirror pattern (ADR-028, applied to every other legacy table in BCMP-009…012) was **never applied to teachers** — the program deferred Teacher BC (ADR-028 roadmap ranked it last; TECH-004 retired only the runtime). This is the core modernization delta.

## SECTION 14 — MODERNIZATION DELTA

| Certified-BCMP requirement | CURRENT (Teacher) | TARGET CANDIDATE | EVIDENCE | UNKNOWN |
|---|---|---|---|---|
| Tenant-by-construction | join-scoped via users.school_id (certified behavior) | additive `teachers.tenant_id` mirror (ADR-028 pattern, 5× precedent) | BCMP-009…012 migrations | none |
| Version guard | absent | additive `version` + ConflictError repo pattern | ADR-028 P4; certified repos | none |
| Aggregate ownership | none (legacy ORM + router anchor) | Teacher aggregate OR boundary decision | certified BC patterns | profile ownership (Identity vs Teacher BC) — **design** |
| Repository abstraction | file-scoped `_TeacherAnchor` (router) | domain repo or retain anchor | TECH-004 chose anchor | design choice |
| Domain/application separation | none (router→ORM) | per certified pattern | 12 BC precedents | design choice |
| Identity boundary | provisioning one-way; principal survives delete | mapped termination semantics | Identity UserStatus incl. TERMINATED + deleted_at + revoked_at exist | termination mapping = **policy** |
| Lifecycle semantics | implicit users.is_active bool (reporting-only) | explicit, or policy-resolved | two-flag divergence verified | policy |
| Event model | none | per BCMP pattern | 12 BC precedents | design choice |
| API/application separation | router→anchor direct | per certified pattern | precedents | design choice |
| Audit/version | created_at/updated_at only | version + tenant parity | ADR-028 | none |

CURRENT column is fully evidenced; TARGET CANDIDATE column is *candidate* (what the certified architecture would suggest) — **no UNKNOWN is filled with assumptions; UNKNOWN cells are flagged as design or policy, resolved only in ADR-041/Decision Matrix.**

## SECTION 15 — POLICY QUESTIONS

| # | Question | Classification | Evidence note |
|---|---|---|---|
| P-1 | DELETE vs deactivation for teachers | **BOARD DECISION REQUIRED** | current = hard delete business rows, identity survives (R-02/INFO-03); Identity has TERMINATED/SUSPENDED/deleted_at/revoked_at available |
| P-2 | May a deleted teacher authenticate? | **BOARD DECISION REQUIRED** | today: YES (principal stays ACTIVE with Teacher role perms — verified live) |
| P-3 | Does Teacher role survive termination? | **BOARD DECISION REQUIRED** | today: YES (assignment untouched); Identity has revoked_at/valid_until to end it |
| P-4 | Does identity principal survive? | **RESOLVED BY EVIDENCE** (today: yes — hard-delete only business rows; identity deletion is a separate decision, not evidenced as needed) | t004 smoke |
| P-5 | Must historical teacher records remain? | **RESOLVED BY EVIDENCE** (lessons snapshot teacher_id/teacher_name strings by design — history survives teacher deletion; no FK breaks) | lesson entity |
| P-6 | Can email be reused after delete? | **RESOLVED BY EVIDENCE** (identity_users.email UNIQUE — blocked while principal alive; reuse only after identity-level deletion, none exists) | PG unique |
| P-7 | Profile ownership (Teacher BC vs Identity extension) | **BOARD DECISION REQUIRED** | Identity models no profile; anchor carries it; both placements viable |
| P-8 | Reactivation semantics | **BOARD DECISION REQUIRED** | today: is_active flag on anchor (reporting-only); identity status untouched |
| P-9 | Audit/history expectations | **DEFERRED** | no evidence of audit requirements beyond created/updated_at; Finance audit precedent exists if Board wants parity |
| P-10 | Tenant/version modernization scope | **BOARD DECISION REQUIRED** (only if GO) | ADR-028 pattern 5× precedent; scope = teachers only vs anchor users row too |

**No policy is fabricated; P-1…P-3/P-7/P-8/P-10 are the Board-decision set for ADR-041.**

## SECTION 16 — RISK MATRIX

| # | Risk | Evidence | Severity | Prob. | Arch impact | Mitigation candidate | Blocks Phase-0 exit? |
|---|---|---|---|---|---|---|---|
| R-01 | Orphan ACTIVE identity principal with live Teacher perms after business delete (R-02/INFO-03) | t004 smoke: principal logs in after delete; Teacher role has view perms | MEDIUM-HIGH | HIGH (current behavior) | Identity boundary breach surface (authorization gap, not authn gap) | policy decision P-2/P-3 → mapped termination | **NO** (exit = record; resolution = ADR-041) |
| R-02 | Dual unique email columns (legacy users + identity_users) can drift | provisioning keeps in sync; no cross-check on identity-side ops | MEDIUM | LOW-MEDIUM | data consistency | email ownership decision (P-7) | NO |
| R-03 | `is_active` reporting-only flag diverges from identity status | code-verified: login never reads users.is_active | MEDIUM | MEDIUM | false UI state | lifecycle mapping decision (P-8) | NO |
| R-04 | Modernization without policy → assumed semantics (deactivation assumed to mean X) | Discovery rule | HIGH | MEDIUM (if skipped) | wrong lifecycle contract | this Discovery
's policy gate (P-1...P-3) | NO (if honored) |
| R-05 | Anchor profile fields have no identity carrier — a future Identity profile change could strand them | TECH-004 note | LOW | LOW | ownership ambiguity | P-7 | NO |
| R-06 | 0 live teacher rows (dev) — modernization testing limited to scratch | PG counts: teachers 0, users 1 | LOW | LOW | low regression surface | scratch PG pattern (certified 5x) | NO |

**No manufactured risks; all six are evidence-traceable. None blocks Phase-0 exit — the exit gate is policy completeness, not risk elimination.**

## SECTION 17 — OPTIONS

| Option | Evidence support | Verdict |
|---|---|---|
| **A — Teacher modernization in place** (additive tenant/version/domain layer on existing tables + anchor) | 5x certified precedent (BCMP-009...012); 0 FK consumers; byte-original schema; patterns frozen | **SUPPORTED — viable** (requires policy P-1...P-3/P-8 + P-10 decisions first) |
| **B — Preserve current Teacher boundary** (do nothing beyond TECH-004) | R-01 remains open indefinitely; no lifecycle resolution | **SUPPORTED only as fallback** — evidence shows a real operational gap (R-01 verified live) but the gap is not a money/compliance crash; Board may rate it acceptable |
| **C — Re-anchor Teacher around Identity/Person** (drop legacy users row; Identity becomes sole carrier; profile into Identity or Teacher table) | Identity IS authoritative for authn/roles/membership (verified); anchor is profile+FK only; person_id column EXISTS on identity_users (nullable, unused) | **PARTIALLY SUPPORTED** — person_id presence is weak evidence of intent, not a ratified design; profile ownership unresolved (P-7); requires API contract re-mapping = HIGHER complexity; not selected without Board evidence |
| **D — Separate Teacher BC redesign** (new aggregate/table/schema, migrate data) | 0 live rows (dev) BUT production data unknown; contract preservation principle (TECH-004 ratified "preserve exactly"); greenfield rewrite contradicts additive discipline | **REJECTED** — additive discipline (ADR-028, all 12 BCMPs) + contract preservation outweigh; no evidence of benefit |

**No implementation architecture is selected in this Discovery** — but the evidence ranking is A >= B > C > D, with A contingent on the Board policy set.

## SECTION 18 — DECISION MATRIX (evidence-scored, 1-5)

| Criterion | A in-place | B preserve | C re-anchor | D redesign |
|---|---|---|---|---|
| DDD boundary clarity | 4 (patterns frozen) | 2 (no aggregate) | 3 (person_id unresolved) | 4 |
| Identity ownership | 4 (unchanged) | 3 (orphan risk stays) | 5 (sole carrier) | 5 |
| Tenant integrity | 5 (5x precedent) | 3 (join-scope, certified) | 5 | 5 |
| Legacy dependency reduction | 3 (anchor remains) | 1 (unchanged) | 5 (users row retired) | 5 |
| API compatibility | 5 (contract preserved) | 5 | 2 (re-mapping needed) | 2 |
| Migration complexity | 4 (additive, 0 rows) | 5 (none) | 2 | 1 |
| Business-policy clarity | 4 (after P-decisions) | 3 (gap persists) | 2 (P-7 unresolved) | 2 |
| Certified regression risk | 4 (5x precedent) | 5 | 2 | 1 |
| Operational reversibility | 4 (additive reversible) | 5 | 2 | 1 |
| Future extensibility | 4 | 2 | 4 | 4 |
| **TOTAL** | **41** | **34** | **32** | **30** |

**Winner: A — Teacher modernization in place** (contingent on Board policy P-1...P-3/P-8/P-10). Not an implementation mandate — the ADR-041 Decision Matrix is the next step.

## SECTION 19 — PHASE-0 EXIT

**Decision: GO — evidence supports ADR-041 Decision Matrix / ARB preparation.**

Triggering evidence (all verified): (1) the last tenant-less, version-less legacy business table with a certified 5-method contract; (2) a verified live operational gap (R-01: orphan ACTIVE principal with live perms); (3) Identity machinery (TERMINATED/deleted_at/revoked_at/valid_until) ready to map; (4) 5x additive modernization precedent; (5) 0 FK consumers / 0 live rows — lowest-risk modernization target in the program; (6) policy questions cleanly separable (Section 15) — none require architecture invention.

**If GO, ADR-041 must ratify (explicit list):**
1. Modernization scope: `teachers` additive tenant_id/version (+ optional is_active) mirror per ADR-028; anchor `users` row treatment (retain vs migrate profile) — P-10.
2. Lifecycle semantics: DELETE = business termination + **mapped identity action** (P-1): deactivate (SUSPENDED/TERMINATED) vs revoke Teacher assignment vs leave (rejecting deactivation would ratify R-01 as acceptable).
3. Post-delete authentication (P-2) and role survival (P-3) — the direct consequence rules of P-1.
4. Profile ownership (P-7): Teacher BC carries profile columns vs Identity extension — determines whether the anchor row persists.
5. Reactivation semantics (P-8): re-join path (identity status restore + assignment restore) and email handling.
6. `is_active` two-flag divergence resolution (R-03): API reporting source.
7. New/changed permission codes if deactivation replaces delete (seed delta; RBAC architecture unchanged).
8. API contract guarantees: 2 paths/5 methods preserved, response shape, 403/404/409 parity, additive-only events (per BCMP pattern) — compatibility constraints from Section 10.
9. Migration guard: single additive head; scratch-PG certification pattern (BCMP-009...012 precedent).

## SECTION 20 — FINAL OUTPUT

```
TEACHER BCMP PHASE-0 DISCOVERY

Current Teacher boundary: legacy ORM row (9 cols) + legacy users anchor row
  (profile + sentinel + school_id FK) + router-scoped _TeacherAnchor; NO
  aggregate, NO domain layer, NO tenant_id/version/is_active on teachers;
  tenant via users.school_id join (certified behavior)

Legacy dependencies: teachers->users FK (load-bearing), users->schools FK
  (tenant anchor), sentinel password_hash (no auth role), email string
  coupling to identity; lessons snapshot teacher_id/teacher_name (frozen,
  no FK)

Identity ownership: AUTHORITATIVE for authentication (identity_users +
  identity_credentials + status gate), roles + tenant membership
  (identity_role_assignments), claims (TECH-003); legacy sentinel never
  consulted; Identity models TERMINATED/SUSPENDED/LOCKED/deleted_at/
  revoked_at but Teacher delete never invokes them

Tenant state: CERTIFIED behavior, LEGACY column placement (join-scoped);
  no client tenant input; cross-tenant 403/403/403; list isolated;
  create binds school_id=tenant_id

Live API: 2 paths / 5 methods (POST/GET/GET{id}/PUT/DELETE) — certified
  TECH-004 contract; 200/401/403/404/409/422; 3 rows per POST (1 identity
  + 1 anchor + 1 teacher); DELETE = hard-delete business+anchor, identity
  principal + role + credentials survive ACTIVE

Delete semantics: HARD DELETE (business rows) + NOTHING on identity =
  orphan ACTIVE principal with live Teacher perms (R-02/INFO-03, verified
  live by t004 PG smoke)

0-importer/runtime status: legacy TeacherService/Repository retired
  (TECH-004/005); 0 live legacy services; 0 FK consumers of teachers;
  dev rows: teachers 0 / users 1 (admin anchor) / schools 1 / lessons 0

Key risks: R-01 orphan-principal authorization gap (MEDIUM-HIGH);
  R-02 dual unique email drift; R-03 reporting-only is_active; R-04
  assumed-semantics modernization; R-05 anchor profile ownership;
  R-06 thin live-data test surface

Board decisions required (P-set): P-1 DELETE vs deactivation; P-2
  post-delete authentication; P-3 Teacher role survival; P-7 profile
  ownership; P-8 reactivation semantics; P-10 modernization scope

Viable options: A in-place modernization (41) / B preserve (34) /
  C re-anchor around Identity (32) / D redesign (30 — rejected:
  additive discipline + contract preservation + no evidence)

Recommended option: A — Teacher modernization in place (contingent on
  Board policy P-set; evidence-scored winner)

Phase-0 exit: GO

Next governance vehicle: ADR-041 (Decision Matrix -> ARB approval ->
  separate implementation authorization, Constitution section 12)

ADR-041: NOT CREATED
Implementation: NOT AUTHORIZED
BCMP-013 Scheduling: NOT AUTHORIZED
```

---

# FINAL GOVERNANCE CHECK

| Check | Result |
|---|---|
| HEAD unchanged | `a7672b66fc85657e89cc757c9b51be06ec5cfc1b` (verified at start and end) |
| Only discovery artifact created | `verification/TEACHER_BCMP_PHASE0_DISCOVERY.md` (sole new file) |
| No code changes | 0 tracked modifications |
| No tests changed | 0 |
| No schema/migration changes | 0 |
| No API changes | 0 |
| No seed changes | 0 |
| No ADR created | ADR-041 NOT CREATED |
| No registers modified | PROJECT_STATUS/HANDOFF/CHANGELOG/ADR_INDEX untouched |
| No commits | 0 |

# FINAL VERDICT

Evidence supports ADR preparation:

✓ **TEACHER BC PHASE-0 DISCOVERY COMPLETE**

**GO** — Decision Matrix / ADR-041 preparation authorized as a separate
governance act. ADR-041 must ratify the Section 19 itemized set
(modernization scope, DELETE->identity mapping, post-delete auth, role
survival, profile ownership, reactivation, is_active source, permission
deltas, additive migration guard). No implementation authorized by this
document. BCMP-013 Scheduling remains NOT AUTHORIZED.
