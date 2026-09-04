# MAS Academic Content Knowledge Base — Foundation (RATIFIED 2026-08-20)

**Act:** GO — EXECUTE — MAS ACADEMIC CONTENT KNOWLEDGE BASE FOUNDATION
**Status:** EXECUTED — verified — STOP (no commit, no frontend, no RBAC, no MAS import)
**Migration:** `s2a1b2c3d4e5` (down_revision `r1f3a5b7c9d2`) — single head confirmed
**Tenant applied:** `EDU001` (resolved via `School.code`)

---

## 1. What was built

A foundation-only, additive, tenant-scoped content knowledge base that reuses the
existing `book_source_books` catalog (one physical book, many MAS Levels) and adds
10 new tables. No new schema *concepts* were invented; every table follows the
Books-domain column conventions (`school_id` + `tenant_id` parity, `String(36)`
ids, tz-aware datetimes, optimistic `version`, full provenance block).

| Layer | File |
|---|---|
| Domain — identifiers | `app/domains/academic_content/identifiers.py` |
| Domain — exceptions | `app/domains/academic_content/exceptions.py` |
| Domain — entities (10 aggregates + `create()` factories) | `app/domains/academic_content/entities.py` |
| Domain — repository **contracts** (framework-free) | `app/domains/academic_content/repositories.py` |
| Persistence — tables | `app/infrastructure/persistence/academic_content/tables.py` |
| Persistence — repositories (SqlAlchemy impls) | `app/infrastructure/persistence/academic_content/repositories.py` |
| Migration (up/down) | `alembic/versions/s2a1b2c3d4e5_mas_academic_content_kb.py` |
| Idempotent seed | `scripts/seed_mas_academic_content.py` |
| Tests (18 requirements + migration) | `tests/infrastructure/academic_content/test_academic_content_kb.py`, `test_academic_content_migration.py` |

### The 10 tables
`academic_mas_level`, `academic_age_group`, `academic_book_level`,
`academic_unit`, `academic_lesson`, `academic_skill`,
`academic_learning_objective`, `academic_assessment_section`,
`academic_assessment_plan`, `academic_assessment_mapping`.

`academic_assessment_mapping` is a pure link table and deliberately carries **no**
provenance columns (it is not content).

---

## 2. The 18 requirements (all verified by `test_academic_content_kb.py`)

| # | Requirement | Evidence |
|---|---|---|
| R1 | MAS Levels 1–12 stored as foundation; `levels` (government/academic-year) table is **not** used | `academic_mas_level` = 12 rows; `levels` = 0 rows |
| R2/R3 | One physical F&F Book 1 serves MAS 1 **and** MAS 2 — no duplicate book | single `Family and Friends 1 Class Book` row, 2 mappings (MAS 1, MAS 2) |
| R4 | F&F odd/even unit ranges preserved | odd `unit_start=1,unit_end=7`; even `8..15` |
| R5 | Beehive odd/even unit ranges preserved | odd `1..5`; even `6..10` |
| R6 | Édito CEFR tokens preserved (A1..C1) and mapped to MAS ranges | A1→{1,2}, C1→{9,10} |
| R7 | **No** CEFR↔numeric equivalence column on the mapping table | `academic_book_level` has no `cefr` column |
| R8 | Les Loustics stop at authorized levels (1–6, not 7–12) | max `Les Loustics 6`; none 7–12 |
| R9 | Imagine stop at authorized levels (1–4, not 5–12) | max `Imagine 4`; none 5–12 |
| R10 | Unit ordering deterministic (F&F Book 1 = 1..15) | `unit_number` sequence 1..15 |
| R11 | Lesson ordering deterministic (F&F unit 1 = 1..6, first = WORDS) | `lesson_number` 1..6, WORDS first |
| R12 | **Idempotent** seed | 2nd run → identical counts (see §3) |
| R13 | Tenant isolation — no cross-tenant leakage | `test_tenant_isolation` (tenant-A vs tenant-B) |
| R14 | Provenance stored (source_type/name/publisher/retrieved_at/confidence/owner_supplied) | `OWNER_SUPPLIED` for known data; `SOURCE_DATA_REQUIRED` for unknown |
| R15 | Status semantics | Levels/Books/Units/Lessons/Skills/Assessment = ACTIVE; Age Groups = OPEN |
| R16 | Reuse of `book_source_books` — no second book catalog | mappings FK → `book_source_books.id` |
| R17 | Series-configurable assessment (Édito/Loustics/Imagine add Bilan + Mock DELF) | 20 sections, 31 plans, 124 mappings |
| R18 | Subject token tagging (EN/FR/AR) | `subject_token` on skills + mappings |

---

## 3. Dev DB verification (before → after)

**Before:** 0 of the 10 tables existed; `alembic_version = r1f3a5b7c9d2`.
**After `alembic upgrade head` + `python -m scripts.seed_mas_academic_content`:**
`alembic_version = s2a1b2c3d4e5`.

| Table | Rows |
|---|---|
| academic_mas_level | 12 |
| academic_age_group | 12 |
| academic_book_level | 88 |
| academic_unit | 150 |
| academic_lesson | 900 |
| academic_skill | 11 |
| academic_learning_objective | 0 (SOURCE_DATA_REQUIRED — deferred) |
| academic_assessment_section | 20 |
| academic_assessment_plan | 31 |
| academic_assessment_mapping | 124 |

- **Idempotency:** a 2nd seed run produced identical counts (12/12/88/150/900/11/0/20/31/124).
- **Tenant/school parity:** `school_id IS DISTINCT FROM tenant_id` = 0 on every table (all rows scoped to `EDU001`).
- **Tenant isolation** is additionally proven by `test_tenant_isolation` (separate tenant-A / tenant-B fixtures, no leakage).

---

## 4. Quality gate

- **ruff:** clean on all new files.
- **mypy:** no issues (8 source files).
- **Framework independence:** the domain `repositories.py` was moved to be
  framework-free (abstract `ABC` contracts); the concrete `SqlAlchemy*`
  repositories live in `infrastructure` and implement them (matching the
  Books / Document-Engine convention). `tests/domains/shared/test_framework_independence.py` passes.
- **Full backend regression:** `3071 passed, 4 skipped, 0 failed` (was `3070 passed, 1 failed` before the repo-refactor fix).
- **Migration single-head:** `alembic heads` → `s2a1b2c3d4e5` only. The stale
  `test_books_migration_is_the_single_head` assertion was updated to the true head.

### Bugs caught and fixed during execution
1. `AgeGroup.create` and five other factories did not accept the full provenance
   set returned by the seed's `_prov()` helper → extended all factories to match
   `MasLevel.create`.
2. Duplicate `confidence`/`owner_supplied` kwargs at two seed call sites
   (`_book_level_mapping`, `_unit_id`) → removed the redundant explicit args.
3. `academic_assessment_mapping` is a link table; provenance columns were dropped
   from it (both `tables.py` and the migration) so its NOT-NULL constraint no
   longer fires on insert.
4. `display_order=mas_level_id` passed a **UUID into an INTEGER column** → now
   passes the MAS level number (`display_order=mas_number`).
5. Domain `repositories.py` held concrete SQLAlchemy classes (failed the
   framework-independence test) → split into framework-free contracts + infra impls.

---

## 5. Constraints honored

- ✅ **No MAS import** — only the idempotent foundation seed runs.
- ✅ **No new schema concept** — all tables follow existing Books-domain conventions.
- ✅ **No CEFR↔numeric equivalence** — CEFR is only a publisher token; no equivalence column (R7).
- ✅ **No Government Grade inference** — Ages are `academic_age_group` (OPEN, `SOURCE_DATA_REQUIRED`), kept separate from `students.age` / `levels`.
- ✅ **No Segment inference** — not introduced.
- ✅ **No permissions / RBAC changes.**
- ✅ **No frontend changes.**
- ✅ **No commit** — changes are staged-in-working-tree only; STOP here.

## 6. Deliberately deferred (SOURCE_DATA_REQUIRED / OPEN)

- `academic_learning_objective` seeded **0** rows — descriptions require source review.
- `academic_age_group` = OPEN + `SOURCE_DATA_REQUIRED` — recommended ages not asserted.
- Édito / Les Loustics / Imagine: unit/lesson counts are **unknown**, so no units
  or lessons are seeded for them (only book + MAS-Level mappings); F&F & Beehive
  get units+lessons because their counts are known and owner-supplied.
- Unit/Lesson `title` left null where source-derived (SOURCE_DATA_REQUIRED).

## 7. STOP

Execution is complete and verified. No commit, no frontend, no RBAC, no MAS
import. Awaiting GO — EXECUTE — for the next act (e.g., real MAS workbook import,
learning-objective authoring, or API surface).
