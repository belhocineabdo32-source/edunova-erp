# EDUNOVA ERP — ATTENDANCE ACTOR & RBAC — RECEPTION-RECORDED ATTENDANCE — COMPLETION REPORT

**Act:** Bounded RBAC + governance + frontend UX remediation (approved Business Decision: attendance recorded by Reception/Admission staff; Teacher view-only)
**Date:** 2026-08-15
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene` · scale 10.79.0 · backend 2,556 · frontend 94 (pre-act)

---

## A. Baseline
HEAD `f0793947` (= v2.0.0 tag) · dev DB head `c2a3b4c5d6e7` · all prior acts green

## B. Source-of-Truth Documents Inspected
`edunova-blueprint/adr/ADR-003-attendance.md` · `ADR-021-attendance-resolution.md` · `docs/attendance/ATTENDANCE_DOMAIN_SPEC.md` · `governance/ATTENDANCE_BOUNDARY_REVIEW.md` · `ATTENDANCE_CERTIFICATION.md` · `backend/app/api/v1/attendance.py` · `backend/app/domains/identity/authorization/` · `backend/scripts/seed_identity_roles.py` · identity/RBAC tests · frontend Attendance screens/gating · project governance/status docs.

## C. Historical Contradiction Found
ADR-003 ("Attendance is recorded by Reception") vs ADR-021 (two-tier: **Teacher records primarily**, Admission handles exceptions — superseding ADR-003). Domain spec BR-ATT-02 and the Boundary Review follow ADR-021. Documented in `verification/ATTENDANCE_ACTOR_GOVERNANCE_DECISION.md`; historical texts preserved verbatim.

## D. Approved Current Business Decision
Reception/Admission staff record attendance (RBAC-granted); **Teacher = view only** (attendance.view); School Admin + Super Admin retain existing capabilities. Supersedes ADR-021's recording-actor tier; reinstates ADR-003's intent with correct terminology.

## E. Exact Permissions Changed
**Teacher canonical role (data-only seed reconciliation):**
- REMOVED: `attendance.record`, `teaching.record_attendance`
- RETAINED: `attendance.view`, `teaching.view`, `teaching.update`, `students.view`, `students.update`, `teachers.view` → **Teacher = 6 codes**
- School Admin (56) / super_admin (56): **unchanged**
- **No PermissionCode created/renamed/deleted** (both codes remain in the catalog — used by School Admin/super_admin and API call sites).

## F. Exact Roles/Users Affected
- **Teacher role** (canonical): de-scoped as above.
- **Reception/Admission staff:** no canonical role existed → **no new role added to the seed** (act stop condition). Achieved via the **existing Identity/RBAC mechanism**: a custom `Receptionist` role created at runtime through the certified `POST /api/v1/roles` API (super admin only) + tenant-scoped role assignment — demonstrating the required user-level customization (Receptionist A/B granted; Teacher A/B denied by default).
- School Admin, Super Admin: unchanged.

## G. Backend Authorization Evidence
`POST /attendance` requires `require_permission("attendance.record")` (unchanged). Live: **Teacher direct record → HTTP 403**; Teacher session VIEW → 200; Reception → 201; Super Admin → 201. Unit tests assert the same (7 new tests).

## H. Frontend UX Evidence
Permission-driven gating (`attendance.record` → record form) needed **no code change**: browser-verified with fresh logins — Teacher: Attendance read-only (sessions visible; Record/New-Session hidden); Reception: record workflow visible; Super Admin: retained. Frontend gating is UX only; backend remains authoritative.

## I. Targeted Tests
New `tests/api/business/test_attendance_actor_rbac.py` — **7 passed**: (1) Teacher canonical role lacks record codes; (2) Teacher direct record → 403; (3) Reception custom role records → 201; (4) School Admin records → 201; (5) Super Admin records → 201; (6) tenant isolation: cross-tenant GET probe → 403 + record → 404 (no existence leak); (7) existing behavior unchanged (duplicate → 409). Existing tests updated (constants 120→118, Teacher 8→6; teacher-anchor fixture) — **none weakened/deleted**. New frontend tests (3): Reception-record visible; Teacher view-only (record form absent); no attendance.view → no access.

## J. Full Backend Results — **2,563 passed / 0 failed** (2,556 + 7 new)
## K. Frontend Results — **97 passed (14 files), 0 failed** (94 + 3 new)
## L. Typecheck / Build — PASS (tsc clean; vite build clean) · ruff + mypy clean on changed files

## M. Live API Evidence
Seed run 1 → convergence; **seed run 2 → zero changes** (idempotent; rows: super_admin 56 / School Admin 56 / Teacher 6). `/users/me`: Teacher = 6 (attendance.view ✓, attendance.record ✗, teaching.record_attendance ✗); Receptionist = 3 (view/create/record ✓); super_admin = 56 (all retained). Record attempts live: Teacher 403 · Reception 201 (present) · Super Admin 201 (late on a fresh session; duplicate on the same session → 409 as certified).

## N. Browser Evidence
Fresh login sessions (no stale JWT): Teacher Attendance read-only (screenshot att-01); Reception record workflow (att-02); Super Admin retained (att-03); 0 page errors. Reception nav = Dashboard + Attendance only (permission-driven for a 3-code role).

## O. Tenant-Isolation Verification
Unit (cross-tenant GET probe 403 + record 404) + live (tenant-scoped role assignments; server-side resolution) — unchanged.

## P. JWT Verification — unchanged (fresh logins after role changes; no stale in-memory snapshot mistaken for DB config — verified by re-login flows)
## Q. Seed Convergence/Idempotency — run 2 = zero changes (verified live)
## R. Git Diff Audit
Changed files this act: `backend/scripts/seed_identity_roles.py` (Teacher canonical de-scope + description) · `backend/tests/infrastructure/identity/test_seed_identity_roles.py` (constants + docstring) · `backend/tests/api/business/test_teacher_anchor.py` (fixture family) · `backend/tests/api/business/test_attendance_actor_rbac.py` (NEW) · `frontend/src/screens/Attendance.test.tsx` (3 new tests; no source change) · governance/verification artifacts + append-only state docs. All other tracked mods = pre-existing earlier-act set.

## S. Governance Changes
`verification/ATTENDANCE_ACTOR_GOVERNANCE_DECISION.md` (NEW — records the contradiction, the supersession of ADR-021's recording-actor tier, and the current operational rule; **historical ADR/domain-spec texts preserved verbatim**).

## T. Explicit Confirmations
- **No new PermissionCode** ✓ (both removed codes remain in the catalog)
- **No new BCMP / capability** ✓
- **No domain change** ✓ (permission-based domain untouched; no role logic entered the domain)
- **No schema/migration** ✓ (data-only seed reconciliation; dev DB head unchanged)
- **No JWT change** ✓
- **No tenant change** ✓
- **No Teaching v2 / TEACH-002 change** ✓ (teaching.record_attendance removed only from the Teacher ROLE enumeration; the code and all Teaching endpoints/contracts unchanged)
- **No unrelated feature work** ✓

# FINAL STATUS: ATTENDANCE ACTOR & RBAC = RECEPTION-RECORDED ATTENDANCE — COMPLETE

**STOP.** No automatic continuation to Student Operations, Finance, Reports, Analytics, Notifications, or any other feature.
