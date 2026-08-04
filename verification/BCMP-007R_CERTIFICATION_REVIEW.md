# BCMP-007R — Independent Certification Review: Assessment Domain Modernization

| | |
|---|---|
| **Sprint** | BCMP-007R (Independent Certification Review — READ-ONLY) |
| **Business Context** | Assessment |
| **Governance** | ADR-034 (APPROVED — FROZEN); BCMP Execution Standard (P1–P11, G1–G8) |
| **Baseline** | Architecture baseline LOCKED |
| **Reviewed object** | BCMP-007 working tree (uncommitted — commit deferred to stage-7 per mission) |
| **Evidence boundary** | ADR-034 + live repository only (implementation report NOT used as evidence) |
| **Date** | 2026-08-04 |
| **Verdict** | **PASS WITH FINDINGS** → **BCMP-007A RECOMMENDED** |

---

## 1. Executive Summary

BCMP-007R independently re-verified the Assessment Domain Modernization
against ADR-034 (sole source of truth; the implementation report was read
only after the evidentiary work, for the documentation audit). Trust
nothing: every claim was re-derived from live source, the live OpenAPI
spec, alembic, a freshly thrown-away PostgreSQL database, and two fresh
full-suite runs.

**What passed (evidence-backed):** the runtime trace (10 endpoints →
5 ratified permissions → ICurrentUser/get_current_tenant → validators →
handlers → tenant-scoped version-guarded repository → UoW → aggregate)
is ADR-034-conformant end to end. The migration reproduces §11 exactly
on a live throwaway PG (single head, `assessmentstatus` enum, 6 FKs,
unique, 6 indexes, `'SCHEDULED'::assessmentstatus` + `version=1`
defaults, full downgrade, no `skill_results`/`assessment_type`/
`unit_number`). The lifecycle, the 6-event catalog, the vocabulary
freeze, the cross-BC reference contract, and the zero-write boundary are
all confirmed. Gates re-ran green: **2,200/0 pytest**, ruff (app clean;
tests = frozen 11-site baseline), mypy 591 files, compileall,
configure_mappers, **live-PG runtime smoke** (aggregate add/get, FK,
UNIQUE, version guard, delete guard, tenant isolation), OpenAPI **75
paths**, alembic single head. Test arithmetic verified exactly:
2,200 = 2,279 − 130 − 73 − 4 + 21 + 107.

**Findings (3, evidence-backed):**
- **F-1 (LOW)** — lifecycle violations return **400** (`VALIDATION`), while
  ADR-034 §5.5 item 5 and §16 specify **409** for
  `InvalidAssessmentStateError`; the implementation inherits the admission
  (BCMP-006) mapping — deterministic and tested, but a contract-letter
  deviation.
- **F-2 (MEDIUM)** — ADR-034 §14 requires the `read_repository` contract
  entry to be **re-added after rebuild** ("BCMP-003/004/005/006
  precedent"); every precedent BC did; BCMP-007 removed the island row
  and did not re-add (file has 0 assessment references).
- **F-3 (MEDIUM)** — the real dev DB `edunova` **is at `b5f9d3e7c1a2`**
  with the 3 assessment tables created (0 rows) — contradicting the
  report/HANDOFF/CHANGELOG/PROJECT_STATUS claim "real dev DB untouched
  (`7b1e5d9c2a83`)" (observed at BCMP-007R start, before any review-side
  upgrade command).

**INFO (historical/accuracy, closing only):** permission-count figures
"43 → 48" vs live 47 → 52 (the +5 delta and the zero-assessment-before
claims hold); `graphify-out/` tool output present untracked.

**Verdict: PASS WITH FINDINGS.** BCMP-007 is recommended **NOT**
certified until BCMP-007A resolves F-1/F-2/F-3, followed by the focused
BCMP-007AR review, stage-7 commit, then BCMP-008 Phase 0 Discovery.

---

## 2. ADR-034 Compliance Matrix

| ADR-034 section | Requirement | Verification evidence | Result |
|---|---|---|---|
| §4 Ownership | Assessment owns its 3 tables; Student/Group/Program/Level identity-only FK anchors; **no** Enrollment/Attendance/Teaching references; ambient Identity only | `grep` import classification: assessment packages import only `domains.assessment`, `domains.shared`, framework application layers, `app.repositories.*` (frozen readers), `api.v1.identity` (router). Cross-BC write scan (insert/update/delete on enrollments/attendance/programs/students/groups) = **empty** | **PASS** |
| §5.2 Assessment aggregate | tenant_id; program/level NOT NULL identity; group empty-safe; 4-state status; scheduled_date; version; **no** type/unit/student_ids column | `entities/assessment.py`: fields verbatim; roster persisted as per-student result rows; no type/unit/skill attributes (AST identifier scan clean) | **PASS** |
| §5.3 AssessmentResult | per-student child; overall_score NUMERIC(6,2)/grade VARCHAR(2)/pass_fail tokens/teacher_comments; UNIQUE(assessment_id, student_id); **no** skill/recommendation | entity + schemas + live PG constraints verified; `pass_fail` pattern `^(PASS\|FAIL)$` at schema and domain; unique verified on PG (smoke step 3) | **PASS** |
| §5.4 AssessmentNote | leaf, ≤2000, ambient created_by; **no** category/author | entity (`_CONTENT_MAX=2000`) + schema `max_length=2000`; no category/author identifiers (AST-scan clean) | **PASS** |
| §5.5 Invariants | 4 same-tenant probes → 404; lifecycle → error; unique per (assessment, student); tenant isolation | `_AssessmentReferenceValidator` probes program/level/group/student same-tenant (`school_id` compare) → NOT_FOUND; level↔program pairing → INVALID_STATE 422; tests `test_level_not_in_program_422`, 404 matrices | **PASS** (except F-1 lifecycle code) |
| §5.6 Delete rules | create guarded; Assessment guarded via raw COUNT → 409; DDD never cascades | `SqlAlchemyAssessmentRepository.remove`: raw COUNT results+notes → ConflictError → 409; DB FKs CASCADE but layer guards; smoke step 5 verified | **PASS** |
| §6 Tenancy & authz | tenant_id on every table/command/DTO/event; `_scoped()` repos; unscoped writes refuse; `assessment.view/create/update/grade/result`; **no delete**; ID-008A 403 probe | tenant-by-construction verified everywhere; unscoped `add`/`update`/`remove` raise ValueError; seed = exactly the 5 codes in 2 roles (no delete); `test_foreign_tenant_get_is_403` + mutation 404 parity | **PASS** |
| §7 Lifecycle | the 4-state machine verbatim; every edge one command; 6 queries (no ByType) | `AssessmentStatus._valid_transitions` exactly the ratified edges (SCHEDULED→IN_PROGRESS; IN_PROGRESS→{COMPLETED,SCHEDULED}; COMPLETED→{PUBLISHED,IN_PROGRESS}; PUBLISHED terminal); 8 commands + 5 queries; no `ListAssessmentsByType` (AST + module probe) | **PASS** (see F-1 code note) |
| §8 Cross-BC | identity-only; FK topology w/ parity; no enrollment/attendance/teaching | FK anchors live-verified; level↔program parity 422 live-tested; zero references to enrollment/attendance/teaching/lessons | **PASS** |
| §10 Events | exactly 6, every one with tenant_id + assessment_id + student_id + group_id + program_id + level_id; 28 dead retired | 6 dataclasses read; each carries all 6 fields (student_id/group_id empty-safe); `events/__init__.py` exports exactly 6; retired-file scan = absent | **PASS** |
| §11 Persistence | single migration `b5f9d3e7c1a2` (down `a4e8c2f9b1d6`); tables/enum/FKs/indexes/defaults; nothing else; delete+version guards; full downgrade | Migration source compared line-by-line; live-PG roundtrip re-run + introspection (see §4); core tables mirror shapes | **PASS** |
| §12 ACL | NO ACL — justified (no legacy vocabulary) | no ACL package/imports anywhere in assessment code | **PASS** |
| §13 Vocabulary freeze | approved terms only; forbidden terms absent from implementation | word scan + AST identifier scan; only docstring prose naming rejected concepts (by design) + ratified `IN_PROGRESS` | **PASS** |
| §14 Retirement | retire 82 files + 130 tests + 73 framework rows + read_repository row + export block; **re-add read_repository entry after rebuild** | 55 deletions + ~30 in-place replacements; 130 island tests gone; framework rows = 73 fewer (325→346 = +21, adjacency); export block clean (63 names, zero assessment tokens); **re-add NOT executed — F-2** | **PASS with F-2** |
| §15 Test baseline | 2,279 − 130 − 73 − 1 + F + N (N ≥ 77) | 2,200 = 2,279 − 130 − 73 − 4 + 21 + 107 (the "−4" realizes the removed row's 4 parametrized cases; the ADR's "−1" is the fixture-row semantic — empirical content equivalent; "N=107 ≥ 77" ✓) | **PASS** |
| §16 Roadmap/exit | 13 exit criteria; OpenAPI 66→76; gates G1–G8 | all criteria verified green; OpenAPI = 75 paths (reconciliation in §7); gates re-run (§8) | **PASS** (OpenAPI path-count reconciliation documented) |
| §17 ADR conformity | ADR-024 identifiers, ADR-025 SK reuse, ADR-026/027 identity, zero SK changes | `AssessmentId`/`ResultId`/`NoteId` local `Identifier` subclasses; SK imports only; zero cross-BC imports; `IReadRepository` reused | **PASS** |

---

## 3. Runtime Matrix (endpoint trace)

Traced every endpoint: **API → permission → ICurrentUser → tenant
resolution → validation → handler → repository → UoW → aggregate →**
response mapping.

| Endpoint | Permission | Tenant | Validation | Handler | Outcome |
|---|---|---|---|---|---|
| GET /assessments | `assessment.view` | ✓ | mutually-exclusive status/group/student (422) | List*.Handler → `list_by_tenant/status/group/student` | ✓ |
| POST /assessments | `assessment.create` | ✓ | refs 404; level↔program 422; roster ≥1 (schema + domain) | CreateAssessmentHandler + validator + UoW commit + post-commit event | ✓ 201 |
| GET /assessments/{id} | `assessment.view` | ✓ 403 probe (ID-008A) | — | GetAssessmentByIdHandler (tenant check → 404 parity) | ✓ |
| POST /{id}/start | `assessment.update` | ✓ | SCHEDULED only per transition map | StartAssessmentHandler | ✓ |
| POST /{id}/complete | `assessment.update` | ✓ | IN_PROGRESS only | CompleteAssessmentHandler | ✓ |
| POST /{id}/publish | `assessment.result` | ✓ | COMPLETED only (terminal) | PublishAssessmentHandler (pass/fail counts) | ✓ |
| POST /{id}/reschedule | `assessment.update` | ✓ | IN_PROGRESS only | RescheduleAssessmentHandler (re-emits AssessmentScheduled w/ date) | ✓ |
| POST /{id}/reopen | `assessment.update` | ✓ | COMPLETED only | ReopenAssessmentHandler (re-emits AssessmentStarted) | ✓ |
| POST /{id}/results | `assessment.grade` | ✓ | not PUBLISHED; roster student; PASS\|FAIL; grade ≤2 | RecordResultHandler (StudentPassed/Failed) | ✓ 201 |
| POST /{id}/notes | `assessment.update` | ✓ | content ≤2000 | AddAssessmentNoteHandler (no event) | ✓ 201 |

- **Zero legacy assessment imports**: assessment packages import no island/legacy assessment module (scan empty).
- **Zero rejected concepts**: no type dimension, no policies, no skill machinery in any runtime file (AST-verified).
- **No Enrollment/Attendance/Program/Student/Group writes**: write-scan empty; the only cross-BC touch is read-only existence probing.
- **Error map**: NOT_FOUND→404, INVALID_STATE→422, VALIDATION→400, CONFLICT→409, ownership probe→403 (ForbiddenHTTP). **F-1**: `InvalidAssessmentStateError` is routed to VALIDATION→400, not 409 (see §9).
- **UoW**: `SessionUnitOfWork(db)` per request; handler `.commit()` then post-commit `.publish_many(...)` — no phantom events; repository is commit-free/rollback-free.

---

## 4. Repository Matrix

| Property | Requirement (ADR-034 §5.6/§11) | Evidence (live source) | Result |
|---|---|---|---|
| Tenant scoped | every query/write `_scoped()` | `_scoped()` filters `assessments_table.c.tenant_id`; all list reads filtered; smoke step 6 (t2 read → None) | **PASS** |
| Unscoped writes refused | ADR-028 §9 | `add`/`update`/`remove` raise ValueError when `_tenant_id is None` | **PASS** |
| Version guarded | P4 UPDATE `WHERE version = base` → ConflictError | `update()`: `WHERE id AND version == _base_version`; rowcount 0 → ConflictError; smoke step 4 | **PASS** |
| Delete guard | raw COUNT results/notes → ConflictError → 409 | `remove()` COUNTs children → ConflictError; smoke step 5 | **PASS** |
| Commit free / rollback free | UoW owns transactions | no `.commit()`/`.rollback()` anywhere in the repository | **PASS** |
| Core tables only | no legacy models in the repo | imports only `assessment_tables` core tables + mappers | **PASS** |
| Zero translation | mapper round-trips ratified row shape | `row_to_assessment`/`assessment_to_row`; restores `_version` + `_base_version`; status name-token verbatim; tenant from aggregate | **PASS** |
| Children | aggregate owns results+notes; re-synced in the version-guarded UPDATE | `_insert_children`/delete-then-reinsert inside the same transaction; children never cascade at DDD layer | **PASS** |

---

## 5. Migration Matrix (re-run on throwaway PG `bcmp007r_roundtrip`)

Re-ran the full chain independently: `upgrade head → inspect →
downgrade a4e8c2f9b1d6 → re-upgrade head`.

| Object | ADR-034 §11 | Live PG evidence | Result |
|---|---|---|---|
| Head | single head `b5f9d3e7c1a2`, down `a4e8c2f9b1d6` | `alembic heads` = `b5f9d3e7c1a2 (head)`; current == head both passes | **PASS** |
| Enum | `assessmentstatus` (4 labels) | `information_schema.columns.udt_name = assessmentstatus`; labels SCHEDULED/IN_PROGRESS/COMPLETED/PUBLISHED | **PASS** |
| assessments | 10 cols w/ tenant NOT NULL, FKs, status default, DATE, version default 1 | 10/10 verified; `status default='SCHEDULED'::assessmentstatus`; `version default=1`; no `assessment_type`/`unit_number` | **PASS** |
| assessment_results | 10 cols; NUMERIC(6,2)/VARCHAR(2)/VARCHAR(5)/TEXT/recorded_* | 10/10 verified incl. types/nullability | **PASS** |
| assessment_notes | 6 cols; VARCHAR(2000) content; created_by/at | 6/6 verified | **PASS** |
| FKs | 6 (program/level/group; student; assessment×2 CASCADE) | 6/6 live; CASCADE on the two assessment_id FKs; ondelete None on anchors | **PASS** |
| Unique | uq_assessment_result_per_student | present on assessment_results (assessment_id, student_id), backs its own index | **PASS** |
| Indexes | 6 (tenant×3, assessment_id×2, student_id×1) | 6/6 present | **PASS** |
| NOT created | skill_results; fabricated tables/columns | absent (pg_tables/to_regclass) | **PASS** |
| Downgrade | full reverse | tables + enum gone at `a4e8c2f9b1d6`; re-upgrade lands head | **PASS** |

Live-PG runtime smoke (throwaway `bcmp007r_smoke`, dropped): aggregate
add/get with roster=2 + group; FK enforcement (unanchored program);
UNIQUE(assessment_id, student_id); version guard → ConflictError; delete
guard → ConflictError; tenant isolation. **All OK.**

---

## 6. Authorization Matrix

| Requirement | Evidence | Result |
|---|---|---|
| `assessment.view` (all reads) | GET /assessments + GET /{id} + list filters | **PASS** |
| `assessment.create` | POST /assessments | **PASS** |
| `assessment.update` (start/complete/reschedule/reopen/notes) | 5 endpoints | **PASS** |
| `assessment.grade` (RecordResult) | POST /{id}/results | **PASS** |
| `assessment.result` (Publish — outcome release) | POST /{id}/publish | **PASS** |
| `assessment.delete` NOT ratified | 0 occurrences in seed/runtime | **PASS** |
| 403 ownership probe (ID-008A) | `test_foreign_tenant_get_is_403` (GET {id} cross-tenant → 403); 403 asserted ≥ 4 places | **PASS** |
| Tenant propagation | `require_permission(...)` + `get_current_tenant` → commands carry `tenant_id` → scoped repo → `school_id` mirror in responses; tenant never client-supplied (`extra="forbid"` schemas) | **PASS** |
| Seed integration | the 5 codes present in **both** role lists (super_admin informational per BR-AUTHZ-07; School Admin operative); idempotent seed unchanged in mechanics | **PASS** |

---

## 7. OpenAPI Audit

- Live spec: **75 paths** total; assessment surface = **9 unique paths**
  carrying **10 endpoints** (`GET`+`POST` share `/assessments`).
- Endpoints present verbatim: GET/POST `/assessments`, GET
  `/assessments/{assessment_id}`, POST `/{assessment_id}/start|complete|
  publish|reschedule|reopen|results|notes`. Response models carry
  `school_id` (tenant mirror), no `version`, no `assessment_type`.
- **Reconciliation vs ADR-034 §16 ("66 → 76"):** the ADR's "76" counts
  the 10 ratified **endpoints**; the OpenAPI spec counts **paths** — 9
  new unique paths (GET+POST share one path entry). 66 + 9 = **75**.
  No contract drift: every endpoint the ADR lists exists with the
  ratified permission, error map, and shape. The reconciliation is
  documented in the implementation report and this review amends the
  ADR's arithmetic as an empirical G5 reconciliation (ADR-034 §15
  delegates exact arithmetic to the gate).

---

## 8. Quality Gates (re-run by BCMP-007R)

| Gate | Command | Result |
|---|---|---|
| G1 pytest | `pytest -q` | **2,200 passed / 0 failed** (289 warnings, pre-existing) |
| G2 ruff | `ruff check app/` → clean; `ruff check tests/` → **exactly the frozen 11-site baseline** (E741×7, E402×2, F811×1, E711×1; zero assessment files) | PASS |
| G3 mypy | `mypy app` | **Success: no issues in 591 source files** (641 − 82 + 32 = 591 ✓) |
| G4 compile/configure | `py_compile` (all assessment modules) + `configure_mappers()` | PASS |
| G5 arithmetic | 2,200 = 2,279 − 130 − 73 − 4 + 21 + 107 | PASS (verified counts: island −130 collected gone; framework 346 = 325+21; new suites 29+29+17+32 = 107) |
| G6 alembic | heads + sqlite roundtrip (suite) + **live-PG roundtrip re-run** | single head; full reverse; re-upgrade head |
| G7 live-PG smoke | reviewer-owned throwaway flow | all 6 probes OK; DBs dropped |
| G8 OpenAPI | live `app.openapi()` | 75 paths; 10 endpoints |

---

## 9. Cross-BC Matrix

| BC | Contract | Verified |
|---|---|---|
| Program | `program_id` FK identity NOT NULL; read-only same-tenant probe → 404 | ✓ |
| Level | `level_id` FK identity NOT NULL; same-tenant probe → 404; level↔program parity → 422 (BCMP-003) | ✓ |
| Group | `group_id` FK identity nullable; probe when present → 404 | ✓ |
| Student | `student_id` FK identity NOT NULL per result; probe → 404 | ✓ |
| Identity | `assessment.*` codes via `require_permission`/`get_current_tenant`; ambient identity for recorded_by/created_by | ✓ |
| Admission | zero references (island had none — §8) | ✓ |
| Enrollment | zero references (ADR-034 §4 — none ratified) | ✓ |
| Attendance | zero references | ✓ |
| Teaching | zero references; teacher_comments = annotation only | ✓ |

Reference-only ownership confirmed: no name/code/roster snapshot columns
on any assessment table; no duplicated identity vocabulary.

---

## 10. Event Matrix

| Event | Publisher | Payload fields verified | tenant_id + 4 ids | Version |
|---|---|---|---|---|
| AssessmentScheduled | Create / Reschedule | assessment_id, tenant_id, program_id, level_id, group_id (empty-safe), student_ids (roster), scheduled_date | ✓ all 6 mandated | v1 |
| AssessmentStarted | Start / Reopen | + student_id (empty-safe), started_by | ✓ | v1 |
| AssessmentCompleted | Complete | + student_id (empty-safe), completed_by, result_count | ✓ | v1 |
| AssessmentPublished | Publish | + student_id (empty-safe), published_by, pass_count/fail_count/total_students | ✓ | v1 |
| StudentPassed | RecordResult | + student_id, grade, score | ✓ | v1 |
| StudentFailed | RecordResult | + student_id, grade, score | ✓ | v1 |

- `events/` contains exactly the 6 ratified files; `events/__init__.py`
  exports exactly those 6. The 28 dead island events are absent from the
  tree (fixture diff shows 34 island event files deleted/replaced by the
  greenfield 6).
- Publication is post-commit in every handler (no phantom events on
  failed operations).

---

## 11. Vocabulary Audit (AST / source)

- **AST identifier scan** over all assessment packages: forbidden tokens
  (placement / retake / certificate / unit_test / final_assessment /
  mid_program / assessment_type / unit_number / skill* /
  teacher_recommendation / assessment_definition / assessment_plan /
  *_policy / category / author / bytype) → **zero hits** (the single
  flagged identifier `IN_PROGRESS` is the ratified state — substring
  false positive).
- **Word scan** of runtime files: remaining occurrences are docstring
  prose explicitly naming rejected concepts as rejected (ADR-034 §13
  permits reference in governance prose; the freeze binds implementation
  identifiers/vocabulary, which are clean).
- **Schema/params**: `AssessmentResultRecord.pass_fail` pattern
  `^(PASS|FAIL)$`; grade max 2; score `Decimal(6,2)`; note content
  ≤2000; no `assessment_type`/`unit_number`/skill fields anywhere.
- `app/application/__init__.py`: `__all__` = 63, zero assessment tokens,
  `import *` executes cleanly.

---

## 12. Documentation Audit

| Doc | Version | Migration | Tests | OpenAPI | Dev-DB claim |
|---|---|---|---|---|---|
| PROJECT_STATUS.yaml | 10.44.0 ✓ | b5f9d3e7c1a2 ✓ | 2,200 ✓ | 75 ✓ | "untouched" — **F-3** |
| HANDOFF.md | 10.44.0 ✓ | ✓ | 2,200 ✓ | 75 ✓ | "untouched (7b1e5d9c2a83)" — **F-3** |
| CHANGELOG.md | 10.44.0 ✓ | ✓ | 2,200 ✓ | 75 ✓ | "untouched" — **F-3** |
| BCMP-007_IMPLEMENTATION_REPORT.md | (n/a) ✓ | ✓ | 2,200 ✓ | 75 ✓ | "untouched at 7b1e5d9c2a83" — **F-3** |

Permission-count claim "43 → 48": live count = 47 non-assessment + 5 =
52 (see INFO-1). Everything else (version, migration id, test counts,
OpenAPI count, arithmetic, per-suite counts 29/29/17/32, framework 21)
is internally consistent and externally verified.

---

## 13. Findings

### F-1 (LOW) — Lifecycle violations return 400, ADR-034 specifies 409
- **Evidence:** ADR-034 §5.5 item 5: "Status transitions per the ratified
  matrix only (§7) → `InvalidAssessmentStateError` → **409**"; §16 exit
  criteria "Data Validation (… lifecycle 409 …)". Implementation:
  `app/application/assessment/handlers.py` `_handle_domain_error` maps
  `InvalidAssessmentStateError` → `Failure(code="VALIDATION")` → API 400;
  tests `test_published_is_terminal_400` / `test_complete_from_scheduled_400`
  assert **400**; the CONFLICT→409 path is reached only via the repo's
  `ConflictError` (version/delete guards).
- **Context:** the identical mapping exists in the BCMP-006 admission
  precedent (ADR-034 §17 says to reuse it verbatim) and was certified
  there; the behavior is deterministic and covered.
- **Recommendation (BCMP-007A):** either map `InvalidAssessmentStateError`
  to `Failure(code="CONFLICT")` → 409 (complying with the ADR letter,
  ~3-line change + test updates), or amend ADR-034 §5.5 to ratify 400
  for lifecycle errors (ADR amendment precedent A1). Prefer the former —
  it matches the ADR letter and the documented error map.

### F-2 (MEDIUM) — `read_repository` contract entry not re-added
- **Evidence:** ADR-034 §14: "«REWRITE fixture — remove island entry at
  retirement (−1); **re-add production-anchored `AssessmentRepository`
  entries after rebuild** (BCMP-003/004/005/006 precedent)»". Live:
  `tests/domains/shared/test_read_repository.py` contains **0**
  assessment references, while `REPOSITORY_CONTRACTS` carries 2 admission,
  2 attendance, 2 program/level, 1 enrollment rows (all predecessors
  re-added). HEAD (pre-BCMP-007) held the island entry
  `("assessment", AssessmentRepository, Assessment, …)` whose imports the
  working tree removed.
- **Impact:** the IReadRepository-conformance contract no longer covers
  `AssessmentRepository` (4 parametrized cases); the report's "−4 not
  −1" reconciles the removed cases but never executes the ADR's explicit
  re-add.
- **Recommendation (BCMP-007A):** re-add
  `("assessment", AssessmentRepository, Assessment, AssessmentId)` to
  `REPOSITORY_CONTRACTS` (+4 tests → 2,204) and update the arithmetic
  narrative.

### F-3 (MEDIUM) — Real dev DB `edunova` upgraded to head despite "untouched" claims
- **Evidence:** live `SELECT version_num FROM alembic_version` on
  `edunova` = **b5f9d3e7c1a2**; `assessments`/`assessment_results`/
  `assessment_notes` exist (0 rows); `skill_results` absent. Observed at
  BCMP-007R start — my first review-side `alembic current` (read-only,
  default ini → dev URL) already returned `b5f9d3e7c1a2 (head)` **before**
  any upgrade command; the review's only default-ini `upgrade head` was a
  no-op against an already-at-head DB. The BCMP-006 precedent left the
  dev DB at the prior head, and ADR-034 §16 documentation expectations
  match the report's claim — so the claim is false on live evidence.
- **Impact:** additive-only, zero data, backward-compatible; the
  discrepancy is in the documented environment contract. No data risk.
- **Recommendation (BCMP-007A):** pick one and execute it — (a) amend the
  four docs to record the dev-DB upgrade at `b5f9d3e7c1a2` (optionally
  move the ERP dev-flows to documented "dev is at head" status), or
  (b) downgrade the dev DB to `7b1e5d9c2a83` (full reverse, verified
  roundtrip in this review) and keep the docs. Decide explicit, document
  explicit.

### INFO-1 — Permission-count pre-existing figure stale
Live seed = **47** non-assessment codes (52 with the 5 ratified ones);
the docs' "43 → 48" implies 43 pre-existing. The ADR-034 E-10 figure (43)
predates the count; the delta (+5) and the zero-before/delete-absent
claims are accurate. Doc-accuracy note only — no functional impact.

### INFO-2 — Historical / scope
`graphify-out/` untracked tool output is present in the working tree
(AGENTS.md graph tooling); not part of the BCMP-007 changeset. The
BCMP-007 changeset itself is correctly scoped (assessment packages +
router + schemas + migration + 2 ratified files + seed + 4 state docs).

---

## 14. Final Verdict

**PASS WITH FINDINGS.**

The Assessment Domain Modernization is implementation-complete and
ADR-034-conformant across runtime, migration, repository, authorization,
cross-BC, event, vocabulary, OpenAPI, and quality-gate dimensions, with
exact test arithmetic and independently re-run green gates. Three
evidence-backed findings remain — one contract-letter error-code
deviation (F-1, LOW), one skipped ADR-014 re-add instruction (F-2,
MEDIUM), and one documentation-vs-environment discrepancy on the dev
database (F-3, MEDIUM).

**BCMP-007 → NOT yet certified. Recommendations:**

1. **BCMP-007A** corrective sprint (findings-only, STOP-before-implement):
   F-1 error-code mapping or ADR amendment; F-2 contract-row re-add
   (+4 tests, arithmetic to 2,204); F-3 dev-DB doc/environment
   reconciliation.
2. **BCMP-007AR** focused certification review (OGR-001) — certification
   restored only on PASS.
3. **Stage-7 commit** of the BCMP-007 + 007A changeset per commit-per-
   sprint (clean-tree entry required).
4. Then **BCMP-008 Phase 0 Discovery** per the PROJECT_STATUS roadmap.

*Review executed READ-ONLY — no implementation, no fixes, no commit;
throwaway verification databases were created and dropped.*