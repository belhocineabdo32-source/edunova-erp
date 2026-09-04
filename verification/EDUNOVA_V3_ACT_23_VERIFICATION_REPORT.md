# ACT-23 Verification Report — `requires_placement_test` on Program

| Field | Value |
|---|---|
| **Act** | ACT-23 — `requires_placement_test` on Program |
| **Plan** | `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` §939–956 (execution order item **33**, scope **M**) |
| **Governing authorization** | **ADR-033 §20 (Amendment A2)**, ratified 2026-08-24 — the column itself authorized by **ADR-031 §9 as narrowed by A2 §20.8**; ADR-044 §6 narrowed identically |
| **Date** | 2026-08-26 |
| **Status** | **COMPLETE — verified** |
| **Migration head** | `e5f6a7b8c3d4` — single head confirmed |

---

## 1. Verification gates

| Gate | Command | Result |
|---|---|---|
| Backend suite | `python -m pytest -q` | **3719 passed, 4 skipped** |
| Frontend typecheck | `npm run typecheck` | **clean** (`tsc -b --noEmit`, no output) |
| Frontend tests | `npm run test -- --run` | **41 files, 346 tests passed** |
| Migration head | `python -m alembic heads` | **`e5f6a7b8c3d4 (head)`** — single |

Program coverage after the act:

| Suite | Count |
|---|---|
| `tests/domains/program` | **81 passed** (+11 in `test_program_domain.py`) |
| `tests/application/program` | **32 passed** (+7) |
| `tests/api/business/test_programs_api.py` | **27 passed** (+9) |
| `tests/infrastructure/program/test_program_placement_flag_migration.py` | **7 passed** (new file) |
| `frontend/src/screens/AcademicConfigUX.test.tsx` | **13 passed** (+5) |

The act adds **34 backend tests** (11 domain + 7 application + 9 API + 7
migration) and **5 frontend tests**, bringing the measured totals to 3719
backend and 346 frontend. No test was skipped, weakened or deleted to make a
suite pass. Nothing was staged or committed, and
`EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` is unmodified.

---

## 2. What was implemented

### 2.1 One DDL item — exactly one released column

`backend/alembic/versions/e5f6a7b8c3d4_act23_program_requires_placement_test.py`,
`down_revision = "d4e5f6a7b2c3"` (ACT-21):

```python
op.add_column("programs", sa.Column("requires_placement_test", sa.Boolean(),
                                    nullable=False, server_default=sa.false()))
```

That is the whole DB change. `BOOLEAN NOT NULL DEFAULT false`, matching field 9
verbatim. Nothing is added to `levels`, `curricula` or `scopes`; no table is
created; no enum is created or extended.

**The server default is kept, not dropped after back-fill.** Three reasons:
§20.6 specifies `DEFAULT false` as part of the column's definition; SQLite's
`ALTER TABLE … ADD COLUMN … NOT NULL` requires a default at all; and existing
raw-SQL `INSERT INTO programs (…)` statements in the suite
(`tests/api/business/test_classes_api.py`,
`tests/infrastructure/program/test_fnf_reparenting_migration.py`) and the
PostgreSQL smoke scripts omit the column and must keep working unchanged. A
migration test asserts a post-upgrade insert that omits the column still lands
`false`, so the default cannot be silently removed later.

### 2.2 Layers

`programs` is a modernized BC (BCMP-004 / ADR-031) carrying both a core
`Table` used by the DDD repository and an ORM model used by
`Base.metadata.create_all`, so the one column threads through ten files:

- **Domain** — `Program.requires_placement_test: bool = False` on the
  dataclass, on `create()`, and inside `_MUTABLE_DETAILS`. The allowlist is the
  enforcement point: it is what keeps `PlacementPolicy` and any scoring field
  out of `update_details`.
- **Event** — the existing **v1** `ProgramCreated` payload gained
  `requires_placement_test: bool = False`. No v2 event was minted: §20.8's
  released list contains no Program event, and the flag is a column, not a new
  fact about the aggregate's identity.
- **Application** — `ProgramDTO` and `CreateProgramCommand` each gained the
  defaulted field; `_program_dto` and `CreateProgramHandler.handle` pass it
  through. **No `SetPlacementRequirement` command** — the flag is a mutable
  detail of the program, set by the ordinary update path.
- **Persistence** — the core `programs` Table column (`server_default=false()`),
  both directions of the mapper, and the ORM model
  (`default=False, server_default=false(), nullable=False`).
- **API** — `ProgramBase.requires_placement_test: bool = False`,
  `ProgramUpdate.requires_placement_test: bool | None = None`, `_to_response`
  maps it, `create_program` forwards it. **No new endpoint.**
- **Frontend** — `Program.requires_placement_test: boolean` (required, because
  the column is NOT NULL and always serialized) and
  `ProgramPayload.requires_placement_test?: boolean`; a "Placement test" select
  on `ProgramForm`; a "Placement test" column on `ProgramsList`.

### 2.3 `ProgramDTO` field ordering

`requires_placement_test` sits **after `version: int`** in the DTO, not beside
`is_active`, purely because a dataclass cannot declare a non-default field after
a defaulted one. Every call site is keyword-based, so ordering is invisible
outside the class; a comment records why it is where it is.

---

## 3. Outward-facing behaviour changes

### 3.1 One response key, no new route, no new permission

The `Program` response gains exactly one key. An API test asserts the response
key set for **exact equality**:

```
{id, school_id, code, name, description, display_order,
 is_active, requires_placement_test, created_at, updated_at}
```

`version` stays absent (ADR-028 P4 — the concurrency token is never exposed).
No path, method or permission code was added: the flag is written by
`programs.update` and read by `programs.view`, which is what field 10 rules and
what §20.9 permits (**zero new permission codes**). Two API tests prove the
gates bite: a principal holding `programs.view` + `programs.create` gets **403**
when setting the flag, and a principal without `programs.view` gets **403**
reading it.

### 3.2 The flag gates nothing

Field 12's third clause: *"the flag alone gates nothing yet, since the gate is
ACT-25."* Asserted at three layers — on the aggregate (a program requiring a
placement test still deactivates and still deletes), in the application layer
(deletion is unaffected), and over HTTP (deactivate **200**, delete **204** with
the flag set). Admission is untouched: nothing was added to
`admission_requests`, and no admission handler reads the flag.

### 3.3 PUT semantics

`ProgramUpdate.requires_placement_test` is `bool | None = None` and the router
uses `model_dump(exclude_unset=True)`, so a PUT that omits the field leaves it
as it was. Setting and clearing both work and both bump `version`; setting the
same value twice is a no-op that does not bump. Clearing is deliberately
**unguarded** — there is no placement result yet that could be stranded, because
ACT-24 has not run.

### 3.4 Frontend

`ProgramForm` gains a two-option select — "Not required" / "Required" — with a
muted hint that scheduling the test and recording its result happen on the
admission request, not here. The control declares **whether**, never **how**: a
frontend test asserts there is no score, band, threshold or fee input on the
form, and that the POST body's placement-related keys are exactly
`["requires_placement_test"]`. `ProgramsList` shows `Required` or an em dash.

The certified `ProgramCreate` payload assertion was updated in place from five
keys to six; it remains an exact-equality assertion, so an unauthorized seventh
field would fail it.

---

## 4. Field 11 — tests required, item by item

| Field 11 requirement | Where | Result |
|---|---|---|
| Domain tests | `TestProgramRequiresPlacementTest` (11) | default false; explicit true honored; event carries the flag; update sets/clears with `changed == {"requires_placement_test": (False, True)}`; same-value no-op |
| Application tests | `TestProgramRequiresPlacementTest` (7) | create defaults false; create **persists** the flag (re-read through `GetProgramByIdHandler` + `SqlAlchemyProgramRepository`, proving the mapper round-trip); update sets then clears (v2, v3); omission leaves it untouched |
| API tests | `TestProgramRequiresPlacementTestFlag` (9) | create/read/list; PUT set and clear; permission gates; exact response-key equality; forbidden placement keys in the body ignored |
| Migration tests | `test_program_placement_flag_migration.py` (7) | upgrade/downgrade/re-upgrade; NOT NULL; single head; `down_revision` chain |
| **Existing programs default to not requiring a test** | `test_existing_programs_default_to_not_requiring_a_test` | inserts a legacy program at `d4e5f6a7b2c3`, upgrades, asserts the back-filled value is falsy and the row otherwise byte-identical; then inserts a post-upgrade row omitting the column and asserts it too lands `false` |

Beyond field 11, the migration file adds
`test_the_flag_is_not_added_to_curricula_levels_or_scopes` and
`test_the_revision_releases_exactly_one_column` — the latter asserts no table
was created, ACT-24's three `admission_placement_*` tables are absent, no
`programs` column name contains `policy`/`score`/`band`/`grade`/`threshold`/
`mapping`/`fee`/`price`/`amount`/`retake`/`recommended_level`, and the before/
after column sets differ by exactly `{requires_placement_test}` (computed on a
scratch DB).

The domain suite carries the tightest guard in the act:

```python
placement_attrs = {name for name in vars(p) if "placement" in name.lower()}
assert placement_attrs == {"requires_placement_test"}
```

A `PlacementPolicy` attribute, a scoring field or a per-level flag on the
aggregate fails this test the moment it appears.

---

## 5. Field 12 — acceptance criteria

| Criterion | Status |
|---|---|
| The flag is settable and readable | **Met** — POST accepts it, PUT sets and clears it, GET and the list return it, and the value survives a repository round-trip |
| No existing program changes behaviour | **Met** — the column back-fills to `false` and the migration test asserts the legacy row is otherwise untouched; every pre-existing program test passes unmodified |
| The flag alone gates nothing yet | **Met** — §3.2; asserted at domain, application and HTTP layers |

---

## 6. Field 14 — explicit non-goals, confirmed not built

| Non-goal | Confirmed by |
|---|---|
| No placement-test entity | ACT-24's `admission_placement_*` tables asserted absent by the migration test |
| No result | No result column, field or route anywhere in the act |
| No gate (ACT-25) | §3.2 — three layers of tests |
| No fee (CR-A6, blocked by GOV-09) | Forbidden-substring scan covers `fee`/`price`/`amount`; the form has no fee input |
| **No `PlacementPolicy`** | The `_MUTABLE_DETAILS` allowlist, the `hasattr` loop, and the `vars()` equality guard |
| **No per-level or per-curriculum flag** | `test_the_flag_is_not_added_to_curricula_levels_or_scopes` |
| No new permission code | §20.9 / field 10 — the act adds zero codes; no seed script was touched |

---

## 7. Field 15 — the named risk

> *"Defaulting to true would gate every existing program and halt admissions."*

Four independent defences:

1. the dataclass default is `False` and a domain test asserts it;
2. the DDL default is `sa.false()` and a migration test asserts a back-filled
   legacy row is falsy;
3. the ORM model carries both `default=False` and `server_default=false()`, so
   neither the ORM path nor a raw `INSERT` can produce a true;
4. the Pydantic default is `False`, so a POST that omits the field creates a
   program that requires nothing — asserted over HTTP.

The load-bearing nature of the default is recorded as a comment on the entity
field and in the migration docstring, so the next reader cannot mistake it for
cosmetic.

---

## 8. Collateral repair — 13 pinned single-head assertions and one ORM-backed test

Two classes of pre-existing test needed updating because the chain head moved:

- **13 single-head assertions.** Twelve migration test files assert
  `heads == [<literal>]`; each was moved to `"e5f6a7b8c3d4"` with a comment
  noting the chain head moved and that the invariant being guarded is
  *single-head*, not any particular revision id. The thirteenth
  (`test_admission_management_decisions_migration.py`) compared against its own
  `NEW_REVISION` constant and now compares against the literal head.
- **`tests/infrastructure/program/test_fnf_reparenting_migration.py::test_fnf_new_records_resolve_and_legacy_not_revalidated`.**
  This test pins the schema at a mid-chain revision and then drives the **ORM**
  `ProgramRepository`, so it failed with `no such column:
  programs.requires_placement_test`. Fixed by running the chain to `head` after
  the re-parent and before opening the ORM session: everything between is
  additive (ADR-028), so the seeded re-parented state is preserved while the ORM
  can SELECT. The sibling raw-SQL test still pins the FNF revision exactly and
  was not touched.

This was the only backend failure in the act, and it was a schema-vs-ORM
mismatch in a test, not a defect in the change.

---

## 9. Residual items and follow-ups

1. **ACT-24 is the dependent successor** — Admission placement test, result and
   recommended level. It records this flag as `requires_flag_at_scheduling`.
   Nothing in ACT-23 anticipates it: no table, no column, no route.
2. **ACT-25 owns the gate.** Until it lands, a program can declare that it
   requires a placement test and admission will not enforce it. That is the
   plan's staging, not an omission.
3. **The 500 DA placement fee (CR-A6) stays blocked** behind GOV-09. No fee
   surface exists to be repurposed.
4. **Clearing the flag is unguarded** and must be revisited when ACT-24 creates
   placement results, since clearing will then be able to strand one.
5. **`ProgramCreated` is still v1.** If a consumer ever needs to distinguish a
   pre-ACT-23 event from a post-ACT-23 one, the defaulted field is
   indistinguishable from an absent one. There are no in-tree consumers today.

---

## 10. Files touched

**New:**

```
backend/alembic/versions/e5f6a7b8c3d4_act23_program_requires_placement_test.py
backend/tests/infrastructure/program/test_program_placement_flag_migration.py
```

**Modified (backend):**
`app/domains/program/entities/program.py`,
`app/domains/program/events/program_created.py`,
`app/application/program/{dtos,commands,handlers}.py`,
`app/infrastructure/persistence/program/{program_table,program_mapper}.py`,
`app/models/program.py`, `app/schemas/program.py`, `app/api/v1/programs.py`,
`tests/domains/program/test_program_domain.py`,
`tests/application/program/test_program_application.py`,
`tests/api/business/test_programs_api.py`,
`tests/infrastructure/program/test_fnf_reparenting_migration.py`,
plus the 13 pinned single-head assertions listed in §8.

**Modified (frontend):** `src/api/client.ts`, `src/screens/ProgramForm.tsx`,
`src/screens/ProgramsList.tsx`, `src/screens/AcademicConfigUX.test.tsx`,
`src/screens/StudentDetail.test.tsx`.

---

## 11. Conclusion

ACT-23 is complete and verified. A Program can now declare that it requires a
placement test, through exactly one released column — `programs.requires_placement_test`,
`BOOLEAN NOT NULL DEFAULT false` — and nothing else: no `PlacementPolicy`, no
policy object, no per-level flag, no result, no fee, no gate, no route and no
permission code. The `false` default is defended at four layers, so no existing
program's behaviour changed and admissions cannot be halted by this act. The
flag is settable via `programs.update`, readable via `programs.view`, visible on
the program form and in the programs list, and it gates nothing — the gate is
ACT-25.

Backend 3719 passed / 4 skipped, frontend 41 files / 346 tests, typecheck clean,
single migration head `e5f6a7b8c3d4`. Nothing staged or committed.

**Next in the plan's execution order:** item 34, ACT-24 — Admission placement
test, result and recommended level, which consumes this flag. ACT-20 (item 30)
stays blocked on the demand threshold; items 38–40 stay blocked behind
GOV-04/GOV-05/GOV-10; ACT-15 and ACT-16 run last.
