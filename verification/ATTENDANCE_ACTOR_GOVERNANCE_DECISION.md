# EDUNOVA ERP — GOVERNANCE DECISION — ATTENDANCE ACTOR (RECEPTION-RECORDED)

**Date:** 2026-08-15 · **Status:** CURRENT OPERATIONAL RULE (recorded decision — historical ADR text preserved verbatim)
**Scope:** Attendance actor authorization only. No domain/state-machine/API/JWT/tenant change.

---

## 1. Historical Contradiction (documented — preserved)

| Artifact | Actor decision |
|---|---|
| `edunova-blueprint/adr/ADR-003-attendance.md` | "Attendance is recorded by Reception." (contains a terminology error: "Reception" should be "Admission" per ADR-007) |
| `edunova-blueprint/adr/ADR-021-attendance-resolution.md` | **Superseded ADR-003's wording**: two-tier model — **Teacher marks attendance (primary)**; Admission handles exceptions (matches WORKFLOW_ENGINE_SPEC.md) |
| `edunova-blueprint/docs/attendance/ATTENDANCE_DOMAIN_SPEC.md` (BR-ATT-02) | "Teacher records attendance first. Admission may only modify exceptions." |
| `edunova-blueprint/governance/ATTENDANCE_BOUNDARY_REVIEW.md` | Primary actor: Teacher (marks) + Admin (publishes); "Resolved per ADR-021: Teacher marks attendance" |

**Contradiction:** ADR-003 (Reception records) vs ADR-021 (Teacher records primarily). ADR-021 was the operative rule until now.

## 2. Approved Current Business Decision (this record — the current operational rule)

**Attendance is recorded operationally by RECEPTION / ADMISSION staff.**

- **Teacher:** MUST NOT record attendance by default. Teacher retains `attendance.view` only.
- **School Admin:** retains attendance capabilities per the existing canonical permissions (attendance.view/create/record).
- **Super Admin:** retains the full existing permission enumeration.
- **Reception/Admission staff:** `attendance.view` + `attendance.create` + `attendance.record` — achieved through the **existing Identity/RBAC mechanism** (a custom role created via the certified `POST /api/v1/roles` API + role assignments). No new canonical role was added to the seed.
- **Supersedes/clarifies:** ADR-021's "Teacher records primarily" tier is superseded for the recording actor; ADR-003's Reception-records intent is reinstated with the correct terminology ("Admission"/"Reception staff") and implemented via RBAC permissions.
- **Preserved:** the Attendance domain remains **permission-based** (the domain never references business roles); no teacher/reception-specific logic entered the domain; RBAC determines who may record.

## 3. Implementation Trace

- **Seed (data-only, convergent):** `Teacher` canonical permissions: removed `attendance.record` + `teaching.record_attendance`; retained `attendance.view`, `teaching.view`, `teaching.update`, `students.view/update`, `teachers.view` → Teacher = 6 codes. School Admin (56) and super_admin (56) unchanged. Idempotency verified (run 2 = zero changes).
- **Backend authorization:** `POST /attendance` requires `attendance.record` (unchanged check) — Teacher now receives **HTTP 403** on direct attempts (verified live + tests).
- **Frontend:** existing permission-driven gating (`attendance.record` → record form) yields the correct UX with no code change: Teacher sees Attendance read-only; Reception sees the record workflow; verified in a real browser with fresh login sessions.
- **No new PermissionCode, no new role in the seed, no domain/schema/migration/JWT/tenant change.**

## 4. Decision Record

**ATTENDANCE ACTOR = RECEPTION/ADMISSION STAFF (RBAC-granted). TEACHER = VIEW ONLY.**

Append-only record: historical ADR-003 / ADR-021 / domain-spec / boundary-review texts were NOT edited.
