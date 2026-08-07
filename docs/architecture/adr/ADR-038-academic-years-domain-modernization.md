# ADR-038 — Academic Years Domain Modernization

| | |
|---|---|
| **Status** | **APPROVED → FROZEN** |
| **Date** | 2026-08-06 |
| **Governing** | ADR-028 Option D (hardened legacy — separate approval required); ADR-028 §1 roadmap (Academic Years ranked ahead of Classes; Teachers = Identity provisioning); BCMP-011 Discovery (STOP GATE HIT / GO GATE MET — Academic Years) |
| **Sequence** | ADR-037 → ADR-038 (13 → 14 APPROVED) |
| **Precedes** | BCMP-011 implementation |
| **Type** | Domain Modernization (A-additive: live table + additive columns; no new tables) |

**Mode: GOVERNANCE ONLY.** This document contains no code, no schema
changes, no migrations, no commits. Every decision is justified by live
evidence from `verification/BCMP-011_DISCOVERY_REPORT.md` (evidence
items E-1…E-14), approved ADRs 021, 025–037 (ADR-037 = reference
implementation pattern), the live repository, and live PostgreSQL.

---

## 1. Context

ADR-028 §1 lists four live legacy surfaces with no DDD model:
`students`, `classes`, `subjects`, `academic_years` — kept under the
hardened legacy stack (Option D) until separate approval. BCMP-011
Discovery identified **academic_years** as the next context on live
evidence (E-1…E-14):

- **Live table `academic_years`** (9 columns, **0 rows**, pkey +
  `ix_academic_years_school_id` + **`uq_school_academic_year
  (school_id, name)` already present** — DB-level name uniqueness
  EXISTS; FK→`schools`); **no `version`, no `tenant_id`**.
- **Live PG enum `academicyearstatus`** = PLANNED/ACTIVE/CLOSED/
  ARCHIVED (4 values, UPPERCASE labels) — while the legacy model/pydantic
  enums use lowercase member values (E-5, E-8 divergence).
- **Single FK child**: `classes.academic_year_id → academic_years.id`
  (legacy Classes BC — ranked last in ADR-028 §1; uncertified).
- **Zero certified-code coupling**: the certified Enrollment BC
  (BCMP-002) references `academic_year_id` as an **identity-only
  string** (`DuplicateEnrollmentException`,
  `EnrollmentDomainService` param) — **no model/repository import, no
  FK** (E-7). No frozen-certified reader must be retained.
- **Legacy runtime consumers of the model/repo**: `class_service.py`
  (Classes BC, out of scope) reads via `AcademicYearRepository.
  find_one_by(id, school_id)` + `app/exceptions/academic_years.py`
  (plural module, `AcademicYearNotFoundException`); `School` ORM
  relationship (E-13).
- **Live runtime surface**: `api/v1/academic_years.py` mounted
  (main.py:64) — POST/GET `/academic-years`, GET/PUT/**DELETE**
  `/academic-years/{academic_year_id}`; permission-gated
  `academic_years.view/create/update/delete`; **physical DELETE live**
  (service `repo.delete()` + commit).
- **Single writer**: `AcademicYearService` (205 LOC) — the only writer
  of the table; repository `get_current` / `find_overlapping` /
  `find_by` (E-2).
- **Dual-flag lifecycle (ADR-028-flagged "dual-flag auto-close
  logic")**: `status` AND `is_current` columns coexist; the service
  auto-CLOSES the previous current year when `is_current=True` is set
  (E-14) and forces `status=ACTIVE`.
- **Two redundant exception modules**: `exceptions/academic.py`
  (singular — service: NotFoundError/OverlapError/DateError) and
  `exceptions/academic_years.py` (plural — class_service:
  NotFoundException) (E-3).
- **Dead legacy pagination shape**: `AcademicYearListResponse`
  (items/page/pages) unused (router returns a plain list) (E-9).
- **Zero dedicated legacy tests** (E-11); frozen ID-008A F3
  authorization rows reference `/academic-years/` +
  `academic_years.view` (paths/verbs unchanged by this ADR) (E-10).

ADR-028 Option D requires a **separate approval before any
modernization of these surfaces**. The BCMP-011 Discovery hit the STOP
GATE for that reason and passed the GO gate for Academic Years
(single evidence-backed context; minimal surface 472 LOC; DB-unique
pre-existing; only FK child = legacy Classes; certified coupling =
identity-only → **lowest-risk modernization to date**). **This decision
is the required approval gate** — the ADR-036 → ADR-037 chain
establishes the pattern; ADR-037 is the reference implementation
pattern.

---

## 2. Problem Statement

The Academic Years surface is a hardened-legacy CRUD island: a
tenant-scoped-by-convention (not by construction) table with a live
physical DELETE + 4-code permission family, a dual-flag
`status`/`is_current` lifecycle with implicit auto-close behavior,
lowercase Python enums diverging from the UPPERCASE PG enum, and a
legacy service stack (router/service/repository/schemas, ~472 LOC)
owned by nobody in the DDD catalog. It must be brought onto the
certified stack (tenant-by-construction, version-guarded, guarded
deactivation, PG-verbatim vocabulary, ratified API) **without
redesigning the platform, without inventing concepts, and without
touching certified code** — while Classes (its only FK child) remains
legacy.

---

## 3. Decision Matrix (Discovery findings → decisions)

Every decision compares **Option A / Option B / Option C** on the
certified criteria set (DDD alignment, Clean Architecture, Migration
Risk, Backward Compatibility, Operational Simplicity, Future
Scalability, Tenant Compatibility, Certification Impact). Legend:
✅ fits · ⚠️ partial · ❌ conflicts.

### R-1 — DELETE replacement → deactivate/close policy

| Option | DDD | Clean Arch | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|---|
| **A — keep physical DELETE** | ❌ no terminal concept | ❌ | low | ✅ legacy | ✅ | ❌ FK orphans | ⚠️ | ❌ violates 009/010 R-1 chain |
| **B — guarded deactivation** (ADR-037 R-1) | ✅ soft-terminal state | ✅ | none (0 rows) | ✅ 405 vs 204/400 | ✅ | ✅ | ✅ scoped | ✅ 009/010 precedent |
| **C — hard-disable (no close path)** | ⚠️ | ⚠️ | none | ❌ breaks workflow | ❌ | ❌ | ✅ | ⚠️ |

**Verdict: B** — DELETE rejected; `PUT` status change to a soft-terminal
state (CLOSED/ARCHIVED); 409 guard while referenced (R-3); no DELETE
route (405); `academic_years.delete` removed.

### R-2 — Cascade delete removal

| Option | DDD | Clean Arch | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|---|
| **A — keep `AcademicYear.classes` cascade="all, delete-orphan"** | ❌ hidden deletion | ❌ | none | ⚠️ | ❌ | ❌ | ❌ | ❌ violates ADR-036 R-2 |
| **B — remove cascade** (ADR-036 R-2) | ✅ no ORM-hidden delete path | ✅ | none (0 rows) | ✅ FK NO ACTION stays | ✅ | ✅ | ✅ | ✅ 009 precedent |
| **C — DB-level ON DELETE CASCADE** | ❌ | ❌ | ❌ new constraint | ❌ | ❌ | ❌ | ❌ | ❌ |

**Verdict: B** — remove the catalog-model child cascade; the
parent-side `School.academic_years` relationship cascade is left
untouched (BCMP-009 precedent: parent-side cascade retained for
subjects); DB FK remains NO ACTION.

### R-3 — Aggregate ownership

| Option | DDD | Clean Arch | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|---|
| **A — AcademicYear aggregate owns classes too** | ❌ cross-BC ownership | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ Classes out of scope |
| **B — single aggregate, 1:1 table, ratified lifecycle** (ADR-037 §5) | ✅ | ✅ | none | ✅ | ✅ | ✅ | ✅ | ✅ 010 pattern |
| **C — split aggregates (AcademicYear + CurrentYear)** | ❌ invented concept | ⚠️ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ vocabulary freeze |

**Verdict: B** — one aggregate `AcademicYear` 1:1 with the live table;
`is_current` is a stored legacy-parity attribute; the auto-close rule
is a single domain rule (§5), not an invented second aggregate or
status machine.

### R-4 — Legacy reader retention

| Option | DDD | Clean Arch | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|---|
| **A — delete legacy repo/model/exceptions** | ⚠️ | ⚠️ | ❌ breaks class_service | ❌ | ✅ | ❌ | ❌ | ❌ certified code? none — but breaks legacy consumer |
| **B — re-point class_service to new stack** | ⚠️ touches uncertified code | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ premature Classes coupling |
| **C — freeze legacy reader** (ADR-037 R-4) | ✅ | ✅ | none | ✅ | ✅ | ✅ | ✅ | ✅ 009/010 precedent |

**Verdict: C** — `AcademicYearRepository` + `app/models/academic_year.py`
+ `exceptions/academic_years.py` (plural) retained **frozen, read-only**
for the legacy `class_service` until the Classes BC modernizes. Zero
certified-code changes (Enrollment BC already identity-only — nothing
to freeze for it). The singular `exceptions/academic.py` module serves
the new stack or is retired at implementation per the 009 subjects
precedent.

### R-5 — Migration strategy

| Option | DDD | Clean Arch | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|---|
| **A — drop/recreate table** | ❌ | ❌ | ❌ data loss path | ❌ | ❌ | ❌ | ❌ | ❌ |
| **B — new table + copy** | ⚠️ | ⚠️ | ❌ dual tables | ❌ | ❌ | ⚠️ | ⚠️ | ❌ |
| **C — additive tenant_id + version + index** (ADR-037 R-5) | ✅ | ✅ | none (0 rows) | ✅ | ✅ | ✅ | ✅ | ✅ single head preserved |

**Verdict: C** — additive-only migration: `tenant_id` (backfill =
`school_id`, ADR-027) + `version` (server_default 1) +
`ix_academic_years_tenant_id`; **no unique to add** (R-2 dual
enforcement half-pre-solved: `uq_school_academic_year` exists);
batch-mode for the shared sqlite chain test (ADR-037 §8 parity);
single head preserved; roundtrip verified (upgrade → backfill →
downgrade rows intact → re-upgrade).

### R-6 — Permission modernization

| Option | DDD | Clean Arch | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|---|
| **A — keep 4 codes incl. delete** | ❌ | ❌ | none | ⚠️ | ⚠️ | ❌ | ⚠️ | ❌ |
| **B — 3 codes view/create/update** (ADR-037 R-6) | ✅ | ✅ | none | ✅ | ✅ | ✅ | ✅ | ✅ 009/010 chain |
| **C — view/update only (drop create)** | ⚠️ | ⚠️ | ⚠️ | ❌ | ⚠️ | ⚠️ | ✅ | ⚠️ |

**Verdict: B** — `academic_years.view/create/update` ratified;
`academic_years.delete` removed from the School Admin seed family
(super_admin informational list unchanged — BR-AUTHZ-07; Teacher
unchanged — none). Dev-DB rows superseded at the idempotent seed
re-run (INFO-1 pattern).

### R-7 — Dual flag `status` + `is_current` → single domain rule

| Option | DDD | Clean Arch | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|---|
| **A — keep both as independent fields (status machine)** | ❌ | ❌ | none | ⚠️ | ❌ | ❌ | ✅ | ❌ contradicts 009/010 "no status machine" |
| **B — drop is_current (derive from status)** | ❌ invented simplification | ❌ | ❌ data change | ❌ | ✅ | ⚠️ | ⚠️ | ❌ violates legacy-parity |
| **C — single domain rule** (ADR-037 §5 style) | ✅ | ✅ | none | ✅ | ✅ | ✅ | ✅ | ✅ ADR-028 flagged logic ratified |

**Verdict: C** — `is_current=True ⇒ status=ACTIVE`; switching current
auto-closes the previous current (`is_current=False`, `status=CLOSED`);
create defaults PLANNED (or ACTIVE when first/current); both columns
stay stored (legacy parity) with one governing rule — **no status
machine, no invented transitions** (§5).

### R-8 — Enum compatibility (PG / Python / OpenAPI)

| Option | DDD | Clean Arch | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|---|
| **A — keep lowercase Python values** | ❌ drift from PG | ❌ | ⚠️ | ⚠️ | ⚠️ | ❌ | ✅ | ❌ |
| **B — dual enums (map layer)** | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ❌ | ⚠️ | ✅ | ⚠️ |
| **C — PG-verbatim names; DTO display mapping** (ADR-037 R-8) | ✅ | ✅ | none | ✅ (0 rows) | ✅ | ✅ | ✅ | ✅ vocabulary frozen |

**Verdict: C** — aggregate enum members = PG labels verbatim
(PLANNED/ACTIVE/CLOSED/ARCHIVED); the pydantic DTO is display mapping
at the schema boundary (D1); OpenAPI shows the PG-verbatim tokens.

### R-9 — Boundary ownership

| Option | DDD | Clean Arch | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|---|
| **A — modernize Academic Years + Classes together** | ❌ scope creep | ❌ | ❌ | ❌ | ❌ | ⚠️ | ⚠️ | ❌ violates ADR-028 §1 ranking |
| **B — Academic Years only; Classes keep frozen reader** | ✅ | ✅ | none | ✅ | ✅ | ✅ | ✅ | ✅ ADR-037 R-10 pattern |
| **C — defer Academic Years** | ⚠️ | ⚠️ | none | ✅ | ⚠️ | ❌ | ⚠️ | ❌ no progress |

**Verdict: B** — Academic Years BC owns `academic_years` only. Classes
(out of scope, ranked last) keeps the frozen reader; Teachers remain
Identity provisioning (ADR-028 §2); Enrollment keeps its identity-only
anchor (zero changes); Programs/Levels/Groups untouched.

### R-10 — Certification gates

| Option | DDD | Clean Arch | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|---|
| **A — self-declared closure** | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **B — standard gate battery only** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ⚠️ not BCMP-011R-specific |
| **C — standard battery + explicit 011R checklist** (§14) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ execution-standard OGR-001 |

**Verdict: C** — the standard battery (pytest arithmetic exact, ruff,
mypy, compileall, configure_mappers, OpenAPI measured, alembic single
head, PG roundtrip, live smoke, runtime smoke) PLUS the explicit
BCMP-011R verification list defined in §14.

---

## 4. Final Decisions

| # | Decision | Verdict | Precedent |
|---|---|---|---|
| **R-1** | DELETE rejected → **guarded deactivation/close** (PUT status → CLOSED/ARCHIVED; 409 while any class references; no route → 405) | ✅ | ADR-037 R-1 |
| **R-2** | **Remove** `AcademicYear.classes` cascade `all, delete-orphan`; parent-side school cascade + DB FK NO ACTION retained | ✅ | ADR-036 R-2 |
| **R-3** | **Single aggregate** 1:1 table; `is_current` legacy-parity attribute; no status machine | ✅ | ADR-037 §5 |
| **R-4** | **Frozen legacy reader retained** (`AcademicYearRepository` + model + plural exceptions) for legacy `class_service`; zero certified-code changes | ✅ | ADR-037 R-4 |
| **R-5** | **Additive migration**: `tenant_id` (backfill=school_id) + `version` DEFAULT 1 + `ix_academic_years_tenant_id`; no unique to add; single head; batch-mode sqlite parity; roundtrip | ✅ | ADR-037 R-5 |
| **R-6** | **3 codes** `academic_years.view/create/update`; `delete` removed from seed | ✅ | ADR-037 R-6 |
| **R-7** | **Single domain rule**: `is_current=True ⇒ ACTIVE`; switch auto-closes previous; dual columns stored legacy-parity | ✅ | ADR-037 §5 (no status machine) |
| **R-8** | Enums **PG-verbatim** (PLANNED/ACTIVE/CLOSED/ARCHIVED); DTO display mapping | ✅ | ADR-037 R-8 |
| **R-9** | Boundary = `academic_years` only; Classes/Teachers/Programs/Levels/Groups out of scope; Enrollment identity-only untouched | ✅ | ADR-037 R-10 |
| **R-10** | Standard gates + **explicit BCMP-011R checklist** (§14) | ✅ | Execution Standard |

---

## 5. Business Rules affected

| Rule | Today (legacy service) | Ratified (this ADR) |
|---|---|---|
| Start < end date | `AcademicYearDateError` | unchanged — 400 (VALIDATION) |
| Date-range overlap (same school) | `AcademicYearOverlapError` (service-level) | unchanged — 409 (CONFLICT); app-level guarantee (PG cannot express range exclusion — recorded non-goal) |
| Name uniqueness (same school) | DB `uq_school_academic_year` (exists) + service | unchanged — DB unique + app 409 probe (dual enforcement R-2/010) |
| Current-year singleton | `is_current=True` demotes previous current → CLOSED, new → ACTIVE | **ratified as the single domain rule** (R-7): switching current auto-closes previous; `is_current=True ⇒ ACTIVE` |
| Delete | physical delete | **rejected** — guarded deactivation: status → soft-terminal (CLOSED/ARCHIVED); 409 while any class row references (R-1/R-3) |
| Create default | PLANNED (or ACTIVE when current) | unchanged (create carries no status field; default PLANNED; ACTIVE only via is_current/activate) |

## 6. Domain Impact

- New `app/domains/academic_year/` package (mirror ADR-037 §3–§7):
  `AcademicYearId` (StronglyTypedId, ADR-024), aggregate `AcademicYear`
  1:1 with the live table (9 ratified cols + `tenant_id` + `version`),
  `AcademicYearStatus`/enum members = PG labels verbatim (R-8),
  `is_current` stored legacy-parity (R-7), lifecycle ACTIVE ↔ INACTIVE
  only over the 4-value enum (PLANNED = pre-active; CLOSED/ARCHIVED =
  soft-terminal), 4 v1 events (AcademicYearCreated/AcademicYearUpdated/AcademicYearClosed/AcademicYearReactivated —
  tenant_id mandatory, post-commit, catalog-only).
- **No invented concepts**: no status machine, no dual-flag
  simplification, no date-auto-close engine (v1.1 candidate recorded),
  no second aggregate (R-3).
- Cross-BC contracts remain **identity-only** (Enrollment anchor
  untouched — R-7 discovery finding).
- Repository ABC: `get_by_id` / `find_by_code`-style probes (name
  probe), `list_by_tenant`, `get_current`, `find_overlapping`,
  `count_references`, `next_version`, `add`/`update`.

## 7. Application Impact

- `app/application/academic_year/`: Create/Update commands + Get/List
  queries + handlers (mirror ADR-037 §5):
  - 404 tenant isolation (cross-tenant read/write → NOT_FOUND);
  - 409 duplicate `name` (dual-enforced with the DB unique);
  - 409 date-overlap;
  - 409 deactivate-guard (any tenant-scoped class row);
  - 409 stale version (ConflictError);
  - 400 inactive→inactive transitions (no status machine);
  - 400 invalid dates.
- Events published post-commit via UoW; no version exposed at the
  boundary (ADR-028 P4).

## 8. Infrastructure Impact

- `app/infrastructure/persistence/academic_year/`: core table
  (inlined unique + PgEnum create_type=False for sqlite), zero-
  translation mapper (`school_id` + `tenant_id` both written from the
  aggregate tenant), `SqlAlchemyAcademicYearRepository` — tenant-
  scoped, commit-free, version-guarded UPDATE → ConflictError,
  `count_references` guard (any class row, tenant-filtered), single
  writer.
- Frozen legacy reader retained unchanged (R-4).
- Migration file: additive only (R-5); batch-mode `add_column` parity
  for the shared sqlite chain test; single head.

## 9. API Changes

| Endpoint | Today | After |
|---|---|---|
| POST `/academic-years` | create (`is_current` bool; `academic_years.create`) | create (unchanged surface; ACTIVE/PLANNED per R-7 rule) |
| GET `/academic-years` | list (plain list) | list (unchanged; dead pagination shape retired) |
| GET `/academic-years/{academic_year_id}` | get | get (unchanged) |
| PUT `/academic-years/{academic_year_id}` | update (status + is_current) | update (field edits + ratified lifecycle edge; guard 409s) |
| DELETE `/academic-years/{academic_year_id}` | **physical delete** | **NOT ROUTED → 405** (R-1) |
| OpenAPI | 85 paths / 116 methods | **85 paths / 115 methods** (same 2 paths, −1 method) — estimate; measured at implementation (ADR-036 §14 precedent) |

## 10. Permission Changes

- Ratified family: `academic_years.view/create/update` (School Admin).
- `academic_years.delete` **removed** from `scripts/seed_identity_roles.py`
  (School Admin family). super_admin informational list unchanged
  (BR-AUTHZ-07 bypass; carries no academic_years codes today); Teacher
  unchanged (no academic_years codes).
- Dev-DB rows superseded at the idempotent seed re-run at deployment
  (INFO-1 pattern, BCMP-PC-001).
- Ownership probes: cross-tenant GET/PUT → 403 (ID-008A); missing →
  404.

## 11. Migration Strategy

New revision `e4f8a1b2c9d6` → `bcmp011_academic_year_modernization`
(single head; down_revision = `e4f8a1b2c9d6`):

1. `academic_years.version` INTEGER NOT NULL server_default '1'
   (ConcurrencyToken, ADR-028 P4);
2. `academic_years.tenant_id` VARCHAR(36) NOT NULL server_default ''
   — **backfill** `UPDATE academic_years SET tenant_id = school_id
   WHERE tenant_id = ''` (ADR-027 mirror);
3. `ix_academic_years_tenant_id` (non-unique);
4. **no new unique** — `uq_school_academic_year` exists (R-2 dual
   enforcement);
5. batch-mode add columns for the shared sqlite chain test
   (`test_identity_migration` — ADR-037 §8 parity).

**NOT created**: no tables, no enums (academicyearstatus is the legacy
PG enum — untouched), no FKs, no drops, no renames, no data rewrite.

Roundtrip (throwaway PG): upgrade → seed legacy 9-col row → backfill
assert (`tenant_id = school_id`, version 1) → downgrade (columns gone,
**row intact**) → re-upgrade (re-backfill; index recreated). Dev PG
upgraded at implementation; `students`-style 0-row table.

## 12. Backward Compatibility

- **Certified code**: zero diffs — Enrollment BC (identity-only),
  Finance, Subjects, Students, Teaching, Group, Program, Attendance,
  Admission, Assessment, Identity untouched (R-4).
- **Legacy code**: `class_service` keeps the frozen reader + plural
  exceptions + legacy model — behavior identical (R-4).
- **API consumers**: `/academic-years` + `/academic-years/{id}` paths
  unchanged; methods −1 (DELETE); request/response bodies unchanged
  (extra="forbid" applied; enum tokens become PG-verbatim UPPERCASE —
  the only payload change, display-mapped at the schema boundary).
- **DB**: additive columns only; rows (0 today) never rewritten;
  downgrade is clean.
- **Auth**: 3-code family; the removed delete permission has no effect
  on the frozen F3 authorization coverage rows.

## 13. Non-Goals

- **Classes BC modernization** — out of scope (ADR-028 §1 ranked
  last; retains the frozen reader).
- **Teachers** — Identity provisioning (ADR-028 §2); no academic-year
  contract.
- **Programs/Levels/Groups** — untouched.
- **Date-based auto-close engine** (auto-closing a year when end_date
  passes) — recorded v1.1 candidate; NOT implemented (R-7 keeps the
  switch-triggered rule only).
- **DB date-overlap exclusion constraint** — impossible in PG for
  range intervals; app-level guarantee retained and documented.
- **Pagination** of the list endpoint (dead legacy shape retired, no
  new pagination).
- **No new tables, no new enums, no new FKs, no drops, no renames.**
- **No status machine, no invented lifecycle transitions.**

## 14. Certification Criteria (what BCMP-011R must verify)

BCMP-011R (independent, READ ONLY) must verify **all** of the
following (mirroring the BCMP-010R checklist):

1. **Git/scope**: zero BCMP-011 commits; working tree = BCMP-011 +
   governance artifacts only; ADR-038 untouched (frozen).
2. **Legacy retirement**: `academic_year_service.py` deleted with
   zero importers; router/schemas replaced in place; frozen
   `academic_year_repository.py` + model + plural exceptions
   retained with **zero diffs** (R-4); singular exceptions module
   disposition consistent with the subjects precedent.
3. **Migration**: additive-only source audit (tenant_id/version/ix/
   backfill only — no tables/enums/FKs/drops/renames); **single
   head**; dev `alembic current` == head; **roundtrip re-executed on
   throwaway PG** (upgrade → legacy row → downgrade intact →
   re-upgrade re-backfill; DB dropped); dev PG `academic_years` = 0
   rows before and after.
4. **Deactivate-guard**: 409 CONFLICT on ACTIVE→soft-terminal while
   any tenant-scoped class row references the year (live smoke);
   row stays ACTIVE; terminal state reachable after references
   cleared; cross-tenant class rows never count.
5. **Dual-flag rule (R-7)**: switching `is_current=True` demotes the
   previous current to CLOSED in the same transaction; `is_current
   =True ⇒ status ACTIVE`; create default PLANNED; reactivate
   unrestrained; inactive→inactive → 400.
6. **Uniqueness/overlap**: duplicate `name` → 409 (dual-enforced
   with the existing DB unique); overlapping date range → 409;
   invalid dates → 400.
7. **API**: 4 endpoints only — **no DELETE (405 at routing level,
   unauthenticated-confirmed)**; ownership probes 403 / 404;
   `school_id` == `tenant_id` mirror; no `version` exposed; payloads
   `extra="forbid"`; enum tokens PG-verbatim in OpenAPI.
8. **Permissions**: seed contains exactly
   `academic_years.view/create/update`; **zero `academic_years.delete`**
   anywhere (grep).
9. **OpenAPI**: measured live — **85 paths / 115 methods** (or the
   exact measured value) with the ADR-038 §9 estimate reconciled;
   ADR frozen; ADR_INDEX correction note pattern if divergent.
10. **Quality gates**: pytest arithmetic exact (2,187 − 0 + N);
    ruff app/scripts clean; mypy app/ files count exact; compileall;
    configure_mappers; alembic single head; runtime smoke
    (openapi/docs 200, unauthed 401, DELETE 405); dev DB untouched.
11. **Regression**: full suite green; frozen F3 authorization rows
    unchanged; certified BCs zero-diff; live PG smoke through real
    app classes (create/update/get/list/close/reactivate/guard
    409/stale-ConflictError/tenant-isolation/cleanup).
12. **Reports**: `verification/BCMP-011_IMPLEMENTATION_REPORT.md`
    present with evidence inventory; this ADR unmodified.

**PASS** = 0 findings (INFO items documented); **stage-7 two-commit
certification** then follows (feat + docs hash-record), and
PROJECT_STATUS/HANDOFF/CHANGELOG register the CERTIFIED row.

---

## Baseline (live, 2026-08-06)

| Metric | Live value |
|---|---|
| Tests | 2,187 passed / 0 failed → **(2,187 + N)** at implementation (exact N measured; zero legacy tests to retire) |
| OpenAPI | **85 paths / 116 methods** → estimated **85 paths / 115 methods** (−1 method: DELETE) — measured & reconciled at implementation (ADR-036 §14 precedent) |
| Alembic | single head `e4f8a1b2c9d6` (current == head) → new head at implementation |
| PG shape | 34 public tables / 11 enums (academic_years 0 rows; unique `uq_school_academic_year` present) |
| ruff | app clean; tests = frozen 11-site baseline |
| mypy | 578 files |
| ADRs | 13 → **14 APPROVED** (ADR-025 … ADR-038) |

---

## Final Status

**ADR-038 — Academic Years Domain Modernization — APPROVED → FROZEN
2026-08-06.**

**Academic Years BC UNBLOCKED — next: BCMP-011 implementation per
ADR-038.**
