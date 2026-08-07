# Classes — Business Discovery

| | |
|---|---|
| **Program** | BC Modernization Program · BCMP-012 Phase 0 |
| **Target** | Classes bounded context |
| **Authority** | BCMP Constitution v1.0 (FROZEN) · Architecture History (OFFICIAL) · ADR-028 §1 (leaf ranked last) · ADR-038 R-3 (Academic Years close-guard consumer) |
| **Mode** | **READ ONLY** — business discovery only; zero design, zero architecture |
| **Date** | 2026-08-06 |

---

## 1. Business meaning of "Class"

The live catalog defines **Class** as a *school-scoped, program-scoped, academic-year-scoped organizational bucket with a code, a name, an optional description, a capacity and a display order, and an active flag*.

Evidence E-1 (live PG, `public.classes`, 14 columns, **0 rows**):

| Column | Type | Nullable | Business reading |
|---|---|---|---|
| `id` | varchar(36) | NOT NULL (PK) | internal identity |
| `school_id` | varchar(36) | NOT NULL | **tenant (school)** — FK → schools |
| `program_id` | varchar(36) | NOT NULL | the Class belongs to a Program — FK → programs |
| `academic_year_id` | varchar(36) | NOT NULL | the Class exists for one Academic Year — FK → academic_years |
| `code` | varchar(20) | NOT NULL | short machine code — unique per school |
| `name` | varchar(100) | NOT NULL | display name |
| `description` | varchar(255) | NULL | free text |
| `capacity` | integer | NOT NULL | bounding figure (default 30 in the API contract) |
| `display_order` | integer | NOT NULL | presentation order (default 1) |
| `is_active` | boolean | NOT NULL | active flag (default true) |
| `created_at / created_by / updated_at / updated_by` | | | audit |

There is **no** `tenant_id` mirror (additive target, ADR-027/ADR-028), **no** `version` token (P4 target), **no** status enum (only the boolean), **no** room/schedule/timetable/teacher columns.

Business statement: *A Class is a named, coded bucket that a school opens per program per academic year to hold students/bound a teaching cohort at a given capacity.*

## 2. Business lifecycle

Observed from the legacy runtime (Evidence E-4 — `app/services/class_service.py`):

1. **Create** — a Class is created with a program + academic year (both must exist **in the same school**) and a code (must be **unique within the school**, else 409).
2. **Read/List** — Class is viewed/list by school.
3. **Update** — partial update: code (self-excluding uniqueness), name, description, capacity, display_order, is_active, and re-pointing to a different program / academic year (existence re-probed).
4. **Deactivate / reactivate** — flip `is_active` via the same update path (no sub-workflow, no guard machinery anywhere).
5. **Delete** — **hard-delete exists** in the legacy runtime (E-4 — `delete_class`; route DEP 204) — the modern program's R-1 pattern (delete rejected → soft-terminal) has **not** been applied to Classes yet; this is the single largest legacy-behavior divergence still live.

There is **no status machine** beyond the boolean.

## 3. Business ownership

- **Owner** = the school (every column scoped by `school_id`; every modernized query path starts from the tenant).
- **Referenced objects** = program (existence contract), academic year (existence contract).
- **Current writer** = the legacy `ClassService` (single writer today).
- **Dependency on Classes from others** = **NONE** (see BOUNDARY_DISCOVERY.md → nothing references classes).

## 4. Business actors

| Actor | classes codes (seed, E-6) | Reading |
|---|---|---|
| super_admin | — (informational list does not include classes; BR-AUTHZ-07 bypass) | platform admin |
| School Admin | `classes.view` `classes.create` `classes.update` `classes.delete` | **admin-only full surface** — creates/manages/deletes classes |
| Teacher | — (no classes codes) | no class administration — teachers target students + attendance only |

*A Class is an administrative construct; teaching codified by teachers.md never touches classes.*

## 5. Business terminology

| Term (as used by the system) | Meaning |
|---|---|
| Class | the bucket (id/code/name/description) |
| capacity | nominal bound of the cohort (≥1) |
| display_order | ordering within listings |
| is_active | enable/disable — the only lifecycle signal |
| program | owning Program (identity anchor) |
| academic year | the year the Class belongs to (identity anchor) |

Not in the catalog (absent — verified): room, timetable, schedule, grade level, division/stream, teacher assignment, curriculum, term, shift.

## 6. Business processes

Current processes (evidence: the ClassService routes, E-4/E-12):

1. **Provision** (create): School Admin picks program + academic year, chooses a unique code, names the class — creates it. Program/year existence in same school is enforced before insert.
2. **Revision** (update): rename/re-code/re-point change (capacity, order, active) — code uniqueness re-checked.
3. **Deactivation** (update is_active=false): currently the recommended way to "make inactive", co-existing with
4. **Deletion** (DELETE route): hard removal — **no constraint blocks it today** because nothing references classes (E-2), but the pattern is contrary to R-1 of every ratified ADR since ADR-036.

## 7. Business rules (as encoded)

| # | Rule | Enforced | Evidence |
|---|---|---|---|
| R-01 | Class code unique within school | app-level 409 + DB `uq_class_code_per_school` | E-1, E-4 |
| R-02 | program_id must exist in same school | app probe (`Program not found.` ValueError) | E-4 |
| R-03 | academic_year_id must exist in same school | app probe (`Academic year not found.` ValueError) | E-4 |
| R-04 | capacity ≥ 1 (schema ge=1, default 30) | schema boundary only | E-5 |
| R-05 | display_order ≥ 1 (default 1) | schema boundary only | E-5 |
| R-06 | is_active boolean on/off | attribute | E-1 |
| R-07 | delete = hard physical removal | route DEP 204 | E-3, E-4 |

**Missing rules** (not encoded anywhere): no enforcement that a Class cannot be deleted after children exist (no children exist today — E-2); no rule that capacity must reflect any count; no rule that the academic year is active; no rule that Class belongs to a current year; no ordering/overlap rules for display_order.

## 8. Business policies

- **Single writer per school** — the ClassService.goal; there is no parallel writer.
- **Hard delete permitted today** — the only R-1-divergent point when compared with the ratified program (delete replaced everywhere else).
- **No consent/guard at deactivation** — today's close path requires nothing (0 consuming rows make it *accidentally* safe).

## 9. Repository evidence index

| # | Evidence | Where |
|---|---|---|
| E-1 | live `classes` DDL + unique + FKs + 0 rows | psql `\d classes` |
| E-2 | 0 FK children + 0 `class_id`/`%class%` columns schema-wide | PG catalogs |
| E-3 | OpenAPI 85 paths / 115 methods; `/classes` methods (DEP present) | openapi.json measure |
| E-4 | `class_service.py` read (create/update/delete logic) | app/services/class_service.py |
| E-5 | `class_schema.py` boundary (capacity ge=1 default 30; display_order ge=1) | app/schemas/class_schema.py |
| E-6 | seed role/permission matrix (School Admin classes 4 codes; Teacher none) | scripts/seed_identity_roles.py |
| E-7 | test absence: no `test_classes*`; tests/services empty | tests/ tree |
| E-8 | alembic versions: `classes` table only in `ff5db1e83255` (initial); no class migration | alembic/versions grep |
| E-9 | class source files untouched since `c5cf391` (zero do working-tree diff) | git log + status |
| E-10 | modern BC catalogs (no class refs): `groups` cols / `learning_sessions` cols | live PG |
| E-11 | AC-close-guard consumer probe vs classes (NDCount school_id==tenant) | academic_year_repository.py |
| E-12 | mount: `classes_router` live in main.py; only legacy service/router of its kind still live | app/main.py |

---

## 10. Certification (of this discovery)

The evidence inventory above was produced **from live repository state at HEAD `03d2c2f`** with the working tree in the BCMP-011-IMPLEMENTED state (zero class-file diffs, E-9). All tables/columns/roles/methods verified live; no assertion taken from memory; no design, architecture, or planning decisions implied.

**✓ BCMP-012 Discovery COMPLETE** (Classes business meaning, lifecycle, ownership, actors, terminology, processes, rules-scanned, policies, dependencies, invariants — none invented).