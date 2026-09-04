# EDUNOVA — IDENTITY / USERS / ROLE-SPECIFIC WORKSPACES V2

## RECONSTRUCTION AUDIT

**Mode:** READ-ONLY. No implementation.
**Date:** 2026-08-29
**Chain position:** after Admission V2, Enrollment V2, Groups + Teacher Assignment V2, Schedule Interim S-1, Attendance V2, RBAC `admission.decide`.
**Question:** what was *intended* for `IDENTITY → USER → ROLE → PERMISSIONS → WORKSPACE → DATA SCOPE`, what exists, and what is the gap.

---

## 1. EXECUTIVE SUMMARY

Six findings carry this audit.

**1. The authorization mechanism is already correct, and it is the thing most at risk of being broken next.**
Authorization is permission-driven end to end: 92 canonical permission codes, 234 `require_permission` / `require_any_permission` / `require_system_role` call sites across 26 API modules, and effective permissions computed as the union of the roles actively assigned to the principal *within the active tenant*. There is exactly **one** role-name gate in the product — `super_admin` on the three Identity admin screens — and it is deliberate (ADR-026, PT-V3 R-3). The frontend contains **five** total references to role names, all of them that one gate. Nothing in business logic branches on a role name. Classification: **EXACT**. Any workspace act must preserve this, because "role → fixed workspace" is the natural but wrong way to build what the owner asked for.

**2. The owner's requirement is real and recoverable, but it is not the requirement the personas table implies.**
Recovered verbatim from the primary source: *"أي أن كل مستخدم، **حسب صلاحياته**، يدخل صباحًا ويرى: ما هي الأعمال التي يجب أن أقوم بها اليوم؟"* — each user, **according to their permissions**, arrives in the morning and sees *what work must I do today?* The discriminator the owner names is **permissions, not role name**, and the payload he names is **work**, not a workspace. What was asked for is a per-principal task queue (named `Operations Center` in the source, over a `Work Queue`); the personas/workspaces framing in the later verification documents is a downstream approximation of it. Classification of the requirement: **CONFLICT (PT-C2)** — endorsed in the source, given a named follow-up document `ADR-023` that **does not exist** in this repository, and never carried into the governance chain. It is on the do-not-build list until ruled.

**3. The canonical role model in the primary source is an organizational hierarchy that the seed does not implement.**
The source ratifies `BD-ORG-001/002/003` over a four-role structure: **Director** (owner, final authority) → **Receptionist** + **Manager / Financial Officer (Comptable)** → **Teachers**, with an explicit `Financial Authorization Policy` matrix (8 operations × 3 actors) and the explicit caveat that *"هذه ليست صلاحيات تقنية (Permissions)، بل Business Authorization"* — this is **business** authorization, not technical permissions. The live seed holds three roles: `super_admin`, `School Admin`, `Teacher`. **Director**, **Financial Officer**, **Receptionist** do not exist as seeded roles. Classification: **CONFLICT** on the role *vocabulary* (the source's names are absent and the seed's `School Admin` is absent from the source), **MISSING** on Receptionist/Financial-Officer role objects.

**4. The Teacher identity problem is confirmed, is an Identity-layer defect, and is the single blocking dependency for three other contexts.**
`teachers.user_id` is a `ForeignKey("users.id")` into the **legacy** `users` table, carrying the sentinel hash `!legacy-auth-disabled` — nothing authenticates against it (ADR-041 RT-4, pinned by `test_teacher_anchor.py`). A teacher authenticates as an **Identity** principal in `identity_users`, whose id is a different value in a different table. `GET /users/me` returns `user_id, username, roles, permissions, tenant_id` and **no** teacher reference. The `identity_users.person_id` column exists, is nullable, is carried in the JWT and in `ICurrentUser` — and teacher provisioning never populates it (`teachers.py` passes only `email` + `password_hash` to `CreateUserCommand`). So the join that would answer *"which teacher is this principal?"* is **absent by construction, not merely unbuilt**. Classification: **MISSING** (capability) / **BLOCKED** (needs a ratified relationship decision). Consequence: Schedule "my lessons", Teacher workspace, and any teacher-scoped read are all blocked on this one decision.

**5. Navigation is permission-filtered; routing is not permission-guarded. These are different things and the gap between them is real.**
`AppShell.tsx` filters every nav item on the permission its own endpoint enforces. But `App.tsx` guards routes with `RequireAuth`, which checks **authentication only** — there is no per-route permission gate. Every route is reachable by direct URL by any authenticated principal. This is **not** a privilege-escalation hole (the API refuses; screens render honest "No access" empty states — 52 screen files carry such states), but it is a UX defect: a principal who types or bookmarks a URL lands on a screen they cannot use. Classification: **PARTIAL**.

**6. There is no workspace concept in the code at all.**
No `workspace` symbol, no landing-route resolution, no role→home mapping. Every authenticated principal lands on `/dashboard` (`App.tsx` `*` fallback and post-login redirect both target it), and `Dashboard.tsx` degrades to *"No operational permissions assigned."* for a principal whose codes match none of its cards. A `Teacher` (6 codes) lands on a dashboard where 4 of 5 KPI cards are gated away. The "workspaces" in the verification documents are **screens that exist**, not a workspace *system*. Classification: **MISSING** (the resolution mechanism) over **PARTIAL** (the destination screens mostly exist).

**Bottom line.** Identity's *authorization* layer is sound and should not be touched. What is missing sits in three separable places: a **seed** question (canonical roles), a **relationship** question (principal → teacher), and a **presentation** question (where does a principal land, and what work is shown there). Only the first two need owner rulings. The third is partly blocked behind PT-C2 and must not be approximated by bolting task lists onto existing screens.

---

## 2. SOURCE HIERARCHY

Ranked by authority, as used in this audit.

| Rank | Source | Role in this audit | Status |
|---|---|---|---|
| 1 | `chat.html` (original design conversation, 19.4M chars decoded) | **Primary product truth.** Original owner decisions before implementation acts. Used for org structure, `BD-ORG-001/002/003`, `Financial Authorization Policy`, `Operations Center` / `Work Queue`, and the "according to their permissions" requirement | Read (targeted extraction only) |
| 2 | Live code + live seed + live migrations | **Implementation truth.** What actually runs | Read |
| 3 | `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` | Reconciled decision register (§19 USERS/RBAC, personas table, conflict register PT-C1…PT-C5) | Read (index) |
| 4 | `verification/EDUNOVA_V3_UX_RECONSTRUCTION.md` | Persona → workspace reconstruction (R1–R6, W1–W14, role→workspace matrix) | Read (index) |
| 5 | `backend/spec/02-identity/AUTH_*.md` | Original Identity discovery: 11 user types, hybrid authz model, multi-identity | Read |
| 6 | `verification/EDUNOVA_SCHEDULE_INTERIM_IMPLEMENTATION_REPORT.md` | Teacher-identity boundary as recorded by the Schedule act (§5, §6) | Read |
| 7 | `verification/EDUNOVA_ATTENDANCE_V2_IMPLEMENTATION_REPORT.md` | **DOES NOT EXIST** — mandated as a source by this audit's brief; the file is absent from `verification/`. Attendance facts below come from live code and `EDUNOVA_V3_UX_RECONSTRUCTION.md` W10 instead | **MISSING SOURCE** |

**Conflict rule applied:** where the primary source and a later verification document disagree, both positions are recorded and classified `CONFLICT`. The later document does not silently win. This audit found three such cases (§21).

**A note on `chat.html`.** The file is a 30MB single-line-per-record HTML export with `\uXXXX`-escaped Arabic. It is not greppable as shipped — a naive search for Arabic terms returns zero hits and would have produced a false "the source says nothing about this" conclusion. It was decoded to a scratch file **outside the repository** for extraction. No repository file was created or modified by that step.

---

## 3. RECOVERED INTENT — IDENTITY

| # | Recovered intent | Source | Decision status |
|---|---|---|---|
| ID-1 | A **user** is an authentication principal, distinct from the **person** it represents. One human may be Student, Parent and Employee at once | `AUTH_BUSINESS_DISCOVERY.md` (multi-identity) | DECIDED |
| ID-2 | Credential authentication with JWT access + refresh; the access token carries a **login-time snapshot** of roles, permissions, tenant | TECH-003, ADR-027 §10 | DECIDED |
| ID-3 | Authorization is evaluated **from claims**, with zero Identity lookups on the request path | ADR-027 §10 | DECIDED |
| ID-4 | A principal has a lifecycle: pending, active, suspended, locked, terminated | `AUTH_BUSINESS_DISCOVERY.md` | DECIDED |
| ID-5 | A principal belongs to a **tenant**, resolved **server-side**, never client-supplied | ADR-027 §7 | DECIDED |
| ID-6 | A principal may hold **multiple concurrent roles**, with precedence rules | `AUTH_BUSINESS_DISCOVERY.md` ("concurrent roles with precedence rules") | DECIDED (multi-role) / **NOT_DECIDED** (precedence) |
| ID-7 | A principal → business-entity link is required for any self-scoped read ("my lessons", "my groups", "my salary") | Implied by the source's per-persona task lists; never stated as a mechanism | **NOT_DECIDED** |

**ID-6 caveat.** "Precedence rules" is named in the discovery document and never defined anywhere. The live model has no precedence: effective permissions are a flat **union** across active assignments. A union is a defensible reading of "multiple roles" and is the safe default, but it is not what precedence means and it cannot express *deny*. Recorded as an open question, not a defect — nothing currently depends on precedence.

**ID-7 is the root cause of §18.** Every teacher-scoped requirement in the source presumes this link exists. It does not.

---

## 4. RECOVERED INTENT — ROLE MODEL AND ORGANIZATION

### 4.1 The ratified organizational hierarchy (primary source)

```
Director (School Owner / صاحب المدرسة)
        ├── Receptionist (موظف الاستقبال)
        └── Manager → renamed Financial Officer (Comptable / المسؤول المالي)
                └── Teachers (الأساتذة)
```

| ID | Ratified statement | Status |
|---|---|---|
| **BD-ORG-001** | The Director is the school owner and holds the highest operational authority | DECIDED (business) |
| **BD-ORG-002** | The Financial Officer manages all daily financial operations on behalf of the Director | DECIDED (business) |
| **BD-ORG-003** | The Receptionist manages student-facing operational tasks but **does not authorize or execute financial disbursements** | DECIDED (business) |

The source also records the naming decision **Manager → Financial Officer**, because "Manager" was ambiguous against the Director's authority.

### 4.2 Recovered per-role responsibilities

| Role | Recovered responsibilities | Explicit exclusions |
|---|---|---|
| **Director** | Final authority over all operations; approves expenses; pays salaries | — |
| **Financial Officer** | All daily financial operations on the Director's behalf | Bounded by Director authority |
| **Receptionist** | Receive students; **record payments**; give change (الفكة); **record attendance**; register new students; serve guardians | *"لا تدفع رواتب ولا تعتمد مصروفات"* — does **not** pay salaries, does **not** approve expenses |
| **Teacher** | Teaching; follow student progress; **record lesson progress** | *"وليس الحضور حسب قراراتنا السابقة"* — **not** attendance, per prior decisions |

### 4.3 The two consequences that matter

**(a) Attendance belongs to the Receptionist, not the Teacher.** The source is explicit on both sides. The live seed matches the negative half exactly: `Teacher` holds `attendance.view` but **not** `attendance.record`, and the seed says so deliberately. But there is no `Receptionist` role to hold `attendance.record`, so **no seeded role can record attendance except the two all-permission roles**. Classification: **PARTIAL** — the exclusion is enforced, the positive assignment has no home.

**(b) The `Financial Authorization Policy` is explicitly NOT permissions.** The source gives an 8-operation × 3-actor matrix, then qualifies it: *"هذه ليست صلاحيات تقنية (Permissions)، بل Business Authorization"* — **not technical permissions, but business authorization**. This distinction is load-bearing: the financial matrix must **not** be mechanically translated into permission codes. It describes who may *decide*, an approval concern, not endpoint access. Classification: **OUT_OF_SCOPE** for the Identity vocabulary; it belongs to Finance/Treasury when those contexts are authorized.

### 4.4 Role vocabulary: source vs spec vs seed

| Role name | Primary source | `AUTH_STAKEHOLDERS.md` | Live seed | Classification |
|---|---|---|---|---|
| Director | **Ratified** (BD-ORG-001) | present (`director`) | absent | **MISSING** |
| Financial Officer / Comptable | **Ratified** (BD-ORG-002) | `accountant` (different name) | absent | **MISSING** + **CONFLICT** (naming) |
| Receptionist | **Ratified** (BD-ORG-003) | present (`receptionist`) | absent | **MISSING** |
| Teacher | **Ratified** | present | **present** (6 codes) | **PARTIAL** |
| School Admin | absent | absent | **present** (92 codes) | **CONFLICT** — exists only in the seed |
| super_admin | absent | `super_administrator` | **present** (92 codes, `is_system`) | EXACT (platform role, ADR-026) |
| Student / Parent / Guest | — | present | absent | OUT_OF_SCOPE (V1, PT-V3 R-9) |
| Employee / Academic Manager / Coordinator / Cashier | — | present (partly) | absent | **UNKNOWN** — never ratified in the source |

`School Admin` is the sharpest finding here: it is the role that actually operates the product, it holds **all 92** permission codes, and it appears in **no** source document. It is an implementation convenience that became the de-facto operator role.

---

## 5. RECOVERED INTENT — PERMISSION MODEL

| # | Recovered intent | Source | Status |
|---|---|---|---|
| P-1 | **Hybrid authorization**: RBAC for coarse access, permission-based for fine-grained control, attribute-based for data-level scoping | `AUTH_BUSINESS_DISCOVERY.md` | DECIDED (design) — third leg unimplemented |
| P-2 | A permission is `Module + Action + Resource + **Scope**` | `AUTH_BUSINESS_DISCOVERY.md` | **PARTIAL** — Module+Action shipped; Resource folded into Module; **Scope absent** |
| P-3 | Roles are collections of permissions, assignable per tenant | `AUTH_*`, ADR-026 | DECIDED |
| P-4 | Operators may create **custom roles**; system roles are protected | ADR-026 | DECIDED |
| P-5 | Every endpoint is permission-gated; no endpoint is role-gated | PT-V3 R-1 | DECIDED |
| P-6 | No new permission vocabulary without governance | PT-V3 R-8 | DECIDED (**OUT_OF_SCOPE** for this act) |

**P-2 is the structural gap.** The designed permission grammar has four dimensions; the shipped `PermissionCode` has two (`family.action`, e.g. `attendance.record`). There is no place in a permission code to say *"attendance.record **for my own groups**"*. This is why §19 (data scope) is BLOCKED rather than merely incomplete — the vocabulary cannot express it, so scoping cannot be added by seeding new codes. It requires a design decision about *where* scope lives (claim, policy object, or repository predicate).

---

## 6. RECOVERED INTENT — WORKSPACE / LANDING MODEL

This is the part of the reconstruction that the later verification documents most distort, so the recovered wording matters.

### 6.1 What the source actually says

Recovered requirement, verbatim: *"أي أن كل مستخدم، **حسب صلاحياته**، يدخل صباحًا ويرى: ما هي الأعمال التي يجب أن أقوم بها اليوم؟"*
— *each user, **according to their permissions**, arrives in the morning and sees: what work must I do today?*

And the framing against dashboards: on login a user should see **not** a number-filled Dashboard but an answer to *"ماذا يجب أن أفعل الآن؟"* (*what must I do now?*).

The source names the construct **Operations Center**, sitting over a **Work Queue**, in a four-layer architecture:

```
Users → Operations Center → Recommendation Layer → Business Domains
```

with per-persona task lists (e.g. Receptionist: students awaiting registration, payments due today, guardians waiting; Teacher: today's lessons, progress not yet recorded).

### 6.2 The three things this establishes

| # | Recovered fact | Consequence for design |
|---|---|---|
| W-1 | The discriminator is **permissions**, not role name | A `role → landing route` table would violate the recovered intent *and* PT-V3 R-3. Landing must be **derived from claims** |
| W-2 | The payload is **work** (actionable items), not a screen | "Give each role a home screen" is not what was asked. It is a weaker substitute |
| W-3 | It replaces the Dashboard as the login destination, rather than sitting beside it | Affects `App.tsx` post-login redirect and the `*` fallback — both currently hard-target `/dashboard` |

### 6.3 Why this is CONFLICT, not MISSING

The source endorses the Operations Center and names a follow-up decision record **ADR-023** to carry it. That ADR **does not exist** in this repository. `EDUNOVA_V3_PRODUCT_TRUTH_RECONCILIATION.md` records the same construct as **PT-C2**, a conflict on which the owner has **explicitly withheld authorization**.

So the state is: *endorsed in the primary source, never ratified in the governance chain, explicitly parked.* Classification: **CONFLICT (PT-C2)**. It must not be built in this act, and — importantly — it must not be *approximated* by adding task lists to existing screens, which would create a competing workflow of exactly the kind Attendance V2 was made to eliminate.

**What is safely separable from PT-C2:** *where a principal lands*. Routing a principal to a screen they can actually use is a routing-correctness fix and does not require the Operations Center to exist. That separation is what makes `I-04` (§25) authorizable while `I-08` stays blocked.

---

## 7. RECOVERED INTENT — DATA SCOPE

| # | Recovered intent | Source | Status |
|---|---|---|---|
| S-1 | Attribute-based **data-level scoping** is the third leg of the authorization model | `AUTH_BUSINESS_DISCOVERY.md` P-1 | DECIDED (design) / **MISSING** (implementation) |
| S-2 | `Scope` is a first-class dimension of a permission | `AUTH_BUSINESS_DISCOVERY.md` P-2 | **MISSING** |
| S-3 | A teacher sees *their* lessons / *their* groups / *their* students | Source per-persona task lists | **BLOCKED** (depends on §18) |
| S-4 | Salary is not visible to peers | Not stated in the source; raised as PT-V3 **R-7**, live defect | **NOT_DECIDED** + live defect |
| S-5 | Row-level authorization as a general mechanism | Never ratified anywhere | **BLOCKED** — must not be implemented unratified |

**Tenant isolation is not data scope and must not be confused with it.** Tenant isolation is implemented and enforced at the repository layer (ID-008A F4). Data scope means *within* a tenant, and none of it exists.

---

## 8. CURRENT IMPLEMENTATION — IDENTITY DOMAIN

`backend/app/domains/identity/entities/`

| Aggregate | Shape as implemented | Classification |
|---|---|---|
| `User` | `email`, `username`, `password_hash`, `person_id: PersonId \| None`, `status`, `tenant_id`, failed-login/lockout fields; `AggregateRoot` + `ConcurrencyToken` + `AuditInfo`; emits domain events | **EXACT** vs ID-1/ID-4 |
| `Role` | `name`, `tenant_id`, `description`, `is_system`, `permissions: list[PermissionCode]`; `is_system` roles protected from rename/delete | **EXACT** vs P-3/P-4 |
| `RoleAssignment` | `user_id`, `role_id`, `tenant_id`, `valid_from`, `valid_until`, `revoked_at`, `is_active_at(at)`, `is_expired_at(at)`; `revoke()` is idempotent-guarded and emits `RoleRevoked` | **EXACT** vs ID-6 (multi-role) |
| `PermissionCode` | Value object, pattern-validated (`family.action`), **no whitelist** — any well-formed code is accepted by the type | **PARTIAL** vs P-2 (two of four dimensions) |

The domain model is genuinely good and is *not* the constraint. `RoleAssignment` already supports time-bounded, revocable, per-tenant, multi-role assignment — everything a Receptionist/Director role set would need. **Nothing in §25 requires a domain change.**

`identity_users.person_id` deserves emphasis: the column exists, is nullable, is loaded into claims, and is exposed on `ICurrentUser`. It is the designed seam for ID-7. It is simply never written.

---

## 9. CURRENT IMPLEMENTATION — USERS API

`backend/app/api/v1/identity/users.py`

| Endpoint | Gate | Notes |
|---|---|---|
| `GET /users/me` | authenticated | Returns `{user_id, username, roles[], permissions[], tenant_id}` |
| user CRUD / status / role-assignment routes | `require_system_role("super_admin")` | ADR-026 — platform administration |

**The finding is what `/users/me` omits.** It returns no `person_id`, no `teacher_id`, no landing/workspace hint. Since `AuthContext` treats `/users/me` as the single claim source for the whole frontend, **any** principal→business-entity or principal→landing resolution is impossible on the client today without changing this response. This is the one API seam that both `I-03` and `I-04` depend on.

Recorded honestly: adding a field here is an additive, non-breaking change, but it is **not** authorized by this audit.

---

## 10. CURRENT IMPLEMENTATION — ROLES AND PERMISSIONS API

`backend/app/api/v1/identity/roles.py`, `permissions.py`

- Role create / update / delete, and permission grant / revoke on a role, all exist.
- All mutations gated `require_system_role("super_admin")`.
- `is_system` roles are protected from rename and delete at the domain layer.
- Custom (operator-created) roles are supported.

Classification: **EXACT** vs P-3/P-4. The machinery to create a `Receptionist` role with the right codes **already exists and needs no new code** — `I-02` is a seed/data question, not a backend question.

---

## 11. CURRENT IMPLEMENTATION — CLAIMS AND TOKEN

`backend/app/api/v1/identity/dependencies.py`

Claims extracted from the JWT into `ICurrentUser`: `sub` (user id), `username`, `tenant_id`, **`person_id`**, `roles[]`, `permissions[]`.

Policy factories defined (five):

| Factory | Purpose | Business call sites found |
|---|---|---|
| `require_permission(code)` | single permission | **many** |
| `require_any_permission(*codes)` | any-of | **many** |
| `require_system_role(role)` | platform admin only | 3 Identity route groups |
| `require_role(role)` | role-name gate | **0** |
| `require_tenant()` | tenant presence | present |

Plus `get_current_user_admin` (checks `has_role("admin")`) — **0 business call sites**; definition only.

Classification: **EXACT** vs ID-2/ID-3. Note `require_role` and `get_current_user_admin` are **unused legacy affordances**. They are the mechanism by which a future act could accidentally introduce `if role == "Teacher"` authorization. Recorded as risk `R-3` (§24), not as a defect — dead code is not a violation.

---

## 12. CURRENT IMPLEMENTATION — AUTHORIZATION ENFORCEMENT

Measured: **234** occurrences of `require_system_role|require_permission|require_any_permission` across **26** files under `backend/app/api/v1`.

Role-name authorization in business logic: **none found**.
Role-name references in the frontend: **5**, all in `AppShell.tsx`, all the `super_admin` Identity-nav gate.

| Property | State | Classification |
|---|---|---|
| Every business endpoint permission-gated | yes | **EXACT** (PT-V3 R-1) |
| No `if role == "..."` in business logic | yes | **EXACT** |
| Effective permissions = union of active role assignments in tenant | yes (`RepositoryEffectivePermissionProvider`, `frozenset(code for role in roles for code in role.permissions)`) | **EXACT** vs ID-6 union reading |
| Deny rules | none | **MISSING** vs ID-6 "precedence" (nothing depends on it) |
| Data scope in the evaluation | none | **MISSING** vs P-1 third leg |

**This section is the one that must survive the next act unchanged.** It is the single most valuable property of the current Identity implementation.

---

## 13. CURRENT IMPLEMENTATION — SEED / CANONICAL ROLES

`backend/scripts/seed_identity_roles.py`

| Fact | Measured value |
|---|---|
| `OPERATIONAL_CANONICAL_CODES` | **92** codes across **23** families |
| `AUTHORIZED_UNASSIGNED_CODES` | `[]` — empty; every canonical code is assigned somewhere |
| `BASELINE_ROLES` | **3** |
| `super_admin` | `is_system=True`, all **92** codes |
| `School Admin` | all **92** codes |
| `Teacher` | **6** codes: `students.view`, `students.update`, `teachers.view`, `attendance.view`, `teaching.view`, `teaching.update` |
| `Teacher` excludes | `attendance.record` — **deliberate**, per seed comments and §4.2 |
| `_reconcile_permissions` | prunes non-canonical grants on **baseline** roles; never touches operator-created roles |
| `admission.decide` | an ordinary permission code; no role-name branch anywhere |

**Correction to prior documents.** `EDUNOVA_V3_PRODUCT_TRUTH_RECONCILIATION.md` states 91 permission codes and 8 Teacher codes. The live seed holds **92** codes and **6** Teacher codes. The live seed is authoritative; the reconciliation figures are stale. Recorded as `CONFLICT-3` (§21).

Classification: **PARTIAL** vs §4 — the seed is internally consistent and correctly withholds `attendance.record` from Teacher, but implements 3 of the 4 ratified organizational roles as 0 (Director, Financial Officer, Receptionist all absent) and adds one unsourced role (`School Admin`).

---

## 14. CURRENT IMPLEMENTATION — FRONTEND AUTH AND CLAIMS

`frontend/src/auth/AuthContext.tsx`

- JWT held **in memory only**; never written to `localStorage` (ADR-043). **EXACT**.
- `login()` posts `{email, password}`, then fetches `/api/v1/users/me` as the claim source, falling back to the login response only if `/users/me` fails.
- `switchTenant()` posts `/api/v1/tenants/switch`, replaces the access token with the fresh tenant-scoped one, and refetches claims (ADR-027 §7 Option C). Frontend tenant switching is **never** a client-side filter. **EXACT**.
- File header states the governing rule: *"the frontend never decides authorization."*

Exposed state: `user`, `isAuthenticated`, `login`, `logout`, `refreshCurrentUser`, `switchTenant`.

**No workspace, landing, home, or scope concept exists in the auth context.** Classification vs W-1: **MISSING**.

---

## 15. CURRENT IMPLEMENTATION — NAVIGATION VISIBILITY

`frontend/src/components/AppShell.tsx`

Navigation is a hard-coded `NAV_SECTIONS` array of **8** sections. Visibility:

```ts
const isVisible = (item: NavItem, u: CurrentUser | null): boolean => {
  if (item.systemRole) return u?.roles?.includes(item.systemRole) ?? false
  if (item.permissions && item.permissions.length > 0) {
    return item.permissions.some((p) => u?.permissions?.includes(p))
  }
  return item.permission == null || (u?.permissions?.includes(item.permission) ?? false)
}
```

| Property | State | Classification |
|---|---|---|
| Nav filtered by the permission the target endpoint actually enforces | yes | **EXACT** (PT-V3 R-2) |
| Role-name gates | exactly 3, all `systemRole: 'super_admin'` (Identity Users / Roles / Permissions) | **EXACT** — by design, ADR-026 / PT-V3 R-3 |
| Navigation structure varies by principal | **no** — same 8 sections, items hidden | **PARTIAL** vs W-2 |

The structure itself is fixed. A `Teacher` sees the same 8-section skeleton with most items hidden — not a Teacher-shaped navigation. This is a presentation gap, not an authorization gap.

---

## 16. CURRENT IMPLEMENTATION — ROUTING AND LANDING

`frontend/src/App.tsx`

| Fact | Location | Consequence |
|---|---|---|
| `RequireAuth` checks **authentication only** — no permission argument | wrapper | Every route reachable by direct URL by any authenticated principal |
| Post-login redirect → `/dashboard` | `App.tsx:95` | Identical for every principal |
| `*` catch-all → `/dashboard` (or `/login`) | `App.tsx:215` | Identical for every principal |
| `/attendance` → `Navigate to="/attendance/workspace" replace` | `App.tsx:128` | Legacy attendance route collapsed (Attendance V2) — **EXACT** |

| Property | State | Classification |
|---|---|---|
| Per-route permission guard | absent | **PARTIAL** (see below) |
| Role-derived or claim-derived landing route | absent | **MISSING** vs W-1/W-3 |

**On the missing route guard — precise severity.** This is **not** a privilege-escalation defect. The API enforces permissions independently, and screens degrade to honest empty/error states (52 screen files carry `EmptyState`/`ErrorState`/no-access handling). The defect is UX: a principal who bookmarks or types a URL reaches a screen that cannot work for them, and `Dashboard.tsx` renders *"No operational permissions assigned."* rather than routing them somewhere useful. Classified **PARTIAL** rather than **MISSING** because the enforcement exists one layer down.

---

## 17. CURRENT IMPLEMENTATION — ROLE-RELEVANT SCREENS

| Screen | Gate | Fit against recovered persona intent |
|---|---|---|
| `Dashboard.tsx` | permission-filtered KPI cards; fallback *"No operational permissions assigned."* | **PARTIAL** — for a 6-code Teacher, most cards are gated away |
| `AttendanceWorkspace.tsx` | `attendance.record` / `attendance.view` | **EXACT** as a register; correctly withheld from Teacher (§4.3a) |
| `Schedule.tsx` | `teaching.view` | **PARTIAL** — no "my lessons" default; teacher filtering is client-side over the fetched set, and cannot self-scope (§18) |
| `TeacherDetail.tsx` | `teachers.view` | **WRONG_MODEL** — see below |
| Identity Users / Roles / Permissions | `super_admin` systemRole | **EXACT** by design |

**`TeacherDetail.tsx:120` — live defect.**

```tsx
<DetailItem label="Salary" value={teacher.salary == null ? '—' : String(teacher.salary)} />
```

Salary is rendered under the screen's `teachers.view` gate only. The seeded `Teacher` role **holds** `teachers.view`. Therefore **any teacher can read every colleague's salary.** This is the concrete, live manifestation of the missing scope leg (S-4 / PT-V3 R-7). It is `WRONG_MODEL` rather than a simple bug: the field is protected by a *screen-entry* permission when it needs either its own permission code or a scope predicate, and which of those is correct is an owner decision (PT-V3 R-7 is `NOT_DECIDED`). **Not fixed in this audit** — read-only mandate, and the correct fix is not determined.

---

## 18. TEACHER IDENTITY BOUNDARY — BLOCKED

The dependency that blocks the most downstream work.

### 18.1 Verified facts

| # | Fact | Evidence |
|---|---|---|
| T-1 | `teachers.user_id` is `ForeignKey("users.id")`, `unique=True`, `nullable=False` — the **legacy** `users` table | `backend/app/models/teacher.py:30` |
| T-2 | `POST /teachers` provisions **three** rows: one `identity_users`, one legacy `users` anchor with sentinel hash `!legacy-auth-disabled`, one `teachers` | `backend/tests/api/business/test_teacher_anchor.py` |
| T-3 | The teacher authenticates against **Identity**; the legacy anchor "is not auth" | ADR-041 RT-4, same test |
| T-4 | Therefore `identity_users.id` and `teachers.user_id` are **disjoint ID spaces** | T-1 + T-2 + T-3 |
| T-5 | `identity_users.person_id` exists, is nullable, is in the JWT and `ICurrentUser` | `dependencies.py`, `user.py` |
| T-6 | Teacher provisioning passes only `email` + `password_hash` to `CreateUserCommand` — `person_id` is **never set** | `backend/app/api/v1/.../teachers.py` |
| T-7 | `GET /users/me` exposes no teacher reference | §9 |

### 18.2 Classification

**MISSING** as a capability; **BLOCKED** as an act.

The link is absent *by construction*, not merely unbuilt: the one column designed to carry it (`person_id`) is left null at exactly the moment a teacher is created. Nothing can be self-scoped for a teacher until this is decided and populated.

### 18.3 Why it is not solved here

Three defensible designs exist, and choosing between them is an owner/architecture decision, not a verification finding:

1. Populate `identity_users.person_id` at teacher provisioning and resolve `teacher` via `person`.
2. Repoint `teachers.user_id` at `identity_users` (migration + backfill; touches ADR-041 RT-4).
3. Add an explicit `teacher_principal` mapping.

Each has different migration, backfill and ADR consequences. **Per mandate, the relationship was NOT created during this audit.** Recorded BLOCKED, not solved.

### 18.4 Blocked by this

- Schedule "my lessons" default filter
- Any Teacher landing destination that shows *their* work
- Teacher-scoped attendance visibility
- `teachers.view` scope narrowing (which would also address §17's salary defect)

---

## 19. DATA SCOPE BOUNDARY — BLOCKED

| # | Fact | Classification |
|---|---|---|
| DS-1 | `PermissionCode` is `family.action` — two dimensions; the designed `Scope` dimension has no representation | **MISSING** vs P-2 |
| DS-2 | Effective permissions are a flat `frozenset` of codes — no scope, no deny, no attributes | **MISSING** vs P-1 |
| DS-3 | Repositories enforce **tenant** isolation only (ID-008A F4) | EXACT for tenancy, **MISSING** for intra-tenant scope |
| DS-4 | Row-level authorization has never been ratified | **BLOCKED** — must not be implemented unratified |

Because scope cannot be expressed in the permission vocabulary, **no amount of seeding fixes this.** It requires a ratified decision on where scope lives. Recorded BLOCKED per mandate.

---

## 20. MULTI-TENANCY

| Property | State | Classification |
|---|---|---|
| Tenant resolved server-side from the JWT, never client-supplied | yes | **EXACT** (ADR-027 §7) |
| `POST /tenants/switch` issues a fresh access token carrying the new tenant claim | yes | **EXACT** |
| Frontend replaces the token and refetches claims; switching is never a client filter | yes | **EXACT** |
| Role assignments scoped per tenant (`RoleAssignment.tenant_id`) | yes | **EXACT** |
| Repository-level tenant isolation | yes (ID-008A F4) | **EXACT** |

Multi-tenancy is the most complete part of Identity. **No act in §25 needs to touch it.**

---

## 21. CONFLICT REGISTER

Recorded rather than resolved, per mandate: *"Where sources conflict, record the conflict."*

| ID | Conflict | Position A | Position B | Resolution |
|---|---|---|---|---|
| **CONFLICT-1** | **Canonical role set** | Primary source ratifies **4** organizational roles: Director, Financial Officer, Receptionist, Teacher (BD-ORG-001/002/003) | Live seed holds **3**: `super_admin`, `School Admin`, `Teacher`. `School Admin` appears in no source | **OWNER DECISION REQUIRED** (`D-1`). Not resolved here |
| **CONFLICT-2** | **Role vocabulary breadth** | `AUTH_STAKEHOLDERS.md` lists **11** user types with slugs (`receptionist`, `accountant`, `director`, `academic_manager`, …), none seeded | Primary source ratifies only the 4 above; `EDUNOVA_V3_PRODUCT_TRUTH_RECONCILIATION.md` §2.1 marks Receptionist/Cashier/Coordinator NOT_DECIDED (R-4/R-5/R-6) | **CONFLICT** — the 11-type list is discovery-stage breadth, not ratified truth. Only the 4 ratified names carry authority |
| **CONFLICT-3** | **Permission and Teacher-code counts** | Reconciliation doc: **91** codes, Teacher holds **8** | Live seed: **92** codes, Teacher holds **6** | **RESOLVED IN FAVOUR OF CODE.** Live seed is authoritative; the doc figures are stale. Recorded for correction in a future governance pass — **not corrected here** (read-only) |
| **CONFLICT-4** | **Financial matrix nature** | Source presents an 8-operation × 3-actor authorization matrix | Source immediately qualifies: *"not technical permissions, but Business Authorization"* | **NOT A CONFLICT — a boundary.** Must not become permission codes. OUT_OF_SCOPE for Identity |
| **CONFLICT-5** | **Login destination** | Source: an Operations Center / Work Queue answering *"what must I do now?"*, endorsed with a named `ADR-023` | `ADR-023` **does not exist**; PT-C2 records the owner as having explicitly withheld authorization | **BLOCKED (PT-C2).** Must not be built or approximated |
| **CONFLICT-6** | **Attendance ownership** | Source: Receptionist records attendance; Teacher explicitly does **not** | Live: no Receptionist role exists, so only the two all-permission roles hold `attendance.record` | **PARTIAL** — exclusion honoured, assignment homeless. Folded into `D-1`/`I-02` |

---

## 22. CAPABILITY MATRIX

Legend — Product Truth: `DECIDED` / `NOT_DECIDED` / `OUT_OF_SCOPE` / `CONFLICT`. Status: `EXACT` / `PARTIAL` / `MISSING` / `WRONG_MODEL` / `BLOCKED` / `UNKNOWN` / `CONFLICT`.

| Capability | Product Truth | Current | Backend | API | Frontend | DB | RBAC | Status | Dependency |
|---|---|---|---|---|---|---|---|---|---|
| Credential authentication (JWT access + refresh) | DECIDED | implemented | YES | YES | YES | YES | YES | **EXACT** | — |
| Claim-snapshot token (roles/permissions/tenant at login) | DECIDED | implemented | YES | YES | YES | n/a | YES | **EXACT** | — |
| Claims-only authorization (no Identity lookup per request) | DECIDED | implemented | YES | YES | n/a | n/a | YES | **EXACT** | — |
| Token held in memory only (never localStorage) | DECIDED | implemented | n/a | n/a | YES | n/a | n/a | **EXACT** | — |
| User lifecycle (pending/active/suspended/locked/terminated) | DECIDED | implemented | YES | YES | PARTIAL | YES | YES | **EXACT** | — |
| Multi-role assignment (time-bounded, revocable, per-tenant) | DECIDED | implemented | YES | YES | PARTIAL | YES | YES | **EXACT** | — |
| Role precedence / deny rules | NOT_DECIDED | union only | NO | NO | NO | NO | NO | **MISSING** | D-4 |
| Custom role creation; system roles protected | DECIDED | implemented | YES | YES | YES | YES | YES | **EXACT** | — |
| Permission vocabulary (92 codes, 23 families) | DECIDED | implemented | YES | YES | YES | YES | YES | **EXACT** | — |
| Permission `Scope` dimension | DECIDED (design) | absent | NO | NO | NO | NO | NO | **MISSING** | D-3 |
| Every business endpoint permission-gated | DECIDED | implemented (234 sites / 26 files) | YES | YES | n/a | n/a | YES | **EXACT** | — |
| No role-name authorization in business logic | DECIDED | implemented (0 sites) | YES | YES | YES | n/a | YES | **EXACT** | — |
| `super_admin` systemRole gate on Identity admin UI | DECIDED (R-3, by design) | implemented (3 items) | YES | YES | YES | n/a | YES | **EXACT** | — |
| Navigation filtered by real endpoint permissions | DECIDED (R-2) | implemented | n/a | n/a | YES | n/a | YES | **EXACT** | — |
| Tenant resolved server-side; switch issues fresh token | DECIDED | implemented | YES | YES | YES | YES | YES | **EXACT** | — |
| Repository-level tenant isolation | DECIDED | implemented | YES | YES | n/a | YES | YES | **EXACT** | — |
| Canonical role: `Director` | CONFLICT | absent | NO | NO | NO | NO | NO | **MISSING** | D-1 |
| Canonical role: `Financial Officer` | CONFLICT | absent | NO | NO | NO | NO | NO | **MISSING** | D-1 |
| Canonical role: `Receptionist` | CONFLICT | absent | NO | NO | NO | NO | NO | **MISSING** | D-1 |
| Canonical role: `School Admin` (unsourced) | CONFLICT | seeded, 92 codes | YES | YES | YES | YES | YES | **CONFLICT** | D-1 |
| `Teacher` role holds only teaching-scope codes | DECIDED | 6 codes; `attendance.record` correctly absent | YES | YES | YES | YES | YES | **PARTIAL** | D-1 |
| `attendance.record` assigned to a non-superuser role | DECIDED (source) | no such role exists | NO | n/a | NO | NO | PARTIAL | **PARTIAL** | D-1, I-02 |
| Per-route permission guard on the frontend | NOT_DECIDED | absent (`RequireAuth` = auth only) | n/a | n/a | NO | n/a | PARTIAL | **PARTIAL** | I-01 |
| Claim-derived landing destination per principal | CONFLICT (W-1/W-3) | all → `/dashboard` | NO | NO | NO | n/a | n/a | **MISSING** | I-03, I-04 |
| Role-shaped navigation structure | NOT_DECIDED | fixed 8 sections, items hidden | n/a | n/a | PARTIAL | n/a | YES | **PARTIAL** | I-05 |
| Operations Center / Work Queue ("what must I do now?") | CONFLICT (PT-C2) | absent | NO | NO | NO | NO | NO | **BLOCKED** | D-5, I-08 |
| Identity principal → Teacher relationship | NOT_DECIDED | absent by construction | NO | NO | NO | NO | n/a | **BLOCKED** | D-2, I-03 |
| `identity_users.person_id` populated at provisioning | NOT_DECIDED | column exists, never written | NO | NO | NO | PARTIAL | n/a | **MISSING** | D-2 |
| `person_id` / entity reference exposed on `/users/me` | NOT_DECIDED | not exposed | NO | NO | NO | n/a | n/a | **MISSING** | D-2, I-03 |
| Teacher self-scope ("my lessons / my groups / my students") | NOT_DECIDED | absent | NO | NO | NO | NO | NO | **BLOCKED** | D-2, D-3 |
| Salary visibility restricted from peers | NOT_DECIDED (R-7) | any `teachers.view` holder reads salary | NO | NO | NO | n/a | NO | **WRONG_MODEL** | D-3 |
| Row-level / attribute-based authorization | not ratified | absent | NO | NO | NO | NO | NO | **BLOCKED** | D-3 |
| Student / Parent / Guardian portal identity | OUT_OF_SCOPE (R-9) | absent | NO | NO | NO | NO | NO | **OUT_OF_SCOPE** | — |
| New permission vocabulary without governance | OUT_OF_SCOPE (R-8) | correctly not done | n/a | n/a | n/a | n/a | n/a | **EXACT** | — |
| Business (financial) authorization matrix | OUT_OF_SCOPE for Identity | absent | NO | NO | NO | NO | NO | **OUT_OF_SCOPE** | Finance BC |

---

## 23. GAP CLASSIFICATION SUMMARY

| Classification | Count | Rows |
|---|---|---|
| **EXACT** | 15 | authentication, claim snapshot, claims-only authz, in-memory token, user lifecycle, multi-role, custom roles, permission vocabulary, endpoint gating, no role-name authz, `super_admin` UI gate, nav filtering, tenant resolution, tenant isolation, R-8 restraint |
| **PARTIAL** | 5 | `Teacher` role composition, `attendance.record` homelessness, route guard, nav shape, (via Schedule) teacher filtering |
| **MISSING** | 7 | Director, Financial Officer, Receptionist, permission `Scope`, precedence/deny, landing resolution, `person_id` population + exposure |
| **WRONG_MODEL** | 1 | salary visibility gated by screen-entry permission |
| **BLOCKED** | 4 | principal → Teacher, teacher self-scope, row-level authz, Operations Center |
| **CONFLICT** | 6 | CONFLICT-1…CONFLICT-6 (§21) |
| **UNKNOWN** | 1 | unratified stakeholder types (Employee, Academic Manager, Coordinator, Cashier) |
| **OUT_OF_SCOPE** | 3 | portal identity, financial business-authorization matrix, new vocabulary without governance |

**Shape of the gap.** Nothing is wrong with the authorization *mechanism*. Every EXACT row is mechanism; every MISSING/BLOCKED row is either a **data decision** (which roles exist, what they hold), a **relationship decision** (principal → teacher), or a **presentation decision** (where does a principal land, what work is shown). That separation is what makes the act list below safely orderable.

---

## 24. RISK REGISTER

Risks to the *next* act, ranked by what they would cost to undo.

| ID | Risk | Why it is live | Severity | Mitigation |
|---|---|---|---|---|
| **R-1** | A workspace act introduces `role → landing route` mapping | It is the shortest path to "each role has a home", and `require_role` / `roles.includes` already exist as affordances | **HIGH** — reverses the product's single strongest property | Landing must be derived from **claims** (W-1). Any new `roles.includes` outside `AppShell`'s 3 `super_admin` items is a regression |
| **R-2** | Seeding Receptionist / Director / Financial Officer invents permission codes | `PermissionCode` is pattern-validated with **no whitelist** — a typo'd or invented code is accepted by the type system | **HIGH** | New roles must draw **only** from the existing 92 canonical codes. PT-V3 R-8 forbids new vocabulary without governance |
| **R-3** | `require_role` / `get_current_user_admin` get adopted | Both are defined, both have 0 business call sites, and `get_current_user_admin` checks a role name (`"admin"`) that is not even a seeded role | MEDIUM | Treat both as deprecated. Do not extend. (Removal is a cleanup act, not authorized here) |
| **R-4** | The Operations Center gets approximated as task widgets on existing screens | The requirement is compelling and the screens exist | **HIGH** — creates a competing workflow, the exact failure Attendance V2 removed | PT-C2 is BLOCKED. Nothing until `D-5` |
| **R-5** | `teachers.user_id` is repointed at `identity_users` without ADR review | It looks like a two-line FK fix | **HIGH** — touches ADR-041 RT-4 and the anchor invariant pinned by `test_teacher_anchor.py`; requires backfill of existing rows | Requires `D-2`. Option 1 (populate `person_id`) is additive and lower-risk than option 2 |
| **R-6** | Salary gets hidden in the frontend only | Fastest visible fix for the §17 defect | MEDIUM — the API still returns the field; the data is one devtools tab away | The fix must be server-side (own permission code or scope predicate). Requires `D-3` |
| **R-7** | Adding a per-route permission guard silently locks legitimate principals out | A wrong permission constant on a guard turns a working screen into a redirect | MEDIUM | Each guard must use the **same** code the target endpoint enforces, mirroring `AppShell`'s existing map; needs a test per guarded route |
| **R-8** | Governance docs stay stale (91/8 vs 92/6) | Already true today (`CONFLICT-3`) | LOW — documentation only | Correct during the next authorized governance pass, citing the seed |

---

## 25. DEPENDENCY-ORDERED ACT LIST

**No act below is authorized by this audit.** This is the ordering, not a licence. Acts are listed so that each depends only on earlier ones.

### I-01 — Per-route permission guard (frontend only)

| Field | Value |
|---|---|
| **Objective** | Extend `RequireAuth` (or add a sibling) so each route declares the permission its screen needs, using the same code the target endpoint enforces; unauthorized navigation redirects to a destination the principal can use |
| **Dependency** | none — the only act with no blocker |
| **Backend?** | NO |
| **Frontend?** | YES (`App.tsx`, reuse of `AppShell`'s existing permission map) |
| **Migration?** | NO |
| **Permission?** | NO — reuses existing codes |
| **Seed?** | NO |
| **Risk** | `R-7` (wrong constant locks users out) |
| **Tests** | Per guarded route: permitted principal renders; unpermitted principal redirects. Regression: no new `roles.includes` |
| **Owner decision required** | NO |

### I-02 — Seed the ratified canonical roles

| Field | Value |
|---|---|
| **Objective** | Add `Director`, `Financial Officer`, `Receptionist` to `BASELINE_ROLES`, each composed **only** from the existing 92 canonical codes; give `Receptionist` `attendance.record` (§4.3a); resolve the status of the unsourced `School Admin` |
| **Dependency** | **`D-1`** (owner must ratify the role set and each role's code list) |
| **Backend?** | NO — role CRUD and permission grant already exist (§10) |
| **Frontend?** | NO |
| **Migration?** | NO — roles are data, not schema |
| **Permission?** | NO new codes (`R-2`, PT-V3 R-8) |
| **Seed?** | **YES** — `backend/scripts/seed_identity_roles.py` |
| **Risk** | `R-2`. Also: `_reconcile_permissions` prunes non-canonical grants on baseline roles, so a mis-specified code is silently dropped rather than erroring |
| **Tests** | Extend `backend/tests/infrastructure/identity/test_seed_identity_roles.py`: exact code set per new role; `attendance.record` present on Receptionist and still absent on Teacher; idempotent re-seed; `AUTHORIZED_UNASSIGNED_CODES` stays empty |
| **Owner decision required** | **YES — `D-1`** |

### I-03 — Identity principal → Teacher relationship

| Field | Value |
|---|---|
| **Objective** | Establish and expose the principal → teacher link so self-scoped reads become possible |
| **Dependency** | **`D-2`** (which of the three designs in §18.3) |
| **Backend?** | YES — populate the link at teacher provisioning; expose a reference on `GET /users/me` |
| **Frontend?** | Minor — surface the reference in `AuthContext` claims |
| **Migration?** | **Design-dependent.** Option 1 (`person_id`): backfill only. Option 2 (repoint FK): schema migration + backfill + ADR-041 revision. Option 3 (mapping table): new table |
| **Permission?** | NO |
| **Seed?** | Possibly — existing seeded teachers need backfilling |
| **Risk** | **`R-5`** — the anchor invariant is pinned by `test_teacher_anchor.py`; breaking it breaks teacher provisioning |
| **Tests** | Provisioning writes the link; `/users/me` returns it; existing teachers resolve after backfill; `test_teacher_anchor.py` still passes unchanged |
| **Owner decision required** | **YES — `D-2`** |

### I-04 — Claim-derived landing destination

| Field | Value |
|---|---|
| **Objective** | Replace the unconditional `/dashboard` landing (post-login and `*` fallback) with a destination **derived from the principal's permission claims** — never from a role name |
| **Dependency** | `I-01` (guard must exist first, or a redirect can bounce). Independent of `D-5`: *where you land* is separable from *the Operations Center* (§6.3) |
| **Backend?** | NO — claims already carry what is needed |
| **Frontend?** | YES (`App.tsx`, `AuthContext`) |
| **Migration?** | NO |
| **Permission?** | NO |
| **Seed?** | NO |
| **Risk** | **`R-1`** — highest-risk act in the list. Must be a claims→route resolver, not a roles table |
| **Tests** | A 6-code Teacher principal does not land on a dashboard of gated-away cards; a permissionless principal lands somewhere honest; **no `roles.includes` added**; no redirect loop with `I-01` |
| **Owner decision required** | NO for the mechanism; **YES** if the destination for any persona is contested |

### I-05 — Role-shaped navigation

| Field | Value |
|---|---|
| **Objective** | Let navigation *structure* (section order/emphasis, not just item visibility) reflect the principal's permission profile |
| **Dependency** | `I-02` (needs real role profiles to shape against), `I-04` |
| **Backend?** | NO |
| **Frontend?** | YES (`AppShell.tsx`) |
| **Migration?** | NO · **Permission?** NO · **Seed?** NO |
| **Risk** | `R-1`; also churn against `AppShell.test.tsx` |
| **Tests** | Visibility rules unchanged; structure varies by claim set; the 3 `super_admin` gates untouched |
| **Owner decision required** | **YES** — cosmetic priority per persona is a product call |

### I-06 — Salary visibility fix

| Field | Value |
|---|---|
| **Objective** | Stop `teachers.view` holders reading peers' salary (§17, PT-V3 R-7) |
| **Dependency** | **`D-3`** — own permission code vs scope predicate. If a new code: also PT-V3 R-8 governance. If scope: blocked behind §19 |
| **Backend?** | **YES** — must be server-side (`R-6`) |
| **Frontend?** | YES — conditional render follows the server rule |
| **Migration?** | NO · **Seed?** YES if a new code is ratified (role composition changes) |
| **Permission?** | **Possibly a new code** — requires governance |
| **Risk** | `R-6` (frontend-only fix is not a fix); over-restricting breaks payroll/HR reads |
| **Tests** | Teacher principal cannot read another teacher's salary via the API; authorized principal can; frontend hides only what the server withholds |
| **Owner decision required** | **YES — `D-3`** |

### I-07 — Teacher self-scope ("my lessons / my groups")

| Field | Value |
|---|---|
| **Objective** | Server-side self-scoping for teacher-facing reads |
| **Dependency** | `I-03` (**BLOCKED**) **and** `D-3`/§19 (scope has no representation in the permission vocabulary) |
| **Backend?** | YES · **Frontend?** YES · **Migration?** probably NO · **Permission?** design-dependent · **Seed?** NO |
| **Risk** | HIGH — introduces the first intra-tenant row-level rule in the product; §19 `DS-4` says row-level authz is unratified |
| **Tests** | Teacher sees only own lessons/groups; tenant isolation unaffected; a non-teacher principal is unaffected |
| **Owner decision required** | **YES — `D-2` + `D-3`** |

### I-08 — Operations Center / Work Queue

| Field | Value |
|---|---|
| **Objective** | The recovered requirement (§6.1): per-principal, permission-derived answer to *"what must I do now?"* |
| **Dependency** | **`D-5`** — PT-C2, owner authorization explicitly withheld; the referenced `ADR-023` does not exist |
| **Backend?** | YES (substantial) · **Frontend?** YES (substantial) · **Migration?** likely · **Permission?** likely new vocabulary (R-8) · **Seed?** likely |
| **Risk** | **`R-4`** — must not be approximated piecemeal |
| **Tests** | To be defined with the ADR |
| **Owner decision required** | **YES — `D-5`. BLOCKED until then.** |

### Dependency graph

```
I-01 ──► I-04 ──► I-05
              ▲
D-1 ──► I-02 ─┘
D-2 ──► I-03 ──► I-07 ◄── D-3
D-3 ──► I-06
D-5 ──► I-08   (BLOCKED)
```

Only **I-01** is executable without an owner ruling.

---

## 26. OWNER DECISIONS REQUIRED, VERIFICATION PERFORMED, AND SAFETY

### 26.1 Owner decisions

| ID | Decision required | Why it cannot be inferred | Blocks |
|---|---|---|---|
| **D-1** | **The canonical role set.** Are the four ratified organizational roles (Director, Financial Officer, Receptionist, Teacher) the canonical set? What is `School Admin` — keep, rename to `Director`, or retire? Exact permission codes per new role, drawn only from the existing 92 | `CONFLICT-1`: three mutually inconsistent role models exist (4 ratified / 11 discovery / 3 seeded). The mandate explicitly forbids assuming a role set | `I-02`, `I-05` |
| **D-2** | **The principal → Teacher relationship design.** Option 1 populate `identity_users.person_id`; Option 2 repoint `teachers.user_id` at `identity_users`; Option 3 an explicit mapping table | Each carries different migration, backfill and ADR-041 consequences. Mandate: *"DO NOT create the relationship during this audit"* | `I-03`, `I-07`, and indirectly `I-06` |
| **D-3** | **Where data scope lives.** Is intra-tenant scope a permission-code dimension, a policy object, or a repository predicate? And is salary a scope problem or a distinct permission code (PT-V3 R-7)? | The designed `Scope` dimension (P-2) has no representation in `PermissionCode`; row-level authorization is unratified (`DS-4`). Cannot be inferred | `I-06`, `I-07`, all of §19 |
| **D-4** | **Multi-role semantics.** Is the flat union the intended rule, or are "precedence rules" (ID-6) still required? Are deny rules in scope? | Named in the discovery document, never defined. Nothing currently depends on it | future authz work |
| **D-5** | **Operations Center / Work Queue authorization** (PT-C2), and whether `ADR-023` is to be written | Endorsed in the primary source; authorization explicitly withheld; the named ADR does not exist | `I-08` |

### 26.2 What was verified, and how

| Claim | Method | Result |
|---|---|---|
| 92 canonical permission codes, 23 families; `AUTHORIZED_UNASSIGNED_CODES` empty | read `seed_identity_roles.py` | confirmed |
| 3 baseline roles; Teacher holds exactly 6 codes; `attendance.record` absent from Teacher | read `seed_identity_roles.py` | confirmed |
| 234 `require_*` call sites across 26 files under `backend/app/api/v1` | grep count | confirmed |
| `require_role` and `get_current_user_admin`: 0 business call sites | grep | confirmed (definitions only) |
| Frontend role-name references: 5, all `super_admin` nav in `AppShell.tsx` | grep | confirmed |
| `GET /users/me` returns no `person_id` / teacher reference | read `identity/users.py` | confirmed |
| `teachers.user_id → users.id` (legacy table), unique, not null | read `models/teacher.py:30` | confirmed |
| Teacher provisioning creates identity user + legacy anchor (`!legacy-auth-disabled`) + teacher row | read `tests/api/business/test_teacher_anchor.py` | confirmed |
| `person_id` never populated at teacher provisioning | read teacher provisioning path | confirmed |
| `RequireAuth` checks authentication only; login and `*` both → `/dashboard` | read `App.tsx` (95, 128, 215) | confirmed |
| Effective permissions = flat union across active assignments | read `permission_provider.py` | confirmed |
| Salary rendered under `teachers.view` only | read `TeacherDetail.tsx:120` | confirmed |
| Org model, BD-ORG-001/002/003, financial-matrix caveat, "according to their permissions" | decoded `chat.html` to a scratch file **outside the repo**, targeted extraction | confirmed |
| `verification/EDUNOVA_ATTENDANCE_V2_IMPLEMENTATION_REPORT.md` exists | `ls` + Read | **does not exist** — recorded as a MISSING SOURCE (§2) |
| Reconciliation doc figures (91 codes / 8 Teacher codes) | compared to seed | **stale** — `CONFLICT-3` |

**Not verified / out of scope by mandate:** no migrations run, no seed executed, no database read or written, no tests executed, no role assignment inspected in a live database. Alembic revision state was **not** re-checked in this audit (it was verified as `b8c9d0e1f2a3`, current == head, 0 pending, during the preceding Attendance act; that figure is carried forward, not re-measured here).

### 26.3 Unknowns recorded rather than guessed

- **Precedence rules** (ID-6) — named, never defined. `NOT_DECIDED`.
- **Unratified stakeholder types** (Employee, Academic Manager, Coordinator, Cashier) — present in `AUTH_STAKEHOLDERS.md`, absent from the primary source. `UNKNOWN`.
- **`School Admin` provenance** — appears in no source document. `CONFLICT`, folded into `D-1`.
- **Whether the personas/workspaces framing supersedes the Operations Center** framing, or approximates it. Both recorded; not resolved.

---

## FINAL SAFETY BLOCK

```
IDENTITY / USERS / ROLE WORKSPACES V2  =  AUDIT COMPLETE (READ-ONLY)

Authorization mechanism        = EXACT      (permission-driven; 234 sites / 26 files; 0 role-name gates in business logic)
Role-name gates               = 3          (super_admin Identity nav only — by design, ADR-026 / PT-V3 R-3)
Canonical role set            = CONFLICT   (4 ratified vs 11 discovery vs 3 seeded)  → D-1
Permission vocabulary         = EXACT      (92 codes, 23 families, no unassigned)
Permission Scope dimension    = MISSING                                             → D-3
Multi-role assignment         = EXACT      (time-bounded, revocable, per-tenant)
Role precedence / deny        = MISSING    (flat union only)                         → D-4
Tenant isolation              = EXACT      (server-side, repository-enforced)
Route permission guard        = PARTIAL    (auth-only; API still enforces)           → I-01
Landing / workspace model     = MISSING    (all principals → /dashboard)             → I-04
Navigation visibility         = EXACT      (filtered on real endpoint permissions)
Navigation structure          = PARTIAL    (fixed 8 sections)                        → I-05
Identity principal -> Teacher = BLOCKED    (disjoint ID spaces; person_id never set) → D-2
Teacher self-scope            = BLOCKED    (depends on D-2 + D-3)
Salary visibility             = WRONG_MODEL (live defect, PT-V3 R-7)                 → D-3 / I-06
Row-level authorization       = BLOCKED    (unratified)
Operations Center / Work Queue= BLOCKED    (PT-C2; ADR-023 does not exist)           → D-5
Attendance ownership          = PARTIAL    (Teacher exclusion honoured; no Receptionist role to hold attendance.record)

Owner decisions required      = D-1, D-2, D-3, D-4, D-5
Acts executable without a ruling = I-01 only

Git branch                    = feat/frontend-ux-01
HEAD                          = b506d9d
Pre-existing dirty work       = PRESERVED (176 modified, untracked tree untouched; no reset/clean/stash/checkout run)

CODE CHANGED      = NO
DATABASE CHANGED  = NO
MIGRATION CHANGED = NO
SEED CHANGED      = NO
TESTS CHANGED     = NO
FILES CREATED     = 1  (verification/EDUNOVA_IDENTITY_USERS_WORKSPACES_V2_RECONSTRUCTION_AUDIT.md — this report)
STAGED            = NONE
COMMIT            = NONE
```

**STOP. Audit complete. No implementation performed. Awaiting owner decisions D-1 … D-5.**
