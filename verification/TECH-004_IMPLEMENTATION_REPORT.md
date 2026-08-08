# TECH-004 — Teachers Legacy Runtime Retirement — Implementation Report

- **Sprint:** TECH-004 (platform retirement sprint — NOT BCMP, NOT a Teacher BC modernization)
- **Date:** 2026-08-08
- **Status:** IMPLEMENTATION COMPLETE — READY FOR CERTIFICATION
- **Authorizing basis:** Roadmap Reset 10.62.1 + `verification/TECH-004_PHASE1_AUDIT.md` (verdict GO — Option A narrow retirement)
- **Strict rules honored:** zero schema/migration/API/ADR/Constitution changes; zero commits; registers untouched during implementation

---

## 1. Scope

Retire the **last live legacy service runtime** (`app/api/v1/teachers.py → teacher_service.py → teacher_repository.py`) while preserving the load-bearing legacy `users`/`teachers`/`schools` anchors required by the existing Teacher contract. Implementation vehicle = Option A (narrow retirement): the router now carries the anchor persistence inline; Identity keeps owning provisioning.

## 2. Before / after architecture

**Before (legacy runtime):** router → `TeacherService` (business CRUD + tenant gating + `LEGACY_AUTH_DISABLED_HASH`) → `TeacherRepository` (joinedload user, scoped queries) → ORM (`User`/`Teacher`).
**After:** router carries a file-scoped `_TeacherAnchor` (same behaviors: joined user load, `users.school_id` tenant scope, cross-tenant `ForbiddenHTTP`, response mapping, anchor create/update/delete) → ORM directly. Identity provisioning snippet (Create → Activate → AssignRole Teacher w/ tenant) is byte-identical to the certified ID-008 flow. The sentinel constant moved to `app/models/user.py` (its true home — the `users` table contract); `scripts/create_admin.py` re-pointed there.

## 3. Files retired (importer-gate evidence)

| Retired | Type | Importer evidence |
|---|---|---|
| `app/services/teacher_service.py` (class + sentinel) | legacy service | production importer was only `app/api/v1/teachers.py:37` (now removed); `create_admin` imported only the constant (re-pointed to `app.models.user`) |
| `app/repositories/teacher_repository.py` | legacy repository | only importer was `teacher_service` (retired) |
| `tests/factories/user_factory.py` | orphan factory | 0 importers anywhere (grep across app/scripts/tests) |

## 4. Files retained

- `app/api/v1/teachers.py` — router (re-pointed in place; route paths/methods/perms/DTOs unchanged)
- `app/models/user.py` — `users` ORM + new `LEGACY_AUTH_DISABLED_HASH` constant (anchor contract; `teachers.user_id` FK)
- `app/models/teacher.py`, `app/models/school.py` — anchors (schools has 12 FK consumers; untouched)
- `app/schemas/teacher.py` — DTO contract (unchanged)
- `scripts/create_admin.py`, `scripts/create_school.py` — dev provisioning (import re-point only)
- All frozen repositories used by certified BCs (`student_repository` etc.) — untouched
- `app/services/{base,attendance,group,level,program}_service.py` — dead leftovers from BCMP-003/004/005 in-place replacements (0 production importers, documented INFO-02; not in TECH-004 scope)

## 5. Importer gate (post-change)

`teacher_service`, `teacher_repository`, `UserFactory`: **0 references** in app/, scripts/, tests/ (grep re-verified). If retained — n/a (all retired).

## 6. Teacher creation path (ratified — no second Identity user)

`POST /teachers/`: tenant from `ICurrentUser.tenant_id` claim; Identity email gate (`DUPLICATE_EMAIL` 409); employee-code gate (409); Argon2 hash at the boundary; `CreateUserCommand` (PENDING) → `ActivateUserCommand` → `AssignRoleCommand('Teacher', tenant_id)`; legacy anchor guard; `_TeacherAnchor.create_anchor` writes `users(school_id, profile, sentinel)` + `teachers(user_id FK, employee_code, ...)`. **Exactly ONE identity row + ONE legacy anchor row + ONE teacher row** — pinned by both new API tests and the live-PG smoke (counters executed).

## 7. R-02 — DELETE semantics (risk resolved as contractual preservation)

Traced: `DELETE /teachers/{id}` deletes the teacher row + its legacy `users` anchor row; the Identity principal and its Teacher membership are **intentionally untouched** (Identity owns identity lifecycle; business endpoints delete only business rows — ID-008 decomposition). Existing tests/API expect exactly this (F3 delete tests assert cross-tenant 403, and the own-tenant delete 200 contract asserted openly by pinned test + PG smoke). No new architectural decision was required — the inherited behavior IS the ratified contract; recorded as **INFO-03** (documented limitation: an ACTIVE Identity principal with a Teacher role legally outlives the business row; a future lifecycle decision — e.g., deactivation on delete — would require an ADR).

## 8. Identity integration

Unchanged: Identity owns user creation (identity_users), credentials (Argon2), status (PENDING→ACTIVE), and tenant membership (role assignment with tenant_id). The legacy row remains only the required business FK anchor — profile fields that Identity does not model, NOT NULL `password_hash` satisfied by the sentinel; nothing authenticates against it (legacy auth stack gone since TECH-002).

## 9. User/School anchor rationale

`teachers.user_id → users.id` UNIQUE FK is the sole consumer of legacy `users` (verified FK graph; schools has 12 FK children). The tables carry business data + profile fields and remain the contract; any removal would require a new FK target (schema change) — explicitly out of scope. The anchor row stays.

## 10. Tests

- New: `tests/api/business/test_teacher_anchor.py` — 5 tests pin: single-identity provisioning + anchor count + sentinel, dup employee code 409 with NO identity row, R-02 delete semantics + surviving principal, update contract fields, tenant-scoped list + cross-tenant 403.
- F3 suite `tests/api/business/test_business_authorization.py` (28) — unchanged, still green.
- Full suite: **2,408 passed / 0 failed** (2,403 + 5 new; 0 removed).

## 11. Quality gates

| Gate | Result |
|---|---|
| pytest (full) | **2,408 passed / 0 failed** |
| ruff app + scripts + new tests | clean |
| mypy app | **609 files, 0 errors** (611 − 2 retired) |
| compileall | PASS |
| configure_mappers | PASS |
| alembic | single head `a98ef970128f`, **no migration** (0 alembic files changed) |
| dev PG | current==head; teachers 0 rows before+after, users 1 (admin anchor), schema untouched |

## 12. OpenAPI

**85 paths / 114 methods — unchanged exactly.** Teacher endpoints: `GET/GET/POST/PUT/DELETE` on `/teachers/` + `/teachers/{teacher_id}` (same 2 paths / 5 methods as pre-sprint; `/lessons/{lesson_id}/teacher` is an unrelated certified Teaching route).

## 13. Runtime smoke

PASS: `/openapi.json` 200, `/docs` 200, unauthenticated `/teachers/` `/students` `/classes POST` → 401 (×4), DELETE on unrouted `/classes/{id}` → 405, DELETE `/teachers/{id}` unauthenticated → 401.

## 14. PostgreSQL smoke

`scripts/t004_pg_smoke.py` on fresh scratch `edunova_t004` (alembic head + seed + real API; DB rebuilt + dropped): **PG SMOKE PASS** — create → exactly 1 identity/1 anchor/1 teacher + sentinel; teacher authenticates via Identity; list/get/update 200; dupes 409 ×2; cross-tenant GET 403 FORBIDDEN; view-only PUT 403; **R-02 DELETE live**: business+anchor gone (0), identity principal survives + still logs in; unauthenticated 401.

## 15. Regression

Certified verticals re-run: classes + academic-years + students + subjects + attendance + enrollments + business-authorization F3 + teacher-anchor = **179 passed**. Full suite green ⇒ zero certified-BC regressions; frozen readers untouched; Identity + TECH-003 (snapshot authz) suites included in the 2,408.

## 16. Non-goals

✔ not a Teacher BC modernization ✔ not BCMP ✔ not Identity redesign ✔ no ADR-040 created ✔ no migration/tables/FK changes ✔ no `users`/`schools`/`teachers` ORM retirement ✔ no register modifications ✔ no commits.

## 17. INFO items

1. **INFO-01 — profile-source note:** Teacher profile fields continue to come from the legacy `users` anchor (Identity models none) — a future namification would need an Identity/person ratification (ADR), NOT this sprint.
2. **INFO-02 — residual dead legacy services:** `app/services/{base,attendance,group,level,program}_service.py` remain at 0 production/0 test importers (BCMP-003/004/005 residue). Outside TECH-004 (teacher-only charter); candidate for a future hygiene pass.
3. **INFO-03 — R-02 contractual note:** teacher business DELETE intentionally leaves the Identity principal active (documented behavior, contract preserved); a future decision may ratify identity deactivation on business delete — requires ADR.

## 18. Final verdict

> **TECH-004 IMPLEMENTATION COMPLETE** — the last live legacy service runtime is retired; importer gate 0/0/0; API contract, tenant isolation, authorization, Identity provisioning and every certified BC preserved; zero migrations; gates fully green; ready for independent certification.