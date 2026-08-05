# BCMP-009 — Subjects Domain Modernization: Implementation Report

| | |
|---|---|
| **Sprint** | BCMP-009 (Subjects BC) |
| **Governance** | ADR-036 (APPROVED — FROZEN); `verification/BCMP-009_DISCOVERY_REPORT.md` (STOP GATE hit → ADR required; GO GATE met) |
| **Status** | **IMPLEMENTATION COMPLETE — READY FOR BCMP-009R** |
| **Branch** | `chore/tech-003-repository-hygiene` |
| **Baseline** | 2,020 passed / 0 failed (HEAD `85cc9cb` — BCMP-008 certified) |
| **Final** | **2,097 passed / 0 failed** (post-implementation, +77 exact) |
| **Commit** | none (implementation uncommitted — Stage-7 two-commit precedent pending review) |

---

## 1. Executive Summary

BCMP-009 executed the Subjects Domain Modernization **exactly per ADR-036**:
the dead legacy Subjects runtime was retired (`app/api/v1/subjects.py` —
authored at ID-008A (`c5cf391`) but **never mounted**; `app/services/subject_service.py`;
legacy `app/schemas/subject.py` replaced by the ratified schema file), and the
sanctioned **Subjects BC** was built directly on the live production
`subjects` table with an additive-only migration
(`d7a1b2c3e4f5`: `tenant_id` + `version`, backfilled from `school_id`, one
tenant index; **no new tables, enums, FKs, unique changes or drops**).

The ratified vertical follows the nine previously certified BC patterns
(BCMP-001..008): tenant-by-construction `Subject` aggregate (created
**is_active=true** — legacy production truth; lifecycle = `is_active` boolean
ONLY — no status machine, ADR-036 R-6), zero-translation mappers writing
**both** `school_id` and `tenant_id` from the aggregate tenant (ADR-027),
tenant-scoped commit-free version-guarded repository (`ConflictError` on stale
UPDATE), 2 ratified commands + 2 ratified queries, the **deactivate-guard**
(ADR-036 R-3/R-4 — raw COUNT probe over non-terminal enrollments + any group →
ConflictError → 409), 4 permission-gated endpoints (list/get/create/update —
**NO DELETE**, ADR-036 R-1), post-commit event publication (4-event frozen
catalog: SubjectCreated / SubjectUpdated / SubjectDeactivated /
SubjectActivated — tenant_id mandatory, catalog-only, zero subscribers
verified), and the ratified seed family `subjects.view/create/update`
(super_admin + School Admin; `subjects.delete` de-scoped).

**Frozen legacy readers preserved** (ADR-036 R-4): `app/repositories/subject_repository.py`
(imported by the certified Group BC — `app/api/v1/groups.py` +
`app/application/group/handlers.py`, ADR-030 §4 invariant 3) and
`app/exceptions/subjects.py` (imported by the retained legacy
`app/services/group_service.py`). `app/models/subject.py` stays on
`Base.metadata` as the catalog with the additive columns and **cascades
removed** (ADR-036 R-2). SQLite API-test parity is preserved (subjects ORM
model + infra core table both mirror the live PG shape).

**Empirical reconciliations documented** (both verified live): OpenAPI counts
**85 paths / 117 methods** — the pre-implementation ADR-036 §14 estimate of
"84 paths" counted the 2 new unique paths as one; actual arithmetic is
`+2` unique paths (`/subjects`, `/subjects/{id}`) and `+4` methods (see §10).
Dev DB seed: `scripts/seed_identity_roles.py` updated but the live dev DB is
**not re-seeded** — recorded as INFO (BCMP-008 precedent; the production
`identity_role_permissions` family stays 4-code until the sanctioned seed run,
see §11).

---

## 2. Governance Scope — nothing beyond ADR-036

| Ratified (ADR-036) | Implemented |
|---|---|
| Catalog = live `subjects` verbatim (13 cols; is_active boolean) | ✓ 1:1 core table + ORM model + aggregate (no invented columns) |
| Lifecycle = `is_active` only; delete rejected | ✓ deactivate/activate edges only; **no DELETE route, no delete code** |
| R-2 ORM cascades removed | ✓ `cascade="all, delete-orphan"` removed from `Subject.groups/enrollments` (back_populates intact) |
| R-3 deactivate-guard 409 | ✓ `count_references` probe → handler ConflictError 409 (tested at all 3 layers) |
| R-4 reference-only anchor | ✓ Enrollment/Group untouched (zero certified-code changes); frozen legacy `SubjectRepository` retained read-only |
| R-5 additive tenant_id + version + index | ✓ migration `d7a1b2c3e4f5`, single head, backfill `school_id`, `ix_subjects_tenant_id` |
| R-6 is_active legacy-parity | ✓ no status machine, no enum (boolean column; PG untouched) |
| R-7 seed family super_admin + School Admin | ✓ script updated (3 codes, delete removed); dev DB seed run deferred → INFO (§11) |
| R-8/R-9 out of scope | ✓ no `AcademicYear` entity, no identity legacy table changes |
| 4 v1 events (tenant_id, post-commit) | ✓ SubjectCreated/Updated/Deactivated/Activated |
| Certified repo standards | ✓ scoped / commit-free / ConflictError / single-writer / zero-translation |
| D1 — NO ACL | ✓ is_active/uniqueness carry zero semantic divergence; no ACL artifact |
| Rejected vocabulary (course/curriculum/subject-category/discipline/module/subject-type) | ✓ absent from schemas/domain/API (extra="forbid" rejects unratified payload fields) |

**No redesign, no reinterpretation, no invented concepts.** The single
empirical deviation from ADR-036's *estimates* (not decisions) is the OpenAPI
path arithmetic — reconciled at §10 without touching the frozen ADR.

---

## 3. Phase 1 — Legacy Subjects runtime retired

| Artifact | Disposition | Evidence |
|---|---|---|
| `app/api/v1/subjects.py` | REPLACED by ratified router (same path, new surface) | `git status` M; never mounted at HEAD (main.py had no subjects include) |
| `app/services/subject_service.py` | **DELETED** | `git status` D; 0 importers (`grep subject_service app tests` → none) |
| `app/schemas/subject.py` | REPLACED by ratified schemas (`extra="forbid"`) | only importer = ratified router |
| `app/repositories/subject_repository.py` | **RETAINED FROZEN** (ADR-036 R-4) | live importers: `app/api/v1/groups.py`, `app/application/group/handlers.py` (Group BC invariant-3 reader) |
| `app/exceptions/subjects.py` | **RETAINED FROZEN** | live importer: `app/services/group_service.py` (retained legacy service) |
| `app/models/subject.py` | **KEPT** as catalog on `Base.metadata` | additive columns + cascade removal (ADR-036 R-2); sqlite test parity |

Frozen-import sanity: `from app.repositories.subject_repository import
SubjectRepository` / `from app.exceptions.subjects import SubjectInUseException`
/ `from app.services.group_service import GroupService` all resolve and the
full test suite passes with them in place.

---

## 4. Phase 2 — Additive migration (ADR-036 R-5 / §8)

`alembic/versions/d7a1b2c3e4f5_bcmp009_subject_modernization.py`

- `version` INTEGER NOT NULL server_default `1` (ConcurrencyToken, ADR-028 P4)
- `tenant_id` STRING(36) NOT NULL server_default `''`, **backfilled**
  `UPDATE subjects SET tenant_id = school_id WHERE tenant_id = ''` (ADR-027:
  school_id IS tenant_id)
- `ix_subjects_tenant_id` (repository tenant scoping)
- downgrade drops exactly those three additions
- `down_revision = c9d4e5f6a7b8` → **single head `d7a1b2c3e4f5`**

**Live evidence (dev PG, `edunova` @ :5433):** `alembic upgrade head` applied
(`Running upgrade c9d4e5f6a7b8 -> d7a1b2c3e4f5`); `alembic current` == head;
`information_schema.columns` shows `tenant_id` + `version` on `subjects`;
`pg_indexes` shows `ix_subjects_tenant_id` alongside the legacy
`ix_subjects_school_id`; `subjects` = **0 rows** (dev DB untouched by the
migration). Unique constraints (`uq_subject_code_per_school`,
`uq_subject_name_per_school`) and FK `subjects_school_id_fkey` verified
present (constraints preserved — no unique changes per ADR-036 §8).

---

## 5. Phase 3 — Subject aggregate (ADR-036 §4/§5)

`app/domains/subject/` (11 files; framework-independent — walked by
`test_framework_independence`, 0 forbidden imports)

- `identifiers.py` — `SubjectId` (UUID)
- `entities/subject.py` — `Subject(AggregateRoot[SubjectId])`: tenant_id
  mandatory; create (lands `is_active=true` — legacy schema default), update
  (field edits; `is_active` is NOT an update edge), deactivate (soft-terminal),
  activate (restore; legacy `activate()` parity); version increments per
  transition; **no domain exceptions, no status machine** — the deactivate
  guard lives at the application layer (ADR-036 R-3)
- `events/` — 4 frozen v1 events, each with `aggregate_id`, `aggregate_type`,
  `subject_id`, `tenant_id` (mandatory); catalog-only (no consumers — verified
  via `grep` for event imports across `app/`: none)
- `repositories/subject_repository.py` — ABC: `get_by_id`, `exists_by_id`
  (IReadRepository contract), `list_by_tenant`, `find_by_code`,
  `find_by_name`, `count_references`, `add`, `update`

---

## 6. Phase 4 — Infrastructure (ADR-036 §8/§9)

`app/infrastructure/persistence/subject/`

- `subject_tables.py` — core `subjects` Table 1:1 with live PG shape
  (tenant_id + version additive; unique constraints inlined for sqlite
  parity; no enums — is_active is a plain boolean)
- `subject_mapper.py` — zero translation: `row_to_subject` restores
  `_version`/`_base_version`; `subject_to_row` writes **both** `school_id` and
  `tenant_id` from the aggregate tenant (ADR-027 mirror — verified on PG:
  row had `school_id == tenant_id == <school id>`)
- `subject_repository.py` — `SqlAlchemySubjectRepository`:
  - `_scoped` tenant filter on every query; **unscoped writes refused**
    (`ValueError` — ADR-028 §9; tested)
  - version-optimistic UPDATE (`WHERE version = base`) → `ConflictError`
    (tested: stale update raises; successful update advances base — chained
    updates work)
  - commit-free (UoW owns transactions)
  - `count_references(tenant_id, subject_id)` — raw COUNT probe over the
    certified consumers **without writing them** (single-writer discipline):
    non-terminal enrollments (`status NOT IN terminal_statuses()`) + ANY
    group referencing the subject, tenant-scoped (cross-tenant references do
    not count — tested)

---

## 7. Phase 5 — Application (ADR-036 §5)

`app/application/subject/`

- `commands.py` — `CreateSubjectCommand` (tenant from ambient ICurrentUser),
  `UpdateSubjectCommand` (field edits + `is_active` lifecycle edge)
- `queries.py` — `ListSubjectsQuery`, `GetSubjectByIdQuery`
- `dtos.py` — `SubjectDTO` (tenant_id carried; **version never exposed**,
  ADR-028 P4)
- `handlers.py`:
  - `CreateSubjectHandler` — code/name uniqueness → CONFLICT 409 (legacy
    `SubjectAlreadyExistsException` parity; dual-enforced by live PG unique
    constraints); post-commit SubjectCreated
  - `UpdateSubjectHandler` — field edits (skip when all-None — no spurious
    events), uniqueness probes on change, **deactivate-guard**: `is_active`
    true→false with `count_references > 0` → CONFLICT 409; reactivate
    unrestrained; noop state emits no events; event order for combined
    edit+deactivate = [SubjectUpdated, SubjectDeactivated]
  - queries — tenant parity → NOT_FOUND (cross-tenant reads/writes never
    leak; 403 at the API ownership probe, 404 at the application layer)

---

## 8. Phase 6 — API (ADR-036 §5/§10)

`app/schemas/subject.py` — `SubjectCreate`/`SubjectUpdate` (`extra="forbid"`
→ 422 on unratified fields, tested with `course=`), `SubjectResponse`
(school_id mirror; no tenant_id, no version)

`app/api/v1/subjects.py` — mounted in `app/main.py` after finance:

| Endpoint | Permission | Notes |
|---|---|---|
| `GET /subjects` | `subjects.view` | tenant-scoped list (created_at desc) |
| `POST /subjects` | `subjects.create` | 201; dup code/name 409; extra field 422 |
| `GET /subjects/{subject_id}` | `subjects.view` | ownership probe → cross-tenant **403** (ID-008A), missing → 404 |
| `PUT /subjects/{subject_id}` | `subjects.update` | field edits + is_active edge; deactivate-guard 409; **no DELETE** |
| `DELETE /subjects/{subject_id}` | — | **not routed → 405** (tested; ADR-036 R-1) |

`scripts/seed_identity_roles.py` — `subjects.view/create/update` added to
super_admin family (informational — BR-AUTHZ-07 bypass) and retained on School
Admin; **`subjects.delete` removed** from School Admin (R-1 de-scoping).

---

## 9. Tests — +77 exact decomposition

**Baseline 2,020 → Final 2,097 passed / 0 failed.**

| Suite | New tests |
|---|---|
| `tests/domains/subject/test_subject_domain.py` | +8 |
| `tests/application/subject/test_subject_application.py` | +17 |
| `tests/infrastructure/subject/` (conftest + repo) | +14 |
| `tests/api/business/test_subjects_api.py` | +23 |
| `tests/domains/shared/test_read_repository.py` (1 new contract × 4 parametrized) | +4 |
| `tests/domains/shared/test_framework_independence.py` (11 new domain files walked) | +11 |
| **Total** | **+77** |

Coverage highlights: authorization gates (401/403 × 4 codes incl. no
permission on create/update; DELETE → 405); uniqueness 409 × create/update;
deactivate-guard 409 with live enrollment AND group; terminal enrollment does
NOT block; reactivation; cross-tenant isolation (403 API / 404 app);
version-guarded stale update → ConflictError; unscoped write refusal;
school_id==tenant_id row mirror; event catalogs (per-transition, combined
edit+deactivate ordering, noop = no events); read_repository contract row
`("subject", SubjectRepository, Subject, SubjectId)`.

---

## 10. Empirical reconciliation — OpenAPI 83 → 85 paths / 113 → 117 methods

ADR-036 §14 estimated **84 paths** (net +1: "+2 endpoints − 1 delete"). Live
OpenAPI after mounting shows **85 paths / 117 methods**:

- new unique paths: `/subjects` (GET, POST) + `/subjects/{subject_id}` (GET,
  PUT) = **+2 paths** (the estimate collapsed both into "+1")
- new methods: 4 (GET/POST/GET/PUT); the 405-on-DELETE route is not an
  OpenAPI operation (delete never registered — R-1 verified in the live
  schema: `/subjects` and `/subjects/{subject_id}` contain only the 4
  ratified verbs)
- verified live: `schema['paths']` count = 85, method count = 117
  (finance still 8 paths; 0 `/billing`; subjects family = exactly 4 verbs)

The frozen ADR-036 text is left untouched (governance record of the estimate);
this report and the ADR_INDEX correction note carry the empirical truth
(BCMP-007B precedent — history preserved, note appended).

---

## 11. INFO items

- **INFO-1 (dev DB seed lag)**: `scripts/seed_identity_roles.py` updated but
  the live dev `identity_role_permissions` family still shows the legacy
  `subjects.delete` ×1 + 3 codes for School Admin (4 rows) and no subject
  codes for super_admin (9 codes) — the sanctioned seed run happens at
  deployment/Stage-7 per BCMP-008 precedent. No live permission row changed.
- **INFO-2 (dev DB empty)**: migration applied on dev PG; `subjects` = 0 rows;
  PG roundtrip (insert → version-guarded deactivate → read-back) executed
  against the real school row and cleaned up (0 rows again). No residue.
- **INFO-3 (ADR-036 84-path estimate)**: reconciled empirically at §10 — the
  frozen ADR keeps its estimate; ADR_INDEX carries the appended note.
- **INFO-4**: `get_current_tenant` dependency is used (ambient tenant) — no
  client-supplied tenant on any subjects route.

## 12. Remaining findings

**None.** All ADR-036 decisions implemented; no CRITICAL/HIGH/MEDIUM/LOW
known issues. Quality gates (§13) all green; ready for **BCMP-009R**
(independent certification review, READ-ONLY).

---

## 13. Quality gates

| Gate | Result |
|---|---|
| pytest | **2,097 passed / 0 failed** (293 warnings — pre-existing pattern) |
| ruff (app + scripts) | clean |
| ruff (tests) | frozen 11-site baseline (pre-existing, unchanged) |
| mypy | **559 files, 0 errors** (was 540 at BCMP-008; +19 subject files) |
| compileall | exit 0 |
| configure_mappers | OK (via `app.main` import — full model graph) |
| OpenAPI | **85 paths / 117 methods** (83/113 → +2 paths, +4 methods; 8 finance; 0 billing; 4 subjects verbs) |
| alembic | single head `d7a1b2c3e4f5`; dev current == head (upgraded) |
| PG roundtrip | insert + version-guarded update + deactivate + read-back + cleanup — green |
| Runtime smoke | uvicorn up; `/openapi.json` 200, `/docs` 200, `/subjects` 401 unauthenticated |
| Isolation / guard | tenant scoping + deactivate-guard tested at domain/application/infrastructure/API layers |
| SQLite parity | full suite on sqlite; subjects ORM + core table mirror live PG shape |
