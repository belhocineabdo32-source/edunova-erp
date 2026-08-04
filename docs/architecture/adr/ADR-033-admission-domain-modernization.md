# ADR-033 — Admission Domain Modernization Strategy

| | |
|---|---|
| **Status** | **APPROVED** |
| **Program** | EduNova ERP — Business Context Modernization |
| **Architecture baseline** | LOCKED |
| **Prerequisites** | ADR-021 · ADR-025 · ADR-026 · ADR-027 · ADR-028 · ADR-029 · ADR-030 · ADR-031 · ADR-032 · BCMP Execution Standard · BCMP-006 Discovery (STOP GATE HIT) |
| **Source of truth** | `verification/BCMP-006_DISCOVERY_REPORT.md` (findings R-1…R-7, matrices 1–7, D1–D3, audits, §16 unblocker set). Every decision below references Discovery evidence; nothing is invented. |
| **Scope** | Governance only. No implementation, no schema migration, no code, no commits. |
| **Date** | 2026-08-03 |

---

## 1. Context

BCMP-006 Discovery (Phase 0, READ-ONLY) verified the Admission business context against live PostgreSQL (`localhost:5433/edunova`), OpenAPI, alembic, pytest, and git history. **Admission is greenfield — but not in a buildable state** (Discovery §1): ADR-028 §4/§5 classified Admission as **B greenfield** (no runtime, no API, no legacy tables, no legacy service, no ORM model — Discovery E-7/E-8/E-9), and the entire reference model is a **fictional DDD island** born in a single pre-program commit (`c5cf391`, id-008a era) that has never been wired to anything: 37 py files (~1,933 LOC) — `app/domains/admission/` (24), `app/application/admission/` (5), `app/infrastructure/persistence/admission/` (3) + 5 `__init__` glue files (Discovery E-1). The island violates the ratified tenant strategy at **every layer**, invents unanchored concepts, and ends in a **dead cross-BC handoff**. The STOP GATE was hit (CRITICAL R-1/R-2 + HIGH R-3/R-4; conditions Tenant incompatibility / Invented concepts / Fictional persistence all met — Discovery §14). Go/no-go for "create tables + API" (ADR-028 B): **NO right now** (Discovery §14). This ADR resolves every Discovery finding and ratifies the production-aligned Admission catalog, unblocking BCMP-006.

**Greenfield truth (Discovery §1/§2):** no admission table exists among the 29 public tables of live PG (E-3); **zero alembic migrations** reference admission (current == head == `7b1e5d9c2a83`); OpenAPI = 61 paths, 0 admission (E-7); `main.py` mounts 17 `include_router` calls (16 live + 1 commented `billing`), none admission (E-8); **0 `.admission.*` permission codes** among the 39 seeded codes (E-10); the island is imported only by its own tests and a dead export block in `app/application/__init__.py` (E-9). There is **no legacy anything to preserve or bridge** — every modernized BC so far re-anchored an existing production runtime; Admission starts from a blank schema.

**Island status (Discovery §3.2/§4/§5/§12):** 3 invented tables (`admission_requests`, `admission_contact_attempts`, `admission_notes`) — no `tenant_id`/`school_id` on any (ADR-028 §9 violation), no FK to any production table, status stored as VARCHAR(20) — no enum type; 12 commands + 3 queries + 9-state pipeline (NEW→WAITING→CONTACT_SCHEDULED→CONTACTED→CONFIRMED→ENROLLED + DEFERRED/DECLINED/CANCELLED); 10 events declared, 8 emitted (PreliminaryRegistrationCreated, AdmissionPipelineEntered, ParentContactScheduled, ParentContacted, RegistrationConfirmed, RegistrationDeferred, RegistrationCancelled, EnrollmentRequested), 2 dead (InquiryReceived, RecommendationGenerated); repository unscoped (`list_all`/`list_by_status` — no tenant filters); **153 island tests** (105 domain / 33 application / 15 infrastructure) pass exclusively on `sqlite:///:memory:` with **0 tenant references** (E-13); version guard is correct (mapper restores `_concurrency` + `_base`). The **whole 9-state pipeline is invented business process with no runtime counterpart** — no evidence the product ever ran an admission workflow (Discovery §4 verification; ADR-032 precedent rejected invented states).

---

## 2. Discovery Findings — Root Cause / Impact / Decision

| # | Finding (severity) | Root cause | Impact | **Decision** |
|---|---|---|---|---|
| **R-1** | Island has **no tenant strategy** at any layer (CRITICAL) | Island modeled before ADR-027; no tenant column on any of the 3 tables; entity/commands/DTOs/repo/tests all tenant-free; global unscoped `list_all`/`list_by_status` (Discovery §7/§8, E-3/E-13) | ADR-027/028 §9 violation; cross-tenant leakage if ever wired; no isolation tests | **RETIRE island; never wire.** Rebuilt catalog is **tenant-by-construction**: `tenant_id` on every table at creation, every command/DTO/event carries tenant semantics, repos `_scoped()`, router permission-gated + ownership-probed (§4/§6) |
| **R-2** | **Unanchored Program/Level references** — free-text snapshots (CRITICAL) | Island stores `desired_program_code/name` + `desired_level_code/name` strings with no identity link to the modernized tenant-scoped `programs`/`levels` (Discovery §3.2/§6); no same-tenant existence probe (contrast BCMP-004/005 validators → 404) | Unverifiable against the tenant's real programs/levels; duplicated identity + vocabulary; invented concepts (ADR-028 §7) | **REJECT snapshots.** Ratify `program_id` → `programs.id` + `level_id` → `levels.id` FK identity, NOT NULL, same-tenant probes → 404 (§5/§9) |
| **R-3** | **Dead cross-BC handoff** — `ENROLLED` + `EnrollmentRequested` has no consumer (HIGH) | Island emits `EnrollmentRequested` into `InMemoryEventPublisher` — zero subscribers in-tree (Discovery D2); the Enrollment BC intake path is unratified; no path into production `enrollments` (Discovery §4/§8) | The "admit" outcome writes nothing; a ratified `ENROLLED` that never materializes an enrollment is a dead state | **Ratify the Enrollment Contract** (§8): terminal transition fires only on confirmed intake; `EnrollmentRequested` becomes a post-commit confirmation event with enrollment_id; no dead `ENROLLED` |
| **R-4** | **Fictional `Person`/`Guardian` entities** (HIGH) | Island models applicant/guardian as entities duplicating real `students.guardian_name/guardian_phone/enrollment_date` columns (Discovery §3.1/§8 R-4); invented data ownership | Two sources of truth for the same person; no "lead → student" path | **REJECT Person/Guardian entities.** Applicant + guardian data become **embedded value objects** shaped to the `students` columns; Admission captures seed data only — Student BC owns the row (§4/§5) |
| **R-5** | **No authorization model** (HIGH) | 0 `.admission.*` permission codes in identity seeds (E-10); ID-008A requires permission-gated endpoints | Endpoints not implementable without a new ratified permission family | **Ratify `admission.*` family** (view/create/cancel/enroll) + idempotent seed grants, ID-008A style (§6) |
| **R-6** | **Lifecycle unratified** (MEDIUM) | 9-state pipeline (contact scheduling/recommendation/deferral/requeue) has no business evidence; ADR-032 precedent rejected invented states; 2 of 10 events dead (Discovery §4) | Ratifying fabrication violates ADR-028 §7/§8 | **Trim to ratified minimal set** — NEW → ENROLLED (terminal) / CANCELLED (terminal); contact pipeline + 9 states rejected; dead events retired (§7) |
| **R-7** | **No runtime/API/live-PG parity** (LOW) | Island never wired; 153 SQLite-only tests; zero tenant/API/live-PG tests (Discovery §11 D3) | Zero evidence any deployed surface would accept the model | **Test regime contract**: API tests + live-PG smoke + tenant matrix mandatory at BCMP-006, as BCMP-002…005 did (§16) |

---

## 3. Decision Matrix

| Finding | Root cause | **Decision** | Affected layers | Migration impact | Certification impact |
|---|---|---|---|---|---|
| R-1 | Pre-ADR-027 modeling; tenant absent everywhere (E-3/E-13) | RETIRE; rebuild tenant-by-construction | all island packages; new domain/application/infrastructure | new tables carry `tenant_id` from day one — **no backfill** (greenfield) | ADR-027/028 §9 compliance from first migration |
| R-2 | Free-text snapshots instead of identity (Discovery §3.2) | REJECT snapshots; `program_id`/`level_id` FK identity + same-tenant probes | domain (value objects), table, validators, DTOs | new NOT NULL FKs to modernized `programs`/`levels` | same-tenant reference probes (404) per BCMP-004/005 precedent |
| R-3 | No intake contract ratified; zero consumers (D2) | Ratify Enrollment Contract §8; terminal = confirmed intake | application (terminal command), events | no legacy `enrollments` writes by Admission — intake via Enrollment BC surface | no dead `ENROLLED`; cross-BC ownership unambiguous |
| R-4 | Person/Guardian invented (Discovery §3.1/§8) | REJECT entities; applicant/guardian = embedded VOs shaped to `students` | domain, table, DTOs | no student-row writes by Admission (capture-only) | single source of truth for person data |
| R-5 | 0 permission codes (E-10) | Ratify `admission.view/create/cancel/enroll` family + seed grants | identity seeds, router, tests | idempotent seed additions only | ID-008A authorization parity with every modernized BC |
| R-6 | 9-state pipeline without evidence (§4) | Trim to NEW → ENROLLED / CANCELLED; reject pipeline | domain (status VO), commands, events | VARCHAR status → new PG enum `admissionstatus` (3 values) | minimal ratified lifecycle; dead events retired |
| R-7 | Never wired (D3) | Test regime contract: API + live-PG + tenant parity mandatory | tests | — | G1–G8 gates incl. live-PG smoke (BCMP-002…005 precedent) |

---

## 4. Canonical Data Ownership

| Concept | Owner BC | Reference only | Copy prohibited | Snapshot prohibited |
|---|---|---|---|---|
| **Admission request** | **Admission** (this ADR) — `admission_requests` (+ `admission_notes`) are owned and written solely by the Admission BC | — | — | — |
| **Student** | **Student BC** (legacy-ratified island per ADR-028 §4) — `students` row ownership | Admission references `student_id` (empty-safe until intake) and **captures** applicant/guardian seed data shaped to `students` columns (Discovery §3.1) | **Copy prohibited**: applicant/guardian data is captured at request time as seed input, never maintained as a second person record | **Snapshot prohibited**: no person/guardian snapshot entity, no copying `students` columns into a parallel aggregate |
| **Guardian** | **Student BC** — `students.guardian_name`/`guardian_phone` (legacy-ratified columns, Discovery §3.1) | Admission carries guardian seed fields; **no Guardian entity** (R-4) | Copy prohibited (seed capture only) | Snapshot prohibited |
| **Program** | **Program BC** (ADR-031/BCMP-004) | `admission_requests.program_id` FK identity (NOT NULL) | no program name/code columns on admission tables | no `desired_program_code/name` snapshot (R-2) |
| **Level** | **Program BC** (ADR-031/BCMP-004 — levels belong to programs) | `admission_requests.level_id` FK identity (NOT NULL) | no level name/code columns | no `desired_level_code/name` snapshot (R-2) |
| **Enrollment** | **Enrollment BC** (ADR-029/BCMP-002 — modernized, tenant-scoped) | Admission ends when the enrollment exists; **never writes enrollments** (§8) | no enrollment fields duplicated on admission tables | no enrollment snapshot state on the request |
| **Identity** | **Identity BC** (ADR-026/027) | `admission.*` permission codes consumed via `require_permission` + `ICurrentUser.tenant_id`; ambient identity for audit/creator fields | no user/role copies | no permission snapshot in admission |

**No ambiguous ownership:** every ratified table has exactly one owning BC; Admission's cross-BC references are identity-only, read-only, same-tenant (Discovery §13 verified zero cross-BC imports in the island — the rebuilt BC keeps that boundary).

---

## 5. Admission Catalog — production-aligned model

### 5.1 Aggregate boundary
One aggregate — **`AdmissionRequest`** — 1:1 with the new `admission_requests` table, plus a supporting **`AdmissionNote`** (leaf, 1:N child, no lifecycle semantics). Applicant and guardian data are **embedded value objects** (not entities — R-4). Identity references to Program/Level/Student are plain strongly-typed ids (ADR-024) — no navigation in the domain layer.

### 5.2 AdmissionRequest aggregate

| Attribute | Type | Source column | Notes |
|---|---|---|---|
| `id` | AdmissionRequestId | `id` | strongly-typed local subclass of shared `Identifier` (ADR-024); uuid PK |
| `tenant_id` | str | `tenant_id` | **ADR-027**: `school_id` ≡ `tenant_id` zero translation; greenfield table carries `tenant_id` **only** (no legacy reader needs a `school_id` alias — single writer from day one) |
| `applicant` | Applicant (VO) | `first_name`, `last_name`, `email`, `phone` | embedded VO shaped to `students` columns (Discovery §3.1); first/last_name required, email/phone optional |
| `guardian` | GuardianData (VO) | `guardian_name`, `guardian_phone` | embedded VO shaped to `students.guardian_name/guardian_phone`; **not** an entity (R-4) |
| `program_id` | ProgramId | `program_id` | **FK identity → `programs.id`** (modernized, tenant-scoped); NOT NULL — R-2 anchor |
| `level_id` | LevelId | `level_id` | **FK identity → `levels.id`**; NOT NULL — R-2 anchor |
| `student_id` | StudentId \| None | `student_id` | FK identity → `students.id`; empty-safe — set when the applicant already exists as a student; never written by Admission beyond capture |
| `status` | AdmissionStatus | `status` | **new PG enum `admissionstatus`** — `NEW` / `ENROLLED` / `CANCELLED` only (§7); VARCHAR on sqlite |
| `version` | ConcurrencyToken | `version` | INTEGER NOT NULL server_default '1' (SK-005) |
| `created_at` / `updated_at` | datetime | same | AuditInfo (SK-006) |

### 5.3 AdmissionNote (supporting leaf)

| Attribute | Type | Source column | Notes |
|---|---|---|---|
| `id` | AdmissionNoteId | `id` | strongly-typed (ADR-024); uuid PK |
| `tenant_id` | str | `tenant_id` | ADR-027 |
| `admission_request_id` | AdmissionRequestId | `admission_request_id` | FK → `admission_requests.id`; NOT NULL |
| `content` | str | `content` | ≤2000 chars (island contract, Discovery §3.2); NOT NULL |
| `created_by` | str \| None | `created_by` | ambient `ICurrentUser` identity (empty-safe — no production actor column exists) |
| `created_at` | datetime | `created_at` | audit |

### 5.4 Ownership / relationships / uniqueness / invariants
- **Ownership:** the tenant owns the aggregate; `tenant_id` on every row. Program/Level/Student references are identity-only (canonical ownership §4).
- **Tenant:** every aggregate, command, query, DTO, and event carries `tenant_id` (ADR-027; R-1).
- **Invariants (application-layer `_AdmissionReferenceValidator`, read-only — BCMP-004/005 validator precedent):**
  1. `program_id` references an existing **same-tenant** program → 404.
  2. `level_id` references an existing **same-tenant** level → 404.
  3. `student_id` (when present) references an existing **same-tenant** student → 404.
  4. Status transitions per the ratified matrix only (§7) → `InvalidAdmissionStateError` → 409.
  5. Tenant isolation on every read/write (repository scoping).
  6. `content` ≤ 2000 (notes).
- **Uniqueness:** no natural unique key on requests (multiple leads for one program are legitimate); no invented unique indexes.

### 5.5 Delete rules
- `AdmissionNote` — leaf (nothing references it) — `remove()` guarded per repository pattern.
- `AdmissionRequest` — **guarded**: referenced by `admission_notes` → raw COUNT probe → `ConflictError` → **409** (BCMP-003/004/005 `_assert_not_referenced` pattern). DB FK `ON DELETE CASCADE` mirrors the island contract but DDD layer never cascades.

---

## 6. Tenancy & Authorization

- **Tenant-by-construction (Discovery §16 item 1):** `tenant_id` STRING(36) NOT NULL on both new tables at creation (greenfield — no backfill, R-1); every command/DTO/event carries `tenant_id` from `ICurrentUser.tenant_id` (ADR-026/027); repositories `_scoped()` — unscoped writes refuse (BCMP-003/004/005 pattern); cross-tenant ownership probe → 403 (ID-008A F-4 pattern).
- **Permission family (Discovery §16 item 5, R-5):** new codes registered idempotently in the identity seeds (ID-008A style): **`admission.view`, `admission.create`, `admission.cancel`, `admission.enroll`**. Every endpoint `require_permission`-gated; no endpoint without a permission code (0 admission codes exist today — E-10).

---

## 7. Lifecycle — ratified minimal set (Discovery §16 item 6)

The 9-state island pipeline (WAITING, CONTACT_SCHEDULED, CONTACTED, CONFIRMED, DEFERRED, DECLINED + contact scheduling/recommendation/requeue) is **invented business process with no runtime counterpart** (Discovery §4 — ADR-032 precedent). Per the discovery's unblocker set, the lifecycle is **trimmed to a ratified minimal set**:

```
NEW ──(RequestEnrollment + confirmed intake)──▶ ENROLLED  (terminal)
  │
  └──(CancelAdmissionRequest)──▶ CANCELLED            (terminal)
```

| State | Rationale |
|---|---|
| `NEW` | request captured — the only creation semantics the island models (Discovery Matrix 2) |
| `ENROLLED` | **terminal** — entered **only** on confirmed intake (enrollment row exists, §8); not a dead state |
| `CANCELLED` | terminal non-intake exit — closes the record before intake (island CANCELLED retained; carries no invented process) |

**Rejected (explicitly — never implemented):** `WAITING`, `CONTACT_SCHEDULED`, `CONTACTED`, `CONFIRMED`, `DEFERRED`, `DECLINED`; any transition out of a terminal state; any transition between NEW and anything other than the two ratified targets; the island commands `Queue`/`ScheduleContact`/`RecordContact`/`Confirm`/`Defer`/`Decline`/`Requeue`/`Reschedule` (pipeline commands — Discovery Matrix 2); the dead events `InquiryReceived`/`RecommendationGenerated` (retired, R-6).

**Ratified commands (v1):**

| Command | Guard / behavior |
|---|---|
| `CreateAdmissionRequest` | `_AdmissionReferenceValidator` §5.4 (program/level/optional student same-tenant probes → 404); creates NEW request; tenant-scoped write; publishes `AdmissionRequestCreated` post-commit |
| `CancelAdmissionRequest` | NEW → CANCELLED only (else 409); version guard; publishes `AdmissionRequestCancelled` post-commit |
| `RequestEnrollment` | NEW → ENROLLED via the Enrollment Contract §8 (confirmed intake; failure → 409/422 mapped, request stays NEW); publishes `EnrollmentRequested` post-commit |
| `AddAdmissionNote` | same-tenant request probe → 404; content ≤2000; no status change; lifecycle-neutral |

**Queries (v1):** `ListAdmissionRequests` (tenant-scoped, created_at desc), `GetAdmissionRequestById` (ownership probe → 404) + `get_by_id`/`exists_by_id` per IReadRepository (ADR-025).

---

## 8. Enrollment Contract (Discovery §16 item 3, R-3)

- **When Admission ends:** at the `ENROLLED` terminal transition — which fires **only** when the intake has confirmed an enrollment row exists (same-tenant probe on `enrollment_id`). There is no dead `ENROLLED` (R-3).
- **When Enrollment begins:** when the Enrollment BC creates the enrollment row — through its **own ratified application surface** (ADR-029 domain extension / BCMP-002 modernized command set, which owns student materialization; the `students` row is legacy-ratified Student BC territory). **Admission never writes `students` or `enrollments`** (canonical ownership §4).
- **Published event:** `EnrollmentRequested` (v1, post-commit, §10) — carries admission_id, tenant_id, program_id, level_id, student_id, enrollment_id, applicant seed data — the confirmed-handoff record, replayable.
- **Consumed events:** none in-tree at BCMP-006 (outbox-ready — same posture as every modernized BC; the Enrollment BC intake consumer is the future Enrollment modernization's responsibility). The intake **execution** in BCMP-006 is a synchronous application-layer composition through the Enrollment BC surface; the event is the notification, not the trigger.
- **No duplicated lifecycle:** enrollment states (ADR-029 official 11-state lifecycle) are owned exclusively by the Enrollment BC. Admission's only enrollment-adjacent transition is the single terminal NEW → ENROLLED.

---

## 9. Program / Level Contract (Discovery §16 item 2, R-2)

- **Identity only:** `program_id` → `programs.id` (NOT NULL FK) and `level_id` → `levels.id` (NOT NULL FK) — both modernized, tenant-scoped (ADR-031/BCMP-004); admission is a **frozen reader** of program/level existence at write time (404 probes).
- **No duplicated identity, no duplicated vocabulary:** no `code`/`name` columns on admission tables; no `desired_program_*`/`desired_level_*` snapshot fields (forbidden — §13).
- **Level belongs to Program** (levels carry `program_id` per Discovery §3.1): the level reference is validated same-tenant; the level↔program pairing is enforced by the FK topology (level_id → levels.id under program_id → programs.id) at implementation with a parity check (BCMP-003 level↔program consistency precedent).

---

## 10. Event Catalog (public, v1)

Three events — one per ratified operation. **Every event carries `tenant_id`** (ADR-027 ambient context; ADR-029 §7.3 analog; BCMP-002/003/004/005 ratified pattern) + `admission_id` + `program_id` + `level_id`; `student_id`/`enrollment_id` are carried where the flow has produced them (empty-safe elsewhere). Event version v1; publisher = handler post-commit; consumers none in-tree today (outbox-ready, BCMP-003 precedent).

| Event | Publisher | Payload | Version |
|---|---|---|---|
| `AdmissionRequestCreated` | `CreateAdmissionRequest` (post-commit) | admission_id, **tenant_id**, **program_id**, **level_id**, applicant seed (first/last/email/phone, guardian_name/guardian_phone), student_id (empty-safe) | v1 |
| `AdmissionRequestCancelled` | `CancelAdmissionRequest` (post-commit) | admission_id, **tenant_id**, cancelled_by (ambient identity, empty-safe) | v1 |
| `EnrollmentRequested` | `RequestEnrollment` (post-commit, confirmed intake) | admission_id, **tenant_id**, **program_id**, **level_id**, student_id, enrollment_id, applicant seed | v1 |

**Rejected events (retired with the pipeline, R-6):** `PreliminaryRegistrationCreated`, `AdmissionPipelineEntered`, `ParentContactScheduled`, `ParentContacted`, `RegistrationConfirmed`, `RegistrationDeferred`, `RegistrationCancelled` (vocabulary replaced by the ratified set), `InquiryReceived`, `RecommendationGenerated` (dead in the island — §13).

---

## 11. Persistence (additive only — ADR-028 §9; greenfield)

Single migration `bcmp006_admission_greenfield` (new head; down_revision `7b1e5d9c2a83`):

| Change | Type | Notes |
|---|---|---|
| CREATE TYPE `admissionstatus` AS ENUM ('NEW','ENROLLED','CANCELLED') | CREATE | new enum type — additive (PG<16 constraint applies to *altering* existing enums only; creation is safe; ADR-030 note respected) |
| CREATE TABLE `admission_requests` | CREATE | columns per §5.2 — id (uuid PK), tenant_id STRING(36) NOT NULL, applicant/guardian seed columns, program_id/level_id STRING(36) NOT NULL, student_id STRING(36) NULL, status admissionstatus NOT NULL server_default 'NEW', version INTEGER NOT NULL server_default '1', created_at/updated_at |
| CREATE TABLE `admission_notes` | CREATE | columns per §5.3 — id (uuid PK), tenant_id NOT NULL, admission_request_id NOT NULL, content VARCHAR(2000) NOT NULL, created_by STRING(100) NULL, created_at |
| `ix_admission_requests_tenant_id` | CREATE INDEX | P3 scoping |
| `ix_admission_notes_tenant_id` / `ix_admission_notes_admission_request_id` | CREATE INDEX | P3 scoping |
| FK `admission_requests.program_id → programs.id` | CREATE CONSTRAINT | R-2 anchor (programs modernized/tenant-scoped) |
| FK `admission_requests.level_id → levels.id` | CREATE CONSTRAINT | R-2 anchor |
| FK `admission_requests.student_id → students.id` | CREATE CONSTRAINT | nullable, empty-safe |
| FK `admission_notes.admission_request_id → admission_requests.id` (ON DELETE CASCADE) | CREATE CONSTRAINT | mirrors island contract; DDD layer guards deletion itself (§5.5) |
| **nothing else** | — | **no `admission_contact_attempts`** (rejected — the contact pipeline is rejected, R-6; a table no command writes is dead persistence); no drops, no renames, no alterations to any existing table |

**Delete guards (repository layer, §5.5):** `AdmissionRequest.remove` asserts zero `admission_notes.admission_request_id` references (raw COUNT — conservative non-tenant-scoped per BCMP-003 O-3 precedent) → `ConflictError` → 409; `AdmissionNote` is a leaf (empty reference inventory). Version guard on `update()`: `WHERE id AND version = _base_version` → rowcount 0 → `ConflictError` → 409; mappers restore `_version` + `_base_version` (BCMP-002/003/004/005 pattern). Downgrade: drop FKs, indexes, tables, type — full reverse.

> **Note on Discovery §16 tail ("create the 3 admission tables"):** the naive create-list assumes the island shape; the ratified catalog above **determines** the table set per the evidence — `admission_contact_attempts` serves only the rejected contact pipeline, so it is not created. The ADR's persistence section is the authority (mission: "Approve ONLY additive persistence. Determine Tables…").

---

## 12. ACL

**Decision: NO ACL required.** Rationale (Discovery §9 D1): the Admission greenfield has **no legacy runtime to bridge and no parallel-read phase** — the ACL condition (same concept in divergent vocabulary, ADR-028 §8) does not exist: there is no legacy vocabulary at all. The island is the design source but contributes no deployed surface; the rebuilt catalog is built production-aligned from day one (zero-translation is trivially satisfied — the tables are new, the mapper round-trips the ratified row shape; mapping lives in `infrastructure/persistence/admission/`, never in `app/domains/`). The only cross-BC touchpoint — the enrollment intake — is executed through the **Enrollment BC's own ratified surface** (§8), not through an ACL/adapter into legacy `enrollments` (the discovery's D1 contingency "ACL into legacy enrollments would be the only viable path" is therefore **not taken** — the intake contract is ratified instead).

- **Scope:** none — no ACL ever introduced.
- **Lifetime:** N/A. If a future BC introduces divergent admission semantics, a new ADR introduces the ACL then.

---

## 13. Vocabulary Freeze

**Approved terms (the only legal vocabulary):** `admission_request`, `admission_note`, `admission_id`, `admission_request_id`, `applicant`, `guardian_name`, `guardian_phone`, `first_name`, `last_name`, `email`, `phone`, `tenant_id`, `program_id`, `level_id`, `student_id`, `enrollment_id`, `status`, `NEW`, `ENROLLED`, `CANCELLED`, `admissionstatus`, `version`, `created_at`, `updated_at`, `created_by`, `AdmissionRequest`, `AdmissionNote`, `AdmissionRequestId`, `AdmissionNoteId`, `AdmissionStatus`, `Applicant`, `GuardianData`, `AdmissionRequestCreated`, `AdmissionRequestCancelled`, `EnrollmentRequested`, `admission.view`, `admission.create`, `admission.cancel`, `admission.enroll`, `ConcurrencyToken`.

**Forbidden terms (fabricated — may never reappear in any layer, docs, or future ADR without a new ADR):**

| Term | Discovery evidence |
|---|---|
| `admission_contact_attempts`, `admission_sessions` | table tied to rejected contact pipeline; no production analogue (Matrix 1/§3.2) |
| `Person`, `Guardian` (as entities/aggregates) | fictional entities duplicating `students` columns (Matrix 1/§8 R-4) |
| `desired_program_code`, `desired_program_name`, `desired_level_code`, `desired_level_name` (snapshot columns) | unanchored free-text refs (R-2; Matrix 1) |
| `WAITING`, `CONTACT_SCHEDULED`, `CONTACTED`, `CONFIRMED`, `DEFERRED`, `DECLINED` (as admission statuses) | invented pipeline (Matrix 2; R-6) |
| `PreliminaryRegistrationCreated`, `AdmissionPipelineEntered`, `ParentContactScheduled`, `ParentContacted`, `RegistrationConfirmed`, `RegistrationDeferred`, `RegistrationCancelled` | island events; vocabulary replaced by ratified set (Matrix 2; R-6) |
| `InquiryReceived`, `RecommendationGenerated` | dead events in the island (Matrix 2) |
| `preferred_schedule_days`, `preferred_time_slot`, `source` | invented capture columns with no production counterpart (Matrix 1/§3.2) |
| `Queue`, `ScheduleContact`, `RecordContact`, `Confirm`, `Defer`, `Decline`, `Requeue`, `Reschedule` (as admission commands) | pipeline commands — rejected (Matrix 2; R-6) |

**Enforcement:** BCMP-006 implementation and every future ADR must use only approved terms. Violation = deviation requiring ADR amendment (A1 precedent).

---

## 14. Island Retirement Matrix

| Layer | Decision | Evidence |
|---|---|---|
| `app/domains/admission/` (24 files: entities admission_request + person + guardian, 10 events, 9-state status, exceptions, VOs, repository ABC) | **RETIRE** | fictional vocab (R-2/R-4/R-6), no tenant (R-1), no migration (Discovery §2.4) |
| `app/application/admission/` (5 files: 12 commands, 3 queries, handlers, DTOs) | **RETIRE** | unwired (Discovery §12.2/12.3); surface = rejected pipeline (R-4/R-6) |
| `app/infrastructure/persistence/admission/` (3 files: table/mapper/repo) | **RETIRE** | targets 3 tables absent from live PG; sqlite-only tests (D3) |
| island exports in `app/application/__init__.py` (admission import block) | **CLEAN** | remove island import lines (BCMP-003/004/005 precedent) |
| `tests/domains/admission/` (105) + `tests/application/admission/` (33) + `tests/infrastructure/admission/` (15) | **RETIRE** | 153 tests assert fiction with 0 tenant refs (E-13; R-1/R-7) |
| `tests/domains/shared/test_read_repository.py` `("admission", AdmissionRepository, AdmissionRequest, str)` contract entry | **REWRITE fixture** | remove island entry at retirement (−1); **re-add** production-anchored `AdmissionRequestRepository`/`AdmissionNoteRepository` entries after rebuild (BCMP-003/004/005 precedent) |
| Legacy admission runtime | **NONE EXISTS** | no legacy service/repo/models/schemas/router/seeds ever existed (Discovery §1/§2) — nothing to keep, nothing to single-writer |
| New `app/domains/admission/` (AdmissionRequest + AdmissionNote aggregates, 3 events, exceptions, repositories, VOs) | **REWRITE (new)** | production-aligned per §5–§10 (package name retained — it is correct) |
| New `app/application/admission/` (4 commands + 2 queries + handlers + DTOs) | **REWRITE (new)** | per §7 |
| New `app/infrastructure/persistence/admission/` (admission_requests_table, admission_notes_table, mappers, repos) | **REWRITE (new)** | per §11 |
| New router `app/api/v1/admission.py` + seed permissions + authorization tests | **REWRITE (new)** | per §6 (ID-008A stack) |
| Merge | **NONE** | zero Shared Kernel changes (ADR-021/025); zero merges into other BCs |

---

## 15. Test Baseline Reconciliation

| Item | Count | Disposition |
|---|---|---|
| Current baseline (as certified by BCMP-005AR, commit `5515a86`) | 2,361 | — |
| Island tests removed (105 domain + 33 app + 15 infra) | −153 | R-1/R-6/R-7 |
| `read_repository` island contract entry | −1 | R-7 (re-added after rebuild) |
| Framework parametrization re-added (new domain sources) | +F | R-7 (derived empirically in implementation) |
| New BCMP-006 tests (domain: AdmissionRequest/AdmissionNote invariants, 3-state lifecycle + version; application: 4 commands + 2 queries, tenant probes, 404/409/422 parity, enrollment-contract walkthrough; infra: scoping/version-guard/delete-guard both dialects; API: 6 new admission endpoints + permission matrix + tenant isolation; live-PG smoke) | +N (N ≥ 56 — surface-derived floor: 4 commands + 2 queries vs BCMP-005's 2+2 = 88, 3-state lifecycle, 2 delete guards; no legacy parity burden) | G5 |
| **New baseline** | **2,361 − 153 − 1 + F + N** | exact arithmetic re-derived empirically in the BCMP-006 implementation report (G5 gate) |

---

## 16. Roadmap

| Sprint | Scope | Exit |
|---|---|---|
| **BCMP-006** | Implementation per this ADR: island retirement (R-1/R-4/R-6/R-7) → greenfield migration `bcmp006_admission_greenfield` (§11: 2 tables, new enum, FKs, indexes) → AdmissionRequest + AdmissionNote domains (§5–§7) → tenant-scoped repos + mappers + delete guards → application (4 commands + 2 queries, `_AdmissionReferenceValidator` → 404, enrollment-contract walkthrough §8) → API (new `admission.py` router: 6 endpoints — GET/POST `/admission-requests`, GET `/admission-requests/{id}`, POST `/{id}/cancel`, POST `/{id}/enroll`, POST `/{id}/notes`; `admission.view/create/cancel/enroll` gates; error map 404/409/422/400; ownership probe 403; OpenAPI **61 → 66**) → seed permission family → parity → certification gates G1–G8 | `BCMP-006_IMPLEMENTATION_REPORT.md`; all gates green |
| **BCMP-006R** | Independent review (READ-ONLY, mandatory B+C — BCMP-PROGRAM-001 R-2); trust nothing — live evidence only | `BCMP-006R_CERTIFICATION_REVIEW.md` |
| **BCMP-006A** | Corrective sprint (if findings; findings-only, STOP-before-implement) | `BCMP-006A_IMPLEMENTATION_REPORT.md` |
| **BCMP-006AR** | Focused review (OGR-001; certification restored only on PASS) | `BCMP-006AR_CERTIFICATION_REVIEW.md` |
| Commit | commit-per-sprint (standard stage 7) | clean tree |

**Exit criteria (BCMP-006 — ADR-028 §14, 13 criteria):** Schema Compatibility (greenfield migration roundtrip + live-PG smoke: tables/enum/FKs/indexes as ratified, single head current==head) · Anti-Corruption Layer (none — direct mapping, §12) · Data Validation (program/level/student same-tenant probes → 404; lifecycle 409; intake confirmation) · Runtime Cut-over (new admission router mounted; legacy: N/A — no legacy surface existed) · Legacy Removal (N/A — zero legacy admission code; zero-consumer audit confirms the island never existed at runtime) · Authorization (`admission.view/create/cancel/enroll` seeded + enforced; `get_current_tenant` unchanged) · Tenant Isolation (cross-tenant 403/404 verified by tests; 0 tenant refs in island tests replaced by full tenant matrix) · Repository Compliance (tenant-scoped, version-guarded, delete-guarded, UoW, commit-free) · API Compatibility (OpenAPI 66 paths; schemas per ratified DTOs) · Regression (2,361 − 153 − 1 + F + N ≥ 56 passing, zero failures) · Quality Gates (ruff/mypy/compileall/configure_mappers/alembic) · Documentation (PROJECT_STATUS/HANDOFF/CHANGELOG/implementation report) · Certification (verification report with evidence + decision).

---

## 17. Quality — compliance verification

| Requirement | Compliance |
|---|---|
| ADR-021 | Bounded exception — rebuilt code lives **only** in new admission packages; zero files under `app/domains/shared/`; other BC domains untouched (G1) |
| ADR-024 | Strongly-typed identifiers `AdmissionRequestId`/`AdmissionNoteId` (local subclasses of shared `Identifier`) |
| ADR-025 | Shared Kernel primitives reused only (aggregate/entity/value object/ConcurrencyToken/Result/IReadRepository/UoW); zero SK API changes |
| ADR-026 | Admission consumes Identity via `ICurrentUser`/`require_permission`/`get_current_tenant` only; no direct identity coupling |
| ADR-027 | `school_id` ≡ `tenant_id` zero translation; `tenant_id` on every table at creation; every command/query/DTO/event carries `tenant_id`; repos tenant-scoped |
| ADR-028 | **B greenfield executed** (§4/§5/§10 admission rows — this ADR is the per-BC ratification the BCMP-006 STOP GATE required); additive-only schema (§11); no fabrication (§7/§8); no ACL (§12 — D1 verdict respected); §9 tenant mandate; §14 exit criteria binding |
| ADR-029 | Event contract precedent (§7.3 analog — tenant_id on events); Enrollment intake via the ratified extension surface (§8); no unratified semantics |
| ADR-030 | Retirement mechanics, additive column pattern, delete-guard pattern, mapper `_version`/`_base_version` restore, error mapping 404/409/422 precedent reused verbatim; PG<16 enum note respected (new type only) |
| ADR-031 | Catalog format, event contract, vocabulary freeze, baseline reconciliation, roadmap shape (006/006R/006A/006AR) reused verbatim |
| ADR-032 | Minimal-lifecycle precedent (reject invented states), reference-identity precedent (FK anchors + 404 probes), retirement/baseline mechanics reused verbatim |
| Execution Standard | Discovery → STOP → ADR stage followed; P1–P11 patterns; G1–G8 gates; artifact naming; commit-per-sprint |

---

## 18. Success Criteria

- [x] Every Discovery finding (R-1…R-7) resolved (Decision Matrix §3)
- [x] Canonical data ownership approved — Admission/Student/Guardian/Program/Level/Enrollment/Identity (§4)
- [x] Production-aligned Admission catalog approved — AdmissionRequest + AdmissionNote; Person/Guardian/snapshots rejected (§5)
- [x] Tenancy approved — tenant-by-construction, repository scoping, `admission.*` authorization family (§6)
- [x] Lifecycle ratified — minimal NEW → ENROLLED / CANCELLED; pipeline states rejected (§7)
- [x] Enrollment Contract ratified — no dead ENROLLED; no duplicated lifecycle (§8)
- [x] Program/Level contract ratified — identity-only, same-tenant probes, no snapshots (§9)
- [x] Event catalog approved — 3 events v1 with tenant_id + admission_id + program_id + level_id (+ student/enrollment where produced) (§10)
- [x] Additive persistence approved — 2 tables + new enum + FKs + indexes, delete guards, full downgrade (§11)
- [x] No ACL required — justified (§12)
- [x] Vocabulary freeze approved (§13)
- [x] Island retirement approved — 37 files + 153 tests + read_repository row (§14)
- [x] Test reconciliation approved (2,361 − 153 − 1 + F + N, N ≥ 56) (§15)
- [x] **BCMP-006 UNBLOCKED**

---

**ADR-033 — APPROVED — Admission Domain Modernization — FROZEN.** The catalog in §5–§11, the vocabulary freeze in §13, and the retirement in §14 are the BCMP-006 contract. Any deviation requires an ADR amendment (A1 precedent).
