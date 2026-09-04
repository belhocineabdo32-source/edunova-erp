# EDUNOVA — TEACHER IDENTITY GOVERNANCE GAP (GAP-2)

**Date:** 2026-08-30
**Mandate:** OWNER DECISIONS D-1 → D-5 FINAL GOVERNANCE RULING → *GAP RESOLUTION RULING*, deliverable **(C) GAP-2**
**Subject:** D-2 — `Identity Principal → Person → Teacher`
**Type:** GOVERNANCE DOCUMENTATION ONLY
**Status:** **BLOCKED — STOP.** No schema, no migration, no claim, no model change was made.

---

## 0. Binding constraints on this document

> Document the gap. **Do not invent any missing architectural rule.**

Accordingly, every statement below is either **traceable to code** (path:line)
or **traceable to a ratified/recorded governance source**, or is explicitly
marked **`NOT_DEFINED`**. Where a source *recommends* something, it is labelled
a recommendation and **not** treated as a decision.

**Nothing was implemented.** Specifically, and per the ruling: no
`teachers.person_id`, no `Person` aggregate, no new migration, no backfill, no
login-claim/JWT change, and no `teachers.user_id` workaround.

---

## 1. Source register

| ID | Source | Used for |
|---|---|---|
| **C-TEA-ENT** | `backend/app/domains/teachers/entities/teacher.py` | Teacher aggregate fields; ADR-041 §14 exclusions |
| **C-TEA-TBL** | `backend/app/infrastructure/persistence/teachers/teacher_tables.py` | Live `teachers` columns |
| **C-TEA-ORM** | `backend/app/models/teacher.py` | Legacy ORM view + the `users.id` FK |
| **C-TEA-API** | `backend/app/api/v1/teachers.py` | The actual provisioning sequence |
| **C-USR-ORM** | `backend/app/models/user.py` | Legacy `users` anchor; sentinel hash |
| **C-ID-ENT** | `backend/app/domains/identity/entities/user.py` | Identity `User` aggregate |
| **C-ID-TBL** | `backend/app/infrastructure/persistence/identity/tables.py` | `identity_users.person_id` column |
| **C-ID-AUTH** | `backend/app/infrastructure/identity/authentication_service.py` | Login claim assembly |
| **C-ID-TOK** | `backend/app/application/identity/services/token_service.py` | `TokenPayload` contract |
| **C-CUR** | `backend/app/infrastructure/current_user.py` | Claim → `ICurrentUser` mapping |
| **C-GRD** | `backend/app/domains/student/entities/guardian.py` | ADR-037 §18.4/§18.8 party-model prohibition |
| **C-REPO** | `backend/app/infrastructure/persistence/teachers/teacher_repository.py` | Tenant scoping |
| **G-PACK** | `verification/EDUNOVA_IDENTITY_V2_DECISION_PACK.md` §D-2 (lines 124–186) | D-2 evidence E2-1…E2-8, conflicts C-D2-A…D, options D2-A…D, open questions Q2-a…e |
| **G-PRE** | `verification/EDUNOVA_D1_D5_PRE_IMPLEMENTATION_REPORT.md` §2 (lines 55–81), §7 | STOP record; owner ruling text; change surface |
| **G-SCH** | `verification/EDUNOVA_SCHEDULE_INTERIM_IMPLEMENTATION_REPORT.md` §5 "DEFECT 3 — TEACHER IDENTITY (BOUNDARY HELD)" (via G-PACK E2-4) | "The two identifier spaces are **disjoint**" |

---

## 2. POINT 1 — The current Teacher identity model

### 2.1 What a Teacher *is* today

The `Teacher` aggregate (C-TEA-ENT:61–74) carries exactly:

`tenant_id`, `user_id`, `employee_code`, `first_name`, `last_name`, `email`,
`phone`, `specialization`, `qualification`, `hire_date`, `salary`,
`is_active`, `created_at`, `updated_at` — persisted with additive
`tenant_id` + `version` (C-TEA-TBL:37–62).

**There is no `person_id` and no `identity_user_id` field on Teacher.**
C-TEA-ENT:55–58 states the exclusion as ratified law:

> Unsupported vocabulary is intentionally absent (**ADR-041 §14**): … **no
> Universal Person** … — zero production evidence.

### 2.2 A teacher DOES already get a login-capable principal

This is the fact most easily mis-stated, so it is recorded precisely.
`POST /api/v1/teachers` (C-TEA-API:329–462) performs, in one request:

| Step | Code | Effect |
|---|---|---|
| 1 | C-TEA-API:344 | Identity global email-uniqueness gate (ADR-027) |
| 2 | C-TEA-API:354–360 | tenant-scoped `employee_code` gate |
| 3 | C-TEA-API:365–370 | `CreateUserCommand(email, password_hash)` → **Identity `User`, status PENDING** |
| 4 | C-TEA-API:391–393 | `ActivateUserCommand` → **ACTIVE, i.e. the teacher can authenticate** |
| 5 | C-TEA-API:403–419 | `role_repo.get_by_name("Teacher")` + `AssignRoleCommand(user_id, role_id, tenant_id)` = **tenant membership** (ADR-027 §4) |
| 6 | C-TEA-API:442 | `_TeacherAnchor.create_anchor_user` → a **legacy `users` row** |
| 7 | C-TEA-API:447–462 | `CreateTeacherCommand(user_id=str(user.id))` — `user` here is the **legacy anchor from step 6** |

So the docstring at C-TEA-API:330 is literal: *"exactly ONE Identity
principal + ONE legacy anchor + ONE Teacher row."*

**The gap is not that teachers have no principal. The gap is that the
principal's id is never stored.** `user_dto.id` from step 3
(C-TEA-API:388) is used for activation and role assignment and then
**discarded**. The value written to `teachers.user_id` is the *anchor's*
id, from a different table.

---

## 3. POINT 2 — The Identity principal model

### 3.1 The aggregate

`User` (C-ID-ENT:62–75) is a global aggregate with: `email`, `username`,
**`person_id: PersonId | None = None`**, `status`, `credentials`,
`audit_info`, and a `ConcurrencyToken`. Status machine (C-ID-ENT:34–47):
`PENDING → ACTIVE|TERMINATED`, `ACTIVE → SUSPENDED|LOCKED|TERMINATED`,
`SUSPENDED → ACTIVE|TERMINATED`, `LOCKED → ACTIVE|TERMINATED`,
`TERMINATED` terminal.

### 3.2 Membership and authorization

Per **ADR-027 §4**, role assignment *is* tenant membership:
`RoleAssignment(User × Tenant × Role)`. G-PACK E2-2 records the ratified
decision behind it:

> "Multi-tenancy per user — YES, **Option B**: global `User`, membership only
> via `RoleAssignment(User × Tenant × Role)`; **cross-school via `person_id`**.
> Email globally unique."

Authorization is claims-only with **zero Identity lookups per request**
(ADR-027 §10) against a **login-time snapshot** (TECH-003) — G-PACK E2-8.
The gate itself is a flat set membership (C-CUR:97–100):

```python
def has_permission(self, permission: str) -> bool:
    if self._is_system:
        return True
    return permission in self._permissions
```

### 3.3 The claim contract as it exists today

`_issue_access_token` (C-ID-AUTH:212–228) emits exactly:

`sub` (Identity user id) · `sid` · `jti` · `roles` (role **names**) ·
`permissions` (snapshot) · `username` · **`person_id`** · `tenant_id` ·
`snapshot_version` · `token_type` · `iat` · `exp` · `iss` · `aud`.

`InfrastructureCurrentUser.from_claims` (C-CUR:116–139) maps `sub → UserId`
and `person_id → PersonId`, exposing `ICurrentUser.person_id`
(C-CUR:52–56).

**`teacher_id` is not a claim and no field exists for it** (G-PRE:62) —
neither on `TokenPayload` (C-ID-TOK:59 area) nor on `ICurrentUser`.

**`person_id` is emitted only when populated** (C-ID-AUTH:219:
`str(user.person_id) if user.person_id else None`). For every
teacher-provisioned principal it is `None`, because step 3 of §2.2 passes no
`person_id`.

---

## 4. POINT 3 — Existing Person structures (an inventory, not a design)

| Artefact | Exists? | Evidence | Note |
|---|---|---|---|
| `PersonId` value object | **YES** | `app/domains/shared/identifier.py:34` | An identifier type **only** — no entity behind it |
| `User.person_id` field | **YES**, nullable, default `None` | C-ID-ENT:72 | |
| `identity_users.person_id` column | **YES**, `String(36)`, nullable | C-ID-TBL:26 | **Not a foreign key** — it references nothing |
| `person_id` on the create-user API | **YES** | `app/api/v1/identity/schemas.py:73` — *"Person ID from Admission BC"* | Operator-supplied on the request; not produced by Admission |
| `person_id` in the JWT | **YES** | C-ID-AUTH:219, C-CUR:132 | Always `None` for teachers (§3.3) |
| `person_id` populated by teacher provisioning | **NO** | C-TEA-API:365–370 | G-PRE:59 |
| `person_id` exposed on `/users/me` | **NO** | G-PACK E2-5 | |
| **A `persons` table** | **NO** | repo-wide search for `"persons"` in `backend/` → **no matches** | |
| **A `Person` entity / aggregate** | **NO** | Identity entities are `credential`, `role`, `role_assignment`, `session`, `user` (G-PRE:58) | |
| `Teacher.person_id` | **NO** | C-TEA-ENT:61–74 | |

### 4.1 Two ratified prohibitions stand in the way of creating one

Both are recorded architectural law, and both are stated in code:

1. **ADR-037 §18.4 / §18.8** (C-GRD:19–24) — the Students BC was permitted
   *"**one** entity with a name and a phone, not a party model"*; the document
   then names the forbidden vocabulary explicitly:

   > `persons`, `parties`, `party` and `PartyModel` **stay forbidden** (§18.8).

2. **ADR-041 §14** (C-TEA-ENT:55–58) — the Teacher BC excludes **"no Universal
   Person"** on the ground of *"zero production evidence"*.

### 4.2 The ratified purpose of `person_id` is NOT the teacher link

G-PACK E2-2 fixes it as **cross-school person identity**. G-PACK C-D2-B
records the consequence:

> `person_id`'s ratified purpose is **cross-school identity**. Reusing it as
> the teacher link is a scope extension **no source authorizes — and also no
> source forbids**. → class `UNKNOWN`

**This document does not resolve that.** It is owner question **Q2-d**.

---

## 5. POINT 4 — The `teachers.user_id` legacy relationship, exactly

| Property | Value | Evidence |
|---|---|---|
| Declared type | `String(36)`, `nullable=False` | C-TEA-TBL:40 |
| Legacy ORM view | `ForeignKey("users.id")`, **`unique=True`**, `nullable=False`, indexed | C-TEA-ORM:30–35 |
| Target table | **`users`** — the *legacy* table, **not** `identity_users` | C-TEA-ORM:31 |
| Value written | the id of the row created by `_TeacherAnchor.create_anchor_user` | C-TEA-API:442 → 451 |
| ORM relationship | `Teacher.user ↔ User.teacher` (`uselist=False`, 1:1) | C-TEA-ORM:71–74, C-USR-ORM:128–132 |
| Governance label | **IDENTITY/LEGACY ANCHOR — ADR-041 RT-4, retained** | C-TEA-API:40–43, 152–157; `app/application/teachers/dtos.py:13` |

### 5.1 What the anchor row actually contains

`create_anchor_user` (C-TEA-API:175–198) writes a `users` row with
`school_id`, `first_name`, `last_name`, `email`, `phone`, `is_active=True`,
and:

```python
password_hash=LEGACY_AUTH_DISABLED_HASH,   # "!legacy-auth-disabled"
```

C-USR-ORM:19–25 states the intent verbatim:

> The Identity platform owns credentials (`identity_credentials`). The legacy
> `users` row is retained only as the **business FK anchor** for the Teacher
> profile and dev provisioning (`create_admin`), so its NOT NULL
> `password_hash` column carries this **non-verifiable sentinel** instead of a
> usable hash. **Nothing authenticates against the legacy table anymore**
> (legacy auth stack retired by TECH-002).

And C-TEA-API:152–157: *"the `users` row that satisfies the legacy
`teachers.user_id` FK and the NOT NULL `password_hash` column … Nothing
authenticates against it."*

### 5.2 Additional structural facts about the anchor (used in §6)

| Fact | Evidence | Consequence |
|---|---|---|
| `users.school_id` is a **NOT NULL FK to `schools.id`** | C-USR-ORM:45–49 | An anchor row belongs to **exactly one school** |
| `users.email` is **globally UNIQUE** | C-USR-ORM:65–70 | One email ⇒ at most one anchor row, system-wide |
| `teachers.user_id` is **UNIQUE** | C-TEA-ORM:32 | One anchor ⇒ at most one Teacher row, system-wide |
| `users.is_superuser` exists on the legacy row | C-USR-ORM:91–95 | Dead authorization surface, unused by the claims model |

---

## 6. POINT 5 — Why `teachers.user_id` cannot be reused as the Identity link

Six independent reasons. Reason **R1** alone is dispositive; the rest explain
why it is also technically wrong, not merely disallowed.

### R1 — The owner forbade it (governance)

The D-2 ruling, as recorded at G-PRE:65:

> **no** `teachers.user_id` for Identity, **no** legacy auth, **no** role-name
> inference, **no** per-request Identity→Teacher DB lookup.

G-PRE:69 restates it: *"the owner forbids using `teachers.user_id` for
Identity mapping."*

### R2 — The two identifier spaces are disjoint (fact, not opinion)

Within a single `POST /api/v1/teachers` request, **two different rows in two
different tables** are created, each with an independently generated UUID:

* the Identity `User` — `user_dto.id` (C-TEA-API:388), PK default
  `uuid.uuid4()` in `identity_users`;
* the legacy anchor — `user.id` (C-TEA-API:442), PK default `uuid.uuid4()` in
  `users` (C-USR-ORM:35–39).

`teachers.user_id` receives the **second** one (C-TEA-API:451).
`current_user.user_id` at request time is the **first** one (`sub`,
C-CUR:127–131). G-PACK E2-4 recorded this already:

> `teachers.user_id` is the **legacy anchor FK**; "The two identifier spaces
> are **disjoint**".

So `WHERE teachers.user_id = <sub>` matches **nothing**, ever. There is no
join path — not a missing index, an absent relation.

### R3 — Reusing it revives a deliberately-killed path

G-PACK C-D2-C, class **`WRONG_MODEL`**:

> `teachers.user_id` already looks like the link, but it references the
> **frozen legacy** `users` table. Populating or reading it as an identity link
> would revive a path ADR-041 deliberately killed.

The table it points at authenticates nothing by construction (§5.1).

### R4 — The anchor is single-school; the principal is global

`users.school_id` is NOT NULL (C-USR-ORM:45–49), so an anchor row is bound to
one school. The ratified identity model is the opposite: a **global `User`**
with membership only through `RoleAssignment(User × Tenant × Role)`
(G-PACK E2-2). An anchor cannot express a principal that exists in two
tenants.

### R5 — The uniqueness constraints forbid the multi-school case outright

`users.email` UNIQUE globally + `teachers.user_id` UNIQUE (§5.2) ⇒ one email
maps to at most one anchor, which maps to at most one Teacher row. A person
teaching at two schools **cannot be represented at all** through this column,
whereas Identity explicitly supports it (email globally unique *per person*,
membership per tenant — G-PACK E2-2).

### R6 — It is a business FK, and something already depends on it

`teachers.user_id` is NOT NULL with a live FK and a 1:1 ORM relationship
(§5). Overwriting its meaning would change an existing persisted business
relationship rather than add a new one — outside anything the ruling
authorized, and a live-data change.

---

## 7. POINT 6 — The required future mapping

### 7.1 The canonical target, as ruled

G-PRE:65 records the owner's target verbatim:

> Canonical target `Identity Principal → Person → Teacher`; principal gets
> `teacher_id` in claims; **mapping stored once, resolved at login**; no
> `teachers.user_id` for Identity, no legacy auth, no role-name inference,
> **no per-request Identity→Teacher DB lookup**.

The person-first shape matches the designed account lifecycle (G-PACK E2-1):
`Person → Admission/HR → Create User → Assign Role → Activate → First Login →
… → Deactivate → Archive`.

### 7.2 The four recorded options (recorded, NOT chosen)

| Option | Shape | Source |
|---|---|---|
| **D2-A** Person-first | introduce/populate a `Person`; resolve `Principal → Person → Teacher` | G-PACK:154 |
| **D2-B** Teaching-owned FK | add nullable `teachers.identity_user_id`; Teaching BC owns the lookup | G-PACK:155 |
| **D2-C** Identity-owned mapping + claim | Identity holds the mapping and emits `teacher_id` in the login snapshot | G-PACK:156 |
| **D2-D** No link | teachers remain **non-principals** in V1; ACT-08 / T-6 enforcement / Teacher workspace formally dropped | G-PACK:157 |

G-PACK:174 offers a **recommendation** — D2-C over a single stored mapping,
with D2-A as the recorded target end state, because it is the only option
satisfying ADR-027 §10 / TECH-003 without a hot-path cross-BC read, and it does
not touch `teachers.user_id`. **A recommendation is not a decision. The choice
is `NOT_DEFINED` (Q2-b).**

### 7.3 What every option needs, and what no source supplies

| Required rule | State | Note |
|---|---|---|
| Which BC **owns** the mapping | **`NOT_DEFINED`** | ADR-020 cross-BC ownership question (Q2-c) |
| **Cardinality** of `Person → Teacher` | **`NOT_DEFINED`** | One Teacher row per school implies 1:N; no source states it. §9 shows why this is load-bearing |
| Whether `person_id` may carry it | **`UNKNOWN`** | G-PACK C-D2-B (Q2-d) |
| Whether teachers are principals in V1 **at all** | **`NOT_DECIDED`** | G-PACK C-D2-D (Q2-a) — see §7.4 |
| Where the mapping is **written** during provisioning | **`NOT_DEFINED`** | Provisioning today writes no such link (§2.2) |
| Behaviour for a principal who is **not** a teacher | **`NOT_DEFINED`** | |

### 7.4 The unresolved premise: do teachers log in at all?

G-PACK C-D2-D, class `NOT_DECIDED`, is upstream of everything above:

> Teacher-facing product intent (T-6, ACT-08, the work-queue Teacher persona,
> "single login portal") consistently assumes teachers **log in**; yet the
> Attendance Actor decision removed attendance recording from teachers, which
> was **the strongest reason for a teacher to log in**. Whether teachers are
> principals at all in V1 is **unstated**.

Recorded tension, not resolved here: provisioning *does* create an ACTIVE,
role-assigned, credential-bearing principal for every teacher (§2.2), so the
system already behaves as if the answer is "yes" while the governance answer is
"unstated".

---

## 8. POINT 7 — The required data migration (described, NOT executed)

G-PRE:76 records the surface for the person-first target:

> add `teachers.person_id` (nullable→backfilled); populate
> `identity_users.person_id`; a data-migration to establish the 1:1 mapping for
> existing teachers. **HIGH data-migration risk** (existing teachers must map
> deterministically).

### 8.1 Steps that would be required

| # | Step | State |
|---|---|---|
| 1 | Alembic revision adding the mapping column(s) — `teachers.person_id` (D2-A) or `teachers.identity_user_id` (D2-B) or a mapping table (D2-C) | **NOT WRITTEN** — depends on Q2-b |
| 2 | Populate `identity_users.person_id` for existing principals | **NOT WRITTEN** — blocked by Q2-d |
| 3 | Deterministic backfill correlating each existing Teacher row to its principal | **BLOCKED — see §8.2** |
| 4 | Change provisioning to write the link (all three rows in one transaction) | **NOT WRITTEN** |
| 5 | Decide the fate of the legacy anchor row | **`NOT_DEFINED` — see §8.3** |
| 6 | Tests: identity token, teacher provisioning, claim propagation | **NOT WRITTEN** (G-PRE:79) |

The additive-column precedent exists and would be followed: `tenant_id` was
added to `teachers` and *"backfilled from the"* legacy school reference
(C-TEA-TBL:17–22).

### 8.2 The backfill has no authorized key — this is the hard blocker

Because the id spaces are disjoint (§6 R2), the **only** value shared between
`identity_users`, `users` and `teachers` for an existing teacher is **`email`**
— present as `identity_users.email`, `users.email` (C-USR-ORM:65–70) and
`teachers.email` (C-TEA-TBL:47).

| Property of an email-based backfill | Assessment | Evidence |
|---|---|---|
| Is it authorized by any source? | **NO** | no source names a backfill key |
| Is `email` globally unique in both tables? | YES today | C-USR-ORM:65–70; ADR-027 email uniqueness |
| Is `email` **immutable**? | **NO** — `teachers.email` is an editable profile field on `PUT /teachers/{id}` | C-TEA-TBL:47, Teacher update surface |
| Can the three copies already be divergent in live data? | **UNKNOWN — not verified** | requires production inspection, out of scope here |

An email-based backfill is therefore a **correctness gamble on live
authorization data**, and inventing it is exactly what the ruling forbids. It
is recorded as **CONFLICT C-D2-F** in §12.

### 8.3 The anchor's fate is also undecided

If a real Identity link is added, `teachers.user_id` becomes redundant, yet it
is NOT NULL with a live FK and a 1:1 relationship (§5.2). Whether it is
retained (ADR-041 RT-4 says "retained"), frozen, or dropped is
**`NOT_DEFINED`**, and dropping it would be a destructive migration — outside
every authorization granted so far.

---

## 9. POINT 8 — The required login claim

### 9.1 The ruled constraint

`teacher_id` must arrive **in the claims**, resolved **at login** from a
mapping **stored once**, with **no per-request Identity→Teacher DB lookup**
(G-PRE:65). This is forced by ADR-027 §10 (claims-only, zero Identity lookups
per request) and TECH-003 (login-time claim snapshot) — G-PACK E2-8.

### 9.2 The exact code surface that would change

| Layer | File | Change |
|---|---|---|
| Token contract | C-ID-TOK:59 area (`TokenPayload`) | add a `teacher_id` field |
| Claim assembly | C-ID-AUTH:212–228 (`_issue_access_token`) | resolve and emit it, alongside `person_id` at :219 |
| Snapshot build | C-ID-AUTH:230–238 (`_build_login_snapshot`) | the resolution must be **per active tenant** — see §9.4 |
| Claim → identity | C-CUR:116–139 (`from_claims`) + C-CUR field block :36–44 | parse and expose it |
| Domain port | `app/domains/shared/current_user.py` (`ICurrentUser`, and the `AnonymousIdentity` / `SystemIdentity` implementations at :52, :70) | add the accessor to the interface and every implementer |

None of this was done. `teacher_id` is absent from all five layers today
(G-PRE:62).

### 9.3 Undefined details of the claim itself

| Question | State |
|---|---|
| Claim name (`teacher_id`? `tid`?) | **`NOT_DEFINED`** (G-PRE:65 uses `teacher_id` descriptively) |
| Absent vs `null` when the principal is not a teacher | **`NOT_DEFINED`** |
| Single value vs per-tenant map | **`NOT_DEFINED`** — §9.4 shows the model forces a choice |
| Whether it appears on the **refresh** token as well as the access token | **`NOT_DEFINED`** |
| Whether `/users/me` also exposes it | **`NOT_DEFINED`** (G-PACK:162 lists it as an option dimension, not a decision) |

### 9.4 The claim is necessarily tenant-scoped, not user-scoped

The snapshot is built for **one tenant**: `_build_login_snapshot`
(C-ID-AUTH:230–238) resolves `default_tenant_id(user.id)` then
`service.build(user.id, default_tenant)`, and the token carries a single
`tenant_id` (C-ID-AUTH:220). `POST /api/v1/tenants/switch` re-issues for
another tenant.

Since a `Teacher` row is tenant-scoped (§10), the resolvable answer to "which
teacher is this principal?" is a function of **(principal, tenant)**, not of the
principal alone. Any implementation that snapshots one global `teacher_id`
would be wrong for a multi-school teacher. **No source states the
cardinality** (§7.3), so this cannot be settled here.

### 9.5 Known consequence for existing sessions

Because claims are snapshotted at login (TECH-003), tokens issued before such a
change carry no `teacher_id`; every affected principal must re-authenticate (or
tenant-switch) before any teacher-scoped feature can work. This is the same
staleness property already recorded for the D-3B permission change.

---

## 10. POINT 9 — Tenant and isolation implications

### 10.1 The two sides are scoped differently, by design

| | Identity principal | Teacher record |
|---|---|---|
| Scope | **global** (one `User`, email globally unique) | **tenant-scoped** (`teachers.tenant_id` NOT NULL, C-TEA-TBL:61) |
| Multi-school | via `RoleAssignment(User × Tenant × Role)` (G-PACK E2-2) | a **separate row per tenant** |
| Enforcement | tenant resolved server-side from the token (C-ID-AUTH:220) | every query/write filtered by `tenant_id` (C-REPO:22, 45–46) |
| Cross-tenant read | n/a | **403**, never 404 and never data (ID-008A F4; `_probe_teacher_owned`, C-TEA-API:475) |

A mapping must therefore bridge a **global** identity to a **per-tenant**
record. That is the structural core of the gap, and it is why the shortcut
column cannot work (§6 R4/R5).

### 10.2 Isolation rules that any future mapping must not weaken

1. **Tenant stays server-derived.** The active tenant comes from the token
   (`tenant_id` claim → `get_current_tenant`); a `teacher_id` claim must never
   become an alternative route to a row in another tenant.
2. **The 403 probe remains the boundary.** `_probe_teacher_owned`
   (C-TEA-API:475) must still run even when the caller "is" that teacher.
3. **The claim is an input, never an authorization.** Permission checks remain
   the flat-set gate (C-CUR:97–100); D-4's union model has no scope dimension,
   so "own data" must be enforced by handler-side filtering, not by the claim's
   presence.
4. **Compensation stays independent.** The D-3B gate is
   `teachers.compensation.view` only; a teacher resolving to their own record
   must not thereby gain salary visibility. Teacher holds neither code.
5. **Suspension must still win.** Identity status gates authentication before
   authorization (RT-3); a stored mapping must not create a path that survives
   a SUSPENDED principal.

### 10.3 Isolation questions that are undefined

| Question | State |
|---|---|
| Same person is a teacher in two schools — one mapping or two? | **`NOT_DEFINED`** (§7.3 cardinality) |
| Principal is a teacher in school A but the active tenant is B — what does the claim say? | **`NOT_DEFINED`** |
| May the mapping be read across BC boundaries at all? | **`NOT_DEFINED`** — ADR-020 question (Q2-c) |
| Does a Teacher-role principal without a mapping get a degraded or a denied experience? | **`NOT_DEFINED`** |

---

## 11. POINT 10 — The required ADR

### 11.1 What it is

A **new cross-BC ownership ADR** — ADR-020 territory — provisionally numbered
**ADR-046+** at G-PRE:75:

> **New cross-BC decision (ADR-046+):** owner of `Person`; mapping rules for
> legacy anchor vs Identity `User` vs Teacher.

G-PRE:145 states why nothing can proceed without it:

> A **new cross-BC ownership decision (ADR-046+)** is required: which BC owns
> `Person`, and how Identity `User` / the legacy `users` anchor / `Teacher`
> reconcile onto one `person_id`. **No `Person` aggregate exists today**;
> Teacher links only via the legacy `users.id` anchor, which the ruling forbids
> using for Identity mapping. This blocks the `teacher_id` claim and therefore
> D-3A.

**Status: not written. Number not assigned. → `NOT_DEFINED`.**

### 11.2 What it must contain (all currently undefined)

1. **Ownership** — which bounded context owns `Person` (or the mapping, if the
   chosen option has no `Person`).
2. **Reconciliation rules** — how Identity `User`, the legacy anchor, and
   `Teacher` relate onto one identifier.
3. **Cardinality** — `Person → Teacher` 1:1 or 1:N across tenants (§7.3, §10.3).
4. **Claim contract** — name, shape, tenant-scoping, refresh-token behaviour
   (§9.3).
5. **Migration and backfill rule** — including the key, since none is
   authorized today (§8.2).
6. **Disposition of `teachers.user_id`** and of the anchor row (§8.3).
7. **Whether cross-BC reads are authorized** on this path (ADR-020).

### 11.3 It must also state what it supersedes

This is the item most likely to be missed. Two ratified ADRs currently exclude
the very construct the canonical target names:

| Existing law | Text | Effect on D2-A |
|---|---|---|
| **ADR-037 §18.8** (C-GRD:19–24) | `persons`, `parties`, `party`, `PartyModel` *"stay forbidden"*; the Students BC gets *"one entity with a name and a phone, **not a party model**"* | A `persons` table would contradict it |
| **ADR-041 §14** (C-TEA-ENT:55–58) | Teacher BC excludes *"**no Universal Person**"* — *"zero production evidence"* | A Person the Teacher hangs off would contradict it |

Therefore the new ADR must **explicitly supersede or carve out** both, or the
chosen option must avoid a `Person` entirely (D2-B or D2-C). **No source
resolves this**; it is recorded as **CONFLICT C-D2-E** in §12.

It must equally state whether `person_id` may exceed its ratified cross-school
purpose (G-PACK C-D2-B / Q2-d).

---

## 12. Conflict register

The first four are transcribed from G-PACK:147–150. The last two are derived in
this document from code evidence and are marked as such.

| ID | Conflict | Sources | Class |
|---|---|---|---|
| **C-D2-A** | **ACT-08 declares "Owner decisions required: None"** while its only stated change ("when the current principal is a teacher, default the filter to their own id") is **unimplementable** without this relationship. The act is in fact blocked on D-2 | G-PACK E2-6 vs E2-4 vs code E2-5 | `CONFLICT` |
| **C-D2-B** | `person_id`'s ratified purpose is **cross-school identity**; reusing it as the teacher link is a scope extension **no source authorizes — and none forbids** | G-PACK E2-2 vs candidate design | `UNKNOWN` |
| **C-D2-C** | `teachers.user_id` *looks* like the link but references the **frozen legacy** `users` table; using it would revive a path ADR-041 deliberately killed | G-PACK E2-4/E2-7 | `WRONG_MODEL` |
| **C-D2-D** | Product intent assumes teachers log in (T-6, ACT-08, single-login-portal, work-queue persona), yet the Attendance Actor decision removed the strongest reason for them to. **Whether teachers are principals in V1 is unstated** | chat product intent vs Attendance Actor decision | `NOT_DECIDED` |
| **C-D2-E** *(derived here)* | The canonical target names a **`Person`**, but **ADR-037 §18.8** forbids `persons`/`parties`/party models and **ADR-041 §14** excludes a *"Universal Person"*. D2-A cannot be built without superseding both | C-GRD:19–24 + C-TEA-ENT:55–58 vs G-PRE:65 | `CONFLICT` |
| **C-D2-F** *(derived here)* | The **only** value correlating the three tables for a backfill is `email` — which is **editable** on the Teacher profile and authorized by no source as a mapping key. A deterministic backfill therefore has no sanctioned basis | §8.2 (C-USR-ORM:65–70, C-TEA-TBL:47) vs G-PRE:76 "must map deterministically" | `NOT_DEFINED` |
| **C-D2-G** *(derived here)* | Provisioning **already** creates an ACTIVE, role-assigned, credential-bearing principal per teacher (§2.2), so the running system behaves as if C-D2-D were answered "yes" while governance leaves it unstated | C-TEA-API:365–419 vs G-PACK C-D2-D | `CONFLICT` |

### 12.1 Downstream blocked items

| Item | Blocked because |
|---|---|
| **D-3A** teacher own-data scope | needs `teacher_id` in claims = this mapping (G-PRE:89) |
| **ACT-08** teacher-defaulted schedule filter | same; and its "Owner decisions required: None" is false either way (C-D2-A) |
| **T-6** enforcement | same |
| **Teacher workspace** (D-4 navigation) | needs D-2, and is Operations-Center-adjacent → also D-5 (G-PACK:316) |
| **Operations Center teacher queue** | needs D-2 (G-PACK:376) |
| **"Own students" rule** | separately undefined — **GAP-3**; must not be invented (G-PRE:90) |

### 12.2 Sequencing note (recorded, not a decision)

G-PACK:406 observes that if D-1 retires `School Admin` and migrates
assignments, that migration touches **the same `identity_role_assignments`
rows** D-2's provisioning changes would touch — *"if both are authorized, they
should be sequenced as one act, not two."*

---

## 13. POINT 11 — The exact unresolved owner decisions

### 13.1 Transcribed verbatim from G-PACK:182–186

| ID | Question |
|---|---|
| **Q2-a** | Do teachers log in at all in V1? (If no → D2-D, and ACT-08 is withdrawn.) |
| **Q2-b** | Which model: Person-first (D2-A), Teaching-owned FK (D2-B), or Identity-owned mapping + claim (D2-C)? |
| **Q2-c** | Which bounded context owns the mapping, and is a cross-BC read authorized (ADR-020)? |
| **Q2-d** | May `person_id` be used for this, given its ratified purpose is cross-school identity? |
| **Q2-e** | Is `teachers.user_id` confirmed dead for this purpose (ADR-041 RT-4), or is repurposing it authorized? |

Note on **Q2-e**: the D-3B-era ruling already answers it in the negative
("**no** `teachers.user_id` for Identity", G-PRE:65). It is retained here
because the decision pack posed it and §6 R1 depends on that answer standing.

### 13.2 Additional decisions this document found to be required

These are **not** new architecture — each is a question raised by evidence
above that no source answers.

| ID | Question | Raised in |
|---|---|---|
| **Q2-f** | **Cardinality:** may one person map to several Teacher rows (one per school), and must the mapping therefore be keyed on `(principal, tenant)`? | §7.3, §9.4, §10.3 |
| **Q2-g** | **Backfill key:** on what basis are *existing* teachers mapped, given `email` is the only correlator and is editable? | §8.2 / C-D2-F |
| **Q2-h** | **Supersession:** does the new ADR supersede ADR-037 §18.8 and ADR-041 §14, or is the chosen option required to avoid a `Person`? | §11.3 / C-D2-E |
| **Q2-i** | **Claim contract:** claim name; absent vs `null` for non-teachers; access-token only or refresh too; `/users/me` exposure? | §9.3 |
| **Q2-j** | **Anchor disposition:** is `teachers.user_id` retained, frozen, or dropped once a real link exists? | §8.3 |
| **Q2-k** | **ADR number:** which number is assigned (G-PRE says "ADR-046+")? | §11.1 |
| **Q2-l** | Given that provisioning **already** creates a login-capable principal per teacher, is that behaviour ratified, or is it an artefact to be revisited under Q2-a? | §2.2 / C-D2-G |

### 13.3 Dependency order

`Q2-a` gates everything. If **D2-D** ("teachers are not principals in V1"), then
Q2-b…Q2-l are moot, ACT-08 must be rewritten, and D-3A is formally dropped
rather than deferred. If teachers **are** principals, then
`Q2-b → Q2-c → (Q2-d, Q2-h) → Q2-f → Q2-g → Q2-i → Q2-j` must be answered
before any code is written, and `Q2-k` before the ADR is filed.

---

## 14. What was NOT done

Per the ruling, this deliverable is documentation only. Explicitly **not**
performed:

* **No `teachers.person_id`** column, field, or migration.
* **No `Person` aggregate, entity, or `persons` table.**
* **No new Alembic revision.** No backfill. No data migration of any kind.
* **No login-claim / JWT change** — `TokenPayload`, `_issue_access_token`,
  `from_claims`, and `ICurrentUser` are untouched; `teacher_id` remains absent.
* **No `teachers.user_id` workaround** — the column was read for evidence only.
* **No provisioning change** to `POST /api/v1/teachers`.
* **No ADR filed**, and no number assigned.
* **No role, permission, or assignment change** — the canonical matrix stays
  93/93/6 = 192 as left by D-3B.
* **No architectural rule invented.** Every unresolved item is marked
  `NOT_DEFINED` / `NOT_DECIDED` / `UNKNOWN` and routed to §13.

**STOP.** D-2, and therefore D-3A, remain **BLOCKED** pending §13.

