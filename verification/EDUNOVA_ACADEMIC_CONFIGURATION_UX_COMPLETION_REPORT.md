# EDUNOVA ACADEMIC CONFIGURATION UX COMPLETION — SUBJECT & PROGRAM MANAGEMENT REPORT

**Act:** Implementation authorized — FRONTEND UX ONLY (Subject + Program management)
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · scale 10.79.0
**Status:** COMPLETE — Subject Management UX + Program Management UX implemented · Backend UNCHANGED · Subject↔Program relationship NOT added

---

## 1. Scope
Close the two UX_ONLY gaps identified by the post-Phase-1 audit: (a) Subject had full backend CRUD but no admin UI; (b) Program had full backend CRUD (`PUT /programs/{id}`, `programs.update`) but a list-only UI. Curriculum/Level/Scope Phase-1 UX preserved. **No backend, DB, migration, permission, or relationship changes.**

## 2. Subject Management — IMPLEMENTED (frontend UX)
- **SubjectsList** (`/subjects`, nav "Subjects" · `subjects.view`): table (code[+icon]/name/display_order/status badge), **+ Add Subject** (`subjects.create`), **Edit** link (`subjects.update`), **Activate/Deactivate** toggle (`PUT /subjects/{id}` with `is_active`, `window.confirm` convention). **NO delete action and NO delete button** — ADR-036 R-1 (deactivation replaces delete; there is no DELETE endpoint). Backend deactivation-guard errors (409 when referenced by live enrollments/groups) are surfaced as-is.
- **SubjectForm** (`/subjects/new`, `/subjects/:subjectId/edit`): consumes the certified `SubjectCreate`/`SubjectUpdate` contracts (extra=forbid). Create sends code/name + optional description/display_order/color/icon — **NO `is_active` on create** (backend creates active), never `tenant_id`. Edit sends fields + the `is_active` lifecycle edge. Validation follows existing conventions (code/name required; display_order 0–9999).
- Terminology surfaced in the UI: "Academic subjects taught at the school" — Subject = what is taught. No hard-coded subject examples.

## 3. Program Management — IMPLEMENTED (frontend UX)
- **ProgramsList** (`/programs`, nav "Programs" · `programs.view`): table (code/name/display_order/status), **+ Add Program** (`programs.create`), **Curricula →** drill-down (Phase-1 preserved, `curriculum.view`), **Edit** (`programs.update`), **Activate/Deactivate** toggle (`PUT` `is_active` — the existing boolean lifecycle, no new lifecycle), **Delete** (`programs.delete`) using the existing backend guard: a 409 (referenced by curricula/enrollments/groups) is displayed as a clear user-facing error and the program remains listed — **no cascade, no detach, no bypass**.
- **ProgramForm** (`/programs/new`, `/programs/:programId/edit`): consumes the certified `ProgramCreate`/`ProgramUpdate` contracts (code/name/description/display_order/is_active — boolean only, no status enum), never `tenant_id`.
- Terminology surfaced in the UI: "Teaching programs / methods — each program holds its own curricula" — Program = teaching program/method. No hard-coded program examples.

## 4. Curriculum / Level / Scope — PRESERVED (Phase 1)
Program → Curricula → Levels → Scopes drill-down and all create/edit/delete forms verified intact (regression tests green — see §7). No backend contract changed.

## 5. Subject ↔ Program — INTENTIONALLY NOT ADDED
No `subject_id` on Program, no `program_id` on Subject, no join table, no pairing API/permission/validation, no Subject→Program auto-filtering in Enrollment/Group forms. The contextual model (enrollments/groups carry subject_id + program_id + level_id independently) is unchanged. The nav presents Subjects and Programs as **separate sibling configuration resources** (Subjects is NOT a child of Programs and vice versa). Whether a pairing rule is ever desired remains **GOVERNANCE_REQUIRED** — outside this act.

## 6. Permissions / RBAC / Tenant Isolation
No new permissions, no role changes — only existing codes used (`subjects.view/create/update`, `programs.view/create/update/delete`, `curriculum.view`). Actions hidden per the existing permission model. Tenant isolation untouched (backend authoritative; no frontend-only tenant filtering added).

## 7. Tests
- NEW `AcademicConfigUX.test.tsx` (8 tests): Subject list + **delete action absent** assertion · Subject create payload (no `is_active`/no `tenant_id`) · Subject edit + deactivate lifecycle edge · Program list actions per permissions · actions hidden without permissions · Program create payload (no `tenant_id`) · Program edit + `is_active` toggle · **409 delete-guard message surfaced and program preserved**.
- EXTENDED `AppShell.test.tsx` (2 tests): Subjects/Programs nav items gated by `subjects.view`/`programs.view`; hidden without them.
- Regression: full suite — **115 passed / 16 files** (prior 105/15 + 10 new/extended); existing Curriculum/Level/Scope (`AcademicConfig.test.tsx`), GroupForm, EnrollmentForm and all other suites pass unchanged. No test deleted, none weakened.
- Backend: **ZERO backend files changed** (baseline 2,633 passed remains valid; backend suite not re-run — no backend modification by this act).

## 8. Build / Typecheck / Lint
`tsc -b --noEmit` PASS · `vite build` PASS (334.10 kB / gzip 82.36 kB) · vitest PASS. No dependency upgrades, no package version changes. Minor CSS addition (`.linklike`/`.sep` — styles the row actions already used by the Phase-1 config lists) — frontend-only.

## 9. Files Changed (frontend only)
- NEW: `src/screens/SubjectsList.tsx`, `src/screens/SubjectForm.tsx`, `src/screens/ProgramForm.tsx`, `src/screens/AcademicConfigUX.test.tsx`
- MODIFIED: `src/screens/ProgramsList.tsx` (list actions + create/edit/delete), `src/App.tsx` (routes), `src/components/AppShell.tsx` (nav), `src/api/client.ts` (Subject/Program types), `src/styles.css` (`.linklike`/`.sep`), `src/components/AppShell.test.tsx`
- State/verification docs: this report + append-only PROJECT_STATUS/HANDOFF/CHANGELOG.
- **Backend/database/migrations/permissions: NONE.**

## 10. Explicit Non-Implementation
Subject↔Program relationship (any form) · join tables · Book Product/Package/Sales/History · Assessment Configuration/Types/Skills/Plans · Certificates/Attestations · Document/Report Generator · Payment Receipt Engine · Attendance Paper Workflow · Finance expansion · Teacher/Employee Payroll · Support-School Grade model · CEFR · MAS-specific logic · new RBAC permissions/roles · migrations · backend domain changes. **All outside this act.**

## 11. Final Status

# EDUNOVA ACADEMIC CONFIGURATION UX = COMPLETE

**Subject Management: IMPLEMENTED — FRONTEND UX**
**Program Management: IMPLEMENTED — FRONTEND UX**
**Curriculum: PRESERVED — PHASE 1**
**Level: PRESERVED — PHASE 1**
**Scope: PRESERVED — PHASE 1**
**Subject ↔ Program: NOT IMPLEMENTED — GOVERNANCE_REQUIRED IF FUTURE PAIRING IS DESIRED**
**Backend: UNCHANGED · Database: UNCHANGED · Migrations: NONE · Permissions: UNCHANGED · Tenant Isolation: PRESERVED**
**ADR-044: UNCHANGED · Q1–Q3: IMPLEMENTED · Q4–Q17: RATIFIED/DECIDED — IMPLEMENTATION NOT AUTHORIZED IN THIS ACT**

**STOP.** Book/Product configuration, Assessment Configuration, Certificates and the Document/Report Engine are NOT started. Wait for a separate explicit authorization Act.
