# EDUNOVA ERP — OPERATIONAL CRUD PHASE 1 · SPRINT 2 — GROUPS FRONTEND CRUD

**Act:** Frontend-only Groups CRUD against the existing certified backend API (no backend/domain/schema/migration/permission changes)
**Date:** 2026-08-15
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · ADR-043 ARB-RATIFIED · Pilot SIGNED OFF · L-2 REMEDIATED (untouched) · Sprint 1 Students CRUD COMPLETE · Teaching v2/TEACH-002/ADR-042 frozen

---

## 1. Exact Files Changed

| File | Change |
|---|---|
| `frontend/src/screens/GroupForm.tsx` | NEW — create + edit form reusing the Sprint 1 architecture (certified `GroupCreate`/`GroupUpdate`, extra=forbid; status name-tokens PLANNING/OPEN/ACTIVE/PAUSED/COMPLETED/ARCHIVED — live-probed; min≤max validation; subject/program/level selectors loaded from the existing reference APIs when the view permissions are held; no `tenant_id` sent; permission-gated `groups.create`/`groups.update`; validation/error/success states) |
| `frontend/src/screens/GroupsList.tsx` | “+ Add Group” button (gated `groups.create`), per-row Edit links (gated `groups.update`) |
| `frontend/src/screens/GroupDetail.tsx` | “Edit” button (gated `groups.update`) |
| `frontend/src/App.tsx` | Routes `/groups/new` + `/groups/:groupId/edit` |
| `frontend/src/api/client.ts` | `Group` DTO extended (school_id, timestamps) + `GroupStatusValue` + `GroupPayload` type |
| `frontend/vite.config.ts` | Dev proxy + `/subjects`, `/programs`, `/levels` (reference lists for the create form; HTML-navigation bypass consistent) |
| `frontend/src/screens/GroupForm.test.tsx` | NEW — 7 focused tests |
| `frontend/scripts/groups-crud-verify.mjs` | NEW — browser gate A–K (env credentials only) |
| `verification/PILOT_BROWSER_EVALUATION/` | crud2-result.json + screenshots 50–57 |

**No backend application/domain/database/schema/migration/permission-definition/BCMP file changed.**

## 2. Exact Tests Added/Changed

- `GroupForm.test.tsx` (NEW, 7): create-mode certified payload (status name-token, capacities, refs; no tenant_id) + navigation; client-side validation (required code/name, integer capacities, min≤max, refs required — no API call); create gating; edit-mode prefill + GroupUpdate payload; edit gating; list affordances shown/hidden.
- Existing tests: all unchanged and green.

## 3–6. Test / Regression / Typecheck / Build Results

- **Frontend: 35 passed (6 files), 0 failed** (28 + 7 new)
- **Backend: 2,549 passed / 0 failed** (unchanged baseline — zero backend code touched)
- **Typecheck: clean** · **Build: clean**

## 7. Browser Gate A–K Result (Playwright/Chrome, live PG backend; School Admin + Teacher)

| Step | Result |
|---|---|
| A. Open /groups | PASS |
| B. G-A1 visible | PASS |
| C. Create demo group via UI (`G-CRUD2-6106`, branch Downtown, 2–28, refs selected) | PASS |
| D. New group appears in list | PASS |
| E. Open group detail | PASS |
| F. Edit fields (name, branch, status→OPEN) | PASS |
| G. Save | PASS (PUT 200) |
| H. Reload browser (in-memory JWT → re-login by ADR-043 design) | PASS |
| I. Persisted value from PostgreSQL verified | PASS (“Crud Group Two Edited”, branch Uptown) |
| J. Permission gating | PASS — Teacher: no Groups nav item; direct `/groups` → 403 rejected |
| K. Page errors | PASS — 0 page errors; console = known favicon 404 + 2× 403 (step J rejection evidence) |

Evidence: `verification/PILOT_BROWSER_EVALUATION/crud2-result.json` + screenshots 50–57.

## 8. Git Diff Summary

Frontend-only: 4 screen/route/client files modified + 1 vite config + 2 new frontend files + 1 new script + evidence. The 8 pre-existing tracked backend modifications are from earlier authorized acts — **this sprint changed zero backend files.**

## 9–12. Confirmations

- **Database/migration:** no schema change, no migration (dev DB at head `c2a3b4c5d6e7`; throwaway PG dropped)
- **Permission definitions:** none created/changed — only the existing `groups.view/create/update` + reference view codes used for UX gating; backend remains authoritative
- **Domain/BCMP:** no domain semantics change; no new BCMP
- **Release/tag/version:** v2.0.0 unchanged (`f0793947`); no release, no tag
- Also unchanged: JWT, tenant isolation, authorization semantics, Teaching v2/TEACH-002/ADR-042, L-2; no secrets committed (env-only creds, grep-clean)

## Delete-UI Decision (per the act's instruction to report ambiguity)

`DELETE /groups/{id}` exists in the backend (204; `groups.delete`; **PLANNING-only** via `mark_deleted()` + reference guard → 409). However, the pilot frontend has **no destructive-delete pattern** (Sprint 1 students deliberately none; platform convention = deactivation-replaces-delete, ADR-037/036 R-1) and the act permits delete UI only where the existing frontend architecture **and** backend contract explicitly establish it is appropriate and safe. The frontend architecture does not — so **no delete UI was added this sprint**; status/deactivation remains the lifecycle path. If the Board wants a guarded delete affordance (PLANNING-only + confirm), that is a separate decision.

**STOP.** Sprint 2 complete. No automatic progression to Enrollment/Lessons/Attendance or other features.
