# ADR-029 — Enrollment Domain Extension Strategy

| | |
|---|---|
| **Status** | **APPROVED — Enrollment Domain Extension FROZEN** |
| **Date** | 2026-08-02 |
| **Type** | Architecture Decision Record (domain-extension governance) |
| **Scope** | Governance only — **zero implementation, zero schema changes, zero migrations** in this ADR |
| **Architecture Baseline** | LOCKED |
| **Prerequisites** | ADR-021 (Core Domain Freeze) · ADR-025 (Shared Kernel API Freeze) · ADR-026 (Identity BC) · ADR-027 (Tenant Strategy) · ADR-028 (Modernization Strategy + §9/§14) · BCMP-001 Discovery (STOP GATE) · BCMP-001R (Certification Review, PASS) |
| **Extends** | ADR-028 §10 Amendment A1 (deferred Enrollment → BCMP-002, conditional on this ADR) |
| **Unblocks** | **BCMP-002 (Enrollment modernization)** |

---

## 1. Objective

Resolve the five architectural conflicts (R-1…R-5) that triggered the BCMP-001 Discovery STOP GATE for the Enrollment bounded context, by ratifying an **additive extension of the frozen Enrollment aggregate** and its application/persistence contracts. This ADR is the domain-extension approval that ADR-028 §10 Amendment A1 made a prerequisite for re-running Enrollment Discovery. It approves *how the domain may evolve*; it changes no code.

## 2. Background

BCMP-001 Discovery (`verification/BCMP-001_DISCOVERY_REPORT.md`) proved — with column-level and lifecycle-level evidence — that the certified Enrollment aggregate and the production runtime are mutually incompatible, and that **no ACL-only strategy can bridge them** without fabricating business data. The STOP GATE was correctly triggered; the sprint descoped Enrollment to Teaching (Amendment A1); this ADR is the governance vehicle that lets BCMP-002 proceed lawfully under ADR-021.

All facts below were re-verified from source during this ADR's preparation (live repository, 2026-08-02).

## 3. Discovery Findings — formal classification

| ID | Finding | Severity | Root cause | Resolution owner | Status |
|---|---|---|---|---|---|
| **R-1** | Schema incompatibility: DDD `enrollment_table` writes `group_id`/`level_code`/`level_name`/`version` (absent in production) and cannot fill NOT NULL `subject_id`/`program_id`/`level_id`/`school_id`; DDD aggregate models no subject/program; table has no indexes/FKs | CRITICAL | Aggregate lacks subject/program/level references and tenant; DDD table is a parallel shape | **This ADR** (additive references + tenant) → BCMP-002 (schema alignment) | Resolved by §6.4/§9 |
| **R-2** | Lifecycle incompatibility: legacy `draft`/`waiting_placement`/`waiting_payment`/`paused`/`graduated` unmappable; `pause`/`resume`/`assign-group` have no DDD commands; `activate` guards contradict (legacy: group required + DRAFT/WAITING_PAYMENT; DDD: PENDING, no group check); `complete` allows PAUSED in legacy only | CRITICAL | Status machine and command surface predate production semantics | **This ADR** (§6.1/§6.2/§7) | Resolved |
| **R-3** | API contract incompatibility: `EnrollmentCreate` requires `subject_id`/`program_id`/`level_id`; DTO/commands carry none; response fields diverge | CRITICAL | Aggregate gaps (same root as R-1) | **This ADR** (§6.4/§8) | Resolved |
| **R-4** | Business rule incompatibility: uniqueness (`has_open_for_student_subject` → 409), group-required activation, relationship validation absent in frozen domain | HIGH | Cross-aggregate rules were never ratified into the domain | **This ADR** (§6.5) + BCMP-002 application layer | Resolved |
| **R-5** | GroupAssignment history: DDD `GroupAssignment` entity exists but is **never persisted**; legacy `enrollment_group_assignments` table (id PK, enrollment_id, group_id, assigned_at, ended_at) is legacy-owned | HIGH | Persistence gap in certified Teaching-pattern infra | **This ADR** (§6.6/§9) → BCMP-002 | Resolved |

## 4. Options Evaluated

| Option | Description | Assessment | Verdict |
|---|---|---|---|
| **A — Domain Extension** | Extend the frozen aggregate additively via this ADR: states, commands, references, tenant, history | Required by R-1…R-5 root causes; ADR-028 §10 Amendment A1 explicitly anticipates it; additive-only discipline preserves certification value | ✅ **Adopted as the core** |
| **B — ACL only** | Translate everything at infrastructure/mapper/application adapters | Disproven by Discovery: ACL cannot fabricate `subject_id`/`program_id`, cannot implement business rules outside the domain (ADR-021/025 purity), cannot add missing commands/states without logic-in-adapter smuggling; pause/resume would remain non-native indefinitely | ❌ **Rejected** (insufficient alone) |
| **C — Parallel Enrollment V2** | New `enrollment_records` table + dual-write + sync; DDD stack persists to its own shape | Avoids the shared-table conflict but **still cannot fill `subject_id`/`program_id` in the API contract** without domain extension; adds dual-write complexity, sync risk, and a second source of truth permanently | ❌ **Rejected as primary** (its read-model/validation ideas are absorbed into §11) |
| **D — Hybrid** | **A as the core**; residual ACL for documented read equivalences and actor folding; strangler phases per ADR-028 | Consistent with ADR-028 Option D platform strategy; additive-only preserved; ACL shrinks to zero after cut-over | ✅ **ADOPTED** |

## 5. Decision

**ADR-029 ratifies Option D — Hybrid (Domain Extension first, residual ACL for documented equivalences only).**

The Enrollment aggregate and its application/persistence contracts **shall be extended additively** as specified in §6–§9. No existing behavior is removed; no certified transition is revoked; every extension is additive (new states, new commands, new references, new invariants, new persistence columns). Residual translation is limited to the documented read equivalences in §7.4 and actor folding in §9.3 — never in `app/domains/` (ADR-028 §2/§6, ADR-025).

## 6. Domain Extensions (ratified catalog)

### 6.1 New states (additive to `EnrollmentStatus`)

| State | Rationale | Production equivalence |
|---|---|---|
| `WAITING_PLACEMENT` | Pre-group hold: student enrolled, awaiting group assignment | legacy `waiting_placement` (native now) |
| `WAITING_PAYMENT` | Pre-payment hold: enrolled with group, awaiting payment | legacy `waiting_payment` (native now) |
| `PAUSED` | Temporary hold of an active enrollment | legacy `paused` (native now) |

`PENDING` remains the canonical initial state (DDD-native; replaces legacy `draft` at the read boundary). `PROMOTED`/`TRANSFERRED`/`WITHDRAWN`/`FAILED`/`CANCELLED`/`COMPLETED` remain terminal as certified.

### 6.2 New commands (additive to the application surface)

| Command | State preconditions | Effect |
|---|---|---|
| `AssignGroupEnrollmentCommand` | PENDING / WAITING_PLACEMENT / WAITING_PAYMENT / ACTIVE | Sets `group_id`; creates a `GroupAssignment` history row (closes the previous); **status unchanged**; emits `GroupChanged` |
| `PauseEnrollmentCommand` | ACTIVE only | `ACTIVE → PAUSED`; emits `EnrollmentPaused` (new) |
| `ResumeEnrollmentCommand` | PAUSED only | `PAUSED → ACTIVE`; emits `EnrollmentResumed` (new) |

`TransferEnrollmentCommand` (existing) is **re-reserved**: it is the *terminal* `ACTIVE → TRANSFERRED` record (student moves on). The legacy "transfer group while staying active" flow is served by `AssignGroupEnrollmentCommand` on ACTIVE (mapping ratified in §7.4).

### 6.3 Modified commands (guards ratified natively)

| Command | Ratified guard change | Production equivalence |
|---|---|---|
| `CreateEnrollmentCommand` | `group_id` becomes **optional**; gains `subject_id`, `program_id`, `level_id` (all NOT NULL); initial state may be `PENDING`, `WAITING_PLACEMENT`, or `WAITING_PAYMENT` | legacy create (group optional for draft/waiting_placement) |
| `ActivateEnrollmentCommand` | `PENDING/WAITING_PAYMENT → ACTIVE` **requires `group_id != null`** | legacy activate (group required; DRAFT/WAITING_PAYMENT only) |
| `CompleteEnrollmentCommand` | `ACTIVE` or `PAUSED → COMPLETED` | legacy complete |

### 6.4 References (additive)

- `subject_id` (NOT NULL, StronglyTypedId, tenant-scoped), `program_id` (NOT NULL), `level_id` (NOT NULL) become aggregate invariants set at create.
- `level_code` / `level_name` remain (denormalized display copies, now derived from the level at create/assignment — ADR-028 additive principle: existing columns are retained, not replaced).
- `tenant_id` (NOT NULL) becomes an aggregate invariant: every enrollment belongs to exactly one tenant; value is `ICurrentUser.tenant_id` at the application layer; **`school_id = tenant_id` — same values, zero translation** (ADR-027).

### 6.5 Invariants (ratified business rules, now native)

| Invariant | Enforcement layer |
|---|---|
| One **open** enrollment per `(tenant, student, subject)` — open = status not in terminal set | Application check (mirror of `has_open_for_student_subject`, 409 semantics) **+ partial unique index** on `enrollments (tenant_id, student_id, subject_id) WHERE status NOT IN (terminal)` (schema, BCMP-002) |
| ACTIVE requires a group | Domain guard on activate (6.3) |
| PAUSED reachable only from ACTIVE; RESUME only from PAUSED | Domain guards (6.2) |
| Group assignment history is append-only and contiguous (previous row's `ended_at` closes on reassignment) | Aggregate-owned `GroupAssignment` collection (6.6) |

### 6.6 GroupAssignment history (ratified persistence)

`GroupAssignment` (existing entity: enrollment_id, group_id, assigned_at, is_active) becomes an **aggregate-owned persisted collection**: one row per assignment in `enrollment_group_assignments`, closing the previous row's `ended_at` on reassignment. The production table already has the required shape (id PK, enrollment_id, group_id, assigned_at, ended_at) — only additive `tenant_id` (and index) are required for DDD-side persistence (BCMP-002). Ownership: **Enrollment aggregate owns its assignment history**; no other BC writes it.

## 7. Official Enrollment Lifecycle

### 7.1 States

`PENDING` · `WAITING_PLACEMENT` · `WAITING_PAYMENT` · `ACTIVE` · `PAUSED` · `PROMOTED` · `TRANSFERRED` · `WITHDRAWN` · `FAILED` · `CANCELLED` · `COMPLETED` (11; 8 certified + 3 ratified)

### 7.2 Transition table (authoritative)

| From | To | Guard | Command/Event |
|---|---|---|---|
| PENDING | WAITING_PLACEMENT | — | Create (state param) / `EnrollmentCreated` |
| PENDING | WAITING_PAYMENT | group assigned | Create (state param) / `EnrollmentCreated` |
| PENDING | ACTIVE | **group required** | `Activate` / `EnrollmentActivated` + `StudyContractRequested` |
| PENDING | CANCELLED | — | `Cancel` / `EnrollmentCancelled` |
| WAITING_PLACEMENT | ACTIVE | group required | `Activate` (or `AssignGroup` then `Activate`) / `EnrollmentActivated` |
| WAITING_PLACEMENT | WAITING_PAYMENT | group assigned | `UpdatePaymentStatus`-style transition (BCMP-002) / `EnrollmentCreated`-adjacent event |
| WAITING_PLACEMENT | CANCELLED | — | `Cancel` / `EnrollmentCancelled` |
| WAITING_PAYMENT | ACTIVE | group required | `Activate` / `EnrollmentActivated` |
| WAITING_PAYMENT | CANCELLED | — | `Cancel` / `EnrollmentCancelled` |
| ACTIVE | PAUSED | — | `Pause` / `EnrollmentPaused` (new) |
| ACTIVE | PROMOTED | next level provided | `Promote` / `EnrollmentPromoted` (terminal) |
| ACTIVE | TRANSFERRED | — | `Transfer` / `EnrollmentTransferred` (terminal) |
| ACTIVE | WITHDRAWN | reason | `Withdraw` / `EnrollmentWithdrawn` (terminal) |
| ACTIVE | FAILED | reason | `Fail` / `EnrollmentFailed` (terminal) |
| ACTIVE | COMPLETED | — | `Complete` / `EnrollmentCompleted` (terminal) |
| PAUSED | ACTIVE | — | `Resume` / `EnrollmentResumed` (new) |
| PAUSED | COMPLETED | — | `Complete` / `EnrollmentCompleted` (terminal) |
| PAUSED | WITHDRAWN | reason | `Withdraw` / `EnrollmentWithdrawn` (terminal) |
| PAUSED | CANCELLED | — | `Cancel` / `EnrollmentCancelled` (terminal) |
| PROMOTED/TRANSFERRED/WITHDRAWN/FAILED/CANCELLED/COMPLETED | *any* | **rejected** | — |

**Group changes while ACTIVE** (`AssignGroup` on ACTIVE) do **not** change status — they mutate the group reference + append history + emit `GroupChanged` (this is the native form of legacy `transfer_group`).

### 7.3 Events (catalog)

Existing (10, unchanged): `EnrollmentCreated`, `EnrollmentActivated`, `EnrollmentCancelled`, `EnrollmentCompleted`, `EnrollmentFailed`, `EnrollmentPromoted`, `EnrollmentTransferred`, `EnrollmentWithdrawn`, `GroupChanged`, `StudyContractRequested`.
New (2, ratified): `EnrollmentPaused`, `EnrollmentResumed`.
Each new/revised event carries `enrollment_id`, `student_id`, `tenant_id` (ADR-027 ambient context), and the mutated reference ids.

### 7.4 Rejected transitions + documented read equivalences (residual ACL — the ONLY translation surface)

| Legacy concept | Native DDD form | ACL behavior (read boundary only) |
|---|---|---|
| `draft` | `PENDING` | exact 1:1 (renamed) |
| `active` | `ACTIVE` | exact |
| `paused` | `PAUSED` | exact |
| `completed` | `COMPLETED` | exact |
| `cancelled` | `CANCELLED` | exact |
| `transferred` | `TRANSFERRED` | exact |
| `waiting_placement` / `waiting_payment` | `WAITING_PLACEMENT` / `WAITING_PAYMENT` | exact (native now) |
| `graduated` | `COMPLETED` (terminal success) | **documented equivalence** — legacy graduation reads as COMPLETED; accepted mismatch recorded for Data Validation criterion |
| legacy `cancel` on ACTIVE | `WITHDRAWN` (voluntary termination) | **documented equivalence** — accepted mismatch; API consumers receive `withdrawn` |
| legacy `transfer_group` (stay active) | `AssignGroup` on ACTIVE (status unchanged) | exact behavior, new command |
| legacy `activate` from DRAFT without group | rejected (group required — legacy rule, now native) | no translation — both stacks reject |

**No other translation exists.** After cut-over, the ACL is removed entirely (ADR-028 §14 criterion 2: "Removed if no longer required").

## 8. API Impact

| Surface | Impact |
|---|---|
| `POST /enrollments` | `EnrollmentCreate` unchanged (subject/program/level already required); response gains `version` + `tenant_id` (additive) |
| `POST /{id}/activate` | Behavior unchanged for valid legacy flows (group + draft/waiting_payment) — now served natively; 409 semantics preserved |
| `POST /{id}/complete` | Gains PAUSED as valid input (restores legacy behavior natively) |
| `POST /{id}/assign-group` (new) | New native endpoint (legacy `assign_group` + active `transfer_group`) |
| `POST /{id}/pause` (new) | New native endpoint |
| `POST /{id}/resume` (new) | New native endpoint |
| `POST /{id}/transfer-group` | Repurposed to terminal `Transfer` semantics; legacy stay-active transfer moves to `assign-group` (deprecation notice on transfer-group during BCMP-002, additive) |
| Versioning | **Additive only** — no breaking contract changes; new fields appended; OpenAPI regenerated per BCMP-002 |

## 9. Persistence Impact (BCMP-002 migration, additive-only)

| Table | Change | Type |
|---|---|---|
| `enrollments` | + `tenant_id` VARCHAR(36) NOT NULL (backfill = `school_id`, same values per ADR-027) + index; + `version` INTEGER NOT NULL DEFAULT 1 (ConcurrencyToken); + partial unique index `(tenant_id, student_id, subject_id) WHERE status NOT IN (terminal)`; `subject_id`/`program_id`/`level_id`/`current_group_id`/`status`/audit columns already exist (DDD table def gains them in metadata, no DDL) | additive |
| `enrollment_group_assignments` | + `tenant_id` VARCHAR(36) NOT NULL (backfill via join on enrollment) + index | additive |
| Concurrency | `version` enforced from cut-over; **legacy writers during parallel must not bump `version`** (single-writer rule, ADR-028 §9) | policy |
| Audit | `created_by`/`updated_by` fold into DDD `AuditInfo` actors during transition (ADR-028 §9) | policy |
| Downgrade | revert revision drops only the additive columns/indexes — verified per ADR-028 §14 (1) | verified in BCMP-002 |

## 10. ACL Impact — what stays translated vs what becomes native

| Concept | Before (BCI-001 state) | After ADR-029 + BCMP-002 |
|---|---|---|
| pause / resume / assign-group | non-native (would need ACL) | **native** (new commands) |
| subject / program / level refs | unfillable by DDD | **native** (aggregate invariants) |
| group-required activate | legacy-only rule | **native** (domain guard) |
| uniqueness 409 | legacy-only rule | **native** (application invariant + partial index) |
| GroupAssignment history | legacy-only writes | **native** (aggregate-owned collection) |
| `graduated` / active-cancel read mapping | — | ACL read-only equivalence (§7.4), removed after cut-over |
| actor folding (`created_by`/`updated_by`) | — | ACL/infrastructure mapper during transition (§9) |

## 11. Migration Strategy (strangler, per ADR-028 §8)

1. **Parallel** — legacy API remains the writer (single-writer); DDD read path validated against legacy reads (parity suite); status translation verified against §7.4 equivalence table; documented mismatches (`graduated`→COMPLETED, active-cancel→WITHDRAWN) explicitly accepted per ADR-028 §14 criterion 3.
2. **Validation** — parity suite green: same rows, same business results via both stacks; concurrency (version) verified on DDD-writer path; tenant isolation verified.
3. **Cut-over** — enrollments router → DDD handlers; DDD becomes single writer; `version` enforced; legacy writer disabled; rollback = router revert + downgrade (additive columns dropped).
4. **Removal** — after zero-consumer audit (ADR-028 §14 criterion 5): delete `enrollment_service.py`, legacy `Enrollment` model, `enrollment_repository.py`, `EnrollmentCreate` schema drift; `school_id` column retained as mirror until zero consumers (ADR-028 §9).

## 12. Quality Gates (BCMP-002 discipline, unchanged)

DDD-first · Repository-first (extend `EnrollmentRepository` contract + tests before handlers) · CQRS (commands/queries separate — existing pattern) · ADR-021 (this ADR is the ratified exception; additive-only, no behavior removal) · ADR-025 (Shared Kernel consumed as-is — `ConcurrencyToken`, `AuditInfo`, `IReadRepository`, `ICurrentUser`) · ADR-027 (tenant_id 1:1, ambient context) · ADR-028 (§9/§14 — all thirteen exit criteria, evidence table in `verification/BCMP-002_*`) · ruff/mypy/compileall/configure_mappers/alembic single head · zero regression.

## 13. ADR-021 Compatibility (explicit)

ADR-021 freezes the Core Domain. This ADR is the **governance-approved exception mechanism** that ADR-028 §10 Amendment A1 anticipated ("revisited only after a domain-extension ADR approves additive changes"). The exception is bounded:

- **Additive only** — new states, new commands, new references, new invariants, new columns. No certified transition, event, or behavior is removed or altered (6.2/6.3/7.2).
- **Domain semantics preserved** — the aggregate keeps its identity, eventing, and ConcurrencyToken versioning; no legacy-shadowing (the rejected Option B outcome).
- **Ratification trace** — every extension maps to a Discovery finding (R-1…R-5) and a production rule; changes to this ADR's catalog require a new ADR.
- **No shared kernel changes** — ADR-025 intact.

## 14. Success Criteria

| Criterion | Status |
|---|---|
| Enrollment evolution approved (Option D hybrid, extension catalog frozen) | ✅ §5–§9 |
| Official lifecycle approved (11 states, 19 transitions, guards, rules, 12 events, rejected transitions) | ✅ §7 |
| Commands approved (3 new, 3 modified guards, transfer re-reservation) | ✅ §6.2/§6.3 |
| Migration strategy approved (parallel → validation → cut-over → removal) | ✅ §11 |
| ADR-021 compatibility documented (bounded exception, additive-only) | ✅ §13 |
| **BCMP-002 unblocked** | ✅ — BCMP-002 Discovery may now proceed under ADR-028 §14 with this catalog as its contract |

## 15. Deliverables

This ADR (`docs/architecture/adr/ADR-029-enrollment-domain-extension.md`) + synchronized `ADR_INDEX.md`, `PROJECT_STATUS.yaml` (10.29.0), `HANDOFF.md`, `CHANGELOG.md` ([10.29.0]).

---

**Final status: ADR-029 — APPROVED. Enrollment Domain Extension — FROZEN. BCMP-002 unblocked.**
