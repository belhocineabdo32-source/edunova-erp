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

> **AMENDED — AMENDMENT A1 (2026-08-24, act GOV-01).** Finding **R-6**, the **§7** lifecycle, one **§11** persistence row, and part of the **§13** vocabulary freeze are **superseded**. The authority is the product owner's ruling of 2026-08-22 (`verification/EDUNOVA_PRODUCT_TRUTH_V3.md` §29 **OD-1**), not a re-reading of the BCMP-006 Discovery evidence. **No text below is deleted** — every superseded clause stays in place, annotated, so the record of what was decided and on what rationale stays legible. The amendment is **§19**; its supersession register is **§19.2**. Everything not named there — §1–§6, §8, §9, §10, §12, §14–§18 — remains binding as written.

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

> **R-6 — SUPERSEDED BY AMENDMENT A1 (§19.1, §19.3).** Both the rationale and the verdict of R-6 are withdrawn. The rationale — that the nine-state pipeline was *"invented business process with no runtime counterpart"* — conflated two claims. The **observation** that no runtime counterpart existed was correct and remains correct: no admission workflow was ever deployed (E-7/E-8/E-9 stand). The **inference** that the pipeline was therefore invented is factually wrong: it is the product owner's own stated business process, recorded in the primary transcript at T1 190,349 and 190,351. The verdict that followed from that inference — trimming the lifecycle to `NEW → ENROLLED | CANCELLED` — is replaced by the authorized state set in §19.3. R-1, R-2, R-3, R-4, R-5 and R-7 are **untouched**.

---

## 3. Decision Matrix

| Finding | Root cause | **Decision** | Affected layers | Migration impact | Certification impact |
|---|---|---|---|---|---|
| R-1 | Pre-ADR-027 modeling; tenant absent everywhere (E-3/E-13) | RETIRE; rebuild tenant-by-construction | all island packages; new domain/application/infrastructure | new tables carry `tenant_id` from day one — **no backfill** (greenfield) | ADR-027/028 §9 compliance from first migration |
| R-2 | Free-text snapshots instead of identity (Discovery §3.2) | REJECT snapshots; `program_id`/`level_id` FK identity + same-tenant probes | domain (value objects), table, validators, DTOs | new NOT NULL FKs to modernized `programs`/`levels` | same-tenant reference probes (404) per BCMP-004/005 precedent |
| R-3 | No intake contract ratified; zero consumers (D2) | Ratify Enrollment Contract §8; terminal = confirmed intake | application (terminal command), events | no legacy `enrollments` writes by Admission — intake via Enrollment BC surface | no dead `ENROLLED`; cross-BC ownership unambiguous |
| R-4 | Person/Guardian invented (Discovery §3.1/§8) | REJECT entities; applicant/guardian = embedded VOs shaped to `students` | domain, table, DTOs | no student-row writes by Admission (capture-only) | single source of truth for person data — **NOT amended by act GOV-02 (2026-08-24): guardian identity was ruled Students-BC-owned, so this rejection stands verbatim; Admission gains only a nullable identity-only `guardian_id` FK (§4 note; ADR-037 §18.6)** |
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

**Clarifying note — 2026-08-24 (act GOV-02; authority ADR-037 §18, Amendment A1).** The **Guardian** row above is now *realized* rather than merely recorded: GOV-02 ruled guardian identity **Students-BC-owned**, which is the owner this table already names. The row's four cells stand verbatim — Admission still carries guardian seed fields, still has **no Guardian entity**, and copy and snapshot remain prohibited. **R-4 is not amended, and this ADR is not amended by GOV-02** (its field 6 permits amending exactly one ADR, and the one amended is ADR-037, at R-9).

One consequence lands on this BC and nothing else does: `admission_requests` gains a **nullable, identity-only `guardian_id` FK → `guardians.id`** (ADR-037 §18.6). That is a stored reference of the same kind as `student_id`, `program_id` and `level_id` in the rows above — not ownership, not a copy, not a snapshot — so §4's discipline is satisfied without change. The existing free-text `guardian_name`/`guardian_phone` seed fields are **retained**, since history is never silently rewritten, and **Admission may not write, update or delete a `guardians` row through any route.** The complete authorization is ADR-037 §18.5–§18.6; nothing outside it is released.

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

> **SUPERSEDED BY AMENDMENT A1 (§19.3, §19.4).** The three-state lifecycle below is no longer the ratified model. The authorized state set is the nine codes in §19.3 and the transition matrix in §19.4. The **ratified commands table at the end of this section is extended, not replaced** — `CreateAdmissionRequest`, `CancelAdmissionRequest`, `RequestEnrollment` and `AddAdmissionNote` keep their guards exactly as written here. The section is retained in full because it is the record of what was decided on 2026-08-03 and why.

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

> **PARTIALLY SUPERSEDED BY AMENDMENT A1 (§19.5).** The **"nothing else"** row of the table above and the note directly above it are **withdrawn on one point only**: the refusal of `admission_contact_attempts`. That refusal was a consequence of the R-6 verdict, and R-6 no longer holds. The table it refused is authorized by §19.5, together with the state-history, management-decision and follow-up persistence the restored lifecycle requires. Everything else in §11 stands unchanged and is reaffirmed: **additive only, no drops, no renames, no alterations to any existing table**, `tenant_id` NOT NULL from the first migration of every new table, delete guards, version guard, single alembic head.

---

## 12. ACL

**Decision: NO ACL required.** Rationale (Discovery §9 D1): the Admission greenfield has **no legacy runtime to bridge and no parallel-read phase** — the ACL condition (same concept in divergent vocabulary, ADR-028 §8) does not exist: there is no legacy vocabulary at all. The island is the design source but contributes no deployed surface; the rebuilt catalog is built production-aligned from day one (zero-translation is trivially satisfied — the tables are new, the mapper round-trips the ratified row shape; mapping lives in `infrastructure/persistence/admission/`, never in `app/domains/`). The only cross-BC touchpoint — the enrollment intake — is executed through the **Enrollment BC's own ratified surface** (§8), not through an ACL/adapter into legacy `enrollments` (the discovery's D1 contingency "ACL into legacy enrollments would be the only viable path" is therefore **not taken** — the intake contract is ratified instead).

- **Scope:** none — no ACL ever introduced.
- **Lifetime:** N/A. If a future BC introduces divergent admission semantics, a new ADR introduces the ACL then.

---

## 13. Vocabulary Freeze

> **PARTIALLY SUPERSEDED BY AMENDMENT A1 (§19.6).** The freeze itself is **not** lifted — it remains the enforcement mechanism, and §19.6 is the only authority that has released anything from it. Released: the six pipeline statuses, the contact/decision/requeue commands, the `admission_contact_attempts` table name, and `RecommendationGenerated`. **Still forbidden, unchanged:** `Person`/`Guardian` as entities (R-4 stands — guardian modelling is a separate governance act), the `desired_program_*`/`desired_level_*` snapshot columns (R-2 stands), `preferred_schedule_days`, `preferred_time_slot`, `source`, `admission_sessions`, the `Queue`/`Reschedule` commands, and the eight island event names. §19.6 is the complete list; a term absent from it is still forbidden.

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

---

## 19. AMENDMENT A1 — restore the Admission demand-management model

| | |
|---|---|
| **Amendment** | **A1** |
| **Act** | **GOV-01** (`verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` §Phase 0) |
| **Status** | **APPROVED** |
| **Date** | **2026-08-24** |
| **Authority** | **T0 — the product owner's ruling of 2026-08-22**, recorded as `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` §29 **OD-1**. T0 outranks T1…T5 on product intent |
| **Scope** | **Governance only.** No source, schema, migration, seed, test or UI change is made by this amendment |
| **Amends** | ADR-033 §2 **R-6**, §7, one row of §11, part of §13, and the §5.2 `status` type domain. Extends §6 by exactly one permission code |
| **Leaves untouched** | §1, §3 (except the R-6 row), §4, §5 (except the `status` type domain), §8, §9, §10, §12, §14, §15, §16, §17, §18 |
| **Unblocks** | ACT-17 · ACT-18 · ACT-19 · ACT-20 · ACT-21 · ACT-22 (Phase 6 of the master implementation plan) |

### 19.1 What this amendment rests on — and what it does not

This amendment rests on the **owner's ruling**, not on new evidence and not on a re-reading of the BCMP-006 Discovery report. §29 OD-1 records that the owner was presented with three options — (a) amend this ADR and reinstate the pipeline, (b) uphold it with a corrected rationale and record formally that the owner's stated pipeline is out of V1, (c) reinstate a reduced subset — and **chose (a)**. This act records that choice in the ADR chain. It does not re-open it, and it may not be read as re-opening any decision the owner did not make.

**The R-6 rationale, corrected.** R-6 rejected the nine-state pipeline as *"invented business process with no runtime counterpart"*. That sentence contains two claims and they do not stand or fall together:

- **"no runtime counterpart" — true, then and now.** No admission workflow was ever deployed. Discovery E-3/E-7/E-8/E-9/E-10 (no table, no OpenAPI path, no mounted router, no permission code) were verified against live PostgreSQL and are not disturbed by this amendment.
- **"invented" — false.** The pipeline is the owner's own stated business process. The primary transcript records him describing the free preliminary registration — *"التسجيل الأولي مجاني بالكامل"* (T1 190,349) — and, on a parent who asks to be called next month, *"ما زال في Waiting Pool مع اضافة ملاحضة"* (T1 190,351): the applicant stays in the waiting pool with a note attached. A waiting pool and an attached note are not artifacts an agent introduced; they are the process being described by the person who runs it.

The absence of a runtime counterpart was therefore evidence of an **unbuilt** requirement, not a **fabricated** one. R-6 drew the wrong conclusion from a correct observation, and every clause that followed from it — the §7 trim, the §11 refusal, the §13 freeze on the pipeline terms — is superseded here.

**What survives from R-6.** Its discipline. Nothing may be implemented that no source supports, and the way to honour that after this amendment is not silence but precision: §19.3 through §19.7 release exactly what a source supports, and §19.6 names, term by term, what stays forbidden. A term absent from the released list is still forbidden.

### 19.2 Supersession register

**Nothing is deleted.** Every clause named below stays in place in this document with an annotation pointing here.

| Clause | What it said | Status | Replacement |
|---|---|---|---|
| **§2 R-6 — rationale** | the pipeline is *"invented business process with no runtime counterpart"* | **SUPERSEDED** | §19.1 — the observation stands, the inference is withdrawn |
| **§2 R-6 — verdict** | trim to `NEW` → `ENROLLED` / `CANCELLED`; contact pipeline and 9 states rejected | **SUPERSEDED** | §19.3 — nine authorized states |
| **§3 decision-matrix R-6 row** | "9-state pipeline without evidence → trim" | **SUPERSEDED** | §19.3, §19.4 |
| **§5.2 `status` attribute** | PG enum `admissionstatus` with three values | **AMENDED — type domain only** | §19.3; the column, its NOT NULL, and its `server_default 'NEW'` are unchanged |
| **§7 lifecycle diagram + state table** | three states, two transitions | **SUPERSEDED** | §19.3 (states), §19.4 (transitions) |
| **§7 "Rejected (explicitly)" list** | six statuses and eight commands rejected | **SUPERSEDED in part** | §19.4, §19.6 — `Queue` and `Reschedule` stay rejected |
| **§7 ratified commands table** | four commands with guards | **EXTENDED, not replaced** | §19.4 — the four keep their guards verbatim |
| **§10 event catalog** | three events v1 | **EXTENDED, not replaced** | §19.4 — the three keep their payloads verbatim |
| **§11 "nothing else" row + the note below the table** | `admission_contact_attempts` is not created | **WITHDRAWN on that point only** | §19.5 — additive-only, no drops, no renames: reaffirmed |
| **§13 approved-terms list** | the only legal vocabulary | **EXTENDED** | §19.6 |
| **§13 forbidden-terms table** | eight rows | **THREE ROWS RELEASED, FIVE STILL BINDING** | §19.6 — the complete released list |
| **§6 permission family** | `admission.view/create/cancel/enroll` | **EXTENDED by exactly one code** | §19.7 |
| **§4 canonical data ownership** | Admission never writes `students`/`enrollments` | **UNCHANGED — reaffirmed** | §19.8 |
| **§8 Enrollment Contract** | `ENROLLED` fires only on confirmed intake | **UNCHANGED — reaffirmed** | §19.8 |
| **§9 Program/Level contract** | FK identity, no snapshots | **UNCHANGED** | — |
| **§12 ACL** | none, ever | **UNCHANGED** | — |
| **§14–§18** | retirement, baseline, roadmap, compliance, success criteria | **UNCHANGED** | — |

### 19.3 The authorized state set

**Nine states are authorized for implementation:**

```
NEW · WAITING · CONTACT_SCHEDULED · CONTACTED · DEFERRED · CONFIRMED · DECLINED · CANCELLED · ENROLLED
```

**What kind of authorization this is.** §29 OD-1 is explicit that the owner named workflow **stages**, not a normative enumeration of state codes, and that ADM-000's nine codes are *"the best available reading, not an owner-ratified list"*. This amendment therefore does **not** claim that the owner ratified these nine identifiers. It makes the **engineering decision** the owner's ruling requires, at the authority level an ADR carries (T3), so that no implementation act has to invent one — the failure mode R-6 originally alleged and the specific risk the GOV-01 act names. The codes are the ADM-000 nine, retained verbatim because they are the only reading with a source behind them and because six of the nine are already named in Product Truth §3.2 stage 3.

**Mapping to the owner's stated stages** (§29 OD-1's workflow chain). Every state answers to a stage; no state exists without one:

| Owner's stage (OD-1) | Authorized state | Notes |
|---|---|---|
| Inquiry → Preliminary Registration | `NEW` | the request is captured; registration is **free** (OD-1 item 1) |
| Waiting / Follow-up | `WAITING` | the waiting pool of T1 190,351; a request may stay here indefinitely (BR-107) |
| Contact (scheduled) | `CONTACT_SCHEDULED` | an attempt is planned for a date |
| Contact (attempted) | `CONTACTED` | an attempt has been made and its result recorded (OD-1 item 2) |
| Deferred | `DEFERRED` | non-terminal — the applicant **remains in history** (OD-1 item 4) and may be requeued |
| Confirmation — accepted | `CONFIRMED` | management has accepted; no enrollment exists yet |
| Confirmation — declined | `DECLINED` | terminal; the record **remains in history** (OD-1 item 4) |
| Cancelled | `CANCELLED` | terminal; retained from the current model unchanged |
| Enrollment | `ENROLLED` | terminal; fires **only** on confirmed intake — §8 is untouched (OD-1 items 8 and 9) |

**Three stages in the owner's chain deliberately produce no state.** Placement Test, Placement Result / Recommended Level, and Demand Recommendation / Management Decision are stages that happen **while** a request sits in `WAITING`, `CONTACT_SCHEDULED` or `CONTACTED`. They are separate records referenced by the request, never statuses of it:

- **Placement** adds no admission state and is not authorized at all by this amendment — the *requirement* is owner-decided (§29 OD-2) but the **owning context is still unnamed** (CR-A5, Product Truth §27 Tier 2). No `PLACEMENT_*` status, no `requires_placement_test` flag, no placement gate may be introduced under cover of this amendment.
- **Recommendation** and **management decision** are records with their own persistence (§19.5), not request statuses. A recommendation that became a status would make the advisory output of a read model into a lifecycle position, and the recommend-decide separation is the core of the owner's ruling (OD-1 items 6 and 7).

**Existing rows stay valid.** The live dataset is one request with status `CANCELLED` and zero notes. `NEW`, `ENROLLED` and `CANCELLED` keep their identifiers and their meanings; the amendment adds six labels and adds edges, and rewrites no row.

### 19.4 The authorized transition matrix, commands and events

**Legal transitions.** This matrix is exhaustive. An edge absent from it is rejected, and a transition command must refuse it with `InvalidAdmissionStateError` → **409**, exactly as §5.4 invariant 4 already requires.

| From | Authorized targets |
|---|---|
| `NEW` | `WAITING` · `CONTACT_SCHEDULED` · `CONFIRMED` · `DEFERRED` · `DECLINED` · `CANCELLED` |
| `WAITING` | `CONTACT_SCHEDULED` · `CONTACTED` · `CONFIRMED` · `DEFERRED` · `DECLINED` · `CANCELLED` |
| `CONTACT_SCHEDULED` | `CONTACTED` · `WAITING` · `DEFERRED` · `DECLINED` · `CANCELLED` |
| `CONTACTED` | `WAITING` · `CONTACT_SCHEDULED` · `CONFIRMED` · `DEFERRED` · `DECLINED` · `CANCELLED` |
| `DEFERRED` | `WAITING` · `CONTACT_SCHEDULED` · `DECLINED` · `CANCELLED` |
| `CONFIRMED` | `ENROLLED` · `CANCELLED` |
| `ENROLLED` | — **terminal** |
| `DECLINED` | — **terminal** |
| `CANCELLED` | — **terminal** |

**Terminality, stated once.** `ENROLLED`, `DECLINED` and `CANCELLED` are terminal. `DEFERRED` and `WAITING` are **not** terminal — that is the whole point of OD-1 item 4, and a model in which a deferred applicant cannot come back would contradict the ruling this amendment records. There is **no reopen edge out of a terminal state**: a person who was declined and returns is a new request, which preserves the earlier record instead of overwriting it (OD-1 item 5). No transition may be made out of a terminal state by any command, including an administrative one.

**Commands.** The four commands ratified in §7 keep their guards verbatim. Six transition commands are authorized in addition:

| Command | Transition | Guard |
|---|---|---|
| `QueueForFollowUp` | `NEW`/`CONTACT_SCHEDULED`/`CONTACTED`/`DEFERRED` → `WAITING` | version guard; same-tenant ownership probe |
| `ScheduleContact` | → `CONTACT_SCHEDULED` | a scheduled date is required; creates the attempt record (§19.5) |
| `RecordContact` | → `CONTACTED` | records date, user, result, notes, next follow-up (BR-105/109); **append-only** |
| `Confirm` | `NEW`/`WAITING`/`CONTACTED` → `CONFIRMED` | writes **no** enrollment and creates **no** group |
| `Defer` | → `DEFERRED` | the record stays in history; no auto-expiry, no 90-day rule (still NOT_DECIDED) |
| `Decline` | → `DECLINED` | terminal; the record stays in history |

`CancelAdmissionRequest` is **widened** from `NEW`-only to every non-terminal state, and keeps its version guard and its event. `RequestEnrollment` is **narrowed** from `NEW` → `ENROLLED` to `CONFIRMED` → `ENROLLED`: the owner's chain places confirmation before the enrollment request, and §8 is otherwise untouched — Admission still writes no enrollment row, and `ENROLLED` still fires only when the intake confirms one exists.

**Events.** The three v1 events in §10 keep their names and payloads. New events follow the established `Admission*` naming rather than reviving the island's: `AdmissionRequestStatusChanged` (carrying `from_status`, `to_status`, actor, timestamp), `AdmissionContactScheduled`, `AdmissionContactRecorded`, `AdmissionFollowUpScheduled`, `AdmissionDemandRecommendationGenerated`, `AdmissionManagementDecisionRecorded`. All are v1, all carry `tenant_id` and `admission_id`, all are published post-commit, and none has an in-tree consumer — the outbox-ready posture of §10 is unchanged. The eight island event names stay forbidden (§19.6): the vocabulary was replaced in 2026-08-03 for consistency reasons that this amendment does not disturb.

### 19.5 Authorized persistence

**Every rule in §11 that is not the withdrawn row still binds:** additive only, no drops, no renames, no alterations to any existing table, `tenant_id` STRING(36) **NOT NULL from the first migration** of every new table, tenant indexes, version guard on update, delete guards, full downgrade, and **a single alembic head after every migration**.

| Change | Type | Notes |
|---|---|---|
| extend PG enum `admissionstatus` with `WAITING`, `CONTACT_SCHEDULED`, `CONTACTED`, `DEFERRED`, `CONFIRMED`, `DECLINED` | ALTER TYPE ADD VALUE | see the mechanics note below; sqlite compiles the column to VARCHAR, so it is a no-op there |
| CREATE TABLE `admission_request_status_history` | CREATE | append-only; `id`, `tenant_id` NOT NULL, `admission_request_id` FK NOT NULL, `from_status`, `to_status`, `changed_by` (ambient `ICurrentUser`), `changed_at`, `reason` nullable. **No UPDATE and no DELETE path may exist at any layer** (OD-1 item 5) |
| CREATE TABLE `admission_contact_attempts` | CREATE | the withdrawn refusal. Field set is **BR-105 and BR-109 exactly**: `id`, `tenant_id` NOT NULL, `admission_request_id` FK NOT NULL, `attempted_at`, `attempted_by`, `result`, `notes`, `next_follow_up_date` nullable. Append-only. **No field beyond BR-105/109 may be invented** |
| CREATE TABLE `admission_management_decisions` | CREATE | `id`, `tenant_id` NOT NULL, `decision` (open_group / delay / reject / merge / open_multiple / split), `decided_by`, `decided_at`, `rationale` nullable, and the demand context the decision answers. **Recording a decision executes nothing** |
| `admission_requests.next_follow_up_date` | ADD COLUMN | nullable, additive; the **current open** follow-up date, written only by `ScheduleContact` and `RecordContact` |
| tenant indexes on all three new tables + `ix_admission_requests_next_follow_up_date` | CREATE INDEX | P3 scoping; the follow-up index serves the reception queue |
| **nothing else** | — | no `admission_sessions`; no placement table, column or flag; no guardian table; no recommendation table (§19.8) |

**Where the follow-up date lives — the ACT-19 question, answered here.** The **contact attempt is the source of truth**; `admission_requests.next_follow_up_date` is a stored projection of the latest open attempt. The reason is not convenience: *"call these parents today"* over an append-only history is a per-request aggregate, and pushing that onto the reception cockpit is the same defect that ACT-09 and ACT-10 exist to remove. The column is derived-but-stored, written only by the two commands that own it, and **never** the place a correction is made — a changed follow-up date is a new attempt, because the history is append-only.

**Enum extension mechanics — a real constraint, not a formality.** PostgreSQL 17 is the production target. `ALTER TYPE … ADD VALUE` cannot run inside a transaction block that then uses the new value, so the migration must use an `autocommit_block`, exactly as migration `d3e8b5f1a902` already does for `enrollmentstatus`. PostgreSQL provides **no `DROP VALUE`**: the downgrade cannot remove the six labels and must not try. The correct downgrade leaves them in place as inert members, documents that in the migration docstring, and reverses only the tables, the column and the indexes — the `enrollmentstatus` downgrade set this precedent and it is adopted verbatim. A migration that attempts to recreate the type to shed labels would rewrite an existing column and is **forbidden** (§11, additive only).

**No recommendation table.** Demand aggregation (ACT-20) is a **read model over existing rows**. A recommendation is advisory output with no side effect and no lifecycle, so persisting it would create a record whose only consumer is the screen that computed it. If a later act shows a genuine need to retain recommendations, that needs its own authorization; this amendment does not grant it.

### 19.6 Vocabulary — released, added, still forbidden

**Released from the §13 forbidden list** (these four rows only):

| Released term | Where it is now authorized |
|---|---|
| `admission_contact_attempts` | §19.5 |
| `WAITING`, `CONTACT_SCHEDULED`, `CONTACTED`, `CONFIRMED`, `DEFERRED`, `DECLINED` as admission statuses | §19.3 |
| `ScheduleContact`, `RecordContact`, `Confirm`, `Defer`, `Decline` as admission commands | §19.4 |
| `RecommendationGenerated` | §19.4, as `AdmissionDemandRecommendationGenerated` — the concept is released, the naming follows the ratified `Admission*` convention |

**Added to the §13 approved-terms list:** `admission_request_status_history`, `admission_management_decisions`, `from_status`, `to_status`, `changed_by`, `changed_at`, `attempted_at`, `attempted_by`, `result`, `next_follow_up_date`, `decision`, `decided_by`, `decided_at`, `rationale`, `QueueForFollowUp`, `AdmissionContactAttempt`, `AdmissionRequestStatusHistoryEntry`, `AdmissionManagementDecision`, `AdmissionRequestStatusChanged`, `AdmissionContactScheduled`, `AdmissionContactRecorded`, `AdmissionFollowUpScheduled`, `AdmissionDemandRecommendationGenerated`, `AdmissionManagementDecisionRecorded`, `admission.decide`, and the five recommendation labels `open_group`, `urgent`, `insufficient`, `merge`, `growth_trend`.

**Still forbidden — unchanged, and this list is exhaustive of what stays out:**

| Still-forbidden term | Why it is not released here |
|---|---|
| `Person`, `Guardian` as entities or aggregates | R-4 stands. Guardian modelling is a separate governance act, and Product Truth §27 Tier 2 blocks every guardian table, entity, search and sibling derivation until an owning context is named |
| `desired_program_code`, `desired_program_name`, `desired_level_code`, `desired_level_name` | R-2 stands. Program and Level are FK identity (§9). Restoring the pipeline does not restore the snapshots |
| `preferred_schedule_days`, `preferred_time_slot`, `source` | **Deliberately not released.** Product Truth §3.2 stage 2 lists preferred schedule among the capture fields and marks the capture as PARTIAL, but §29 OD-1's DECIDED list does not include capture fields and no implementation act asks for them. A future act that wants them must ask for them |
| `admission_sessions` | no source, then or now |
| `Queue`, `Reschedule` as commands | redundant with the released set. `QueueForFollowUp` covers the entry to `WAITING`; rescheduling a contact is a **new** scheduled attempt, because attempts are append-only |
| `PreliminaryRegistrationCreated`, `AdmissionPipelineEntered`, `ParentContactScheduled`, `ParentContacted`, `RegistrationConfirmed`, `RegistrationDeferred`, `RegistrationCancelled`, `InquiryReceived` | the **concepts** are released where §19.4 names them; the island **spellings** stay forbidden so one naming convention governs the event catalog |
| any `PLACEMENT_*` status, `requires_placement_test`, placement test/result/recommended-level table or column | placement ownership is unnamed (§29 OD-2 decided the requirement, not the owner). §19.8 |
| any auto-expiry, auto-defer, overdue, escalation, reminder, task or work-item term | the 90-day expiry has no parameters and stays NOT_DECIDED; work queues are the unauthorized Operations Center |

**Enforcement is unchanged.** §13's rule still governs: implementation and every future ADR must use only approved terms, and a violation is a deviation requiring an amendment.

### 19.7 Permission vocabulary — the explicit ruling

Product Truth §19 **R-8** puts any new permission vocabulary OUT_OF_SCOPE *without governance*. This is that governance, for this domain only, and it must not be read as governance for any other.

**Exactly one new permission code is authorized: `admission.decide`.**

| Capability | Gate | Why |
|---|---|---|
| read requests, status history, contact attempts, the follow-up queue, demand aggregation | **`admission.view`** — existing | all reads of one bounded context; no new capability is created by reading more of it |
| create a request, add a note, schedule a contact, record a contact attempt, queue for follow-up | **`admission.create`** — existing | the reception desk recording its own work. Scheduling and recording a call is the receptionist's job in the owner's own account of it |
| confirm, defer, decline; record a management decision | **`admission.decide`** — **NEW** | this is the one boundary the existing family cannot express |
| cancel | **`admission.cancel`** — existing | unchanged; widened only in which states it accepts (§19.4) |
| request enrollment (`CONFIRMED` → `ENROLLED`) | **`admission.enroll`** — existing | unchanged |

**Why one code and not zero.** With no new code, confirming, deferring and declining would have to reuse `admission.create` or `admission.cancel`. That would let anyone who can type a walk-in registration also decline an application, and OD-1 items 6 and 7 make deciding a management act, not a reception act. Collapsing them would encode the opposite of the ruling this amendment records.

**Why one code and not several.** A separate code per transition would multiply vocabulary without a distinction behind it: confirm, defer and decline are the same authority exercised three ways, and the management decision record (ACT-21) is that same authority applied to a group recommendation. One code, five surfaces.

**What this ruling does not do.** It does **not** say which role holds `admission.decide`. Canonical roles are unresolved (GD-5), and mapping codes to roles there is that act's business, not this one's. Until then the code is seeded and granted the way every other code in the system is — idempotently, in the identity seeds, ID-008A style — and the grant set is an implementation detail of ACT-17/ACT-21, not a ratified role model.

**No other code may be created.** ACT-17 through ACT-22 may create **no** permission code beyond `admission.decide`. If one of them finds it needs a second, that is an amendment to this amendment, not an implementation judgment call. This is the point on which Phase 6 would otherwise stall twice, so it is stated without hedging.

### 19.8 What this amendment does not decide

Restoring the pipeline releases the pipeline and nothing adjacent to it. §29's non-expansion rule applies to this amendment as much as to the ruling behind it.

- **The demand threshold** at which a recommendation fires. §8.2 G-2 states the principle with no parameter, and OD-1 leaves it NOT_DECIDED. ACT-20 cannot complete on a hard-coded guess; it needs a threshold specification, and this amendment is not one.
- **The registration expiration policy.** PR-7 names a 90-day auto-defer with no parameters. No auto-defer, no expiry job, no overdue state.
- **Placement testing.** The requirement is owner-decided (OD-2); the **owning context is not** (CR-A5). Nothing placement-shaped may be built in any bounded context, and §19.3 deliberately gives placement no state.
- **The party model.** Guardian → 1..N Students is owner-decided (OD-3); the owning context is not (GD-2). The free-text `guardian_name`/`guardian_phone` capture columns stay exactly as they are.
- **The registration wizard's step-4 payment.** CR-13 / GD-8 survives untouched. OD-1 reaffirms that *preliminary registration* takes no money; it does not classify the shipped wizard, and neither does this amendment. Do not "fix" the wizard in either direction.
- **The Operations Center.** PT-C2 is explicitly withheld (OD-5). No work items, task lists, approval queues or reminders — including partial versions attached to Reception.
- **Anything in Finance.** Billing cadence (GD-1), pricing (GD-3/GD-4), and the Financial Operations family (PT-C1) are untouched.
- **Enrollment ownership.** §4 and §8 are reaffirmed, not amended: Admission **never** writes `students` or `enrollments`, and `ENROLLED` fires only when the intake confirms the enrollment row exists. The only change is the ordering — confirmation precedes the request (§19.4).
- **Any code.** This amendment writes none. It changes no source file, no migration, no seed, no test and no screen.

### 19.9 Consequences for implementation

| Act | What this amendment gives it |
|---|---|
| **ACT-17** — pipeline states and permanent history | the nine states (§19.3), the transition matrix (§19.4), `admission_request_status_history` (§19.5), the enum-extension mechanics (§19.5), `admission.decide` (§19.7) |
| **ACT-18** — contact attempts | `admission_contact_attempts` with the BR-105/109 field set (§19.5), `ScheduleContact`/`RecordContact` (§19.4). A contact attempt is **not** an admission note and may not absorb one |
| **ACT-19** — follow-up dates and the reception queue | the answer to where the date lives (§19.5): authoritative on the attempt, projected onto the request, indexed. No reminder, no overdue, no auto-defer |
| **ACT-20** — demand aggregation | the recommendation vocabulary (§19.6) and a read model with no table (§19.5). **Creates no group, under any condition.** Still blocked on the threshold (§19.8) |
| **ACT-21** — management decision record | `admission_management_decisions` (§19.5) and `admission.decide` (§19.7). Recording a decision executes nothing |
| **ACT-22** — enrollment handoff ordering | `CONFIRMED` → `ENROLLED` (§19.4). §8 needed no amendment — only the ordering changed |

**Still blocked after this amendment:** ACT-20 (needs the demand threshold), everything placement (needs GOV-03), everything guardian (needs GOV-02), the wizard payment question (needs GOV-09), the Operations Center (needs GOV-07).

---

**AMENDMENT A1 — APPROVED 2026-08-24 — act GOV-01.** R-6, §7, the §11 contact-attempts refusal and the released part of §13 are superseded as registered in §19.2; everything else in ADR-033 stands as written and stays FROZEN. Nothing historical was deleted. **Phase 6 of the master implementation plan is unblocked**, subject to the residual blocks named in §19.9.

---

## 20. AMENDMENT A2 — placement ownership

| | |
|---|---|
| **Amendment** | A2 |
| **Act** | GOV-03 (master implementation plan, execution position 18) |
| **Status** | **APPROVED** |
| **Date** | 2026-08-24 |
| **Authority** | **T0** for the *requirement*: the product owner's ruling of 2026-08-22, recorded as Product Truth §29 **OD-2**. **T3 for the *ownership*:** OD-2 states in as many words that "the ownership question is untouched and is explicitly left to architecture." This amendment is that architecture decision. It does **not** claim the owner named a context. |
| **Scope** | Governance only. No code, schema, migration, seed, test, permission seeding or UI change is made by this act. |
| **Amends in ADR-033** | Nothing is withdrawn. §5, §11 and §13 are **extended** — three new tables, one enum, and the placement vocabulary. §19 (Amendment A1) is untouched: the §19.4 transition matrix stays exhaustive and gains no edge and no state. |
| **Amends in other ADRs** | **ADR-034 §13** — the placement prohibition is narrowed to the Assessment BC (§20.8). **ADR-031 §9** — one column, `programs.requires_placement_test`, is released; `PlacementPolicy` stays forbidden (§20.8). **ADR-044** re-affirmed the ADR-031 freeze and is narrowed identically. |
| **Leaves untouched** | ADR-029 (the Enrollment lifecycle, including `WAITING_PLACEMENT` — §20.7), ADR-034's ratified Assessment catalog in §5–§11, ADR-037, and every ADR-033 section not named above. |
| **Unblocks** | **ACT-23, ACT-24, ACT-25** (master plan Phase 7). |

### 20.1 What this amendment rests on, and what it cannot rest on

OD-2 settles the requirement and forbids dropping it: a Program **may require** a placement test; where required, placement must complete **before** admission approval or enrollment progression (BR-005, T1 138,820); placement produces a **result** and a **recommended level**; management **may override** the recommendation; placement **never automatically mutates** enrollment.

OD-2 does not settle ownership, and **authority cannot settle it either**, because CR-A5's competing positions are not at different tiers:

| Position | Claim | Source | Tier |
|---|---|---|---|
| **A** | Placement is an **Admission** capability | T1 138,402 — Admission = inquiry, preliminary registration, **placement test**, waiting list, admission decision. The canonical journey at T1 138,330–138,371 runs Registration → Placement Test → Placement Result → Suggested Level → Admission Decision → Enrollment | **T1** |
| **B** | `PlacementTest` / `PlacementResult` are **Assessment** entities that Admission consumes via `PlacementTestCompleted` | T1 152,367–152,371, and `ADMISSION_DOMAIN_SPEC.md` §17 as recorded at `verification/EDUNOVA_ADMISSION_V2_RECONCILIATION_REPORT.md:197` | **T1** (the Blueprint quote) / **T2** (the spec, which describes it as a *future* integration) |
| **C** | `PlacementPolicy` belongs to **Program** | T1 135,299 / 139,418, with the configuration flag `requires_placement_test = True/False` at T1 127,071 / 127,083 and *"كل Program يحدد إذا كان يحتاج Placement Test"* at T1 130,340 | **T1** |

A and B are both T1 and directly contradict each other. Precedence therefore cannot decide between them, and this amendment does not pretend otherwise. **The tie is broken on structure** — on what each context's ratified catalog can actually hold — and the reasoning is set out in §20.3 so that a future reader can check it against the code rather than take it on trust.

C is not in conflict with either. It concerns a different artifact: the *policy*, not the test. It is adopted as stated.

### 20.2 The ruling

| Capability | Owner | Basis |
|---|---|---|
| **Whether a placement test is required** — the `requires_placement_test` flag | **Program** | Position C, three independent T1 quotes (127,071 / 130,340 / 135,299). Set on `programs`, not on `curricula`, `levels` or `scopes`: T1 names the Program every time, and ADR-044's Curriculum/Scope layers postdate the requirement and are not implicated by it |
| **The placement test record** — that a test was scheduled and taken by a named applicant | **Admission** | Position A (T1 138,402). Position B is structurally unavailable — §20.3 |
| **The placement result** — the raw outcome | **Admission** | Same |
| **The recommended level, and any management override of it** | **Admission** | Same, plus §19.7: overriding is a *decision*, and Admission already holds the decision authority `admission.decide` |
| **The gate on admission approval** (BR-005) | **Admission** | The gate is a guard on Admission's own `Confirm` command — §20.7 |
| **Anything placement-shaped in the Assessment BC** | **nobody** | ADR-034 R-3's rejection of `placement_test` / `placement_result` / `PLACEMENT` **stands in full for the Assessment BC**. This amendment does not revive them there |
| **Anything placement-shaped in Enrollment** | **nobody** | ADR-029's `WAITING_PLACEMENT` stays exactly as ratified and is not repurposed — §20.7 |
| **Placement for an already-enrolled student** (re-evaluation, level change) | **not decided by this act** | OD-2 permits re-evaluation only if a detailed policy is written later. This ruling covers placement **at admission**. A future act authorizing re-evaluation must name its own owner and may **not** assume it inherits Admission's — §20.10 |

**One sentence, for the reader who reads no further:** Program declares *whether*, Admission owns *the test, the result, the recommended level and the gate*, Assessment owns *nothing* placement-related, and nothing here touches Enrollment.

### 20.3 Why not Assessment

Position B is the more elegant reading — a placement test *is* an assessment, and putting it in Admission looks like duplication. It is rejected on four facts about ADR-034's ratified catalog, each checkable in the code as it stands today.

**1. The candidate is not a student, and `assessment_results.student_id` is NOT NULL.** ADR-034 §8 anchors `student_id → students.id` as a NOT NULL FK on results, and `backend/app/infrastructure/persistence/assessment/assessment_tables.py:59` implements it. A placement candidate at admission time has **no `students` row**: OD-1 rules that preliminary registration creates no student account, and ADR-033 §4/§8 forbid Admission from writing `students`. Assessment therefore cannot record a result for the person the test is *for*. Making `student_id` nullable, or adding a second polymorphic subject reference, breaks the invariant ADR-034 R-2 exists to protect.

**2. There is no way to tell a placement test from any other assessment.** `assessments` has no type discriminator, and ADR-034 R-3 rejected one by name — `assessment_type` as a column, and `PLACEMENT` as one of the six invented type labels (ADR-034 §13). Assessment ownership requires reintroducing precisely the machinery that R-3 rejected. ADR-044 reopened the Assessment *configuration* surface, but explicitly **not** the six-type lifecycle, so it does not supply the discriminator either.

**3. Requiring `level_id` at scheduling time inverts the causality.** `assessments.level_id` is NOT NULL (ADR-034 §8; `assessment_tables.py:41`). The purpose of a placement test is to *determine* a level. An owner that demands the answer as an input cannot hold the question.

**4. The rest of the ratified catalog presumes an enrolled student in a group.** `group_id`, `overall_grade`, `pass_fail`, `teacher_comments`, one `assessment_results` row per student per assessment — this is a model of measuring a student's progress against a level they are already in. A placement measurement of an applicant with no student identity, no group and no level shares the English word "assessment" and almost nothing else.

Taken together, Assessment ownership needs three simultaneous reversals of a FROZEN ADR's core invariants — the NOT NULL subject FK, the no-type-discriminator verdict, and the NOT NULL level anchor. That is a redesign of ADR-034, not an amendment to it. Admission needs none: `admission_requests` already carries the applicant, `program_id` NOT NULL, `level_id` NOT NULL as the applicant's *desired* level, and a nullable `student_id` (`admission_requests_table.py:39-46`).

**What position B keeps.** Its instinct — that Admission should *consume* a placement outcome rather than compute one — is adopted in substance at §20.6: the recommended level is **recorded**, never derived, because no source defines a scoring band or a result-to-level mapping. And if a future act does build a general assessment-driven placement capability for enrolled students, `PlacementTestCompleted` remains the natural integration shape; this amendment simply does not authorize it, and §20.10 keeps it open.

### 20.4 Why not a new Placement bounded context

Considered and rejected. No source names a Placement context — not T1, not the Blueprint, not any of the three CR-A5 positions. ADR-028 admits new bounded contexts only through a BCMP discovery act, and inventing one here to hold three tables would be the same "invented business process" failure that R-6 alleged and that §19.1 was careful not to repeat. A separate context also solves nothing structural: the applicant record it would need to point at lives in Admission either way.

### 20.5 The precedence rule

CR-A5's risk is a split ownership with no precedence rule, reproducing the three-way ambiguity in code. The rule:

1. **The Program flag decides whether the gate fires. The Admission record decides whether the gate is satisfied.** Neither reads the other's tables directly — the gate resolves the flag through a Program query at the moment of confirmation (§20.7).
2. **The flag is evaluated at confirmation time, not at intake**, and the value used is recorded on the placement record. A Program that turns the requirement on after an application arrives gates that application; one that turns it off releases it. No back-dating, no retroactive invalidation.
3. **A result already recorded is never deleted, whatever the flag says.** A test taken for a Program that later drops the requirement stays in history — the OD-1 no-silent-deletion invariant is not scoped to the pipeline.
4. **Where the flag and the record disagree, neither overrides the other**, because they answer different questions. A placement record on a Program that does not require one is valid data and gates nothing. A required Program with no record blocks confirmation and is not auto-satisfied.
5. **Assessment and Enrollment are not participants.** Neither is queried, written, or consulted by any placement path.

### 20.6 Authorized persistence

Additive only, `tenant_id` NOT NULL from the first migration, no drops and no renames — §11's discipline applies unchanged. **Four items, and nothing else.**

**1. `programs.requires_placement_test`** — `BOOLEAN NOT NULL DEFAULT false`. Additive; every existing program keeps today's behaviour, which is the ACT-23 risk that matters (defaulting to true would gate every program and halt admissions). Not on `curricula`, `levels` or `scopes`.

**2. `admission_placement_tests`** — one row per test scheduled for one admission request.

| Column | Shape | Note |
|---|---|---|
| `id` | `String(36)` PK | |
| `tenant_id` | NOT NULL | TI-1 |
| `admission_request_id` | NOT NULL | FK anchor to `admission_requests.id`; the applicant identity is reached through the request, **never copied** — R-4's capture-only rule stands, and no applicant name, phone or guardian field may appear on this table |
| `program_id` | NOT NULL | the Program whose flag was evaluated |
| `requires_flag_at_scheduling` | `BOOLEAN NOT NULL` | precedence rule 2 — the flag value actually used, recorded rather than re-derived |
| `status` | new PG enum `placementteststatus` — `SCHEDULED`, `COMPLETED`, `CANCELLED` | three states, linear, no branch; a placement test is not a workflow |
| `scheduled_date` | `DATE` nullable | ADR-034 §5.2's typed-DATE precedent |
| `version` | NOT NULL | ConcurrencyToken, ADR-028 P4 — never exposed at the API boundary |
| `created_at` / `updated_at` | NOT NULL | |
| `created_by` | nullable | ambient `ICurrentUser`, empty-safe — the ADR-033 §5.4 / ADR-034 §5.3 precedent. **No `author` and no `category` column** |

**3. `admission_placement_results`** — at most one row per test.

| Column | Shape | Note |
|---|---|---|
| `id` | `String(36)` PK | |
| `tenant_id` | NOT NULL | |
| `placement_test_id` | NOT NULL, **UNIQUE** | one result per test; the constraint is named `uq_placement_result_per_test` and created by the PG migration, inline for the sqlite test schema (BCMP-006/007 precedent) |
| `raw_outcome` | `String(2000)` nullable | free text. **Not a score, not a grade, not a band** — no source defines any of those, and §20.10 keeps them out |
| `recommended_level_id` | NOT NULL | FK anchor to `levels.id`. **Recorded as a human judgment, never computed** — see below |
| `recorded_by` / `recorded_at` | nullable | |
| `version`, `created_at`, `updated_at` | | |

**4. `admission_placement_level_overrides`** — append-only, one row per management override.

| Column | Shape | Note |
|---|---|---|
| `id`, `tenant_id` | | |
| `placement_result_id` | NOT NULL | |
| `overridden_to_level_id` | NOT NULL | FK anchor to `levels.id` |
| `reason` | `String(2000)` nullable | |
| `decided_by` / `decided_at` | | |
| `created_at` | NOT NULL | **No UPDATE and no DELETE path may exist at any layer** — the §19.5 rule for `admission_request_status_history` applies here verbatim. An override never rewrites `recommended_level_id`; it is recorded *beside* it, which is what OD-2's "management may override" and ACT-24's acceptance criterion both require |

**Indexes:** `(tenant_id, admission_request_id)` on tests, `(tenant_id, placement_test_id)` on results, `(tenant_id, placement_result_id)` on overrides. Nothing else.

**Enum mechanics.** `placementteststatus` is a **new** type, so it is created by `sa.Enum(...).create()` in the upgrade and dropped in the downgrade — this is *not* the `ALTER TYPE … ADD VALUE` case, so no `autocommit_block` is needed and the §19.5 no-`DROP VALUE` caution does not apply. `PgEnum(..., create_type=False)` in the core table, per the house pattern.

**The question ACT-24 was going to have to answer, answered here.** *Is the recommended level computed or entered?* **Entered.** No source defines a scoring band or a result-to-level mapping — Product Truth §6.3 and ACT-24 field 5 both record this as NOT_DECIDED, and ACT-24 field 6 draws exactly the right line: a mapping specification is required before the recommendation can be *produced* rather than merely *recorded*. So `recommended_level_id` is chosen by whoever records the result, `raw_outcome` is free text beside it, and **no derivation logic may be written** — not a band table, not a threshold constant, not a mapping function, not a default. This is what unblocks ACT-24 without inventing the business rule the plan forbids it to invent.

### 20.7 The gate is a guard, not a state

BR-005 — *"Admission cannot be approved until placement has been completed when required"* (T1 138,820) — is implemented as a **precondition on the existing `Confirm` command**, not as a new pipeline state and not as a new edge.

This matters because §19.4's transition matrix is exhaustive. A guard narrows *when* `CONFIRMED` is reachable; it adds nothing to the matrix. **Amendment A1 is therefore untouched by this amendment** — the nine states stay nine, and §19.3's ruling that "three stages in the owner's chain deliberately produce no state" now covers placement for a stated reason rather than by omission: placement is a *precondition* of a transition, and preconditions are guards.

- The guard fires only when the request's Program has `requires_placement_test = true` **at the moment of confirmation** (precedence rule 2).
- It is satisfied by a `COMPLETED` placement test with a result. `SCHEDULED` does not satisfy it; `CANCELLED` does not satisfy it.
- It **never auto-creates** a placement record to satisfy itself (ACT-25 field 14).
- Failure is a `Result` failure with code `INVALID_STATE` → **422**, per the house error map, carrying enough detail for the UI to name the missing placement rather than say "not allowed".
- The guard reads the Program flag **through a Program-side query, never a direct table read** (ACT-25 field 7). Admission's tenant-scoped repositories already probe other contexts' rows this way (403 cross-tenant / 404 missing, ID-008A F4).

**`WAITING_PLACEMENT` stays exactly where ADR-029 put it.** A correction to the record first: Product Truth §6.2 and the master plan's Phase 7 preamble both state that no code path can set or clear it. That is **not accurate**. It is an ADR-029 §6.3 **ratified initial state** — `POST /enrollments` accepts it (`backend/app/api/v1/enrollments.py:108`) and `EnrollmentStatus._valid_transitions` clears it to `ACTIVE`, `WAITING_PAYMENT` or `CANCELLED` (`enrollment_status.py:32`). What it lacks is not reachability but a placement *record* behind it. This amendment **does not authorize wiring it**: the gate lives on Admission's `Confirm`, ADR-029 owns the enrollment lifecycle, and no source specifies who moves an enrollment out of `WAITING_PLACEMENT` or when. ACT-25's field-14 prohibition therefore stands, and GOV-03 declines the permission that field invited it to grant.

### 20.8 Vocabulary released, and what stays frozen

**Released for use — this list is complete. A placement term absent from it is still forbidden.**

| Term | Kind | Home |
|---|---|---|
| `requires_placement_test` | column | `programs` (ADR-031's table) |
| `PlacementTest` | Admission aggregate / entity | Admission BC |
| `PlacementResult` | Admission entity | Admission BC |
| `PlacementLevelOverride` | Admission entity | Admission BC |
| `admission_placement_tests` · `admission_placement_results` · `admission_placement_level_overrides` | tables | Admission BC |
| `placementteststatus` + `SCHEDULED` · `COMPLETED` · `CANCELLED` | PG enum + labels | Admission BC |
| `SchedulePlacementTest` · `RecordPlacementResult` · `OverridePlacementLevel` | commands | Admission BC |
| `PlacementTestScheduled` · `PlacementTestCompleted` · `PlacementLevelOverridden` | domain events | Admission BC |
| `recommended_level_id` · `overridden_to_level_id` · `raw_outcome` · `requires_flag_at_scheduling` | columns | as tabled in §20.6 |

**Still forbidden, and this amendment does not touch any of it:** `PlacementPolicy` (ADR-031 §9) · `assessment_type` and the six-type set including `PLACEMENT` (ADR-034 §13) · `placement_test`, `placement_result`, `retake` **as Assessment-BC names** (ADR-034 §13) · `placement_score`, `placement_band`, `placement_grade`, `PlacementScoring`, and any mapping-table name (§20.6, §20.10) · a `Placement` bounded context (§20.4) · `Requeue` (§19.6 — the authorized spelling remains `QueueForFollowUp`).

**Interaction with the three frozen ADRs, stated precisely.**

**ADR-034 §13 — narrowed, not lifted.** §13 forbids `placement_test`, `placement_result` and `retake`. Read against R-3, that prohibition is about the *Assessment* BC: R-3 rejected folding placement into the assessment lifecycle. It is hereby narrowed to that scope. Inside the Assessment BC nothing changes — no `assessment_type`, no `PLACEMENT` type, no placement table, no placement column, and `assessments`/`assessment_results` keep every invariant §20.3 relies on. The Admission-prefixed names in the table above are outside §13's reach *by construction*, which is why they are prefixed. `retake` stays forbidden everywhere: no source defines retake semantics, and §20.10 leaves them undecided.

**ADR-031 §9 — exactly one column released.** §9 froze the Program vocabulary and named `PlacementPolicy` as forbidden. `requires_placement_test` is released; `PlacementPolicy` remains forbidden, and the distinction is the point of §20.2 — a boolean flag *declares whether*, a policy object would *decide how*, and deciding how is not Program's. No other Program column, table, command or event is released, and §9 is otherwise intact.

**ADR-044 — narrowed identically.** ADR-044 re-affirmed ADR-031 §9 while adding Curriculum and Scope. That re-affirmation is narrowed by exactly the same one column, and the flag stays on `programs`: ADR-044's configuration surface does not acquire a placement dimension, and `curricula`, `levels` and `scopes` gain nothing. ADR-044's reopening of the Assessment *configuration* surface is not relied on here — §20.3 does not need it, and this amendment does not extend it.

**ADR-029 — untouched.** See §20.7.

### 20.9 Permissions — zero new codes

| Action | Code | Source |
|---|---|---|
| Set/clear `requires_placement_test` | `programs.update` | existing |
| Read a test, result or override | `admission.view` | existing |
| Schedule a test; record a result | `admission.create` | existing |
| Override the recommended level | `admission.decide` | A1 §19.7 — already authorized, seeded in ACT-21 |
| Confirm through the gate | `admission.decide` | A1 §19.7 |

**No new permission code is created by this amendment.** A1's single exception stays the only one, and Product Truth §27 Tier 3 GD-5 still owns which role holds `admission.decide`. `programs.update` guarding the flag is deliberate: the flag is Program configuration, so it is governed by Program's authority, not Admission's.

### 20.10 What this amendment does not decide

Each of these needs its own act. **A future act may not assume the answer follows from anything above.**

1. **Retake semantics.** Whether a `CANCELLED` test may be superseded by a new one for the same request; whether more than one `COMPLETED` test may exist. `retake` stays forbidden vocabulary. The §20.6 schema permits multiple test rows per request only because forbidding it would require a constraint no source justifies — permission by silence is not authorization to build a retake flow.
2. **Scoring.** No band, threshold, grade, or result-to-level mapping. §20.6 makes the recommendation recorded, not derived.
3. **Placement for an already-enrolled student.** Named in the §20 header table as undecided and repeated here: it does **not** inherit Admission's ownership. `PlacementTestCompleted` is left open for it.
4. **Who clears `WAITING_PLACEMENT`, and when.** §20.7.
5. **Whether an override may itself be overridden.** The table is append-only, so a second row is physically possible; whether that is a legitimate operation is not ruled on, and no UI or command may present it as one until it is.
6. **Notification of any kind.** No source specifies one, and R-6's lesson is that inventing process is how this ADR got amended in the first place.
7. **Whether the flag may vary by level within a program.** It may not, under §20.2 — but whether a future source will require it is not prejudged, and if one does, that is an ADR-031/ADR-044 act, not an Admission act.

### 20.11 Per-act consequences

| Act | Effect |
|---|---|
| **ACT-23** — Program placement flag | **UNBLOCKED.** One additive nullable-safe column, `programs.requires_placement_test BOOLEAN NOT NULL DEFAULT false`, plus its migration, its exposure on the Program read/write schemas under `programs.update`, and tests. It does **not** gate anything — the gate is ACT-25. Non-goal reinforced: no `PlacementPolicy`, no per-level flag. |
| **ACT-24** — Admission placement test + result | **UNBLOCKED,** including the part that was blocked on the scoring question: §20.6 rules the recommended level **recorded, never derived**, so no mapping specification is needed. Builds the three tables, the aggregate, the three commands, the three events, and the append-only override. No derivation logic of any kind. |
| **ACT-25** — the BR-005 gate | **UNBLOCKED.** A guard on `Confirm` returning `INVALID_STATE` → 422, reading the Program flag through a Program-side query, recording the flag value used at scheduling, never auto-creating a record, and **not** touching `WAITING_PLACEMENT`. Adds no state and no edge to §19.4. |
| **ACT-17…ACT-22** | Unaffected. A1 governs them and is untouched. |
| **ACT-20** | Still blocked — on the demand threshold, not on placement. |

**Residual blocks after this amendment:** ACT-20 (demand threshold, OD-3) · GOV-02 (party model) · GOV-07 (scoping, waits on GOV-06) · GOV-09 · and OD-4 through OD-7, which are owner decisions no architectural act may substitute for.

**Nothing in this amendment authorizes Admission to write enrollment persistence.** E-1 stands in full: a placement record is Admission's, an enrollment is Enrollment's, and the two are joined by the existing nullable `admission_requests.enrollment_id` and by nothing else.

---

**AMENDMENT A2 — APPROVED 2026-08-24 — act GOV-03**








