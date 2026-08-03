# BCMP-004 — Program Domain Modernization: Implementation Report

- **Sprint**: BCMP-004 (implementation per ADR-031 — Program Domain Modernization)
- **Status**: IMPLEMENTED — awaiting BCMP-004R independent certification review
- **ADR**: [ADR-031-program-domain-modernization](../docs/architecture/adr/ADR-031-program-domain-modernization.md) (FROZEN)
- **Discovery**: [BCMP-004_DISCOVERY_REPORT.md](BCMP-004_DISCOVERY_REPORT.md) (STOP GATE HIT — CRITICAL R-1/R-2)
- **Date**: 2026-08-03
- **Head revision**: `6c3e8f2a91b4` (bcmp004_program_modernization)

---

## 1. Executive Summary

BCMP-004 retires the fictional academic Program island and rebuilds the
Program + Level aggregates anchored to the live production tables
(`programs` 11 cols → 13, `levels` 12 cols → 14 — additive only, per ADR-031
§7). The legacy HTTP surface (10 endpoints, `programs.*`/`levels.*`
permissions, schemas, error contracts) is preserved verbatim: the routers now
execute DDD command/query handlers instead of the legacy services (which are
retained additively, single-writer until cut-over).

| Metric | Value |
|---|---|
| Tests (final) | **2,438 passed, 0 failures** |
| Baseline formula (ADR-031) | 2,423 − 101 − 4 − 29 + F(21) + N(128) = **2,438** ✓ |
| New tests (N) | 128 (27 domain + 31 infra + 25 application + 18 programs API + 19 levels API + 8 read-repository contracts) — **N ≥ 88 ✓** |
| Migration | `6c3e8f2a91b4` additive; sqlite roundtrip 13→11→13 / 14→12→14 ✓ |
| OpenAPI | **61 paths unchanged** (no additive endpoints) |
| Live PG | applied; backfill mismatches 0; zero-translation verified; version guard + delete guard verified live |
| Island | fully retired — zero imports of `app/domains/academic/` remain |

## 2. Phase 1 — Island Retirement (ADR-031 §9)

### 2.1 Retired packages (zero-consumer audits performed before each removal)

| Retired path | Files | Evidence of zero consumers |
|---|---|---|
| `app/domains/academic/` | 29 | no imports from `app/` after router rewrite; test suite green at each step |
| `app/application/program/` | — | `app/application/__init__.py` program-export block stripped |
| `app/infrastructure/persistence/program/` | — | no imports; new package replaces it |
| island tests (domain/application/infrastructure) | 101 | deleted in one commit-step; suite re-run |
| `test_read_repository.py` island contract | 4 | removed; re-added after rebuild (+8) |

### 2.2 Test retirement & baseline reconciliation

- BCMP-003 certified state: **2,423**
- Retirement step: 2,423 − 101 (island tests) − 4 (read_repository contract)
  − 29 (framework independence files) = **2,289** — verified by full-suite run
  immediately after Phase 1 (exact ADR-031 arithmetic).

## 3. Phase 2 — Additive Migration (ADR-031 §7)

`alembic/versions/6c3e8f2a91b4_program_modernization.py`
(down_revision `1f2e9a40c5d1` — single head):

| Operation | programs | levels |
|---|---|---|
| add column `version` INTEGER NOT NULL server_default '1' | ✓ | ✓ |
| add column `tenant_id` VARCHAR(36) NOT NULL, backfill `school_id` (server_default `''` retained — BCMP-002/003 parity; verified on live PG) | ✓ | ✓ |
| index `ix_<table>_tenant_id` | ✓ | ✓ |
| downgrade drops exactly those (index → column) | ✓ | ✓ |

No enums, no new FKs, no new unique constraints, no table rewrites.

**Verification**
- Applied to dev PostgreSQL: 0 backfill mismatches (`tenant_id IS DISTINCT
  FROM school_id` → 0 rows on both tables), existing 1 program + 1 level rows
  preserved, alembic single head.
- SQLite roundtrip (temp `.db`): upgrade → columns 13/14 with both indexes →
  downgrade → 11/12 → re-upgrade → 13/14 ✓.

## 4. Phase 3 — Domain Layer (`app/domains/program/`)

### 4.1 Aggregates (ADR-031 §4.2/§4.3)

- **Program** (1:1 with `programs`): `tenant_id`, `code` (ProgramCode ≤20,
  non-empty), `name`, `description|None`, `display_order`, `is_active`
  (**boolean only — NO status enum, no transitions**), timestamps, audit
  columns, `version` (ConcurrencyToken).
- **Level** (1:1 with `levels`): same + `program_id`; code unique per program
  (`uq_level_code_per_program`).
- `apply_update(details)` — `_MUTABLE_DETAILS` whitelist; version guard via
  `_base_version`; unknown/forbidden fields (`status`, `sequence_number`) →
  `Invalid*ConfigurationError`. `mark_deleted()` — no state restriction
  (lifecycle-free by contract).
- `LevelId` defined locally; `ProgramId` reused from the Shared Kernel —
  **zero Shared Kernel changes**.

### 4.2 Events (6, ADR-031 §6)

`ProgramCreated/Updated/Deleted` + `LevelCreated/Updated/Deleted` — all carry
`tenant_id`; Level events additionally carry `program_id`. All subclass
`DomainEvent`. No `Activate/Archive/RestoreProgram`, no `PromotionPolicy`,
no `AcademicDomainService` (vocabulary freeze).

### 4.3 Exceptions

`InvalidProgramConfigurationError` / `InvalidLevelConfigurationError`
(domain) + `ConflictError` (Shared Kernel, raised by persistence guards).

### 4.4 Domain tests (27)

Creation defaults/events/explicit-id, code VO policy (empty/21 chars),
update surface (detail fields, code change, no-op no-version, unknown-field
rejection, boolean-only state), delete event, vocabulary-freeze assertions
(no `status`, no `sequence_number`).

## 5. Phase 4 — Infrastructure (`app/infrastructure/persistence/program/`)

- **`program_table.py` / `level_table.py`** — production column shapes
  (13/14 cols incl. additive `tenant_id` + `version`), production constraint
  names (`uq_program_code_per_school`, `uq_level_code_per_program`).
- **Mappers** — zero-translation (school_id ⇔ tenant_id 1:1, ADR-027);
  **restore BOTH `_version` AND `_base_version`** (BCMP-002 precedent).
- **`SqlAlchemyProgramRepository`** / **`SqlAlchemyLevelRepository`** —
  commit-free (UoW-owned), tenant-scoped (`_scoped()`), version-guarded
  (`UPDATE … WHERE version = _base_version` → `ConflictError` → 409),
  delete-guarded (Program: `levels`/`enrollments`/`groups`; Level:
  `enrollments`/`groups` → `ConflictError` → 409 — R-3), code-uniqueness
  checks tenant/program-scoped. Unscoped writes (`add/update/remove` without
  tenant) raise `ValueError` (programmer error).
- **Legacy ORM models** `app/models/program.py` + `app/models/level.py`
  **retained additively** — added exactly the two ADR-031 columns
  (`tenant_id`, `version`) so the legacy model remains a single-writer
  read/backfill path and test substrate matches production (group precedent,
  ADR-030).

### Infrastructure tests (31)

Roundtrip + mapper `_version`/`_base_version` restore, tenant-scoped reads,
unscoped-write refusal, list ordering, `get_by_code`/`exists_code`
scoping, stale-version ConflictError (both aggregates), base-version
advance, delete guards (level/enrollment/group reference matrix on both
aggregates), cross-tenant invisibility.

## 6. Phase 5 — Application Layer (`app/application/program/`)

- **Commands (6)**: Create/Update/DeleteProgram + Create/Update/DeleteLevel
  (frozen dataclasses, subclasses of `Command`).
- **Queries (4)**: GetProgramById, ListPrograms, GetLevelById, ListLevels
  (subclasses of `Query`).
- **Handlers (10)**: result-type handlers with error codes
  `NOT_FOUND` / `CONFLICT` / `VALIDATION` / `UNKNOWN`.
- **Validators**:
  - `_ProgramReferenceValidator` — per-tenant code uniqueness on
    create/update (exclude-self on update).
  - `_LevelReferenceValidator` — parent program must exist in the **same
    tenant** (legacy `LevelService._get_program` parity; read-only legacy
    `ProgramRepository`; BCMP-003 `_ReferenceValidator` precedent).
- Events published post-commit via `InMemoryEventPublisher`.

### Application tests (25)

Create/dup-conflict/cross-tenant-same-code, update details + version,
duplicate-code conflict, unknown-field VALIDATION, NOT_FOUND, delete,
level parent existence (missing / other-tenant → VALIDATION), per-program
duplicate, reparent success/ghost, tenant-scoped list isolation.

## 7. Phase 6 — API Cut-Over (`app/api/v1/programs.py` + `levels.py`)

### 7.1 Authorization matrix (every endpoint permission-gated + tenant-scoped)

| Endpoint | Permission | Tenant scope | Cross-tenant | NotFound |
|---|---|---|---|---|
| GET /programs | `programs.view` | list by tenant | n/a | n/a |
| GET /programs/{id} | `programs.view` | repo tenant | 403 (ownership probe) | 404 |
| POST /programs | `programs.create` | command tenant | n/a | n/a |
| PUT /programs/{id} | `programs.update` | repo tenant | 403 | 404 |
| DELETE /programs/{id} | `programs.delete` | repo tenant + R-3 guard | 403 | 404 |
| GET /levels | `levels.view` | list by tenant | n/a | n/a |
| GET /levels/{id} | `levels.view` | repo tenant | 403 | 404 |
| POST /levels | `levels.create` | command tenant + parent check | n/a | n/a |
| PUT /levels/{id} | `levels.update` | repo tenant + parent check | 403 | 404 |
| DELETE /levels/{id} | `levels.delete` | repo tenant + R-3 guard | 403 | 404 |

### 7.2 Error mapping

| Failure / exception | HTTP |
|---|---|
| NOT_FOUND | 404 (`{"code":"HTTP_ERROR","message":…}` app-wide envelope; legacy routers keep legacy detail semantics via `message`) |
| CONFLICT (duplicate code, delete guard, version conflict) | 409 |
| VALIDATION (unknown field, bad VO, parent-program missing/other-tenant) | 400 |
| ConflictError (repository guard) | 409 |
| Permission / cross-tenant | 403 (ForbiddenHTTP) |
| Unauthenticated | 401 |

### 7.3 Legacy surface parity (verbatim per ADR-031 §5/§10)

- URLs and HTTP verbs unchanged (no additive endpoints — OpenAPI stays 61).
- Request/response schemas unchanged (`app/schemas/program.py`,
  `app/schemas/level.py`) — **no version field exposed**, `school_id`
  mirrors `tenant_id` (zero translation).
- Permission model unchanged (`programs.*`, `levels.*` — ID-008A covered in
  `test_business_authorization.py`).
- Legacy `ProgramService` / `LevelService` retained additively — now
  unreachable from the API (single-writer discipline until cut-over;
  ADR-010 §10).

### API tests (37 = 18 programs + 19 levels)

Auth gates (401/403 ×4 per resource), CRUD parity, `is_active` boolean
toggle via PUT, duplicate-code 409 (+update), parent-missing 400, delete
204 → 404, delete-guard 409 (levels ref, enrollments ref), cross-tenant
403 (get/list/delete) + cross-tenant parent 400, same-code-different-tenant
201, unknown id 404.

## 8. Quality Gates (G1–G8)

| Gate | Result |
|---|---|
| Full suite | **2,438 passed / 0 failed** (65 warnings pre-existing, httpx deprecation only) |
| ruff (app/) | clean after BCMP-004A corrective (E741 `ListLevelsHandler` surfaced at BCMP-004R — F-1; resolved by rename — see `BCMP-004A_CORRECTIVE_REPORT.md`) |
| mypy (app/) | clean (653 files) |
| compileall | clean |
| alembic | single head `6c3e8f2a91b4`; sqlite roundtrip ✓ |
| OpenAPI inventory | 61 paths, unchanged vs BCMP-003 cert state |
| configure_mappers | OK |
| Live-PG smoke | additive columns present; backfill mismatches 0; DDD roundtrip; zero-translation; version guard ConflictError; delete guard (program referenced by level → ConflictError); cleanup verified (no residue) |
| G5 arithmetic | 2,289 + 21 + 128 = **2,438** ✓ |
| Island | no `app/domains/academic/` imports remain anywhere |

## 9. Compliance Traceability (ADR-031 §13)

| ADR-031 clause | Implementation |
|---|---|
| §4.2/§4.3 aggregates 1:1 | Program/Level entities mirror live tables exactly |
| §5 lifecycle boolean | `is_active` only; no status enum anywhere |
| §5 invariants | per-tenant program code; per-program level code; parent same-tenant; version guard; delete guard |
| §6 events (6, tenant_id) | all 6 implemented, Level events carry program_id |
| §7 additive migration | `6c3e8f2a91b4` — version + tenant_id + ix only |
| §8 ACL | **No** — zero-translation mapper (ADR-027) |
| §9 retirement | island removed; 101 tests + 4 contracts + 29 framework files retired |
| §10 legacy retention | models/services/repositories retained additively; routers cut over |
| §11 vocabulary freeze | no forbidden term reintroduced (tests assert absence) |
| OpenAPI parity | 61 paths; no additive endpoints |

## 10. Certification Evidence (for BCMP-004R independent review)

The reviewer should re-execute, from live source at HEAD:

```
pytest tests/domains/program tests/infrastructure/program \
       tests/application/program tests/api/business/test_programs_api.py \
       tests/api/business/test_levels_api.py tests/domains/shared
ruff check app/ && mypy app/ && python -m compileall -q app/ tests/
alembic heads   # expect single head 6c3e8f2a91b4
grep -rn "domains.academic" app/   # expect nothing
```

Baseline reconciliation (G5): 2,423 (BCMP-003 cert) − 101 − 4 − 29 = 2,289
(retirement, verified) + 21 (new domain framework files) + 128 (new tests)
= **2,438** — exact.

**Known residuals for BCMP-004R scrutiny**
- `F-07` tracked test-lint exceptions: none introduced by this sprint.
  Correction (BCMP-004R F-1): one app/-gate ruff item (E741 `for l in
  levels` in `ListLevelsHandler`) remained at BCMP-004R — resolved by
  BCMP-004A (F-1: variable renamed to `lvl`; `ruff check app/` green).
- Legacy `ProgramService`/`LevelService` and `app/repositories/program_repository.py`
  remain (zero API consumers post cut-over) — intentional per ADR-031 §10;
  retirement is a future cut-over task, not this sprint's scope.
- `reference/` dangling docs and `PROJECT` file cleanup remain tracked
  (#C-chore-003-not-disclosed) — untouched by BCMP-004.
