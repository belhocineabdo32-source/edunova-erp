# ADR-037 — Students Domain Modernization

| | |
|---|---|
| **Status** | **APPROVED → FROZEN** |
| **Date** | 2026-08-05 |
| **Governing** | ADR-028 Option D (hardened legacy — separate approval required); BCMP-010 Discovery (STOP GATE HIT / GO GATE MET — Students) |
| **Sequence** | ADR-036 → ADR-037 (12 → 13 APPROVED) |
| **Precedes** | BCMP-010 implementation |
| **Type** | Domain Modernization (A-additive: live table + additive columns; no new tables) — **extended 2026-08-24 by §18 (AMENDMENT A1, act GOV-02): two new tables and one new enum, exhaustively listed in §18.5** |
| **Amendment** | **A1 — APPROVED 2026-08-24 (act GOV-02)** — guardian identity ruled **Students-BC-owned**; amends R-9. See **§18** |

**Mode: GOVERNANCE ONLY.** This document contains no code, no schema
changes, no migrations, no commits. Every decision is justified by live
evidence from `verification/BCMP-010_DISCOVERY_REPORT.md` (evidence
items E-1…E-18), BCMP-PC-002, approved ADRs 025–036, the live
repository, and live PostgreSQL.

---

## 1. Context

ADR-028 §1 lists four live legacy surfaces with no DDD model:
`students`, `classes`, `subjects`, `academic_years` — kept under the
hardened legacy stack (Option D) until separate approval. BCMP-010
Discovery identified **students** as the next context on live evidence:

- **Live table `students`** (15 columns, **0 rows**, indexes
  `ix_students_school_id` / `ix_students_student_code` / pkey;
  FK→`schools`); **no `version`, no `tenant_id`, no DB uniqueness on
  `student_code`** (uniqueness is service-level only — Discovery R-2).
- **Live enums** (PG): `gender` = MALE/FEMALE; `studentstatus` =
  ACTIVE/SUSPENDED/GRADUATED/TRANSFERRED (4 values).
- **Three certified FK anchors (children)**: `enrollments.student_id`
  (BCMP-002), `admission_requests.student_id` (BCMP-006),
  `assessment_results.student_id` (BCMP-007); FK delete action
  NO ACTION.
- **Two certified runtime consumers**: Admission (BCMP-006) and
  Assessment (BCMP-007) reference validators read `students` via the
  legacy `StudentRepository` with a same-tenant probe → 404
  (`student is None or student.school_id != tenant_id`).
- **Live runtime surface**: `api/v1/students.py` mounted — GET/POST
  `/students/`, GET/PUT/**DELETE** `/students/{student_id}`;
  permission-gated `students.view/create/update/delete`; **physical
  DELETE live** (service `repo.delete()` + commit).
- **Single writer**: `StudentService` (113 LOC) — the only writer of
  the table (ORM `Student(...) → repo.add()`; no raw SQL, no other
  importers of the writer paths).
- **Zero dedicated tests** for the surface (Discovery E-11).
- **`teachers` recorded out of scope**: ADR-028 §1 — "teachers router =
  Identity provisioning, not lessons"; `teachers.user_id → users.id` FK
  (Identity-owned, ADR-036 R-9 precedent).

ADR-028 Option D requires a **separate approval before any modernization
of these surfaces**. The BCMP-010 Discovery hit the STOP GATE for that
reason and passed the GO gate for Students (single evidence-backed
context; densest cross-BC coupling of the remaining candidates:
3 certified FK children + 2 certified consumers). **This decision is the
required approval gate** — the BCMP-008/ADR-035 → BCMP-009/ADR-036
chain establishes the pattern.

---

## 2. Decision Matrix (Discovery findings → decisions)

| # | Finding (Discovery) | Root cause | **Decision** | Layers | Migration impact | Certification impact |
|---|---|---|---|---|---|---|
| **R-1** | Physical DELETE + `students.delete` permission live | legacy CRUD w/o terminal concept | **DELETE REJECTED.** No DELETE route; no `students.delete` in production gating. Replacement: **guarded deactivation** via `PUT` status change to a soft-terminal state (see §5). `students.delete` removed from the ratified seed family (live DB row superseded at the seed re-run) | API (router), Authorization (seed), Domain (lifecycle) | none (0 rows) | 117 → 121 OpenAPI methods estimate |
| **R-2** | `student_code` uniqueness service-level only (ValueError) — concurrent-create → 500 | single check, no dual enforcement | **DUAL ENFORCEMENT RATIFIED.** Application 409 probe (same-tenant `school_id` + code) AND **DB `UNIQUE(school_id, student_code)`** added additively | Application, Migration | new unique constraint (0 rows — no duplication exercise) | subjects/finance invariant precedent (UNIQUE(school_id, code)) |
| **R-3** | Deactivation must not strand live references: 3 certified children | registered FK anchors | **Guard 409 (ConflictError).** Soft-terminal status change blocked while any **non-terminal** Enrollment, any Admission request, or any Assessment roster row references the student (tenant-scoped raw count). Reactivate (→ ACTIVE) unrestrained | Application (handler), API, Infrastructure (read) | none | 409 deactivation-guard; subjects R-3 precedent |
| **R-4** | Admission + Assessment read students via legacy `StudentRepository` | cert-reader contract | **FROZEN READER KEPT, reference-only.** Zero imports changed in ADR-033/ADR-034 certified code. `students.id` is identity-only for the 3 children | Domain (contract), Infrastructure | none | no certified-BC behavior change |
| **R-5** | No `version`, no `tenant_id` | additive gap | **Additive migration**: `tenant_id` (backfill = `school_id`, ADR-027) + `version` DEFAULT 1 + tenant index; single head preserved | Migration | none (0 rows) | arithmetic exact at impl |
| **R-6** | 4-code family incl. delete seeded | CRUD-legacy seeding | **3 CODES RATIFIED**: `students.view/create/update` (School Admin + super_admin; Teacher keeps view/update per current seed) | Authorization | none | `students.delete` superseded at seed run |
| **R-7** | Reference contracts = three FK anchors (identity-only today) | anchors already identity-only | **Ratify identity-only for Enrollment/Admission/Assessment** (stored id stable; renamed/deactivated students do NOT propagate) | Domain | none | — |
| **R-8** | Python enum flavors (model UPPERCASE names = PG labels; schema lowercase values) | DTO naming drift | **Ratify PG-verbatim enum values** (ACTIVE/SUSPENDED/…; MALE/FEMALE) as the aggregate names; pydantic DTO is display mapping (D1) | Domain, Schema | none | vocabulary frozen; attendance/005 precedent (names = PG labels) |
| **R-9** | `guardian_name`/`guardian_phone`, `address`, `email`, `phone` live columns | legacy attrs | **Ratify stored legacy-parity attributes** — no guardian machinery (email etc.) — **AMENDED 2026-08-24 by §18 (AMENDMENT A1, act GOV-02): guardian *identity* is ruled Students-BC-owned (a `guardians` entity + a `student_guardians` link table). The ratification of these columns and the prohibition on machinery *on the student row* both stand; the guardian entity carries no `email` (§18.5)** | Domain | none — **§18.5 adds two tables + one enum, additively** | vocabulary frozen — **§11 narrowed by §18.8, not lifted** |
| **R-10** | `classes`, `academic_years` remain mounted legacy; `teachers` identity | 3 candidates | **RECORDED OUT OF SCOPE** — separate future approvals | — | — | — |

---

## 3. Bounded Context

**Students BC** = the live `students` table only. Single-writer
verified at Discovery: only `StudentService` writes the table; nothing
else inserts/updates. Ownership = the ratified stack.

**Not in context (recorded):** `classes`, `academic_years` (separate
future approvals), `teachers` (Identity provisioning — ADR-028 §2),
`enrollments` / `admission_requests` / `assessment_results` (certified
children — identity-only anchors).

No invented entities, no invented tables, no duplicate ownership.

**Amendment A1 — 2026-08-24 (act GOV-02).** The Students BC is
**`students` + `guardians` + `student_guardians`**. The two added tables
are not invented: §29 OD-3 ruled the guardian relationship real, and
ADR-033 §4's ownership matrix already named this BC as Guardian's owner.
Single-writer is preserved — the students stack is the only writer of all
three tables, and Admission holds an identity-only reference only
(§18.6). See **§18**.

---

## 4. Canonical Catalog

**Ratified aggregate — production table verbatim, ownership explicit:**

- **`student`** — 1:1 ↔ `students` (15 columns):
  `id VARCHAR(36) PK` · `school_id VARCHAR(36) NOT NULL FK→schools` ·
  `student_code VARCHAR(30) NOT NULL` · `first_name VARCHAR(100) NOT
  NULL` · `last_name VARCHAR(100) NOT NULL` · `gender` enum NOT NULL
  (MALE/FEMALE) · `birth_date DATE NULL` · `email`/`phone`/`address`
  NULL · `guardian_name`/`guardian_phone` NULL · `enrollment_date DATE
  NOT NULL` · `status` enum NOT NULL (ACTIVE/SUSPENDED/GRADUATED/
  TRANSFERRED) · `created_at/updated_at` NOT NULL.
- **Invariants (ratified):**
  - `UNIQUE(school_id, student_code)` — **new** (R-2), dual-enforced
    with the application 409;
  - `school_id` = tenant (ADR-027 mirror);
  - `status` ∈ the four-Enum live values only.
- **Identity**: `StudentId` StronglyTypedId (ADR-024), tenant-scoped by
  construction.
- **No `is_active`**: the students table carries no boolean
  `is_active` column (verified live PG); the lifecycle driver is the
  4-value status enum alone (no invented dual-flag; R-9 field list is
  exhaustive).

**Amendment A1 — 2026-08-24 (act GOV-02).** A second ratified aggregate
joins the catalog: **`guardian`** — 1:1 ↔ `guardians`, with
`GuardianId`, tenant-scoped by construction, and the association
`student` N..M `guardian` carried by `student_guardians` with a
`relationship` of `FATHER` | `MOTHER` | `OTHER`. The association is
**optional in both directions**. The `student` aggregate above is
**unchanged** — it gains no column, no `parent_id`, and no guardian
collection on its own row. The exhaustive column list is **§18.5**; the
guardian carries **no `email`, no `address`, no `status`, and no
financial field** (§18.7).

---

## 5. Lifecycle

`status` (stored legacy-parity enum, ADR-036 R-6 precedent) drives the
lifecycle — no status machine:

- **create** → `ACTIVE` (legacy default — model
  `default=StudentStatus.ACTIVE`; the StudentCreate DTO carries no
  `status` field — verified live).
- **deactivate** → a soft-terminal state (`SUSPENDED` | `GRADUATED` |
  `TRANSFERRED`) via `PUT`; **guard 409** when referenced (R-3);
  no physical delete.
- **reactivate** → back to `ACTIVE`, unrestrained.
- No `DELETE` endpoint; no `was_deleted` / `deleted_at` (soft-terminal
  only — ADR-028 P4).

---

## 6. Cross-BC Contracts

| Counterparty | Contract (governing ADR) | Change |
|---|---|---|
| Enrollment (BCMP-002) | `enrollments.student_id` FK identity-only | none |
| Admission (BCMP-006, ADR-033) | `admission_requests.student_id` FK identity-only; validator via frozen `StudentRepository` (same-tenant → 404) | none |
| Assessment (BCMP-007, ADR-034) | `assessment_results.student_id` FK identity-only; validator via frozen `StudentRepository` (same-tenant → 404) | none |
| Schools (certified) | `school_id → schools.id` FK | none |

**R-4 ratified**: `students.id` is identity-only for all three children;
no domain navigation into certified BCs; no ownership transfer; the
frozen legacy `StudentRepository` remains read-only for the two
validators. Zero certified-code changes — ADR-029/033/034 untouched
(Finance/Subjects precedent).

**Amendment A1 — 2026-08-24 (act GOV-02).** One row is added to the table
above: **Admission (BCMP-006, ADR-033) — `admission_requests.guardian_id`
FK → `guardians.id`, nullable, identity-only** (§18.6). The direction is
the mirror of R-4's and the discipline is the same: a stored id, no
domain navigation, no ownership transfer, no copy and no snapshot.
**Admission may not write, update or delete a `guardians` row.** ADR-033
R-4 is not amended, and the free-text seed fields on
`admission_requests` are retained. Enrollment and Assessment gain
**nothing** — neither reads guardian data.

---

## 7. Events

Minimal catalog — only events with production meaning in the surface:

- **`StudentCreated`** — create flow.
- **`StudentUpdated`** — profile edit.
- **`StudentDeactivated`** — transition to a soft-terminal state.
- **`StudentActivated`** — transition back to ACTIVE.

Every event: **`tenant_id` mandatory**; published **post-commit only**
(certified EventPublisher/unit-of-work chain); **catalog-only until
subscribers exist** (zero subscribers — verified for 008/009 precedent,
no cross-BC listener introduced).

**Amendment A1 — 2026-08-24 (act GOV-02).** Four events are added:
**`GuardianRegistered`**, **`GuardianUpdated`**,
**`GuardianLinkedToStudent`**, **`GuardianUnlinkedFromStudent`**. The
discipline above applies to them without exception, and the
subscriber count stays **zero** — this amendment introduces no listener,
in this BC or any other. No `SiblingDetected`, no `FamilyFormed`, and no
finance-facing event (§18.7).

---

## 8. Persistence

**Additive only** — no table recreation, no drops:

- `version INTEGER NOT NULL DEFAULT 1` — ConcurrencyToken (ADR-028 P4);
- `tenant_id VARCHAR(36) NOT NULL` — backfilled from `school_id`
  (ADR-027; 0 = data no-op);
- `UNIQUE(school_id, student_code)` — added (R-2, dual-enforcement);
- tenant index — P3-scoped reads;
- **no new tables, no new enums** (both enums already live — verified
  PG), no FK changes, no drops.

One new alembic revision, `down_revision = d7a1b2c3e4f5`; upgrade
→ inspect → downgrade → re-upgrade roundtrip executed on a throwaway
PG at implementation (009R precedent); dev DB only upgraded at
implementation; single head preserved.

**Amendment A1 — 2026-08-24 (act GOV-02).** The *"no new tables, no new
enums"* clause above is **extended by exactly two tables (`guardians`,
`student_guardians`) and one enum (`guardianrelationship`)**, plus one
nullable identity-only FK column on `admission_requests`. The complete
column, constraint, index and enum-mechanics list is **§18.5** — nothing
outside that list is authorized. Everything else here holds without
change: additive only, no drops, no renames, no existing column altered,
`tenant_id` NOT NULL from the first migration, and a single alembic head
after the revision. See **§18**.

---

## 9. Repository (certified standards)

`SqlAlchemyStudentRepository` per BCMP-PC-001 §9:

- **tenant-scoped** — `_scoped()` on every read; unscoped writes refuse;
- **commit-free** — UoW owns transactions;
- **ConflictError** — version-guarded UPDATE (`WHERE version = base` →
  ConflictError → 409); uniqueness probe at application → 409;
- **guard** — raw COUNT over non-terminal enrollments + admission
  requests + assessment rows (same-tenant) → 409 (deactivate guard);
- **zero-translation mapper** — column↔field verbatim; DTO casing is a
  display mapping (D1);
- **single-writer** — students stack owns the table; no other writer.

---

## 10. Authorization

| code | grant |
|---|---|
| `students.view` | Seed family (School Admin, super_admin; Teacher view+update per current seed) |
| `students.create` | Seed family |
| `students.update` | Seed family |
| ~~`students.delete`~~ | **REJECTED (R-1)** — removed from seed; superseded at seed re-run |

- No DELETE route → **405** (not routed);
- ownership probes on `GET/PUT /{id}`: cross-tenant **403**, missing
  **404** (ID-008A);
- schemas `extra="forbid"` — unratified fields → **422**;
- `school_id` = `tenant_id` mirror every response; `version` never
  exposed.

**Amendment A1 — 2026-08-24 (act GOV-02).** The three ratified codes also
gate guardian identity: `students.view` reads guardians and a student's
guardian list, `students.create` registers a guardian, `students.update`
edits one and links or unlinks it. **Zero new permission codes**, and a
`guardians.*` family is forbidden. `students.delete` stays REJECTED
(R-1) — unlinking is an update to the student's guardian set, not a
delete. The "no DELETE route" line above is unchanged for `students` and
for `guardians`; the link row alone is physically removable (§18.5).
See **§18.9**.

---

## 11. Vocabulary Freeze

**Ratified vocabulary**: `student`, `students`, `student_code`,
`first_name`, `last_name`, `gender`, `birth_date`, `email`, `phone`,
`address`, `guardian_name`, `guardian_phone`, `enrollment_date`,
`status` (ACTIVE/SUSPENDED/GRADUATED/TRANSFERRED), `MALE/FEMALE` —
verbatim from the live table + seeds.

**Rejected (forbidden)** — no production evidence: `student_type`,
`cohort`, `documents`, `contact-person` entities, `retention` states,
`guardian entity` beyond the marked two columns — **NARROWED 2026-08-24
by §18.8 (AMENDMENT A1, act GOV-02): a `guardian` entity, a `guardians`
table and a `student_guardians` link table are released; `Parent`,
`parents`, `persons`, `parties`, `Sibling`, `family*`, `payer*` and a
`parent_id` column on `students` remain forbidden** —, `delete` tokens,
`archived/deletedAt` fields. Probes asserted at the implementation
 gates.

**Clarifying note — 2026-08-24 (act GOV-02; authority §18, Amendment
A1).** The freeze is **narrowed, not lifted**. §18.8 carries the complete
released list and the complete still-forbidden list; a token absent from
the released list is forbidden, and "not mentioned" is not "permitted".
The ratified vocabulary above gains only the §18.8 tokens, and
`guardian_name` / `guardian_phone` keep their ratified meaning as
free-text legacy-parity columns on the student row.

---

## 12. ACL Decision

**D1 — NO ACL, no translation layer.** The live table carries no
semantic drift (4-state enum, plain attributes); mappers are verbatim;
the pydantic-enum value casing (lowercase) is a DTO display concern
only — no anti-corruption layer (Subjects ADR-036 §12 D1 precedent;
ADR-030 R-5 note documented).

---

## 13. Retirement (legacy Students surface — strangler)

At implementation (cut-over; no backfill):

- `api/v1/students.py` — **replaced** by the ratified router (4
  methods; no route for delete);
- `services/student_service.py` — **deleted** (0 importers after cutover);
- `schemas/student.py` — **replaced** (`extra="forbid"`);
- **frozen reader retained** (R-4): `repositories/student_repository.py`
  kept **read-only** for the certified readers (admission/assessment;
  R-4);
- legacy flows (ValueError → 400, physical delete) remapped to ratified
  codes (404/409/422/405).

---

## 14. Baseline (live, 2026-08-05)

| Metric | Live value |
|---|---|
| Tests | 2,097 passed / 0 failed → **(2,097 + N + 1)** at implementation (exact N measured; +1 = read_repository contract row for students) |
| OpenAPI | **85 paths / 117 methods** → estimated **87 paths / 121 methods** (+2 unique paths `/students/` + `/students/{student_id}`; list/get/create/update only) — measured & reconciled at implementation (ADR-036 §14 precedent: estimate vs runtime documented) |
| Alembic | single head `d7a1b2c3e4f5` (current == head) |
| PG shape | 34 public tables / 11 enums (students 0 rows) |
| ruff | app clean; tests = frozen 11-site baseline |
| mypy | 559 files |
| ADRs | 12 → **13 APPROVED** (ADR-025 … ADR-037) |

---

## 15. Roadmap

```
BCMP-010 (implementation per ADR-037)
  → BCMP-010R (independent certification review)
  → BCMP-010A (corrective, only if findings)
  → BCMP-010AR (focused review)
  → Stage-7 Commit
  → BCMP-011 Phase 0 Discovery
```

Out of scope this sprint: `classes`, `academic_years` (separate
approvals), `teachers` (Identity), Finance refunds v1.1 /
GroupPriceSet (ADR-035 R-7 deferred).

---

## 16. Quality Compliance

At implementation the standard gate battery is the closure evidence:
pytest arithmetic exact · ruff app clean (tests baseline) · mypy
clean · compileall · configure_mappers · OpenAPI measured ·
alembic single head + current==head on dev · live PG roundtrip
(throwaway) + live-PG API smoke · runtime smoke
(openapi/docs/401). No new architecture outside this ADR (13/13
patterns).

---

## 17. Success Criteria

| Criterion | State at closure |
|---|---|
| Students BC ratified | ✅ this ADR |
| Single-writer + frozen-reader contract | kept (R-4); zero certified-code change |
| Delete rejected; guarded deactivation 409 | R-1/R-3 |
| tenant + version added + UNIQUE per R-2 | PG-verified |
| 2,097+N+1 exact; all gates green | measured at implementation |
| OpenAPI estimate reconciled | measured at implementation |

---

## Final Status

**ADR-037 — Students Domain Modernization — APPROVED → FROZEN 2026-08-05.**

**Students BC UNBLOCKED — next: BCMP-010 implementation per ADR-037.**

**AMENDMENT A1 — APPROVED 2026-08-24 (act GOV-02)** — guardian identity
ruled **Students-BC-owned**; R-9 amended; two tables, one enum, one
identity-only FK, **zero new permission codes**; ACT-26 and ACT-27
unblocked. See **§18**.

---

## 18. AMENDMENT A1 — Party model: guardian identity ownership (act GOV-02)

| | |
|---|---|
| **Amendment** | **A1 — APPROVED 2026-08-24** |
| **Act** | GOV-02 (`verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md`, execution order 19) |
| **Question** | GD-2 / GD-A3 — which bounded context owns guardian identity |
| **Amends** | **R-9 of this ADR** (§2), and with it §3, §4, §6, §7, §8, §10, §11. **ADR-033 R-4 is not amended** — see §18.4 |
| **Authority** | T0 §29 OD-3 (the relationship is Product Truth; option (c) withdrawn) · T0 §29 OD-8 (no payer, no family invoice, no discount hook) · T1 122,227 · ADR-033 §4 cross-BC ownership matrix · ADR-028 (additive only) |
| **Type change** | This ADR's header type — *"A-additive: live table + additive columns; no new tables"* — is **extended by exactly two tables and one enum** (§18.5). It is not otherwise relaxed |
| **Mode** | **GOVERNANCE ONLY.** This amendment produces no code, no schema change, no migration, no commit |

**Precedence.** Where §2 R-9, §3, §8 or §11 read as forbidding a guardian
entity, **this section governs — and only within the boundary it draws.**
Everything R-9 forbids that §18.8 does not explicitly release stays
forbidden.

### 18.1 The question, stated exactly

§29 OD-3 ruled the *relationship* real and withdrew the option of never
having guardian identity at all. It deliberately did not name the owner:
*"**Which context owns guardian identity** … GD-2 is narrowed to these
two and is still open."* The two are:

- **(a)** a Guardian bounded context — or a guardian table with a student
  link — outside the Students BC;
- **(b)** the Students BC owns a guardian entity, which requires amending
  R-9.

Act GOV-02 field 5 records that **no owner decision remains** on the
relationship and that the residue is *architectural*. §29 OD-2 uses the
same phrase — *explicitly left to architecture* — that ADR-033 §20 relied
on. This ruling is therefore a **T3 decision made on T3 authority**, and
it does not convert into an owner ruling on anything OD-3 or OD-8
withheld.

Field 6 constrains the shape of the answer: **exactly one** of ADR-033
R-4 or ADR-037 R-9 is amended, never both.

### 18.2 The ruling

**Guardian identity is owned by the Students BC.** Option (b).

1. **`guardian` is an entity of the Students bounded context** — its own
   aggregate, its own table, its own repository, inside the BC that
   already holds the guardian data.
2. **The relationship is a link table, `student_guardians` — never a
   `parent_id` column.** Student N..M Guardian, both directions
   representable, the relationship kind carried on the link.
3. **The link is optional.** A student with no guardian row is valid:
   adult learners may have no guardian
   (`ADMISSION_DOMAIN_SPEC.md:541`).
4. **Siblings are a query over the link, never a table.** No `Sibling`
   entity, no `family_id`, no stored sibling count (OD-3 point 3).
5. **Admission still captures, never owns.** ADR-033 R-4 stands verbatim
   (§18.4).
6. **The party model ships with no financial surface at all** — §18.7,
   which states OD-8 in terms.

### 18.3 Why the Students BC — the structural case

Five facts decide this, and none of them is a preference.

1. **ADR-033 §4 already names the Student BC as Guardian's owner.** The
   cross-BC ownership matrix reads: *"**Guardian** | **Student BC** —
   `students.guardian_name`/`guardian_phone` (legacy-ratified columns,
   Discovery §3.1)"*. ADR-033 is APPROVED → FROZEN and that row is
   ratified. Option (a) would contradict a ratified row in a frozen ADR;
   option (b) implements it.
2. **The data is already inside this BC.** `guardian_name VARCHAR(150)
   NULL` and `guardian_phone VARCHAR(30) NULL` live on `students`
   (`backend/app/infrastructure/persistence/student/student_tables.py`),
   ratified by R-9. Option (b) requires no cross-BC data move; option (a)
   requires one, out of a table this BC is the verified single writer of
   (§3).
3. **Option (a) cannot satisfy field 6.** Placing guardian identity
   outside the Students BC still forces a decision about those two
   columns — which is precisely R-9's subject — so ADR-037 would need
   amending *as well*, and "exactly one of the two" breaks. Option (b)
   amends exactly one: R-9.
4. **A new bounded context would need a discovery act it cannot have.**
   ADR-028 admits a BC through a BCMP discovery report over a live
   surface. There is no guardian surface to discover: the
   `information_schema` probe for `%guardian%`, `%person%`, `%parent%`,
   `%family%` returns **zero** (Product Truth §4.2). This is the same
   reasoning ADR-033 §20.4 used to refuse a Placement BC, unchanged.
5. **The identity-only contracts are undisturbed.** R-7 ratifies
   `students.id` as identity-only for Enrollment, Admission and
   Assessment. A guardian link hanging off `students.id` adds no domain
   navigation into a certified BC and changes no certified code — R-4 of
   *this* ADR (the frozen reader) is untouched.

**What R-9 was actually about.** Its finding column reads
*"`guardian_name`/`guardian_phone`, `address`, `email`, `phone` live
columns — legacy attrs"*, and its decision *"Ratify stored legacy-parity
attributes — no guardian machinery (email etc.)"*. Read against its own
finding, R-9 was a ruling about **attribute modelling**: do not grow two
legacy strings into a contact-management surface on the student row. It
was not a ruling that guardian identity belongs to nobody — when it was
written, §29 OD-3 did not exist and there was no relationship to own.
The amendment is narrow accordingly: **R-9's prohibition on machinery
*on the student row* stays**, and the entity it never contemplated is
admitted beside it. R-9's parenthetical names email explicitly, so the
guardian entity carries **no email column** (§18.5).

### 18.4 Why not Admission, and why not a new Guardian BC

**Not Admission.** ADR-033 R-4 is capture-only, and its §4 matrix says so
in the same row that names this BC: *"Admission carries guardian seed
fields; **no Guardian entity** (R-4) | Copy prohibited (seed capture
only) | Snapshot prohibited"*. There is also a lifecycle argument:
`ADMISSION_DOMAIN_SPEC.md:540` records that a guardian *"can be shared
across multiple AdmissionRequests"*, and the shared thing cannot be owned
by the thing that shares it. An admission request is a transient
application; guardian identity outlives it. **ADR-033 R-4 is therefore
not amended by this act, and Admission gains no ownership.**

**Not a new Guardian BC, and not a `persons` party model.** Beyond §18.3
fact 4 (no surface to discover), a separate context would create a second
owner for data this BC is single-writer of, and a general
`persons`/`parties` table is exactly the speculative generalization
ADR-028 refuses. `persons`, `parties` and `party` stay forbidden
(§18.8) — the ruling admits *one* entity with a name and a phone, not a
party model.

**Not option (c).** It was withdrawn by §29 OD-3 point 4 and may not be
revived (GOV-02 field 5).

### 18.5 Authorized persistence

**Additive only. `tenant_id` NOT NULL from the first migration. No drops,
no renames, and no change to any existing column** — §8's discipline
applies unchanged, and this section is the whole of the exception to
§8's *"no new tables, no new enums"*. **Two tables, one enum, and the
single identity-only reference column of §18.6 — and nothing else.**

**(1) `guardians` — the entity**

| column | type | note |
|---|---|---|
| `id` | `String(36)` PK | `GuardianId` StronglyTypedId (ADR-024) |
| `tenant_id` | `String(36)` NOT NULL | from the first migration, never backfilled later |
| `school_id` | `String(36)` NOT NULL FK→`schools.id` | the ADR-027 mirror, identical to `students` |
| `full_name` | `String(150)` NOT NULL | the width of `guardian_name` **exactly**, so no live value could fail to move |
| `full_name_ar` | `String(150)` nullable | parity with `students.first_name_ar`/`last_name_ar` (migration `d4e5f6a7b8c9`); **no transliteration and no auto-fill from `full_name`** — P-07 forbids it |
| `phone` | `String(30)` nullable | the width of `guardian_phone` **exactly** |
| `version` | `Integer` NOT NULL | ConcurrencyToken (ADR-028 P4); never exposed at the API boundary |
| `created_at` / `updated_at` | NOT NULL | |

- **No unique constraint.** Two guardians may share a name and a phone.
  A uniqueness rule here would be an invented deduplication policy
  (§18.10 item 1).
- **No `email`** — R-9's *"no guardian machinery (email etc.)"* names it.
  **No `address`, no `national_id`, no `occupation`, no `notes`, no
  `status`, no `is_active`** — no production evidence for any of them,
  and §4 has no lifecycle for a guardian.
- **No `payer_id`, no `is_payer`, no `billing_*`, no `account_*`, no
  `balance`, no `discount_*`** — §18.7.

**(2) `student_guardians` — the link**

| column | type | note |
|---|---|---|
| `id` | `String(36)` PK | |
| `tenant_id` | `String(36)` NOT NULL | |
| `student_id` | `String(36)` NOT NULL FK→`students.id` | |
| `guardian_id` | `String(36)` NOT NULL FK→`guardians.id` | |
| `relationship` | PG enum `guardianrelationship` NOT NULL | labels `FATHER`, `MOTHER`, `OTHER` — **verbatim from Product Truth §4** (*"father / mother / other"*, restated in OD-3 point 2). Three labels; nothing else may be added to the type under this authorization |
| `version` | `Integer` NOT NULL | a mis-entered `relationship` is corrected by UPDATE, so P4 applies |
| `created_at` / `updated_at` | NOT NULL | |
| `created_by` | `String(36)` nullable | |

- **`UNIQUE(tenant_id, student_id, guardian_id)`** —
  `uq_student_guardian_pair`, created by the PG migration and declared
  inline for sqlite (BCMP-006/007 precedent). One link per pair: the
  relationship kind is an *attribute* of the pair, not part of its key —
  the same person is not simultaneously father and mother of one student.
- **Unlink is a physical DELETE of the link row.** It is the only
  physical delete this amendment authorizes, and it removes an
  *association*, never a person: the `guardians` row is retained. Soft
  delete is not available — ADR-028 P4 forbids `deleted_at` /
  `was_deleted` — and R-1's no-physical-delete ruling is about
  `students`, not about an association row.
- **No `is_primary`, no `is_emergency_contact`, no `can_pick_up`, no
  `custody_status`** — §18.10 item 4.

**(3) `guardianrelationship` — enum mechanics**

`guardianrelationship` is a **new** PG type, so it is created by
`sa.Enum(...).create()` in the upgrade and dropped in the downgrade. This
is *not* the `ALTER TYPE … ADD VALUE` case, so **no `autocommit_block` is
needed** and the no-`DROP VALUE` caution (ADR-033 §19.5) does not apply.
Identical to the distinction ruled for `placementteststatus` in ADR-033
§20.6 — do not copy the `enrollmentstatus` mechanics here.

**Indexes.** `(tenant_id, student_id)` and `(tenant_id, guardian_id)` on
the link; `(tenant_id, phone)` on `guardians`, **non-unique**, for the
guardian search-and-reuse read (§4.3 capability row). **Nothing else.**

**Migration.** One new alembic revision whose `down_revision` is the
single head current at implementation (`f6a7b8c9d0e1` at the date of this
ruling); `alembic heads` must still print exactly one head afterwards.
Upgrade → inspect → downgrade → re-upgrade roundtrip per §8's discipline.

### 18.6 The link table, and the two free-text columns

**Why never a column.** T1's own conclusion, quoted in Product Truth
§4.1, is a `Parent` entity plus a link table, *"explicitly rejecting a
`parent_id` column on the student row, because a column cannot express
two guardians for one student or one guardian for many students"*. §29
OD-3's implementation consequence restates it, and GOV-02 field 12
mandates it. **A `parent_id`, `guardian_id` or `family_id` column on
`students` is forbidden** — the link table is not one option among two,
it is the only representable shape.

**`students.guardian_name` and `students.guardian_phone` are retained,
unchanged, and not deprecated by this amendment.** R-9 keeps them as
legacy-parity attributes; dropping them would break ADR-028's
additive-only rule and the Admission seed-capture contract that copies
into `admission_requests` (ADR-033 R-4). They are **not** the source of
truth for the guardian entity, and **no code may synchronise the two in
either direction** — neither a trigger, nor a mapper side effect, nor a
backfill. Creating one `guardians` row per distinct free-text string
would be an invented deduplication policy (§18.10 items 1 and 8).

**`admission_requests.guardian_name` and
`admission_requests.guardian_phone` are likewise retained.** ACT-26 field
12 requires that these be *"either migrated deliberately or left
untouched with the reason recorded"*. **They are left untouched**, and
the reason is recorded here: they are the R-4 seed capture of what an
applicant said at the desk, they are historical rows nothing may rewrite,
and converting them into links would require the deduplication rule
§18.10 item 1 withholds. ACT-27 field 15's failure mode — *"dropping the
free-text columns destroys history"* — is closed by this paragraph.

**An identity-only guardian reference on the admission request is
authorized, and it does not amend ADR-033.** A nullable
`admission_requests.guardian_id` FK → `guardians.id` is a **reference,
not ownership and not a copy** — exactly the shape R-7 of this ADR
ratifies for `enrollments.student_id`, read in the opposite direction.
R-4 forbids a Guardian *entity* in Admission and forbids copy and
snapshot; a stored id is none of those, so field 6's "exactly one ADR
amended" holds and ADR-033 R-4 stands verbatim. What stays prohibited is
unchanged: **Admission may not write, update or delete a `guardians` row
through any admission route**, may not navigate into guardian data as a
domain object, and may not stop populating the seed fields.

**Siblings.** A read over `student_guardians` — the students sharing a
`guardian_id` within the tenant. No `Sibling` entity, no `siblings`
table, no `family_id`, no stored count, no cached sibling list. OD-3
point 3.

### 18.7 No financial surface — OD-8 in terms

**The party model ships with no payer field, no family invoice and no
discount hook.** Not on `guardians`, not on `student_guardians`, not on
any Finance table, and not behind a feature flag or a nullable column
"for later".

- **No `payer_id`, `is_payer`, `payer_type` or `PayerModel`** anywhere —
  the legal-guardian / financial-payer distinction is E-14, held open by
  OD-8.
- **No family invoice.** `invoices.contract_id` stays a single FK to one
  enrollment-anchored contract (Product Truth §16.1 option B).
- **No `payment_allocations`** — on ADR-035's rejected list (§16.1
  option C).
- **No sibling or family discount, at any percentage** — GD-12; §16.1
  options D and E.
- **No `family_account`, `household`, `family_id`, or a balance on a
  guardian.**

**§16.2's four blockers.** This amendment discharges **blocker 1 only**
(*"no guardian identity to group by"*). Blockers 2 (no sibling-discount
rule content), 3 (no cross-invoice allocation, by ADR-035) and 4 (the
field evidence of three separate receipts) stand untouched. **Family
billing therefore remains NOT_DECIDED**, and §16.2's *"Do not prototype
a family account"* is unaffected. ACT-26 field 11 requires a test
asserting that no payer, invoice or discount field exists on any guardian
artifact; that test is the enforcement of this section.

### 18.8 Vocabulary — released and still forbidden

**Released by this amendment** (§11's freeze, narrowed by exactly this
list):

| token | kind |
|---|---|
| `guardian` | aggregate / entity, Students BC |
| `guardians` | table |
| `student_guardians` | link table |
| `GuardianId` | StronglyTypedId (ADR-024) |
| `guardianrelationship` | PG enum type (new) |
| `FATHER` · `MOTHER` · `OTHER` | enum labels — Product Truth §4 verbatim |
| `full_name` · `full_name_ar` · `phone` · `relationship` | columns |
| `guardian_id` | FK column — **on `student_guardians`, and as the nullable identity-only reference on `admission_requests` (§18.6). Never on `students`** |
| `RegisterGuardian` · `UpdateGuardian` · `LinkGuardianToStudent` · `UnlinkGuardianFromStudent` | commands |
| `GuardianRegistered` · `GuardianUpdated` · `GuardianLinkedToStudent` · `GuardianUnlinkedFromStudent` | events |

Events follow §7's discipline without exception: **`tenant_id`
mandatory**, published **post-commit only**, **catalog-only until
subscribers exist** — and this amendment introduces no subscriber.

**Still forbidden** — unchanged, or newly restated so it cannot be read
as released:

- `parent_id` · `guardian_id` · `family_id` **as a column on `students`**
  (§18.6);
- `Parent` · `parents` · `ParentStudent` **as entity or table names** —
  T1's sketch is the design argument, not the vocabulary; the ratified
  name is `guardian` / `guardians`, matching §4's own heading and the
  live columns;
- `persons` · `parties` · `party` · `PartyModel` · any shared person
  model (§18.4);
- `Sibling` · `siblings` · `sibling_count` · `sibling_discount`;
- `family` · `families` · `family_id` · `household` · `family_account` ·
  `family_invoice`;
- `payer` · `payer_id` · `is_payer` · `payer_type` · `PayerModel` ·
  `payment_allocations`;
- `guardian_portal` · any parent-portal artifact — Product Truth records
  the guardian portal **OUT_OF_SCOPE for V1**;
- `email` · `address` · `national_id` · `occupation` · `status` ·
  `is_active` **on the guardian entity** (§18.5);
- `is_primary` · `is_emergency_contact` · `can_pick_up` ·
  `custody_status`;
- `guardians.view` / `guardians.create` / `guardians.update` /
  `guardian.delete` **as permission codes** (§18.9);
- `students.delete` — still REJECTED (R-1), and unlinking is not a
  delete permission.

**R-9 — narrowed, not lifted.** Its ratification of the stored
legacy-parity attributes, and its prohibition on guardian machinery *on
the student row*, both stand. What is released is the entity beside it.

**ADR-033 R-4 — untouched.** **ADR-035 — untouched.** **ADR-029 —
untouched.** **§11's other rejected terms** (`student_type`, `cohort`,
`documents`, `contact-person` entities, `retention` states, `delete`
tokens, `archived`/`deletedAt`) — **all untouched.**

### 18.9 Permissions — zero new codes

| operation | code |
|---|---|
| view a guardian; list a student's guardians; guardian search at registration | `students.view` |
| register a guardian | `students.create` |
| update a guardian | `students.update` |
| link a guardian to a student; unlink | `students.update` |

GOV-02 field 10 asks whether guardian read/write needs its own codes.
**It does not.** Guardian identity is Students-BC data, so the ratified
three-code family (R-6) gates it, and the count of new permission codes
authorized by this amendment is **zero**. A `guardians.*` family is
forbidden (§18.8). Unlinking is an **update to the student's guardian
set**, deliberately not a delete code — R-1's rejection of
`students.delete` is not reopened.

§10's mechanics apply unchanged: ownership probes on every by-id route
(cross-tenant **403**, missing **404**, ID-008A); schemas
`extra="forbid"` → **422**; `school_id` mirrors `tenant_id` in every
response; `version` never exposed. Cross-tenant links are impossible by
construction — the repository is `_scoped()` on every read (§9) and both
sides of the link carry `tenant_id`.

### 18.10 What this amendment does not decide

Nine items. Each is left open deliberately, and **silence here is not
permission**.

1. **Guardian deduplication and matching.** No uniqueness rule on name or
   phone, no normalisation, no fuzzy match, no `MergeGuardians` command.
   Guardian *search* at registration is a read that **may legitimately
   return several rows**; deciding when two rows are the same person needs
   evidence no source provides. ACT-27 field 11's reuse test proves that
   a second child can be attached to a guardian **the operator selected**
   — it does not require automatic matching, and must not be implemented
   with any.
2. **Guardian deletion.** No `DELETE` on `guardians`, no cascade from
   `students`, no orphan cleanup. An unlinked guardian row is retained.
3. **Whether a student must have a guardian.** The link is optional and
   nothing here makes it mandatory for minors — a minority rule would
   need a birth-date threshold nobody has ruled, and adult learners
   explicitly may have none.
4. **A primary guardian, an emergency contact, or pickup authority.** No
   `is_primary` and no ordering. Which of several guardians is contacted
   first is a process nobody has documented.
5. **Guardian as financial payer** — E-14, held open by OD-8.
6. **Family billing and the sibling discount** — §18.7; GD-12; §16.2
   blockers 2, 3 and 4.
7. **A parent or guardian portal** — OUT_OF_SCOPE for V1.
8. **Backfilling `guardians` from either pair of free-text columns.**
   Not authorized (§18.6). It is a data act with a deduplication rule
   inside it, and item 1 withholds that rule.
9. **Whether a guardian may be *registered* from inside the admission
   flow, and under whose permission.** §18.9 gates registration with
   `students.create`, which reception may not hold. ACT-27 is buildable
   without settling this — it may **reference** a guardian that already
   exists. Extending the reception seed family is a separate
   authorization act, not a consequence of this one.

### 18.11 Per-act consequences

| act | before | after this amendment |
|---|---|---|
| **ACT-26** — guardian identity and the link | BLOCKED on GOV-02 | **UNBLOCKED.** Domain (field 2) = **the Students BC**. Scope is pinned by §18.5: `guardians`, `student_guardians`, `guardianrelationship` with three labels, the `uq_student_guardian_pair` unique, three indexes. Field 10 = **`students.view`/`create`/`update`, zero new codes** (§18.9). Field 12's free-text requirement is discharged by §18.6. Field 11's OD-8 guard test is required and §18.7 is its specification |
| **ACT-27** — guardian context on the admission record | BLOCKED on GOV-02, and on GOV-01 | **UNBLOCKED.** GOV-01 landed as ADR-033 §19 on 2026-08-24. The authorized change is the **nullable identity-only `admission_requests.guardian_id`** of §18.6, with both free-text columns retained. Field 12's Arabic condition is met: `guardians.full_name_ar` exists and P-07 forbids deriving it. Reuse is **operator-selected**, per §18.10 item 1 |
| **ACT-15, ACT-16** | run last | unaffected |

**Residual blocks after this amendment:** ACT-20 (the demand threshold) ·
GOV-04 … GOV-10 (owner decisions explicitly withheld — OD-4 through
OD-7) · family billing, the sibling discount and the payer model (GD-12,
E-14, OD-8) · and the nine items of §18.10.

**Nothing in this amendment authorizes Admission to write enrollment
persistence.** E-1 stands in full. **Nothing in it creates a new pipeline
state, a new admission state, or a new permission code.**

**AMENDMENT A1 — APPROVED 2026-08-24 — act GOV-02.**

---

## Amendment A2 — ADR-049 (2026-12-05) — family billing account

**Status:** ratified 2026-12-05. Full text: `docs/architecture/adr/ADR-049-family-billing-account.md`.

**Narrowed, exactly as follows — nothing else in this ADR changes:**

| § | Change |
|---|---|
| §18.7 | The blanket "no payer field … not on any Finance table" is narrowed for **one entity only**: Finance's `billing_accounts`. All other prohibitions stand. |
| §18.7 | **"No family invoice" stands unchanged.** `invoices.contract_id` remains a single FK to one enrollment-anchored contract. |
| §18.7 | **"No `payment_allocations`" stands unchanged** until `F-DP-02`. |
| §18.7 | `payments.invoice_id` becomes nullable **on Finance's own table**, under an XOR anchor (invoice XOR billing account). This is a Finance schema fact, not a party-model field. |
| §18.8 | `family_account` · `payer_id` · `is_payer` remain **forbidden on guardians and student_guardians**. Released vocabulary is `billing_account*` and `account credit`, in Finance only. |
| §18.10 | The guardian financial-surface guard test **stands unchanged** and remains mandatory. |

**What this amendment does not do:** no payer on the party model, no family invoice, no sibling discount, no allocation, no ledger, no cash session, no guardian portal.

---

## Amendment A3 — ADR-050 (2026-12-05) — payment allocation

**Status:** ratified 2026-12-05. Full text: `docs/architecture/adr/ADR-050-payment-allocation.md`.

| § | Change |
|---|---|
| §18.7 | The prohibition "No `payment_allocations`" is **lifted** — one Finance table only. |
| §18.7 | **"No family invoice" stands.** `invoices.contract_id` remains a single FK. |
| §18.7 | **No financial field on guardians** stands (`Amendment A2` narrowed nothing there, and this amendment narrows nothing further). |
| §18.7 | **No sibling or family discount** stands. |
| §18.8 | `payment_allocations` is released as Finance vocabulary only. All other forbidden tokens stand. |
| §18.10 | The guardian financial-surface guard test **stands unchanged**. |

**Boundary:** allocation is `billing_account → invoice`. It creates no payment request, no credit transfer, no ledger entry, and no family obligation.





