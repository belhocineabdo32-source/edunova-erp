# BCMP-010R — Independent Certification Review: Students Domain Modernization

**Review mode:** READ ONLY — no implementation, no fixes, no commits, no dev-DB mutation
**Reviewer:** Independent certification review (BCMP-010R) — evidence = git + live code + PostgreSQL + OpenAPI + Alembic + runtime + certified reports only
**Subject:** `verification/BCMP-010_IMPLEMENTATION_REPORT.md` (BCMP-010 per ADR-037, frozen 2026-08-05)
**Repository:** `~/OneDrive/Desktop/EduNova/edunova-erp` — branch `chore/tech-003-repository-hygiene`, HEAD `d80d560`
**Date:** 2026-08-06
**Review scope:** every implementation claim re-executed live; **every quality gate independently re-run**; migration roundtrip re-executed on a **fresh throwaway PG**; smoke re-run through **real app classes** on the throwaway PG; dev PG verified untouched (0 rows).

---

## 1. Executive Summary

Every claim of the BCMP-010 implementation report was independently verified
live in this review. ADR-037 (frozen) is implemented **exactly**: legacy
Students runtime retired (service deleted, router/schemas replaced in place,
frozen `StudentRepository` + `app/models/student.py` retained read-only with
**zero certified-code diffs**), additive-only migration `e4f8a1b2c9d6`
(single head; `tenant_id` backfill = school_id, `version`, tenant index,
`uq_students_school_id_student_code`), ACTIVE↔INACTIVE-only aggregate on the
PG-verbatim 16-column catalog, certified repo standards (tenant-scoped,
commit-free, version-guarded ConflictError, deactivate-guard 409 over all 3
certified FK children, zero-translation mapper), 4-event catalog, 4-endpoint
API with **no DELETE (405 live-confirmed)**, 3-code permission family
(`students.delete` absent from seed and from OpenAPI).

**All gates independently re-run in this review:** pytest **2,187/0**
(2,097 + 90 exact: 15 domain + 19 application + 18 infra + 23 API + 4
read-repository contract + 11 framework walk); ruff app/scripts clean;
mypy app/ **578 files**; compileall OK; configure_mappers OK (post full-app
import); **OpenAPI 85 paths / 116 methods** (students = `/students` GET+POST,
`/students/{student_id}` GET+PUT — zero DELETE verbs); alembic **single head
`e4f8a1b2c9d6`**, dev `current` == head; **PG roundtrip re-executed** on
throwaway `edunova_010r` (upgrade→downgrade→re-upgrade, legacy row intact,
backfill `tenant_id='sch-legacy'`, version 1, unique/index recreated);
**live PG smoke re-run** on the throwaway via `scripts/smoke_students_pg.py`
through real app classes — **SMOKE PASS** (create/duplicate-409/update/get/
list/deactivate/reactivate/3× guard 409 with row staying ACTIVE/
terminal-enrollment-allowed/stale-version ConflictError/tenant isolation);
runtime smoke green (openapi 200 / docs 200 / unauthenticated `/students`
401 / **DELETE 405**); dev PG `students` = 0 rows before and after review
(throwaway dropped, temp ini removed).

**Findings: 0. INFO: 4 (documented, all consistent with program precedent).**

---

## 2. Evidence inventory (all live, all re-executed in this review)

| # | Evidence | Verified |
|---|---|---|
| E-1 | Git HEAD `d80d560` (docs(bcmp-009)); zero commits from BCMP-010; working tree = implementation + governance artifacts only | ✅ `git log` |
| E-2 | `git diff` on frozen certified files — `backend/app/repositories/student_repository.py`, `backend/app/models/student.py`, admission/assessment api + handlers: **empty** | ✅ zero diffs |
| E-3 | `D backend/app/services/student_service.py`; zero `student_service` importers in app/scripts | ✅ grep |
| E-4 | Migration `e4f8a1b2c9d6` (down `d7a1b2c3e4f5`): upgrade = add_column tenant_id/version + backfill UPDATE + create_index + batch create_unique_constraint **only**; no create_table/FK/rename/drop in upgrade | ✅ source audit |
| E-5 | `alembic heads` = single `e4f8a1b2c9d6`; history chain linear (…`d7a1b2c3e4f5` → `e4f8a1b2c9d6`) | ✅ |
| E-6 | Dev PG `\d students`: 18 cols = 16 legacy + `version` (default 1) + `tenant_id` (default ''); `ix_students_tenant_id`; `uq_students_school_id_student_code`; FK→schools; referenced by enrollments/admission_requests/assessment_results | ✅ |
| E-7 | Dev PG enums verbatim: gender MALE/FEMALE; studentstatus ACTIVE/SUSPENDED/GRADUATED/TRANSFERRED | ✅ |
| E-8 | Dev PG `students` = **0 rows** (before and after review); child tables 0 student rows | ✅ |
| E-9 | Throwaway roundtrip `edunova_010r` (created → exercised → **dropped**): upgrade head → 18 cols; downgrade → 16 cols, row intact (`stu-legacy`), unique+index+tenant/version gone; re-upgrade → backfill `tenant_id='sch-legacy'`/version 1, unique+index recreated | ✅ re-executed |
| E-10 | `scripts/smoke_students_pg.py` on throwaway (DATABASE_URL override): **SMOKE PASS** — full lifecycle + guard matrix through real classes | ✅ re-executed |
| E-11 | OpenAPI live: 85 paths / 116 methods; students verbs = {get,post} + {get,put}; **no delete** | ✅ re-executed |
| E-12 | Runtime smoke: openapi 200 / docs 200 / `/students` unauthenticated 401 / `DELETE /students/{id}` **405** | ✅ re-executed |
| E-13 | Seed `scripts/seed_identity_roles.py`: super_admin + School Admin = view/create/update; Teacher = view/update; **zero `students.delete`** | ✅ grep |
| E-14 | Full suite **2,187/0** (294 warnings — same profile); ruff app/scripts clean; mypy app/ 578 files; compileall exit 0; configure_mappers OK | ✅ independently re-run |
| E-15 | Framework walk +11 (311→322 in `test_framework_independence`); contract row +4 (85→89) | ✅ counted |
| E-16 | ADR-037 frozen (untracked since approval; zero post-approval modifications — governance record + implementation turn) | ✅ |
| E-17 | Reports present: BCMP-010_DISCOVERY_REPORT.md, BCMP-010_IMPLEMENTATION_REPORT.md, ADR-037 | ✅ |

---

## 3. Runtime wiring (mission item 1) — verified end-to-end

- `app/main.py` mounts the students router **in place** (legacy import path
  unchanged — zero wiring diffs beyond the router module content).
- Live app boots; `/openapi.json` 200 with students paths registered;
  `/docs` 200.
- `DELETE /students/{student_id}` → **405 at routing level** (unauthenticated
  — the router literally has no DELETE route; 405 wins before auth, proving
  absence, not authorization shadowing).
- `GET /students` unauthenticated → 401 (auth enforced).
- No import cycle / no stale references: `student_service` grep clean;
  `app/services/` no longer contains the students service.

---

## 4. ADR-037 compliance (mission item 2) — decision-by-decision

| ADR-037 decision | Implementation | Verdict |
|---|---|---|
| R-1 delete rejected → guarded deactivation | no DELETE route (405 live); no `students.delete` permission; `deactivate(target)` → soft-terminal (SUSPENDED/GRADUATED/TRANSFERRED), guarded 409 | ✅ |
| R-2 dual uniqueness | app probe 409 + DB `uq_students_school_id_student_code` (migration, live on dev + throwaway) | ✅ |
| R-3 3-child deactivate-guard | `count_references`: non-terminal enrollments (BCMP-002 terminal set) + ANY admission_request + ANY assessment_results, tenant-filtered; verified live in smoke (row stays ACTIVE after 409) | ✅ |
| R-4 frozen reader retained | `app/repositories/student_repository.py` + `app/models/student.py` untouched (E-2 zero diff); admission/assessment validators unchanged | ✅ |
| R-5 additive migration | tenant_id (backfill=school_id) + version + ix + unique; no drops/renames/data rewrite; single head; sqlite-chain-compatible (batch mode) | ✅ |
| R-6 3 permission codes | `students.view/create/update`; seed scrubbed (E-13) | ✅ |
| R-7 reference-only contracts | aggregate carries no consumer navigation; no cross-BC writes | ✅ |
| R-8 enums PG-verbatim | aggregate member names = PG labels (ACTIVE/SUSPENDED/GRADUATED/TRANSFERRED; MALE/FEMALE); DTO casing = display mapping at schema boundary | ✅ |
| R-9 guardian/address legacy parity | stored columns verbatim, no guardian machinery | ✅ |
| R-10 out-of-scope | classes/academic_years/teachers untouched (zero diffs) | ✅ |
| §4 no invented status machine | lifecycle = ACTIVE ↔ INACTIVE only; transitions ACTIVE→soft-terminal (guarded), soft-terminal→ACTIVE (unrestrained), inactive→inactive = 400 | ✅ |
| §5 create→ACTIVE | `default=StudentStatus.ACTIVE`; create carries no status field | ✅ |
| §7 events | 4 v1 events, tenant_id mandatory, post-commit-only, catalog-only | ✅ |

---

## 5. Migration (mission item 3) — verified on live dev PG + throwaway PG

- **Single head**: `e4f8a1b2c9d6`; chain …`b5f9d3e7c1a2`→`c9d4e5f6a7b8`→
  `d7a1b2c3e4f5`→`e4f8a1b2c9d6`. Dev `alembic current` = `e4f8a1b2c9d6 (head)`.
- **Additive-only source audit**: upgrade contains exactly 2 `add_column`
  (tenant_id STRING(36) NOT NULL server_default '', version INTEGER NOT NULL
  server_default '1'), backfill `UPDATE … SET tenant_id = school_id WHERE
  tenant_id = ''`, `create_index(ix_students_tenant_id)`,
  `batch_alter_table → create_unique_constraint(uq_students_school_id_student_code)`.
  **Zero** create_table / create_foreign_key / rename / drop in upgrade.
- **Roundtrip re-executed (fresh throwaway `edunova_010r`)**:
  1. upgrade head → 18 cols; seeded school + legacy 16-col student row
  2. downgrade `d7a1b2c3e4f5` → **16 cols**; `tenant_id`/`version`/unique/
     index gone; **legacy row intact** (data-preserving additive reversal)
  3. re-upgrade head → backfill re-applied: `tenant_id='sch-legacy'`
     (== school_id), `version=1`; `ix_students_tenant_id` +
     `uq_students_school_id_student_code` recreated; row intact
  4. DB **dropped**.
- **Dev PG**: at head; `students` 0 rows; unique + index live; FK
  relationships to all 3 certified children intact.

---

## 6. Repository standards (mission item 4)

`SqlAlchemyStudentRepository` independently re-verified by reading the code
against the certified standard set (BCMP-002…009):
- **tenant-scoped**: `_scoped()` predicate on every query path; unscoped
  writes → ValueError
- **commit-free**: no `session.commit()` — UoW owns transactions
- **version-guarded**: UPDATE `WHERE version = base_version`; rowcount 0 →
  `ConflictError` → 409 (smoke-verified stale-version ConflictError)
- **deactivate-guard**: `count_references(tenant_id, student_id)` raw
  read-only COUNTs — non-terminal enrollments via
  `EnrollmentStatus.terminal_statuses()` exclusion + any admission_request +
  any assessment_results, all tenant-filtered (cross-tenant rows never
  count — smoke-verified isolation)
- **single-writer**: no other code path writes `students` (frozen reader is
  read-only; grep clean)
- **zero-translation mapper**: `tenant_id` and legacy `school_id` both
  written from the aggregate tenant; enums write PG member-name verbatim

---

## 7. Live PostgreSQL smoke (mission item 5) — re-executed, full transcript green

`scripts/smoke_students_pg.py` re-run on throwaway `edunova_010r` via real
app classes (command handlers + repos + UoW + event sink) with
`DATABASE_URL` override → **SMOKE PASS**:

1. CREATE student → ACTIVE, school_id == tenant_id
2. duplicate `student_code` → **409 CONFLICT**
3. update fields → 200; get/list → correct DTO
4. deactivate → SUSPENDED; reactivate → ACTIVE
5. **guard matrix** — SUSPENDED attempted with (a) non-terminal enrollment,
   (b) admission request, (c) assessment roster row → **409 × 3, row stays
   ACTIVE**; terminal enrollment (PROMOTED/TRANSFERRED/WITHDRAWN/FAILED/
   CANCELLED/COMPLETED) → deactivate **allowed**
6. stale-version UPDATE → **ConflictError**
7. cross-tenant get → **NOT_FOUND** (404 isolation)
8. cleanup

Dev DB pollution: **none** (0 rows before/after).

---

## 8. Authorization (mission item 6)

- 4 endpoints gated `students.view` (GET×2), `students.create` (POST),
  `students.update` (PUT) — no other codes.
- Seed (E-13): `students.delete` **absent** from the entire file; families
  exactly view/create/update (super_admin, School Admin) and view/update
  (Teacher).
- Ownership probes: cross-tenant GET/PUT → 403 (ID-008A pattern), missing →
  404 (API tests in the suite).
- Unauthenticated → 401; unratified HTTP verb → 405.

---

## 9. OpenAPI (mission item 7) — verified live with reconciliation

- Live: **85 paths / 116 methods**; students = `/students` {get, post} +
  `/students/{student_id}` {get, put}; **no delete verb anywhere**.
- ADR-037 §14 estimated 85→87 paths / 117→121 methods. Empirical: the
  legacy 5-method students surface (2 trailing-slash paths) was **replaced
  in place** by the ratified 4-method surface (2 paths) — paths unchanged,
  methods −1. Consistent with the ADR-036 INFO-2 precedent; ADR-037 text
  frozen untouched; correction note appended to ADR_INDEX (already done).

---

## 10. Quality gates (mission item 8) — independently re-run

| Gate | Implementation claim | Review re-run | Verdict |
|---|---|---|---|
| pytest | 2,187/0 (2,097 + 90 exact) | **2,187 passed / 0 failed** (294 warnings); decomposition recounted: 15 domain + 19 application + 18 infra + 23 API + 4 contract row + 11 framework walk = 90 | ✅ |
| ruff | app/scripts clean | **All checks passed** | ✅ |
| mypy | app/ 578 files | **0 errors in 578 files** | ✅ |
| compileall | OK | exit 0 (app/scripts/tests) | ✅ |
| configure_mappers | OK | **OK** (post full-app import) | ✅ |
| OpenAPI | 85 paths / 116 methods | identical | ✅ |
| Alembic | single head `e4f8a1b2c9d6` | heads + current verified | ✅ |
| Live PG | students 0 rows; additive cols live | verified | ✅ |
| Roundtrip | upgrade→backfill→downgrade→re-upgrade | **re-executed, PASS** | ✅ |
| Live smoke | SMOKE PASS | **re-executed, SMOKE PASS** | ✅ |
| Runtime | 200/200/401/405 | identical | ✅ |

---

## 11. INFO items (no findings)

- **INFO-1 — dev-DB permission seed lag (accepted pattern, BCMP-PC-001):**
  the live dev DB still carries the old 4-code students family until the
  idempotent seed re-run at deployment (super_admin/School Admin rows
  still hold `students.delete` today). Seed script is authoritative;
  supersedes at deployment. Same disposition as BCMP-009 INFO-1.
- **INFO-2 — OpenAPI estimate reconciliation:** ADR-037 §14 estimated
  87/121; live = 85/116 (in-place replacement, −1 method). ADR frozen;
  ADR_INDEX note appended; full arithmetic in implementation report §10.
- **INFO-3 — post-migration rows carry `tenant_id=''` until backfill
  re-run:** the backfill covers rows present **at migration time**; rows
  inserted between upgrade and deployment re-run would carry the empty
  default. Not reachable in practice (0 rows; single-writer app writes
  tenant_id explicitly). No action required.
- **INFO-4 — sqlite chain test compatibility:** the unique constraint uses
  alembic batch mode (copy-and-move on sqlite) — required by the shared
  `test_identity_migration` chain test; native ALTER on PG. Verified by the
  full suite (chain upgrade to head passes).

---

## 12. Findings

**0 findings.** All implementation claims verified live; no corrective
action required. (Remaining-findings registry F-1/F-2/F-3 from the
implementation report are out-of-scope/pre-existing — consistent with
precedent.)

---

## 13. Verdict

# ✅ **PASS** (0 findings; 4 INFO, all documented)

BCMP-010 — Students Domain Modernization is **CERTIFIED** per ADR-037:
implemented exactly (no redesign, no ADR modifications), every gate
independently re-verified, migration roundtrip + live smoke re-executed on
throwaway PG, dev DB untouched, zero commits (HEAD `d80d560`).
Ready for stage-7 two-commit certification.
