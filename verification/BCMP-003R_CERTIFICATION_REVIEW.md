# BCMP-003R — Independent Certification Review (Group Domain Modernization)

| | |
|---|---|
| **Review** | BCMP-003R (independent certification review — READ-ONLY) |
| **Subject** | BCMP-003 implementation (commit `78c854a`) |
| **Contract under review** | ADR-030 (APPROVED, FROZEN — `docs/architecture/adr/ADR-030-group-domain-modernization.md`) |
| **Method** | Execution Standard §R: READ-ONLY, live evidence only, **trust nothing** — implementation report NOT trusted; every claim re-verified from committed source + re-executed gates |
| **Reviewer independence** | No files under review were authored during this review; zero source/test/docs modifications (only this report created) |
| **Date** | 2026-08-02 |
| **Verdict** | ✅ **PASS — ZERO FINDINGS** (0 CRITICAL / 0 HIGH / 0 MEDIUM / 0 LOW) — 3 INFO observations (non-blocking) |

---

## 1. Scope & Evidence Sources

All evidence re-collected live from the committed tree (`78c854a`, working tree clean, 0 entries):

- Domain: `backend/app/domains/group/` (entity, status VO, 4 events, exceptions, repository ABC)
- Application: `backend/app/application/group/` (commands, queries, dtos, handlers)
- Infrastructure: `backend/app/infrastructure/persistence/group/` (table, mapper, repository)
- API: `backend/app/api/v1/groups.py`
- Migration: `backend/alembic/versions/1f2e9a40c5d1_group_modernization.py`
- Live Postgres (`localhost:5433/edunova`) — column inventory, enum, index, backfill, row preservation
- Re-executed gates (Section 6) — every gate re-run during this review, not cited from the implementation report

---

## 2. Contract Fidelity — ADR-030 §4 (Domain Catalog)

| ADR-030 requirement | Live verification | Verdict |
|---|---|---|
| Aggregate 1:1 with production `groups` table | `Group` dataclass fields = 18 columns exactly (entity `group.py`; table `group_table.py` mirrors live PG inventory — verified against `information_schema`) | ✅ |
| `tenant_id` = `school_id` zero translation | `group_to_row()` writes both from aggregate tenant ("school_id IS tenant_id; single writer ⇒ no drift"); live PG: 0 rows with `tenant_id <> school_id` | ✅ |
| `GroupCode` VO ≤20 chars | schema `GroupBase.code: str = Field(max_length=20)`; table `String(20)` | ✅ |
| min ≤ max invariant | `Group._validate_capacity` → `InvalidGroupConfigurationError` at create + apply_update | ✅ |
| Status enum = exact PG name-tokens | `GroupStatus` members: PLANNING/OPEN/ACTIVE/PAUSED/COMPLETED/ARCHIVED; live PG `enum_range(NULL::groupstatus)` identical | ✅ |
| `is_active` stored, no derived semantics | plain bool attribute, passthrough; no computed behavior anywhere (grep verified) | ✅ |
| `version` ConcurrencyToken | additive column, mapper restores both `_version` and `_base_version`; API exposes `version` | ✅ |
| No invented concepts (occupancy/tuition/schedule/teacher) | zero such fields/events in the rebuilt package (grep for history/assignment/price/schedule = 0) | ✅ |
| Same-tenant refs + level↔program invariant | `_ReferenceValidator.validate()` — subject/program/level same-tenant + `level.program_id == program_id` (legacy `_validate_relationships` parity) | ✅ |
| No new DB unique index | only `uq_group_code_per_school` (pre-existing); migration adds none | ✅ |

## 3. Contract Fidelity — ADR-030 §5 (Lifecycle) & §6 (Events)

**Transition matrix** (verified from `GroupStatus.can_transition_to` + `Group.transition` + 33 domain tests + 22 API tests):

| From \ To | OPEN | ACTIVE | PAUSED | COMPLETED | ARCHIVED |
|---|---|---|---|---|---|
| PLANNING | ✅ | ❌ | ❌ | ❌ | ❌ |
| OPEN | ❌ | ✅ | ❌ | ✅ | ❌ |
| ACTIVE | ❌ | ❌ | ✅ | ✅ | ❌ |
| PAUSED | ❌ | ✅ | ❌ | ✅ | ❌ |
| COMPLETED | ❌ | ❌ | ❌ | ❌ | ✅ |
| ARCHIVED | ❌ terminal | ❌ | ❌ | ❌ | ❌ |

- Rejected transitions (backwards jumps, self-transitions, ARCHIVED→*, COMPLETED→* except ARCHIVED) → `InvalidGroupStateError` → 422 ✅
- `DELETE` only in PLANNING (`mark_deleted`) → else 422; referenced → `ConflictError` → 409 ✅
- PUT parity: `status` preserved in `GroupUpdate` and routed through `transition()` (matrix-gated) ✅
- COMPLETED/ARCHIVED reject detail updates (`_assert_not_terminal_for_write`) ✅
- API lifecycle proof: `test_full_lifecycle_flow` exercises PLANNING→OPEN→ACTIVE→PAUSED→ACTIVE→COMPLETED→ARCHIVED end-to-end (all 200) then ARCHIVED→OPEN (422) ✅

**Events** (all 4 verified in `events/` + payload assertions in domain tests):

| Event | Publisher | Payload (live) | tenant_id | group_id |
|---|---|---|---|---|
| `GroupCreated` | `Group.create` | group_id, tenant_id, subject_id, program_id, level_id, code, name, branch, min/max_capacity, status | ✅ | ✅ |
| `GroupUpdated` | `Group.apply_update` | group_id, tenant_id, changed {field: (old, new)} | ✅ | ✅ |
| `GroupStatusChanged` | `Group.transition` | group_id, tenant_id, old_status, new_status | ✅ | ✅ |
| `GroupDeleted` | delete flow | group_id, tenant_id | ✅ | ✅ |

- No per-transition event proliferation, no out-of-BC events (finance/teaching) ✅ (§6)
- Zero subscribers in-tree (grep over `app/` for event consumption = none) ✅
- Events published **after** commit (publish_many after uow.commit in all 4 command handlers); failed remove (409) never publishes (publish unreached) ✅

## 4. Contract Fidelity — ADR-030 §7 (Persistence) & §8 (ACL)

**Migration `1f2e9a40c5d1`** (re-verified by full sqlite roundtrip during this review):

| Change | Type | Verified |
|---|---|---|
| `groups.version` INTEGER NOT NULL server_default '1' | ADD | roundtrip: 18 cols after upgrade |
| `groups.tenant_id` STRING(36) NOT NULL server_default '' + backfill `UPDATE ... SET tenant_id = school_id` | ADD | live PG: 0 NULL/empty, 0 `<> school_id` |
| `ix_groups_tenant_id` | ADD INDEX | live PG `pg_indexes` ✅ |
| nothing else (no drops/renames/enum changes/new constraints) | — | downgrade drops exactly index + 2 columns → 16 cols; enum untouched |

- Chain: `ff5db1e83255 → b7e5c2a94d31 → 9c4a7e2f6b10 → d3e8b5f1a902 → 1f2e9a40c5d1`; single head; dev `alembic current` == head ✅
- Legacy `app/models/group.py` retained additively (`tenant_id` + `version` columns, relationships intact — enrollment/learning_session consumers verified importing) ✅ (§11)
- Legacy `GroupService` retained, untouched (`git show HEAD --stat` = 0 changes under `app/services/`) — single-writer rule: only the DDD router writes `groups` via the new repo ✅
- **NO ACL** (§8): grep of `app/domains/group/` + `app/infrastructure/persistence/group/` = zero ACL code; mapper is identity-mapping (status token passthrough, tenant==school) — zero translation, not translation ✅

## 5. Contract Fidelity — ADR-030 §9 (Island Retirement)

| Layer | Required | Live verification (committed HEAD) |
|---|---|---|
| `app/domains/group/` island (9 events, PLANNED vocab, no tenant) | RETIRE | rebuilt package = 15 files, production-anchored; island-only files (capacity_history_entry, schedule_assignment, teacher_assignment, tuition_history_entry, group_activated/closed/name_edited/merge_recommended/schedule_assigned/teacher_assigned/tuition_adjusted) = **0** at HEAD |
| `app/application/group/` island (14 handlers) | RETIRE | rebuilt = 5 files (commands/dtos/handlers/queries/`__init__`) |
| `app/infrastructure/persistence/group/` island (4 fictional history tables) | RETIRE | rebuilt = 3 files (table/mapper/repo); live PG has no history tables |
| `app/domains/academic/group/` | RETIRE | **0 files** at HEAD |
| 121 island tests | RETIRE | 3 test files at same paths now hold 69 new tests (33+16+20); old island test names gone; framework/registry deltas reconciled (§8 below) |
| `test_read_repository.py` fixture | REWRITE | imports `Enrollment`/`Lesson` (production-anchored); zero `AcademicGroup` references; 73 → 65 tests |
| Island exports in `app/application/__init__.py` | CLEAN | zero `group` references in `app/application/__init__.py` |

## 6. Gates Re-Executed (live, during this review)

| Gate | Command | Result |
|---|---|---|
| Full regression | `pytest tests/` | **2,423 passed**, 0 failed, 0 skipped |
| New-suite counts | collect per suite | 33 domain / 16 infra / 20 app / 22 API = 91 |
| Lint | `ruff check app/` | All checks passed |
| Types | `mypy app` | Success: no issues (659 source files) |
| Compile | `compileall app tests` | OK |
| Mappers | `configure_mappers()` | OK |
| Alembic | `heads` / `current` | single head `1f2e9a40c5d1` == dev current |
| Roundtrip | sqlite upgrade→downgrade→upgrade | 18 → 16 → 18 cols; additive-only |
| OpenAPI | `app.openapi()` | **61 paths** = 60 baseline + `POST /groups/{group_id}/status` only |
| Live PG | column/enum/index/backfill inventory | 18 cols; enum exact; `ix_groups_tenant_id`; 2 production rows preserved, tenant mirrors school |
| Domain freeze | `git show HEAD --stat` for `app/domains/shared/` | zero changes (only `tests/domains/shared/test_read_repository.py` — the ratified fixture rewrite) |
| Legacy consumers | import check | `attendance_service`, `billing_service`, `enrollment_repository`, `models.group` import clean |
| Commit-per-sprint | `git status` | clean tree; single BCMP-003 commit `78c854a` |

## 7. API Contract Verification (live)

| Endpoint | Permission | Tenant | Error map | Verified |
|---|---|---|---|---|
| `GET /groups` | `groups.view` | scoped list | — | ✅ + API test |
| `GET /groups/{id}` | `groups.view` | 403 cross-tenant probe | 404 | ✅ + API test |
| `POST /groups` | `groups.create` | tenant from token; refs same-tenant | 400/409/422 | ✅ + API test |
| `PUT /groups/{id}` | `groups.update` | 403 probe | 404/409/422/400 | ✅ + API test |
| `POST /groups/{id}/status` (additive) | `groups.update` | 403 probe | 404/422 | ✅ + API test |
| `DELETE /groups/{id}` | `groups.delete` | 403 probe | 404/422/409 | ✅ + API test |

- Error mapping: NOT_FOUND→404, CONFLICT→409 (duplicate code, version clash, referenced delete), INVALID_STATE→422 (rejected transitions, capacity, non-PLANNING delete), VALIDATION→400 (refs/level↔program) — verified from router + 22 API tests ✅
- Optimistic concurrency: API test asserts `version` 1 → 2 → 3 across successive PUTs (proves mapper restores `_version`, base-version WHERE guard advances) ✅
- Status vocabulary: responses use uppercase name-tokens (`"PLANNING"`) — ratified deviation consistent with BCMP-002 precedent ✅
- Legacy surface: 5 URLs + methods identical; only additive change is the status endpoint (OpenAPI diff = 1 path) ✅
- Bogus status tokens rejected at Pydantic schema level (422) on both PUT and POST /status — uniform, no route-dependent behavior ✅

## 8. Test Baseline Reconciliation (G5) — independently re-derived

```
2,423 passed = 2,496 (BCMP-002AR certified baseline)
             − 121  (island tests: 70 domain + 33 app + 18 infra — pre-collect verified via stash)
             −   8  (read_repository: 73 → 65)
             −  35  (framework parametrization: 50 island domain sources → 15 new files)
             +  91  (new suites: 33 + 16 + 20 + 22)
```

Every term re-verified this review: pre-sprint per-suite collects (70/33/18/73) from the stashed tree, post-sprint collects (33/16/20/22/65), full-suite collects (2,522 pre incl. untracked-sprint files → 2,423 post) — arithmetic exact.

## 9. Findings

| # | Severity | Finding | Disposition |
|---|---|---|---|
| — | — | **None** | zero findings across all severity levels |

## 10. Observations (INFO — non-blocking, no action required for certification)

| # | Observation | Detail |
|---|---|---|
| O-1 | `app/application/__init__.py` does not re-export the new group package | BCMP-002 exports `enrollment` there (line 108); the group package self-exports via its own `__init__.py` and the router imports directly (works). ADR-030 §9 required *removing* island exports only. Cosmetic asymmetry vs enrollment precedent; future consistency nicety. |
| O-2 | `is_active` is mutable via `UpdateGroup` | ADR-030 §5 lists UpdateGroup details as name/branch/capacity/code/refs; `is_active` lives in `_MUTABLE_DETAILS` as **legacy-PUT parity** (the pre-existing `GroupUpdate` schema always carried it). §4 defines it as a "stored legacy-parity attribute" — consistent, no derived semantics. Documented for future review, not a deviation. |
| O-3 | Handler-level token-error mapping asymmetry (unreachable) | `UpdateGroupHandler` maps invalid enum token → VALIDATION/400; `TransitionGroupHandler` → INVALID_STATE/422. Both paths are **unreachable via API** — Pydantic rejects bogus tokens at the schema layer with 422 on both endpoints (verified live). Theoretical only. |

## 11. Verdict

**✅ PASS — BCMP-003 CERTIFIED (independent review).**

- ADR-030 contract implemented **exactly**: catalog, lifecycle matrix, 4 events, additive migration, NO ACL, island retirement — every clause re-verified from live source, zero deviations requiring amendment (A1 precedent not triggered).
- All 8 gates re-executed green during this review; 2,423 tests; live-PG smoke; OpenAPI 61 (60+1); single alembic head; Shared Kernel untouched; legacy consumers healthy.
- Zero findings → **no corrective sprint (BCMP-003A) required**; OGR-001 satisfied by this review itself.
- Read-only discipline held: only this report created; working tree otherwise clean (0 entries).

**Next per roadmap:** commit this review (commit-per-sprint) → proceed to BCMP-004 (Program B greenfield) / revisit R-7 adjacent islands per ADR-030 §2.
