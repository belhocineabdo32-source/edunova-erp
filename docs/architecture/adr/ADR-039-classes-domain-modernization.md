# ADR-039 — Classes Domain Modernization Strategy

| | |
|---|---|
| **Status** | **APPROVED → FROZEN** |
| **Date** | 2026-08-06 |
| **Governing** | BCMP Constitution v1.0 (FROZEN) — 7-phase lifecycle, §2.3 boundary rule, §5 architecture rules, §6 migration rules; ADR-028 Option D (hardened legacy — separate approval required); ADR-028 §1 roadmap (Classes ranked **last** — leaf context; its only modernization surface is a frozen-reader consumer of earlier BCs); ADR-038 R-3/R-4 (Academic Years close-guard consumer; frozen reader for legacy `class_service`); BCMP-012 Discovery (STOP GATE HIT / GO GATE MET — Classes; Decision Matrix D-1…D-4: **Option A** — one-BC modernization) |
| **Sequence** | ADR-038 → ADR-039 (14 → **15 APPROVED**) |
| **Precedes** | BCMP-012 implementation |
| **Type** | Domain Modernization (A-additive: live table + additive columns; no new tables, no new enums) |

**Mode: GOVERNANCE ONLY.** This document contains no code, no schema
changes, no migrations, no commits. Every decision is justified only by the
authoritative BCMP-012 Phase 0 inputs — `verification/CLASSES_BUSINESS_
DISCOVERY.md` (evidence E-1…E-12), `verification/BOUNDARY_DISCOVERY.md`
(§1–§9), `verification/DISCOVERY_DECISION_MATRIX.md` (D-1…D-4),
`verification/DISCOVERY_OPEN_QUESTIONS.md` (OQ-1…OQ-10), supplemented by the
live repository re-execution performed for this decision (import/consumer
grep below) — plus the approved ADRs ADR-025…ADR-038 and ADR-021, the
BCMP Constitution v1.0, and Architecture History v1.0. No assumption is
made; every verdict carries evidence.

---

## 1. Context

Classes is the **last live hardened-legacy surface** on the ADR-028 §1
roadmap (option-D surfaces: `students` ✓, `classes` ← this cycle, `subjects`
✓, `academic_years` ✓). The BCMP-012 Discovery produces the definitive
picture (E-1…E-12):

- **Live table `classes`** — 14 columns, **0 rows**, pkey +
  `ix_classes_school_id` / `ix_classes_program_id` / `ix_classes_academic_year_id`
  and **`uq_class_code_per_school (school_id, code)` ALREADY present** — the
  DB half of code-uniqueness dual enforcement is pre-solved; FK→`schools`,
  FK→`programs`, FK→`academic_years` (all NOT NULL); **no `tenant_id`, no
  `version`, no status enum** — the only lifecycle signal is the boolean
  `is_active` (E-1).
- **Pure leaf — zero dependency surface**: 0 tables carry a `class_id`
  column; 0 FK constraints point at `classes.id`; modern BCs verified
  class-free (groups anchors subject/program/level; learning_sessions
  anchors group + free-text `room`; enrollments anchor group; attendance,
  admission, assessment, students, finance — none reference classes)
  (E-2, E-10).
- **The single modernized-context relationship is a read-only consumer
  guard**: the Academic Years close-guard `count_references` (ADR-038 R-3)
  counts tenant-scoped Class rows via a raw probe over the legacy `classes`
  table scoped `school_id == tenant_id` (E-11). That probe lives in the
  BCMP-011 infrastructure and imports the legacy `app/models/class_model.py`
  (re-verified live: `academic_year_repository.py:19`) — read-only, never
  writes.
- **Legacy runtime (E-3/E-4/E-12)**: `app/api/v1/classes.py` mounted
  (main.py) — `GET/POST /classes`, `GET/PUT/DELETE /classes/{class_id}`;
  permission-gated `classes.view/create/update/delete`; **physical DELETE
  live (DEP 204)** — **the last untouched R-1 divergence of the whole
  program** (E-3, BR-1 HIGH). Single writer = `ClassService` (189 LOC).
- **Frozen legacy readers held hostage**: the legacy `app/repositories/
  academic_year_repository.py` + `exceptions/academic_years.py` (plural) —
  frozen at ADR-038 R-4 — and the legacy `app/repositories/
  program_repository.py` (frozen since the BCMP-004 cycle) — exist today **only
  because the legacy `class_service` probes Program + Academic Year
  existence** (E-4, BOUNDARY_DISCOVERY §6). Importer re-verification for
  this ADR:
  - `repositories.academic_year_repository` → **importer = class_service
    only** ⇒ RETIRES with this cycle.
  - `exceptions.academic_years` (plural) → **importer = class_service only**
    ⇒ RETIRES with this cycle.
  - `repositories.program_repository` → **NOT class_service-only**: the
    certified Admission (ADR-033) and Group (ADR-030) application handlers
    plus the retained legacy services import it as their READ-ONLY
    same-tenant reference probe (library-probe comment ADR-033 §5.4/§8,
    ADR-030 §4). ⇒ **Frozen retention continues**; deleting it would be
    cross-BC ownership drift on certified code. This is an evidence-based
    **correction** of the boundary discovery's "both readers retire"
    phrasing (the reader that retires fully is the academic-year pair; the
    program reader survives for the certified Admission/Group probes).
  - `repositories.class_repository` + `exceptions.classes` → importer =
    class_service only ⇒ RETIRE with this cycle.
- **Zero dedicated tests** for the surface (E-7); the frozen F3
  authorization rows cover the routes only.
- **No migration ever touched the table** — defined only in migration
  `ff5db1e83255` (initial); class source files zero-diff since `c5cf391`
  (E-8/E-9).
- **Catalog semantics** (E-1, E-5): `code` ≤20, `name` ≤100,
  `description` ≤255 (NULL), `capacity` ≥1 (default 30), `display_order`
  ≥1 (default 1), `is_active` bool (default true); no room/schedule/
  timetable/teacher/level columns.
- **Permissions (E-6)**: School Admin owns the full surface
  `classes.view/create/update/delete`; Teacher has **no** classes codes;
  super_admin informational list does not include classes (BR-AUTHZ-07
  bypass).
- **ADR-028 Option D approval gate**: this ADR is the separate approval
  required to modernize the last option-D surface; the BCMP-012 Discovery
  returned **STOP GATE (option-D approval required) + GO GATE met**
  (single table, 0 rows, database-unique pre-existing, pure leaf, zero-test
  surface, lowest-risk cycle to date — BCMP-011 parity).

### Open questions resolved at the ADR phase (OQ-1…OQ-10, read-only inputs)

| # | Question | Resolution (this ADR) |
|---|---|---|
| OQ-1 / BR-1 | Future consumers? | Guarded soft-terminal ratified (R-1): `is_active` is the only terminal; the delete-guard is **structural** — a future consumer is only legal via a ratified ADR (Constitution §2.3/§1), which adds the consumer row to this ADR's close-guard registry at that moment; today the registry is empty (E-2/E-10) — nothing invented. |
| OQ-2 / D-1 | Class vs Group semantics | Two co-vertical containers, **never merged** (Decision D-1 Option C rejected): Class = program+year-scoped bucket (code/name/capacity single/display_order, no status machine); Group = subject/level anchored 6-state context (ADR-030). Vocabulary kept clean. |
| OQ-3 / BR-4 | No `level_id` on Class vs Group | **Absence is correct** — Class anchors program only; the catalog is verbatim parity (E-1). No level added (D1 — no invented anchor). |
| OQ-4 | Capacity administrative or headcount? | **Administrative nominal bound** (≥1, defaulting 30) — no count enforcement exists or is invented (D-4 skip; a "capacity ≥ headcount" rule would be a D1 invention with zero production evidence — E-1/E-2). |
| OQ-5 | Silent deactivate + delete coexist? | Deactivate (`is_active=false` via PUT) becomes the **only** terminal; DELETE and `classes.delete` are removed (R-1/R-6). |
| OQ-6 | Future operators? | Ratified family stays School Admin–only (3 codes); super_admin informational list unchanged (BR-AUTHZ-07); Teacher — none. A future "class manager" role is a separate RBAC change, not this ADR. |
| OQ-7 | Year-end behavior vs close-guard | The certified year close-guard (ADR-038 R-3) **stays**: a year cannot close while tenant-scoped Class rows exist (consumer guard, read-only; survives on the retained catalog model). No new invention — Classes does not auto-close; years close when rows are edited/disabled by the school (`is_active` only, no deletions). |
| OQ-8 | `display_order` meaningful? | **Legacy-parity**: stored, boundary-validated (≥1), ordering applied at list time by the ratified stack for deterministic presentation (parity with the schema's intended sort; the legacy list's missing order is a parity bug fixed by explicit order-by). |
| OQ-9 | Rooms/timetables/shifts? | **Out of scope forever-until an ADR** — no such concept exists anywhere in the catalog (room = free text on `learning_sessions`); NOT invented (vocabulary freeze). |
| OQ-10 | Why 0 rows? | Schema-only table (never operated in dev); risk context only — makes the migration trivially safe and the surface fully speculative; no behavioral change. |

---

## 2. Problem Statement

The `classes` surface is the last hardened-legacy CRUD island carrying the
entire program's **only remaining physical DELETE** and the **only
remaining 4-code permission family with a delete code** — a tenant-scoped-by
-convention (not by construction) table with no `tenant_id` mirror, no
concurrency token, an unreachable-by-construction soft-delete signal
(`is_active`) that coexists with hard deletion, zero database guarantee of
the program's close-destination contract (its data is count-probed by a
certified consumer but nothing modern owner), and a legacy service stack
(`class_service.py` 189 LOC + `classes.py` router + `class_schema.py` +
`class_repository.py` + frozen readers held only for it) owned by nobody in
the DDD catalog. It must be brought onto the certified stack
(tenant-by-construction, version-guarded, delete-guarded terminal-only
lifecycle, ratified API, 3-code family) **without redesigning, without
invented concepts (no room/timetable/level/status-enum), without touching
certified code, and while preserving the Academic Years close-guard's
read-only probe** — and its modernization must **retire the frozen
academic-year legacy reader pair that only it still consumes**
(ADR-038 R-4 planned retirement).

---

## 3. Decision Matrix (BCMP-012 inputs → ratified decisions)

Every decision compares **Option A / Option B / Option C** on the
certified criteria set (DDD alignment, Migrations Risk, Backward
Compatibility, Operational Simplicity, Future Scalability, Tenant
Isolation, Certification Impact — ADR-028 §3/Constitution §10). Legend: ✅
fits · ⚠️ partial · ❌ conflicts.

### R-1 — DELETE endpoint modernization → 405 → soft deactivate

| Option | DDD | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|
| **A — keep physical DELETE** | ❌ no terminal concept | — | ⚠️ legacy-only | ⚠️ | ❌ FK-orphan/future-loss path | ⚠️ | ❌ violates the entire ratified R-1 chain (036/037/038) — last divergence (BR-1) |
| **B — DELETE rejected → guarded soft-terminal (`is_active=false`)** | ✅ soft-terminal state, 1 attr, no machine | None (0 rows) | ✅ 405 vs 204 | ✅ | ✅ | ✅ scoped | ✅ ADR-036/037/038 chain; Discovery D-2→A |
| **C — hard-disable/no-terminal (delete nothing, ignore)** | ⚠️ | None | ❌ breaks parity | ❌ | ❌ | ✅ | ⚠️ |

**Verdict: B** — `DELETE /classes/{class_id}` is **NOT ROUTED → 405**
(routing-level, unauthenticated-confirmed at certification); `classes.delete`
permission is **removed** from the seed (R-6); the only terminal is
deactivation via `PUT` `is_active=false` (guard: empty registry today —
future consumers require a ratified ADR, Constitution §2.3); reactivation
via `is_active=true` is unguarded (no status machine).

### R-2 — Cascade policy (leaf catalog — own model has zero cascades)

| Option | DDD | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|
| **A — keep ANY ORM cascade to Class** | ❌ hidden delete path | none | ⚠️ | ❌ | ❌ | ❌ | ❌ violates no-hidden-write rule |
| **B — verify zero cascade on the class model; no parent-model edits** | ✅ no ORM-hidden delete path | none | ✅ | ✅ | ✅ | ✅ | ✅ ADR-038 R2 disposition: parent-side `School.classes`/`Program.classes` cascades are out-of-cycle (no-drift on certified/assistant models) and inert (Program/Level deletes are guard-rejected 409; AcademicYear `classes` edge already de-cascaded by ADR-038 R2; `school` has no delete surface; DB FKs NO ACTION) |
| **C — remove parent-model cascades (program/school)** | ⚠️ | ❌ | ⚠️ | ✅ | ✅ | ⚠️ | ❌ touches frozen/certified-adjacent models — ownership drift |

**Verdict: B** — the Classes catalog model (`class_model.py`) carries **zero
`cascade` directives** today (E-1/E-8 + re-verified live: three plain
`relationship(...)` parents), so the in-cycle "remove the cascade" action
has an empty target; **nothing is added, nothing removed**; DB FK chain
remains NO ACTION. The parent-model cascades (`School.classes`,
`Program.classes`) are retained — documented out of scope, matching the
ADR-038 R2 "parent-side School cascade retained" precedent; they are
unreachable (no delete API on Program — 409-guarded; no School delete
surface). Recorded boundary invariant: any future parent-delete-path ADR
must de-cascade first.

### R-3 — Aggregate ownership (single aggregate 1:1)

| Option | DDD | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|
| **A — Class merges into Group** | ❌ cross-BC ownership (D-1 C rejected) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ breaks ADR-030 groups |
| **B — single `Class` aggregate, 1:1 the live table** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ ADR-037/038 pattern (§5 style) |
| **C — split aggregates (Class + ClassSchedule/Room)** | ❌ invented concepts | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ vocabulary freeze (OQ-9) |

**Verdict: B** — one aggregate `Class` (1:1 the 14 ratified columns +
`tenant_id` + `version`); `is_active` stored legacy-parity boolean; NO
status machine; NO second aggregate; NO room/timetable/level vocabulary
(R-9 + OQ-2/3/9).

### R-4 — Legacy-reader retirement (academic-year pair retires; program reader survives)

| Option | DDD | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|
| **A — retire every legacy artifact indiscriminately (class + academic-year readers, model, exceptions)** | ⚠️ | ❌ breaks the certified academic-year close-probe (model) + certified admission/group reference probes (program repo) | ❌ | ⚠️ | ✅ | ✅ | ❌ |
| **B — retire the class-only readers (academic-year repo + plural exceptions); freeze program reader + retain class model (additive) for the certified close-probe** | ✅ | ✅ lowest (0 rows; 0 certified-code diffs) | ✅ | ✅ | ✅ | ✅ | ✅ ADR-037/011 patterns + planned R4-retirement |
| **C — freeze everything (keep class_service alive)** | ⚠️ | ✅ | ✅ legacy | ❌ | ❌ | ⚠️ | ⚠️ keeps the last R1 divergence — no retirement win |

**Verdict: B** — `class_service.py` (189 LOC deleted), `class_repository.py`,
`exceptions/classes.py` RETIRE (importer = class_service only, verified);
the frozen **`academic_year_repository.py` + `exceptions/academic_years.py`
(plural)** RETIRE as planned by ADR-038 R4 (their importer, class_service,
dies — verified). `program_repository.py` **frozen, NOT retired** (certified
Admission/Group handlers + retained services keep it as READ-ONLY
reference-probe reader — correction vs boundary §6). `class_model.py`
**retained** additively (+ `tenant_id` + `version`) exclusively as the
Academic Year close-guard probe's ORM anchor (BC `academic_year_repository`
read-only count; **zero certified-code changes**) — the only file this cycle modifies on the Classes boundary, per ADR-037/011 retained-model
precedent.

### R-5 — Migration: `tenant_id` + `version` + backfill + single head

| Option | DDD | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|
| **A — drop/recreate** | ❌ | ❌ data-loss path | ❌ | ❌ | ❌ | ❌ | ❌ |
| **B — new table + copy** | ⚠️ | ❌ dual tables | ❌ | ❌ | ⚠️ | ⚠️ | ❌ |
| **C — additive-only** `tenant_id` (backfill = `school_id`) + `version` + `ix_classes_tenant_id` | ✅ | ✅ (0 rows → trivial) | ✅ (none to 0-row) | ✅ | ✅ | ✅ | ✅ single head preserved (ADR-037 R5 pattern) |

**Verdict: C** — additive-only: `classes.tenant_id` (NOT NULL, server
default `''`, **backfill = `school_id`** — ADR-027 mirror), `classes.version`
(INTEGER NOT NULL, server default `1`), `ix_classes_tenant_id`
(non-unique); **no unique to add** — `uq_class_code_per_school` exists
(dual enforcement pre-solved); native `op.add_column` (no constraint →
plain batch-compatible, shared sqlite chain parity — ADR-038 §11/BCMP-011R INFO-1
pattern); single head preserved onto `f6b1a2c3d4e5`; roundtrip (upgrade →
seed legacy **14-column** row → backfill assert `tenant_id=school_id`,
version 1 → downgrade columns gone, row intact → re-upgrade re-backfill).

### R-6 — Permission modernization: 3 codes, delete removed

| Option | DDD | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|
| **A — keep 4 codes (incl. delete)** | ❌ | none | ⚠️ | ⚠️ | ❌ | ⚠️ | ❌ |
| **B — `classes.view/create/update` (3 codes; delete removed from seed)** | ✅ | none | ✅ | ✅ | ✅ | ✅ | ✅ ADR-037 R-6 |
| **C — view/update only (drop create too)** | ⚠️ | ⚠️ | ❌ loses provision capability | ⚠️ | ⚠️ | ✅ | ⚠️ |

**Verdict: B** — School Admin family trimmed to
`classes.view/create/update`; `classes.delete` removed from
`scripts/seed_identity_roles.py`; super_admin informational list unchanged
(BR-AUTHZ-07 — carries no classes codes); Teacher unchanged (none).

### R-7 — Lifecycle: ACTIVE ↔ INACTIVE only; NO state machine

| Decision | DDD | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|
| **A — status enum + transitions (fabricated machine)** | ✅↯ | ❌ | ❌ | ❌ | ⚠️ | ✅ | ❌ contradicts ADR-036/037 "no status machine" + violates catalog parity (E-1: no enum column) |
| **B — boolean `is_active` ACTIVE↔INACTIVE only, update-driven, reactivate unguarded** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ ADR-036 R-6 / ADR-037 §5 / ADR-031 R-6 |
| **C — derive active/disable from `display_order`/other** | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ invention |

**Verdict: B** — `is_active` is the stored legacy-parity attribute (default
true); deactivation = `PUT is_active=false` (soft-terminal, the ONLY
terminal), activation = `PUT is_active=true` unrestrained; `inactive→
inactive` edit → 400 (no state machine); nothing else invents a state.

### R-8 — PG-enum compatibility (N/A — none)

| Decision | DDD | Migr. Risk | Backward | Simplicity | Scalability | Tenant | Cert Impact |
|---|---|---|---|---|---|---|---|
| **A — invent a `classstatus` enum** | ❌ | ❌ | ❌ | ❌ | ⚠️ | ✅ | ❌ invention; storage-is-the-contract (`boolean`) |
| **B — new dual-enum + mapping layer** | ⚠️ | ❌ | ⚠️ | ❌ | ⚠️ | ✅ | ⚠️ |
| **C — N/A: boolean legacy-parity; no PG enum exists; nothing to map** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ ADR-036 (subjects no-enum parity); `gender`-style PG enums don't apply |

**Verdict: C** — the `classes` catalog contains **no PG enum** (E-1; only
the boolean). No enum, no type, no mapping — D1 storage-parity verdict
(ADR-028 §5.8 storage-is-the-contract) with the "if any" clause of the decision list resolved
negatively.

### R-9 — Boundary ownership (Program / Academic Year / Groups / Enrollment / Learning Sessions / Teachers / School)

| Neighbor | Relation | Verdict | Evidence |
|---|---|---|---|
| **School (tenant)** | FK parent, NOT NULL — the owner/tenant | unchanged (FK retained; `school_id == tenant_id` mirror written; ownership probe discipline 403/404) | E-1 |
| **Program** | FK identity anchor, NOT NULL | **identity-only** same-tenant existence probe; Program BC CERTIFIED → zero code diffs; frozen legacy program reader **NOT retired** (dependents exist — see R-4 correction) | E-1, E-4 |
| **Academic Year** | FK identity anchor, NOT NULL | **identity-only** same-tenant probe; close-guard (ADR-038 R-3) **kept** as read-only consumer of the retained table; plural exceptions + legacy year repo RETIRE (R-4) | E-1, E-11 |
| **Groups** | none (no class_id) | no relation; NEVER merge (D-1 C/OQ-2) | E-2, E-10 |
| **Enrollment** | none (anchors group) | zero certified-code changes | E-10 |
| **Learning Sessions** | none (group anchor; `room` free text) | zero changes | E-10 |
| **Teachers** | none (no class-role columns) | unchanged (Identity provisioning, ADR-028 §2) — Teacher keeps NO classes codes | E-6, E-10 |
| **Future consumers (roster/timetable)** | none today | guarded by Constitution §2.3 — any future consumer requires its own ADR and is added to the R-1 guard registry; nothing invented now | OQ-1 |

Adjacent certified BCs (Identity, Teaching, Enrollment, Group, Program,
Attendance, Admission, Assessment, Finance, Subjects, Students, Academic
Years) — **zero diffs** required at implementation and at certification.

### R-10 — Certification gates

| Decision | Option | Verdict |
|---|---|---|
| A — self-declared | ❌ | — |
| B — standard battery only | ⚠️ | — |
| **C — standard battery + explicit BCMP-012R checklist (§14)** | ✅ | **Verdict: C** — pytest arithmetic exact, ruff, mypy, compileall, configure_mappers, OpenAPI measured, alembic single head, PG roundtrip, live PG smoke, runtime smoke, frozen-F3 rows, PLUS the 12-point BCMP-012R list in §14. |

---

## 4. Final Decisions (R-1…R-10)

| # | Decision | Verdict | Precedent |
|---|---|---|---|
| **R-1** | **DELETE rejected → soft deactivate** — `DELETE /classes/{id}` unrouted → **405**; `classes.delete` removed; terminal = `is_active=false` only; guard = structural (future consumers need a ratified ADR; registry empty) | ✅ | ADR-036/037/038 R-1 chain; Discovery D-2 |
| **R-2** | **Cascade policy — zero cascades on the class model (empty in-cycle action); parent-model cascades untouched (out-of-scope/unreachable); DB FKs NO ACTION** | ✅ | ADR-038 R-2 precedent |
| **R-3** | **Single `Class` aggregate 1:1 the live table; no merge into Group; no split; no invented concepts** | ✅ | ADR-037 §5; D-1 A |
| **R-4** | **Legacy retirement**: `class_service`/`class_repository`/`exceptions/classes` DELETED (0 importers); frozen `academic_year_repository` + plural `exceptions/academic_years` RETIRE per ADR-038 R-4 (importer dies); `program_repository` stays frozen (certified probing readers); `class_model.py` retained additively (+tenant_id/+version) for the certified close-probe | ✅ | ADR-037/011 R-4 + ADR-038 R-4 planned retirement |
| **R-5** | **Additive migration**: `tenant_id` (backfill=`school_id`) + `version DEFAULT 1` + `ix_classes_tenant_id`; NO unique added; native add_column; single head; roundtrip | ✅ | ADR-037 R-5 / ADR-027 |
| **R-6** | **3 codes** `classes.view/create/update`; `classes.delete` removed from the seed | ✅ | ADR-037 R-6 |
| **R-7** | **Lifecycle ACTIVE ↔ INACTIVE, boolean `is_active`, no status machine, reactivate unguarded, inactive→inactive 400** | ✅ | ADR-036 R-6 / ADR-037 §5 style |
| **R-8** | **PG enum N/A — none exists; boolean legacy-parity; nothing mapped** | ✅ | ADR-028 §5.8 / ADR-036 |
| **R-9** | **Boundary = `classes` row + attribute vocabulary only**; identity anchors school ↔ program ↔ academic-year; Groups/Enrollment/Learning Sessions/Teachers/Assessment untouched; future consumers via new ADR only | ✅ | ADR-037 R-10 |
| **R-10** | **Standard gates + explicit BCMP-012R checklist (§14)** | ✅ | Execution Standard / ADR-038 §14 |

---

## 5. Business Rules Affected

Legacy-encoded rules (E-4/E-5) and their ratified contracts:

| # | Rule | Today (legacy) | Ratified (this ADR) |
|---|---|---|---|
| R-01 | Class `code` unique within school | app 409 + DB `uq_class_code_per_school` | **unchanged — dual enforcement** (DB unique pre-exists + app 409 probe; no new unique → R-5) |
| R-02 | `program_id` exists in same school | app probe (`Program not found.`) → 4xx legacy mapping | same-tenant parity probe → **404** (reference-validator parity, ADR-035 §5.4; cross-tenant → 403/404 no-disclosure) |
| R-03 | `academic_year_id` exists in same school | app probe (`Academic year not found.`) → 404 (AcademicYearNotFoundException) | **404 ratified**; close-guard consumer (ADR-038 R-3) kept read-only |
| R-04 | `capacity ≥ 1` (default 30) | schema boundary only | **unchanged** — schema boundary; NO headcount rule invented (D-4/OQ-4) |
| R-05 | `display_order ≥ 1` | schema boundary only | **unchanged**; explicit list ordering by school display_order (OQ-8 parity fix) |
| R-06 | `is_active` lifecycle signal | attribute (boolean) | **soft-terminal ONLY** — deactivate/activate via PUT; no other branches (R-7) |
| R-07 | delete = hard physical removal | route DEP 204 | **REJECTED — 405 + permission removed** (R-1/R-6) |
| R-08 | re-pointing program/year on update | existence re-probed | **unchanged** (R-02/R-03 re-probed on `program_id`/`academic_year_id` update) |

**Missing rules** (never encoded — NOT added by this ADR): no
delete-block-after-children rule (0 children; structural future guard
R-1), no capacity-vs-count rule (D-4 skip), no level anchoring (OQ-3),
no year-close interplay besides the existing certified guard (OQ-7:
classes are end-of-year-editable, not auto-closed).

---

## 6. Domain Impact

- New `app/domains/classes/` package (mirror ADR-037 §3–§7): `ClassId`
  (StronglyTypedId, ADR-024), aggregate **`Class`** 1:1 the ratified
  catalog — 14 stored columns + `tenant_id` + `version`; value objects for
  `code` (≤20), `name` (≤100), `description` (≤255, nullable), `capacity`
  (≥1, default 30), `display_order` (≥1), `is_active` (bool, default true),
  program identity (`ProgramId`) + academic-year identity
  (`AcademicYearId`) as identity-only anchors (no duplication of program/
  year data — zero-translation).
- **No enums** (R-8) — `is_active` plain boolean legacy-parity; **no
  status machine** (R-7); **no invented vocabulary** — room, timetable,
  shift, level, teacher-assignment, roster (R-9/OQ-2/3/9) all forbidden.
- 4 v1 events: `ClassCreated` / `ClassUpdated` / `ClassDeactivated` /
  `ClassActivated` (tenant_id mandatory, post-commit only, catalog-only) —
  free of any cross-BC payload beyond identity ids.
- Repository ABC: `get_by_id`, `find_by_code`, `list_by_tenant`, `add/update`,
  `next_version`, and a structural `count_references` delete-guard probe
  (registry; empty today by E-2/E-10 — R-1/§2.3 future-additive binding).
- Framework independence: the domain package carries no infra imports
  (architecture-gate re-executed).

---

## 7. Application Impact

- `app/application/classes/` — `CreateClassCommand` / `UpdateClassCommand`
  + `GetClassByIdQuery` / `ListClassesQuery` + handlers (mirror ADR-037 §5):
  - **404** tenant-isolated reads/writes (cross-tenant → NOT_FOUND, no leak);
  - **409** duplicate `code` (dual-enforced); **409** stale `version`
    (ConflictError); **404** program/academic-year parity probes;
  - **400** invalid capacity/display_order (boundary-validated) and
    `inactive → inactive` edit (no state machine — R-7); **422** unratified
    fields via `extra=forbid` schema boundary;
  - ownership probes 403 (ID-008A contract) at the API boundary.
- Events published post-commit via Unit of Work; version never exposed at
  the boundary (ADR-028 P4).

---

## 8. Infrastructure Impact

- `app/infrastructure/persistence/classes/`: core table metadata (the
  existing table + additive columns; no new tables/enums/FKs), zero-
  translation mapper (writes `school_id` and `tenant_id` both from the
  aggregate tenant — mirror assert), `SqlAlchemyClassRepository` —
  tenant-scoped (unscoped writes refuse), commit-free, version-guarded
  UPDATE → ConflictError, single writer, `count_references` registry probe
  (empty registry today — structural).
- **Frozen legacy readers**: `class_repository` + `exceptions/classes` +
  `class_service` retired (0 importers). The **plural
  `exceptions/academic_years` module + legacy `academic_year_repository`
  are retired as planned** by ADR-038 R-4 (their legacy importer dies).
  `program_repository` — unchanged frozen (RE-verified multi-consumers).
- **`app/models/class_model.py` retained additively (+`tenant_id`,
  +`version`)**: the only cross-file change this cycle touches, required
  because the **certified** Academic Years `count_references` close-probe
  reads the `classes` table through it (read-only; no behavior change —
  the probe's `WHERE school_id = :tenant` semantics unchanged).
- **Migration** `bcmp012_classes_modernization` (single head; down
  `f6b1a2c3d4e5`): R-5 additive steps; roundtrip; sqlite chain green.
- Live PG smoke script `scripts/smoke_classes_pg.py` (model on
  students/academic_years): create / duplicate-409 / update / get / list /
  deactivate / reactivate / guard-409 / stale-ConflictError / isolation /
  cleanup.

---

## 9. API Changes

| Endpoint | Reach today | After |
|---|---|---|
| POST `/classes` (201) | create | create — unchanged surface (`ClassCreate`: code/name/description/capacity/display_order + program_id/academic_year_id) |
| GET `/classes` | list | list — unchanged (explicit display_order ordering, OQ-8) |
| GET `/classes/{class_id}` | get | get — unchanged |
| PUT `/classes/{class_id}` | update (incl. is_active flip + re-pointing) | update — ratified lifecycle edges (deactivate/activate) + guards 404/409/400/422 |
| DELETE `/classes/{class_id}` | **physical delete (204)** | **NOT ROUTED → 405** (R-1) |
| OpenAPI | 85 paths / 115 methods | **85 paths / 114 methods** (−1 method; same 2 paths) — **estimate, measured & reconciled at implementation** (ADR-036 §14 precedent; 011 matched exactly) |

Request/response bodies unchanged (extra="forbid" applied; `is_active`
boolean stays; no version; `school_id` mirror present).

## 10. Permission Changes

- Ratified School Admin family: `classes.view / classes.create /
  classes.update` (3 codes).
- `classes.delete` **removed** from `scripts/seed_identity_roles.py`.
- super_admin informational list — unchanged (BR-AUTHZ-07; list does not
  include classes today); Teacher — unchanged (no classes codes).
- Dev-DB seed lag: existing dev rows keep `classes.delete` until the
  idempotent seed re-run at deployment (BCMP-PC-001 seeding practice —
  INFO pattern, recorded like the 009/010/011 INFO-3s).
- Ownership probes: cross-tenant GET/PUT → 403 (ID-008A); missing → 404.

## 11. Migration Strategy

New revision `bcmp012_classes_modernization` (single head; down_revision
`f6b1a2c3d4e5` — continues the certified chain):

1. `classes.version` INTEGER NOT NULL server_default '1'
   (ConcurrencyToken, ADR-028 P4);
2. `classes.tenant_id` VARCHAR(36) NOT NULL server_default '' then
   **backfill `UPDATE classes SET tenant_id = school_id WHERE
   tenant_id = ''`** (ADR-027 mirror; 0 rows today → no-op, asserted);
3. `ix_classes_tenant_id` (non-unique);
4. **No unique to add** — `uq_class_code_per_school` exists (E-1);
5. native `op.add_column` (no constraint) → shared sqlite chain test
   green (ADR-010 §8 / ADR-011R INFO-1 parity).

**NOT created**: no tables, no enums, no FKs, no drops, no renames —
none; `academic_years`-side FK constraint untouched (the year-close
guard keeps its identity FK; single-writer discipline).

Roundtrip (throwaway PG): upgrade → seed a legacy **14-column** row →
backfill assert (`tenant_id=school_id`, `version=1`) → downgrade
(columns gone, **row intact**) → re-upgrade (re-backfill, index
recreated). Dev PG upgraded at implementation (classes 0 rows).
Downgrade enabled (rollback required — Constitution §6.3).

## 12. Backward Compatibility

- **Certified code**: zero diffs — Teaching, Enrollment, Group, Program,
  Attendance, Admission, Assessment, Finance, Subjects, Students, Academic
  Years BCs untouched. The Academic Year close-guard probe keeps reading
  the same `classes` table (via the retained model — additive columns
  only; NO behavior change; the only model diff = +tenant_id/+version).
- **Legacy code**: `class_service` and its private readers are retired —
  that is the point (no frozen legacy consumer remains for the class
  runtime surface; the frozen readers that had exactly one consumer
  retire with it). `program_repository` stays frozen for the certified
  admission/group probes (R-4 correction).
- **API consumers**: `/classes` + `/classes/{class_id}` verbatim; methods
  5 → 4 (DELETE unrouted); request/response bodies unchanged
  (`extra="forbid"`; `is_active` boolean; no version exposed).
- **DB**: additive columns only; 0 rows today and never rewritten;
  downgrade clean; `alembic` single head.
- **Auth**: 3-code family; removed delete code has zero effect on the
  frozen F3 authorization coverage rows (verified unchanged at
  certification).

## 13. Non-Goals

- **Room / Timetable / Schedule / Shift / Level / Teacher-assignment /
  Class-roster concepts** — out of scope forever until a ratified ADR
  (OQ-2/3/9; vocabulary freeze). No new tables/enums/FKs anywhere.
- **Capacity enforcement against headcount** — nominal bound only (D-4).
- **Class–Group merge / Group vocabulary adoption** — rejected (D-1 C).
- **No status machine, no invented lifecycle transitions** (R-7).
- **No auto-close at year end** — close-guard (ADR-038 R-3) remains
  the school-admin-driven behavior; no new automation (OQ-7).
- **No new permission codes beyond the 3-code family; no new roles
  (OQ-6)**; Teacher unchanged.
- **No pagination** of the list; no batch operations; no reporting.
- **No enrollment/program-year data duplication** — identity-only anchors.
- **No retirement of `program_repository`** (certified read-probe
  consumers) — see R-4 correction.

## 14. BCMP-012R Certification Checklist (independent, READ ONLY)

BCMP-012R must re-execute all of the following (mirroring BCMP-011R):

1. **Git/scope**: zero BCMP-012 commits; working tree = BCMP-012 +
   governance artifacts only; ADR-039 untouched (frozen).
2. **Legacy retirement**: `class_service.py` deleted (0 importers);
   `class_repository.py` + `exceptions/classes.py` deleted
   (0 importers); `academic_year_repository.py` (legacy) +
   `exceptions.py/academic_years.py` (plural) deleted (0 importers —
   the ADR-038 R-4 planned retirement realized); router/schemas
   replaced in place; **`program_repository.py` untouched (frozen)**;
   `class_model.py` diff = +tenant_id/+version additive ONLY.
3. **Migration**: additive-only source audit (tenant_id/version/ix/
   backfill only — no tables/enums/FKs/drops/renames); **single
   `head`**; dev `alembic current` == head; **roundtrip re-executed on
   throwaway PG** (14-col legacy row → downgrade intact → re-upgrade
   backfill = school_id; DB dropped); dev PG `classes` = 0 rows before
   and after.
4. **R-1 / API**: 4 endpoints only — **no DELETE (405 at routing,
   unauth-confirmed)**; ownership probes 403 / 404; `school_id ==
   tenant_id` mirror; no `version` exposed; payloads `extra="forbid"`;
   seed contains exactly `classes.view/create/update` — **zero
   classes.delete anywhere (grep)**.
5. **Guard/R-1**: deactivate-guard structural (registry empty — verified
   live schema-wide 0 `class_id` columns); deactivate → `is_active=false`
   (no row loss); reactivate unrestricted; `inactive→inactive` `400`.
6. **Program/year parity (R-02/R-03)**: missing/other-tenant probe →
   404/403; re-point on update re-probed; duplicate `code` → 409
   (dual-enforced with the un-touched DB unique).
7. **Lifecycle (R-7/R-8)**: `is_active` boolean only — no enum, no
   status machine (no fabricated lifecycle vocabulary anywhere; the
   aggregate exposes exactly the ratified attributes).
8. **Certified-adjacent zero-diff**: certified BCs zero-diff; the
   academic-year certified probes still green (close-guard smoke reads
the same table); F3 auth rows unchanged; ADR-038 R-3 no
   behavior change.
9. **OpenAPI**: measured — **85 paths / 114 methods** (or exact) with
   the §9 estimate reconciled; ADR frozen; ADR_INDEX correction-notes
   pattern if divergent.
10. **Quality gates**: pytest arithmetic exact (2,296 − 0 + N);
    ruff app/scripts clean; mypy app/ (files exact, 596 − x + y);
    compileall; configure_mappers; alembic single head; runtime smoke
    (openapi/docs 200; unauthed 401; DELETE 405); dev DB untouched.
11. **Regression**: full suite green; frozen F3 rows; live PG smoke via
    real app classes (`scripts/smoke_classes_pg.py` — SMOKE PASS).
12. **Reports**: `verification/BCMP-012_IMPLEMENTATION_REPORT.md`
    present with evidence inventory; this ADR unmodified.

**PASS** = 0 findings (INFO documented); **stage-7 two-commit
certification** then registers the CERTIFIED row.

---

## Baseline (live, 2026-08-06 — post BCMP-011)

| Metric | Live value |
|---|---|
| Tests | 2,296 passed / 0 failed → **(2,296 + N)** at implementation (explicitly N measured; zero legacy tests to retire — E-7) |
| OpenAPI | **85 paths / 115 methods** → estimated **85 paths / 114 methods** (−1 method: DELETE) |
| Alembic | single head `f6b1a2c3d4e5` (current == head) → new head at implementation (naming `bcmp012_classes_modernization`) |
| PG shape | 34 public tables / 11 enums (classes 14 cols/0 rows; `uq_class_code_per_school` present) |
| mypy | app/ 596 files (delta at implementation) |
| ruff | app/scripts clean; tests = frozen 11-site baseline |
| ADRs | 14 → **15 APPROVED** (ADR-025 … ADR-039) |

---

## Final Status

**ADR-039 — Classes Domain Modernization Strategy — APPROVED → FROZEN
2026-08-06.**

**Classes BC UNBLOCKED — the ADR-028 §1 roadmap completes with BCMP-012.
Implementation per ADR-039; independent certification per §14.**