# EDUNOVA — OPERATIONAL AUTHORIZATION & TEACHER ASSIGNMENT + IDENTIFIER STRATEGY — DECISION PROPOSAL

**Status: PROPOSED — NOT RATIFIED** (awaiting review and Board/ARB ratification)
**Date:** 2026-08-18
**Baseline:** `b506d9d0ab37460da4a2221a9a9ec3d4d6631019` (branch `feat/frontend-ux-01`)
**Mode:** Read-only discovery + documentation. No implementation performed.
**Supercedes / updates:** resolves the three blocking product questions surfaced by the real MAS end-to-end workflow and UX-04, before UX-05 (Reception Enrollment Workflow) and UX-06 (Teaching Workspace).
**Primary source documents:**
- `governance/EDUNOVA_IDENTIFIER_AND_GROUP_CODE_STRATEGY_PROPOSAL.md` (2026-08-17, **PROPOSED — NOT RATIFIED**)
- `ADR-024-Strongly-Typed-Identifier-Strategy.md` (ACCEPTED)
- `docs/architecture/adr/ADR-030-group-domain-modernization.md`, `ADR-037-students-domain-modernization.md`, `ADR-041-teacher-domain-modernization.md`, `ADR-043-frontend-pilot-mvp.md` (ARB-RATIFIED 2026-08-14), `ADR-044 Phase 2 (ratified)`, `ADR-045` (ratified scope)
- `PROJECT_STATUS.yaml`, `HANDOFF.md`, `CHANGELOG.md`
- `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md`, `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md`, `governance/EDUNOVA_OPERATIONAL_UX_BLUEPRINT.md`
- Repository implementation (authoritative for CURRENT STATE), UX-04 Final Report

> Governance documents are authoritative for RATIFIED DECISIONS; the repository is authoritative for CURRENT STATE. This proposal keeps the two separate and never silently resolves an OPEN item.

---

## A. Context

The real MAS end-to-end workflow (15 students, 1 English group, teacher/session context) and the UX-04 Attendance Workspace surfaced three product/domain questions that block coherent UX-05 and UX-06 work:

1. **Attendance authorization** — who may record attendance, and under which boundary.
2. **Teacher assignment** — the conceptual relationship between Teacher and Subject / Program / Curriculum / Level / Group / Lesson / Learning Session.
3. **Identifier strategy** — a coherent, ratified approach to student / enrollment / teacher / group references so employees stop inventing codes.

This proposal consolidates the evidence, exposes every OPEN decision, and recommends a coherent operational model. It is **discovery + recommendation only**; nothing is implemented.

## B. UX-04 discoveries (evidence)

UX-04 (Attendance Workspace, implemented frontend-only, uncommitted on `feat/frontend-ux-01`) verified and reported:

- Attendance write is **per enrollment**: `POST /api/v1/attendance {session_id, enrollment_id, status}` — no atomic bulk endpoint exists (frontend saves by looping the certified contract).
- No attendance **update** endpoint and no `attendance.update` permission exist; duplicates are rejected (409).
- The workspace renders **Teacher: —** because a Learning Session carries no teacher.
- The Teaching/Session and Lesson concepts are **two separate aggregates** with no cross-link: a Lesson (`backend/app/domains/teaching/entities/lesson.py`) has `group_id, lesson_number, level_code, program_code, teacher_id (free string), teacher_name`, and substitute fields; a Learning Session (`backend/app/models/learning_session.py`) has `group_id, starts_at, duration_minutes, room, lesson (string, not FK), homework, notes` — **no teacher, no lesson_id**.
- Teacher is recorded in attendance workflows today by **Reception/Admin** (see C); the Teacher canonical role is **view-only**.

These are discoveries, not decisions.

## C. Decision Area A — Attendance authorization

### Current state (authoritative)
- Permission codes that exist: `attendance.view`, `attendance.create`, `attendance.record`, `teaching.record_attendance` (the latter exists in the canonical code list but is not held by any baseline role).
- Baseline roles (`backend/scripts/seed_identity_roles.py`): **super_admin** and **School Admin** hold `attendance.view + create + record`; **Teacher** holds exactly 6 codes incl. `attendance.view` but **NOT `attendance.record` / `attendance.create`**.
- **RATIFIED (2026-08-15, per `HANDOFF.md` Current State and `PROJECT_STATUS.yaml`): "ATTENDANCE ACTOR & RBAC = RECEPTION-RECORDED ATTENDANCE — COMPLETE."** Teacher direct `POST /attendance` → 403; Teacher view → 200; Reception/Admission (custom `Receptionist` role created at runtime through the certified `POST /api/v1/roles`) → 201; Super Admin → 201. This ratified decision **supersedes the ADR-021 teacher-primary recording tier** (the contradiction is already documented and an override was authorized).
- Backend enforcement: `POST /attendance` requires `attendance.record` (`backend/app/api/v1/attendance.py`); the validator enforces same-tenant enrollment/session, **ACTIVE enrollment**, enrollment↔session group match, and duplicate rejection.

### Options evaluated (for the future boundary, not to silently re-decide)
- **Option A — Teacher + Reception/Admin both record:** rejected as the primary model because it would supersede a ratified decision, and current `Teacher` role lacks recording codes.
- **Option B — Teacher only:** rejected (no current Teacher recording capability; contradicts ratified model).
- **Option C — Reception/Admin only (current ratified model):** the baseline the system already implements.
- **Option D — Both with scope restrictions (future):** the recommended *future* direction if a school operational requirement (e.g., a sole-teacher provider) is ratified — Teacher records **only for assigned groups/sessions**; Reception/Admin retains broad ability.
- **Option E — Evidence-based hybrid:** the recommended practical model below.

### Recommendation
**Keep the ratified C as the default operational authorization: Reception/Admission records; Teacher views.** For any future extension to Option D (Teacher records):

- **Boundary (recommended model B of §5): Teacher may record attendance only for groups assigned to that teacher** (group-level assignment), with **Optional model C**: Teacher may record only for sessions of assigned groups. Model A (any teacher, any group) is rejected as an IDOR/security risk.
- Enforcement requires **teacher ↔ group assignment data, which does NOT exist in the repository yet** → **the enforcement mechanism is marked OPEN** (see decision matrix, rows 3–6). Do not invent an enforcement artifact before ratification.
- **Substitute teacher authorization (see H)**: today's real-world case (regular teacher unavailable, substitute takes the class and attendance) is **not authorizable** because there is no assignment record and no teacher recording permission. Recommend that substitute authorization be resolved jointly with teacher assignment, or be an explicitly gated future capability. **OPEN.**

> NOTE: any decision that grants `attendance.record` (or a scoped equivalent) to the Teacher role **REQUIRES GOVERNANCE** (it supersedes the 2026-08-15 ratification). This proposal does not authorize it.

## D. Attendance recording vs correction

- **RECORD** = first submission (`POST /attendance`) — exists and is enforced.
- **CORRECT** = changing an existing record — **no update endpoint, no `attendance.update` permission, and duplicates are rejected (409)**. No ratified correction policy exists (the broader OPEN item "attendance thresholds/corrections" is listed in `HANDOFF.md` / `PROJECT_STATUS.yaml`).
- A future correction capability (correct within a window; who may correct) requires a **new permission and/or policy** → marked **OPEN / REQUIRES GOVERNANCE — NOT IMPLEMENTED**. Recommended default direction: Reception/Admin may correct within a bounded operational window; Teacher may correct only if teacher-recording is separately ratified (D with scope). Not a decision; a candidate.

## E. Teacher ↔ Subject relationship

- **Current state:** Teacher has **no subject link**. `specialization` is a **nullable free-text** column (`backend/app/models/teacher.py`, String(100)); create payload `TeacherCreate` accepts `specialization` as free text; the frontend `TeacherForm` is a plain text input. No subject_id on teacher; no endpoint links a teacher to a subject.
- **Business context (confirmed):** a teacher such as Ahmed teaches **English** across multiple programs (Beehive, Family and Friends, other English programs). Therefore **Teacher → Program is NOT the primary relationship**.
- **Recommendation:** introduce a **normalized Teacher ↔ Subject capability** (a teacher holds one or more subject capabilities, e.g., English). This means "Ahmed can teach English regardless of which English program is used, unless the school explicitly configures otherwise." The free-text `specialization` is insufficient as a capability because it is not normalized (typos, no subject reference, "English" vs "ENGLISH").
- **Status:** PROPOSED / OPEN — requires a model decision (capability entity vs. many-to-many) before UX-06. Do **not** derive it from free text.

## F. Teacher ↔ Group relationship

- **Current state:** Group has **no teacher_id** (`backend/app/models/group.py` confirmed: `subject_id, program_id, level_id, code, name, branch, capacity, status` — no teacher). No group-level teacher assignment exists ("Group teacher assignment … DESIGNED / NOT IMPLEMENTED" per `PRODUCT_CONFIGURATION_MASTER_MATRIX.md`).
- **Recommendation:** a group should have a **primary teacher assignment** (one primary teacher per group in the default case), with the model allowing:
  - a **single primary teacher** (operational default), and optionally
  - **dated assignments** / **substitute assignments** (see H), so the historical teacher context is preserved.
- Historical attendance should reflect the **actual teacher/session context** (snapshot) at the time of record, matching the existing Lesson snapshot pattern (`teacher_id + teacher_name`).
- **Status:** PROPOSED / OPEN — enforcement data absent.

## G. Teacher ↔ Lesson / Learning Session relationship

- **Current state:** **Lessons** carry `teacher_id` (free string) + `teacher_name` + substitute fields and lifecycle (`replace_teacher`); **Learning Sessions** carry **no teacher**. The two aggregates are **not linked** (no `lesson_id` on session, no `session_id` on lesson) — UX-match and UX-06 will be confusing until this is reconciled.
- **Recommendation:** do **not collapse** Lesson and Learning Session (domain concepts must remain separate). Define:
  - **Operational assignment belongs at the GROUP level** (primary teacher for the class); this is the natural unit for "who teaches this group" and for UX-06's **Today** view.
  - **The Lesson carries the scheduled/actual teacher snapshot** for history (already partially true).
  - **The Learning Session should carry the operating teacher reference** (the teacher who actually ran the session) so attendance records can retain "scheduled teacher → actual teacher."
- **Status:** the Lesson-with-teacher behavior is **CONFIRMED as implemented**; the group-level assignment and session-teacher are **PROPOSED / OPEN**.

## H. Substitute teacher

Scenario: Group `EN-K-L2-G02`, regular teacher Ahmed, lesson where Ahmed is unavailable, substitute Sara.

- **Question:** Should Sara be able to take attendance? **Answer (candidate): yes, subject to an authorized scope**, but this is **OPEN** because (a) there is no teacher-assignment/authorization model yet, and (b) a substitute is not currently authorizable through any existing permission.
- The attendance/Lesson model should retain **both** the **scheduled teacher** and the **actual teacher**. The existing Lesson substitute fields (`substitute_teacher_id/name`, `replace_lesson_teacher`) are a precedent; a Learning Session operating-teacher reference would close the gap for attendance.
- **Marked OPEN / REQUIRES GOVERNANCE.** No implementation.

## I. Identifier strategy (reviewed, not restarted)

Primary source: `governance/EDUNOVA_IDENTIFIER_AND_GROUP_CODE_STRATEGY_PROPOSAL.md` (2026-08-17, **PROPOSED — NOT RATIFIED**). This proposal **reviews and exposes** the remaining OPEN decisions; it does not silently resolve them.

- **Internal ID:** UUID (VARCHAR(36) PK) everywhere (ADR-024/025 typed identifiers). UUID stays the authoritative machine identity; generated codes are **human-readable operational references** only.
- **STUDENT:** today `student_code` is **client-required**, unique per school (dual-enforced: application 409 + DB `UNIQUE(school_id, student_code)`, ADR-037 R-2, implemented BCMP-010), **no generator**. Auto-generated reference `STU-YYYY-NNNNNN` is **PROPOSED/OPEN** — tenant (school) scoped, year policy OPEN, concurrency must be transaction-safe (app-only increment forbidden), import/legacy mapping OPEN.
- **ENROLLMENT:** the **format `ENR-YYYY-NNNNNN` is CONFIRMED as the one to reuse** (`backend/app/domains/enrollment/value_objects/enrollment_number.py` enforces `^ENR-\d{4}-\d{6}$`) but it is **not wired** into persistence/API/UI — record as an **implementation gap**, not a reason for a new format. Wiring **OPEN**. (Distinguish from `ENR-001` = Enrollment BC work-package task id, unrelated.)
- **TEACHER:** `employee_code` is a unique String(30) field; **do NOT auto-convert** it to a generated code. Semantics (HR/external/legacy) **OPEN** — treat as staff/external identifier, leave as-is pending a product decision.

## J. Educational Segment

- **Current state:** **absent from the domain** (zero occurrences of `segment`/`educational segment` in models/frontend).
- **Recommendation:** a first-class **school-configurable Educational Segment** (Kids/Children ≈6–11, Teens ≈12–16, Senior/older secondary), modeled as a **school-configurable enum/reference** (consistent with ADR-044 "school configuration, never universal"). It is a **prerequisite** for any segment-derived group code (see M/N).
- **Status:** OPEN. Values (`K/T/S` vs other) open; ratification required before group-code generation.

## K. Publisher audience

- **Recommendation semantics CONFIRMED direction (ADR-044 ratified profile config):** publisher target audience (e.g., Beehive→Kids, Family and Friends→Teen/Senior, Édito/Imagine→Adolescent, Les Loustics→Children) is **recommendation/metadata on the Program profile, NOT a restriction**. A school may configure a program for a different segment; any mismatch warning must be **non-blocking** absent a separately ratify blocking rule.
- These are two distinct concepts (publisher target audience vs educational segment) and must **not be merged**.
- **Status:** the non-restricting semantics are CONFIRMED direction; the model representation is OPEN with the segment model.

## L. Government grade

- **Rule (CONFIRMED direction, §4/§11 of the identifier proposal):** government-school grade (e.g., "3rd Primary") is a **separate** concept from educational segment, language level, program, and publisher audience; it must **not be collapsed** into one field and **must not be encoded into the group code**.
- **Related ratified context (ADR-044 Q15):** schools may use **level-based or grade-based structures** (Algerian Primary 1–5 / Middle 1–4 / Secondary 1–3 = school configuration). This is DECIDED direction, NOT implemented.
- **Status:** government grade **model OPEN**; treatment as a separate field is CONFIRMED direction.

## M. Group code

- **Current state:** `code` VARCHAR(20) NOT NULL, **unique per school** (`uq_group_code_per_school`, ADR-030 / BCMP-003), client-required, **no generator**, business-inert.
- **Proposed generated operational code (PROPOSED — NOT RATIFIED):** `SUBJECT-SEGMENT-LEVEL-SEQUENCE`, e.g., **`EN-K-L2-G02`** (`EN`=English, `K`=Kids, `L2`=Level 2, `G02`=sequence 02). Abbreviation set is illustrative.
- **Legacy evidence (user-provided, not in repo):** legacy MAS codes were system-generated (e.g., `EN-en2/2` = English · Children · sequence 2 · level 2); the employee did not construct the full code manually — supports automation.
- **Status:** format PROPOSED/OPEN; alternatives (e.g., `EN-3P-BH-K-L2-G02`) evaluated and not recommended without evidence.

## N. Sequence (group sequence scope)

- **Recommended direction (PROPOSED — NOT RATIFIED):** sequence scope = **Subject + Educational Segment + Language Level**, e.g., English+Kids+Level 2 → `G01..G03`; English+Kids+Level 3 restarts `G01`; English+Teens+Level 2 has its own `G01`.
- **Honesty:** there is **NO repository evidence** for the exact sequence key — the precise key (Subject+Segment+Level vs Subject+Program+Level vs Subject+Level vs tenant) is **OPEN**.
- **Status:** OPEN (requires the Educational Segment model first, plus a ratified sequence-key decision).

## O. Mutability

- **Recommended direction (PROPOSED — NOT RATIFIED):** the operational group code is **immutable**. If the group's semantic identity changes materially (Level / Segment / Program / Subject change):
  - **archive the old group + create a new group** (retire the old), protecting attendance, enrollment, lesson, assessment, report, and finance references (honors ADR-044 historical-preservation).
- Auto-changing the code on structural change is **rejected** (breaks historical references). Rename/transfer must not silently rewrite.
- **Status:** PROPOSED / OPEN.

## P. Concurrency

- **CONFIRMED constraint:** any generated identifier (student reference, enrollment number, group code) must use a **transaction-safe primitive** (DB uniqueness + atomic allocation / row-lock / dedicated sequence with retry). A naive app-only `max+1` is explicitly forbidden.
- **Status:** the *primitive choice* is OPEN; the *constraint* is CONFIRMED.

## Q. Import behavior

- **Current state:** no import pipeline exists; `student_code` / group `code` are manually entered.
- **Status:** import behavior and legacy-code mapping for students, enrollments, groups are **OPEN**. (Do not validate a historical format without a ratified mapping.)

## R. UX-05 (Reception Enrollment Workflow) consequences

The decisions above gate the UX-05 target flow:

```
NEW STUDENT → personal information → government school grade → educational segment
  → enrollment → select subject → program → curriculum → level → available group → confirm
```

- The **student reference and group identifiers are system-generated**; the employee does **not** manually invent codes (requires the ratified identifier strategy — I/M/N).
- Subject → Program → Curriculum → Level → Group chain already behaves dependently (ACADEMIC-01); UX-05 relies on that.
- The **available-group list** for a level should be driven by the ratified group code/segment model so the receptionist sees only real, correctly-scoped groups.
- If Teacher recording is future-authorized (C/D), UX-05 does not change; reception remains the primary recorder.

## S. UX-06 (Teaching Workspace) consequences

``` 
TEACHER TODAY: 10:00 · English · Beehive · Level 2 · Group EN-K-L2-G02 · [Start Session] [Take Attendance]
```

- Requires **teacher ↔ group assignment** (F/G) so the teacher sees **only relevant groups/sessions** (scope-restricted, IDOR-safe) — else any-teacher/any-group (rejected as unsafe).
- Requires the **Lesson ↔ Learning Session reconciliation** (G) so "Start Session" and "Take Attendance" refer to one coherent unit with the operating teacher.
- Requires **attendance authorization** (C) clarity: if Teacher is view-only (ratified default), UX-06 shows attendance read-only for the Teacher role and records via Reception/Admin; if a scoped teacher-recording option is ratified, UX-06 exposes the scoped recorder.
- The teacher must never search for UUIDs — identifiers come from the ratified strategy (I/M/N).

## T. Future Today / dashboard dependencies

The owner operational dashboard (Today's lessons, active teachers, late teachers, missing attendance, pending registrations, outstanding tasks) depends on:

- **Teacher ↔ Group assignment** (F) for "which teacher, which group."
- **Lesson / Learning Session** reconciliation (G) for "today's sessions" and "missing attendance."
- **Attendance authorization + correction** (C/D) for "recorded vs missing" and audit.
- **Identifiers** (I/M/N) for stable, readable keys across reports and finance references.
No dashboard is implemented in this proposal; this documents the dependency.

## U. Decision matrix

| # | Decision | Current state | Evidence | Options | Recommendation | Status |
|---|---|---|---|---|---|---|
| 1 | Attendance recorder | Reception/Admission records; Teacher view-only; Teacher POST → 403 | `HANDOFF.md`/`PROJECT_STATUS.yaml` 2026-08-15 ratified; `seed_identity_roles.py`; `attendance.py` | A Teacher+Rx, B Teacher, C Rx/Admin (current), D both scoped, E hybrid | Keep **C** as default; future **D** (Teacher scoped to assigned groups) gated | **CONFIRMED (C)** / D: REQUIRES GOVERNANCE |
| 2 | Attendance correction | No update endpoint; no `attendance.update`; duplicates 409 | `attendance.py`; `HANDOFF` OPEN item | allow Rx/Admin; allow both | Rx/Admin within a window; Teacher only if D ratified | **OPEN / REQUIRES GOVERNANCE** |
| 3 | Teacher ↔ Subject | None (free-text `specialization`) | `backend/app/models/teacher.py`; `teachers.py`; `TeacherForm` | keep free text; normalized capability | normalized Teacher↔Subject capability | **PROPOSED / OPEN** |
| 4 | Teacher ↔ Group | None (group has no teacher) | `backend/app/models/group.py`; PRODUCT_CONFIGURATION | none; primary teacher; dated/sub| primary teacher + dated/sub assignments | **PROPOSED / OPEN** |
| 5 | Teacher ↔ Lesson | Lesson carries `teacher_id/name` + substitute (implemented) | `backend/app/domains/teaching/entities/lesson.py`; `lessons.py` | keep snapshot; reconcile with session | lesson snapshot retained; group is assignment home | **CONFIRMED (implemented)** / assignment semantics OPEN |
| 6 | Teacher ↔ Learning Session | Session has no teacher | `backend/app/models/learning_session.py` | none; operating-teacher ref | add operating-teacher reference | **PROPOSED / OPEN** |
| 7 | Substitute teacher | Lesson substitute fields exist; no authorization | `lesson.py`; attendance validators | no; only assigned teacher; substitute authorized | substitute may record only if authorized scope exists (needs assignment+record authorization) | **OPEN / REQUIRES GOVERNANCE** |
| 8 | Student identifier | `student_code` client, unique per school, no generator | `student.py`; `students.py`; ADR-037 R-2 | keep manual; `STU-YYYY-NNNNNN` | `STU-YYYY-NNNNNN` auto (tenant-scoped, year policy, txn-safe, import mapping) | **CONFIRMED (current)** / `STU-…` PROPOSED/OPEN |
| 9 | Enrollment identifier | no public identifier; `ENR-YYYY-NNNNNN` VO not wired | `enrollment_number.py`; `enrollments.py` | none; wire ENR- | reuse `ENR-YYYY-NNNNNN`, wire as implementation gap | **CONFIRMED (format)** / wiring OPEN |
| 10 | Group identifier | `code` client-required, unique per school, no generator | `group.py`; `groups.py`; ADR-030 | `EN-K-L2-G02` vs alternatives | `SUBJECT-SEGMENT-LEVEL-SEQ` (`EN-K-L2-G02`) | **PROPOSED / OPEN** |
| 11 | Group sequence scope | none | identifier proposal §19 (no repo evidence) | Subject+Segment+Level; Subject+Program+Level; Subject+Level; tenant | Subject+Segment+Level (segment model first) | **OPEN** |
| 12 | Group code mutability | code mutable (business-inert today) | identifier proposal §20 | auto-change; immutable; archive+create | immutable; archive + create on structural change | **PROPOSED / OPEN** |
| 13 | Educational Segment | absent | no model/UI occurrences | enum; reference; domain object | school-configurable enum/reference (Kids/Teens/Senior) | **OPEN** |
| 14 | Publisher audience | none (recommendation semantics confirmed) | ADR-044 ratified; proposal §4/§10 | restriction; metadata | metadata, non-blocking, school-config | **CONFIRMED (semantics)** / representation OPEN |
| 15 | Government grade | absent; must not be collapsed/encoded | proposal §11; ADR-044 Q15 | collapse; separate field | separate field; grade-based default profiles DECIDED-direction | **CONFIRMED (separation)** / model OPEN |
| 16 | Concurrency | no generator | proposal §6/§21 | app-only; txn-safe | txn-safe (DB unique + atomic), app-only forbidden | **CONFIRMED (constraint)** / primitive OPEN |
| 17 | Import behavior | none | proposal §25 | none; mapped import | explicit legacy mapping/import policy | **OPEN** |

## V. Open decisions (must be ratified before implementation)

- Student reference format + year/reset + import mapping (I).
- Enrollment `ENR-YYYY-NNNNNN` wiring (I).
- Teacher code semantics (I).
- Teacher↔Subject normalization; Teacher↔Group assignment model; Teacher↔Session operating teacher (E/F/G).
- Attendance correction capability + who may correct (D).
- Substitute-teacher authorization (H).
- Educational Segment model & values; publisher-audience representation (K/J).
- Government grade model (L).
- Group code format + sequence key; mutability policy; import mapping; concurrency primitive (M/N/O/P/Q).
- **PREREQUISITE:** Educational Segment first, because segment-derived group codes depend on it.

## W. Non-goals (out of scope of this proposal)

- No implementation of permissions, roles, teacher assignment, identifiers, group codes, educational segment, or UI changes.
- No migration, schema, API, backend, or frontend change.
- Do not collapse Lesson and Learning Session into one concept.
- No dashboard/Today implementation.
- No new permissions or roles are invented here (any needed one is only flagged as REQUIRES GOVERNANCE).
- Books and Finance remain untouched and out of scope.

## X. Governance boundary

- Any decision in this proposal marked REQUIRES GOVERNANCE — especially **granting any teacher recording permission** (supersedes the 2026-08-15 attendance-actor ratification) and **attendance correction** — must be separately ratified by the Board/ARB before any implementation.
- The identifier strategy must be ratified in its own act; this proposal does not ratify formats.
- Repository implementation is authoritative for current state; governance documents are authoritative for ratified decisions. Where HANDOFF "What Exists" text conflicts (e.g., the stale pre-modernization "Teacher marks attendance" wording in the Attendance "What Exists" section), the ratified 2026-08-15 decision and current role matrix win.
- **Approved decisions resulting from this matrix:** none (PROPOSED/OPEN/REQUIRES GOVERNANCE only), per the read-only mandate.

---

*End of Decision Proposal. Awaiting review and ratification before any implementation act.*
