# EDUNOVA ERP — L-2 SUPER_ADMIN PERMISSION ENUMERATION — BOUNDED IMPLEMENTATION + TESTS

**Authorization:** BOARD DECISION = OPTION A / PASS — `verification/BOARD_DECISION_L2_SUPER_ADMIN_PERMISSION_ENUMERATION.md` (15/15 matrix; constraints C1–C5)
**Date:** 2026-08-15
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · ADR-043 ARB-RATIFIED · Frontend Pilot SIGNED OFF · Teaching v2/TEACH-002/ADR-042 frozen

---

## 1. Exact Files Changed

| File | Change |
|---|---|
| `backend/scripts/seed_identity_roles.py` | **C1/C2**: added exactly 4 codes to the super_admin canonical `permissions` list (+ comment citing the Board decision); typed `BASELINE_ROLES: list[dict[str, Any]]` (typing-only) |
| `backend/tests/api/identity/test_seed_super_admin_enumeration.py` | NEW — 7 targeted tests (canonical enumeration, code validity, pre-existence, reconciliation, idempotency, role-attribute preservation, other roles unchanged) |
| `backend/tests/infrastructure/identity/test_seed_identity_roles.py` | Canonical-matrix constants updated to the Board-authorized set (92→96 total; super_admin 28→32; test names/docstring) — **test strength fully preserved, no assertions weakened or deleted** |
| `frontend/scripts/l2-verify.mjs` | NEW — browser verification script (env credentials only) |

**No frontend source change. No domain/model change. No migration. No schema change.**

## 2. Exact Four Permission Codes Added to super_admin

`groups.view` · `teaching.view` · `attendance.view` · `enrollments.view` — exactly these four (C2).

## 3. Proof the Four Codes Already Existed

- **API call sites** (pre-existing `require_permission`): `groups.py:211` (`groups.view`), `lessons.py:181/229` (`teaching.view`), `attendance.py:187` (`attendance.view`), `enrollments.py:216` (`enrollments.view`).
- **School Admin canonical spec already carried all four** (asserted by test `test_l2_codes_pre_exist_outside_super_admin`).
- **Valid `PermissionCode` values** — constructing the VO succeeds for each (test `test_l2_codes_are_valid_permission_code_values`). No new permission definition was created.

## 4. Seed/Reconciliation Command Used

`python scripts/seed_identity_roles.py` — the existing convergent reconciliation (`_reconcile_permissions`; add-missing/prune-obsolete per role; data rows on the existing `identity_role_permissions` table). No manual DB edits.

## 5. Idempotency Result — PASS

- Unit level: `test_reconciliation_is_idempotent` (run twice → identical set, no duplicates).
- Live PG level: seed run 1 provisioned all roles; **run 2 produced zero changes** (no Pruned/Added/Created output); row counts converged to **super_admin=32, School Admin=56, Teacher=8 (96 canonical)**.

## 6. Targeted Test Result — **7 passed** (`tests/api/identity/test_seed_super_admin_enumeration.py`) + existing convergence suite **8 passed** with updated authorized constants (15 seed tests total, 0 failed)

## 7. Full Backend Test Result — **2,549 passed / 0 failed** (2,542 baseline + 7 new; no weakened/deleted tests; no unrelated failures)

## 8. /users/me Result — PASS

Live backend (throwaway PG `edunova_l2_eval`, migrated to head, seeded via the modified canonical seed), authenticated as the existing super_admin:
- `roles: ['super_admin']` ✓
- `permissions` (32 total) contain: `groups.view` ✓ · `teaching.view` ✓ · `attendance.view` ✓ · `enrollments.view` ✓
- Existing pilot permissions intact: `students.view` ✓ · `teaching.record_attendance` ✓

## 9. Browser Navigation Result — PASS (Playwright/Chrome; evidence `verification/PILOT_BROWSER_EVALUATION/l2-result.json` + screenshots 30–34)

- **Navigation now exposes all five pilot items: Dashboard · Students · Groups · Lessons · Attendance (`allFive: true`)** — L-2's objective verified in the browser.
- J1 students list renders (STU-DEMO1) ✓ · J2 groups list renders (G-A1) ✓ · J3 lesson list + view render (SCHEDULED) ✓ · J4 sessions table renders (R1) ✓ — routes functional.
- **Permission-consistent gating (documented, expected):** J3 Start/Complete actions remain hidden for super_admin (`teaching.update` is NOT in the authorized C2 set) and J4's record form remains hidden (`attendance.record` is NOT in C2). These actions were verified end-to-end in the H-4 browser run as School Admin. The frontend continues to render only backend-reported permissions — no workaround performed (would violate C2/C3).
- 0 page errors; only the known favicon 404 console entry.

## 10. Tenant/Security Verification

- Tenant isolation unchanged (enumeration is tenant-independent; scoped repos + server-side resolution untouched).
- Server remains the authorization authority; the frontend remains non-authoritative and never supplies `tenant_id` as an authority (grep: display-only uses).
- No secrets committed (grep-clean; browser creds env-only).
- No JWT change; no permission-definition change; only the super_admin canonical enumeration changed.

## 11. Git Diff / Scope Audit — PASS

Application changes = exactly the seed list spec (+1 annotation) and the two seed test files. Zero frontend source changes, zero domain/model/schema changes, zero migrations.

## 12–16. Confirmations

- **No frontend/domain/database-schema code changed** ✓ (git status: 0 frontend/src, 0 domains/models/schemas/alembic)
- **No migration occurred** ✓ (alembic head unchanged `c2a3b4c5d6e7`; throwaway DB dropped)
- **No release/tag/version changed** ✓ (3 tags; v2.0.0 = `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff`)
- **v2.0.0 unchanged** ✓
- **Teaching v2 / TEACH-002 / ADR-042 frozen** ✓ (no files touched)

## Final State

| Item | State |
|---|---|
| L-2 | **REMEDIATED** |
| super_admin canonical enumeration | **CORRECT (32 codes)** |
| groups.view / teaching.view / attendance.view / enrollments.view | **PRESENT / PRESENT / PRESENT / PRESENT** |
| Frontend / Domain / Schema | **UNCHANGED / UNCHANGED / UNCHANGED** |
| Migrations | **NONE** |
| Tenant isolation / JWT / Authorization semantics | **UNCHANGED** (BR-AUTHZ-07 bypass intact) |
| ADR-043 | **ARB-RATIFIED** |
| Frontend Pilot | **SIGNED OFF** |
| Release / Tag / v2.0.0 | **UNCHANGED** |
| Teaching v2 | **FROZEN** |

**STOP.** L-2 remediation complete. No further feature or capability work proceeds without separate authorization.

*Observation for the record (not a defect): super_admin's J3/J4 UI actions remain gated by `teaching.update`/`attendance.record`, which the Board's C2 set deliberately excluded. If the Board later wishes super_admin to see those UI actions, that is a separate authorization.*
