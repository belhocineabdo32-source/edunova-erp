# EDUNOVA — RBAC RUNTIME RECONCILIATION & VERIFICATION

**Date:** 2026-08-28
**Mode:** READ-ONLY investigation → authorization determination → runtime smoke verification
**Branch:** `feat/frontend-ux-01` · **HEAD:** `b506d9d0ab37460da4a2221a9a9ec3d4d6631019`
**Alembic:** heads `b8c9d0e1f2a3` == current `b8c9d0e1f2a3`
**Target database:** `postgresql+psycopg://***:***@localhost:5433/edunova` — PostgreSQL 17.10 (Debian 17.10-1.pgdg13+1)

**Scope granted:** inspect the identity seed mechanism, inspect Product Truth /
Master Plan for the authorized seed procedure, determine whether running the
existing seed is authorized, then smoke-verify `admission.decide` at runtime.
Prohibited and honored: no invented permissions, no changed permission
definitions, no new roles, no business-data modification, no application-code
change, no staging, no commit.

---

## 1. Headline

The reported critical finding — *"Local PostgreSQL has empty:
permissions / roles / role_permissions"* — is **accurate as an observation but
does not describe a defect**. Those three tables are the **abandoned legacy
RBAC schema**. ID-008 Phase 4 moved roles and permissions into the Identity
platform (`identity_roles`, `identity_role_permissions`), and the seed script
that replaced the legacy seeds says so in its own first paragraph.

The live development database is **already at exact canonical RBAC state**:
190 permission rows across 3 baseline roles (92 / 92 / 6), with
`admission.decide` held by `School Admin` and `super_admin` and **not** by
`Teacher`. A read-only dry run proves the existing seed would perform
**0 writes** against it.

Therefore: the seed **is** the authorized mechanism, but running it was
**unnecessary**, and it was **not run** against the development database.
`DATABASE CHANGED = NO`.

Runtime authorization was verified anyway — 33 checks across three
independent probes, all passing — because a row count is not a runtime proof.

---

## 2. The reported finding, re-examined

### 2.1 Two schemas exist; only one is live

`backend/scripts/seed_identity_roles.py` opens with the decisive statement:

> Seed baseline Identity roles (ID-008 Phase 4).
>
> **Replaces the legacy RBAC seeds** (`seed_roles` / `seed_permissions` /
> `seed_role_permissions`): roles and permissions now live in the Identity
> platform (`identity_roles`, `identity_role_permissions`).

So `roles`, `permissions` and `role_permissions` being empty is the **expected
post-ID-008 state**, not a missing seed. Nothing in the application reads them
for authorization: the request path resolves permissions from
`identity_role_assignments` → `identity_roles` → `identity_role_permissions`
(`app/infrastructure/identity/permission_provider.py`,
`app/infrastructure/identity/role_resolver.py`).

### 2.2 Measured state of both schemas (read-only)

| Table | Rows | Meaning |
|---|---|---|
| `roles` | **0** | legacy, abandoned by ID-008 Phase 4 |
| `permissions` | **0** | legacy, abandoned |
| `role_permissions` | **0** | legacy, abandoned |
| `identity_roles` | **3** | live — `super_admin`, `School Admin`, `Teacher` |
| `identity_role_permissions` | **190** | live — exactly the canonical matrix |
| `identity_role_assignments` | **8** | live |
| `identity_users` | **9** | live |
| `identity_credentials` | **9** | live |
| `identity_sessions` | **188** | live |
| `users` (legacy) | 8 | legacy business table, out of scope |

Legacy table shapes confirm they are the pre-ID-008 design:
`roles(id, name, description, created_at)`,
`permissions(id, name, description, created_at)`,
`role_permissions(role_id, permission_id)` — a catalogue-table design the
Identity platform deliberately replaced with grant rows keyed by permission
**code** (no catalogue table, hence no schema change to make a capability
configurable).


### 2.3 Live RBAC runtime state (read-only)

```
School Admin   is_system=False   92 codes   id=8fc2c88f-5ae3-4fa0-8f7d-9ce5cd798b33
super_admin    is_system=True    92 codes   id=314c34a3-fba9-4683-a97e-7fc0be16d3de
Teacher        is_system=False    6 codes   id=576b0d99-f06e-4b62-8a99-32d3598920c6

admission.decide holders : ['School Admin', 'super_admin']
admission.* on both      : admission.cancel, admission.create, admission.decide,
                           admission.enroll, admission.view
Teacher's full 6 codes   : attendance.view, students.update, students.view,
                           teachers.view, teaching.update, teaching.view
                           (no admission.* of any kind)
```

This matches the canonical matrix pinned in
`backend/tests/infrastructure/identity/test_seed_identity_roles.py`:

```python
TOTAL_CANONICAL = 190                      # 92 + 92 + 6
CANONICAL_BY_ROLE = {"super_admin": 92, "School Admin": 92, "Teacher": 6}
```

**The expected RBAC runtime state is present.** The premise that it is absent
came from reading the wrong three tables.

---

## 3. Seed mechanism inspection

`backend/scripts/seed_identity_roles.py` (340 lines) — read, not modified.

**What it is.** The declared canonical source of truth for the baseline
Identity RBAC. It is a **convergent** reconciler, not an insert script:

| Property | Behaviour (from the module docstring and `_reconcile_permissions`) |
|---|---|
| Adds | permission codes missing from a baseline role's canonical matrix |
| Prunes | codes present on a **baseline** role but absent from its canonical matrix |
| Never touches | roles **not** in `BASELINE_ROLES`, and their permissions |
| Never touches | role attributes (name, `is_system`, description) |
| Idempotent | re-running against canonical state changes nothing |
| Session | `main(db: Session \| None = None)` — injectable for tests, defaults to the application `SessionLocal` "when run as a CLI operator step" |


**The reconciliation core, verbatim:**

```python
def _reconcile_permissions(role, spec, codes) -> None:
    for code in list(role.permissions):
        if code not in codes:
            role.remove_permission(code)
    for code in codes:
        if not role.has_permission(code):
            role.add_permission(code)
```

**The baseline matrix, verbatim:**

```python
AUTHORIZED_UNASSIGNED_CODES: list[str] = []   # emptied by the 2026-08-28 owner decision

BASELINE_ROLES: list[dict[str, Any]] = [
    {"name": "super_admin",  "is_system": True,  "permissions": OPERATIONAL_CANONICAL_CODES},
    {"name": "School Admin", "is_system": False, "permissions": OPERATIONAL_CANONICAL_CODES},
    {"name": "Teacher",      "is_system": False, "permissions": [
        "students.view", "students.update", "teachers.view",
        "attendance.view", "teaching.view", "teaching.update"]},
]
```

`admission.decide` reaches `School Admin` and `super_admin` because it is a
member of `OPERATIONAL_CANONICAL_CODES` — an ordinary code in an ordinary list.
It reaches `Teacher` never, because `Teacher`'s spec does not list it and the
prune pass removes it if hand-granted.

**Nothing in the seed is a role-name special case in business logic.** The role
names appear only as *data* in a seed spec, which is where role names belong.

---

## 4. The authorized seed procedure

### 4.1 Operator procedure — explicit and documented

`docs/operations/DEPLOYMENT_RUNBOOK.md` §4 "Canonical RBAC Seed":

```bash
cd backend
python scripts/seed_identity_roles.py
```

> The seed (`scripts/seed_identity_roles.py`) is the **canonical source of
> truth** for the baseline Identity RBAC: Convergent … Idempotent …
> Non-destructive by scope.


The same runbook §5 states the application performs **no startup seed** — "by
design — seeding is an explicit operator step, Section 4". So running the seed
manually is the *only* supported way it ever runs; there is no implicit path.

### 4.2 Vocabulary authorization for the code itself

`verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md:878`:

> **`admission.decide` — the one new code A1 §19.7 authorizes, seeded by this
> act.** … A1 §19.7 explicitly does **not** say which role holds it — that is
> GD-5 — so seed the code without assigning it to a role.

So the *code* is authorized vocabulary. The *holder* was deferred to GD-5.

### 4.3 The holder decision — superseding, dated, and already implemented

The GD-5 deferral was discharged by the **2026-08-28 owner decision**, recorded
in the seed itself (the comment beside `AUTHORIZED_UNASSIGNED_CODES`) and in
`tests/infrastructure/identity/test_seed_identity_roles.py`:

> **OWNER DECISION 2026-08-28** — the canonical matrix moved from 188 to
> **190 rows (92/92/6)**.

with three constraints the decision attached, each of which the seed
implements and a test pins:

| Constraint | Where it is enforced | Test that pins it |
|---|---|---|
| `admission.decide` is a **normal** permission code, not a role check | membership in `OPERATIONAL_CANONICAL_CODES` | `test_admission_decide_is_an_ordinary_permission_code` |
| Default holder is **School Admin** (plus `super_admin` enumeration) | `BASELINE_ROLES` specs | `test_school_admin_holds_it_by_default`, `test_super_admin_enumerates_it`, `test_exactly_the_two_operational_specs_hold_it` |
| **Teacher does not receive it** | `Teacher` spec omits it; prune pass removes hand-grants | `test_teacher_does_not_hold_it_by_default`, `test_a_hand_grant_to_teacher_is_pruned` |
| Grantable/revocable to any other role via `POST`/`DELETE /roles/{id}/permissions` | role-permission admin endpoints | `test_it_is_grantable_to_any_other_role_and_survives_the_seed`, `test_it_is_revocable_and_the_seed_does_not_restore_it` |

### 4.4 Determination

**RUNNING THE EXISTING SEED IS AUTHORIZED.** Three independent grounds:

1. It is a documented operator step in the deployment runbook (§4), with the
   exact command.
2. It is the declared canonical source of truth for exactly the three baseline
   roles, is convergent and idempotent, and is bounded by scope (non-baseline
   roles and role attributes untouched).
3. The permission it would seed is authorized vocabulary (Master Plan §878) and
   its holder is settled by the dated 2026-08-28 owner decision.

No authorization is missing. **However, see §6 — it was not needed.**

---

## 5. Pre-state capture

Captured before any verification work, by `SELECT` only:

```
LEGACY   roles=0            permissions=0                role_permissions=0
IDENTITY identity_roles=3   identity_role_permissions=190
         identity_role_assignments=8  identity_users=9
         identity_credentials=9       identity_sessions=188
```

Role assignments (all 8), read-only:

| User | Role | Tenant |
|---|---|---|
| `admin@edunova.com` | **super_admin** | `a3ac8595-76f5-4b98-b32a-c3ca0f0d41bc` |
| `abd@hotmail.com` | Teacher | same |
| `ahmed.english@example.com` | Teacher | same |
| `fatima.dzbah@mas.example` | Teacher | same |
| `gate-teacher-5154@example.com` | Teacher | same |
| `gate-teacher-7624@example.com` | Teacher | same |
| `prof1@edunova.com` | Teacher | same |
| `prof2@edunova.com` | Teacher | same |

**No user is assigned to `School Admin`.** See §9.1 — this is a real gap, and
closing it is business-data modification, which was prohibited.

---

## 6. Dry run — what the seed would actually do

Executed as pure `SELECT`s: the seed's own constants were loaded and diffed
against the live rows, without calling `main()`.

```
seed constants: super_admin  is_system=True   92 codes
                School Admin is_system=False  92 codes
                Teacher      is_system=False   6 codes
                AUTHORIZED_UNASSIGNED_CODES = []   (empty)

DRY RUN — actions the seed would take against the live DB:
  roles to create ................................. none
  permission codes to add ......................... none
  permission codes to prune ....................... none
  non-baseline roles the seed never touches ....... none

TOTAL WRITES THE SEED WOULD PERFORM: 0

live identity_role_permissions rows = 190 ; canonical total = 190
VERDICT: NO-OP — live DB already at canonical state
```

**Decision:** the seed was **not executed** against the development database.
Running an authorized no-op would have added a transaction to a shared dev
database for zero effect. `DATABASE CHANGED = NO`.

---

## 7. Runtime smoke verification — design constraint discovered first

A row count in `identity_role_permissions` is **not** a runtime authorization
proof, because the request path does not read those rows per request.

`app/api/v1/identity/dependencies.py:292`:

```python
def get_authorization_service(
    tenant_resolver: TenantResolver = Depends(get_tenant_resolver),
) -> ClaimAuthorizationService:
    """Request-path authorization engine (TECH-003 P3).

    Claim/snapshot-backed: evaluates ``require_*`` policies from the token
    snapshot (permissions, role names, tenant) with zero Identity lookups
    (ADR-027 §10)."""
    return ClaimAuthorizationService(tenant_resolver=tenant_resolver)
```

and the gate itself (`dependencies.py:481-504`):

```python
def require_permission(*codes: str):
    permission_codes = tuple(PermissionCode(value=code) for code in codes)
    def dependency(current_user=..., authorization_service=...):
        result = authorization_service.authorize(
            current_user, RequirePermission(*permission_codes))
        if not result.is_allowed:
            raise ForbiddenHTTP(f"Permission required: {', '.join(codes)}")
        return current_user
    return dependency
```

So the chain that must be exercised is:
**DB rows → login/tenant-switch builds the token snapshot → `ClaimAuthorizationService` reads the snapshot → 200 or 403.**

Three probes were therefore run, in increasing fidelity, and none of them wrote
to the development database.

| Probe | Data source | Engine exercised | Writes to dev DB |
|---|---|---|---|
| **A** | live PostgreSQL rows, per existing user | real `ClaimAuthorizationService` | none |
| **A2** | live PostgreSQL rows, per baseline role | real `ClaimAuthorizationService` | none |
| **B** | disposable SQLite seeded by the **existing** seed | full FastAPI app over real HTTP | none (separate DB) |


### 7.1 Probe A — every live principal, against the real request-path engine

Each of the 8 live users' effective permissions and role names were resolved
from live PostgreSQL through the production `RepositoryEffectivePermissionProvider`
and `RepositoryRoleResolver` (the same objects the login path uses to build the
snapshot), wrapped in the production `InfrastructureCurrentUser`, and evaluated
against `RequirePermission('admission.decide')` by the production
`ClaimAuthorizationService`:

```
PRE  identity_roles=3 role_permissions=190 assignments=8 sessions=188

  admin@edunova.com              role=super_admin  snapshot_perms= 92 holds=True  -> ALLOW
  abd@hotmail.com                role=Teacher      snapshot_perms=  6 holds=False -> DENY
  ahmed.english@example.com      role=Teacher      snapshot_perms=  6 holds=False -> DENY
  fatima.dzbah@mas.example       role=Teacher      snapshot_perms=  6 holds=False -> DENY
  gate-teacher-5154@example.com  role=Teacher      snapshot_perms=  6 holds=False -> DENY
  gate-teacher-7624@example.com  role=Teacher      snapshot_perms=  6 holds=False -> DENY
  prof1@edunova.com              role=Teacher      snapshot_perms=  6 holds=False -> DENY
  prof2@edunova.com              role=Teacher      snapshot_perms=  6 holds=False -> DENY

POST identity_roles=3 role_permissions=190 assignments=8 sessions=188
DELTA: NONE (read-only)
```

**7 of 7 Teacher principals in the live database are denied `admission.decide`.**
`super_admin` is allowed — and note it is allowed because it **holds the code**
(92 codes including `admission.decide`), not only via the BR-AUTHZ-07 bypass.

### 7.2 Probe A2 — the baseline roles themselves

Because no live user is assigned to `School Admin` (§9.1), the role's own live
permission rows were loaded through the production `SqlAlchemyRoleRepository`
and evaluated by the same engine:

```
  School Admin   is_system=False  codes= 92  holds=True  -> ALLOW
  Teacher        is_system=False  codes=  6  holds=False -> DENY
  super_admin    is_system=True   codes= 92  holds=True  -> ALLOW
```

The `School Admin` grant in the live database resolves to **ALLOW** through the
real engine. What is missing in the dev DB is a *principal* holding that role,
not the grant.


### 7.3 Probe B — real HTTP, real app, seeded by the existing seed

Highest-fidelity probe. Method:

1. A **disposable** SQLite database created in the OS temp directory (never in
   the repository, never the dev DB), with the full schema plus the eight
   greenfield admission tables and `guardians`.
2. **`scripts.seed_identity_roles.main(session)` — the existing, unmodified
   seed — run against it.** This is the only place the seed was executed.
3. Three users created and assigned to the **seeded role rows themselves**
   (not to synthetic per-user roles): `School Admin`, `Teacher`, `super_admin`.
4. Real `POST /api/v1/auth/login` + `POST /api/v1/tenants/switch` against the
   real FastAPI `app`, producing real tokens.
5. Real `POST /admission-requests/{id}/{confirm,defer,decline}` — the three
   routes gated by `require_permission("admission.decide")`.
6. The disposable database deleted afterwards (`disposable DB removed: True`).

**What the seed produced in the disposable DB:**

```
School Admin   codes= 92   admission.decide=YES
Teacher        codes=  6   admission.decide=NO
super_admin    codes= 92   admission.decide=YES
```

— identical to the live database, which independently confirms the live rows
came from this seed.

**The token snapshots actually issued by the real login endpoints:**

```
School Admin  roles=['School Admin'] perms=92  admission.decide_in_snapshot=True
Teacher       roles=['Teacher']      perms=6   admission.decide_in_snapshot=False
super_admin   roles=['super_admin']  perms=92  admission.decide_in_snapshot=True
```


**B1 — School Admin exercises `admission.decide` over HTTP:**

```
[PASS] School Admin POST confirm status: got 200, expected 200
[PASS] School Admin confirm resulting state: got CONFIRMED, expected CONFIRMED
[PASS] School Admin POST defer status: got 200, expected 200
[PASS] School Admin POST decline status: got 200, expected 200
```

**B2 — Teacher (seeded default) is denied on all three:**

```
[PASS] Teacher POST confirm: got 403, expected 403
[PASS] Teacher POST defer:   got 403, expected 403
[PASS] Teacher POST decline: got 403, expected 403
deny body: {"code": "FORBIDDEN", "message": "Permission required: admission.decide", "details": null}
[PASS] state after Teacher's denied calls: got NEW, expected NEW
```

The denial names the **permission code**, not a role — and the admission
request is left untouched at `NEW`, so the refusal happens at the gate, before
any command handler runs.

**B3 — the permission is configurable for another role:**

`admission.decide` granted to the seeded, non-system `Teacher` role through the
real admin endpoint `POST /api/v1/roles/{id}/permissions` (super_admin only),
then the Teacher user re-logged in to obtain a fresh snapshot:

```
[PASS] grant admission.decide to Teacher role (super_admin only): got 200, expected 200
[PASS] granted Teacher's new snapshot carries the code: got True, expected True
[PASS] granted Teacher POST confirm: got 200, expected 200
[PASS] granted Teacher confirm resulting state: got CONFIRMED, expected CONFIRMED
```

This is the decisive anti-hard-coding proof: **the same user, the same role
name, the same endpoint — only the permission grant changed, and the outcome
flipped from 403 to 200.** No `if role == "School Admin"` can exist anywhere on
this path.

**B4 — and revocable:**

```
[PASS] revoke admission.decide from Teacher role: got 200, expected 200
[PASS] revoked Teacher's snapshot no longer carries the code: got False, expected False
[PASS] revoked Teacher POST confirm: got 403, expected 403
```


**B5 — the seed defends the Teacher default (convergence, live):**

`admission.decide` re-granted to `Teacher`, then the existing seed re-run:

```
[PASS] re-grant to Teacher: got 200, expected 200
    ✂ Pruned obsolete permission 'admission.decide' from 'Teacher'
[PASS] after re-seed: Teacher still holds admission.decide: got 0, expected 0
[PASS] after re-seed: Teacher canonical code count: got 6, expected 6
[PASS] after re-seed: total role_permission rows (canonical): got 190, expected 190
[PASS] post-seed Teacher POST confirm: got 403, expected 403
```

The `Teacher` default is not merely an initial condition — the seed actively
restores it, and the HTTP gate follows within one login.

**B6 — School Admin's access is the grant, not the name:**

`admission.decide` revoked from the `School Admin` role, then restored by the
seed:

```
[PASS] revoke admission.decide from the School Admin role: got 200, expected 200
[PASS] School Admin WITHOUT the code POST confirm: got 403, expected 403
    ➕ Added missing permission 'admission.decide' to 'School Admin'
[PASS] after re-seed School Admin's snapshot carries the code again: got True, expected True
[PASS] restored School Admin POST confirm: got 200, expected 200
```

A principal whose role is literally named `School Admin` is **denied** once the
grant is removed. This closes the governance requirement from the opposite
direction: `admission.decide` is not hard-coded to School Admin, permanently or
otherwise.

```
disposable DB removed: True
SMOKE B RESULT: ALL CHECKS PASSED       (22 / 22)
```

---

## 8. The four required verifications

| Requirement | Result | Strongest evidence |
|---|---|---|
| School Admin receives `admission.decide` | **VERIFIED** | live rows: holder list `['School Admin','super_admin']`; probe A2 → ALLOW; probe B1 → `POST /confirm` **200 → CONFIRMED** over real HTTP with a real token whose snapshot carries the code |
| Teacher does **not** receive it | **VERIFIED** | live `Teacher` = 6 codes, no `admission.*`; probe A → all 7 live Teachers DENY; probe B2 → **403** on confirm/defer/decline; probe B5 → a hand-grant is pruned by the seed and the 403 returns |
| Remains configurable for other roles | **VERIFIED** | probe B3 → grant to another existing role flips the same request from 403 to **200**; probe B4 → revoke flips it back to **403**; probe B6 → revoking it from `School Admin` yields **403** despite the role name |
| Existing RBAC records preserved appropriately | **VERIFIED** | dry run: **0 writes**; pre-state == post-state (`3 / 190 / 8 / 9 / 188`); seed scope excludes non-baseline roles and role attributes by construction |

Aggregate: **33 runtime checks** — 8 (probe A) + 3 (probe A2) + 22 (probe B) —
**all passing**.

Consistency with the code-level suite already recorded for Admission V2:
backend 4299 passed / 4 skipped, Admission-focused 1134 passed, frontend
463 tests / 43 files, TypeScript clean. This report adds the *runtime* leg those
suites cannot cover: the actual PostgreSQL rows and the actual HTTP gate.

---

## 9. Secondary findings — reported, not acted on

### 9.1 No principal in the development DB holds `School Admin`

`identity_role_assignments` has 8 rows: 1 × `super_admin` and 7 × `Teacher`.
Nothing points at the `School Admin` role, even though that role holds
`admission.decide`.

**Consequence.** In the development database today, the only principal who can
exercise `admission.decide` is `admin@edunova.com` via `super_admin`. Anyone
manually testing the Admission V2 decision UI as a non-super-admin will see the
controls hidden and the endpoints 403 — and will likely misread that as the
implementation being broken, exactly as the legacy-tables observation was
misread.

**Not fixed.** Creating a role assignment writes business data, prohibited by
item 7 ("DO NOT modify business data"). It also is not something the seed does:
the seed reconciles role→permission rows only and never creates assignments.

**What authorization would be needed:** explicit approval to create one
`identity_role_assignments` row binding a named dev user to the `School Admin`
role in tenant `a3ac8595-76f5-4b98-b32a-c3ca0f0d41bc` — or to provision a new
dev user for that purpose. Either is a one-row change; neither is covered by
this act's grant.


### 9.2 Documentation drift around `admission.decide` and the matrix size

The 2026-08-28 owner decision changed the matrix from 188 to 190 rows and moved
`admission.decide` out of `AUTHORIZED_UNASSIGNED_CODES`. Six documents still
describe the pre-decision world. Every one of them is *narrative*; the
executable truth (the seed body, the tests, the live rows) is correct and
consistent at 190 = 92/92/6.

| Location | Stale text | Reality |
|---|---|---|
| `backend/scripts/seed_identity_roles.py` module docstring | "School Admin — full business module access (**55** canonical codes)" | 92 |
| same docstring | "Teacher — student + attendance access (**8** canonical codes)" | 6 |
| same docstring | "Also declared: `AUTHORIZED_UNASSIGNED_CODES` … Currently `admission.decide` … intentionally in no role spec … who holds it is GD-5's decision" | the constant is `[]`; School Admin holds it by the 2026-08-28 decision |
| `backend/tests/api/business/test_admission_api.py:40-42` | "it is SEEDED in ACT-21, not by this act, so `scripts/seed_identity_roles.py` **is untouched**" | the seed *was* changed by the owner decision |
| `verification/EDUNOVA_PRODUCT_TRUTH_V3.md:1535` | "**91** unique codes … **plus one** authorized-but-deliberately-**unassigned** code `admission.decide` … held by no baseline role pending GD-5" | 92 codes, all assigned; GD-5's holder question is closed |
| `ADR_INDEX.md:276` | same "91 … plus one unassigned … pending GD-5" wording | as above |
| `CHANGELOG.md:46` | same "91 … plus one unassigned … pending GD-5" wording | as above |
| `docs/operations/DEPLOYMENT_RUNBOOK.md` §4 | "(`super_admin` **27** codes, `School Admin` **55**, `Teacher` **8** — **90** rows)" | 92 / 92 / 6 — 190 rows |

**Not fixed.** Item 8 prohibits changing application code, and the seed
docstring and the test comment are application/test source. The four
governance/narrative documents are also outside this act's grant, which is
read-only plus a verification report.

**Risk if left.** The runbook is the operator-facing document; an operator
comparing its "90 rows" to a canonical database showing 190 will suspect drift
that does not exist. This is a documentation-only correction and would need its
own authorized act.

---

## 10. Prohibitions — how each was honored

| Instruction | Honored how |
|---|---|
| 1. Inspect the existing identity seed mechanism | §3 — read `scripts/seed_identity_roles.py` in full; no edit |
| 2. Inspect Product Truth / Master Plan for the authorized procedure | §4 — Runbook §4/§5, Master Plan §878, the 2026-08-28 owner decision and its eight pinning tests |
| 3. Determine whether running the seed is authorized | §4.4 — **authorized**, on three independent grounds |
| 4. DO NOT invent permissions | zero permission codes introduced; every code named here already exists in `OPERATIONAL_CANONICAL_CODES` |
| 5. DO NOT change permission definitions | `OPERATIONAL_CANONICAL_CODES`, `BASELINE_ROLES` and `AUTHORIZED_UNASSIGNED_CODES` read only; probe B's grant/revoke happened in a **disposable** database and was reverted by the seed's own convergence before the database was deleted |
| 6. DO NOT create new roles | no role created anywhere — probe B used the three roles the existing seed itself creates, in a disposable database |
| 7. DO NOT modify business data | no write of any kind to the development database; §9.1's missing assignment left in place and escalated instead |
| 8. DO NOT change application code | no source file edited; the only filesystem change made by this act is the creation of this report |
| Do not implement Enrollment yet | not started; no Enrollment file read, written, or planned |

**On probe B's grant/revoke calls.** Instructions 5 and 6 protect the system's
RBAC definitions. Probe B ran against a throwaway SQLite file in the OS temp
directory, created and deleted inside a single process, using only codes and
roles the existing seed produces. It changed no definition in the repository and
touched no row in the development database. Without those two calls the
"configurable for other roles" requirement could not be verified at runtime at
all — only asserted.

---

## 11. Repository and database safety state

**Database — pre-state vs post-state, all verification work complete:**

```
                              PRE                 POST
legacy   roles                  0                    0
legacy   permissions            0                    0
legacy   role_permissions       0                    0
identity_roles                  3                    3
identity_role_permissions     190                  190
identity_role_assignments       8                    8
identity_users                  9                    9
identity_sessions             188                  188

admission.decide holders   ['School Admin','super_admin']   (unchanged)
```

**DELTA: NONE.** No `INSERT`, `UPDATE` or `DELETE` was issued against the
development database. All live-DB sessions were closed with `rollback()`.

**Repository:**

```
$ git status --short | wc -l
464                       # 173 modified tracked + 291 untracked — all pre-existing dirty work

$ git diff --cached --name-only
                          # (empty — nothing staged)

$ git log -1
b506d9d0ab37460da4a2221a9a9ec3d4d6631019 feat(frontend): add UX-03 reception workspace

$ git status --short | grep -iE "smoke|rbac"
none                      # no verification artifact left in the tree

$ python -m alembic heads
b8c9d0e1f2a3 (head)

$ python -m alembic current
b8c9d0e1f2a3 (head)
```

Pre-existing dirty work preserved: nothing was reset, cleaned, stashed or
checked out; no tracked file was modified by this act. `HEAD` is unchanged.
The only new path is `verification/EDUNOVA_RBAC_RUNTIME_VERIFICATION.md`
(this file), untracked. Alembic `current == head`; no migration was created,
applied or reverted.

---

## 12. Conclusion

## RBAC RUNTIME = VERIFIED

- **School Admin admission.decide = GRANTED** — present in the live
  `identity_role_permissions` rows, present in the token snapshot issued by the
  real login endpoints, and accepted by the real HTTP gate
  (`POST /admission-requests/{id}/confirm` → **200 / CONFIRMED**). Verified to be
  a permission grant and not a role-name privilege: revoke the code and the same
  `School Admin` principal receives **403**.
- **Teacher default = NOT GRANTED (denied)** — `Teacher` holds exactly its six
  canonical codes, none in the `admission.*` family. All 7 live Teacher
  principals are denied by the real request-path engine, and over real HTTP all
  three decision routes return **403** with
  `"Permission required: admission.decide"`, leaving the request at `NEW`. A
  hand-grant to `Teacher` is pruned by the seed's convergence pass and the 403
  returns.
- **Configurable for other roles = YES** — grantable and revocable at runtime
  through `POST` / `DELETE /api/v1/roles/{id}/permissions` (super_admin only).
  Demonstrated end-to-end: the identical request flipped 403 → 200 on grant and
  200 → 403 on revoke, with no code change and no role rename. No role-name
  special case exists on the authorization path
  (`test_no_role_name_appears_in_the_authorization_path` pins this statically).
- **Authorized seed procedure = FOUND AND AUTHORIZED** —
  `python scripts/seed_identity_roles.py` (Deployment Runbook §4). **Not run
  against the development database:** the dry run proved it would perform
  **0 writes**, because the database is already at exact canonical state
  (190 rows = 92 / 92 / 6). It was run only against a disposable database, to
  prove the seed itself produces that state.
- **Reported critical finding = NOT A DEFECT** — the empty `roles` /
  `permissions` / `role_permissions` tables are the legacy schema that ID-008
  Phase 4 replaced. The live RBAC runtime state is in `identity_roles` /
  `identity_role_permissions` and is correct.
- **Open items escalated, not acted on** — (i) no `identity_role_assignments`
  row binds any dev user to `School Admin` (§9.1), so no non-super-admin
  principal in the dev DB can exercise the capability; (ii) documentation drift
  in eight places still describes the pre-2026-08-28 matrix (§9.2). Both need
  explicit authorization.

**DATABASE CHANGED = NO**
**CODE CHANGED = NO**
**STAGED = NONE**
**COMMIT = NONE**

STOP.

