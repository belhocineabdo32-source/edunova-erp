# TECH-004R — Independent Certification Review
## Teachers Legacy Runtime Retirement

- **Reviewer:** ICB (independent — did NOT participate in implementation)
- **Date:** 2026-08-08
- **Reviewed object:** working tree at HEAD `3333aa5` + uncommitted TECH-004 implementation
- **Mode:** READ ONLY — no code/test/schema/migration/API/ADR/register modification; no commits
- **Mandated deliverables:** this report only (Stage-7 registers explicitly NOT touched)

---

## READ-ONLY GUARANTEE

| Item | Before | After |
|---|---|---|
| HEAD | `3333aa5` (docs(tech-003): record stage-7 commit hash) | `3333aa5` — **unchanged** |
| git status | M CHANGELOG/HANDOFF/PROJECT_STATUS (pre-existing roadmap-reset rows); M teachers.py, models/user.py, scripts/create_admin.py; D×3 (teacher_service/teacher_repository/user_factory); ?? t004_pg_smoke.py, test_teacher_anchor.py, 2 verification reports; ?? graphify-out | **byte-identical file set** — no implementation change occurred during review |

---

## SECTION 1 — LEGACY RUNTIME RETIREMENT (importer gate)

| Evidence | Command | Result | Verdict |
|---|---|---|---|
| E-01 | `grep -rn "teacher_service" app scripts tests` | **0 code hits** — only binary `.ruff_cache` artifacts (generated) and docstring text | PASS |
| E-02 | `grep -rn "teacher_repository" app scripts tests` | **0 code hits** (same classification) | PASS |
| E-03 | `grep -rn "UserFactory" app scripts tests` | **0 hits anywhere** | PASS |
| E-04 | `ls` on the three target paths | all three files absent (confirmed deleted, `D` staged) | PASS |

Production importers of the retired runtime: **0**.

## SECTION 2 — ROUTER

| Evidence | Evidence | Result | Verdict |
|---|---|---|---|
| E-05 | import block of `app/api/v1/teachers.py` (lines 20–60) | imports only identity handlers/repos, ORM models (`Teacher`, `User` + sentinel), schemas; **no** teacher_service/teacher_repository import | PASS |
| E-06 | diff vs HEAD | +225/−28 — pure in-place re-pointing (routes, decorators, perms identical: `teachers.create/view/update/delete` match HEAD line-for-line) | PASS |
| E-07 | all 5 routes | `tenant_id: str = Depends(get_current_tenant)`; create passes claim tenant into identity `AssignRoleCommand` and anchor create; TeacherCreate schema has **no tenant field** — no client-supplied tenant authority | PASS |

## SECTION 3 — IDENTITY PROVISIONING (independent live execution)

Throwaway PG `edunova_t004r` rebuilt via alembic head + baseline seed; **37/37 independent checks passed**:

| Evidence | Observed | Verdict |
|---|---|---|
| E-08 | `POST /teachers/` → 200; `identity_users` count by email = **1**; `users` (legacy) = **1**; `teachers` = **1** | PASS |
| E-09 | anchor row `school_id` == claim tenant; teacher id ≠ anchor id; anchor `password_hash` = `!legacy-auth-disabled`; exactly 1 identity membership on claim tenant | PASS |
| E-10 | teacher logged in against **Identity** after creation (credentials owned by Identity; anchor plays no auth role) | PASS |
| E-11 | **no second Identity principal** in any path (see Section 4 counts) | PASS |

## SECTION 4 — DUPLICATE PROTECTION

| Evidence | Evidence | Result | Verdict |
|---|---|---|---|
| E-12 | POST with existing employee code (new email) | 409 `DUPLICATE_EMPLOYEE_CODE` | PASS |
| E-13 | POST same email, same tenant | 409 `DUPLICATE_EMAIL` (Identity gate) | PASS |
| E-14 | POST same email from tenant B | 409 — Identity's **global** email uniqueness is the ratified contract (ADR-027); no new semantics invented | PASS |
| E-15 | identity_users counts after all dup attempts | still 1 for the original; 0 for attempted dupes — **zero extra principals** | PASS |

## SECTION 5 — CRUD CONTRACT

All measured live: list 200/total=1 (tenant-scoped); get 200 + exact 13-field DTO (`id|user_id|employee_code|first_name|last_name|email|phone|specialization|qualification|hire_date|salary|is_active|created_at`); PUT 200 + reflected (salary `90000.00`, `first_name` `Renamed`); invalid payload 422; nonexistent id 404. **Contract preserved bit-for-bit (E-16…E-21).**

## SECTION 6 — R-02 DELETE SEMANTICS (mandatory item, independently executed)

| Evidence | Evidence | Observed | Verdict |
|---|---|---|---|
| E-22 | DELETE own teacher | 200 `{"message": "Teacher deleted successfully"}` | PASS |
| E-23 | teacher business row | **removed** (count 0) | PASS |
| E-24 | legacy `users` anchor row | **removed** (count 0) | PASS |
| E-25 | identity principal + membership | **survives** (count 1 / 1); can still authenticate | PASS |
| E-26 | unrelated tenant's teacher | untouched (count 1) | PASS |

Behaviors matches ID-008 decomposition (business deletes business rows; Identity owns identity lifecycle) — documented as the ratified TECH-004 contract. **Documented observation: an ACTIVE identity principal legitimately outlives its deleted teacher business row** → non-blocking INFO (future deactivation semantics would need an ADR).

## SECTION 7 — AUTHORIZATION

| Evidence | Observed | Verdict |
|---|---|---|
| E-27 | unauthenticated `GET /teachers/` → **401** | PASS |
| E-28 | observer (no teachers.* permissions) GET/PUT → **403** | PASS |
| E-29 | authorized `teachers.*` admin → full CRUD flow permitted | PASS |

## SECTION 8 — TENANT ISOLATION (two live tenants A/B; users.school_id scope + identity membership tenant)

| Evidence | Attempt | Result | Verdict |
|---|---|---|---|
| E-30 | B GET A's teacher | **403 FORBIDDEN** | PASS |
| E-31 | B PUT A's teacher | 403 | PASS |
| E-32 | B DELETE A's teacher | 403 | PASS |
| E-33 | B list → shows 0 of A | 200 total=1 (only B's own) | PASS |
| E-34 | B creates; row lands on claim tenant (`users.school_id=B`; teacher FK = that anchor) | PASS |
| E-35 | A GET B's teacher | 403 | PASS |

Teacher creation uses `ICurrentUser.tenant_id`, never request data (E-07).

## SECTION 9 — LEGACY ANCHOR

`teachers.user_id → users.id` (UNIQUE FK, verified in models + live rows); `users.school_id → schools.id`; tenant resolution = `users.school_id` scope for business reads and identity `role_assignments.tenant_id` membership. **Neither users/schools ORM nor tables were removed or proposed for removal** (outside TECH-004 charter).

## SECTION 10 — DATABASE

| Evidence | Result | Verdict |
|---|---|---|
| E-37 | `alembic heads` | exactly **1**: `a98ef970128f` | PASS |
| E-38 | `alembic current` (dev `edunova`) | == head | PASS |
| E-39 | git diff vs HEAD — alembic tree / migrations | **0 files changed; no TECH-004 migration exists** | PASS |
| E-40 | dev PG state | teachers 0 rows, users 1 (identical to pre-implementation); teachers columns = 9 (unchanged) | PASS |

Throwaway `edunova_t004r` used for destructive smoke and **dropped** afterwards (verified).

## SECTION 11 — OPENAPI (measured live)

| Item | Measured | Expected | Verdict |
|---|---|---|---|
| Paths | **85** | 85 | PASS |
| Methods | **114** | 114 | PASS |
| Teacher routes | `/teachers/` GET+POST; `/teachers/{teacher_id}` GET+PUT+DELETE; unrelated certified `/lessons/{lesson_id}/teacher` PUT | unchanged | PASS |

No unexpected additions/removals; no manufactured correction needed.

## SECTION 12 — QUALITY GATES (independently re-run)

| Gate | Actual | Verdict |
|---|---|---|
| pytest (full) | **2,408 passed / 0 failed** | PASS |
| ruff app + scripts + new tests | clean | PASS |
| ruff tests/ | **21 pre-existing errors** (all in files untouched by TECH-004 — none in test_teacher_anchor.py; baseline recorded at TECH-003 INFO-1 was 12 → count diff pre-existing, INFO-01) | PASS (INFO) |
| mypy app | 609 files, 0 errors (611 − 2 retired) | PASS |
| compileall | rc 0 | PASS |
| configure_mappers | OK | PASS |
| runtime smoke | 401/403/405/200 all as expected | PASS |
| PostgreSQL smoke | my independent 37/37 (Section 3–8) — PASS | PASS |

## SECTION 13 — REGRESSION

- Certified verticals re-run (identity + TECH-003 authorization suites + students + academic-years + classes + attendance + enrollments + subjects + F3 authorization + teacher anchor): **359 passed**; full suite 2,408 green ⇒ zero certified-BC regression.
- Frozen certified readers: `git diff --name-only HEAD` over repositories/ shows only the **retired** `teacher_repository.py` (deletion); every certified repo (student/class/group/level/program/subject/attendance/enrollment… reads) **unchanged** → PASS.

## SECTION 14 — FILE INTEGRITY

Retired (exactly the three): `teacher_service.py`, `teacher_repository.py`, `tests/factories/user_factory.py`. Retained: `teachers.py` (re-pointed), `models/teacher.py`, `models/user.py` (+sentinel constant), `models/school.py`, `app/schemas/teacher.py`, identity provisioning providers, all frozen repositories. Deviation: none.

## SECTION 15 — ARCHITECTURE COMPLIANCE

No BC redesign; no ownership drift (identity provisioning stays in Identity — verified in live rows/credential tables); no cross-BC coupling added; no Identity redesign (no identity table changes: git diff shows zero identity files); no migration; no schema redesign; no API redesign (85/114, DTO exact); no client-controlled tenant; **zero production importers of the legacy runtime**.

## SECTION 16 — FINDINGS

| ID | Class | Finding | Blocking? |
|---|---|---|---|
| F-01 | **NO FAIL** — all 57 checks passed; no finding reaches FAIL | — | — |
| INFO-01 | INFO | ruff `tests/` reports 21 pre-existing violations (all in files not touched by TECH-004; recorded TECH-003 INFO-1 said 12 — count drifted since; none introduced by this sprint). | No |
| INFO-02 | INFO | Residual dead legacy services (`app/services/{base,attendance,group,level,program}_service.py`) remain at 0 importers; outside TECH-004 teacher-only charter. | No |
| INFO-03 | INFO | R-02 behavior: identity principal intentionally outlives deleted teacher row (documented limitation; a future deactivation on business-delete would require an ADR). | No |

## FINAL DECISION

**Total checks: 57 — Passed: 57 — Failed: 0 — Informational: 3 (all non-blocking)**

Production legacy importers: **0** · R-02: **contract preserved & measured** · Identity provisioning: **exactly 1 principal** (no dup) · Tenant isolation: **isolation maintained (403 measured both ways)** · OpenAPI: **85/114 unchanged** · Pytest: **2,408/0** · Ruff app/scripts: **clean** · Mypy: **609 files clean** · PostgreSQL: **independent smoke 37/37, scratch DB dropped** · Working tree: **unchanged by review; registers untouched** · Migration: **none, single head, current==head**

> The independent board re-executed the implementation claims on a throwaway live Postgres, re-measured every gate, and found zero defects. The legacy Teacher runtime is retired with zero production importers, the Teacher contract is preserved bit-for-bit, tenant isolation and Identity ownership hold under measurement, and the load-bearing legacy anchor is intact.

---

# ✓ TECH-004 CERTIFIED

Ready for Stage-7.