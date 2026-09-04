# ADR-034 — Assessment Domain Modernization Strategy

| | |
|---|---|
| **Status** | **APPROVED** |
| **Program** | EduNova ERP — Business Context Modernization |
| **Architecture baseline** | LOCKED |
| **Prerequisites** | ADR-021 · ADR-025 · ADR-026 · ADR-027 · ADR-028 · ADR-029 · ADR-030 · ADR-031 · ADR-032 · ADR-033 · BCMP Execution Standard · BCMP-007 Discovery (STOP GATE HIT) |
| **Source of truth** | `verification/BCMP-007_DISCOVERY_REPORT.md` (findings R-1…R-7, matrices 1–7, D1–D3, audits, §16 unblocker set). Every decision below references Discovery evidence; nothing is invented. |
| **Scope** | Governance only. No implementation, no schema migration, no code, no commits. |
| **Date** | 2026-08-03 |

---

## 1. Context

BCMP-007 Discovery (Phase 0, READ-ONLY) verified the Assessment business context against live PostgreSQL (`localhost:5433/edunova`), OpenAPI, alembic, pytest, and git history. **Assessment is greenfield — but not in a buildable state** (Discovery §1): ADR-028 §4/§5 classified Assessment as **B greenfield** (no runtime, no API, no legacy tables, no legacy service, no ORM model — Discovery E-7/E-8/E-9), and the entire reference model is a **fictional DDD island** born in a single pre-program commit (`c5cf391`, id-008a era) that has never been wired to anything: **82 py files (~2,734 LOC)** — `app/domains/assessment/` (73), `app/application/assessment/` (5), `app/infrastructure/persistence/assessment/` (4) (Discovery E-1). The island violates the ratified tenant strategy at **every layer**, invents unanchored references and fabricated assessment machinery, and ships **28 of 34 events dead**. The STOP GATE was hit (CRITICAL R-1/R-2 + HIGH R-3/R-4/R-5; conditions Tenant incompatibility / Invented concepts / Fictional persistence all met — Discovery §14). Go/no-go for "create tables + API" (ADR-028 B): **NO right now** (Discovery §14). This ADR resolves every Discovery finding and ratifies the production-aligned Assessment catalog, unblocking BCMP-007.

**Greenfield truth (Discovery §1/§2):** no assessment table exists among the 29 public tables of live PG (E-3); **zero alembic migrations** reference assessment (head == `a4e8c2f9b1d6`, real dev DB `7b1e5d9c2a83`); OpenAPI = 66 paths, 0 assessment (E-7); `main.py` mounts 18 `include_router` lines (17 live + 1 commented `billing`), none assessment (E-8); **0 `.assessment.*` permission codes** among the 43 seeded codes (E-10); the island is imported only by its own tests and a dead export block in `app/application/__init__.py` (32-symbol import block — E-9). There is **no legacy anything to preserve or bridge** — every modernized BC so far re-anchored an existing production runtime; Assessment starts from a blank schema.

**Island status (Discovery §3.2/§4/§5/§12):** 4 invented tables (`assessments`, `assessment_results`, `skill_results`, `assessment_notes`) — no `tenant_id`/`school_id` on any (ADR-028 §9 violation), internal FKs only (no FK to production), status stored as VARCHAR(20) — no enum type; 8 commands + 6 queries + 4-state lifecycle (SCHEDULED → IN_PROGRESS → COMPLETED → PUBLISHED); 34 events declared, only 6 referenced anywhere (AssessmentScheduled/Started/Completed/Published, StudentPassed/Failed), **28 dead** (E-14); repository unscoped (`list_all`/`list_by_status`/`list_by_type`/`list_by_group`/`list_by_student` — no tenant filters); **130 island tests** (86 domain / 27 application / 17 infrastructure) pass exclusively on `sqlite:///:memory:` with **0 tenant references** (E-13); version guard is correct (mapper restores `_concurrency` + `_base`); all 73 island domain files pass the framework-independence parametrization (398 files total). The **entire assessment machine — placement/unit/progress/final/certificate types, retake/placement/certificate/graduation/promotion/recommendation event families — is invented business process with no runtime counterpart** (Discovery §4 verification; ADR-031 precedent already rejected the fabricated `AssessmentPlan` concept).

---

## 2. Discovery Findings — Root Cause / Impact / Decision

| # | Finding (severity) | Root cause | Impact | **Decision** |
|---|---|---|---|---|
| **R-1** | Island has **no tenant strategy** at any layer (CRITICAL) | Island modeled before ADR-027; no tenant column on any of the 4 tables; entity/commands/DTOs/repo/tests all tenant-free; global unscoped `list_all`/`list_by_status`/`list_by_type`/`list_by_group`/`list_by_student` (Discovery §7/§8, E-3/E-13) | ADR-027/028 §9 violation; cross-tenant leakage if ever wired; no isolation tests | **RETIRE island; never wire.** Rebuilt catalog is **tenant-by-construction**: `tenant_id` on every table at creation, every command/DTO/event carries tenant semantics, repos `_scoped()`, router permission-gated + ownership-probed (§4/§6) |
| **R-2** | **Unanchored Program/Level/Group/Student references** — plain-string ids (CRITICAL) | Island stores `program_id`/`level_id`/`group_id`/`student_id` as String(36) columns with **no FK to production and no same-tenant existence probe** (Discovery §3.2/§6); ADR-031 R-7 already flagged the island's `program_id` as an adjacent-island hazard | Unverifiable against the tenant's real programs/levels/groups/students; duplicated identity; invented references (ADR-028 §7) | **REJECT plain strings.** Ratify `program_id` → `programs.id`, `level_id` → `levels.id`, `group_id` → `groups.id`, `student_id` → `students.id` FK identity, same-tenant probes → 404 (§5/§8) |
| **R-3** | **Fabricated assessment machinery** (HIGH) | 6 invented types (PLACEMENT/UNIT_TEST/PROGRESS_TEST/MID_PROGRAM_REVIEW/FINAL_ASSESSMENT/CERTIFICATE_EVALUATION), retake/placement/certificate/graduation policies + recommendation machinery, grade/score/pass_fail/skill VO vocabulary — **no production counterpart** (Discovery §3.2/§4); ADR-031 rejected `AssessmentPlan` vocab | Ratifying fabrication violates ADR-028 §7/§8; unverifiable semantics | **REJECT all 6 types + policies + skill machinery.** Ratified catalog = Assessment + AssessmentResult + AssessmentNote only (§5); vocabulary freeze §13 |
| **R-4** | **No authorization model** (HIGH) | 0 `.assessment.*` permission codes in identity seeds (E-10); ID-008A requires permission-gated endpoints | Endpoints not implementable without a new ratified permission family | **Ratify `assessment.*` family** — view/create/update/grade/result; `assessment.delete` **NOT justified** (no delete command exists in the island surface — Discovery Matrix 2 lists 8 commands, none delete; PUBLISHED is terminal) + idempotent seed grants, ID-008A style (§6) |
| **R-5** | **Lifecycle unratified + 28/34 events dead** (HIGH) | 4-state machine unratified; 82% of the event surface never emitted (E-14); no business evidence for the type-specific event families | Shipping dead events violates ADR-028 §8; unratified lifecycle blocks certification | **Ratify the island's 4-state machine as the minimal lifecycle** (§7 — every edge maps to a ratified command; no invented sub-workflow); **retire all 28 dead events**; ratify only the 6 referenced events (§10) |
| **R-6** | **Fictional persistence** (MEDIUM) | 4 tables never migrated; status VARCHAR(20) — no enum (Discovery §3.2/§4) | Wiring against non-existent tables fails live verification | **Approve additive-only persistence**: 3 tables (`assessments`/`assessment_results`/`assessment_notes`), new enum `assessmentstatus`, FKs + indexes; **`skill_results` NOT created** (serves only the rejected skill machinery, R-3); full downgrade (§11) |
| **R-7** | **No runtime/API/live-PG parity** (LOW) | Island never wired; 130 SQLite-only tests; zero tenant/API/live-PG tests (Discovery §11 D3) | Zero evidence any deployed surface would accept the model | **Test regime contract**: API tests + live-PG smoke + tenant matrix mandatory at BCMP-007, as BCMP-002…006 did (§16) |

---

## 3. Decision Matrix

| Finding | Root cause | **Decision** | Affected layers | Migration impact | Certification impact |
|---|---|---|---|---|---|
| R-1 | Pre-ADR-027 modeling; tenant absent everywhere (E-3/E-13) | RETIRE; rebuild tenant-by-construction | all island packages; new domain/application/infrastructure | new tables carry `tenant_id` from day one — **no backfill** (greenfield) | ADR-027/028 §9 compliance from first migration |
| R-2 | Plain-string references instead of identity (Discovery §3.2) | REJECT strings; `program_id`/`level_id`/`group_id`/`student_id` FK identity + same-tenant probes | domain (value objects), table, validators, DTOs | new NOT NULL FKs to modernized `programs`/`levels`/`groups` + `students` | same-tenant reference probes (404) per BCMP-004/005 precedent |
| R-3 | Type/policy/skill machinery invented (Discovery §3.2/§4) | REJECT 6 types + 5 policies + skill VOs; ratify Assessment/AssessmentResult/AssessmentNote only | domain, table, DTOs, events | no `assessment_type`, no `unit_number`, no `skill_results` table | vocabulary freeze enforced (ADR-031 precedent) |
| R-4 | 0 permission codes (E-10) | Ratify `assessment.view/create/update/grade/result` family + seed grants; `delete` not justified | identity seeds, router, tests | idempotent seed additions only | ID-008A authorization parity with every modernized BC |
| R-5 | Unratified lifecycle + 28 dead events (E-14) | Ratify 4-state machine; retire 28 dead events | domain (status VO), commands, events | VARCHAR status → new PG enum `assessmentstatus` (4 values) | ratified lifecycle; zero dead events ship |
| R-6 | Fictional persistence (Discovery §3.2) | Approve additive persistence: 3 tables + enum + FKs + indexes; full downgrade | infrastructure, migration | new greenfield migration only — no existing table touched | alembic single head; live-PG roundtrip at implementation |
| R-7 | Never wired (D3) | Test regime contract: API + live-PG + tenant parity mandatory | tests | — | G1–G8 gates incl. live-PG smoke (BCMP-002…006 precedent) |

---

## 4. Canonical Data Ownership

| Concept | Owner BC | Reference only | Copy prohibited | Snapshot prohibited |
|---|---|---|---|---|
| **Assessment** | **Assessment** (this ADR) — `assessments` (+ `assessment_results`, `assessment_notes`) are owned and written solely by the Assessment BC | — | — | — |
| **Student** | **Student BC** (legacy-ratified per ADR-028 §4) — `students` row ownership | `assessment_results.student_id` FK identity (NOT NULL); no navigation, no student data on assessment tables | **Copy prohibited**: no student-name/student-code columns on any assessment table | **Snapshot prohibited**: no student snapshot rows, no `student_ids` text column |
| **Group** | **Group BC** (ADR-030/BCMP-003) | `assessments.group_id` FK identity (nullable — assessments may be program/level-wide) | no group name/code columns | no group snapshot |
| **Program** | **Program BC** (ADR-031/BCMP-004) | `assessments.program_id` FK identity (NOT NULL) | no program name/code columns | no program snapshot |
| **Level** | **Program BC** (ADR-031/BCMP-004 — levels belong to programs) | `assessments.level_id` FK identity (NOT NULL) | no level name/code columns | no level snapshot |
| **Enrollment** | **Enrollment BC** (ADR-029/BCMP-002) | **no reference ratified** — the island has no enrollment reference (Discovery §13); Assessment never reads or writes enrollments | — | — |
| **Attendance** | **Attendance BC** (ADR-032/BCMP-005) | **no reference ratified** — no attendance concept in the island (Discovery §13) | — | — |
| **Teaching** | **Teaching BC** (BCMP-001) | **no reference ratified** — no lesson/teaching reference in the island (Discovery §13); teacher comments live on the result as annotation only | — | — |
| **Identity** | **Identity BC** (ADR-026/027) | `assessment.*` permission codes consumed via `require_permission` + `ICurrentUser.tenant_id`; ambient identity for `recorded_by`/`created_by`/audit | no user/role copies | no permission snapshot in assessment |

**No ambiguous ownership:** every ratified table has exactly one owning BC; Assessment's cross-BC references are identity-only, read-only, same-tenant (Discovery §13 verified zero cross-BC imports in the island — the rebuilt BC keeps that boundary).

---

## 5. Assessment Catalog — production-aligned model

### 5.1 Aggregate boundary
One aggregate — **`Assessment`** — 1:1 with the new `assessments` table, with **`AssessmentResult`** (1:N child, one row per student, carries the outcome) and **`AssessmentNote`** (leaf, 1:N child, no lifecycle semantics). Identity references to Program/Level/Group/Student are plain strongly-typed ids (ADR-024) — no navigation in the domain layer.

### 5.2 Assessment aggregate

| Attribute | Type | Source column | Notes |
|---|---|---|---|
| `id` | AssessmentId | `id` | strongly-typed local subclass of shared `Identifier` (ADR-024); uuid PK |
| `tenant_id` | str | `tenant_id` | **ADR-027**: `school_id` ≡ `tenant_id` zero translation; greenfield table carries `tenant_id` **only** (single writer from day one) |
| `program_id` | ProgramId | `program_id` | **FK identity → `programs.id`** (modernized, tenant-scoped); NOT NULL — R-2 anchor |
| `level_id` | LevelId | `level_id` | **FK identity → `levels.id`**; NOT NULL — R-2 anchor |
| `group_id` | GroupId \| None | `group_id` | **FK identity → `groups.id`**; nullable — assessments may be program/level-wide (island contract, Discovery §3.2) |
| `status` | AssessmentStatus | `status` | **new PG enum `assessmentstatus`** — `SCHEDULED`/`IN_PROGRESS`/`COMPLETED`/`PUBLISHED` only (§7); VARCHAR on sqlite |
| `scheduled_date` | date \| None | `scheduled_date` | ratified (island field; typed DATE — production-aligned) |
| `version` | ConcurrencyToken | `version` | INTEGER NOT NULL server_default '1' (SK-005) |
| `created_at` / `updated_at` | datetime | same | AuditInfo (SK-006) |

**Rejected (explicitly — R-3):** `assessment_type` (all 6 island types rejected — no production evidence), `unit_number` (Unit concept rejected), `student_ids` roster column (students are persisted as `assessment_results` rows — the island's own model).

### 5.3 AssessmentResult (supporting child)

| Attribute | Type | Source column | Notes |
|---|---|---|---|
| `id` | AssessmentResultId | `id` | strongly-typed (ADR-024); uuid PK |
| `tenant_id` | str | `tenant_id` | ADR-027 |
| `assessment_id` | AssessmentId | `assessment_id` | FK → `assessments.id`; NOT NULL (ON DELETE CASCADE at DB; DDD layer guards) |
| `student_id` | StudentId | `student_id` | **FK identity → `students.id`**; NOT NULL — R-2 anchor |
| `overall_score` | Decimal \| None | `overall_score` | NUMERIC(6,2) nullable (island contract) |
| `overall_grade` | str \| None | `overall_grade` | VARCHAR(2) nullable (island contract) |
| `pass_fail` | str \| None | `pass_fail` | VARCHAR(5) nullable; ratified tokens `PASS`/`FAIL` (island semantics) |
| `teacher_comments` | str \| None | `teacher_comments` | TEXT nullable; annotation only — **no lifecycle semantics** (Discovery §16 item 5 decision: comments stay on the result; recommendation machinery rejected) |
| `recorded_by` | str \| None | `recorded_by` | ambient `ICurrentUser` identity |
| `recorded_at` | datetime \| None | `recorded_at` | audit |

**Uniqueness:** `UNIQUE (assessment_id, student_id)` — one result per student per assessment (island entity invariant `_find_result`, Discovery §4).

**Rejected (explicitly — R-3):** `teacher_recommendation` (recommendation machinery rejected — no production source of truth), `skill_scores`/`skill_results` (no production skill table exists — Discovery §3.2).

### 5.4 AssessmentNote (supporting leaf)

| Attribute | Type | Source column | Notes |
|---|---|---|---|
| `id` | AssessmentNoteId | `id` | strongly-typed (ADR-024); uuid PK |
| `tenant_id` | str | `tenant_id` | ADR-027 |
| `assessment_id` | AssessmentId | `assessment_id` | FK → `assessments.id`; NOT NULL |
| `content` | str | `content` | ≤2000 chars (ADR-033 AdmissionNote precedent, Discovery §3.2); NOT NULL |
| `created_by` | str \| None | `created_by` | ambient `ICurrentUser` identity (replaces island `author` column per ADR-033 precedent) |
| `created_at` | datetime | `created_at` | audit |

**Rejected (explicitly):** `category` (island column with no production counterpart — Discovery §3.2 shows a note with author/content/category only; category is invented annotation vocabulary).

### 5.5 Ownership / relationships / uniqueness / invariants
- **Ownership:** the tenant owns the aggregate; `tenant_id` on every row. Program/Level/Group/Student references are identity-only (canonical ownership §4).
- **Tenant:** every aggregate, command, query, DTO, and event carries `tenant_id` (ADR-027; R-1).
- **Invariants (application-layer `_AssessmentReferenceValidator`, read-only — BCMP-004/005 validator precedent):**
  1. `program_id` references an existing **same-tenant** program → 404.
  2. `level_id` references an existing **same-tenant** level → 404.
  3. `group_id` (when present) references an existing **same-tenant** group → 404.
  4. `student_id` (on results) references an existing **same-tenant** student → 404.
  5. Status transitions per the ratified matrix only (§7) → `InvalidAssessmentStateError` → 409.
  6. One result per (assessment, student) → unique constraint + entity invariant.
  7. Tenant isolation on every read/write (repository scoping).
- **Uniqueness:** `UNIQUE (assessment_id, student_id)` on results only; no other natural keys (multiple assessments for one program/level are legitimate).

### 5.6 Delete rules
- `AssessmentNote` — leaf (nothing references it) — `remove()` guarded per repository pattern.
- `AssessmentResult` — leaf child (nothing references it) — removed with the aggregate or guarded per pattern.
- `Assessment` — **guarded**: referenced by `assessment_results`/`assessment_notes` → raw COUNT probe → `ConflictError` → **409** (BCMP-003/004/005 `_assert_not_referenced` pattern). DB FK `ON DELETE CASCADE` mirrors the island contract but DDD layer never cascades.

---

## 6. Tenancy & Authorization

- **Tenant-by-construction (Discovery §16 item 1):** `tenant_id` STRING(36) NOT NULL on all three new tables at creation (greenfield — no backfill, R-1); every command/DTO/event carries `tenant_id` from `ICurrentUser.tenant_id` (ADR-026/027); repositories `_scoped()` — unscoped writes refuse (BCMP-003/004/005 pattern); cross-tenant ownership probe → 403 (ID-008A F-4 pattern).
- **Permission family (Discovery §16 item 6, R-4):** new codes registered idempotently in the identity seeds (ID-008A style):
  - **`assessment.view`** — all read queries (GetById/List/ByStatus/ByGroup/ByStudent).
  - **`assessment.create`** — `CreateAssessment`.
  - **`assessment.update`** — `StartAssessment`, `CompleteAssessment`, `RescheduleAssessment`, `ReopenAssessment`, `AddNote` (operational transitions + annotation).
  - **`assessment.grade`** — `RecordResult` (score/grade/pass_fail recording).
  - **`assessment.result`** — `PublishAssessment` (results publication — the outcome-release action, distinct from generic update).
  - **`assessment.delete`** — **NOT ratified.** No delete command exists in the island application surface (Discovery Matrix 2: Create/Start/RecordResult/Complete/Publish/Reschedule/Reopen/AddNote — none delete); the lifecycle has no deletion semantics (PUBLISHED is terminal, §7); a permission gating nothing is fabrication (ADR-028 §7).
- Every endpoint `require_permission`-gated; no endpoint without a permission code (0 assessment codes exist today — E-10).

---

## 7. Lifecycle — ratified minimal set (Discovery §16 item 4)

The discovery's unblocker set permits adopting the island's 4-state machine **if every edge maps to a ratified command and no fabricated sub-workflow rides on it**. That holds: the machine is linear, every transition is exercised by exactly one command (island entity verified), and the fabricated machinery (types, policies, retake/placement/certificate events) is rejected elsewhere — it does **not** attach to the state machine. The machine is therefore ratified **verbatim**:

```
SCHEDULED ──StartAssessment──▶ IN_PROGRESS ──CompleteAssessment──▶ COMPLETED ──PublishAssessment──▶ PUBLISHED (terminal)
    ▲                              │
    └────────RescheduleAssessment──┘        (IN_PROGRESS → SCHEDULED)
    ▲
    └────────ReopenAssessment (COMPLETED → IN_PROGRESS)──────────┘
```

| Edge | Command | Guard (island entity, Discovery §4) |
|---|---|---|
| SCHEDULED → IN_PROGRESS | `StartAssessment` | status == SCHEDULED, else `InvalidAssessmentStateError` |
| IN_PROGRESS → COMPLETED | `CompleteAssessment` | status == IN_PROGRESS |
| IN_PROGRESS → SCHEDULED | `RescheduleAssessment` | transition-map edge (island `reschedule()` → SCHEDULED) |
| COMPLETED → IN_PROGRESS | `ReopenAssessment` | status == COMPLETED |
| COMPLETED → PUBLISHED | `PublishAssessment` | transition-map edge (results become visible — terminal) |
| PUBLISHED → — | — | **terminal — no outgoing transitions** |

**Ratified commands (v1):**

| Command | Guard / behavior |
|---|---|
| `CreateAssessment` | `_AssessmentReferenceValidator` §5.5 (program/level/optional group same-tenant probes → 404); roster of `student_ids` (≥1 — island invariant) creates per-student result rows; creates SCHEDULED assessment; tenant-scoped write; publishes `AssessmentScheduled` post-commit |
| `StartAssessment` | SCHEDULED → IN_PROGRESS (§7); publishes `AssessmentStarted` post-commit |
| `RecordResult` | status ≠ PUBLISHED (`_assert_not_terminal` — island entity); per-student score/grade/pass_fail/teacher_comments; unique (assessment, student); publishes `StudentPassed`/`StudentFailed` post-commit |
| `CompleteAssessment` | IN_PROGRESS → COMPLETED; publishes `AssessmentCompleted` post-commit |
| `PublishAssessment` | COMPLETED → PUBLISHED (terminal — results released); publishes `AssessmentPublished` post-commit |
| `RescheduleAssessment` | IN_PROGRESS → SCHEDULED; updates `scheduled_date`; publishes `AssessmentScheduled` post-commit |
| `ReopenAssessment` | COMPLETED → IN_PROGRESS (re-open for correction before publication); publishes `AssessmentStarted` post-commit |
| `AddNote` | same-tenant assessment probe → 404; content ≤2000; no status change; lifecycle-neutral |

**Rejected (explicitly — never implemented):** the `AssessmentType` dimension (all 6 island types — R-3), `unit_number`, all 5 policies (`AssessmentTriggerPolicy`/`GradeCalculationPolicy`/`PassFailPolicy`/`RecommendationPolicy`/`RetakePolicy` — R-3), skill scoring, the **28 dead events** (E-14 — retired, R-5), and `ListAssessmentsByTypeQuery` (type rejected — 6 island queries ratify to **5**).

**Queries (v1):** `GetAssessmentById` (ownership probe → 404), `ListAssessments` (tenant-scoped), `ListAssessmentsByStatus` (tenant-scoped), `ListAssessmentsByGroup` (tenant-scoped), `ListAssessmentsByStudent` (tenant-scoped) + `get_by_id`/`exists_by_id` per IReadRepository (ADR-025).

---

## 8. Cross-BC Reference Contract (Discovery §16 item 2, R-2)

- **Identity only:** `program_id` → `programs.id` (NOT NULL FK), `level_id` → `levels.id` (NOT NULL FK), `group_id` → `groups.id` (nullable FK), `student_id` → `students.id` (NOT NULL FK on results) — all modernized/tenant-scoped (ADR-030/031/BCMP-002…005); Assessment is a **frozen reader** of their existence at write time (404 probes).
- **No duplicated identity, no duplicated vocabulary:** no name/code/roster columns on assessment tables; no plain-string ids (forbidden — §13).
- **Level belongs to Program** (levels carry `program_id` per Discovery §3.1): the level reference is validated same-tenant; the level↔program pairing is enforced by the FK topology at implementation with a parity check (BCMP-003 level↔program consistency precedent).
- **No Enrollment/Attendance/Teaching references ratified** (Discovery §13 verified zero such references in the island): Assessment does not read or write `enrollments`, `attendance_records`, or `learning_sessions`; teacher comments on results are annotation only, not a Teaching-BC handoff.

---

## 9. (reserved — no cross-BC handoff contract needed; §8 covers all references)

---

## 10. Event Catalog (public, v1)

Six events — the island's **referenced** set (E-14), each mapping to a ratified operation; the 28 dead events are retired (R-5). **Every event carries `tenant_id`** (ADR-027; ADR-029 §7.3 analog) **+ `assessment_id` + `student_id` + `group_id`** (mission mandate; empty-safe where the flow has not produced them) **+ `program_id` + `level_id`** (assessment identity facts, ADR-033 event precedent). Event version v1; publisher = handler post-commit; consumers none in-tree today (outbox-ready, BCMP-003 precedent).

| Event | Publisher | Payload | Version |
|---|---|---|---|
| `AssessmentScheduled` | `CreateAssessment` / `RescheduleAssessment` (post-commit) | assessment_id, **tenant_id**, **program_id**, **level_id**, **group_id** (empty-safe), **student_ids** (roster), scheduled_date | v1 |
| `AssessmentStarted` | `StartAssessment` / `ReopenAssessment` (post-commit) | assessment_id, **tenant_id**, **program_id**, **level_id**, **group_id**, **student_id** (empty-safe), started_by | v1 |
| `AssessmentCompleted` | `CompleteAssessment` (post-commit) | assessment_id, **tenant_id**, **program_id**, **level_id**, **group_id**, **student_id** (empty-safe), completed_by, result_count | v1 |
| `AssessmentPublished` | `PublishAssessment` (post-commit) | assessment_id, **tenant_id**, **program_id**, **level_id**, **group_id**, **student_id** (empty-safe), published_by, pass_count, fail_count, total_students | v1 |
| `StudentPassed` | `RecordResult` (post-commit) | assessment_id, **tenant_id**, **program_id**, **level_id**, **group_id**, **student_id**, grade, score | v1 |
| `StudentFailed` | `RecordResult` (post-commit) | assessment_id, **tenant_id**, **program_id**, **level_id**, **group_id**, **student_id**, grade, score | v1 |

**Rejected events (retired with the type/policy machinery, R-3/R-5):** `AdvancementRecommended`, `AssessmentTriggered`, `CertificateEligible`, `CertificateEvaluationCompleted`, `FinalAssessmentFailed`, `FinalAssessmentPassed`, `GraduationApproved`, `MidProgramReviewCompleted`, `PlacementDetermined`, `PlacementResultReady`, `PlacementTestCompleted`, `ProgressTestCompleted`, `PromotionApproved`, `ResultsPublished`, `ResultsRecorded`, `RetakeApproved`, `RetakeAuthorized`, `RetakeCompleted`, `RetakeDenied`, `StudentAssessmentSummaryUpdated`, `SupplementaryRequired`, `SupportRecommended`, `TestAdministered`, `TestGraded`, `TestPrepared`, `UnitTestCompleted`, `UnitTestFailed`, `UnitTestPassed` (E-14 — all 28 never referenced outside their own definition; §13).

---

## 11. Persistence (additive only — ADR-028 §9; greenfield)

Single migration `bcmp007_assessment_greenfield` (new head; down_revision `a4e8c2f9b1d6`):

| Change | Type | Notes |
|---|---|---|
| CREATE TYPE `assessmentstatus` AS ENUM ('SCHEDULED','IN_PROGRESS','COMPLETED','PUBLISHED') | CREATE | new enum type — additive (PG<16 constraint applies to *altering* existing enums only; creation is safe; ADR-030 note respected) |
| CREATE TABLE `assessments` | CREATE | columns per §5.2 — id (uuid PK), tenant_id STRING(36) NOT NULL, program_id/level_id STRING(36) NOT NULL, group_id STRING(36) NULL, status assessmentstatus NOT NULL server_default 'SCHEDULED', scheduled_date DATE NULL, version INTEGER NOT NULL server_default '1', created_at/updated_at |
| CREATE TABLE `assessment_results` | CREATE | columns per §5.3 — id (uuid PK), tenant_id NOT NULL, assessment_id NOT NULL, student_id NOT NULL, overall_score NUMERIC(6,2) NULL, overall_grade VARCHAR(2) NULL, pass_fail VARCHAR(5) NULL, teacher_comments TEXT NULL, recorded_by STRING(100) NULL, recorded_at TIMESTAMPTZ NULL |
| CREATE TABLE `assessment_notes` | CREATE | columns per §5.4 — id (uuid PK), tenant_id NOT NULL, assessment_id NOT NULL, content VARCHAR(2000) NOT NULL, created_by STRING(100) NULL, created_at |
| `uq_assessment_result_per_student` | CREATE UNIQUE | UNIQUE (assessment_id, student_id) — one result per student per assessment (§5.3) |
| `ix_assessments_tenant_id` / `ix_assessment_results_tenant_id` / `ix_assessment_notes_tenant_id` | CREATE INDEX | P3 scoping |
| `ix_assessment_results_assessment_id` / `ix_assessment_results_student_id` / `ix_assessment_notes_assessment_id` | CREATE INDEX | child lookups |
| FK `assessments.program_id → programs.id` | CREATE CONSTRAINT | R-2 anchor (programs modernized/tenant-scoped) |
| FK `assessments.level_id → levels.id` | CREATE CONSTRAINT | R-2 anchor |
| FK `assessments.group_id → groups.id` | CREATE CONSTRAINT | nullable, empty-safe |
| FK `assessment_results.student_id → students.id` | CREATE CONSTRAINT | R-2 anchor |
| FK `assessment_results.assessment_id → assessments.id` (ON DELETE CASCADE) | CREATE CONSTRAINT | mirrors island contract; DDD layer guards deletion itself (§5.6) |
| FK `assessment_notes.assessment_id → assessments.id` (ON DELETE CASCADE) | CREATE CONSTRAINT | mirrors island contract; DDD layer guards deletion itself (§5.6) |
| **nothing else** | — | **no `skill_results`** (serves only the rejected skill machinery — R-3), **no `assessment_type`/`unit_number` columns**, **no `assessment_definition`/`assessment_recommendation`/`placement_*`/`retake_*` tables** (fabricated concepts — R-3); no drops, no renames, no alterations to any existing table |

**Delete guards (repository layer, §5.6):** `Assessment.remove` asserts zero `assessment_results.assessment_id`/`assessment_notes.assessment_id` references (raw COUNT — conservative per BCMP-003 O-3 precedent) → `ConflictError` → 409; results/notes are leaves. Version guard on `update()`: `WHERE id AND version = _base_version` → rowcount 0 → `ConflictError` → 409; mappers restore `_version` + `_base_version` (BCMP-002/003/004/005 pattern). Downgrade: drop FKs, indexes, tables, type — full reverse.

---

## 12. ACL

**Decision: NO ACL required.** Rationale (Discovery §9 D1): the Assessment greenfield has **no legacy runtime to bridge and no parallel-read phase** — the ACL condition (same concept in divergent vocabulary, ADR-028 §8) does not exist: there is no legacy vocabulary at all. The island is the design source but contributes no deployed surface; the rebuilt catalog is built production-aligned from day one (zero-translation is trivially satisfied — the tables are new, the mapper round-trips the ratified row shape; mapping lives in `infrastructure/persistence/assessment/`, never in `app/domains/`). ADR-033 §12 precedent applies verbatim.

- **Scope:** none — no ACL ever introduced.
- **Lifetime:** N/A. If a future BC introduces divergent assessment semantics, a new ADR introduces the ACL then.

---

## 13. Vocabulary Freeze

**Approved terms (the only legal vocabulary):** `assessment`, `assessment_id`, `assessment_result`, `assessment_result_id`, `assessment_note`, `assessment_note_id`, `student_id`, `program_id`, `level_id`, `group_id`, `tenant_id`, `status`, `SCHEDULED`, `IN_PROGRESS`, `COMPLETED`, `PUBLISHED`, `assessmentstatus`, `scheduled_date`, `overall_score`, `overall_grade`, `pass_fail`, `PASS`, `FAIL`, `teacher_comments`, `recorded_by`, `recorded_at`, `version`, `created_at`, `updated_at`, `created_by`, `Assessment`, `AssessmentResult`, `AssessmentNote`, `AssessmentId`, `AssessmentResultId`, `AssessmentNoteId`, `AssessmentStatus`, `AssessmentScheduled`, `AssessmentStarted`, `AssessmentCompleted`, `AssessmentPublished`, `StudentPassed`, `StudentFailed`, `assessment.view`, `assessment.create`, `assessment.update`, `assessment.grade`, `assessment.result`, `ConcurrencyToken`.

**Forbidden terms (fabricated — may never reappear in any layer, docs, or future ADR without a new ADR):**

| Term | Discovery evidence |
|---|---|
| `PLACEMENT`, `UNIT_TEST`, `PROGRESS_TEST`, `MID_PROGRAM_REVIEW`, `FINAL_ASSESSMENT`, `CERTIFICATE_EVALUATION` (assessment types) | 6 invented types — no production counterpart (Matrix 1/§4, R-3) |
| `assessment_type` (column), `unit_number` | type/Unit concepts rejected (R-3) |
| `skill`, `skill_result`, `skill_results`, `skill_score`, `skill_type`, `custom_rating`, `percent_score`, `pass_fail_level` | invented skill vocabulary — no production skill table exists (Matrix 1/§3.2, R-3) |
| `assessment_definition`, `assessment_recommendation`, `placement_result`, `placement_test`, `retake` | fabricated entities (R-3) — **`placement_result` / `placement_test` NARROWED to the Assessment BC, 2026-08-24 (ADR-033 §20.8, act GOV-03); `assessment_definition`, `assessment_recommendation` and `retake` forbidden everywhere, unchanged** |
| `AssessmentPlan` / `assessment_plans` | already forbidden by ADR-031 §9 (fabricated Program-BC vocab); re-affirmed here |
| `AssessmentTriggerPolicy`, `GradeCalculationPolicy`, `PassFailPolicy`, `RecommendationPolicy`, `RetakePolicy` | fabricated policy machinery (R-3) |
| `teacher_recommendation` | recommendation machinery rejected (R-3/§5.3) |
| `category` (on notes), `author` (on notes) | invented note columns — replaced by `created_by` (ADR-033 precedent, §5.4) |
| the 28 dead events (full list in §10) | never referenced outside their own definition (E-14, R-5) |

**Enforcement:** BCMP-007 implementation and every future ADR must use only approved terms. Violation = deviation requiring ADR amendment (A1 precedent).

**Clarifying note — 2026-08-24 (act GOV-03; authority ADR-033 §20, Amendment A2).**

The `placement_test` / `placement_result` prohibition above is **narrowed to this bounded context**. Read against **R-3**, its subject was always the rejection of folding placement into the *assessment* lifecycle, not a claim of ownership over placement as a concept. ADR-033 §20.2 rules placement **Admission-owned**; ADR-033 §20.6 names its tables with an `admission_placement_*` prefix precisely so that they fall outside this freeze by construction.

**Nothing in the Assessment BC changes.** Specifically, and this list is exhaustive:

- `assessment_type` stays forbidden. The six invented types, `PLACEMENT` among them, stay forbidden. R-3 stands in full.
- No placement table, column, command, event, or status label may be added here, and `assessments` / `assessment_results` keep every invariant — including `assessment_results.student_id` NOT NULL and `assessments.level_id` NOT NULL, which are the structural facts ADR-033 §20.3 relies on to reach this ruling.
- `retake` stays forbidden **everywhere**, in this context and in Admission's: retake semantics are undecided (ADR-033 §20.10).
- ADR-044 reopened the Assessment *configuration* surface. That reopening is **not** relied on by ADR-033 §20 and is not extended by this note.

A future act that wants placement inside the Assessment BC needs a redesign of this ADR, not an amendment to it — the reasoning is set out at ADR-033 §20.3 and should be checked against the code rather than taken on trust.

---

## 14. Island Retirement Matrix

| Layer | Decision | Evidence |
|---|---|---|
| `app/domains/assessment/` (73 files: 10 entities, 34 events, 4 exceptions, 5 policies, 1 repo ABC, 11 VOs, +8 glue) | **RETIRE** | fabricated vocab (R-2/R-3), no tenant (R-1), no migration (Discovery §2.4), 28 dead events (R-5) |
| `app/application/assessment/` (5 files: 8 commands, 6 queries, 14 handlers, DTOs, +glue) | **RETIRE** | unwired (Discovery §12.2/12.3); surface carries rejected type/policy machinery (R-3/R-5) |
| `app/infrastructure/persistence/assessment/` (4 files: table/mapper/repo) | **RETIRE** | targets 4 tables absent from live PG; sqlite-only tests (D3) |
| island exports in `app/application/__init__.py` (32-symbol import block + ~52 `__all__` assessment entries) | **CLEAN** | remove island import lines + `__all__` entries (BCMP-003/004/005/006 precedent) |
| `tests/domains/assessment/` (86) + `tests/application/assessment/` (27) + `tests/infrastructure/assessment/` (17) + `conftest.py` fixture | **RETIRE** | 130 tests assert fiction with 0 tenant refs (E-13; R-1/R-7) |
| framework-independence parametrization rows for the 73 island domain files | **RETIRE** | island files removed → rows vanish at collection (−73) |
| `tests/domains/shared/test_read_repository.py` `("assessment", AssessmentRepository, Assessment, str)` contract entry | **REWRITE fixture** | remove island entry at retirement (−1); **re-add** production-anchored `AssessmentRepository` entries after rebuild (BCMP-003/004/005/006 precedent) |
| Legacy assessment runtime | **NONE EXISTS** | no legacy service/repo/models/schemas/router/seeds ever existed (Discovery §1/§2) — nothing to keep, nothing to single-writer |
| New `app/domains/assessment/` (Assessment + AssessmentResult + AssessmentNote, 6 events, exceptions, repositories, VOs) | **REWRITE (new)** | production-aligned per §5–§10 (package name retained — it is correct) |
| New `app/application/assessment/` (8 commands + 5 queries + handlers + DTOs) | **REWRITE (new)** | per §7 |
| New `app/infrastructure/persistence/assessment/` (assessment_table, assessment_result_table, assessment_note_table, mappers, repos) | **REWRITE (new)** | per §11 |
| New router `app/api/v1/assessment.py` + seed permissions + authorization tests | **REWRITE (new)** | per §6 (ID-008A stack) |
| Merge | **NONE** | zero Shared Kernel changes (ADR-021/025); zero merges into other BCs |

---

## 15. Test Baseline Reconciliation

| Item | Count | Disposition |
|---|---|---|
| Current baseline (as certified by BCMP-006AR, commit `597cde0`) | 2,279 | — |
| Island tests removed (86 domain + 27 app + 17 infra) | −130 | R-1/R-6/R-7 |
| Framework-independence parametrization rows (73 island domain files) | −73 | R-7 (island files retired; rows vanish at collection) |
| `read_repository` island contract entry | −1 | R-7 (re-added after rebuild) |
| Framework parametrization re-added (new domain sources) | +F | R-7 (derived empirically in implementation) |
| New BCMP-007 tests (domain: Assessment/AssessmentResult/AssessmentNote invariants, 4-state lifecycle + version; application: 8 commands + 5 queries, tenant probes, 404/409/422 parity; infra: scoping/version-guard/delete-guard both dialects; API: 10 new assessment endpoints + permission matrix + tenant isolation; live-PG smoke) | +N (N ≥ 77 — surface-derived floor: 8 commands + 5 queries vs BCMP-006's realized 77 for 4+2; 4-state lifecycle; 2 delete guards; no legacy parity burden) | G5 |
| **New baseline** | **2,279 − 130 − 73 − 1 + F + N** | exact arithmetic re-derived empirically in the BCMP-007 implementation report (G5 gate) |

---

## 16. Roadmap

| Sprint | Scope | Exit |
|---|---|---|
| **BCMP-007** | Implementation per this ADR: island retirement (R-1/R-3/R-5/R-6/R-7) → greenfield migration `bcmp007_assessment_greenfield` (§11: 3 tables, new enum, FKs, unique, indexes) → Assessment + AssessmentResult + AssessmentNote domains (§5–§7) → tenant-scoped repos + mappers + delete guards → application (8 commands + 5 queries, `_AssessmentReferenceValidator` → 404, lifecycle parity §7) → API (new `assessment.py` router: 10 endpoints — POST/GET `/assessments`, GET `/assessments/{id}`, POST `/{id}/start`, `/{id}/complete`, `/{id}/publish`, `/{id}/reschedule`, `/{id}/reopen`, `/{id}/results`, `/{id}/notes`; `assessment.view/create/update/grade/result` gates; error map 404/409/422/400; ownership probe 403; OpenAPI **66 → 75** — 10 ratified endpoints over 9 unique paths (GET+POST share `/assessments`; the originally-estimated 76 counts endpoints; realized spec verified at 75 — BCMP-007A INFO closure, implementation evidence in `BCMP-007_IMPLEMENTATION_REPORT.md` §7.1) → seed permission family → parity → certification gates G1–G8 | `BCMP-007_IMPLEMENTATION_REPORT.md`; all gates green |
| **BCMP-007R** | Independent review (READ-ONLY, mandatory B+C — BCMP-PROGRAM-001 R-2); trust nothing — live evidence only | `BCMP-007R_CERTIFICATION_REVIEW.md` |
| **BCMP-007A** | Corrective sprint (if findings; findings-only, STOP-before-implement) | `BCMP-007A_IMPLEMENTATION_REPORT.md` |
| **BCMP-007AR** | Focused review (OGR-001; certification restored only on PASS) | `BCMP-007AR_CERTIFICATION_REVIEW.md` |
| Commit | commit-per-sprint (standard stage 7) | clean tree |

**Exit criteria (BCMP-007 — ADR-028 §14, 13 criteria):** Schema Compatibility (greenfield migration roundtrip + live-PG smoke: tables/enum/FKs/unique/indexes as ratified, single head current==head) · Anti-Corruption Layer (none — direct mapping, §12) · Data Validation (program/level/group/student same-tenant probes → 404; lifecycle 409; result uniqueness) · Runtime Cut-over (new assessment router mounted; legacy: N/A — no legacy surface existed) · Legacy Removal (N/A — zero legacy assessment code; zero-consumer audit confirms the island never existed at runtime) · Authorization (`assessment.view/create/update/grade/result` seeded + enforced; `get_current_tenant` unchanged) · Tenant Isolation (cross-tenant 403/404 verified by tests; 0 tenant refs in island tests replaced by full tenant matrix) · Repository Compliance (tenant-scoped, version-guarded, delete-guarded, UoW, commit-free) · API Compatibility (OpenAPI 75 paths — 10 endpoints over 9 unique paths, GET+POST share `/assessments`; BCMP-007A INFO closure; schemas per ratified DTOs) · Regression (2,279 − 130 − 73 − 1 + F + N ≥ 77 passing, zero failures) · Quality Gates (ruff/mypy/compileall/configure_mappers/alembic) · Documentation (PROJECT_STATUS/HANDOFF/CHANGELOG/implementation report) · Certification (verification report with evidence + decision).

---

## 17. Quality — compliance verification

| Requirement | Compliance |
|---|---|
| ADR-021 | Bounded exception — rebuilt code lives **only** in new assessment packages; zero files under `app/domains/shared/`; other BC domains untouched (G1) |
| ADR-024 | Strongly-typed identifiers `AssessmentId`/`AssessmentResultId`/`AssessmentNoteId` (local subclasses of shared `Identifier`) |
| ADR-025 | Shared Kernel primitives reused only (aggregate/entity/value object/ConcurrencyToken/Result/IReadRepository/UoW); zero SK API changes |
| ADR-026 | Assessment consumes Identity via `ICurrentUser`/`require_permission`/`get_current_tenant` only; no direct identity coupling |
| ADR-027 | `school_id` ≡ `tenant_id` zero translation; `tenant_id` on every table at creation; every command/query/DTO/event carries `tenant_id`; repos tenant-scoped |
| ADR-028 | **B greenfield executed** (§4/§5/§10 assessment rows — this ADR is the per-BC ratification the BCMP-007 STOP GATE required); additive-only schema (§11); no fabrication (§5/§7); no ACL (§12 — D1 verdict respected); §9 tenant mandate; §14 exit criteria binding |
| ADR-029 | Event contract precedent (§7.3 analog — tenant_id on events); no enrollment semantics introduced (§8) |
| ADR-030 | Retirement mechanics, additive column pattern, delete-guard pattern, mapper `_version`/`_base_version` restore, error mapping 404/409/422 precedent reused verbatim; PG<16 enum note respected (new type only) |
| ADR-031 | Catalog format, event contract, vocabulary freeze (incl. `AssessmentPlan` re-affirmed forbidden), baseline reconciliation, roadmap shape (007/007R/007A/007AR) reused verbatim |
| ADR-032 | Minimal-lifecycle precedent (reject invented states/processes), reference-identity precedent (FK anchors + 404 probes), retirement/baseline mechanics reused verbatim |
| ADR-033 | Greenfield catalog precedent (tenant-by-construction, minimal lifecycle, event payload shape, note leaf, NO ACL, permission family mapping, exit criteria) reused verbatim |
| Execution Standard | Discovery → STOP → ADR stage followed; P1–P11 patterns; G1–G8 gates; artifact naming; commit-per-sprint |

---

## 18. Success Criteria

- [x] Every Discovery finding (R-1…R-7) resolved (Decision Matrix §3)
- [x] Canonical data ownership approved — Assessment/Student/Group/Program/Level/Enrollment/Attendance/Teaching/Identity (§4)
- [x] Production-aligned Assessment catalog approved — Assessment + AssessmentResult + AssessmentNote; 6 types/policies/skill machinery rejected (§5)
- [x] Tenancy approved — tenant-by-construction, repository scoping, `assessment.*` authorization family (§6)
- [x] Lifecycle ratified — 4-state machine with command-mapped edges; 28 dead events retired (§7)
- [x] Cross-BC reference contract ratified — identity-only FK anchors, same-tenant probes, no enrollment/attendance/teaching coupling (§8)
- [x] Event catalog approved — 6 events v1 with tenant_id + assessment_id + student_id + group_id (+ program_id/level_id) (§10)
- [x] Additive persistence approved — 3 tables + new enum + FKs + unique + indexes, delete guards, full downgrade; no `skill_results` (§11)
- [x] No ACL required — justified (§12)
- [x] Vocabulary freeze approved — approved/forbidden lists with Discovery evidence (§13)
- [x] Island retirement approved — 82 files + 130 tests + 73 framework rows + read_repository row + exports (§14)
- [x] Test reconciliation approved (2,279 − 130 − 73 − 1 + F + N, N ≥ 77) (§15)
- [x] **BCMP-007 UNBLOCKED**

---

**ADR-034 — APPROVED — Assessment Domain Modernization — FROZEN.** The catalog in §5–§11, the vocabulary freeze in §13, and the retirement in §14 are the BCMP-007 contract. Any deviation requires an ADR amendment (A1 precedent).
