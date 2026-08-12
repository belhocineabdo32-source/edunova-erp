# BCMP-015R — INDEPENDENT CERTIFICATION REVIEW

**Reviewer:** Independent Certification Board (IARB)
**Subject:** BCMP-015 — Teacher Domain Modernization
**ADR:** ADR-041 (FROZEN, RT-1…RT-9 ratified 2026-08-11)
**Baseline HEAD:** `a7672b66fc85657e89cc757c9b51be06ec5cfc1b`
**Migration:** `c2a3b4c5d6e7`
**Mode:** STRICT READ-ONLY review — zero mutations to application/tests/schema/migrations/API/seed/ADRs/Constitution/registers; no commits; only this artifact created.
**Date:** 2026-08-11

---

## 1. Certification Decision

```
✓ BCMP-015 CERTIFIED — READY FOR STAGE-7
```

**30 / 30 checks PASS. 0 BLOCKING findings. All claims independently reproduced.**

---

## 2. Certification Contract — 30 Checks (independently re-executed)

| # | Check | Evidence | Verdict |
|---|---|---|---|
| 1 | ADR-041 compliance (RT-1…RT-9) | RT-1…RT-9 ratify tuple read from ADR-041 §22; every RT mapped to a source artifact (see §3) | PASS |
| 2 | Teacher aggregate invariants | `app/domains/teachers/entities/teacher.py`: `tenant_id`, `version` (via `_increment_version`), `is_active: bool = True`; `email` immutable (no `email` param in `update()`); 1:1 storage row | PASS |
| 3 | Tenant binding from `ICurrentUser` only | `app/api/v1/teachers.py`: `tenant_id: str = Depends(get_current_tenant)`; `CreateTeacherCommand.tenant_id` docstring "NEVER client-supplied"; `TeacherCreate`/`TeacherUpdate` schemas have NO `tenant_id` field (extra="forbid") | PASS |
| 4 | Tenant isolation A↔B | `_probe_teacher_owned` → `ForbiddenHTTP` (403) cross-tenant; handler returns `NOT_FOUND` when `entity.tenant_id != command.tenant_id`; repo `_scoped` by tenant. Independent HTTP probe C3: cross-tenant GET → **403**; driver B8: cross-tenant read → NOT_FOUND | PASS |
| 5 | Migration additive + ADR-028 | `c2a3b4c5d6e7`: `op.add_column` ×7 + `op.create_index` + `op.execute` backfill ONLY; no drop/rename/table/enum/FK; docstring cites ADR-028 §12 | PASS |
| 6 | Deterministic backfill (school_id→tenant_id) | `UPDATE teachers SET tenant_id=u.school_id … FROM users u WHERE teachers.user_id=u.id AND teachers.tenant_id=''`; driver A2/A4 verified column-by-column (tenant, version, is_active, first/last/email/phone) | PASS |
| 7 | Migration roundtrip (fresh PG) | Independent driver phase A: upgrade→9-col shape→seed legacy row→upgrade→backfill verified→downgrade (columns gone, row intact, index gone)→re-upgrade→re-backfill verified | PASS |
| 8 | Alembic single head + current==head | `ScriptDirectory.get_heads()` == `['c2a3b4c5d6e7']`; scratch `alembic_version` == head after run | PASS |
| 9 | Provisioning = 1 principal + 1 anchor + 1 teacher | Driver B4: `counts() == (1,1,1)`; runtime smoke: POST invariant 1/1/1 | PASS |
| 10 | Duplicate protection (no extra principal) | Driver B6/B7: dup employee_code → `CONFLICT`, `counts()==(1,1,1)` (0 extra rows); API dup → 409 DUPLICATE_EMPLOYEE_CODE with 0 identity rows | PASS |
| 11 | Deactivation → `is_active=false` (RT-1) | Driver B9 + handler `UpdateTeacherHandler.deactivate()` → `entity.is_active=False`; PG smoke "PUT false → inactive" | PASS |
| 12 | DELETE behavior → 405 | `DELETE /teachers/{id}` un-routed (no route); driver C4 → **405**; API test `test_delete_is_not_routed_returns_405` | PASS |
| 13 | Identity SUSPENDED via existing machinery (RT-2) | Driver B10: `identity_users.status == 'SUSPENDED'`; `UpdateTeacherHandler._suspend_identity` → existing `DeactivateUserHandler` (no new Identity domain logic) | PASS |
| 14 | Auth gate blocks suspended Teacher | Driver B11: ALL credentials `is_active=false`; C6: login → **401** after deactivate | PASS |
| 15 | Membership/role preserved | Driver B12: `identity_role_assignments` count == 1 across SUSPENDED; handler never touches assignments | PASS |
| 16 | Role inertness while SUSPENDED | Status gate (`status=='ACTIVE' AND credential active`) precedes authorization; B11+B14 prove SUSPENDED cannot authenticate → cannot exercise the preserved role | PASS |
| 17 | Same-record reactivation (RT-5) | Driver B14/B18: reactivation on SAME `teacher.id`; `User.reactivate()` (existing domain method verified at `app/domains/identity/entities/user.py:179`) | PASS |
| 18 | Identity ACTIVE + credentials restored | Driver B15/B16: `status=='ACTIVE'`, same credential re-activated, no reset; C7/C8: login restores | PASS |
| 19 | No second principal on reactivation | Driver B17: `counts()==(1,1,1)`; same `identity_users.id` retained | PASS |
| 20 | Original Teacher row/ID retained | Driver B18: teacher row count == 1, same id; no re-provisioning | PASS |
| 21 | `is_active` authoritative reporting source (RT-6) | Reads come from `SqlAlchemyTeacherRepository` (teacher row); `users.is_active` retired from reporting (docstring + grep: no Teacher-path reader of `users.is_active`); response `is_active` from teacher DTO | PASS |
| 22 | Permission delta (teachers.delete retired) | `git diff scripts/seed_identity_roles.py` = ONLY `teachers.delete` removed from super_admin + School Admin (2 lines) + comments; canonical matrix = **92** (28/56/8); `teachers.delete` absent from live `BASELINE_ROLES`; Teacher role = 8 (unchanged) | PASS |
| 23 | API contract | `app/api/v1/teachers.py`: `GET /` (200), `POST /` (200), `GET /{id}` (200), `PUT /{id}` (200, no response_model — legacy parity); DELETE un-routed (405). All independently exercised in driver C | PASS |
| 24 | API authorization parity (401/403/404) | 401 unauth (router requires `require_permission`), 403 cross-tenant (C3), 404 missing (`_probe_teacher_owned`), 409 dup/CONFLICT, 400 inactive→inactive; `_fail` mapping verified | PASS |
| 25 | OpenAPI measure + delta explanation | Independent measure: **89 paths / 117 methods** (baseline 89/118). Delta = teachers DELETE removed ONLY (−1 method); 4 remaining DELETEs are other BCs (students/classes/…) untouched | PASS |
| 26 | Version/concurrency (stale → ConflictError/409) | `app/infrastructure/persistence/teachers/teacher_repository.py`: version-guarded UPDATE → `ConflictError` when rowcount 0; router `_run_command` maps `ConflictError → 409`; driver B19: stale-version → ConflictError; test `test_stale_version_update_raises_conflict`; `version` never exposed (P4) | PASS |
| 27 | PostgreSQL live smoke (real API + repos/UoW) | Fresh scratch `edunova_015`: handler smoke **SMOKE PASS (27 checks)** + runtime smoke **RUNTIME SMOKE PASS (15 probes)**; independent driver (C:/tmp) **PASS (A+B+C)** — migration/seed/startup/health/login/create/counts/duplicate/GET/PUT/cross-tenant/deactivate/SUSPENDED/auth-rejected/role-preserved/reactivate/ACTIVE/auth-ok/same-principal/same-row/DELETE/stale-version/reporting | PASS |
| 28 | Regression (full + verticals) | Full suite **2528 passed / 0 failed** (vs certified baseline 2478 + 50 new); targeted verticals **775 passed** (Teacher + Identity + tenant/auth + Finance F3 + classes/students/academic_years/subjects) | PASS |
| 29 | Quality gates | ruff `app scripts alembic` = clean; ruff NEW teacher test files = clean; ruff `tests/` = 21 findings (exactly the certified baseline; zero teacher files); mypy **627 files clean**; compileall OK; `configure_mappers` OK | PASS |
| 30 | Scope/governance integrity | HEAD `a7672b6` (before==after); ADR-040/041/ratification sha256 unchanged; registers = 4 pre-existing modifications (no new); dev DB `a98ef970128f`, no additive cols, 0 teacher rows; no graphify-out staging; no generated files; 0 reviewer mutations | PASS |

---

## 3. RT-1…RT-9 → Implementation mapping (Check 1)

| RT | Ratified decision | Implementation evidence |
|---|---|---|
| RT-1 | Deactivation = termination; DELETE retired → 405 | `deactivate()` flips `is_active`; DELETE route absent; `app/api/v1/teachers.py` docstring "NO DELETE"; API test 405 |
| RT-2 | SUSPENDED via existing `DeactivateUserCommand` | `_suspend_identity` → existing `DeactivateUserHandler` (status + credential deactivation + `UserDisabled`); login gate 401 |
| RT-3 | Role/membership preserved, inert while SUSPENDED | `identity_role_assignments` untouched; status gate precedes authz; driver B12 |
| RT-4 | Teacher BC owns profile; legacy `users` = anchor retained | additive profile carriers on `teachers`; `_TeacherAnchor` creates `users` row (sentinel hash), never authenticates; `email` immutable via API |
| RT-5 | Same-record reactivation (business + status ACTIVE + credentials) | `_reactivate_identity` → existing `User.reactivate()` (verified at `user.py:179`); no re-provisioning, no forced reset; driver B14–B18 |
| RT-6 | Authoritative reporting = `Teacher.is_active` | reads from teacher repo; `users.is_active` retired from reporting; response `is_active` from teacher DTO |
| RT-7 | No architectural permission delta; `teachers.delete` retired | seed delta = `teachers.delete` ×2 removed; canonical 92; no unrelated change |
| RT-8 | Additive modernization scope; anchor sub-scope per RT-4 | migration additive-only; anchor retained (no retirement); `inactive->inactive` → 400 (no status machine) |
| RT-9 | Additive migration guard (single head, roundtrip) | `c2a3b4c5d6e7` single head; roundtrip verified (A7); ADR-028 §12 cited |

---

## 4. Findings

### BLOCKING
**None.**

### NON-BLOCKING
**None.**

### INFORMATIONAL

- **INFO-1 — migration docstring/code discrepancy (phone backfill).** The migration docstring states `phone has no legacy source and stays NULL (no invented value)` but the executed `UPDATE` backfills `phone = u.phone` (the legacy `users.phone` IS the source). Code behavior is **correct** and verified (driver A2/A4, PG smoke `phone backfilled from the anchor`), so the docstring is stale/wrong, not the behavior. Recommendation only: align the docstring with the backfill. Does not affect any RT, data integrity, or migration roundtrip.

- **INFO-2 — existing access tokens valid until expiry (session not revoked on suspension).** RT-2 blocks NEW authentication immediately (verified 401). Already-issued JWTs carry the claim snapshot and expire per the certified token policy; proactive session revocation is Identity's separate machinery (no ratified requirement). Identical to certified BCMP-012 behavior.

- **INFO-3 — anchor profile columns (`users.first_name/last_name/email/phone/is_active`) are now inert mirrors.** Nothing in the Teacher path reads them for reporting (RT-6); they are written once at provisioning. Anchor retirement remains a future implementation-evidence-gated act (RT-4/RT-8) — not exercised here.

- **INFO-4 — dev DB deployment is a separate runbook act.** Dev DB confirmed untouched (`a98ef970128f`, no additive columns, 0 teacher rows). No migration applied to dev during this review or the implementation phase.

---

## 5. Per-Dimension Results

- **Migration result:** PASS — `c2a3b4c5d6e7` additive-only, deterministic anchor-join backfill, fresh-PG roundtrip verified (upgrade→seed→upgrade→backfill→downgrade-intact→re-upgrade-re-backfill), single head, current==head.
- **RBAC result:** PASS — canonical **92** (super_admin 28 / School Admin 56 / Teacher 8); `teachers.delete` retired at implementation; no unrelated permission change (git diff = 2 code removals + comments).
- **Identity result:** PASS — deactivation → SUSPENDED + all credentials deactivated + auth blocked; reactivation → same principal ACTIVE + credentials restored + no second principal; existing domain machinery only (`DeactivateUserCommand` / `User.reactivate()`); no new Identity domain logic added.
- **Tenant result:** PASS — tenant bound exclusively to `ICurrentUser.tenant_id`; cross-tenant access 403 (ownership probe) / 404 (missing); tenant scoping at repo + handler; `tenant_id==users.school_id` join invariant holds (no drift).
- **API result:** PASS — `GET /`, `POST /` (200), `GET /{id}` (200), `PUT /{id}` (200, no response_model — legacy parity); DELETE un-routed → 405; 401/403/404/409/400 mapping verified; response exposes no `version` (P4).
- **PostgreSQL result:** PASS — fresh scratch `edunova_015`: handler smoke 27/27, runtime smoke 15/15; independent IARB driver (C:/tmp, external to repo) A+B+C fully PASS; scratch dropped after.
- **Regression result:** PASS — full suite **2528/0**; targeted verticals **775/0** (Teacher, Identity, tenant/auth, Finance F3, certified BCs classes/students/academic_years/subjects). No failure classified pre-existing without proof (every failure would have blocked — none occurred).
- **Governance integrity:** PASS — HEAD before == HEAD after (`a7672b66`); ADR-041/ADR-040/ratification unchanged (sha256 matched); registers unchanged (4 pre-existing modifications only); dev DB untouched; BCMP-013 Scheduling NOT AUTHORIZED (reservation intact, no scheduling code); reviewer mutations = 0 (only this report created; driver/debug in C:/tmp, outside repo).

---

## 6. Reviewer Mutations

- New files created in repo: **0** during the review (only `verification/BCMP-015R_CERTIFICATION_REVIEW.md` written post-review).
- Verification drivers: `C:/tmp/iar_bcmp015r.py`, `C:/tmp/iar_debug_b1.py`, `C:/tmp/iar_debug_b4.py` — outside the repository (reviewer mutations = 0 in the tree).
- No commits made.

---

## 7. Final verdict

**✓ BCMP-015 CERTIFIED — READY FOR STAGE-7**

All 30 certification checks pass with independent re-execution. No blocking
findings. The frozen ADR-041 (RT-1…RT-9) is faithfully implemented: additive
tenant-bound Teacher modernization, soft-terminal deactivation coordinating the
existing Identity suspension machinery, same-record reactivation through the
existing symmetric domain method, business-boolean authoritative reporting,
DELETE retired (405 + permission pruned), single additive Alembic head with a
verified PG roundtrip, and an unchanged API surface module-count except the
ratified −1 method. Quality gates green (pytest 2528/0, ruff clean, mypy 627
files, OpenAPI 89/117). Governance integrity intact: zero commits, registers/
ADRs/Constitution untouched, dev DB untouched, BCMP-013 NOT AUTHORIZED.

Proceed to Stage-7 (separate act, after certification): `feat(bcmp-015)` then
`docs(bcmp-015)`, chain `docs(bcmp-015)^ == feat(bcmp-015)`, `feat(bcmp-015)^ ==
a7672b6`, certification hash recorded in registers.
