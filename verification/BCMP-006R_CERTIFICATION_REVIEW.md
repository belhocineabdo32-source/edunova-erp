# BCMP-006R — Independent Certification Review

| | |
|---|---|
| **Sprint** | BCMP-006R — Independent Certification Review (READ-ONLY) |
| **Program** | Business Context Modernization |
| **Business context** | Admission |
| **Status** | INDEPENDENT REVIEW |
| **Architecture baseline** | LOCKED |
| **Prerequisites** | ADR-033 · BCMP-006 Implementation · BCMP Execution Standard |
| **Reviewer discipline** | Trust nothing. Every statement verified from live source, live PostgreSQL, alembic, OpenAPI, runtime, re-run tests, git history. Zero implementation, zero fixes, zero commits made during review. |
| **Date** | 2026-08-03 |

---

## 1. Executive Summary

BCMP-006 (Admission BC — B greenfield per ADR-033) was re-verified end-to-end from
live evidence. **The implementation is functionally, schema-wise, authorization-wise,
and quality-gate-wise compliant with ADR-033.** Every quality gate claimed in the
Implementation Report was re-run and reproduced exactly (2,279 tests, 11-site ruff
baseline, 641-file mypy, compileall, configure_mappers, single alembic head, OpenAPI
66 paths, live-PG migration roundtrip + repository smoke on throwaway databases, the
certified 2,361-test baseline re-collected from git commit `5515a86`).

**However, the independent review found evidence-backed deviations from ADR-033
§13/§14, all static/doc-level with zero runtime impact:**

1. **F1 (MEDIUM) — Incomplete island-export retirement.** `app/application/__init__.py`
   still carries **6 dead island export tokens** in `__all__`
   (`DeclineRegistrationCommand`), `DeclineRegistrationHandler`), `DeferRegistrationCommand`),
   `DeferRegistrationHandler`), `ScheduleContactCommand`), `ScheduleContactHandler`) —
   lines 148–151 and 221–222 of the current working tree. These are (a) forbidden
   vocabulary per ADR-033 §13 (`Defer`, `Decline`, `ScheduleContact` as admission
   commands are explicitly rejected), (b) unimportable dead tokens (the import block
   was removed; `from app.application import *` raises AttributeError), and (c) the
   implementation report §9 + HANDOFF §7 + CHANGELOG claim **"0 admission tokens
   remain"** — verified false. ADR-033 §14 matrix item "island exports in
   `app/application/__init__.py` — CLEAN" is therefore **not fully executed**.
2. **F2 (LOW, docs):** `PROJECT_STATUS.yaml` `domains.admission` block (pre-existing at
   HEAD, untouched by BCMP-006) still lists `entities: [Person]` — forbidden vocabulary
   per ADR-033 §13 — and `status: FULLY_IMPLEMENTED` from the island era.
3. **F3 (INFO, ADR-internal count):** ADR-033 §16 roadmap/exit criteria say
   "OpenAPI **61 → 67** paths"; the ratified endpoint set (6 endpoints on 5 path
   groups) yields **66** live paths — the implementation, report, PROJECT_STATUS,
   HANDOFF, CHANGELOG all consistently say 66, and the review mission brief also says
   "verify 66 paths". No surface deviation; the ADR's number is an internal count error.

**Final verdict: PASS WITH FINDINGS.** BCMP-006 requires a small findings-only
corrective sprint (BCMP-006A) before Stage-7 commit. The runtime, schema, tenant,
authorization, and API contracts are fully certified below; nothing blocks BCMP-007
Discovery after the corrective closes.

---

## 2. ADR-033 Compliance Matrix

| ADR-033 section | Contract | Live verification | Verdict |
|---|---|---|---|
| §1/§2 Discovery (R-1…R-7) | island retired; tenant-by-construction; FK identity; validators → 404 | Verified: `tenant_id` NOT NULL on both tables at creation (migration + core tables); program/level/student same-tenant probes → 404; level↔program pairing → 422 | ✅ |
| §4 Canonical ownership | Admission owns `admission_requests`/`admission_notes`; Program/Level/Student/Enrollment/Identity reference-only; no copies, no snapshots | Verified: zero `code`/`name` snapshot columns on admission tables; no writes into `students`/`enrollments`/`programs`/`levels` from any admission package (grep + code trace) | ✅ |
| §5 Catalog | AdmissionRequest aggregate (15 cols) + AdmissionNote leaf (6 cols); applicant/guardian embedded VOs; program/level NOT NULL FK anchors; student_id nullable | Verified against `admission_requests_table.py`/`admission_notes_table.py`/migration + live-PG `information_schema`; `version` defaults `'1'`; status default `'NEW'::admissionstatus` | ✅ |
| §5.4 Invariants | reference validator 404; lifecycle 409→400; tenant isolation; content ≤2000 | `_AdmissionReferenceValidator` verified; `InvalidAdmissionStateError`→VALIDATION→400; note bounds in entity; tenant scoping in repos | ✅ |
| §5.5 Delete rules | request remove() guarded by raw COUNT on notes → ConflictError → 409; leaf delete ok; DDD never cascades | Re-run live on PG (throwaway): referenced remove → ConflictError; leaf delete OK | ✅ |
| §6 Tenancy & authorization | tenant-by-construction; repos `_scoped()`; unscoped writes refuse; `admission.view/create/cancel/enroll` seeded + enforced | All 6 endpoints `require_permission`-gated; `get_current_tenant` carries `tenant_id`; repos refuse unscoped writes (verified); seeds in `scripts/seed_identity_roles.py` (School Admin + super_admin informational) | ✅ |
| §7 Lifecycle | NEW→ENROLLED (terminal, only on confirmed intake) / NEW→CANCELLED (terminal); pipeline states rejected | `AdmissionStatus` = exactly NEW/ENROLLED/CANCELLED with `_valid_transitions`; terminal rejection tests pass; no pipeline states/commands/events in tree | ✅ |
| §8 Enrollment Contract | No dead ENROLLED; EnrollmentRequested post-commit; never writes enrollments/students | `RequestEnrollmentHandler` verified: same-tenant probe on enrollment (404), student/program/level parity (422), transition; event post-commit; no enrollment writes | ✅ |
| §9 Program/Level contract | Identity-only; same-tenant 404; parity check; no duplicated vocabulary | FK identity + validator parity 404 + pairing 422 verified | ✅ |
| §10 Events | 3 events v1 with tenant_id + admission_id + program_id + level_id (+student/enrollment) | `AdmissionRequestCreated`/`AdmissionRequestCancelled`/`EnrollmentRequested` verified payloads; only 3 event files | ✅ |
| §11 Persistence | greenfield migration; 2 tables + enum + 4 FKs + 3 indexes; NO `admission_contact_attempts`; full downgrade; version guard | Migration re-run live on PG (throwaway DB «edunova_bcmp006r_review»): upgrade→inspect (15+6 cols, 3 indexes, 4 FKs, enum members NEW/ENROLLED/CANCELLED, defaults) → downgrade (0 tables, 0 type) → upgrade (current==head); FK enforcement live-probed | ✅ |
| §12 ACL | **No ACL — justified** | Greenfield: no legacy surface; only cross-BC touchpoint is the enrollment intake executed via the Enrollment BC's own surface — confirmed no adapter/ACL code | ✅ |
| §13 Vocabulary freeze | approved-only terms; forbidden terms never | **❌ FAIL (F1)** — see Findings. Also stale `Person` entry in `PROJECT_STATUS` (F2) | ❌ |
| §14 Island retirement | 37 py files + 153 tests + read_repository row + framework re-add | Verified: HEAD island = 37 py files; island tests at HEAD = 153 (105/33/15); read_repository row −1/+2 (+4 net); framework −29/+19. **But 6 export tokens remain** (F1) | ❌ partial |
| §15 Baseline reconciliation | 2,361 − 153 − 1 + F + N (N ≥ 56) | 2,361 collected at commit `5515a86` (throwaway worktree); 2,279 collected live = 2,175 + 27 + 77; **N=77 ≥ 56** ✓ | ✅ |
| §16 Roadmap | 006 → 006R → 006A (if findings) | This review. | — |
| §17 Compliance (ADR-021/024/025/026/027/028/029/030/031/032) | per contracts | ADR-021 bounded exception (zero `domains/shared` changes — verified diff); ADR-024 typed ids (AdmissionRequestId/AdmissionNoteId local subclasses); ADR-027 tenant on all tables/migrations ± every event; ADR-028 B-greenfield executed additive-only; ADR-029 event pattern; ADR-030/031/032 precedents (19-state rejection, FK anchors, retirement mechanics) | ✅ |

---

## 3. Runtime Matrix — Endpoint Trace

| Endpoint | Method | Gate | Auth | Tenant Resolution | Validators → HTTP | Handler → UoW → Repo → Aggregate | Verified |
|---|---|---|---|---|---|---|---|
| `/admission-requests` | GET | `admission.view` | 401/403 | `get_current_tenant` → tenant_id | — | `ListAdmissionRequestsHandler` → `list_by_tenant(tenant_id)` (created_at desc) | ✅ |
| `/admission-requests` | POST | `admission.create` | 401/403 | cmd.tenant_id = ICurrentUser | `_AdmissionReferenceValidator`: program/level same-tenant → 404; level↔program → 422; student same-tenant → 404 | `CreateAdmissionRequestHandler` → `SessionUnitOfWork.commit()` then `publish_many` (post-commit, no phantom) | ✅ |
| `/admission-requests/{id}` | GET | `admission.view` | 401/403 | tenant_id | **ID-008A ownership probe** → foreign 403, missing 404 | `GetAdmissionRequestByIdHandler` 404 parity | ✅ |
| `/admission-requests/{id}/cancel` | POST | `admission.cancel` | 401/403 | cmd.tenant_id | requested by tenant only (foreign 404 — mutating-command precedent) | `request.cancel()` NEW→CANCELLED, version-guarded update, event post-commit | ✅ |
| `/admission-requests/{id}/enroll` | POST | `admission.enroll` | 401/403 | cmd.tenant_id | enrollment same-tenant 404; student/program/level parity 422; request tenant 404 | `RequestEnrollmentHandler`: probe enrollment (frozen reader) → resolve student → `request_enrollment` NEW→ENROLLED (terminal) + `EnrollmentRequested` post-commit | ✅ |
| `/admission-requests/{id}/notes` | POST | `admission.create` | 401/403 | cmd.tenant_id | requested tenant 404; content ≤ 2000 | `AddAdmissionNoteHandler`: content bound, leaf add, no status change, no event | ✅ |

- Error map (verified in `_fail` + `_run_command`): NOT_FOUND→404 · INVALID_STATE→422 · VALIDATION→400 · CONFLICT→409 (ConflictError) · else 500.
- **Admission never writes** `students`, `enrollments`, `programs`, `levels` — verified by code path trace and grep (admission packages issue INSERT/UPDATE/DELETE only against `admission_requests`/`admission_notes`).
- Zero legacy admission imports in runtime: the only imports of `app.domains.admission.*` are the new admission packages themselves + the new router/schemas; no other module references the (deleted) island modules.
- UnitOfWork: every handler constructs `SessionUnitOfWork(session)`; repositories are commit-free (no commit/rollback in `admission_request_repository.py`/`admission_note_repository.py`).

---

## 4. Repository Matrix

| Requirement | `SqlAlchemyAdmissionRequestRepository` | `SqlAlchemyAdmissionNoteRepository` |
|---|---|---|
| Tenant-scoped reads (`_scoped()`) | ✅ get_by_id/exists/list_by_tenant | ✅ get_by_id/list_by_request (tenant+parent) |
| Unscoped writes refused | ✅ `add`/`update`/`remove` raise ValueError if `tenant_id is None` | ✅ `add`/`remove` refuse |
| Version guard UPDATE → ConflictError → 409 | ✅ `WHERE id AND version = _base_version`; rowcount 0 → ConflictError; success advances `_base_version` (live-PG tested) | N/A — leaf has no version column (ADR-033 §11) — verified no version column in migration + PG |
| Delete guard | ✅ raw COUNT on `admission_notes.admission_request_id` (conservative unscoped, BCMP-003 O-3 precedent) → ConflictError → 409; DDD never cascades (live-PG tested) | leaf — empty reference inventory, delete-safe (tested) |
| Commit-free / rollback-free | ✅ (grep: none) | ✅ |
| Zero translation mappers | ✅ `tenant_id` verbatim; status name-token; restore `_version`+`_base_version` (test `test_mapper_restores_version_and_base_version` passes) | ✅ `tenant_id` verbatim; `created_by` pass-through |
| Core tables mirror shapes | ✅ `PgEnum(..., create_type=False)` — type created by migration (PG), VARCHAR on sqlite (both verified) | ✅ |
| No unscoped writes | ✅ covered by tests + live smoke | ✅ |

Also verified for the **task-reviewed table pair**: `tenant_id` NOT NULL present on both (PG `information_schema`), `version` INTEGER NOT NULL default 1 on requests only; `admission_notes` has no version.

---

## 5. Migration Review (re-run)

Environment: alembic config (PG dev URL + override), throwaway DBs, never the real dev DB.

| Check | Result |
|---|---|
| Single head | ✅ `a4e8c2f9b1d6 (head)` — linear chain: ff5db1e83255 → b7e5c2a94d31 → 9c4a7e2f6b10 → d3e8b5f1a902 → 1f2e9a40c5d1 → 6c3e8f2a91b4 → 7b1e5d9c2a83 → **a4e8c2f9b1d6** |
| down_revision | ✅ `7b1e5d9c2a83` (BCMP-005) |
| upgrade → inspect | ✅ `admission_requests` (15 cols: id, tenant_id NN, first/last NN, email/phone N, guardian_phone N, program_id NN, level_id NN, student_id N, status NN, version NN, created/updated) · `admission_notes` (6 cols, no version) |
| enum `admissionstatus` | ✅ members NEW/ENROLLED/CANCELLED; status default `'NEW'::admissionstatus`; version default 1 (PG `information_schema.column_default`) |
| FKs | ✅ `fk_admission_requests_program_id → programs.id`, `fk_admission_requests_level_id → levels.id`, `fk_admission_requests_student_id → students.id`, `fk_admission_notes_admission_request_id → admission_requests.id ON DELETE CASCADE` (PG-only — sqlite skip precedent respected) |
| Indexes | ✅ `ix_admission_requests_tenant_id`, `ix_admission_notes_tenant_id`, `ix_admission_notes_admission_request_id` |
| FK live enforcement | ✅ unanchored `program_id` insert → `ForeignKeyViolation` (live PG, probe executed) |
| downgrade | ✅ back to `7b1e5d9c2a83`, 0 admission tables, 0 `admissionstatus` type |
| re-upgrade | ✅ `current == head` (same revision/main) |
| sqlite chain | ✅ upgrade → downgrade → upgrade on throwaway file DB (also covered by passing `test_identity_migration`) |
| Real dev DB untouched | ✅ `alembic current` = `7b1e5d9c2a83`; no admission tables among 29 public PG tables |

---

## 6. Authorization Matrix (re-verified)

| Code | Seeded | Enforced code-level | Endpoint(s) | 401 | 403 missing permission | tenant 403 / 404 |
|---|---|---|---|---|---|---|
| `admission.view` | ✅ School Admin + super_admin (informational) | ✅ | GET /admission-requests, GET /{id} | ✅ | ✅ (API test) | GET foreign → **403** (ID-008A probe, test passes) |
| `admission.create` | ✅ both | ✅ | POST /admission-requests, POST /notes | ✅ | ✅ | parity 404s on refs (API tests) |
| `admission.cancel` | ✅ both | ✅ | POST /{id}/cancel | ✅ | ✅ | foreign cancel → 404 (no leak, test) |
| `admission.enroll` | ✅ both | ✅ | POST /{id}/enroll | ✅ | ✅ | foreign enrollment → 404 (test) |

- `require_permission` (Identity BC, ID-008A stack) verified: evaluates `AuthorizationService.authorize` against `RequirePermission`, raises `ForbiddenHTTP` (403); super_admin bypass per BR-AUTHZ-07.
- Tenant propagation: `get_current_tenant` derives `tenant_id` from `ICurrentUser` (403 if none) → every command/query carries `tenant_id` → repository scope + handler parity checks. Verifiable in source and tests.
- No 0-permission endpoint exists (all 6 gated).

---

## 7 OPENAPI Audit

| Number | Live value | Claim | Verdict |
|---|---|---|---|
| Total paths | **66** | 66 (implementation report/HANDOFF) | ✅ |
| Admission paths | 5 groups / 6 methods: GET+POST /admission-requests, GET /{id}, POST /{id}/cancel, POST /{id}/enroll, POST /{id}/notes | 6 endpoints | ✅ exactly 6 endpoints ratified |
| Baseline | 61 paths (61 − 5 new path groups = 61 at HEAD) | verified by subtraction | ✅ |
| Schema drift | admission schemas only: `AdmissionRequestCreate/Response`, `EnrollmentConfirmationCreate`, `AdmissionNoteCreate/Response` — no version field, `school_id` mirrors tenant_id, `extra=forbid` in bodies | no unexpected schema changes | ✅ |
| Unintended paths | none missing/extra | — | ✅ |

> F3 INFO: ADR-033 §16 wrote "61 → 67" (6 endpoints ≠ 6 path groups); the implementation, all docs, and the review brief use 66 — live.

---

## 8. Quality Gates (re-run)

| Gate | Claim | **Live re-run** | Verdict |
|---|---|---|---|
| G1 pytest | 2,279 passed / 0 failed | **2,279 passed / 0 failed** (94 warnings, pre-existing) | ✅ exact |
| G2 ruff | 0 new violations (11-site frozen baseline) | **11 errors** — all in pre-existing test modules (`test_programs_api/levels_api/lessons_api/attendance_api/program_repository/concurrency_token`); zero in admission files | ✅ exact |
| G3 mypy | 641 source files clean | **"Success: no issues found in 641 source files"** | ✅ exact |
| G4 compileall | OK | exit 0 | ✅ |
| G5 configure_mappers | OK | OK (no mapper errors; admission tables intentionally not on `Base.metadata` — no legacy ORM model) | ✅ |
| G6 OpenAPI | 66 paths | 66 | ✅ |
| G7 Alembic | single head + sqlite + live-PG roundtrip | all verified (§5) | ✅ |
| G8 Live-PG smoke | insert/read/FK/delete-guard | Re-run on throwaway PG: insert+read (version 1), tenant-scope, version-guard ConflictError, delete-guard ConflictError, leaf delete, unscoped refusal — all OK (FK violation for unanchored program verified) | ✅ |

Baseline check (git history): commit `5515a86` (BCMP-005AR certification baseline) collected **2,361** tests in a throwaway worktree; working tree collects **2,279**. Delta −82 = −153 (island) − 4 (read_repository row) − 29 (framework) + 8 (read_repository re-adds) + 19 (framework for 19 new domain sources) + 77 (new admission tests: 19+23+17+18). Exact match.

---

## 9. Documentation Audit

**Versions:** PROJECT_STATUS.yaml `version: 10.42.0` · CHANGELOG `[10.42.0] — 2026-08-03` (BCMP-006 IMPLEMENTED entry) · Handoff footer v10.42.0 — all consistent.

| Claim | Live | Verdict |
|---|---|---|
| Migration ID `a4e8c2f9b1d6 bcmp006_admission_greenfield` | ✅ heads/history | ✅ |
| 2,279 passed / 0 failed | ✅ | ✅ |
| OpenAPI 66 | ✅ | ✅ |
| Island retirement numbers (37 files / 153 tests / 3 fictional tables / 9 states / 10 events) | ✅ HEAD git/ADR discovery | ✅ |
| Real dev DB untouched at `7b1e5d9c2a83` | ✅ `alembic current` | ✅ |
| "0 admission tokens remain in `app/application/__init__.py`" (HANDOFF §7 / CHANGELOG §9 / implementation report §9) | ❌ **6 tokens remain** (F1) | ❌ |
| "17 dead export tokens were stripped" | ✅ committed diff shows the import-block removal — but the → 6-token residue contradicts "0 remain" | ❌ (partial) |

---

## 10 / Findings

Every finding below is evidence-backed from live source / git; none speculative.

### F1 — MEDIUM — Incomplete island-export retirement in `backend/app/application/__init__.py`
- **Evidence:** current working tree of `backend/app/application/__init__.py` lines 148-151 and 221-222 still contain `"DeclineRegistrationCommand"`, `"DeclineRegistrationHandler"`, `"DeferRegistrationCommand"`, `"DeferRegistrationHandler"`, `"ScheduleContactCommand"`, `"ScheduleContactHandler"` in `__all__`. AST check: none of these are imported (the `from app.application.admission import …` block was deleted — preserved algorithmically), so `from app.application import *` raises `AttributeError` (verified live).
- **ADR contract:** §13 lists `Defer`, `Decline`, `ScheduleContact` (as admission commands) as **forbidden terms "may never reappear in any layer, docs"**; §14 retirement matrix item "island exports in `app/application/__init__.py` — CLEAN" is unmet.
- **Doc claims contradicted:** implementation report §9, HANDOFF §7, CHANGELOG §9 all assert "0 admission tokens remain".
- **Impact:** zero runtime (no importable symbol; zero consumers; pattern identical to the BCMP-004A F-2 dead-token finding).
- **Disposition:** BCMP-006A — delete the 6 lines (static cleanup only, no runtime change) + correct the docs claims; re-run ruff/import-star integrity.

### F-2 — LOW (docs). Stale island-era `domains.admission` block in `PROJECT_STATUS.yaml`
- **Evidence:** lines 76-80 (`status: FULLY_IMPLEMENTED`, `aggregate: AdmissionRequest`, `entities: [Person]`). Pre-existing at HEAD (`git checkout` hash verified); BCMP-006 modified the same file (IMPLEMENTED row, version 10.42.0) but did not reconcile this block. `Person` is forbidden vocabulary per ADR-033 §13.
- **Disposition:** BCMP-006A — remove the stale block/term; alignment with the new IMPLEMENTED row.

### F-3 INFO (ADR-033 roadmap arithmetic). "OpenAPI 61→67" in ADR-033 §16
- **Evidence:** ADR-033 §16 roadmap + exit criteria say "OpenAPI **67** paths"; the ratified endpoint set (6 endpoints on 5 path groups) yields **66** — matches implementation report, HANDOFF, CHANGELOG, PROJECT_STATUS, and the live OpenAPI (66). No surface deviation (endpoint set/path structure exactly per ADR).
- **Disposition:** note for a future ADR amend (documentation-only); no corrective needed for BCMP-006A outcome.
- INFO: the entire BCMP-006 working tree is **uncommitted** (49 modified/deleted + 20 untracked). Consistent with program stage-7 (commit after certification). Not a finding.

---

## Final Verdict

> # PASS WITH FINDINGS
>
> **BCMP-006 — Admission Domain Modernization — UNBLOCKED to corrective.**
>
> All functional, schema, tenant, authorization, repository, migration, cross-BC,
> OpenAPI, and quality-gate evidence PASSES against ADR-033. Exactly **F1 (MEDIUM)
> and F2 (LOW)** are ADR-033 §13/§14 documentation/static deviations (forbidden
> tokens + stale project file), with zero runtime impact and no schema-change.
> `F3` is an ADR-internal documentation count to correct, not a compliance
> deviation.

**Recommendation:**
- Proceed to **BCMP-006A** (corrective, findings-only): remove the 6 dead tokens
  (`app/application/__init__.py`), reconcile the stale `PROJECT_STATUS.yaml`
  `domains.admission` block, fix the docs claims (0-remain statements), and correct
  the OpenAPI count in ADR-033 §16 (61→66).
- After BCMP-006A + focused review (BCMP-006AR) passes: **BCMP-006 CERTIFIED** →
  stage-7 commit of the BCMP-006 implementation → **BCMP-007 Phase 0 Discovery** for
  the next business context.

No implementation, no fixes, no commits were made by this review. All verification
artifacts (throwaway PG databases, scratch scripts) were dropped/removed after use;
the real `edunova` dev database was never modified (still `7b1e5d9c2a83`).