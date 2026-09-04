# EDUNOVA — Student Identity & Registration Arabic Name Fields — Implementation Report

**Act:** GO — EXECUTE — STUDENT IDENTITY & REGISTRATION ARABIC NAME FIELDS
**Date:** 2026-08-20 (executed 2026-08-21)
**Scope:** Bounded real implementation, executed BEFORE MAS Dry Run #2.
**Status:** IMPLEMENTED (no git stage / commit — STOP semantics preserved).

---

## 1. Summary

Two independent, **nullable** Arabic student identity attributes were added to
the canonical Student aggregate and threaded through the full stack (entity →
domain events → application DTO/commands/handlers → persistence table/mapper →
Pydantic schema → REST API → frontend form/detail). A single linear Alembic
migration adds the two columns to the live `students` table.

The fields are **separate from** `first_name` / `last_name` (Latin). They are
**never** derived, transliterated, or inferred from the Latin names, and a
missing Arabic name remains an explicit `NULL` (manual-review territory, not
auto-generation). Existing student rows are untouched (the columns are added
nullable and default to `NULL`).

---

## 2. Rules honored

| Rule | Honored how |
|------|-------------|
| Arabic first/last name are independent fields | `first_name_ar`, `last_name_ar` are separate columns/attributes; never computed from Latin |
| Do NOT generate Arabic from Latin | No transliteration anywhere; `first_name`/`last_name` unchanged |
| Existing student records not rewritten | Additive nullable migration; existing rows keep `NULL` Arabic, intact Latin |
| MAS import must never infer Arabic names | Arabic fields left `None` at create when absent; importer contract out of scope, documented in §7 |
| Missing Arabic stays explicit / may require MANUAL_REVIEW | Default `None`; no fallback to Latin; not auto-normalized |
| Government School Year / Academic Year unchanged | Not touched — out of scope |
| Data model: no separate Arabic table | Both fields live on `students` per existing naming/type conventions |
| Validation: Unicode Arabic, no artificial transliteration rules | `str \| None`, no Latin→Arabic normalization |
| API/UX: add to canonical Student Registration | Present in `POST/PUT /students` + StudentForm; shown as `الاسم بالعربية` / `اللقب بالعربية` |

---

## 3. Data model

`students` table gains two nullable columns (VARCHAR(100), matching
`first_name`/`last_name` width):

```
first_name_ar  VARCHAR(100) NULL
last_name_ar   VARCHAR(100) NULL
```

No new table. `first_name` / `last_name` / all other columns unchanged.

---

## 4. Backend files changed

| File | Change |
|------|--------|
| `app/domains/student/entities/student.py` | Added `first_name_ar` / `last_name_ar` to `Student` and to `Student.create()` / `Student.update()` (kw_only dataclass — ordering-safe); `StudentCreated`/`StudentUpdated` payloads carry them |
| `app/domains/student/events/student_created.py` | Added optional `first_name_ar` / `last_name_ar` (default `None`) |
| `app/domains/student/events/student_updated.py` | Added optional `first_name_ar` / `last_name_ar` (default `None`) |
| `app/application/student/dtos.py` | Added `first_name_ar` / `last_name_ar` to `StudentDTO` |
| `app/application/student/commands.py` | Added optional fields to `CreateStudentCommand` and `UpdateStudentCommand` (placed after required fields to satisfy dataclass ordering) |
| `app/application/student/handlers.py` | Thread fields through `_student_dto`, `CreateStudentHandler`, `UpdateStudentHandler` |
| `app/infrastructure/persistence/student/student_tables.py` | Added two nullable `Column` definitions |
| `app/infrastructure/persistence/student/student_mapper.py` | Mapper reads/writes both new columns |
| `app/schemas/student.py` | Added `first_name_ar` / `last_name_ar` to `StudentBase`, `StudentUpdate`, `StudentResponse` |
| `app/api/v1/students.py` | API maps both fields on create/update/response |

---

## 5. Migration

**`alembic/versions/d4e5f6a7b8c9_add_student_arabic_name_fields.py`**
- `revision = "d4e5f6a7b8c9"`, `down_revision = "c3d4e5f6a7b8"`.
- `upgrade()`: `op.add_column("students", Column("first_name_ar", String(100), nullable=True))` + same for `last_name_ar`. **No raw SQL** (ORM `op.add_column` only — Mimosa SQL-safe).
- `downgrade()`: drops both columns.
- Linear single-head chain preserved (head now `d4e5f6a7b8c9`).

Applied to dev DB: `c3d4e5f6a7b8 -> d4e5f6a7b8c9` succeeded.

---

## 6. Frontend files changed (`edunova-erp/frontend`)

| File | Change |
|------|--------|
| `src/api/client.ts` | Added `first_name_ar?` / `last_name_ar?` to `Student` and `StudentPayload` interfaces |
| `src/screens/StudentForm.tsx` | Empty state, payload mapping, edit-load mapping; two RTL inputs labeled `الاسم بالعربية` (`dir="rtl"`, `lang="ar"`) and `اللقب بالعربية` |
| `src/screens/StudentDetail.tsx` | Identity card shows `الاسم بالعربية` / `اللقب بالعربية` |

Latin `First Name` / `Last Name` fields are preserved; no unrelated registration
UX was redesigned.

---

## 7. Import contract (MAS)

The future MAS registration import contract **must** support
`first_name_ar` / `last_name_ar` on the Student create path. Per the act:

- If a MAS source row contains Arabic name values, they are preserved exactly
  (subject to the existing normalization policy for that field).
- If a MAS source row does **not** contain Arabic names, the importer must
  **not** infer them. The canonical create leaves both fields `None`.
- Whether a finalized import contract requires flagging a candidate for
  `MANUAL_REVIEW` when Arabic identity is absent is a contract decision; this
  implementation leaves the value as an explicit `NULL` and does not auto-fill.

No MAS importer code was modified (out of scope; DO-NOT-TOUCH).

---

## 8. Tests added

| File | Covers |
|------|--------|
| `tests/domains/student/test_student_arabic_name_domain.py` | Create with Arabic; Unicode acceptance; missing → `None`; Latin+Arabic independent; create event carries Arabic; update Arabic; update Latin-only keeps Arabic `None` |
| `tests/application/student/test_student_arabic_name_application.py` | End-to-end via handlers: create with/without Arabic; update Arabic; update Latin-only keeps Arabic `None`; cross-tenant update → `NOT_FOUND` |
| `tests/infrastructure/student/test_student_arabic_name_repository.py` | SQLite round-trip of Unicode Arabic; Latin-only keeps `NULL`; update Latin does not populate Arabic |
| `tests/infrastructure/student/test_student_arabic_name_migration.py` | Migration upgrade/downgrade/re-upgrade creates & drops both columns; single-head assertion (`d4e5f6a7b8c9`) |

**Result:** 17 focused Arabic-name tests pass.

**Test-DB bootstrap fixes (mirroring the additive migration shape):** two
fixtures that build their DB from the legacy ORM model (`Base.metadata.create_all`,
no Arabic columns) were extended with `ALTER TABLE students ADD COLUMN
first_name_ar/last_name_ar VARCHAR(100)` so the repository query against the new
columns succeeds:
- `tests/api/business/test_students_api.py`
- `tests/api/business/test_business_authorization.py`

**Single-head migration assertions moved to `d4e5f6a7b8c9`:**
- `tests/infrastructure/academic_content/test_academic_content_migration.py`
- `tests/infrastructure/admission/test_admission_subject_migration.py`
- `tests/infrastructure/program/test_books_migration.py`
- `tests/infrastructure/program/test_fnf_reparenting_migration.py`
- `tests/infrastructure/subject/test_subject_token_migration.py`
- `tests/infrastructure/teacher_assignment/test_teacher_assignment_migration.py`

(`tests/infrastructure/academic_content/test_academic_content_kb.py` intentionally
left at `c3d4e5f6a7b8` — used only as an upgrade target, no head assertion.)

---

## 9. Database safety verification (dev PostgreSQL)

Captured before and after applying `alembic upgrade head`:

| Check | Before | After |
|-------|--------|-------|
| `students` count | 20 | 20 |
| `groups` count | 7 | 7 |
| `enrollments` count | 22 | 22 |
| `admission_requests` count | 1 | 1 |
| Students with `first_name_ar IS NULL AND last_name_ar IS NULL` | n/a | 20 / 20 |
| Students with Latin `first_name`/`last_name` present | n/a | 20 / 20 |

Existing student records were **not rewritten**: every pre-existing row has
explicit `NULL` Arabic (not auto-generated) and its Latin values intact. Group,
enrollment, and admission-request counts are unchanged.

---

## 10. Quality gates

- **ruff** (changed app + test files): `All checks passed!`
- **mypy** (`app/application/student`, `app/domains/student`,
  `app/infrastructure/persistence/student`, `app/schemas/student.py`,
  `app/api/v1/students.py`): `Success: no issues found in 22 source files`.
- **Backend regression** (full suite, Books files excluded as DO-NOT-MODIFY):
  `3013 passed, 4 skipped, 0 failed`.
- **Pre-existing failures:** 36 failures exist in the **Books** domain/infra/api
  test files (date-boundary flake: `BookPackage.create` validates
  `effective_from >= _today()` where `_today()` is local-naive; at local dates
  ahead of UTC the seeded UTC date trips the guard). These live entirely in
  Books code this act must not touch and are unrelated to the Arabic-name
  change (no Student, migration-head, or other module regressions introduced).

---

## 11. Out of scope (DO-NOT-MODIFY — untouched)

MAS Academic Content, Books, Assessments, Teacher Assignment, Attendance,
Finance, FNF, Educational Segment, Government Grade model, MAS Import execution,
Dry Run #2, RBAC, FNF historical-reference policy, FNF re-parenting, and
existing historical assessment results were not modified. The `Applicant`
value object (Admission) remains Latin-only — Arabic student identity is owned
by the canonical Student aggregate, consistent with the act's API/UX scope.

---

## 12. FINAL STATUS

```
STUDENT ARABIC NAME       : IMPLEMENTED
FIRST_NAME_AR             : PRESENT (nullable, students.first_name_ar)
LAST_NAME_AR              : PRESENT (nullable, students.last_name_ar)
EXISTING STUDENTS         : UNCHANGED (20 rows; Arabic NULL, Latin intact)
MAS IMPORT                : NOT EXECUTED (contract documented in §7)
DRY RUN #2                : NOT EXECUTED
STAGED                    : NONE
COMMIT                    : NONE
STOP                      : YES
```
