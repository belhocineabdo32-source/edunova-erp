# EDUNOVA ERP — GOVERNED IMPLEMENTATION ACT — SUPER_ADMIN FULL EXISTING PERMISSION ENUMERATION

**Act:** Enumeration-only correction of the `super_admin` canonical permission list (no authorization/domain/schema/frontend change)
**Date:** 2026-08-15
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` · branch `chore/tech-003-repository-hygiene` · v2.0.0 unchanged · project scale 10.79.0

---

## A. Baseline
- HEAD `f0793947` (= tag v2.0.0) · branch `chore/tech-003-repository-hygiene`
- Working tree: pre-existing mods from earlier authorized acts + this act's files (audited in §K)
- Project scale: 10.79.0 (no bump)

## B. Canonical Permission Evidence (repository-derived, AST-parsed)

| Evidence | Value |
|---|---|
| super_admin count BEFORE | 32 |
| super_admin count AFTER | **56** |
| School Admin count | 56 (unchanged) |
| Teacher count | 8 (unchanged) |
| Distinct union across all roles | **56** (before AND after — no new code) |
| super_admin ⊆ School Admin (before) | True |
| Teacher ⊆ School Admin | True |
| Set comparison | **super_admin == School Admin == OPERATIONAL_CANONICAL_CODES (56)** |

Repository evidence confirmed the act's hypothesis: the School Admin canonical list (56) IS the complete existing operational permission matrix; super_admin was a strict subset (32). The complete set was derived from the seed's own `School Admin` spec — no names assumed.

## C. Files Changed

| File | Reason |
|---|---|
| `backend/scripts/seed_identity_roles.py` | Extracted the School Admin 56-code list into `OPERATIONAL_CANONICAL_CODES: list[str]` (comments preserved); super_admin spec now references the same constant (structural set-equality); School Admin spec references the same constant (content identical) |
| `backend/tests/infrastructure/identity/test_seed_identity_roles.py` | Canonical-matrix constants updated: 96→120 total; super_admin 32→56 (test names/docstring included) — assertions strengthened, none weakened/deleted |
| `backend/tests/api/identity/test_seed_super_admin_enumeration.py` | L-2's 32-count test updated to set-equality; 7 new act-required tests (§14 Tests 1–7) |
| `frontend/scripts/fullenum-verify.mjs` | NEW — browser verification script (env credentials only) |
| `verification/PILOT_BROWSER_EVALUATION/` | fullenum-result.json + screenshots 60–63 |
| State docs (PROJECT_STATUS/HANDOFF/CHANGELOG) | Append-only sync (repository convention) |

**No frontend source, domain model, API contract, database schema, or authorization file changed.**

## D. Permission Changes — every code added to super_admin (24 existing codes)

`academic_years.view/create/update` · `programs.view/create/update/delete` · `classes.view/create/update` · `levels.view/create/update/delete` · `groups.create/update/delete` · `enrollments.create/update/delete` · `attendance.create/record` · `teaching.create/update`

- **No new PermissionCode** (all 24 pre-exist in the School Admin canonical list; distinct union across roles unchanged at 56)
- **No renamed / no deleted PermissionCode**

## E. Seed Verification

| Run | Result |
|---|---|
| RUN 1 (dev PostgreSQL) | Added exactly the 24 missing super_admin rows; School Admin/Teacher rows untouched |
| RUN 2 (dev PostgreSQL) | **Zero changes** — idempotency proven |
| Post-seed dev DB | super_admin=56 · School Admin=56 · Teacher=8 · **0 duplicate rows** |
| School Admin before == after / Teacher before == after | **Verified** (56→56, 8→8) |

## F. Tests

- Focused identity/permission tests: **22 passed** (15 prior incl. L-2 suite + 7 new act-required tests: completeness, no-unknown, no-duplicates, set-equality, idempotency, roles-preserved, no-new-definitions)
- **Full backend suite: 2,556 passed / 0 failed** (2,549 + 7 new; no weakened/deleted tests, no unrelated regressions)
- Frontend tests: **35 passed (6 files)** — unchanged (no frontend source changes)
- typecheck (frontend) clean · ruff clean · mypy clean on changed files

## G. Live `/users/me` (dev PostgreSQL backend, existing super_admin)

- `roles: ['super_admin']` · **permission count: 56**
- All previously-missing example codes present: groups.view/create/update/delete, enrollments.view/create/update/delete, attendance.view/create/record, teaching.view/create/update
- `students.view` ✓ · `teaching.record_attendance` ✓

## H. Browser Verification (fresh post-seed login; UNCHANGED frontend; throwaway PG with the new canonical seed)

- Nav: all 5 items · **Groups + Add Group visible** · **Groups Edit visible** · **Lessons Start lesson visible** · **Attendance record form visible**
- Console: known favicon 404 only · **0 page errors**
- Evidence: `PILOT_BROWSER_EVALUATION/fullenum-result.json` + screenshots 60–63
- Frontend visibility is UX-only; backend authorization remains authoritative (unchanged checks/bypass).

## I. Security

- JWT unchanged · tenant isolation unchanged (no tenant authority in frontend; role enumeration is tenant-independent) · backend authorization unchanged (BR-AUTHZ-07 bypass untouched; decorators/guards untouched) · no secrets committed (env-only credentials; grep-clean)

## J. Governance Confirmations

No new BCMP · no new capability · no domain change · no API change · no schema change · no migration (dev DB head `c2a3b4c5d6e7`) · no frontend source change · no release · no tag · **v2.0.0 unchanged (`f0793947`)** · **Teaching v2 / TEACH-002 / ADR-042 / ADR-043 unchanged** · no Delete UI added (enumeration only; the `groups.delete` etc. assignments do NOT authorize destructive UI)

## K. Git Diff Audit

This act's application changes: `seed_identity_roles.py` (structural refactor: shared canonical constant; +103/−123), `test_seed_identity_roles.py` (constants 96→120), `test_seed_super_admin_enumeration.py` (updated + 7 tests). All other working-tree entries are pre-existing artifacts of earlier authorized acts (verified by inspection). Zero changes under `backend/app/domains|models|schemas|alembic`, zero `frontend/src` changes.

## Final Gate — ALL PASS

1. ✅ super_admin canonical enumeration == repository-defined full operational set (56)
2. ✅ No new PermissionCode
3. ✅ Seed idempotent (run 2 zero changes)
4. ✅ Focused tests pass (22)
5. ✅ Full backend suite passes (2,556 / 0)
6. ✅ `/users/me` reports the complete set
7. ✅ Existing roles unchanged (School Admin 56→56, Teacher 8→8)
8. ✅ Tenant isolation unchanged
9. ✅ Authorization semantics unchanged
10. ✅ No migration/schema/domain/API/frontend change
11. ✅ No release/tag/version change

# FINAL STATUS: SUPER_ADMIN — FULL EXISTING PERMISSION ENUMERATION = COMPLETE

**STOP.** No automatic progression to Enrollment, Lessons, Attendance, Reports, Scheduling, Workflow, Finance expansion, Assessment wiring, or any other feature.
