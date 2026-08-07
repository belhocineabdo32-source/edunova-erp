# Classes — Discovery Traceability

| | |
|---|---|
| **Program** | BCMP-012 Phase 0 (READ ONLY) |
| **Date** | 2026-08-06 |
| **Purpose** | Every discovery conclusion is traceable to repository evidence; every evidence item is reproducible. |

---

## 1. Evidence inventory

| ID | Source (file / command) | Observed result |
|---|---|---|
| E-1 | `psql -d edunova -c '\d classes'` | 14 columns; PK `classes_pkey`; `uq_class_code_per_school` UNIQUE(school_id, code); indexes ix_school/program/academic_year; FKs school/program/academic_year (all NOT NULL); **no** tenant_id/version; 0 rows |
| E-2 | PG catalogs: `pg_constraint WHERE confrelid='classes'` ; `information_schema.columns WHERE column_name LIKE '%class%' OR '%class_id%'` (public schema) | **0 FK constraints** referencing classes; **0 columns** `class_id`; only `learning_sessions.room` matches `%room%` (free text) |
| E-3 | live `openapi.json` measure (TestClient, real app) | 85 paths / 115 methods total; `/classes` = [get, post]; `/classes/{class_id}` = [get, put, **delete**]; `ClassResponse` props = id, school_id, program_id, academic_year_id, code, name, description, capacity, display_order, is_active |
| E-4 | read `app/services/class_service.py` (189 LOC) | create probes program + year in same school (`ValueError`s); code uniqueness → `ClassAlreadyExistsException` (409); update re-probes + self-excluding code check; `delete_class` hard-deletes (no guard) |
| E-5 | read `app/schemas/class_schema.py` (35 LOC) | `ClassBase` code ≤20, name ≤100, capacity `ge=1` default 30, display_order `ge=1` default 1, is_active default True; `ClassCreate` adds program_id/academic_year_id required; `ClassUpdate` all optional |
| E-6 | read `scripts/seed_identity_roles.py` | School Admin block lines 93–96: `classes.view/create/update/delete`; Teacher block (lines 144–158): **no classes codes**; super_admin informational list: **no classes codes** (BR-AUTHZ-07 bypass) |
| E-7 | `find tests -type d` + `grep -rln "classes" tests/` | **no** `tests/api/business/test_classes_api.py`, **no** tests/domains/application/infrastructure classes package; `tests/services/` empty; `tests/repositories/` has only group+level; classes covered only by F3 row in `test_business_authorization.py` (lines 369, 406) |
| E-8 | `grep -rln '"classes"' alembic/versions/*.py` | `classes` table defined only in `ff5db1e83255_initial_edunova_schema.py`; the BCMP-011 migration `f6b1a2c3d4e5` references classes only in the close-guard context; **no migration has ever touched classes** |
| E-9 | `git log --oneline -- backend/app/services/class_service.py` + `git status --short -- <class files>` | last touch `c5cf391` (ID-008A era) / `7727b63` (Core v1.0); **zero working-tree diffs** — Classes runtime pristine across BCMP-001…011 |
| E-10 | live PG: `information_schema.columns` for `groups`, `learning_sessions`; `%room%` probe | `groups` = id, school_id, subject_id, program_id, level_id, code, name, branch, min_capacity, max_capacity, status, is_active, audit, version, tenant_id — **no class_id**; `learning_sessions` = id, school_id, group_id, starts_at, duration_minutes, **room**, lesson, homework, notes, audit, version, tenant_id — **no class_id** |
| E-11 | read `app/infrastructure/persistence/academic_year/academic_year_repository.py` (`count_references`, lines 145–162) | raw COUNT over legacy `Class.__table__` scoped `school_id == tenant_id AND academic_year_id == id` — ADR-038 R-3 close-guard; read-only probe |
| E-12 | `grep include_router app/main.py` + `ls app/services app/api/v1` | `classes_router` mounted (main.py line 66); legacy service layer still live for classes/programs/levels/groups/teachers/attendance |

## 2. Conclusion → Evidence map

| Conclusion | Primary evidence |
|---|---|
| Class = school×program×year bucket with code/name/capacity/order/active | E-1, E-5 |
| Lifecycle = create/read/update/deactivate/hard-delete (no status machine) | E-1, E-4 |
| Code unique per school (dual: app 409 + DB unique pre-existing) | E-1, E-4 |
| Owner = school (tenant); single writer = legacy ClassService | E-1, E-4 |
| Actors = School Admin only (Teacher none; super_admin bypass) | E-6 |
| Zero consumers; pure leaf in FK graph; zero `class_id` schema-wide | E-2, E-10 |
| Academic Years close-guard is the only modernized-BC touch (read-only) | E-11 |
| Legacy DELETE + `classes.delete` still live (last untouched R-1 point) | E-3, E-4, E-6 |
| Zero dedicated tests for the Classes surface | E-7 |
| No migration ever touched classes (no tenant/version) | E-8, E-1 |
| Classes runtime untouched across the whole BCMP era | E-9 |
| Both legacy readers (program_repository, academic_year_repository) live only for class_service + siblings | E-4, E-12, E-11 |

## 3. Reproducibility

Every command used for E-1…E-12 was executed live during this discovery on
2026-08-06 at HEAD `03d2c2f` against dev PG `edunova` (read-only), the live
FastAPI app, the source tree, and git. No mutations were performed.

## 4. Compliance with the BCMP Constitution (Phase 0)

- READ ONLY: no code/schema/migration/test/commit changes — ✅
- Business language, technology-independent wording — ✅
- No design, no DDD modelling, no API/repo/migration proposals (the decision
  matrix records *comparisons* only, per mandate) — ✅
- Every conclusion grounded in evidence E-1…E-12 — ✅