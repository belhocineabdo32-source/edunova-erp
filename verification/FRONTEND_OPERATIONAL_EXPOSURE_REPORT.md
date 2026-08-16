# EDUNOVA ERP — FRONTEND OPERATIONAL CAPABILITY EXPOSURE — COMPLETION REPORT

**Act:** Frontend-only exposure of existing backend operational capabilities (Students → Enrollments → Groups → Lessons/Teaching → Attendance dependency chain)
**Date:** 2026-08-15
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene` · ADR-043 ARB-RATIFIED · Pilot SIGNED OFF · L-2 REMEDIATED · super_admin full enumeration COMPLETE

---

## A. Baseline
HEAD `f0793947` (= v2.0.0 tag) · scale 10.79.0 · working tree contains earlier authorized acts' changes + this act's frontend changes (audited in §P/Q).

## B. Backend Capability Inventory (source-derived; frontend exposure status)

| Area | Endpoints (method · permission) | Exposure before → after |
|---|---|---|
| Students | GET list / GET {id} / POST / PUT (students.view/create/update) | FULL → FULL (Sprint 1) |
| Groups | GET list / GET {id} / POST / PUT / POST {id}/status / DELETE (groups.view/create/update/delete) | partial → CREATE/EDIT/VIEW exposed; **DELETE + status-transition endpoint intentionally NOT exposed** (destructive/lifecycle — see §T) |
| Enrollments | POST / GET list / GET {id} / activate, pause, resume, promote, withdraw, fail, complete, cancel, assign-group, transfer-group (enrollments.create/view/update) | **none → CREATE (enroll student into group) + ACTIVATE exposed**; other lifecycle actions remain unexposed (§T) |
| Lessons | GET list (status/group_id/teacher_id filters) / GET {id} / POST / start / complete / cancel / postpone / reschedule / PUT teacher / POST note (teaching.view/create/update) | read-only list → **CREATE (schedule) + START/COMPLETE exposed**; cancel/postpone/reschedule/teacher/note remain unexposed (§T) |
| Attendance | GET /sessions / POST /sessions / POST /attendance / GET /enrollments/{id}/attendance (attendance.view/create/record; enrollments.view) | view+record → **CREATE SESSION exposed** |
| Reference data | GET /subjects, /programs, /levels, /teachers (subjects/programs/levels/teachers.view) | none → **selectors in Enrollment/Lesson/Group forms** |
| Academic structure | academic years, classes (academic_years.*, classes.*) | not exposed (§T — no frontend consumer needed by the chain) |
| Admission / Assessment / Finance / Teachers CRUD | endpoints exist (admission.*, assessment.*, finance.*, teachers.*) | not exposed (§T — outside this act's dependency chain; act forbids unrequested modules) |

## C. Capabilities Exposed
1. **Student → Enrollment → Group**: student detail now shows enrollments with status; "+ Enroll" creates an enrollment against existing subject/program/level/group references (certified `EnrollmentCreate`, extra=forbid; level_code/level_name derived from the selected level record); "Activate" row action (enrollments.update) moves PENDING → ACTIVE so attendance can be recorded.
2. **Lessons**: "+ Schedule Lesson" creates a lesson (certified `LessonCreate`; group + lesson_number + program_code/level_code + teacher_id/teacher_name from server-loaded references); list/detail/start/complete remain.
3. **Attendance**: "+ New Session" creates a learning session (certified `LearningSessionCreate`); the existing record flow now works end-to-end (ACTIVE enrollment required — H-3 rule).

## D. Exact Frontend Files Changed
`src/api/client.ts` (Enrollment/Lesson/Session/Reference DTOs + payload types) · `src/screens/EnrollmentForm.tsx` (NEW) · `src/screens/LessonForm.tsx` (NEW) · `src/screens/SessionForm.tsx` (NEW) · `src/screens/StudentDetail.tsx` (Enroll button + Activate row action) · `src/screens/LessonsList.tsx` (+ Schedule Lesson) · `src/screens/Attendance.tsx` (+ New Session) · `src/screens/GroupForm.tsx` (status omitted on edit when unchanged — domain rejects no-op transitions) · `src/App.tsx` (3 routes) · `vite.config.ts` (+ /teachers proxy) · `src/screens/EnrollmentForm.test.tsx` (NEW, 5) · `src/screens/LessonForm.test.tsx` (NEW, 3) · `src/screens/SessionForm.test.tsx` (NEW, 3) · `src/screens/GroupForm.test.tsx` (+1 status-omission test) · `scripts/operational-ui-verify.mjs` (NEW gate A–P)

## E. Exact Routes Added
`/students/:studentId/enroll` · `/lessons/new` · `/attendance/sessions/new`

## F. Exact API Client Methods Added
DTOs + payload types only (no new methods — the existing `get/post/put` client used): `EnrollmentPayload`, `ReferenceItem`, `TeacherRef`, `LessonPayload`, `SessionPayload`; Enrollment DTO extended (subject/program/level ids, level_name, version).

## G. Exact Permissions Used (existing codes only — none created)
students.view/create/update · groups.view/create/update · enrollments.view/create/update · teaching.view/create/update · attendance.view/create/record · subjects.view · programs.view · levels.view · teachers.view. UX gating only; backend authoritative.

## H. Student → Enrollment → Group Verification
Browser (Playwright/Chrome, live PG): student detail → "+ Enroll" → subject/program/level/group selected from server data → create (PENDING) → **enrollment visible after full browser reload + re-login** → Activate (ACTIVE). PASS.

## I. Lessons Verification
Browser: "+ Schedule Lesson" (group/program/level/teacher from server data) → lesson detail → Start (IN_PROGRESS) → Complete form visible. PASS. Unit: create payload contract + validation + gating.

## J. Attendance Verification
Browser: "+ New Session" → appears in sessions table → record `present` for the ACTIVE enrollment → "Attendance recorded" → **persisted row verified after full reload + re-login**. PASS. Unit: session payload contract + validation + gating.

## K. Tests
- **Frontend: 47 passed (9 files), 0 failed** (35 prior + 12 new: 5 enrollment/detail, 3 lesson, 3 session, 1 group status-omission). No tests weakened/deleted.
- **Backend: 2,556 passed / 0 failed** (unchanged baseline — zero backend changes).
- Coverage per act §15: enrollment (8 behaviors incl. unauthorized access), lessons (list/detail/create/gating/transitions), attendance (sessions/selection/record/persistence/gating).

## L. Typecheck — PASS (`tsc -b --noEmit` clean)
## M. Build — PASS (`vite build` clean)
## N. Browser Verification (gate A–P) — ALL PASS
A login · B dashboard · C students · D student detail · E create/edit student · F groups · G create/edit group · H enroll student into group · I enrollment persisted after reload · J lessons · K create+start lesson · L create session · M record attendance · N persisted after reload · O teacher gating (Add/Enroll/Activate hidden; Edit visible = permission-consistent — Teacher canonically holds students.update) · P 0 page errors (console: known favicon 404 + 2× expected 403). Evidence: `PILOT_BROWSER_EVALUATION/opsui-result.json` + screenshots 70–78.

## O. Security/Tenant Audit
Tenant isolation entirely server-side (frontend never sends tenant_id; verified by grep + tests) · backend remains authoritative (teacher direct-API 403s verified in prior acts; UI gating only) · no secrets committed (env-only credentials; grep-clean) · JWT unchanged.

## P. Backend Diff — **0** (zero backend files changed this act)
## Q. Database/Migration Audit — **0 migrations, 0 schema changes** (dev DB head `c2a3b4c5d6e7`; throwaway PG `edunova_opsui_eval` used and dropped; dev DB roles intact 56/56/8)
## R. Governance Audit
No BCMP · no capability · no domain/API/authorization/JWT/tenant change · no ADR-042/043/Teaching v2/TEACH-002 change · no release/tag/version change · v2.0.0 unchanged (`f0793947`).

## S. Remaining Backend Capabilities NOT Yet Exposed (documented, intentionally out of scope)
Enrollment lifecycle beyond activate (pause/resume/promote/withdraw/fail/complete/cancel/assign-group/transfer-group) · Lesson actions beyond start/complete (cancel/postpone/reschedule/replace-teacher/add-note) · Group status-transition endpoint + guarded DELETE · Academic years/classes CRUD · Admission · Assessment · Finance · Teachers CRUD · Reports/Scheduling/Workflow (prohibited domains).

## T. Blockers — **none**
No missing backend operation/DTO/PermissionCode was encountered. One contract nuance resolved frontend-side without backend change: group status on edit is sent only when changed (the domain rejects no-op transitions — surfaced as a 422 during verification; the certified `GroupUpdate` treats status as a lifecycle edge). One dev-tooling correction: `/teachers` uses its canonical trailing-slash route.

---

# FINAL STATUS: FRONTEND OPERATIONAL CAPABILITY EXPOSURE = COMPLETE (dependency chain operational)

**STOP.** No automatic progression to Finance, Assessment, Teachers, Admission, Reports, or other modules.
