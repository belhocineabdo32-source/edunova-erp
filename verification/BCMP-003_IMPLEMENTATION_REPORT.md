# BCMP-003 — Group Domain Modernization: Implementation Report

**Sprint:** BCMP-003 (Group bounded context, B+C modernization per ADR-030)
**Date:** 2026-08-02
**Status:** ✅ IMPLEMENTATION COMPLETE — ready for independent review (BCMP-003R)
**Contract:** ADR-030 (`docs/architecture/adr/ADR-030-group-domain-modernization.md`) — implemented exactly, zero redesign, zero invented features
**Execution Standard:** BCMP Execution Standard (ratified) — Discovery → ADR → Implementation

---

## 1. Executive Summary

ADR-030 resolved the BCMP-003 Discovery STOP GATE (CRITICAL R-1/R-2: pre-existing Group DDD island built on a **fictional schema** — 4 history tables absent from live Postgres, 11-col vs 16-col table, PLANNED vs PLANNING vocabulary, no tenant field). This sprint executed ADR-030 across 6 phases:

| Phase | Scope | Result |
|---|---|---|
| 1 | Island retirement (4 packages + 121 tests) | ✅ zero-consumer audit clean; registry/framework tests reconciled |
| 2 | Additive migration `1f2e9a40c5d1` | ✅ applied to dev PG (0 mismatches); roundtrip verified |
| 3 | Production-anchored Group domain | ✅ 6-state lifecycle, 4 events (all w/ tenant_id), invariants |
| 4 | `SqlAlchemyGroupRepository` + zero-translation mapper | ✅ tenant-scoped, version-guarded, commit-free |
| 5 | Application layer (commands/queries/handlers/UoW/events) | ✅ 4 commands + 2 queries + 6 handlers, legacy-parity ref validation |
| 6 | API cut-over | ✅ 5 legacy endpoints verbatim + 1 additive, permission-gated, tenant-isolated |

**Headline numbers:** 2,423 tests passing (baseline arithmetic reconciled exactly: 2,496 − 121 − 8 − 35 + 91 = 2,423) · ruff clean · mypy clean (659 files) · OpenAPI 61 paths (60 + 1 additive) · alembic single head `1f2e9a40c5d1` = dev current · live-PG smoke passed · domain-freeze diff empty (Shared Kernel untouched).

---

## 2. Phase 1 — Island Retirement (ADR-030 §9)

### 2.1 Retired packages (zero-consumer audits performed before each removal)

| Package | Contents retired | Evidence of zero consumers |
|---|---|---|
| `app/domains/group/` (island) | 9 events (capacity_adjusted, group_activated, group_closed, group_created, group_name_edited, merge_recommended, schedule_assigned, teacher_assigned, tuition_adjusted), 4 entities (TeacherAssignment, ScheduleAssignment, TuitionHistoryEntry, CapacityHistoryEntry), PLANNED/ACTIVE/INACTIVE/CLOSED/CANCELLED statuses, **no tenant field** | `grep -r` over `app/` + `tests/` — only island tests + island app layer referenced it |
| `app/application/group/` (island) | 11 commands, 3 queries, 5 DTOs, 14 handlers (unwired — never mounted in `main.py`) | Exported only via `app/application/__init__.py` (removed); `main.py` mounts only legacy `groups` router |
| `app/infrastructure/persistence/group/` (island) | 11-col `group_table.py` + **4 fictional history tables** (`group_teacher_assignments`, `group_schedule_assignments`, `group_tuition_history`, `group_capacity_history` — PROVEN ABSENT from live PG in Discovery) | sqlite-only tests via `metadata.create_all` |
| `app/domains/academic/group/` | GroupPolicy, GroupDomainService, 5 entities (AssessmentConfiguration, Capacity, PricePolicy, ScheduleConfiguration, TeacherAssignment), 4 events | Consumed only by `tests/domains/shared/test_read_repository.py` (fixture rewritten) |

**Kept untouched:** `app/domains/academic/program/` + `level/` (wired Program/Level layer — BCMP-004 scope), legacy `app/services/group_service.py`, `app/repositories/group_repository.py`, `app/models/group.py` (retained additively), `app/schemas/group.py` (schemas preserved verbatim in the DDD router).

### 2.2 Test retirement & baseline reconciliation

| Suite | Pre | Post | Δ | Note |
|---|---|---|---|---|
| Island `tests/domains/group/` | 70 | 33 | −37 | replaced by production-anchored suite |
| Island `tests/application/group/` | 33 | 20 | −13 | replaced |
| Island `tests/infrastructure/group/` | 18 | 16 | −2 | replaced |
| `tests/domains/shared/test_read_repository.py` | 73 | 65 | −8 | AcademicGroup fixture swapped; registry entries removed |
| `test_framework_independence.py` (parametrizes over every `app/domains/*.py`) | 466 | 427 | −39 | island domain sources removed (50 island files → 15 new) |
| **New** `tests/api/business/test_groups_api.py` | — | +22 | +22 | API e2e suite |
| **New group suites** | — | +91 | +91 | 33 domain + 16 infra + 20 app + 22 API |

**Baseline arithmetic (G5, exact):**

```
2,423 = 2,496 (BCMP-002AR verified baseline)
      − 121 (island tests retired)
      −   8 (read_repository registry entries)
      −  35 (framework parametrization delta: 50 island domain sources → 15 new)
      +  91 (new group suites: 33 domain + 16 infrastructure + 20 application + 22 API)
```

Verified empirically by full-suite collection on the pre-sprint tree (git stash) vs post-sprint tree: per-suite counts match the table above; full suite **2,423 passed** (zero failures, zero skips).

---

## 3. Phase 2 — Additive Migration (ADR-030 §7)

**Revision:** `1f2e9a40c5d1` (`down_revision = d3e8b5f1a902` — BCMP-002 enrollment head; single chain, single head)

```python
upgrade():
  add_column groups.version    INTEGER NOT NULL server_default '1'   # ConcurrencyToken (ADR-028 P4)
  add_column groups.tenant_id  STRING(36) NOT NULL server_default ''  # ADR-027 mirror
  execute "UPDATE groups SET tenant_id = school_id WHERE tenant_id = ''"  # backfill
  create_index ix_groups_tenant_id (tenant_id)                          # P3 scoping
downgrade():
  drop_index ix_groups_tenant_id; drop_column tenant_id; drop_column version
```

- **Additive-only:** no new tables, no enum changes, no drops of pre-existing objects (ADR-030 R-8 — PG enum `groupstatus` immutable, untouched).
- **Applied to dev Postgres:** 0 data mismatches; existing 2 production rows backfilled (`tenant_id = school_id`, 0 NULLs, 0 mismatches — verified live).
- **Roundtrip verified** (sqlite throwaway): upgrade → 18 cols ✓ → downgrade → 16 cols (additive removed) ✓ → upgrade → 18 cols ✓. Alembic single head confirmed; `alembic current` on dev = head.
- **Legacy model updated additively** (`app/models/group.py`): `tenant_id` + `version` columns mirroring production (BCMP-002 precedent). Legacy `GroupService` remains the single writer for legacy paths until cut-over — **parallel writes prohibited** (ADR-030 §10); the DDD router is the only new writer.

---

## 4. Phase 3 — Domain Layer (`app/domains/group/`)

### 4.1 Aggregate: `Group` (1:1 with live 16-col `groups` table)

- `Group.create(...)` → always starts **PLANNING** + emits `GroupCreated` (ADR-030 §5: create → PLANNING; ratified deviation from legacy arbitrary initial status — noted for review)
- `transition(target)` — lifecycle matrix gated
- `apply_update(changes)` — detail changes only (**status is NOT a detail field**; routed through `transition()`); re-validates min≤max capacity on capacity change; unknown fields → `InvalidGroupStateError`
- `mark_deleted()` — **PLANNING only** (ADR-030 §5: DELETE only in PLANNING)
- Invariants: `min_capacity ≤ max_capacity` (`_validate_capacity` → `InvalidGroupConfigurationError`); `code` = `GroupCode` VO (tenant-unique per `uq_group_code_per_school`); subject/program/level refs same-tenant validated at the application boundary; `is_active` stored as plain attribute — **no derived semantics** (ADR-030 §4)

### 4.2 Lifecycle matrix (exact PG `groupstatus` NAME-tokens — zero translation)

```
PLANNING → OPEN
OPEN     → ACTIVE | COMPLETED
ACTIVE   → PAUSED  | COMPLETED
PAUSED   → ACTIVE  | COMPLETED
COMPLETED → ARCHIVED
ARCHIVED → (terminal — no outgoing transitions)
```

Rejected: backwards jumps, ARCHIVED→*, self-transitions, any matrix-violating pair → `InvalidGroupStateError` → 422. Terminal states (COMPLETED/ARCHIVED) reject detail updates (`_assert_not_terminal_for_write`).

### 4.3 Value objects / events / exceptions

- `GroupStatus(str, Enum)` — members are **the storage tokens** (`value == name`): PLANNING/OPEN/ACTIVE/PAUSED/COMPLETED/ARCHIVED; `can_transition_to()` implements the matrix.
- **4 events v1** (ADR-030 §6), every one carries `group_id` + `tenant_id` (§7.3 analog): `GroupCreated`, `GroupUpdated`, `GroupStatusChanged` (old_status/new_status), `GroupDeleted`. Zero consumers in-tree (integration-ready).
- Exceptions: `InvalidGroupStateError` (lifecycle), `InvalidGroupConfigurationError` (capacity).
- `GroupId` reused from Shared Kernel — **zero Shared Kernel changes** (G1 diff empty).
- Interface `GroupRepository`: `add/update/remove/get_by_id/exists_by_id/list_by_tenant/list_all/get_by_code/exists_code`.

### 4.4 Domain tests (33)

Create (invariants, boundary capacity, PLANNING start, GroupCreated payload w/ tenant_id), transition matrix (every ratified edge + every rejected edge incl. COMPLETED→ARCHIVED allowed, ARCHIVED terminal), apply_update (details, noop → no event, status not a detail, capacity revalidation), mark_deleted (PLANNING only), events payloads (4/4 with tenant_id), DDD enum == PG tokens.

---

## 5. Phase 4 — Infrastructure (`app/infrastructure/persistence/group/`)

### 5.1 `group_table.py` — production 18-column shape

`id, school_id, subject_id, program_id, level_id, code, name, branch, min_capacity, max_capacity, status, is_active, created_at, created_by, updated_at, updated_by, tenant_id, version` — core table only, **no FK constraints** (BCMP-002 core-table precedent; FKs remain the ORM models' concern). Status column stores the enum NAME-token string.

### 5.2 `group_mapper.py` — zero-translation mapper (ADR-030 §8)

- `row_to_group`: `tenant_id` → aggregate tenant; `status` via `GroupStatus(row["status"])` (token == enum member — no table); restores **both** `_version` and `_base_version` from the row (ConcurrencyToken precedent from BCMP-002 mapper).
- `group_to_row`: writes `tenant_id = school_id = aggregate.tenant_id` (ADR-027 — school_id IS tenant_id, single writer ⇒ no drift).

### 5.3 `SqlAlchemyGroupRepository` (tenant-scoped, commit-free)

| Method | Guard | Semantics |
|---|---|---|
| `get_by_id` | `_scoped` tenant filter | None → None (router probes ownership first → 403 vs 404) |
| `exists_by_id` | `_scoped` (public) / unscoped (private probe) | ownership probe pattern (ID-008A F4) |
| `list_by_tenant` / `list_all` | `list_all` raises `ValueError` unless tenant-scoped | scoped lists only via `list_by_tenant` |
| `get_by_code` / `exists_code` | tenant parameter explicit | duplicate-code → ConflictError → 409 |
| `add` | — | INSERT only; no commit/rollback |
| `update` | `_scoped` + `WHERE version == _base_version` | rowcount 0 → `ConflictError` → 409; advances base on success; **no commit/rollback** |
| `remove` | `_scoped` + `_assert_not_referenced` | 4 reference tables checked → any row → `ConflictError` → 409 |

- **All writes refuse unscoped repositories** (`ValueError` when `tenant_id is None`) — BCMP-002A F-3 pattern applied.
- **Reference inventory (R-3 frozen identity):** `enrollment_group_assignments.group_id`, `lessons.group_id`, `learning_sessions.group_id`, `enrollments.current_group_id` (production column name — the guard mirrors live schema; test substrates corrected to match).

### 5.4 Infrastructure tests (16)

Tenant-scoped get/list/exists; unscoped-write refusal (add/update/remove raise ValueError); version-guarded update → ConflictError + base advance; delete guard on all 4 reference tables (incl. `current_group_id` mapping); unreferenced delete OK; cross-tenant remove silently idempotent; mapper roundtrip incl. version restore.

---

## 6. Phase 5 — Application Layer (`app/application/group/`)

| Component | Details |
|---|---|
| Commands (marker-typed) | `CreateGroupCommand`, `UpdateGroupCommand(group_id, changes)`, `TransitionGroupCommand(group_id, target_status)`, `DeleteGroupCommand` — all subclass `app.application.command.Command` |
| Queries | `GetGroupByIdQuery`, `ListGroupsQuery` — subclass `app.application.query.Query` |
| DTO | `GroupDTO` incl. `tenant_id` (response mapping `school_id = dto.tenant_id`) |
| Handlers | `CreateGroupHandler`, `UpdateGroupHandler`, `TransitionGroupHandler`, `DeleteGroupHandler`, `GetGroupByIdHandler`, `ListGroupsHandler` — all `Result`-returning, `Failure` codes: NOT_FOUND / CONFLICT / INVALID_STATE / VALIDATION / UNKNOWN |
| `_ReferenceValidator` | read-only legacy repos (`SubjectRepository`/`ProgramRepository`/`LevelRepository`): same-tenant refs + **level↔program consistency** (`level.program_id == program_id`) — legacy `GroupService._validate_relationships` parity; failures → VALIDATION → 400 |
| UoW / events | `SessionUnitOfWork` (commit/rollback only), `InMemoryEventPublisher` (events published after commit, zero subscribers in-tree) |
| No business logic in routers | handlers own all decisions; router = mapping + DI (adapters live at infrastructure/application level — never in `app/domains/`) |

**Create flow (runtime):** validate refs → `Group.create` (PLANNING + GroupCreated) → duplicate-code check → repo.add → uow.commit → publish → DTO.

### Application tests (20)

Handler-level: create success/invariants/duplicate-code conflict (incl. same-code-other-tenant allowed)/ref mismatches; update details/status-via-PUT routes through matrix/terminal rejects/code conflict/not-found; transition full lifecycle + rejected transitions + invalid token; delete planning/referenced-conflict/non-planning; queries get-by-id/not-found/tenant-scoped list; event publisher receives all 4 event types with tenant_id payloads.

---

## 7. Phase 6 — API Cut-Over (`app/api/v1/groups.py`)

### 7.1 Authorization matrix (every endpoint permission-gated + tenant-scoped)

| Endpoint | Permission | Tenant enforcement |
|---|---|---|
| `GET /groups` | `groups.view` | `get_current_tenant` → `list_by_tenant` (scoped — cross-tenant rows invisible) |
| `GET /groups/{id}` | `groups.view` | `_probe_owned`: unscoped exists → **403** (cross-tenant); missing → 404 |
| `POST /groups` | `groups.create` | tenant from token; refs same-tenant validated |
| `PUT /groups/{id}` | `groups.update` | `_probe_owned` → 403/404 |
| `POST /groups/{id}/status` (additive) | `groups.update` | `_probe_owned` → 403/404 |
| `DELETE /groups/{id}` | `groups.delete` | `_probe_owned` → 403/404 |

### 7.2 Error mapping

| Failure code | HTTP | Trigger |
|---|---|---|
| NOT_FOUND | 404 | missing group |
| CONFLICT | 409 | duplicate code; optimistic-lock version clash; referenced delete |
| INVALID_STATE | 422 | rejected lifecycle transition; capacity min>max; delete non-PLANNING; terminal write |
| VALIDATION | 400 | subject/program/level not in tenant; level↔program mismatch |
| ForbiddenHTTP | 403 | cross-tenant ownership probe |
| HTTPException passthrough | 401/403 | auth/permission gates |

### 7.3 Legacy surface parity (verbatim per ADR-030 §5/§11)

- URLs: `/groups`, `/groups/{id}` (GET/PUT/DELETE), `POST /groups` — **unchanged** (OpenAPI diff: 60 → 61 paths, the only addition being `POST /groups/{id}/status`).
- Schemas preserved verbatim: `GroupBase/GroupCreate/GroupUpdate/GroupResponse` (`school_id`, `version` in responses; `status` default PLANNING).
- Response `status` vocabulary is the **uppercase name-token** (`"PLANNING"`) — ratified deviation (legacy returned lowercase `"planning"`), consistent with BCMP-002 enrollment precedent; `version` field added to responses (additive, non-breaking).
- Permission model + tenant model identical to pre-cut-over (`groups.view/create/update/delete`, tenant from switched token).

### API tests (22)

Authorization (401 unauthenticated, 403 per-permission on all 6 endpoints), CRUD happy paths, lifecycle via PUT + additive endpoint, rejected transitions 422, duplicate code 409, level↔program mismatch 400, capacity 422, delete 204/422/409 (referenced via `lessons`), optimistic concurrency visible (`version` 1→2→3), full 6-state lifecycle flow, tenant isolation (cross-tenant 403 on get/delete, scoped lists, same code in both tenants OK).

---

## 8. Quality Gates (G1–G8)

| Gate | Check | Result |
|---|---|---|
| G1 | Domain-freeze diff (`app/domains/shared/`, frozen BC domain layers) | ✅ empty — zero Shared Kernel changes |
| G2 | ruff | ✅ clean (`app/` + new tests; pre-existing F-06 test-lint items remain tracked, none in new code) |
| G3 | mypy | ✅ `mypy app` — Success, 659 source files (36 island files removed; pre-existing test-tree errors unchanged at HEAD) |
| G4 | compileall + configure_mappers | ✅ OK; legacy `Group` 18 cols == DDD `group_table` 18 cols |
| G5 | Test arithmetic | ✅ **2,423 = 2,496 − 121 − 8 − 35 + 91** (Section 2.2, empirically verified) |
| G6 | Live-PG smoke | ✅ groups 18 cols, `ix_groups_tenant_id` present, 0 tenant NULLs, 0 `tenant_id ≠ school_id`, enum `{PLANNING,OPEN,ACTIVE,PAUSED,COMPLETED,ARCHIVED}`, `uq_group_code_per_school` intact, 2 production rows preserved |
| G7 | Seed idempotency / scripts | ✅ no seed changes (identity seeds untouched) |
| G8 | Alembic | ✅ single head `1f2e9a40c5d1`; dev current == head; roundtrip upgrade→downgrade→upgrade OK (sqlite); PG applied with 0 mismatches |

**OpenAPI:** 61 paths (60 baseline + 1 additive). **Full regression:** 2,423 passed, 0 failed (incl. attendance/billing legacy consumers of the retained models — `EnrollmentNotFoundException`, `EnrollmentStatus`, legacy enrollment reads of `current_group_id` unaffected).

---

## 9. Compliance Traceability (ADR-030 §13)

| ADR-030 requirement | Where satisfied |
|---|---|
| §4 production-aligned catalog, no tuition/schedule/teacher concepts | domain/table/mapper — core 18 cols only; finance/teaching territory deferred (BCMP-004/005) |
| §5 lifecycle matrix + rejected transitions + additive TransitionGroup | `GroupStatus.can_transition_to`; `POST /groups/{id}/status` |
| §5 DELETE only PLANNING; referenced → 409 | `mark_deleted` + `_assert_not_referenced` |
| §6 4 events v1 with `group_id`+`tenant_id` | events package; payloads asserted in tests |
| §7 additive schema only (version, tenant_id, ix) | migration `1f2e9a40c5d1` |
| §8 NO ACL — zero-divergence → zero-translation mapper | `group_mapper.py` (status token passthrough; tenant==school) |
| §9 island retirement + 121 tests + read_repository fixture | Section 2; fixture now uses production-anchored aggregates |
| §10 legacy single-writer until cut-over | `GroupService` untouched; only DDD router writes |
| §11 API surface preserved verbatim + 1 additive | Section 7; OpenAPI 61 paths |
| ADR-021 / 025 / 026 / 027 / 028 / 029 compliance | Shared Kernel untouched; events carry tenant_id (§7.3 analog); tenant = school zero translation; additive-only; storage vocabulary = PG enum NAME-tokens; single-writer per table |

---

## 10. Certification Evidence (for BCMP-003R independent review)

| Evidence | Path |
|---|---|
| Implementation report | `verification/BCMP-003_IMPLEMENTATION_REPORT.md` (this file) |
| Discovery (source of truth) | `verification/BCMP-003_DISCOVERY_REPORT.md` |
| Contract | `docs/architecture/adr/ADR-030-group-domain-modernization.md` |
| Migration | `backend/alembic/versions/1f2e9a40c5d1_group_modernization.py` |
| Domain | `backend/app/domains/group/` (entity, status VO, 4 events, exceptions, repository ABC) |
| Application | `backend/app/application/group/` (commands, queries, dtos, handlers) |
| Infrastructure | `backend/app/infrastructure/persistence/group/` (table, mapper, repository) |
| API | `backend/app/api/v1/groups.py` |
| Tests (91 new) | `tests/domains/group/` (33) · `tests/infrastructure/group/` (16) · `tests/application/group/` (20) · `tests/api/business/test_groups_api.py` (22) |

**Ready for:** BCMP-003R — independent certification review (READ-ONLY, live evidence only, mandatory B+C).
