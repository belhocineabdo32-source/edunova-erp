# Classes — Boundary Discovery

| | |
|---|---|
| **Program** | BCMP-012 Phase 0 (READ ONLY) |
| **Date** | 2026-08-06 |

---

## 1. What Classes owns

- **Owner of its own row** — every `classes` row (E-1). Classes is the single writer of the `classes` table (today: legacy `ClassService`, E-4/E-12).
- **Owns its boundary as identity** — the class `id` is the anchor a future consumer would reference. Today **no consumer references it at all** (E-2).
- **Owns its attribute vocabulary** — code/name/description/capacity/display_order/is_active + audit. These are the only stored facts about a Class.

## 2. What Classes references (identity-only, never ownership)

| Reference | Kind | Evidence |
|---|---|---|
| `School` (school_id) | FK identity anchor, NOT NULL — the tenant | E-1 |
| `Program` (program_id) | FK identity anchor, NOT NULL — existence in same school enforced | E-1, E-4 |
| `AcademicYear` (academic_year_id) | FK identity anchor, NOT NULL — existence in same school enforced | E-1, E-4 |

Classes **never** holds copies of program/year data — FK identity only (matches the certified zero-translation contract of every modernized BC).

## 3. What Classes must never own

- **Never owns students** — no student facet exists; students are a separate (modernized) context.
- **Never owns groups** — a separate context with its own subject/level anchors.
- **Never owns academic years, programs, levels, teachers, schedules, rooms, timetables** — these are other contexts; no column, no relation.

## 4. Identity-only references FROM Classes

All three parent facets (school/program/academic_year) are identity-only references (FK columns to ids; no duplicated columns).

## 5. Forbidden ownership / cross-BC dependency surface

Verified **live** (E-2, E-10):

- **0 tables** contain a `class_id` column.
- **0 FK constraints** point at `classes.id`.
- Modern contexts with potential class affinity — `groups` (subject_id/program_id/level_id), `learning_sessions` (group_id/room free text), `assessments`, `enrollments`, `attendance_records`, `admission_requests`, `students` — **all verified free of any class reference**.
- The only *code-level* reference to classes from a modernized context is **read-only**: the Academic Years close-guard `count_references` probe (ADR-038 R-3) counts tenant-scoped Class rows via `school_id == tenant_id` (E-11). That is a **consumer guard**, not ownership.

## 6. Cross-BC dependencies (Classes as dependent)

Classes depends on (reads FK existence + scoping):

1. **Program** — existence contract (same school). Program is BCMP-004 modernized; its legacy `program_repository.py` remains frozen and is a dependency of `ClassService` today (E-4) — i.e., **Classes is the last live consumer of the common legacy program reader**.
2. **AcademicYear** — existence contract; `academic_year_repository.py` is the R-4 frozen reader retained for the legacy `class_service` (ADR-038) — Class's year probe is the reason that file still lives.

Once Classes is modernized, **both frozen legacy readers retire** (their only legacy consumer disappears) — a real, bounded retirement-win documented here.

## 7. Class & the neighborhood (each relationship)

| Neighbor | Type | Evidence |
|---|---|---|
| Academic Year | FK parent (year of the Class) — also the year's close-guard counts Class rows | E-1, E-11 |
| Program | FK parent (program of the Class) | E-1 |
| School | FK parent/tenant | E-1 |
| Level | **no relation** (a Level belongs to a Program; a Class does not carry a level) — noteworthy absence | E-10 groups have level_id; classes do not |
| Group | **no relation** (groups anchor subject+program+level, not class) | E-10 |
| Teacher | **no relation** (teachers have no class assignment columns) | E-3/E-10 grep |
| Enrollment | **no relation** (enrollments anchor group, not class) | E-10 |
| Attendance / Learning sessions | **no relation** — sessions anchor group, `room` is a free-text field | E-10 |
| Assessment | **no relation** — assessments anchor program/level/group/student | ADR-034 surface |
| Scheduling / Timetable / Room | **no concept exists anywhere** (room = varchar on sessions) | E-10 |
| Capacity | column on `classes` only — group carries its own min/max capacity vocabulary | E-10 |
| Teachers | no relation (teachers are identity-anchored objects with no class link) | E-3 seed |

## 8. Boundary risks

| Risk | Severity | Description | Evidence |
|---|---|---|---|
| BR-1 | HIGH | **Legacy hard-delete remains live** (`classes.delete` + DEP route) — the only untouched R-1 divergence left; a future consumer would face deleted, ir-recoverable rows | E-3, E-4 |
| BR-2 | MED | **Zero dedicated tests for the entire Classes surface** — rules R-01..R-03 are exercised nowhere automated; only the F3 authorization row covers the route | E-7 |
| BR-3 | LOW | **Comparison of the modern surface** — when modernized, the legacy class route (DELETE) must become 405 (pattern) and `classes.delete` removed from seed (pattern); the boundary must confirm zero class references still held by any future consumer at that moment | E-3/E-6 |
| BR-4 | INFO | **Level absence** — a Class has no level_id while a Group does; the business must confirm whether "class" truly is levelless or the absence is an artifact | E-10 |
| BR-5 | INFO | **Room/timetable/schedule absent** — any future estimation of "do we add a Room|Timetable context?" is outside today's catalog; ADR prohibited invent-gone | E-10 |

## 9. Open items for the ADR phase (carried from boundary)

1. Confirm the R-1 verdict for Classes (delete rejected → guarded soft-terminal `is_active`), given **zero children** (guard = structural pattern; deeper destination will be decided in the ADR, not here).
2. Confirm the modernized contract for the FK anchors (program + academic year — both still legacy-reader consumers today).
3. Take care of `uq_class_code_per_school`: it already exists (E-1) → the modern constraint = dual enforcement, no unique to add (ADR-019 precedent).
4. `groups` vs `classes` naming: two verticals — do NOT merge (Decision Matrix D-1).