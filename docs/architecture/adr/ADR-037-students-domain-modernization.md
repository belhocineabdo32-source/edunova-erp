# ADR-037 — Students Domain Modernization

| | |
|---|---|
| **Status** | **APPROVED → FROZEN** |
| **Date** | 2026-08-05 |
| **Governing** | ADR-028 Option D (hardened legacy — separate approval required); BCMP-010 Discovery (STOP GATE HIT / GO GATE MET — Students) |
| **Sequence** | ADR-036 → ADR-037 (12 → 13 APPROVED) |
| **Precedes** | BCMP-010 implementation |
| **Type** | Domain Modernization (A-additive: live table + additive columns; no new tables) |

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
| **R-9** | `guardian_name`/`guardian_phone`, `address`, `email`, `phone` live columns | legacy attrs | **Ratify stored legacy-parity attributes** — no guardian machinery (email etc.) | Domain | none | vocabulary frozen |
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

---

## 11. Vocabulary Freeze

**Ratified vocabulary**: `student`, `students`, `student_code`,
`first_name`, `last_name`, `gender`, `birth_date`, `email`, `phone`,
`address`, `guardian_name`, `guardian_phone`, `enrollment_date`,
`status` (ACTIVE/SUSPENDED/GRADUATED/TRANSFERRED), `MALE/FEMALE` —
verbatim from the live table + seeds.

**Rejected (forbidden)** — no production evidence: `student_type`,
`cohort`, `documents`, `contact-person` entities, `retention` states,
`guardian entity` beyond the marked two columns, `delete` tokens,
`archived/deletedAt` fields. Probes asserted at the implementation
 gates.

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