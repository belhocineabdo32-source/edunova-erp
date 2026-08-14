# Teaching Event Contract v2 — Implementation Report (tenant_id)

| | |
|---|---|
| **Act** | Authorized implementation — Teaching Event Contract v1 → v2 (`tenant_id` on the 3 integration events only) |
| **Authorization** | `verification/EDUNOVA_V1_TEACHING_EVENT_CONTRACT_V2_AUTHORIZATION_PACKAGE.md` (FINAL GATE: READY FOR BOARD AUTHORIZATION); governance resolution `verification/EDUNOVA_V1_EVENT_VERSIONING_GOVERNANCE_RESOLUTION.md` (RESOLVED — INDEPENDENT VERSIONING) |
| **Scope** | Add `tenant_id` to `UnitCompleted`, `LevelMidpoint`, `LevelCompleted`; `event_version` 1 → 2; application-layer enrichment; no other change |
| **Repository** | `C:\Users\abdos\OneDrive\Desktop\EduNova\edunova-erp` @ HEAD `fbc6dde` (branch `chore/tech-003-repository-hygiene`) |
| **Date** | 2026-08-12 |
| **BCMP** | None (no BCMP-016; BCMP-013 Scheduling remains NOT AUTHORIZED) |
| **ADR** | None created |
| **Release version** | Unchanged (event versioning and release SemVer are independent dimensions — governance resolution §9) |

---

## 1. Governance Chain (verified, not assumed)

1. `verification/EDUNOVA_V1_TEACHING_GAP_CLOSURE_AUDIT.md` — Teaching gap closure audit (0 BLOCKERS; 4 FIX; 3 PRE-SCHEDULING; S-3 = event freeze).
2. `verification/EDUNOVA_V1_TEACHING_CONTRACT_RATIFICATION.md` — decision pack; P/D-4 = `tenant_id` in integration events; **NOT READY** (P/D items pending Board).
3. `verification/EDUNOVA_V1_TEACHING_BOARD_DECISION_PACK.md` — dockets P/D-1…P/D-5; recommendations; Board status UNKNOWN.
4. `verification/EDUNOVA_V1_TEACHING_EVENT_CONTRACT_V2_AUTHORIZATION_PACKAGE.md` — narrow authorization package; **READY FOR BOARD AUTHORIZATION**; exact scope §11; non-scope §12.
5. `verification/EDUNOVA_V1_EVENT_VERSIONING_GOVERNANCE_RESOLUTION.md` — **RESOLVED — INDEPENDENT VERSIONING**: TEACH-002 governs `event_version`; VERSIONING_POLICY.md governs release SemVer; no coupling.

**Governance status of P/D-1…P/D-5:** **USER-PROVIDED GOVERNANCE CONTEXT** — no Board ratification record exists in the repository (verified: only the three verification artifacts above reference P/D; each records UNKNOWN / BOARD DECISION REQUIRED). This act's authorization is the narrow event-contract package, self-contained on repository evidence (TEACH-002 rule + peer precedent + tenant source).

## 2. Pre-implementation Verification (section 4 of the authorization)

| Item | Verified result |
|---|---|
| Three event classes | `app/domains/teaching/events/unit_completed.py`, `level_midpoint.py`, `level_completed.py` — payload fields, no `tenant_id`, inherited `event_version=1` |
| `DomainEvent` base | `app/domains/shared/domain_event.py` — `event_version: int = 1`; no `tenant_id`; `to_dict()` serializes base metadata only |
| Application layer | `app/application/teaching/handlers.py` — `CompleteLessonHandler` is the only handler emitting integration events (via `lesson.complete()` → `_check_milestones()`); publish path = `publish_many(lesson.pull_events())` |
| `get_current_tenant` / `ICurrentUser` | `app/api/v1/identity/dependencies.py:345` — `ICurrentUser.tenant_id` (JWT claim, ADR-027), 403 when absent; every `/lessons` endpoint already resolves it |
| Attendance/Assessment peer events | `attendance_recorded.py:19`, `learning_session_created.py` (`tenant_id`), all 6 assessment events (`tenant_id`) — peer norm = subclass field, never base field |
| Teaching tests | `tests/application/teaching/test_teaching_application.py` — `FakeEventPublisher` records published events; 2 `CompleteLessonHandler` construction sites |
| TEACH-002 | `edunova-blueprint/governance/TEACHING_EVENT_CATALOG.md` — frozen 2026-07-28; §Event Versioning: added payload field = non-breaking = minor bump |
| Event construction sites | The 3 events are constructed **only** inside `lesson.py:_check_milestones` (aggregate) — no other producer (grep verified) |

**No STOP condition triggered**: baseline matched; tenant source verified; no external consumer discovered (zero `.subscribe()` in `app/`); no DB/API/migration need; no scope expansion required.

## 3. Changes Made (exact)

### 3.1 Event classes (3 files, additive)

| File | Change |
|---|---|
| `app/domains/teaching/events/unit_completed.py` | added `event_version: int = 2` and `tenant_id: str = ""` (defaulted — the aggregate constructs events without tenant; enrichment fills it at the application layer) |
| `app/domains/teaching/events/level_midpoint.py` | same |
| `app/domains/teaching/events/level_completed.py` | same |

All existing fields preserved; names/ordering/meaning unchanged; no other Teaching event touched (6 internal events remain v1, tenant-free).

### 3.2 Application layer — enrichment (1 file)

`app/application/teaching/handlers.py`:
- `_enrich_tenant(events, tenant_id)` — iterates pulled events; `dataclasses.replace(event, tenant_id=tenant_id)` **only** for the 3 integration event types; everything else passes through unchanged. Explicit per-type `isinstance` branches (mypy-safe; a tuple-typed `isinstance` does not narrow and produced a `call-arg` error — fixed during verification).
- `CompleteLessonHandler.__init__` gains `tenant_id: str` (constructor-injected from the API adapter, mirroring how `SqlAlchemyLessonRepository` receives its tenant).
- Publish path: `publish_many(_enrich_tenant(lesson.pull_events(), self._tenant_id))` — enrichment strictly between `pull_events()` and `publish_many()` (post-commit, pre-publish).

### 3.3 API adapter (1 file)

`app/api/v1/lessons.py` — `complete_lesson` endpoint passes `tenant_id=tenant_id` (already resolved via `Depends(get_current_tenant)`) into `CompleteLessonHandler`.

### 3.4 Aggregate / domain

**Untouched.** No tenant logic in `Lesson`; no HTTP/JWT imports in the domain; lifecycle, milestone derivation, BR-TEA rules, event ordering unchanged.

### 3.5 Tests (1 file, additive + 2 construction updates)

`tests/application/teaching/test_teaching_application.py`:
- 2 pre-existing `CompleteLessonHandler` constructions updated to pass `tenant_id="tenant-1"` (constructor contract).
- New class `TestCompleteLessonHandlerEventContractV2` (6 tests):
  1. `UnitCompleted` is v2 with tenant_id
  2. `LevelCompleted` is v2 with tenant_id
  3. `LevelMidpoint` is v2 with tenant_id
  4. existing fields preserved (`lesson_id`, `program_code`, `level_code`, `unit_number`, `completed_at`)
  5. internal events remain v1 without `tenant_id` (`LessonCompleted.event_version == 1`, `not hasattr(..., "tenant_id")`)
  6. tenant not fabricated — exactly the authenticated value is propagated (empty/arbitrary values rejected by construction of the test: handler receives the exact tenant_id passed)

Helper `_complete_lesson` is **unannotated**, matching the file's pre-existing test-method style (the environment's mypy 2.3.0 checks annotated function bodies; the file at HEAD is mypy-clean because its methods are unannotated — verified empirically with minimal reproductions).

## 4. Verification (exact commands and results)

| Gate | Command | Result |
|---|---|---|
| Teaching-scoped tests | `pytest tests/domains/teaching/ tests/application/teaching/ tests/infrastructure/teaching/ tests/api/business/test_lessons_api.py -q` | **163 passed** (157 baseline + 6 new) |
| Full suite | `pytest tests/ -q` | **2,534 passed, 0 failed** (2,528 baseline + 6) |
| ruff (repo standard) | `ruff check app/` | All checks passed |
| mypy (repo standard) | `mypy app/` | **Success: no issues found in 627 source files** |
| mypy (changed test file) | `mypy tests/application/teaching/test_teaching_application.py` | Success: no issues found |
| compileall | `compileall -q app tests` | OK |
| configure_mappers | `configure_mappers()` | OK |
| Alembic | none executed (no migration) — chain unchanged, single head `c2a3b4c5d6e7` | n/a |
| API/OpenAPI | none executed — API contract unchanged (no router/schema edit; `LessonDTO` untouched) | n/a |

**No DB mutation, no migration, no API change, no seed change.** Dev DB untouched.

## 5. Changed Files

| File | Type |
|---|---|
| `backend/app/domains/teaching/events/unit_completed.py` | modified (additive) |
| `backend/app/domains/teaching/events/level_midpoint.py` | modified (additive) |
| `backend/app/domains/teaching/events/level_completed.py` | modified (additive) |
| `backend/app/application/teaching/handlers.py` | modified (enrichment + handler constructor) |
| `backend/app/api/v1/lessons.py` | modified (tenant_id injection) |
| `backend/tests/application/teaching/test_teaching_application.py` | modified (2 constructions + 6 new tests) |
| `PROJECT_STATUS.yaml` | modified (10.71.0; also repaired pre-existing invalid YAML indentation of the two POST-BCMP-015 HOLD lines — content verbatim) |
| `HANDOFF.md` | modified (new act entry prepended) |
| `CHANGELOG.md` | modified ([10.71.0] entry added; history preserved) |
| `verification/EDUNOVA_V1_TEACHING_EVENT_CONTRACT_V2_IMPLEMENTATION_REPORT.md` | created (this report) |

## 6. Contract Result

```
UnitCompleted / LevelMidpoint / LevelCompleted (v2):
  event_version = 2
  tenant_id      = <authenticated tenant, ICurrentUser.tenant_id>
  + all existing fields unchanged (lesson_id, program_code, level_code,
    unit_number (UnitCompleted), completed_at)
```

- The other six Teaching events: unchanged, v1, no `tenant_id`.
- `DomainEvent` base: unchanged (peer norm — tenant is a subclass field).
- Event identity (`event_id`), ordering, and emission triggers: unchanged (enrichment preserves `event_id`/`occurred_at` via `dataclasses.replace`).

## 7. Non-Scope Confirmation

NOT changed: position ownership, session ownership, completer identity, Workflow, Scheduling (BCMP-013 NOT AUTHORIZED), new aggregates/APIs/tables, DB schema, shared kernel, BCMP-016, release version, TEACH-002 document (catalog update is a **documentation follow-up** recorded for the next act — the catalog remains frozen at v1 as an artifact while code carries v2; catalog re-freeze is a governance/documentation act, not code).

## 8. Risks / Notes

- `tenant_id` field default `""` on the event classes: required so the tenant-free aggregate can construct events; the application layer always overwrites with the authenticated tenant before publish (production path has no way to emit an empty tenant — `get_current_tenant` raises 403 when absent). Documented in the event class docstrings.
- Zero consumers today (in-memory publisher, no subscribers) — the v2 payload is safe for future Assessment/Workflow consumers; catalog idempotency keys unchanged.
- Release classification of any release containing this change remains a separate release-governance act (VERSIONING_POLICY.md Major rules would apply to an integration-event contract change).
- Pre-existing YAML indentation defect in `PROJECT_STATUS.yaml` (the working tree's POST-BCMP-015 HOLD lines) was repaired to make the file parseable; line content preserved verbatim.

## 9. Next Act (recommended, not authorized here)

Documentation/governance follow-up: re-freeze TEACH-002 at v2 (catalog payload tables + version markers + new freeze date), then — per the authorization package — Board issuance of the authorization text (if not already deemed issued) and any release-classification decision. No further implementation is authorized by this report.
