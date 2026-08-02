# BCMP-001 — Discovery Report (Phase 0, READ-ONLY)

| | |
|---|---|
| **Sprint** | BCMP-001 — Enrollment Modernization |
| **Phase** | 0 — Discovery (read-only; zero code modified) |
| **Repository** | `C:\Users\abdos\OneDrive\Desktop\EduNova\edunova-erp` @ `f7161de` (clean) |
| **Date** | 2026-08-02 |
| **Verdict** | **STOP GATE TRIGGERED** — ADR-028 hybrid strategy cannot be implemented safely for the Enrollment BC under the sprint constraints. No Phase 1+ work performed. |

---

## 1. Schema Difference Matrix

**Shared table name `enrollments` — IRRECONCILABLE shapes.**

| Aspect | Production (legacy `Enrollment`) | DDD `enrollment_table` | Verdict |
|---|---|---|---|
| Table | `enrollments` | `enrollments` (same name) | Shared name, divergent shape |
| Columns (NOT NULL) | `id`, **`school_id`**, **`student_id`**, **`subject_id`**, **`program_id`**, **`level_id`**, `current_group_id` (nullable), `status`, `created_at/by`, `updated_at/by` | `id`, `student_id`, `group_id`, `level_code`, `level_name`, `status`, `version`, `created_at`, `updated_at` | **6 columns mismatch** — DDD lacks `school_id`, `subject_id`, `program_id`, `level_id`, `created_by`, `updated_by`; legacy lacks `group_id`, `level_code`, `level_name`, `version` |
| Indexes | 6 (`school_id`, `student_id`, `subject_id`, …) | **none** | Legacy index surface lost in DDD reads/writes |
| Foreign keys | `schools`, `students`, `subjects`, `programs`, `levels`, `groups` | **none** | DDD writes bypass FK integrity model |
| Tenant column | `school_id` (NOT NULL) | **none** | DDD has no tenant; ADR-027 mirror would be additive |
| Audit columns | `created_by`, `updated_by` (nullable) | `AuditInfo`-style timestamps only | Actors lost |
| Version/concurrency | **none** | `version` | Additive `version` feasible (DEFAULT 1), but legacy writers never bump it |
| Group reference | `current_group_id` (nullable) | `group_id` | Name + nullability differ |
| Level reference | `level_id` (FK, NOT NULL) | `level_code` / `level_name` (denormalized) | **Semantic difference** — DDD cannot derive `level_id` without lookup |
| Subject reference | `subject_id` (FK, NOT NULL) | **absent** | **DDD aggregate does not model subjects — `subject_id` is unfillable** |
| Program reference | `program_id` (FK, NOT NULL) | **absent** | **DDD aggregate does not model programs — `program_id` is unfillable** |

**Consequence (verified in code):** `SqlAlchemyEnrollmentRepository.add` issues `insert(enrollment_table).values(...)` → every INSERT fails on NOT NULL `school_id`/`subject_id`/`program_id`/`level_id`; `row_to_enrollment` reads `row["group_id"]`, `row["level_code"]`, `row["level_name"]`, `row["version"]` → every SELECT fails (columns absent). **The DDD persistence stack cannot execute a single statement against the production table.** No additive column set fixes this — the ACL would have to *fabricate* `subject_id`/`program_id` values that no DDD command or entity carries (forbidden: "Do NOT invent solutions").

## 2. Lifecycle Difference Matrix

| Legacy state | DDD state | Exists in DDD? | Notes |
|---|---|---|---|
| `draft` | — | ❌ | Closest is `PENDING` but semantics differ (draft = pre-group/pre-payment; PENDING = post-create) |
| `waiting_placement` | — | ❌ | No equivalent |
| `waiting_payment` | — | ❌ | No equivalent |
| `active` | `ACTIVE` | ✅ | Compatible |
| `paused` | — | ❌ | **No PAUSED state; `ACTIVE→PAUSED→ACTIVE` not expressible (frozen enum)** |
| `completed` | `COMPLETED` | ✅ | Compatible |
| `cancelled` | `CANCELLED` | ✅ | Compatible |
| `transferred` | `TRANSFERRED` | ✅ | Compatible |
| `graduated` | — | ❌ | No equivalent |

**Missing DDD commands (vs legacy API):** `assign-group` (PENDING group assignment), `pause`, `resume`.
**Missing DDD transitions (vs legacy rules):** `ACTIVE→PAUSED`, `PAUSED→ACTIVE`, `DRAFT/WAITING_PAYMENT→ACTIVE` (legacy activate), `ACTIVE/PAUSED→COMPLETED` (legacy complete allows PAUSED).
**DDD-only concepts the legacy path rejects:** DDD `activate` does **not** require a group; legacy `activate` requires `current_group_id` (409 otherwise). DDD-created rows (status `PENDING`) are rejected by legacy `activate` ("Only draft or waiting-payment").
**Mutual incompatibility:** rows written by either stack are unreadable/unusable by the other — parallel runtime (Phase 3) is impossible on shared data; status translation for reads is lossy (no faithful 1:1 map) → Data Validation criterion unachievable.

## 3. API Difference Matrix

| Legacy endpoint | DDD handler | Compatible? |
|---|---|---|
| `GET /enrollments` (list) | `ListEnrollmentsQuery` | ⚠️ DDD list has no school/tenant filter in query; legacy is school-scoped via service |
| `GET /enrollments/{id}` | `GetEnrollmentByIdQuery` | ⚠️ no tenant scoping; legacy 404-vs-403 semantics differ |
| `POST /enrollments` | `CreateEnrollmentCommand` | ❌ **Request carries `subject_id`, `program_id`, `level_id` (NOT NULL FK) — DDD command carries none of these; carries `level_code/level_name` the API doesn't provide** |
| `POST /{id}/assign-group` | — | ❌ **no DDD command** |
| `POST /{id}/transfer-group` | `TransferEnrollmentCommand` | ⚠️ ACTIVE-only in DDD; legacy transfer semantics broader |
| `POST /{id}/activate` | `ActivateEnrollmentCommand` | ❌ **legacy requires group + DRAFT/WAITING_PAYMENT; DDD requires PENDING, no group check** |
| `POST /{id}/pause` | — | ❌ **no DDD command** |
| `POST /{id}/resume` | — | ❌ **no DDD command** |
| `POST /{id}/complete` | `CompleteEnrollmentCommand` | ⚠️ legacy allows ACTIVE+PAUSED; DDD ACTIVE only |
| `POST /{id}/cancel` | `CancelEnrollmentCommand` | ⚠️ legacy allows cancel from more states than DDD `PENDING→CANCELLED` only |

**DTOs:** legacy `EnrollmentCreate` (subject/program/level/status) vs DDD `EnrollmentDTO` (id/student_id/group_id/level_code/level_name/status/version) — response fields differ (`school_id`, `subject_id`, `program_id`, `level_id`, `current_group_id` missing from DDD DTO → **API response contract breaks**).
**Validation:** legacy validates relationships + group rules + uniqueness (`has_open_for_student_subject` → 409); DDD has none of these business rules (frozen domain).
**Error mapping:** legacy uses service exceptions → global handler; DDD handlers return `Failure` codes — mapping differs per endpoint.

## 4. Repository Difference Matrix

| Aspect | Legacy `EnrollmentRepository` (`app/repositories/`) | DDD `SqlAlchemyEnrollmentRepository` |
|---|---|---|
| Persistence target | live `enrollments` + `enrollment_group_assignments` | DDD `enrollment_table` (incompatible shape) |
| Group assignments | persisted (`enrollment_group_assignments` history) | **NOT persisted — no table, no mapper** (`grep` across DDD stack: zero GroupAssignment persistence) |
| Optimistic concurrency | none | `version`/`ConcurrencyToken` (SK-005) |
| Unit of Work | legacy `uow` | `SessionUnitOfWork` |
| Mapper | ORM model (SQLAlchemy 2.0) | `enrollment_to_row` / `row_to_enrollment` (core Table) |
| Tenant scoping | `school_id` param at service | **absent** |
| Test substrate | Postgres (tests/database.py) | **sqlite in-memory with DDD metadata only** — never exercises the production schema |

## 5. Data Mapping Matrix (legacy field → DDD field)

| Legacy field | DDD field | Transformation | Feasible? |
|---|---|---|---|
| `school_id` | — | ACL inject from `ICurrentUser.tenant_id` (ADR-027 mirror) | ✅ feasible |
| `student_id` | `student_id` | identity | ✅ |
| `subject_id` | — | **none (no subject in DDD)** | ❌ **unfillable — fabrication required** |
| `program_id` | — | **none (no program in DDD)** | ❌ **unfillable — fabrication required** |
| `level_id` | `level_code/level_name` | `levels.code` lookup + denormalize | ⚠️ reverse lookup; DDD writes lose FK integrity |
| `current_group_id` | `group_id` | rename + nullability reconcile | ⚠️ feasible via ACL, history lost |
| `status` (9 values) | `status` (8 values) | lossy translation table | ❌ 5 values unmappable (`draft`, `waiting_placement`, `waiting_payment`, `paused`, `graduated`) |
| `created_by/updated_by` | `AuditInfo` | fold-in | ⚠️ partial (timestamps only in DDD table) |
| `version` | `version` | additive column DEFAULT 1 | ✅ (but legacy writers never bump) |

## 6. Tenant Mapping (school_id → tenant_id)

| Aspect | Finding |
|---|---|
| Value identity | `school_id` **is** `tenant_id` (ADR-027 1:1) — same UUID values, zero translation ✅ |
| DDD tables | **have no tenant column** — additive `tenant_id` mirror required (ADR-028 §9) ✅ planned |
| DDD queries/commands | **carry no tenant context** — `GetEnrollmentByIdQuery`, `ListEnrollmentsQuery`, all 8 commands are tenant-blind; handler-level scoping would require contract changes (application layer, non-frozen — feasible) |
| Legacy behavior | school-scoped at service + repo (`has_open_for_student_subject` per school) — DDD has no equivalent uniqueness rule |

## 7. Risk Matrix

| ID | Severity | Risk | Evidence |
|---|---|---|---|
| R-1 | **CRITICAL** | DDD persistence cannot write/read the production `enrollments` table (NOT NULL `subject_id`/`program_id`/`level_id`/`school_id` unfillable; missing `group_id`/`level_code`/`level_name`/`version` columns) — shared-name irreconcilability | §1, §4, verified in repository/mapper source |
| R-2 | **CRITICAL** | Status/lifecycle models are mutually incompatible (5 legacy states unmappable; pause/resume/assign-group absent; activate/complete guards diverge both directions) — parallel run corrupts both stacks' behavior | §2, §3 |
| R-3 | **CRITICAL** | API contract cannot be served by DDD DTOs/commands (subject/program/level refs absent from aggregate; response fields differ) — cut-over = API regression | §3 |
| R-4 | **HIGH** | Business rules absent in DDD (uniqueness `has_open_for_student_subject` → 409, group-required rules, relationship validation) — implementing them in an ACL = business logic outside the domain (ADR-021/028 violation) | §3 |
| R-5 | **HIGH** | `GroupAssignment` history not persisted by DDD — assign/transfer cut-over loses `enrollment_group_assignments` writes | §4 |
| R-6 | MEDIUM | DDD tests run on sqlite + DDD-only metadata — no test exercises the production schema; parity cannot be validated | §4 |
| R-7 | MEDIUM | Tenant-blind DDD queries/commands require application-contract changes for ADR-027 compliance | §6 |
| R-8 | LOW | Version/ConcurrencyToken on legacy rows (single-writer mode needed during parallel window) | §1 |

## 8. STOP GATE — Decision

**STOP. BCMP-001 does not proceed to Phase 1.**

**Why ADR-028's hybrid cannot be implemented safely for Enrollment:**

1. **Data fabrication is unavoidable (R-1).** The production table's NOT NULL `subject_id`/`program_id` have no source in the DDD aggregate, command, or DTO. Any additive-schema migration still leaves the ACL *inventing* business references. The sprint forbids this ("Do NOT invent solutions").
2. **Lifecycle irreconcilability (R-2).** 5 of 9 legacy statuses have no DDD equivalent; `pause`/`resume`/`assign-group` have no commands; legacy and DDD `activate`/`complete` guards contradict each other. Faithful status translation does not exist — only lossy mapping. The parallel runtime (Phase 3) and Data Validation (Phase 4) are therefore unachievable on shared data.
3. **API regression is structural (R-3/R-4).** The DDD DTO/command layer cannot represent the API contract (subject/program/level refs, response fields) and omits enforced business rules. Cut-over would change responses and drop 409 semantics.
4. **Freeze boundary (ADR-021).** Every reconciliation path (new statuses, new commands, group-required activate, uniqueness rule) modifies the frozen Enrollment aggregate or requires business logic outside the domain — both forbidden without a domain-extension ADR.

**Remediation directions (for architecture decision — NOT implemented, NOT invented solutions):**

- **Option X — Domain-extension ADR first**: ADR-029 approving additive changes to the frozen Enrollment aggregate (PAUSED state, assign-group/pause/resume commands, tenant context, subject/program references or explicit removal from scope), then re-run BCMP-001 Discovery.
- **Option Y — ADR-028 amendment (Enrollment-specific)**: ratify a NEW DDD table (e.g., `enrollment_records`) + dual-write with a defined synchronization and a data-migration sprint; enrollments API moves to the new table after migration; legacy table retired. Requires new ADR (schema addition + dual-write policy).
- **Option Z — Descope Enrollment** (ADR-028 amendment): keep Enrollment on the hardened legacy stack (ID-008A state), move BCMP-001 to a greenfield BC (Admission/Assessment/Finance/Teaching — Option B clean path), revisit Enrollment after ADR-029.

**Recommendation: Option Z immediately (unblocks the BCMP program with low-risk wins), Option X in parallel (domain extension ADR), then re-run BCMP-001 Discovery.**

---

*BCMP-001 Phase 0 completed 2026-08-02. Read-only — repository untouched (clean at `f7161de`). Full verification commands documented in §1–§4 source references.*
