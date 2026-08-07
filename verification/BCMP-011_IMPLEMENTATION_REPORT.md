# BCMP-011 — Academic Years Domain Modernization: Implementation Report

**Sprint:** BCMP-011 (Business Context Modernization Program)
**Context:** Academic Years
**Mode:** IMPLEMENTATION — ADR-038 (APPROVED → FROZEN) exactly; no redesign, no ADR modifications
**Repository:** `~/OneDrive/Desktop/EduNova/edunova-erp` — branch `chore/tech-003-repository-hygiene`
**Baseline:** BCMP-010 CERTIFIED (`dcc02e3`/`03d2c2f`) · BCMP-011 Discovery (STOP GATE HIT / GO GATE MET) · ADR-038
**Date:** 2026-08-06
**Status:** COMPLETE — ready for BCMP-011R independent certification review
**Commits:** **NONE** — deferred until BCMP-011 certification (STRICT RULES)

---

## 1. Executive Summary

ADR-038 implemented **exactly** — the Academic Years bounded context is
modernized onto the certified stack (DDD catalog + additive persistence +
ratified API) with the live `academic_years` table as the **canonical
catalog, 1:1 verbatim** (9 legacy columns + additive `tenant_id`/`version`;
nothing invented, nothing dropped, nothing renamed):

- **R-1** — physical DELETE **rejected**: no DELETE route (405 verified
  live), no `academic_years.delete` permission (seed scrubbed), replacement =
  **guarded close** via `PUT /academic-years/{id}` status change to a
  soft-terminal state (CLOSED | ARCHIVED).
- **R-2** — `name` uniqueness **dual-enforced**: application probe (409) **+
  the pre-existing DB unique** `uq_school_academic_year (school_id, name)`
  (the additive migration adds NO new unique — the DB unique was already
  live, Discovery E-3).
- **R-3** — close-guard **409** protecting the sole FK child: **any**
  tenant-scoped Class row referencing the year (legacy Classes BC — raw
  COUNT probe over `classes` scoped by `school_id` == `tenant_id`, ADR-027)
  → ConflictError. Reactivation is unrestrained.
- **R-4** — frozen legacy `app/repositories/academic_year_repository.py` +
  `app/models/academic_year.py` (R-2 cascade edit only) +
  `app/exceptions/academic_years.py` (plural) **retained** for the legacy
  `class_service.py` — zero certified-code changes (Classes BC untouched).
- **R-5** — **additive-only migration** `f6b1a2c3d4e5`: `tenant_id`
  (backfill = `school_id`), `version` (server_default 1),
  `ix_academic_years_tenant_id`. No drops, no renames, no data rewrite,
  single head. **Full PG roundtrip verified on throwaway DB.**
- **R-6** — permission family = `academic_years.view/create/update`
  exactly; `academic_years.delete` removed from the School Admin seed
  family (super_admin informational list and Teacher unchanged — neither
  carried academic-years codes).
- **R-7** — dual-flag **single rule**: `is_current=True ⇒ status ACTIVE`;
  switching the current year auto-closes the previous current to CLOSED
  inside the same transaction (no separate guard on the switch — legacy
  parity); `is_current=False` clears the flag only (no auto-close); no
  date-based auto-close engine (v1.1 non-goal, ADR-038 §13).
- **R-8** — enums ratified PG-verbatim (`academicyearstatus`
  PLANNED/ACTIVE/CLOSED/ARCHIVED — member names ARE the PG labels; zero
  translation; DTO casing is display mapping at the schema boundary).
- **R-9** — boundary = `academic_years` only; classes/programs/levels/
  groups ownership + pagination explicitly out of scope (ADR-038 §13).
- **R-10** — standard battery + explicit 12-item BCMP-011R checklist
  (ADR-038 §14) is the certification-review contract.

Legacy runtime retired: `app/services/academic_year_service.py` **deleted**
(205 LOC — Discovery E-1 single-writer service; verified zero importers
after cut-over); `app/exceptions/academic.py` (singular — the deleted
service's exception module) deleted (zero importers); the legacy router
(113 LOC, 5 endpoints incl. DELETE) + schemas (55 LOC incl. the dead
`AcademicYearListResponse` pagination shape) **replaced** in place.

**Quality gates (final, live):** pytest **2,296/0** (2,187 baseline + **109**
new: 18 domain + 25 application + 21 infrastructure + 30 API + 4
read-repository contract row + 11 framework-independence walk); ruff
app/scripts clean; mypy **596 files** (app/ — 578 baseline + 19 new − 1
deleted); compileall OK; configure_mappers OK; **OpenAPI 85 paths / 115
methods** (no academic-years DELETE — the ADR-038 §9 estimate **matched
exactly**, no reconciliation note needed); alembic **single head
`f6b1a2c3d4e5`**, dev PG at head (`academic_years` = 0 rows); live PG
smoke PASS on throwaway DB.

---

## 2. Governance Scope — nothing beyond ADR-038

- Zero ADR edits (ADR-038 frozen); zero commits (STRICT RULES — commits
  deferred to BCMP-011 certification stage-7).
- No new features, no redesign, no extra tables, no new enums, no new
  uniques, no new FKs, no cascade DDL.
- The only governance-adjacent fact: the ADR-038 §9 OpenAPI estimate
  (85/115) matched the live measurement **exactly** — no correction note
  required (unlike BCMP-010's INFO-2 pattern).

## 3. Phase 1 — Legacy Academic Years runtime retired

| Item | Action | Evidence |
|---|---|---|
| `app/services/academic_year_service.py` (205 LOC) | **DELETED** | zero importers after cut-over (grep: no `academic_year_service`/`services.academic_year` in app/tests/scripts) |
| `app/api/v1/academic_years.py` (113 LOC, 5 endpoints) | **REPLACED in place** | 4 endpoints; no DELETE route → 405 |
| `app/schemas/academic_year.py` (55 LOC, lowercase enum, dead pagination) | **REPLACED in place** | `extra="forbid"`, PG-verbatim enums, `AcademicYearListResponse` retired |
| `app/exceptions/academic.py` (singular — service module) | **DELETED** | zero importers (only the deleted service imported it) |
| `app/models/academic_year.py` | R-2 cascade edit | `cascade="all, delete-orphan"` removed; ADR-036-comment pattern; **nothing else touched** (frozen for class_service) |
| `app/repositories/academic_year_repository.py` | **RETAINED FROZEN** | class_service reads `academic_years.find_one_by` (identity-only) |
| `app/exceptions/academic_years.py` (plural) | **RETAINED FROZEN** | class_service imports `AcademicYearNotFoundException` |
| `enrollments` coupling | **zero by design** | no `academic_year_id` column (Discovery E-7 — identity-only strings) |

## 4. Phase 2 — Additive migration (ADR-038 R-5 / §8)

`f6b1a2c3d4e5_bcmp011_academic_year_modernization.py` — down_revision
`e4f8a1b2c9d6` (BCMP-010 head):

- `version INTEGER NOT NULL server_default '1'` (ConcurrencyToken, P4)
- `tenant_id VARCHAR(36) NOT NULL server_default ''`, **backfilled from
  `school_id`** (ADR-027: school_id IS tenant_id — BCMP-002…010 precedent)
- `ix_academic_years_tenant_id` (P3 tenant scoping)
- **NO new unique** — `uq_school_academic_year (school_id, name)` pre-exists
  (R-2); **no** new enums/tables/FKs/drops.

**Throwaway PG roundtrip (edunova_011) — PASS:**
1. `upgrade head` → 11 columns; `ix_academic_years_tenant_id` +
   `uq_school_academic_year` + FK `classes_academic_year_id_fkey` all live.
2. Legacy 9-column row `ay-legacy` seeded (`tenant_id=''`, version=1 default).
3. `downgrade -1` → 9 columns; row `ay-legacy` **intact** (data-preserving).
4. `upgrade head` → `tenant_id='sch-legacy'` backfilled, version 1, index
   recreated, unique retained.
5. Throwaway DB dropped after the smoke run.

Dev PG upgraded to head: `f6b1a2c3d4e5 (head)`, `academic_years` = 0 rows.

## 5. Phase 3 — Academic Year aggregate (ADR-038 §4/§5)

`app/domains/academic_year/` (11 files):

- `AcademicYearId` — Shared-Kernel `Identifier` (uuid).
- `AcademicYear` aggregate — 1:1 with the ratified catalog (9 legacy fields +
  `tenant_id` + `version`); `AcademicYearStatus` = PG `academicyearstatus`
  verbatim (R-8).
- Create semantics (legacy parity): created years land **PLANNED**, or
  **ACTIVE** when `is_current=True` (create DTO carries no `status`).
- Lifecycle ACTIVE ↔ INACTIVE ONLY: `close(target ∈ {CLOSED, ARCHIVED})`
  (idempotent on non-ACTIVE; ValueError on ACTIVE target),
  `reactivate()` (unrestrained), no invented transitions (inactive→inactive
  → 400 at the application layer).
- Dual-flag single rule (R-7): `set_current()` (⇒ ACTIVE + Reactivated
  event), `demote_from_current()` (sibling switch side — auto-closes to
  CLOSED, legacy parity, **no guard on the switch**), `clear_current()`
  (explicit un-set — flag only, no auto-close, legacy parity).
- Reference-only anchor contract: no navigation into classes/enrollments
  (aggregate has no `classes` attribute — domain test asserts the exact
  `vars()` shape).
- 4 events v1 (ADR-038 §7): `AcademicYearCreated` (tenant_id mandatory),
  `AcademicYearUpdated`, `AcademicYearClosed`, `AcademicYearReactivated` —
  `tenant_id` on every event, post-commit only, catalog-only (zero
  subscribers today).
- `AcademicYearRepository` ABC (domain contract): get_by_id/exists_by_id/
  list_by_tenant/get_current/find_by_name/find_overlapping/
  count_references/add/update.

## 6. Phase 4 — Infrastructure (ADR-038 §8/§9)

`app/infrastructure/persistence/academic_year/` (4 files):

- `academic_year_tables.py` — core table 1:1 (9 legacy columns + tenant_id
  + version); `PgEnum("academicyearstatus", create_type=False)` (the live PG
  enum — untouched); inlined `uq_school_academic_year` for the sqlite test
  schema only (BCMP-006 precedent; live PG carries the pre-existing named
  constraint — R-2); FKs live in PG only.
- `academic_year_mapper.py` — zero-translation: enums write PG name-tokens
  verbatim (R-8); `school_id` **and** `tenant_id` both written from the
  aggregate tenant (ADR-027 mirror — single writer, no drift);
  restores `_version`/`_base_version` (P4).
- `SqlAlchemyAcademicYearRepository` — tenant-scoped every query/write
  (`_scoped`); unscoped writes refused (ADR-028 §9); version-guarded
  `UPDATE … WHERE version = base` → ConflictError (P4); commit-free (UoW
  owns transactions); `count_references` = raw COUNT over the **legacy
  `classes` consumer** scoped by `school_id == tenant_id` (the legacy table
  has no `tenant_id` — ADR-027; read-only, single-writer discipline);
  `find_overlapping` = date-range intersection (app-level guarantee; PG
  cannot express range exclusion — ADR-038 §13 non-goal).

## 7. Phase 5 — Application (ADR-038 §5)

`app/application/academic_year/` (5 files): commands, queries, DTOs,
handlers.

- `CreateAcademicYearHandler` — invalid dates → 400; duplicate name → 409
  (R-2 probe; dual-enforced by the DB unique); date overlap → 409;
  `is_current=True` → lands ACTIVE **and** demotes the previous current to
  CLOSED in the same transaction (R-7, both aggregates publish post-commit).
- `UpdateAcademicYearHandler` — 404 on missing/cross-tenant; name probe
  (cross-year only), overlap probe excluding self; status lifecycle edge:
  ACTIVE → CLOSED/ARCHIVED with the **close-guard** (R-3: any tenant-scoped
  Class reference → 409; row stays ACTIVE), soft-terminal → ACTIVE
  unrestrained, inactive → inactive → 400 (no status machine);
  `is_current` switch/clear (R-7); stale updates → ConflictError.
- Handlers publish events **post-commit** via the UoW/EventPublisher.
- DTO: status token PG-verbatim; version NOT exposed (P4); tenant_id carried
  (ADR-027).

## 8. Phase 6 — API (ADR-038 §5/§10)

`app/api/v1/academic_years.py` — replaced in place, prefix
`/academic-years` (kebab, unchanged paths):

| Endpoint | Permission | Notes |
|---|---|---|
| `GET /academic-years` | `academic_years.view` | list, start_date desc |
| `POST /academic-years` | `academic_years.create` | 201 |
| `GET /academic-years/{id}` | `academic_years.view` | + ownership probe |
| `PUT /academic-years/{id}` | `academic_years.update` | fields + status + is_current |
| `DELETE /academic-years/{id}` | — | **not routed → 405** |

- Ownership probe (ID-008A): cross-tenant access → **403** (never 404,
  never data); missing → 404 (parity with the handler).
- Error mapping: NOT_FOUND → 404, VALIDATION → 400, CONFLICT → 409
  (identity handlers restyle bodies to `code`/`message`).
- `school_id` mirrors `tenant_id` in responses (ADR-027 zero translation);
  `tenant_id` never accepted from clients (`extra="forbid"` → 422);
  `version` never exposed (P4); `status` PG name-token verbatim (R-8).
- Legacy trailing-slash shape (`/academic-years/`) unchanged — the frozen
  F3 auth rows pass untouched.

## 9. Authorization (ADR-038 §10)

- Seed: `academic_years.delete` **removed** from the School Admin family
  (lines 86-89 → 3 codes: view/create/update). super_admin informational
  list had NO academic-years codes (unchanged); Teacher had none (unchanged).
- API test asserts the seed has no `academic_years.delete` anywhere.
- Unauthenticated → 401; missing permission → 403 (view/create/update
  each covered).

## 10. Empirical reconciliation — OpenAPI estimate vs live

| Metric | ADR-038 §9 estimate | Live measurement | Verdict |
|---|---|---|---|
| Paths | 85 | **85** | ✓ exact |
| Methods | 115 | **115** | ✓ exact |

The 5-method legacy surface (incl. DELETE) was replaced in place by the 4
ratified methods — net −1 method, matching the estimate **exactly** (no
reconciliation note needed — unlike BCMP-010's INFO-2, which diverged).

## 11. INFO items

- **INFO-1** — seed lag (BCMP-PC-001 pattern): the live dev-DB identity
  seed was NOT re-run; the 3-code family lands idempotently at deployment
  seed re-run. Zero code-permission drift (the seed module is the source of
  truth for future re-seeds).
- **INFO-2** — the throwaway `edunova_011` DB was created, exercised
  (roundtrip + smoke) and dropped; only the dev PG at head remains.
- **INFO-3** — legacy `classes` (uncertified, ranked last per ADR-028 §1)
  keeps its frozen reader; the close-guard probe is the ONLY new
  interaction with it (read-only COUNT).

## 12. Remaining findings

- **F-1** — no date-based auto-close engine (ADR-038 §13 v1.1 candidate —
  ratified non-goal; the legacy service had no such engine either).
- **F-2** — `find_overlapping` is an application-layer guarantee (PG cannot
  express range exclusion) — ratified as app-level (ADR-038 §13).
- **F-3** — the switch auto-close of the previous current is unguarded by
  design (R-7 legacy parity — schools switch years while the previous
  year's classes remain as records; Classes is a legacy BC).

## 13. Quality gates (final, live re-run 2026-08-06)

| Gate | Baseline (BCMP-010 CERTIFIED) | BCMP-011 | Result |
|---|---|---|---|
| pytest | 2,187/0 | **2,296/0** (295 warnings — same profile) | ✓ |
| ruff app/scripts | clean | clean | ✓ |
| mypy app/ | 578 files | **596 files** (578 + 19 new − 1 deleted) | ✓ |
| compileall | OK | OK | ✓ |
| configure_mappers | OK | OK (post `import app.main`) | ✓ |
| OpenAPI | 85 paths / 116 methods | **85 paths / 115 methods** (no DELETE) | ✓ |
| alembic heads | `e4f8a1b2c9d6` | **single head `f6b1a2c3d4e5`**, current == head | ✓ |
| PG | 34 tables / 11 enums | unchanged (additive columns only) | ✓ |
| Runtime smoke | 200/200/401/405 | openapi 200 · docs 200 · unauthed 401 · DELETE 405 | ✓ |
| Live PG smoke | students PASS | **academic years SMOKE PASS** (throwaway) | ✓ |
| Migration roundtrip | PASS (edunova_010r) | **PASS (edunova_011)** | ✓ |

New-test decomposition (109): **18 domain** + **25 application** + **21
infrastructure** + **30 API** + **4 read-repository contract row
(`academic_year` — now 23 contracts)** + **11 framework-independence walk**
(the 11-file academic_year domain package is discovered: 311 → 322).

## 14. Evidence inventory

- ADR-038 (frozen 2026-08-06) — `docs/architecture/adr/ADR-038-academic-years-domain-modernization.md`
- BCMP-011 Discovery (STOP GATE HIT / GO GATE MET) — `verification/BCMP-011_DISCOVERY_REPORT.md`
- Migration — `backend/alembic/versions/f6b1a2c3d4e5_bcmp011_academic_year_modernization.py`
- Domain — `backend/app/domains/academic_year/` (11 files)
- Application — `backend/app/application/academic_year/` (5 files)
- Infrastructure — `backend/app/infrastructure/persistence/academic_year/` (4 files)
- API — `backend/app/api/v1/academic_years.py` (replaced in place)
- Seed — `backend/scripts/seed_identity_roles.py` (3-code family)
- Smoke runbook — `backend/scripts/smoke_academic_years_pg.py`
- Tests — domain/application/infrastructure/api/read-repository (109 new)
- Frozen retained — `app/repositories/academic_year_repository.py`,
  `app/models/academic_year.py` (R-2 cascade edit), `app/exceptions/academic_years.py`
- Deleted — `app/services/academic_year_service.py` (205 LOC),
  `app/exceptions/academic.py`

## 15. Regression

- Full suite re-run after EVERY file change (final: 2,296/0).
- Frozen F3 auth rows (`/academic-years/` trailing slash) pass unchanged.
- 23 read-repository contracts pass (22 certified + academic_year).
- `class_service` import surface verified unchanged (plural exceptions +
  frozen repository reader).
- Alembic single head; dev PG upgraded; app boots; configure_mappers OK.

## 16. Remaining Findings summary

No findings against ADR-038. Three ratified non-goals recorded (F-1…F-3)
plus two INFO items. **BCMP-011 is ready for the independent certification
review (BCMP-011R — ADR-038 §14 12-item checklist).**
