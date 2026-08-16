# EDUNOVA ERP — OPERATIONAL CRUD PHASE 1 · SPRINT 1 — STUDENTS FRONTEND CRUD

**Act:** Frontend-only Students CRUD against the existing certified backend API (no backend/domain/schema/migration/permission changes)
**Date:** 2026-08-15
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · ADR-043 ARB-RATIFIED · Pilot SIGNED OFF · L-2 REMEDIATED (untouched) · Teaching v2/TEACH-002/ADR-042 frozen

---

## 1. Exact Files Changed

| File | Change |
|---|---|
| `frontend/src/screens/StudentForm.tsx` | NEW — create + edit form (one component, two routes) using the certified `StudentCreate`/`StudentUpdate` contract (extra=forbid); never sends `status`/`tenant_id`; edit omits `enrollment_date` (not in StudentUpdate); permission-gated (`students.create`/`students.update`); client-side required validation; backend error surfacing; success navigation |
| `frontend/src/screens/StudentsList.tsx` | “+ Add Student” button (gated `students.create`), per-row Edit links (gated `students.update`), permission-aware empty-state hint |
| `frontend/src/screens/StudentDetail.tsx` | “Edit” button (gated `students.update`) |
| `frontend/src/App.tsx` | Routes `/students/new` + `/students/:studentId/edit` |
| `frontend/src/api/client.ts` | `Student` DTO extended (school_id, guardian fields, enrollment_date, timestamps) + `StudentPayload` type |
| `frontend/src/screens/StudentForm.test.tsx` | NEW — 7 focused tests |
| `frontend/scripts/students-crud-verify.mjs` | NEW — browser verification gate A–I (env credentials only) |
| `verification/PILOT_BROWSER_EVALUATION/` | crud1-result.json + screenshots 40–46 |

**No backend application/domain/database/schema/migration/permission-definition/BCMP file changed.**

## 2. Exact Tests Added/Changed

- `StudentForm.test.tsx` (NEW, 7 tests): create-mode certified payload submission + navigation; client-side required validation (no API call); create gating; edit-mode prefill + StudentUpdate payload (asserts no `status`/`tenant_id`/`enrollment_date`); edit gating; list Add-button/Edit-link show; list hide without permissions.
- Existing tests: all unchanged and green.

## 3–5. Test / Typecheck / Build Results

- **Frontend: 28 passed (5 files), 0 failed** (21 prior + 7 new)
- **Typecheck: clean** (`tsc -b --noEmit`)
- **Build: clean** (`vite build`)

## 6. Backend Regression Result

**2,549 passed / 0 failed** — unchanged baseline, zero regression (no backend code changed).

## 7. Browser Verification Result (Playwright/Chrome, live PG backend — gate A–I)

| Step | Result |
|---|---|
| A. Open /students | PASS (list rendered) |
| B. Create demo student (`STU-CRUD-988488`, Crud Demo, FEMALE) | PASS |
| C. Verify appears in list | PASS |
| D. Open detail | PASS (“Crud Demo”) |
| E. Edit first name (prefilled “Crud”) | PASS |
| F. Save | PASS (PUT 200) |
| G. Refresh browser | PASS — full reload lands on `/login` (in-memory JWT by ADR-043 design) → re-login |
| H. Verify persisted value | PASS — “CrudEdited Demo” survives server-side |
| I. No console/page errors | PASS — 0 page errors; only the known favicon 404 console entry |

Evidence: `verification/PILOT_BROWSER_EVALUATION/crud1-result.json` + screenshots 40–46.

## 8. Git Diff Summary

Frontend-only: 4 screen/route/client files modified + 2 new frontend files + 1 new script + evidence. The 8 pre-existing tracked backend modifications are from earlier authorized acts — **this act changed zero backend files**.

## 9. Explicit Confirmations

- **No domain change** ✓ (zero `domains/` files touched)
- **No schema change** ✓ (zero `app/models/`, `app/schemas/` files touched)
- **No migration** ✓ (dev DB at head `c2a3b4c5d6e7`; throwaway PG dropped)
- **No permission-definition change** ✓ (no new PermissionCode; only the existing `students.create`/`students.update`/`students.view` used)
- **No BCMP** ✓
- **No JWT/authentication change** ✓
- **No tenant-isolation change** ✓ (server remains authoritative; the form never sends `tenant_id` — asserted in tests)
- **No L-2 / Teaching v2 / TEACH-002 / ADR-042 change** ✓
- **v2.0.0 unchanged** ✓ (`f0793947`); no release, no tag
- **No secrets committed** ✓ (grep-clean; browser creds env-only)

## Sprint Notes (for the record)

- Student deletion UI intentionally absent — deactivation/status lifecycle is the architecture (ADR-037 R-1); a deactivate control is future scope, not part of this sprint.
- `enrollment_date` is create-only by the certified contract (`StudentUpdate` excludes it, extra=forbid) — the edit form hides the field rather than silently dropping edits.
- Search remains best-effort client-side (backend list supports limit/offset only) — unchanged pilot pattern.

**STOP.** Sprint 1 complete. Next sprint proceeds only as separately authorized.
