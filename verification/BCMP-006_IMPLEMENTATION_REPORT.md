# BCMP-006 — Admission Domain Modernization: Implementation Report

- **Sprint:** BCMP-006 (Admission BC — B greenfield per ADR-033)
- **ADR:** ADR-033 Admission Domain Modernization (APPROVED/FROZEN, 2026-08-03)
- **Sources of truth:** `docs/architecture/adr/ADR-033-admission-domain-modernization.md`,
  `verification/BCMP-006_DISCOVERY_REPORT.md`, live PostgreSQL schema
- **Status:** IMPLEMENTATION COMPLETE — ready for BCMP-006R independent certification review
- **Date:** 2026-08-03

---

## 1. Executive Summary

ADR-033 was implemented **exactly** — no redesign, no invented concepts, no
architectural decisions beyond the ratified catalog. All six phases executed
and verified:

1. **Island retirement** — the 37-file Admission island (`app/domains/admission/`,
   `app/application/admission/`, `app/infrastructure/persistence/admission/`) and
   its 153 sqlite-only tests were removed after zero-consumer audits; the dead
   export block (17 tokens) was stripped from `app/application/__init__.py`; the
   island contract row was removed from `tests/domains/shared/test_read_repository.py`.
2. **Greenfield migration** `a4e8c2f9b1d6` (`bcmp006_admission_greenfield`) —
   `admission_requests` + `admission_notes` + new PG enum `admissionstatus`
   (NEW/ENROLLED/CANCELLED) + 4 FKs + 3 indexes + ConcurrencyToken `version`
   defaults; **NO `admission_contact_attempts`** (ADR-033 §11); sqlite and
   live-PG roundtrips verified on throwaway databases; single head; the real
   `edunova` dev DB was **not** migrated (still `7b1e5d9c2a83`).
3. **Domain** — `AdmissionRequest` aggregate + `AdmissionNote` leaf; lifecycle
   NEW→ENROLLED (terminal, only on confirmed enrollment intake) |
   NEW→CANCELLED (terminal); 3 ratified events; no Person/Guardian entities, no
   snapshots; Program/Level are reference identity only.
4. **Infrastructure** — tenant-scoped, repository-first core tables
   (`create_type=False` enum), zero-translation mappers (restore
   `_version`+`_base_version`), version-guarded UPDATE→ConflictError, delete
   guard (raw COUNT on `admission_notes`→409), commit-free.
5. **Application** — 4 commands + 2 queries + 6 handlers + DTOs +
   `_AdmissionReferenceValidator` (parity 404/422) + enrollment intake probes
   (ADR-033 §8); legacy repos are frozen readers only.
6. **API** — 6 ratified endpoints, permission-gated
   (`admission.view/create/cancel/enroll`), tenant-scoped, ID-008A ownership
   probe (403), error mapping 404/409/422/400; permission family seeded in
   `scripts/seed_identity_roles.py`.

**Quality gates (all green):** pytest **2,279 passed / 0 failed**; ruff **0 new
violations** (only the frozen 11-site baseline); mypy **641 files clean**;
compileall; configure_mappers; **OpenAPI 61 → 66 paths** (6 new methods on 5
new path groups); alembic **single head `a4e8c2f9b1d6`**; live-PG smoke green.

---

## 2. Phase 1 — Island Retirement (ADR-033 §9)

### 2.1 Zero-consumer / import / runtime audits (executed before deletion)

- Runtime audit: `app/main.py` mounts 16 routers + 1 commented (`billing`) —
  **none admission**; the island had no router and no OpenAPI surface.
- Import audit: only two in-tree references to the island existed:
  1. `app/application/__init__.py` — dead export block (17 island tokens in
     `__all__` with no importable symbol backing them — BCMP-004A F-2 pattern);
  2. `tests/domains/shared/test_read_repository.py` — island contract entry
     (`"admission"`, AdmissionRepository, AdmissionRequest, str) + 2 imports.
- No other consumer (no services, no seeds, no scripts, no alembic files
  referenced island packages).

### 2.2 Deletions

| Artifact | Removed |
|---|---|
| `app/domains/admission/` | 29 py files (island) |
| `app/application/admission/` | 5 py files (island) |
| `app/infrastructure/persistence/admission/` | 3 py files (island) |
| Island tests (`tests/domains|application|infrastructure/admission/`) | **153 tests** (105 domain / 33 application / 15 infrastructure) |
| `app/application/__init__.py` dead tokens | 17 tokens (12 token groups) |
| `test_read_repository.py` island entry | 1 contract row (−4 parametrized tests) |
| Framework independence (`test_framework_independence.py`) | −29 (the island's 29 domain source files) |

### 2.3 Baseline reconciliation (exact arithmetic)

```
2,361  certified baseline (BCMP-005AR)
− 153  island tests
−   4  read_repository island contract row (parametrized ×4)
−  29  framework-independence tests for the island's 29 domain source files
─────
2,175  retirement baseline (verified by collection)
+   8  read_repository re-add (2 new contract rows × 4 test methods)
+  19  framework-independence tests for the 19 new domain source files
+  77  new admission tests (19 domain + 23 application + 17 infra + 18 API)
─────
2,279  FINAL — pytest 2,279 passed / 0 failed (live run)
```

ADR-033's baseline formula `2,361 − 153 − 1 + F + N (N ≥ 56)` resolves
empirically: the read_repository row is 4 parametrized tests, the framework
re-add `F = 27` materialized, and **N = 77 ≥ 56** ✓.

---

## 3. Phase 2 — Greenfield Migration (ADR-033 §11)

### 3.1 Migration matrix

| Item | Ratified (ADR-033 §11) | Implemented |
|---|---|---|
| Revision | greenfield, down `7b1e5d9c2a83` | `a4e8c2f9b1d6` `bcmp006_admission_greenfield` (single head) |
| Type | `admissionstatus` NEW/ENROLLED/CANCELLED | created by the table DDL on PG (implicit `CREATE TYPE`, verified live); skipped on sqlite (`create_type=False` → VARCHAR) |
| `admission_requests` | 1:1 aggregate table | 15 columns exactly per catalog (id, tenant_id NOT NULL, first_name 100, last_name 100, email 255 NULL, phone 50 NULL, guardian_name 150 NULL, guardian_phone 50 NULL, program_id NOT NULL, level_id NOT NULL, student_id NULL, status default `'NEW'::admissionstatus`, version default 1, created_at, updated_at timestamptz) |
| `admission_notes` | leaf | 6 columns (id, tenant_id, admission_request_id, content 2000, created_by 100 NULL, created_at) — **no version column** |
| FKs | program/level/student anchors + notes CASCADE | 4 FKs (`fk_admission_requests_program_id/level_id/student_id`, `fk_admission_notes_admission_request_id` ON DELETE CASCADE) — PG only (sqlite cannot ALTER ADD CONSTRAINT; BCMP-003/004/005 precedent) |
| Indexes | approved set | `ix_admission_requests_tenant_id`, `ix_admission_notes_tenant_id`, `ix_admission_notes_admission_request_id` |
| `admission_contact_attempts` | **NOT created** | NOT created (serves only the rejected pipeline — §11 authority) |
| Downgrade | full reverse | FKs → indexes → tables → type; verified live |
| Destructive change | none | none (additive greenfield) |

### 3.2 Roundtrip evidence

- **sqlite** (throwaway file DB, full chain): upgrade → 15/6 columns + defaults
  (`'NEW'`, version 1) + 3 indexes → downgrade to `7b1e5d9c2a83` (0 admission
  tables) → upgrade → `current == head`.
- **live PostgreSQL** (throwaway DB `edunova_bcmp006_smoke`, full chain from
  base): `Running upgrade ... -> a4e8c2f9b1d6` OK; inspected:
  `status USER-DEFINED default 'NEW'::admissionstatus`, `version integer
  default 1`, 4 FKs, 3 indexes, enum members NEW/ENROLLED/CANCELLED →
  downgrade (0 tables, 0 type) → upgrade → `current == head`.
- Real `edunova` dev DB untouched: version remains `7b1e5d9c2a83`.
- `tests/infrastructure/identity/test_identity_migration.py` (runs the full
  chain on sqlite) — **passes**.
- FK enforcement is **live and real** on PG: inserting an unanchored
  `program_id` fails with `ForeignKeyViolation` (probed during smoke).

---

## 4. Phase 3 — Domain Layer (`app/domains/admission/`, 19 files)

### 4.1 Catalog (ADR-033 §5/§7/§10)

| Item | Implementation |
|---|---|
| `AdmissionRequest` aggregate | `create` (NEW by construction) / `cancel` / `request_enrollment` / `add_note`; `_transition` enforces `can_transition_to`; tenant_id field (tenant-by-construction, ADR-027); version increments on transition (P4); updated_at touched |
| `AdmissionNote` leaf | `Entity` (no version); content ≤ 2000; ambient `created_by`; `create()` guards; no lifecycle, no event |
| `AdmissionStatus` | NEW/ENROLLED/CANCELLED only — `_valid_transitions()` = NEW→{ENROLLED, CANCELLED}, terminals closed (island 9-state pipeline absent) |
| `Applicant` VO | first/last name required ≤100, email ≤255, phone ≤50 — shaped to `students` columns |
| `GuardianData` VO | guardian_name ≤150 / guardian_phone ≤50 only (column parity; no invented guardian_email/relationship) |
| Exceptions | `InvalidAdmissionConfigurationError`, `InvalidAdmissionStateError` |
| Events (3, v1) | `AdmissionRequestCreated` (admission_id/tenant_id/program_id/level_id + applicant seed + student_id), `AdmissionRequestCancelled` (admission_id/tenant_id + cancelled_by), `EnrollmentRequested` (admission_id/tenant_id/program_id/level_id/student_id/enrollment_id + applicant seed) |
| Rejected | Person/Guardian entities, DesiredProgram/Level snapshots, pipeline states/commands/events, `preferred_schedule_*`, `source`, contact attempts (vocabulary freeze) |

### 4.2 Domain tests (19)

Lifecycle matrix (transitions + terminal rejection), VO bounds, event payloads,
note bounds + no-event guarantee, capture-at-confirmation (`student_id` set by
`request_enrollment`), reference identity as plain ids.

---

## 5. Phase 4 — Infrastructure (`app/infrastructure/persistence/admission/`)

| Item | Implementation |
|---|---|
| Core tables | `admission_requests_table` / `admission_notes_table` — `MetaData()`-local `Table` objects, mirror shapes only (FKs live in PG), `PgEnum(..., create_type=False)` |
| `SqlAlchemyAdmissionRequestRepository` | tenant `_scoped()` reads; unscoped **writes refused** (ValueError, ADR-028 §9); version-guarded `UPDATE ... WHERE version = base` → `ConflictError` (409); delete guard: raw `COUNT` on `admission_notes` → `ConflictError` (409) — never cascades; commit-free |
| `SqlAlchemyAdmissionNoteRepository` | tenant-scoped; `list_by_request` ordered by created_at asc; leaf delete; no version (ADR-033 §11) |
| Mappers | zero-translation: `tenant_id` written verbatim from the aggregate; status name-token verbatim; restore `_version` + `_base_version` (P4) |

### Infrastructure tests (17)

Add/get/list roundtrips, tenant-scoped reads (foreign tenant invisible),
unscoped writes refused, version conflict → ConflictError with success-path
base-version advance, delete guard (referenced → ConflictError; unreferenced
delete OK; leaf delete OK), created_at-desc ordering, no version column on
notes, zero-translation row probe.

---

## 6. Phase 5 — Application Layer (`app/application/admission/`)

### 6.1 Commands / queries (ADR-033 §7)

- 4 commands: `CreateAdmissionRequestCommand`, `CancelAdmissionRequestCommand`,
  `RequestEnrollmentCommand`, `AddAdmissionNoteCommand` (8 pipeline commands
  rejected).
- 2 queries: `GetAdmissionRequestByIdQuery`, `ListAdmissionRequestsQuery`
  (tenant-scoped, created_at desc).
- DTOs: `AdmissionRequestDTO`, `AdmissionNoteDTO` — no version exposed at the
  API boundary (P4).

### 6.2 Handlers + invariants (ADR-033 §5.4)

`_AdmissionReferenceValidator` (frozen readers — legacy ORM repos, read-only):
1. program exists + same-tenant → NOT_FOUND 404;
2. level exists + same-tenant → NOT_FOUND 404, plus **level↔program pairing**
   → INVALID_STATE 422 (BCMP-003 parity);
3. student (when present) exists + same-tenant → NOT_FOUND 404.

`RequestEnrollmentHandler` — the ADR-033 §8 intake (mission CROSS-BC CONTRACT
"Enrollment confirmation ends Admission"):
1. request exists + same-tenant → 404;
2. enrollment exists + same-tenant → 404 (frozen reader probe on
   `enrollment_id`; foreign tenant never leaks);
3. student linkage: the enrollment row's student is the source of truth; a
   captured/command `student_id` must match → INVALID_STATE 422;
4. program/level parity: enrollment program/level must match the request's
   anchors → INVALID_STATE 422;
5. transition NEW→ENROLLED (terminal), `request.student_id` set from the
   enrollment row, `EnrollmentRequested` published post-commit.

Admission never writes `students`/`enrollments` (single-writer discipline).

### 6.3 Application tests (23)

Full invariant matrix: create parity (404/422/400), cancel (404/terminal 400),
notes (404/400, no event), enroll intake (404/404-foreign/422 student/422
program/422 level/terminal 400), post-commit event capture, tenant-scoped
queries (foreign → 404).

---

## 7. Phase 6 — API (`app/api/v1/admission.py` + `app/schemas/admission.py`)

### 7.1 Endpoint matrix (6; OpenAPI 61 → 66 paths / 6 new methods)

| Endpoint | Method | Permission | Tenant-scoped | Ownership probe | Errors mapped |
|---|---|---|---|---|---|
| `/admission-requests` | GET | `admission.view` | list scoped | — | — |
| `/admission-requests` | POST | `admission.create` | repo scoped | refs parity | 404/422/400 |
| `/admission-requests/{request_id}` | GET | `admission.view` | repo scoped | **ID-008A → 403** (unscoped probe distinguishes missing 404 / foreign 403) | 404/403 |
| `/admission-requests/{request_id}/cancel` | POST | `admission.cancel` | repo scoped | handler parity | 404/400 |
| `/admission-requests/{request_id}/enroll` | POST | `admission.enroll` | repo scoped | handler parity | 404/422/400 |
| `/admission-requests/{request_id}/notes` | POST | `admission.create` | repo scoped | handler parity | 404/400 |

Schema boundary: `school_id` mirrors `tenant_id` (zero translation, ADR-027);
`status` serializes the `admissionstatus` name-token verbatim; `version` never
exposed; `extra="forbid"` on all request bodies; applicant field bounds match
the `students` columns.

### 7.2 Authorization matrix (permission family seeded)

`scripts/seed_identity_roles.py`: `admission.view/create/cancel/enroll` added
to **School Admin** (full business module access) and to **super_admin**
(informational — BR-AUTHZ-07 data-driven bypass). 0 pre-existing `.admission.*`
codes (Discovery §4) → 4 seeded codes.

### 7.3 API tests (18)

401 gates ×5 endpoints, 403 gates for each of the 4 permissions (view/create/
cancel/enroll), CRUD roundtrip (no version in response), list, missing
program/level 404, level-not-in-program 422, blank first_name 422 (pydantic
gate), cancel → CANCELLED, foreign-tenant cancel → 404 (attendance precedent
for mutating commands), foreign-tenant GET → **403** (ID-008A), note + enroll
flow (ENROLLED + student captured), missing enrollment 404, foreign-tenant
enrollment 404, cancel-then-enroll → 400.

---

## 8. Quality Gates (G1–G8)

| Gate | Result |
|---|---|
| G1 pytest | **2,279 passed / 0 failed** (94 warnings, pre-existing) |
| G2 ruff | **0 new violations** (`ruff check .` = exactly the frozen 11-site baseline: E741×7, E402×2, F811×1, E711×1); all new/modified files clean |
| G3 mypy | **Success: no issues found in 641 source files** |
| G4 compileall | OK (app) |
| G5 configure_mappers | OK (no mapper errors) |
| G6 OpenAPI | **66 paths** (61 baseline + 5 new path groups / 6 methods); admission paths verified present |
| G7 Alembic | single head `a4e8c2f9b1d6`; sqlite roundtrip OK; **live-PG roundtrip OK on throwaway DB**; real dev DB untouched (`7b1e5d9c2a83`) |
| G8 Live-PG smoke | insert+read via repository (FK-enforced), notes write, delete guard → ConflictError — all on throwaway DB |

---

## 9. Regression Summary

- **2,279 passed / 0 failed** full suite (was 2,361 at BCMP-005AR).
- The full migration chain still passes on sqlite (`test_identity_migration`
  upgrade→idempotent-upgrade→downgrade target).
- Real dev PG unchanged (`alembic current == 7b1e5d9c2a83`); the greenfield
  migration is applied only by an operator deploy (documented, throwaway
  roundtrips only).
- No legacy model/table touched; no ACL added (ADR-033 §12 — greenfield,
  nothing to bridge).
- `app/application/__init__.py` now carries zero admission tokens.

## 10. Evidence Trailer (re-executable)

- `git status`: island dirs deleted; new files under `app/domains/admission/`
  (19), `app/application/admission/` (5), `app/infrastructure/persistence/admission/`
  (7), `app/api/v1/admission.py`, `app/schemas/admission.py`, migration
  `a4e8c2f9b1d6`, tests (4 new files), `tests/domains/shared/test_read_repository.py`
  re-add, `scripts/seed_identity_roles.py` +4 codes, `app/main.py` +1 router.
- Commands re-run: `pytest -q` (2,279/0), `ruff check .` (11 baseline sites),
  `mypy app/` (641 files), `compileall app`, `alembic heads/history/current`,
  OpenAPI path enumeration, sqlite + PG roundtrips (throwaway DBs, dropped
  after the smoke).
- Island retirement numbers cross-checked against
  `verification/BCMP-006_DISCOVERY_REPORT.md` (37 files / 153 tests / 3 tables
  / 9 states / 12 commands / 10 events).
- **Next: BCMP-006R independent certification review.**
