# BCMP-009 — Phase 0 Discovery: Next Business Context Identification

| | |
|---|---|
| **Sprint** | BCMP-009 (Phase 0 — Discovery; READ-ONLY) |
| **Stage** | Phase 0 — Discovery |
| **Repository** | `~/OneDrive/Desktop/EduNova/edunova-erp` |
| **Branch** | `chore/tech-003-repository-hygiene` (HEAD `85cc9cb`) |
| **Architecture** | All APPROVED ADRs (025–035) + BCMP-PC-001 |
| **Program Baseline** | BCMP-PC-001 (Execution Standard; OGR-001) |
| **Mode** | **READ ONLY** — zero repo/schema/runtime changes; zero commits |
| **Result** | **STOP GATE HIT (ADR-036 REQUIRED) · GO GATE MET — next BC = SUBJECTS** |
| **Date** | 2026-08-05 |

Every statement below was verified from live evidence in this sprint (PostgreSQL
`edunova` on localhost:5433, OpenAPI via `app.main.app.openapi()`, alembic head,
git history, router mounts, permission rows, seed script, test inventory, and the
frozen ADR set). No previous implementation report was used as proof.

---

## 1. Executive Summary

The program's certified BCs (Teaching 001, Enrollment 002, Group 003, Program 004,
Attendance 005, Admission 006, Assessment 007, Finance 008) leave **four live
legacy surfaces without any DDD model** — `students`, `classes`, `subjects`,
`academic_years` (ADR-028 §1, Option D "legacy-ratified islands" kept under the
hardened legacy stack until *"new domain development is separately approved"*).

Live evidence identifies **`subjects` as the strongest and only unambiguous next
context**:

1. **Dead runtime surface with a documented gap** — `app/api/v1/subjects.py`
   (authored at ID-008A, `c5cf391`, 2026-08-02) is permission-gated and complete
   but **never mounted** in `app/main.py`; the pending mount is an explicit
   `PROJECT_STATUS.yaml` `next_tasks` item. OpenAPI live = **0 subject paths**.
2. **Cross-BC contract with two CERTIFIED BCs** — live FK `enrollments.subject_id`
   (BCMP-002) and `groups.subject_id` (BCMP-003); the certified Group BC runs a
   **live read of `subjects`** (ADR-030 §4 invariant 3, `_ReferenceValidator`) via
   the legacy `SubjectRepository`.
3. **Live-seeded permission family** — `subjects.view/create/update/delete` ×4 in
   `identity_role_permissions` (School Admin) — the **only** of the four unmapped
   surfaces whose router permission codes are already present in the live DB.
4. **Zero runtime writers, zero rows** — `SubjectService` is the sole writer and is
   unreachable (router unmounted); `subjects` holds **0 rows** → zero cutover /
   backfill risk.

**STOP GATE HIT:** ADR-028 Option D conditions "new domain development is
separately approved" → **ADR-036 ratification required** before implementation.
**GO GATE MET:** single evidence-backed context = **Subjects** (identity-anchor BC:
`code`/`name` uniqueness per school, `is_active` lifecycle only, no status
machine, no events; tenant by construction).

---

## 2. Live Evidence

### 2.1 Live PostgreSQL — `subjects` table (verbatim catalog)

`information_schema.tables` (public): **34 tables**; `subjects` present; **0 rows**.

```
Column      | Type                         | Nullable | Default
id          | character varying(36)        | NOT NULL |
school_id   | character varying(36)        | NOT NULL |
code        | character varying(20)        | NOT NULL |
name        | character varying(100)       | NOT NULL |
description | text                         | NULL     |
display_order| integer                     | NOT NULL |
color       | character varying(20)        | NULL     |
icon        | character varying(100)       | NULL     |
is_active   | boolean                      | NOT NULL |
created_at  | timestamp without tz         | NOT NULL |
created_by  | character varying(36)        | NULL     |
updated_at  | timestamp without tz         | NOT NULL |
updated_by  | character varying(36)        | NULL     |
```

Indexes: `subjects_pkey` (id) · `ix_subjects_school_id` (school_id) ·
`uq_subject_code_per_school` UNIQUE(school_id, code) ·
`uq_subject_name_per_school` UNIQUE(school_id, name).
FK out: `subjects_school_id_fkey → schools(id)`.
**No `version`, no `tenant_id`, no `was_deleted`, no enum** — legacy-raw shape
identical to Finance/Enrollment pre-migration.

### 2.2 FK inbound — cross-BC contract (live)

| Constraint | Table → subjects | Owner BC (certified) | Effect |
|---|---|---|---|
| `enrollments_subject_id_fkey` | `enrollments.subject_id` | **BCMP-002 Enrollment** | identity anchor (NOT NULL, aggregate invariant per ADR-029 §6.4/§8) |
| `groups_subject_id_fkey` | `groups.subject_id` | **BCMP-003 Group** | identity anchor + **live read validation** (ADR-030 §4 invariant 3) |

FK delete action: **NO ACTION** (PG default) — hard delete of a referenced subject
fails at DB level. No FK from `lessons`/`learning_sessions`/`teachers`/`classes`/
`attendance_records` (verified — zero additional inbound FKs).

### 2.3 Runtime surface

- `app/main.py` mounts 13 business routers + identity: students, teachers,
  academic_years, programs, classes, levels, groups, enrollments, attendance,
  admission, assessment, lessons, finance. **`subjects` is NOT imported or
  mounted.**
- OpenAPI (live via `app.openapi()`): **83 paths / 113 methods**, `subject` paths
  = **0**.
- `app/api/v1/subjects.py` (683-LOC legacy stack total, incl. router): 5 endpoints
  (`GET /subjects`, `GET /subjects/{id}`, `POST /subjects`, `PUT /subjects/{id}`,
  `DELETE /subjects/{id}`), each gated `require_permission("subjects.*")` +
  `get_current_tenant`; tenant scoping via `school_id`. Router is complete,
  compiles, and is referenced by zero importers.

### 2.4 Legacy surface inventory (exact)

| File | LOC | Role |
|---|---|---|
| `app/services/subject_service.py` | ~185 | CRUD + uniqueness invariants; `_get_subject` tenant-guarded; **delete has NO in-use guard** |
| `app/repositories/subject_repository.py` | ~87 | `BaseRepository[Subject]`; by_id/by_code/by_name/exists_code/exists_name; `list_by_school` |
| `app/schemas/subject.py` | ~49 | `SubjectCreate/Update/Response` |
| `app/exceptions/subjects.py` | ~33 | `SubjectNotFoundException` 404 · `SubjectAlreadyExistsException` 409 · `SubjectInUseException` 409 — **never raised anywhere** |
| `app/models/subject.py` | ~158 | ORM on `Base.metadata` (via `app/db/base.py`); **`cascade="all, delete-orphan"` on `groups`/`enrollments` relationships** |
| `app/api/v1/subjects.py` | ~171 | authored router (unmounted) |
| **Total** | **683** | |

Writer graph (dormant): `SubjectService` only. Reader graph (live): Group BC
`_ReferenceValidator` (`app/application/group/handlers.py` → legacy
`SubjectRepository`, tenant-checked), legacy `GroupService` (retained per
BCMP-003). Enrollment BC stores `subject_id` (no runtime lookup).

### 2.5 Permissions (live `identity_role_permissions`, 60 rows / 11 families)

| Family | Live rows | Role |
|---|---|---|
| **subjects** | view, create, update, delete | **School Admin** (43 codes) |
| (others: academic_years, attendance, classes, enrollments, groups, levels, programs, students, teachers, teaching) | — | School Admin / Teacher |
| super_admin | 9 codes only (students.*, teachers.*, teaching.record_attendance) | — |

Seed script (`scripts/seed_identity_roles.py` lines 102–105) carries
`subjects.view/create/update/delete` in the School Admin family. **`subjects` is
the only one of the four unmapped surfaces with a router-ready (mounted-0) seeded
family.** Legacy `permissions` table: **0 rows** (static catalog unused).

### 2.6 Git / alembic

- `app/api/v1/subjects.py` history: `7727b63` Release EduNova Core v1.0 →
  `c5cf391` (ID-008A blockers, 2026-08-02) — permission-gated then, **deferred
  mount explicitly recorded** in `PROJECT_STATUS.yaml` `next_tasks` (line 183).
- Alembic: single head **`c9d4e5f6a7b8`** (BCMP-008), current == head on dev DB.
  **No subjects migration ever** (table is pre-alembic baseline).
- Working tree clean (`git status` = only `graphify-out/` untracked).

### 2.7 Tests

- **Zero** subjects-specific test files (`tests/api/business/` etc.).
- Group API tests (`test_groups_api.py`) **insert `Subject` rows directly into
  sqlite** (`Subject(id=f"subject-{suffix}", school_id=tenant_id, …)`) to satisfy
  the certified invariant-3 validator; enrollment API tests use bare subject ids
  (no rows — enrollment path does no subject lookup).

---

## 3. Evidence Matrices

### M-1 Schema | Candidate comparison (live)

| Table | Rows | tenant_id | version | was_deleted | enum | Router mounted | Perms live-seeded |
|---|---|---|---|---|---|---|---|
| `subjects` | 0 | ✗ | ✗ | ✗ | ✗ | **✗ (authored, unmounted)** | **yes (×4)** |
| `students` | 0 | ✗ | ✗ | ✗ | ✗ | yes (legacy) | yes (super_admin) |
| `classes` | 0 | ✗ | ✗ | ✗ | ✗ | yes (legacy) | yes |
| `academic_years` | 0 | ✗ | ✗ | ✗ | ✗ | yes (legacy) | yes |
| modernized ref: `lessons` | 0 | ✓ | ✓ | ? | ✓ | yes (certified) | — |

### M-2 Writers

| Table | Code writer | Reachable at runtime | Direct write in tests |
|---|---|---|---|
| subjects | `SubjectService` only | **no** (router unmounted) | yes (group/API tests) |
| students | `StudentService` | yes | yes |
| classes | `ClassService` | yes | yes |
| academic_years | `AcademicYearService` | yes | yes |

### M-3 Readers / consumers (live, from certified code)

| Consumer | BC | Reads subjects | Via |
|---|---|---|---|
| Group `_ReferenceValidator` | BCMP-003 (CERTIFIED) | **yes — live** | legacy `SubjectRepository` (tenant-checked) |
| GroupService (retained) | BCMP-003 | yes | legacy repo |
| Enrollment aggregate | BCMP-002 (CERTIFIED) | stores `subject_id` (no lookup) | — |
| Group/Enrollment FK (DB) | — | NO ACTION | — |

### M-4 Lifecycle / vocabulary

- `is_active` boolean only (`activate()`/`deactivate()` methods); **no status
  enum, no state machine, no events, no version token**.
- Vocabulary (live columns): `code`, `name`, `description`, `display_order`,
  `color`, `icon`, `is_active`. No invented concepts — nothing to freeze.

### M-5 Cross-BC contract (certified anchor precedent)

Same pattern as Finance↔Enrollment: certified BCs reference `subjects.id`
**identity-only**; a Subjects BC must remain reference-only for Enrollment/Group
(no ownership duplication, no `.groups`/`.enrollments` navigation in domain).

### M-6 Permission / authorization

`subjects.*` (incl. **`subjects.delete`**) seeded to School Admin; router already
uses `require_permission` + `get_current_tenant` — mount-facing surface complete.

### M-7 Migration impact

Additive per ADR-028/ADR-027 precedent: `tenant_id` (backfill = `school_id`,
mirror), `version INTEGER NOT NULL DEFAULT 1`; **no drops, no new tables/enums**.
0 rows → no data backfill exercise.

### M-8 Retirement feasibility (strangler per ADR-028 §2)

Clean cut-over: unmount-0 → mount router; replace legacy
service/repo/schema/exceptions with ratified domain+application+infrastructure;
retain or retire `models/subject.py` catalog parity (BCMP-004/005/006/008
precedent: additive `tenant_id`/`version` on the catalog model).

---

## 4. Risk Register

| ID | Risk | Evidence | Severity | Mitigation direction (ADR-036 scope) |
|---|---|---|---|---|
| R-1 | **`subjects.delete` permission + DELETE endpoint seeded** — violates the certified standard (no delete codes; terminal-state guards) | live perms ×4; router has `DELETE /subjects/{id}` | HIGH | Ratify delete policy: soft-delete guard (409 when referenced) or drop delete code (Finance precedent: CANCELLED terminal, no delete) |
| R-2 | **ORM `cascade="all, delete-orphan"` on `Subject.groups`/`Subject.enrollments`** — an ORM-side delete would cascade-delete CERTIFIED BC rows | `app/models/subject.py` relationships | HIGH | Remove cascades in ratification; delete-guard re-implemented at service (ConflictError 409) |
| R-3 | `SubjectInUseException` defined but **never raised**; service delete has no in-use check (PG NO ACTION only → IntegrityError 500 risk when mounted) | grep: defined in exceptions only; `delete_subject` body has no check | MED | Ratified delete-guard (standard 409) |
| R-4 | **Cross-BC asymmetry** — Enrollment stores `subject_id` without runtime existence validation; Group validates on create/update only; no subject rename-propagation semantics | handler diffs; FK-only enforcement | MED | Ratify reference-only anchor contract (Enrollment anchor precedent); decide rename/activation policy |
| R-5 | Enforcing `subjects.delete` on a 0-row table today; delete semantics undefined for referenced subjects | live 0 rows; FKs NO ACTION | LOW | Definition in ADR; no data to backfill |
| R-6 | Vocabulary drift risk (`is_active` dual flags) | ADR-030 R-5 precedent | LOW | Keep `is_active` stored legacy-parity, no derived semantics |
| R-7 | Permission family not on super_admin (dev DB) — mount would 403 for super_admin on subjects paths | live: super_admin = 9 codes, no subjects | MED | Extend seed family to super_admin + School Admin (Finance precedent) |
| R-8 | Dormant unratified `AcademicYear` entity already exists in Enrollment domain — do NOT confuse with `academic_years` surface (not this BC) | `app/domains/enrollment/entities/academic_year.py` (0 importers) | LOW | Kept out of scope; note in ADR |
| R-9 | Identity legacy tables (`users/roles/user_roles/role_permissions/permissions`) — out of BCMP scope | live: `permissions` 0 rows; ID program owns identity | — | No action (recorded) |

---

## 5. Decision Matrix (candidates: the four unmapped legacy surfaces, ADR-028 §1)

| Criterion (evidence) | **subjects** | students | classes | academic_years |
|---|---|---|---|---|
| Cross-BC FK from CERTIFIED BCs | **2 (enrollments, groups)** | 3 (enrollments, admission, assessment) | 0 (ref'd by academic_years only) | 0 (refs classes) |
| Live certified reader | **yes (Group invariant 3)** | no (legacy only) | no | no |
| Router already authored + gated | **yes (unmounted — documented gap)** | mounted (legacy) | mounted (legacy) | mounted (legacy) |
| Permission family in live DB | **yes (×4, School Admin)** | yes (super_admin only) | yes | yes |
| Runtime writers today | **0 (dormant)** | live legacy | live legacy | live legacy |
| Rows to backfill | **0** | 0 | 0 | 0 |
| Full legacy stack to strangler | **yes (683 LOC)** | yes | partial | partial |
| Documented deferred item | **yes (PROJECT_STATUS next_tasks)** | no | no | no |
| Risk of cutover | **lowest** | high (live surface) | low | low (dormant entity confusion) |
| **Verdict** | **SELECT** | candidate | candidate | candidate |

**Result: Subjects is the single evidence-backed next Business Context.**

---

## 6. STOP / GO Determination

| Gate | State | Basis |
|---|---|---|
| **STOP GATE** | **HIT** | ADR-028 Option D: subjects is a legacy-ratified island; "new domain development" requires **separate approval** → **ADR-036 REQUIRED** before implementation (BCMP-PC-001: refusal to ratify before coding; BCMP-008 STOP precedent) |
| **GO GATE** | **MET** | Evidence-backed single context (Subjects); 0 rows; 0 live writers; 2 certified-BC anchors; live-seeded permission family; complete wired-but-unmounted router; additive migration possible with zero backfill; strangler cut-over clean |

**Recommendation:** **ADR-036 — Subjects BC ratification** (governance-only, no
code/schema/commits), then **BCMP-009 implementation per ADR-036**.

---

## 7. Recommended ADR-036 Scope (for the Discovery hand-off)

- **Context:** Subjects BC (live `subjects` table; identity-anchor semantics).
- **Catalog:** verbatim columns + uniqueness `(school_id, code)` / `(school_id, name)`
  (§2.1); `is_active` stored legacy-parity (no invented lifecycle).
- **Tenancy:** additive `tenant_id` (backfill = `school_id`, ADR-027 mirror) +
  `version` DEFAULT 1; single alembic head preserved.
- **Cross-BC contract:** reference-only anchor for Enrollment (BCMP-002) and
  Group (BCMP-003); no ownership duplication; Group invariant-3 validator
  re-pointed to the ratified reader (frozen repo standard).
- **Permissions:** resolve R-1/R-7 — delete-code decision (recommend: no
  `subjects.delete` in production gating per Finance precedent; soft terminal
  state instead) + family on super_admin + School Admin.
- **Delete policy:** resolve R-2/R-3 — remove ORM cascades; delete-guard 409
  (ConflictError) per certified standard.
- **Retirement:** legacy `subject_service/repository/schemas/exceptions` retired;
  `models/subject.py` kept as catalog parity with additive columns (BCMP
  precedent) or retired with migration reconciliation.
- **OpenAPI impact:** 83 paths → 84 paths / 113 → 118 methods (subject
  list/get/create/update; delete per ADR decision). No `/billing`-style residue.
- **Out of scope (recorded):** `students`/`classes`/`academic_years` stay Option-D
  hardened legacy (future BCMP candidates); dormant Enrollment `AcademicYear`
  entity unfiled; identity legacy tables (ID program); refunds/GroupPriceSet
  (ADR-035 C9/R-7 DEFERRED v1.1).

---

## 8. Roadmap Impact

- ADR-028 Option D first ratification: unlocks the first of the four unmapped
  surfaces; ADR_INDEX 11 → 12 APPROVED (if ADR-036 passes).
- Certification chain expected: BCMP-009 implementation → BCMP-009R → (009A) →
  (009AR) → Stage-7 Commit per Execution Standard (BCMP-PC-001); OGR-001.
- Remaining Option-D surfaces (`students`, `classes`, `academic_years`) + R-7
  adjacent work (assessment layer, finance GroupPriceSet) + ADR-035 deferred
  refunds v1.1 remain the open roadmap queue after Subjects.

---

## 9. Success Criteria / Compliance

| Criterion | State |
|---|---|
| Repository unchanged | ✓ (`git status` = `graphify-out/` only, untracked) |
| Runtime unchanged | ✓ (no mounts/code touched) |
| Schema unchanged | ✓ (read-only queries; alembic current == head `c9d4e5f6a7b8`) |
| One report created | ✓ (this document) |
| Evidence-backed decision | ✓ (matrices M-1…M-8, Risk Register, Decision Matrix above) |
| STOP exists → recommend ADR | ✓ → **ADR-036** |
| GO → recommend implementation | ✓ → **BCMP-009 implementation (after ADR-036)** |

---

## 10. Evidence Appendix (live command evidence)

- `SELECT table_name FROM information_schema.tables WHERE table_schema='public'`
  → 34 tables incl. `subjects`; `SELECT count(*) FROM subjects` → **0**.
- `\d subjects` → 13 columns, 4 indexes, 2 unique constraints, 1 FK→schools
  (§2.1 verbatim).
- FK inbound: `pg_constraint WHERE confrelid='subjects'` →
  `enrollments_subject_id_fkey`, `groups_subject_id_fkey` (both NO ACTION).
- `SELECT permission_code FROM identity_role_permissions WHERE … subject` → 4
  rows; roles: School Admin 43 / Teacher 8 / super_admin 9; 11 families; legacy
  `permissions` table 0 rows.
- `app.openapi()` → 83 paths / 113 methods; 0 subject paths.
- `alembic heads` + `alembic current` → `c9d4e5f6a7b8 (head)` both.
- `git log --oneline --all -- backend/app/api/v1/subjects.py` → `7727b63`,
  `c5cf391` (ID-008A, 2026-08-02); `PROJECT_STATUS.yaml:183` documents the
  deferred mount.
- `wc -l` legacy stack = **683 LOC** (§2.4).
- Tests: no subjects test file; `test_groups_api.py` inserts `Subject` rows
  directly (sqlite fixture) — only subject writers today.
- ADRs: ADR-028 §1/§2 (four unmapped surfaces, Option D, "separately approved"),
  ADR-029 §6.4/§8 (`subject_id` aggregate invariant), ADR-030 §4 invariant 3
  (group validator reads subjects), ADR-035 §6 (no finance↔subject coupling).