# ACT-16 — Realistic demo data on the demo tenant — VERIFICATION REPORT

**Act** ACT-16 — realistic demo data on the demo tenant
**Plan** `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` §742–759, execution order **item 42**, scope **M**
**Class** READY — gated on its own DB-write authorization. Plan field 6: *"Requires its own DB-write authorization, which Product Truth states explicitly. This is the only act in the ready set that writes to a database."*
**Gate** the DB-write authorization — **discharged 2026-09-03** by the owner's engineering authorization (§1). Plan field 13's dependencies, ACT-04 and ACT-05, landed in Phase 2.
**Product Truth basis** `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` §27 / §30 safe-list **item 11**; §22 tenant isolation
**Date** 2026-09-03
**Status** **CLOSED — PASS.** Audited by the owner's reviewer on 2026-09-03 and closed on that audit.
**Migration head** `b8c9d0e1f2a3` — **unchanged**, and still a single head (42 migration files, 41 down-references, one head)
**Application changes** **none** — no file under `backend/app/` was written
**Permissions** **none new** — zero permission codes created
**Schema** **no change** — data only, confined to the demo tenant

---

## 1. Authority, and its boundary

The authorization was delivered by the owner in-session on 2026-09-03, headed *"EDUNOVA — ENGINEERING AUTHORIZATION / ACT-16 — REALISTIC DEMO DATA / OWNER AUTHORIZES THIS ENGINEERING ACT"*. Its §1 fixes the class: *"This authorization is for DEMO DATA ONLY. It is NOT a product ruling and does NOT authorize any new business capability… This is DATA SEEDING, not application feature development."*

**It has no file under `governance/`.** Every earlier act's authority is a repository document — `governance/EDUNOVA_GOV_11_TEACHER_ASSIGNMENT_API_SLICE_IMPLEMENTATION_AUTHORIZATION_ACT.md`, `governance/EDUNOVA_GOV_12_DOCUMENTATION_SYNCHRONIZATION_AUTHORIZATION_ACT.md`, `verification/ACT_11_ENGINEERING_AUTHORIZATION_STUDENT_ACCOUNT_AGGREGATE.md`, `verification/ACT_12_ENGINEERING_AUTHORIZATION_BULK_ATOMIC_ATTENDANCE.md`. This report transcribes the load-bearing clauses below instead of citing a path, and deliberately does **not** create an authorization file: writing a *pre-act* authorization document after the act has closed would backdate a governance instrument. Filing one is the owner's call and would be its own act. This is recorded as a documentary observation, not as a defect in ACT-16.

| Clause | What it required | How it was discharged |
|---|---|---|
| **§2** destination | *"Database writes are authorized ONLY for the existing dedicated EduNova DEMO TENANT… The seed MUST assert that the resolved tenant is the intended demo tenant before performing any writes. If the seed cannot prove that the target tenant is the dedicated demo tenant: STOP. Never write to an arbitrary tenant merely because a School row exists."* | `scripts/demo/context.py` resolves the demo tenant by proof and raises `DemoTenantNotProven` otherwise. Three refusal paths are pinned by test: no school, wrong name, wrong email — each asserting the message names **ACT-16 §2** and that **no row was written**. |
| **§3** what may be seeded | Only shipped, verified, non-blocked capabilities across academic, students/guardians, admission, enrollment, teachers, learning/attendance, finance, documents/reporting | `test_every_authorized_area_has_data` asserts data in every authorized area against the live census. §5.3 records the one conditional row (`refunds`) that was deliberately **not** seeded and why. |
| **§4** forbidden surfaces | An 18-item prohibition list, plus *"OD-G7 remains authoritative: occupancy = ACTIVE enrollment + current_group_id; min/max capacity remain declarations only; occupancy must not become GroupResponse; do not enforce capacity."* | `test_forbidden_surfaces_stay_untouched` digest-checks all 18 tables before and after, and asserts zero demo-tenant rows in each. **OD-G7 was not changed, reinterpreted or exercised**: the act computes no occupancy and enforces no capacity. |
| **§5** existing paths | *"Prefer existing certified handlers/services/repositories. Do NOT create a parallel database initialization architecture… Do NOT directly manufacture rows when an existing certified handler is the established creation path… Document any unavoidable direct persistence."* | One entry point, `python -m scripts.seed_demo_data`; certified handlers throughout; the single unavoidable direct write documented at its site. §2 below. |
| **§6** tenancy | Every row belongs to the demo tenant; explicit verification that no other tenant's row was modified | `scripts/demo/verify.py` §6 verification, run live; two tests re-read the database independently of it. §3.1 and §3.2. |
| **§7** idempotency | *"MUST be safely re-runnable. A second execution must not create duplicate demo records… Do not introduce a new global uniqueness rule merely for the seed. Add tests proving idempotency."* | Two consecutive live runs produced identical totals; `test_second_execution_creates_no_duplicates` and `test_interrupted_run_resumes` pin it. No uniqueness rule was added. |
| **§8** realistic but bounded | *"Do NOT create thousands of rows."* A compact scenario with a completed admission → enrollment handoff, using existing valid commands only | Virgin-schema census: **118 demo-tenant rows across 44 tables**. `test_only_reachable_states_are_reached` walks every status-history edge through the shipped transition matrix. |
| **§9** tests | *"(1) seed executes, (2) idempoten…"* — **the enumeration was truncated in delivery by a stream interruption.** Facts (1) and (2) are the only two known verbatim | Twelve facts were derived from the authorization's own clauses and each is a named test. The mapping is §4, and the derivation is disclosed rather than presented as quotation. |

---

## 2. What was built

**One entry point.** `python -m scripts.seed_demo_data`. §5 forbids a parallel database initialization architecture, and the act adds none: the ACT-16 scenario lives in the `backend/scripts/demo/` package (12 modules) and is reachable only through that script and the package's own `runner.py`.

This is asserted structurally rather than promised. `test_the_demo_has_exactly_one_entry_point` proves that the package has **no `__main__.py`**, that **no module in it contains `__main__`** — so no module is runnable on its own — and that the only two files anywhere under `backend/scripts/` calling `seed_all(` are `scripts/demo/runner.py` and `scripts/seed_demo_data.py`.

| Path | Lines | Role |
|---|---|---|
| `backend/scripts/seed_demo_data.py` | 561 | the single entry point; the pre-existing A1 pilot-readiness seed, with the ACT-16 scenario invoked last |
| `backend/scripts/demo/` | 12 modules | the scenario: `context` (§2 tenant proof), `academic`, `people`, `staff`, `admission`, `enrollment`, `learning`, `finance`, `documents`, `runner`, `verify`, `__init__` |
| `backend/tests/scripts/demo/test_seed_demo_data.py` | 668 | the §9 tests — 12 functions, 14 cases |
| `backend/tests/scripts/demo/conftest.py` | 371 | the test bed, including the **second school** that makes the §6 isolation check meaningful |

**Certified handlers wherever applicable**, per §5. The scenario drives the shipped application handlers and repositories rather than manufacturing rows: the admission pipeline moves through its own commands, the enrollment handoff runs the certified path, and the finance chain is created through the Finance BC.

**One unavoidable direct persistence, documented at its site.** The legacy `users` anchor row required by a teacher record has no certified creation path reachable from a seed; it is written directly and the reason is recorded in `backend/scripts/demo/staff.py`, as §5's closing sentence requires (*"Document any unavoidable direct persistence"*).

**No application code.** Nothing under `backend/app/` was written. Plan fields 7, 9 and 10 each hold: no application change, no schema or migration change, no new permission code. The unchanged migration head and permission count are the evidence that the act stayed inside its own layer.

---

## 3. Evidence

### 3.1 The live dev-database runs — §6 and §7

Two consecutive runs of `python -m scripts.seed_demo_data` against the development database reported **identical** figures:

```
§6 tenancy verification: PASS
tenanted tables:   67 scanned
demo-tenant rows:  2031 across 61 tables
returned ids:      51 loaded and confirmed in the demo tenant
immutable tables:  18 digest-checked
```

Identical totals across two runs is the §7 evidence in production-shaped data: the second execution created nothing and rewrote nothing.

**What the live run does not prove.** The development database holds one school. With no second tenant present, the complement check proves the seed wrote **nothing outside the demo tenant** — it does **not** prove that a second tenant was protected, because there was none to protect. The seed's own report says so in those terms rather than overclaiming. **The second-tenant protection evidence comes from the test database (§3.2), not from the live environment.**

### 3.2 The tests — and the second school

`backend/tests/scripts/demo/test_seed_demo_data.py` — **12 test functions / 14 cases, all passing**, under **both** fixed (`-p no:randomly`) and random ordering, in roughly 18 seconds.

The test bed provisions a **second school**, which is what the live environment cannot supply. Only with a second tenant in the database does *"no other tenant's row was modified"* have content: `test_no_other_tenant_row_is_touched` establishes a non-degenerate baseline (the second tenant genuinely owns rows), fingerprints them, runs the seed, and asserts the fingerprints are byte-identical afterwards and every one of that tenant's ids still resolves.

The tests **re-read the database** rather than trusting the seed's own report — a test that asserted on the reporter would be testing the reporter. And **one test, one seed run**: each case seeds into a freshly truncated schema, which is what makes the ordering-independence result meaningful.

The module migrates its own scratch database (`edunova_test_act16`, `alembic upgrade head`) because `Base.metadata` registers only **57 of the 77 live tables**. A fingerprint built from the metadata would silently skip 20 tables, several of them on §4's forbidden list — so the check would pass by not looking. The scratch database never collides with the suite's `edunova_test`.

### 3.3 Scale — §8

Virgin-schema in-test census: **118 demo-tenant rows across 44 tables.** §8 says *"Do NOT create thousands of rows"*; this is two orders of magnitude inside that bound while still exercising every authorized area.

### 3.4 Suite and lint

| Gate | Command | Result |
|---|---|---|
| Full backend suite, with the new module present | `python -m pytest -q` | **4457 passed, 4 skipped**, exit code **0** (666.18 s) |
| Lint — the act's own paths | `python -m ruff check scripts/demo/ tests/scripts/` | **All checks passed** |
| Single Alembic head | migration graph — 42 revisions, 41 down-references | **`b8c9d0e1f2a3`**, one head, **unchanged** |

`scripts/seed_demo_data.py` retains **4 pre-existing ruff findings** (I001 ×3, B009) that predate this act and were deliberately left untouched: fixing them would have been unrelated churn inside a seeding authorization.

---

## 4. The twelve facts and their tests

§9's enumeration was truncated in delivery. Facts (1) and (2) are verbatim; the remaining ten were derived from the clauses named in the left column. The mapping is reproduced in the test module's own docstring, so the derivation travels with the code rather than living only here.

| Clause | Fact | Test |
|---|---|---|
| §9(1) | the seed executes | `test_seed_executes` |
| §9(2) | a second execution duplicates nothing | `test_second_execution_creates_no_duplicates` |
| §7 | an interrupted run resumes | `test_interrupted_run_resumes` |
| §2 | an unproven tenant stops the seed | `test_refuses_to_seed_when_tenant_unproven` (3 cases: no school, wrong name, wrong email) |
| §2 | the demo code cannot be ambiguous | `test_the_demo_code_cannot_be_ambiguous` |
| §6 | every seeded row is the demo tenant's | `test_every_seeded_row_carries_the_demo_tenant` |
| §6 | no other tenant's row was touched | `test_no_other_tenant_row_is_touched` |
| §4 | the forbidden surfaces stay untouched | `test_forbidden_surfaces_stay_untouched` |
| §8 | only reachable states are reached | `test_only_reachable_states_are_reached` |
| §3 | every authorized area has data | `test_every_authorized_area_has_data` |
| §3 | no document data source was invented | `test_no_document_data_source_was_invented` |
| §5 | the demo has one entry point | `test_the_demo_has_exactly_one_entry_point` |

Two of these deserve their mechanism recorded, because each would otherwise be satisfiable by accident. **§8's reachability test** walks every `admission_request_status_history` edge and asserts `AdmissionStatus(from_status).can_transition_to(AdmissionStatus(to_status))` against the shipped A1 §19.4 matrix, so no impossible combination can be seeded even by a future edit; it also asserts every seeded enrollment is `ACTIVE` on the one seeded group, and that the `ENROLLED` request points at the student the handoff actually produced. **§3's invented-source test** carries a teeth check: it inserts an `INVENTED_SOURCE` row, confirms the detector reports it, and rolls back — so a check that could never fail is ruled out.

---

## 5. Findings

Three findings. One was fixed inside the act. Two are registered here as follow-ups and are **not** fixed by ACT-16 — neither is an ACT-16 defect, and neither is inside a seeding authorization to repair.

| Id | Finding | Status |
|---|---|---|
| **F-16-1** | `certificate_configs` and `receipt_configs` were rewritten on every run | **CLOSED** — fixed inside ACT-16 |
| **F-16-2** | **LEGACY-ISSUE: Student model `tenant_id` mapping mismatch** | **OPEN / FOLLOW-UP** |
| **F-16-3** | **DEV-DB: Interrupted ACT-16 seed debris pending owner-approved cleanup** | **PENDING OWNER DECISION** |

### F-16-1 — configuration rows rewritten on re-run — CLOSED inside ACT-16

`ConfigureReceiptHandler` and its certificate counterpart call `apply_update` unconditionally, so a second run bumped `updated_at` on rows it already agreed with. It produced no duplicate and no visible symptom, but it is a §7 violation on the letter of *"a second execution must not create duplicate demo records"* read together with the digest evidence: the run was not idempotent.

Fixed in `backend/scripts/demo/documents.py` by probing `get_by_tenant` first and writing only on a genuine difference. **The fix is in the seed, not in the handler** — changing `ConfigureReceiptHandler` would have been application-code work that this authorization does not grant. This is what `test_second_execution_creates_no_duplicates` caught, and the fix is why the two live runs are identical.

### F-16-2 — LEGACY-ISSUE: Student model `tenant_id` mapping mismatch — OPEN / FOLLOW-UP

**Not an ACT-16 defect.** ACT-16 surfaced it; it belongs to legacy-model hygiene and must be handled independently.

**The facts.**

- The database column **`students.tenant_id` is `NOT NULL DEFAULT ''`** — `backend/alembic/versions/e4f8a1b2c9d6_bcmp010_student_modernization.py:47–55`, `sa.Column("tenant_id", sa.String(length=36), nullable=False, server_default=sa.text("''"))`.
- That migration backfills **once**, at upgrade time — `UPDATE students SET tenant_id = school_id WHERE tenant_id = ''` (`:57–59`, per ADR-027 *school_id IS tenant_id*). The `''` server default remains in force for **every later insert**, and nothing backfills again.
- **The legacy model `backend/app/models/student.py` does not map or use `tenant_id`.** It maps `school_id` only (`:44`).
- Therefore **direct creation through that legacy model alone can produce `tenant_id = ''`**.
- **Such a row is not associated with a tenant and can evade tenant fingerprints.** A tenancy scan that resolves `students` by `tenant_id` — the ADR-027 column the certified repositories filter on — places an `''` row in *no* tenant's fingerprint at all.
- **The certified path is correct today.** `SqlAlchemyStudentRepository` filters every query and write by `tenant_id`, writes `school_id` from the aggregate tenant, and `add()` raises `ValueError("add() requires a tenant_id")` without one. A student created the certified way carries both columns.
- **ACT-16's test fixture sets `tenant_id` explicitly** — `provision_other_school` in `backend/tests/scripts/demo/conftest.py` issues an explicit `UPDATE` after the ORM flush, with the reason recorded in its docstring. Without it the second school's student belonged to no tenant, and the isolation check would have been watching nothing. **That fixture line is the reason the §6 evidence in §3.2 is real.**

**Why it matters beyond the fixture.** The seed is not the exposure. Any code path that creates a student through the legacy model — present or future — writes a row that tenant-scoped reads cannot see and tenant-isolation checks cannot count. The mismatch is between the schema's expectation and one model's mapping, so it is architectural.

**NOT FIXED.** ACT-16 changed no application code, no model, no migration and no schema. `backend/app/models/student.py` was not opened for writing. Deciding whether the fix is a model mapping, a schema constraint tightening, or a legacy-path retirement is outside a demo-data authorization.

### F-16-3 — DEV-DB: Interrupted ACT-16 seed debris pending owner-approved cleanup — PENDING OWNER DECISION

An ACT-16 development run was **interrupted at approximately 10:26 on 2026-09-03**, before the pipeline finished, and left two rows in the development database.

**The rows have NOT been deleted.** Deletion is destructive, and ACT-16 authorized **seeding only** — not destructive cleanup. Cleanup SQL was offered to the owner and deliberately not executed.

| Row | Identity | Detail |
|---|---|---|
| `admission_requests` | `3fba1ed6-a1fa-4590-9e05-6a9e308fffd6` | state **CONFIRMED**, name **Amina Benali**, pointing at **STU-DEMO3** (student uuid beginning `7644bdc3-…`) |
| `student_guardians` | `2934d980-e84f-4b05-b694-714376f33298` | relationship **MOTHER**, guardian **Farida Benali**, student **STU-DEMO3** |

Children of the orphan request: **3 status-history rows, 2 contact attempts, 1 placement test, 0 management decisions.** Every foreign key referencing `admission_requests` is `ON DELETE CASCADE`, so the children follow the parent whenever the owner rules on it.

**The orphan is inert, and this is established rather than assumed.** `CONFIRMED` has no edge back to anything the seed searches for, so **the current ACT-16 seed probes do not adopt it**. It **does not affect the two-run idempotency result** — both live runs reported the same 2031 demo-tenant rows and §6 PASS with the debris in place. And **the subsequent run created the intended fresh request, which reached `ENROLLED`**.

**The database also contains legitimate historical rows that must NOT be classified as debris.** These are explicitly preserved as *not* debris:

- the **2026-08-15 `CANCELLED`** admission request;
- the **2026-08-28 `CONFIRMED`** admission request;
- the guardian row beginning **`9f3a970e-…`** — the current seed **adopts** it as Guardian B;
- the **four `PENDING` / `PAUSED` / `WAITING_PLACEMENT` enrollments on STU-DEMO1/2/3 from 2026-08-15..17**.

A consequence worth recording, so that a later reader does not mistake it for a contradiction: the development database holds **more** admission requests than the seed creates. The seed's own set is **7**. The surplus is the two historical requests, the orphan, and the fresh `ENROLLED` request from the completing run. **The reproducible proof of the seed's shape is the test module, not this database.**

**NOT DELETED.** No `DELETE`, no `UPDATE`, no `INSERT` was issued against the development database by this closeout, and none by ACT-16 outside the demo tenant.

---

## 6. What ACT-16 did not do

**§4's prohibitions held, by digest.** All 18 tables on the forbidden list were fingerprinted before and after the seed and are byte-identical, and each carries **zero** demo-tenant rows. The test additionally asserts that every table named on §4's list still exists, so a forbidden surface cannot pass the check by having quietly disappeared.

**OD-G7 was not changed or reinterpreted.** Occupancy remains ACTIVE enrollment + `current_group_id`; min/max capacity remain declarations; occupancy did not become part of `GroupResponse`; no capacity is enforced. The act computes no occupancy figure at all.

**Deliberate omissions, each documented at its site in the package** — recorded here so that a later audit does not read an absence as an oversight: `teacher_subject_capability` (GOV-11 §3); payroll and `salary` (§4); lesson cancel / postpone / reschedule and any recurrence (§4); nonzero `discount_amount` (§4); `CancelContract` (§8); ABSENT attendance; certificate revoke / reissue and template retire (§8); `excel_schema` on T2 definitions; and `document_type` never passed to a generate command (§3).

**No refund row.** §3 permits one *"ONLY if the existing verified finance surface supports a safe demo record"*, which makes it the single conditional row in the act. `refunds` is therefore deliberately absent from the §3 coverage test's authorized-area map: requiring it would convert a permission into an obligation.

**No capability was implemented.** No endpoint, no command, no permission code, no schema change, no business rule. Seeding a row for a blocked capability would assert that the capability exists — plan field 15's stated risk — and none was seeded.

---

## 7. Closeout

ACT-16 is **CLOSED — PASS**, on the owner's reviewer's audit of 2026-09-03. Execution order **item 42** is discharged; its gate, a DB-write authorization, was granted on that date and is transcribed in §1.

Two follow-ups leave this act open elsewhere and are registered above: **F-16-2** (`OPEN / FOLLOW-UP`) and **F-16-3** (`PENDING OWNER DECISION`). Neither is fixed, and neither is an ACT-16 defect.

```
ACT-16                        = CLOSED / PASS (order item 42; DB-write authorization discharged 2026-09-03)
ENTRY POINTS                  = 1 (python -m scripts.seed_demo_data)
PARALLEL DB INIT ARCHITECTURE = NONE
§6 TENANCY VERIFICATION       = PASS (67 tenanted tables, 2031 demo rows / 61 tables, 51 ids, 18 digests)
§7 IDEMPOTENCY                = PROVEN (two identical live runs; 2 tests)
SECOND-TENANT PROTECTION      = PROVEN IN THE TEST DATABASE, NOT IN THE ONE-TENANT LIVE ENVIRONMENT
TESTS                         = 12 functions / 14 cases, fixed AND random order
BACKEND SUITE                 = 4457 passed, 4 skipped, exit 0
IN-TEST CENSUS                = 118 demo rows / 44 tables (§8 bound honoured)
MIGRATION HEAD                = b8c9d0e1f2a3, single, UNCHANGED
APPLICATION CODE / SCHEMA / MIGRATION / PERMISSIONS = UNCHANGED
FORBIDDEN SURFACES SEEDED     = NONE (18 digest-checked)
OD-G7                         = UNCHANGED, NOT REINTERPRETED
F-16-2 STUDENT TENANCY        = OPEN / FOLLOW-UP — NOT FIXED
F-16-3 DEV-DB DEBRIS          = PENDING OWNER DECISION — NOT DELETED
DB MUTATIONS BY THIS CLOSEOUT = 0
STOP
```




