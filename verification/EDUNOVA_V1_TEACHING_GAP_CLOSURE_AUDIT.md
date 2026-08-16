# EDUNOVA V1 — TEACHING GAP CLOSURE AUDIT

| | |
|---|---|
| **Audit type** | Independent read-only Teaching gap-closure audit |
| **Repository** | `edunova-erp` (primary evidence source) |
| **Baseline** | HEAD `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (`fbc6dde`) — `docs(bcmp-015): record stage-7 certification` |
| **Audit date** | 2026-08-12 |
| **Method** | Live repository evidence only: source, schema, migrations, executed tests. Prior reports re-verified, never trusted. |
| **Mutations** | **0** code / 0 tests / 0 schema / 0 migrations / 0 API / 0 seeds / 0 DB / 0 ADR / 0 registers / 0 commits. The only file created is this report. |

---

## 1. Executive Summary

Teaching at HEAD `fbc6dde` is a **certified, greenfield, single-aggregate bounded context** (BCMP-001 / ADR-028 Amendment A1; blueprint TEACH-000…TEACH-005 governance series). The certified surface — Lesson lifecycle, milestone events, tenant-scoped persistence, permission-gated API — is **healthy and fully tested** (2,528/2,528 tests pass, executed read-only during this audit).

The audit's central finding is a **scope divergence between two blueprint artifacts**:

- `edunova-blueprint/docs/TEACHING_DOMAIN_SPEC.md` (older, visionary: session consumption, homework, per-student CurriculumProgress, learning outcomes), and
- `edunova-blueprint/governance/TEACHING_*.md` (TEACH-000…005 — the **certified baseline** the code was actually built against: Lesson aggregate only, 15 rules BR-TEA-01…15, 9 events).

Most "previously reported Teaching gaps" trace to the old spec and are **outdated relative to the certified baseline**. The genuine open items at HEAD are narrower: **4 of 15 certified rules are not enforced in code** (BR-TEA-01 group validation, BR-TEA-02 sequential numbering, BR-TEA-11 substitute validation, BR-TEA-15 post-completion immutability), one application-handler domain bypass, and **three unresolved cross-BC policy decisions** (session ownership/consumption, Group position ownership, integration-event payload freeze) that must be ratified **in writing** before Scheduling wires to Teaching.

- 🔴 V1 blockers: **0**
- 🟡 FIX FOR V1: **4**
- 🔵 REQUIRED BEFORE SCHEDULING: **3** (all decision/contract items, not redesign)
- Scheduling readiness: **GO WITH CONDITIONS**
- Workflow readiness: **GO WITH CONDITIONS**
- V1 readiness: **GO WITH CONDITIONS**

---

## 2. Baseline Integrity

| Check | Evidence | Result |
|---|---|---|
| HEAD commit | `git log -1` → `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` | ✅ matches mandated baseline `fbc6dde` |
| Working tree | `git status --porcelain`: 1 modified (`PROJECT_STATUS.yaml` — non-Teaching, certification bookkeeping); untracked files only under `verification/` + 2 ADR docs (BCMP-014/015 governance outputs) | ✅ no Teaching impact |
| Teaching files in diff | `git status --porcelain \| grep -i "teaching\|lesson"` → **empty** | ✅ certified Teaching surface frozen |
| Full test suite (read-only run) | `pytest tests/ -q` → **2,528 passed, 0 failed**, 139s | ✅ green |
| Teaching-scoped tests | `tests/domains/teaching` + `tests/application/teaching` + `tests/infrastructure/teaching` → **142 passed**; `tests/api/business/test_lessons_api.py` → **15 passed** | ✅ 157/157 |
| Alembic chain (static) | 16 revisions, strictly linear `ff5db1e83255 → b7e5c2a94d31 → 9c4a7e2f6b10 (lessons) → … → c2a3b4c5d6e7` (BCMP-015 teacher); single head `c2a3b4c5d6e7`; no branches/orphans | ✅ |
| Dev DB | **Untouched.** No `alembic current/upgrade` executed; chain verified statically from `revision`/`down_revision` headers. Test runs used pytest-managed throwaway SQLite files under `tmp_path` only. | ✅ 0 mutations |

Prior-report verification: BCMP-001R's claims (10 endpoints/9 paths, tenant scoping, version guard, migration id) were **independently re-verified against source and executed tests**, not adopted. Where this audit and older blueprint docs disagree, the disagreement is stated explicitly (§15).

---

## 3. Current Teaching Boundary

**Evidence-confirmed boundary (what Teaching IS today):**

| Layer | Surface | Files |
|---|---|---|
| Domain | `Lesson` aggregate (only aggregate); `LessonStatus`, `LessonNumber` value objects; 9 events; 1 exception; **empty** `policies/` and `services/` packages | `app/domains/teaching/` (13 non-empty modules) |
| Application | 8 commands, 6 queries, 14 handlers, 1 DTO | `app/application/teaching/` |
| API | 10 endpoints / 9 paths under `/lessons` | `app/api/v1/lessons.py`, registered `app/main.py:39,74` |
| Infrastructure | `SqlAlchemyLessonRepository` (SQLAlchemy **Core** Table, zero ORM), mapper, table def | `app/infrastructure/persistence/teaching/` |
| DB | `lessons` table, 25 columns, 3 indexes | migration `9c4a7e2f6b10` |
| Tests | 92 domain + 29 application + 21 infra + 15 API | `tests/{domains,application,infrastructure,api}/…teaching…` |

**What Teaching is NOT today (evidence-confirmed absences):**

- No Session concept: zero `session` references in `app/domains/teaching/` and `app/application/teaching/`; no `session_id` column in `lessons` (migration verified).
- No per-student progress, no homework, no learning outcomes, no per-session notes, no Unit/LevelProgress date records.
- No domain policies/services (3 certified "policies" — LessonCompletion, SubstituteEligibility, MilestoneThreshold — are **inlined** in the aggregate with hardcoded parameters; `policies/` is an empty package).
- No event consumers: zero `.subscribe()` calls in production `app/` code; the API constructs a fresh `InMemoryEventPublisher` per request (`app/api/v1/lessons.py`), so emitted events dispatch to zero handlers.

**Certified boundary sources:** `edunova-blueprint/governance/TEACHING_BOUNDARY_REVIEW.md` (Teaching=Core, aggregate=Lesson), `TEACHING_CERTIFICATION.md` (15 rules, 9 events, 14 handlers), `TEACHING_EVENT_CATALOG.md` (3 integration events → Assessment), `TEACHING_TRACEABILITY_MATRIX.md` (rule→code mapping).

---

## 4. Evidence Inventory

| # | Evidence | Location | Nature |
|---|---|---|---|
| V-1 | Lesson aggregate + state machine | `app/domains/teaching/entities/lesson.py`, `value_objects/lesson_status.py` | source |
| V-2 | 9 domain events | `app/domains/teaching/events/` | source |
| V-3 | Commands/queries/handlers/DTO | `app/application/teaching/` | source |
| V-4 | API surface (10 endpoints) | `app/api/v1/lessons.py` | source |
| V-5 | Tenant-scoped repository + optimistic lock | `app/infrastructure/persistence/teaching/lesson_repository.py` | source |
| V-6 | `lessons` schema | `alembic/versions/9c4a7e2f6b10_teaching_lessons_table.py` + `lesson_table.py` | source/migration |
| V-7 | 157 Teaching tests, all pass | `tests/…teaching…`, `test_lessons_api.py` | executed |
| V-8 | Full suite 2,528 pass | `pytest tests/ -q` | executed |
| V-9 | Certified baseline docs | `edunova-blueprint/governance/TEACHING_*.md` | blueprint |
| V-10 | Old visionary spec (superseded in scope) | `edunova-blueprint/docs/TEACHING_DOMAIN_SPEC.md` | blueprint |
| V-11 | Prior certification review (re-verified) | `verification/BCMP-001R_CERTIFICATION_REVIEW.md` | prior report |
| V-12 | Dormant Scheduling/Workflow domains | `app/domains/scheduling/`, `app/domains/workflow/` (~2,486 LOC, domain-only) | source |
| V-13 | Attendance session anchor (free-text lesson) | `app/domains/attendance/entities/learning_session.py` (ADR-032 §4.3, R-8) | source |
| V-14 | Group aggregate (no position fields) | `app/domains/group/entities/group.py` (ADR-030) | source |
| V-15 | Seed permissions | `scripts/seed_identity_roles.py:60,140,164-182` | source |
| V-16 | Event publisher wiring | `app/infrastructure/messaging/event_publisher.py` + per-request construction in `lessons.py` | source |
| V-17 | Platform event norm (tenant_id in payloads) | `app/domains/attendance/events/attendance_recorded.py:19`, `app/domains/assessment/events/assessment_scheduled.py:20` | source |

---

## 5. Domain Audit

### 5.1 Aggregate & lifecycle — 🟢 sound

- `Lesson` is the sole aggregate; lifecycle `SCHEDULED → IN_PROGRESS → COMPLETED/CANCELLED`, `SCHEDULED → POSTPONED → SCHEDULED`, `IN_PROGRESS → CANCELLED` enforced by `LessonStatus.validate_transition` (terminal: COMPLETED, CANCELLED). 92 domain tests cover every transition, guard, event, and version increment.
- `LessonNumber` validates positivity only.
- Invariants enforced in `create`/`complete`: non-empty level/program codes, positive lesson number, topic + materials required at completion, completer must be assigned teacher or recorded substitute **when a teacher_id is supplied**.

### 5.2 Milestone emission — 🟢 with contract caveat

`_check_milestones()` emits `UnitCompleted` (lesson == `unit_last_lesson_number`), `LevelMidpoint` (ceil(50%) ± 1), `LevelCompleted` (lesson == `level_last_lesson_number`). **Deviation from the certified traceability mapping**: the matrix says "complete() derives unit/level completion **via query**"; the code derives from **caller-supplied static totals** carried on the aggregate. Functionally equivalent when inputs are authoritative; corruptible when they are not (false/missed milestone events). No query-based cross-check exists anywhere (repository has no such method).

### 5.3 Domain findings

| ID | Finding | Evidence |
|---|---|---|
| D-1 | **BR-TEA-02 not enforced** — sequential numbering / gap detection absent; duplicate `lesson_number` per group possible; duplicates would double-fire milestones | `Lesson.create` (no sequence check); `CreateLessonHandler` (no query); migration (no unique constraint) |
| D-2 | **BR-TEA-15 not enforced** — no post-COMPLETED immutability; `AddLessonNoteHandler` mutates terminal lessons (see A-1); repository inherits hard `remove()` from shared `Repository` base (not exposed via API) | `handlers.py` AddLessonNoteHandler; `app/domains/shared/repository.py` |
| D-3 | Milestone derivation uses caller-supplied totals, not queries (§5.2) | `lesson.py:_check_milestones` |
| D-4 | 3 certified policies not externalized — logic inlined, parameters hardcoded (50% / ±1) | empty `policies/__init__.py` |
| D-5 | `LessonScheduled` is emitted for **both** create and `reschedule()` — consumers cannot disambiguate creation from rescheduling | `lesson.py` create + reschedule |

No domain redesign is recommended anywhere in this report.

---

## 6. Application Audit

### 6.1 Structure — 🟢 sound

14 handlers (8 command + 6 query) match the certified count. Every command handler follows: repo load → domain method → `repo.update` → `UoW.commit` → post-commit `publish_many(pull_events())`. Commit occurs only in UoW; zero commit/rollback in repository source. `Result[DTO, Failure]` mapping is consistent (`NOT_FOUND`/`INVALID_STATE`/`VALIDATION`).

### 6.2 Application findings

| ID | Finding | Severity-relevant evidence |
|---|---|---|
| A-1 | **`AddLessonNoteHandler` bypasses the domain**: direct attribute write `lesson.teacher_notes = command.note`; **no version increment** (defeats optimistic-lock change detection for note writes — the version-guarded `UPDATE … WHERE version = base` succeeds with an unchanged version, so concurrent note writes silently last-write-win); **no domain event**; **no terminal-state guard** (writes to COMPLETED/CANCELLED lessons — the only write path that can mutate a terminal aggregate; violates BR-TEA-15) | `app/application/teaching/handlers.py` (handler body); `tests/application/teaching/test_teaching_application.py:450-471` (happy-path only) |
| A-2 | **No cross-BC referential validation** (BR-TEA-01, BR-TEA-11): `group_id`, `teacher_id`, `substitute_teacher_id`, `program_code`, `level_code` are accepted as free strings. `Lesson.create` does not even validate `group_id` non-empty. Attendance's `_LearningSessionReferenceValidator` precedent (application-layer, 404 on missing group) is not replicated | `CreateLessonHandler`, `ReplaceTeacherHandler` |
| A-3 | **No idempotency / duplicate guard on create**: no idempotency key, no `(tenant_id, group_id, lesson_number)` uniqueness check at any layer; a client retry double-creates | `CreateLessonHandler`; migration (no unique index) |
| A-4 | `ListCompletedLessonsHandler`/`count_completed_in_level` is **unwired** (no API endpoint) and counts tenant-wide across all groups of a program+level — semantically not per-group progress | `handlers.py`, `repository.py`; absent from `lessons.py` imports |
| A-5 | API does not bind `current_user` to `CompleteLessonCommand.teacher_id` — the BR-TEA-03 domain check is skipped when the caller omits `teacher_id` (`data.teacher_id or ""`) | `lessons.py` complete endpoint |
| A-6 | Authorization at this layer: none by design — permission gates live at the API edge (`teaching.view/create/update`); tenant scope is injected into repositories by the API adapter. Consistent with ADR-028 §9/§14. | `lessons.py` DI construction |

---

## 7. API Audit

Live surface (`app/api/v1/lessons.py`; router registered once, `app/main.py:39,74`):

| Endpoint | Permission | Codes (verified by tests) |
|---|---|---|
| `GET /lessons` (filters: `status` \| `group_id` \| `teacher_id`, mutually exclusive by precedence) | `teaching.view` | 200/401/403 |
| `POST /lessons` | `teaching.create` | 201/400/401/403 |
| `GET /lessons/{id}` | `teaching.view` | 200/401/403(cross-tenant)/404 |
| `POST /lessons/{id}/start` · `/complete` · `/cancel` · `/postpone` · `/reschedule` · `/note` | `teaching.update` | 200/400/401/403/404/409 |
| `PUT /lessons/{id}/teacher` | `teaching.update` | 200/401/403/404/409 |

Verified properties (15 API tests pass):

- **401** unauthenticated; **403** missing permission, no active tenant, cross-tenant (ownership probe `_probe_owned` — boolean-only, unscoped existence check, returns no rows); **404** only when truly absent; **409** both for invalid state transitions and `ConflictError` version clashes. **405** is FastAPI-default (no explicit test — INFO).
- **Tenant isolation**: every repository query is `_scoped()`; `add`/`remove` refuse `tenant_id=None`; list tests prove per-tenant partitioning.
- **Optimistic locking**: `update()` guards on `version` (from `_base_token`); conflict → 409. Repository-level conflict test exists; API end-to-end clash test absent (accepted limitation of sync TestClient — BCMP-001R Obs-3, re-confirmed).
- **Response exposure of internal version**: `LessonDTO.version` **is returned** by every endpoint and asserted in tests (`version == 1` on create, `== 3` after start+complete). It is part of the tested, certified contract. No `If-Match`/expected-version input exists, so the exposed version is informational only.
- **OpenAPI**: `securitySchemes` empty platform-wide (pre-existing, all paths — INFO per BCMP-001R Obs-2).
- No `teaching.delete` endpoint — consistent with lesson-log retention intent (but see D-2: `remove()` exists on the repository interface).

API findings: none beyond A-1/A-3/A-5 surfaced through this layer.

---

## 8. Infrastructure Audit

- **Persistence mapping**: SQLAlchemy **Core** Table, no ORM/relationship leakage; mapper round-trips all 25 columns; `_concurrency_token`/`_base_token` rehydrated from the stored version (correct optimistic-lock pattern).
- **Tenant scoping**: `_scoped()` wraps every read/update; `add()`/`remove()` raise without tenant. **Caveat (INFO)**: `remove()` validates tenant presence but the `DELETE` statement itself is not tenant-filtered; unreachable cross-tenant today (entity is loaded scoped first; method unexposed via API).
- **Transaction boundary**: commit only in `SessionUnitOfWork`; events publish post-commit.
- **Event handling**: `InMemoryEventPublisher` (subscribe/publish_many) is the only publisher; API builds a fresh instance per request → **zero durable subscriptions, zero outbox**. Domain events are currently fire-and-forget into a void. This matches the platform-wide certified state (classes/student/subject/teachers BCs all record "zero subscribers today" in their package docs) but means Teaching's 3 integration events have no live path to Assessment.
- **Frozen readers**: Teaching is imported only by `app/application/__init__.py` (re-export), `app/db/base.py` (metadata registration), `app/main.py` (router), and a shared-kernel contract test. No frozen BC reads Teaching internals.
- **`exists(**filters)`** uses dynamic column lookup (raises on unknown keys) — contained to the lessons table; used by contract tests only (INFO).

---

## 9. Database Audit

Static, read-only (no DB connection made):

- `lessons` (migration `9c4a7e2f6b10`, mid-chain under head `c2a3b4c5d6e7`): 25 columns; `tenant_id` NOT NULL indexed; `version` NOT NULL DEFAULT 1; audit timestamps; indexes on `(tenant_id)`, `(group_id)`, `(teacher_id)`.
- **No `session_id` column. No FK to any other table. No unique constraint on `(tenant_id, group_id, lesson_number)`** — the identity-integrity gap behind D-1/A-3.
- `status` is a free `VARCHAR(20)` (no CHECK/enum) — domain-guarded only (platform-consistent pattern).
- Downgrade is a clean `DROP TABLE lessons` (greenfield, reversible — executed by BCMP-001R on a throwaway DB; not re-executed here to preserve the zero-mutation rule).

---

## 10. Integration Audit

| Counterpart | Certified/expected interaction | Verified state at `fbc6dde` |
|---|---|---|
| **Students** | none (per-student progress descoped from certified baseline) | Zero references. ✅ consistent with certified baseline |
| **Teachers** | Lesson carries teacher identity | Free-string `teacher_id`/`teacher_name`; no Teacher-BC lookup (A-2). BCMP-015 Teacher BC exists; Teaching does not read it |
| **Groups** | BR-TEA-01 active-group precondition; old spec: Group consumes completion events to advance position | No validation (A-2); Group aggregate has **no position fields** (V-14); no event consumption anywhere |
| **Enrollments** | none in certified Teaching | Zero references ✅ |
| **Subjects** | none | Zero references ✅ |
| **Sessions** | old spec BR-051: Teaching consumes Scheduling Sessions | **Nothing exists**: no session_id, no SessionConsumed event, no consumption API (§11) |
| **Attendance** | boundary review TEACH-000: Attendance "reads Lesson reference" | **Outdated**: post-BCMP-005 (ADR-032 R-8) Attendance anchors to `learning_sessions` with **free-text** `lesson`; `AttendanceRecord.session_id → LearningSession`. Zero runtime coupling either direction |
| **Assessment** | certified catalog: Assessment consumes `UnitCompleted`/`LevelMidpoint`/`LevelCompleted` | Emission ✅ (domain-tested). Consumption: **zero** assessment-side references (domain + application), zero subscribers (V-16) |
| **Workflow** | old spec BR-055/BR-056: step handlers; LevelCompletionPolicy | Dormant workflow domain only (V-12); zero coupling ✅ (nothing to break) |
| **Scheduling** | old spec: Scheduling owns Sessions, Teaching consumes | Dormant scheduling domain only; **its `Session` entity carries `current_unit`/`current_lesson` position fields** — a third claimant in the position-ownership question (§14) |

Teaching imports no other BC; no BC imports Teaching beyond registration points (§8). Dependency-acyclic per ADR-021.

---

## 11. Session/Attendance Audit

- **Session ownership is currently triple-shadowed and zero-implemented for Teaching**: (a) old spec assigns Sessions to Scheduling with Teaching consumption (BR-051); (b) certified Attendance owns production-anchored `LearningSession` (free-text `lesson`, explicitly "NOT lessons" per ADR-032 R-8); (c) dormant `app/domains/scheduling/entities/session.py` has its own `Session` with position fields. Teaching references **none** of them.
- **Session consumption / dedup across Lessons**: nothing to dedup — no linkage exists. The old-spec invariant "a Session can be consumed only once" is unenforceable because the mechanism does not exist.
- **Lesson/session lifecycle consistency**: no interaction to be inconsistent with. Attendance records presence against `LearningSession`; Teaching completes `Lesson`; the two timelines are currently unconnected (free-text `lesson` is not a join).
- Conclusion: the Teaching↔Session bridge is **entirely unbuilt and its ownership unresolved**. This does not harm V1-as-certified (nothing dangles at runtime), but it is the core precondition for Scheduling (§14, §18).

---

## 12. Assessment Audit

- Teaching → Assessment direction: 3 integration events emitted correctly at the right lifecycle triggers (domain tests verify payloads incl. `program_code`/`level_code`/`unit_number`). Event payloads **lack `tenant_id`**, diverging from the certified peer norm (`attendance_recorded.py:19`, `assessment_scheduled.py:20` both carry it).
- Assessment → Teaching direction: none. No assessment result gates any Teaching transition. In particular **`LevelCompleted` is emitted by Teaching on lesson-count alone**, without assessment pass/fail. The certified event catalog sanctions this emission (consumer: Assessment BC); the old spec BR-056 says level completion is a cross-domain invariant owned by a Workflow `LevelCompletionPolicy`. **The two blueprint artifacts conflict; code follows the certified catalog.**
- Prerequisite enforcement (student must complete lessons before assessment): absent — belongs to Assessment/Workflow consumers that do not exist yet.

---

## 13. Workflow Boundary Audit

- Workflow domain is dormant (domain-only, no application/infra/API/wiring — verified: zero matches in `main.py`, `db/base.py`, `app/application/`, `app/infrastructure/`).
- Teaching has **no** workflow step handlers, no workflow imports, no hardcoded sequencing ✅ (old-spec BR-055 respected by construction).
- The workflow-owned items that must NOT be pulled into Teaching: step sequencing/transitions/conditions; `LevelCompletionPolicy` (BR-056 cross-domain evaluation); any "advance Group position" reaction to Teaching events.

---

## 14. Scheduling Dependency Audit

What Scheduling will need from Teaching (evidence-based):

1. **A consumable session reference on the Teaching side** — today there is none (no `session_id`, no consumption command/event, no once-only invariant). Ownership must be decided first: Scheduling `Session` (dormant) vs Attendance `LearningSession` (production-anchored) vs a new bridge.
2. **Stable Lesson identity for consumption mapping** — requires the `(tenant, group, lesson_number)` uniqueness fix (D-1/A-3); otherwise a session could map to duplicate lessons and milestones double-fire.
3. **A frozen integration-event contract** — payloads need tenant context (platform norm), `LevelCompleted` semantics must be pinned (lesson-count vs cross-domain), and `LessonScheduled` create-vs-reschedule ambiguity resolved (D-5), before external consumers wire in.
4. **Position ownership ratified** — Group BR-026 (old spec) vs dormant `Session.current_unit/current_lesson` vs current reality (nobody). Scheduling's dormant entity currently claims it; the certified Group aggregate does not have it; Teaching must not be assumed to own it.

What Scheduling does NOT need from Teaching: schedule generation, room/teacher replacement, holiday policy — all dormant-scheduling-internal and decoupled from Teaching today ✅.

---

## 15. Previous Findings Re-verification

| # | Previously reported item | Verdict | Evidence |
|---|---|---|---|
| P-1 | Progress ownership conflict with Group | **PARTIALLY RESOLVED** — no runtime conflict exists because *neither* side implements position tracking (Group: ADR-030 aggregate has no position fields; Teaching: reports milestones only). The underlying ownership question is **open and now triple-claimed** (Group BR-026 / dormant Scheduling `Session.current_lesson` / unassigned) → DECISION REQUIRED (§20) | V-12, V-14 |
| P-2 | Assessment completion / prerequisite enforcement | **NOT FOUND** in Teaching — correct per certified baseline (Assessment-side concern); no consumer exists yet | §12 |
| P-3 | Workflow integration | **NOT FOUND** — dormant workflow only; zero coupling; 🟣 workflow-owned future | §13 |
| P-4 | Automatic Student progress update after Lesson completion | **FALSE / OUTDATED** — per-student progress was descoped from the certified baseline (no such code, no such test, not in BR-TEA-01…15); traces to the old spec only | §3, V-9 vs V-10 |
| P-5 | Assessment signal consumption | **CONFIRMED (still open)** — events emitted; consumption absent (zero subscribers; per-request in-memory publisher) | §8, §12 |
| P-6 | Session deduplication across Lessons | **FALSE / OUTDATED as stated** — there is no session linkage at all, hence nothing to dedup; the *underlying need* (once-only consumption) becomes a Scheduling precondition | §11 |
| P-7 | Lesson/session lifecycle consistency | **NOT FOUND** — no coupling exists; Attendance anchors to free-text `lesson` (ADR-032 R-8), not to Teaching | §11 |
| P-8 | Teacher assignment consistency | **CONFIRMED (still open)** — BR-TEA-11 unenforced: no Group-BC TeacherAssignment validation for substitutes; teacher fields are free strings; BR-TEA-01 group validation likewise absent | §6 A-2 |
| P-9 | Attendance interaction | **FALSE / OUTDATED** — TEACH-000's "Attendance reads Lesson reference" no longer describes the code; post-BCMP-005 there is zero interaction by design (ADR-032) | §10 |
| P-10 | Tenant isolation | **RESOLVED / VERIFIED** — scoped queries, refused unscoped writes, 403 cross-tenant (tested live) | §7, §8 |
| P-11 | Optimistic locking | **RESOLVED / VERIFIED** — version-guarded updates → 409; caveats: note path bypasses version increment (A-1); version exposed read-only without If-Match (§7) | §7, §8 |
| P-12 | API contract integrity | **RESOLVED / VERIFIED** — 10/10 endpoints gated; 401/403/404/409 mapped; 15/15 API tests pass; version field exposure is part of the tested contract | §7 |

Tally: **Confirmed 2** (P-5, P-8) · **Partially resolved 1** (P-1) · **Outdated/false 3** (P-4, P-6, P-9) · **Not found 3** (P-2, P-3, P-7) · **Resolved/verified 3** (P-10, P-11, P-12) · **Unknown 0** (one DECISION REQUIRED carried under P-1/§20).

---

## 16. V1 Classification Matrix

### 🟢 KEEP (already correct — do not touch)

| # | Item | Evidence |
|---|---|---|
| K-1 | Lesson aggregate + 5-state machine + terminal guards | §5.1 |
| K-2 | 9-event emission set at correct triggers | §5.2, §12 |
| K-3 | Tenant isolation end-to-end (repo scoping, 403 probe, unscoped-write refusal) | §7, §8 |
| K-4 | Optimistic locking on command paths (version → 409) | §7, §8 |
| K-5 | API surface: 10 endpoints, permission gates, error mapping, `/lessons` filter set | §7 |
| K-6 | UoW commit boundary + post-commit event publish order | §6.1 |
| K-7 | Greenfield migration (additive, reversible, mid-chain) | §9 |
| K-8 | Test coverage (157 teaching-scoped; full suite 2,528 green) | §2 |
| K-9 | Zero coupling to dormant Scheduling/Workflow; zero frozen-reader entanglement | §8, §10 |
| K-10 | `LessonDTO.version` exposure (tested, certified response contract) | §7 |

### 🟡 FIX FOR V1

| # | Finding | Evidence | Why V1 | Smallest safe remediation boundary | Dependencies | ADR? | Certified-surface impact |
|---|---|---|---|---|---|---|---|
| F-1 | **Note writes bypass the domain** (A-1): no version increment, no event, no terminal guard → BR-TEA-15 violated; optimistic-lock semantics broken for notes | §6 A-1 | The only write path that can silently mutate a terminal (COMPLETED/CANCELLED) lesson; corrupts audit-log integrity on the certified surface | Add a guarded domain method (e.g. `Lesson.add_note`) that enforces non-terminal state + increments version; handler calls it. No API/schema change | None | No — restores an already-ratified rule (defect repair, ADR-021 "critical bug fix" class) | Yes — Teaching application+domain only; API contract unchanged |
| F-2 | **No cross-BC referential validation** (A-2): BR-TEA-01 (active group) and BR-TEA-11 (substitute TeacherAssignment) unenforced; free-string refs | §6 A-2 | V1 users can create lessons against nonexistent groups/teachers → orphan rows, false milestones | Application-layer reference validators (attendance `_LearningSessionReferenceValidator` precedent → 404); no domain change | Read-only access to Group/Teacher read models | **RFC/ADR required** — ADR-021 lists "new cross-context dependencies" as forbidden without review | Yes — Teaching application layer only |
| F-3 | **Lesson identity not unique** (D-1/A-3): no `(tenant_id, group_id, lesson_number)` uniqueness; BR-TEA-02 sequentiality unenforced; retry/double-submit duplicates fire duplicate milestones | §5 D-1, §6 A-3 | Duplicate lessons corrupt per-group progress counts and milestone signals on day-one usage | Unique index + create-time sequence/existence check in `CreateLessonHandler` (query max/next) | Migration (additive index); F-2 optional | No ADR for the index (additive); numbering-policy note belongs in the Contract (§17) | Yes — Teaching only |
| F-4 | **Milestone-totals contract unpinned** (D-3): caller-supplied `unit_last_lesson_number`/`level_last_lesson_number` drive integration events; wrong input ⇒ false `UnitCompleted`/`LevelCompleted` to Assessment | §5.2 | V1 contract must state the precondition explicitly even if code validation is deferred | Contract clause (§17.8) declaring caller-supplied totals authoritative-precondition; optional later validation when a Program read model lands | Program read model (for hard validation) | No for documentation; yes if validation adds cross-BC reads | Documentation now; code later |

### 🔵 REQUIRED BEFORE SCHEDULING

| # | Item | Why Scheduling cannot safely depend yet | Nature |
|---|---|---|---|
| S-1 | **Session ownership + consumption contract** (§11): which session object Teaching references (Scheduling `Session` vs Attendance `LearningSession` vs bridge), the consumption command/event, and the once-only dedup invariant — all undefined | Every Scheduling-Teaching interaction crosses this bridge; building Scheduling first would ossify the wrong owner | DECISION (ADR) + later additive Teaching BCMP (session_id column, consumption endpoint, uniqueness) |
| S-2 | **Group position ownership** (§14.4, P-1): Group BR-026 vs dormant `Session.current_unit/current_lesson` vs unassigned | Scheduling's dormant entity currently carries position fields; if revived unexamined it silently becomes the owner | DECISION (ADR) only |
| S-3 | **Teaching integration-event contract freeze** (§12, D-5): add `tenant_id` to the 3 integration events (platform norm); pin `LevelCompleted` semantics (lesson-count vs cross-domain); disambiguate `LessonScheduled` create vs reschedule | Consumers (Scheduling reactions, Workflow policies, Assessment) must not wire against unstable payloads | DECISION + minimal payload change (integration-contract change → RFC per ADR-021) |

### 🟣 WORKFLOW-OWNED (do not solve in Teaching)

| # | Item |
|---|---|
| W-1 | `LevelCompletionPolicy` / BR-056 cross-domain level completion (Teaching keeps emitting its certified milestone events; Workflow evaluates) |
| W-2 | Workflow step handlers, sequencing, transitions, conditions for the Teaching pipeline |
| W-3 | Any "advance Group current position" reaction to Teaching completion events (belongs to the owner ratified under S-2, orchestrated by Workflow) |

### ⚪ DEFER (valid, not required now)

| # | Item |
|---|---|
| Df-1 | Homework, learning outcomes, per-student CurriculumProgress, per-session notes, Unit/LevelProgress date records (old-spec scope; would be new BCMPs) |
| Df-2 | Idempotency keys on POST /lessons (platform-wide absence; mitigated for now by F-3 uniqueness) |
| Df-3 | Externalize the 3 inlined policies into `policies/` with configurable parameters (D-4) |
| Df-4 | Wire `ListCompletedLessonsHandler` to an endpoint + make the count per-group (A-4) |
| Df-5 | Seed cleanup: orphaned `teaching.record_attendance` permission (no endpoint uses it; attendance API uses `attendance.*`) — §15 V-15 |
| Df-6 | OpenAPI `securitySchemes` declaration (platform-wide) |
| Df-7 | `remove()` delete-statement tenant filter + policy on hard delete vs retention (D-2 tail) |
| Df-8 | Event transport hardening (outbox/durable subscribers) — platform capability, prerequisite for W-* consumption but not Teaching-specific |
| Df-9 | Teaching-Advisor (recorded non-BC note; POST_BCMP015 discovery: zero demand artifact) — do not implement |
| Df-10 | Universal Person, GroupPriceSet — explicitly out of scope per governance; do not introduce |

### 🔴 BLOCKERS

**None.** No security, tenant-isolation, data-loss, or integrity failure was found that prevents a safe V1 release of the certified Teaching surface.

---

## 17. Teaching Contract (proposed, evidence-based)

### EVIDENCE-CONFIRMED RULES

1. **Lesson ownership** — Teaching owns exactly one aggregate, `Lesson` (identity `id: str`, tenant-scoped). A Lesson records delivery of one numbered curriculum slot for one Group. Teaching owns no other records.
2. **Session ownership/reference** — Teaching holds **no** session reference today. Sessions are out-of-Teaching (production: Attendance `LearningSession`; dormant: Scheduling `Session`). *[Contract placeholder only — see P/D-2.]*
3. **Student/Enrollment relationship** — none. Teaching is group-level; no per-student state exists or may be added without a new BCMP.
4. **Teacher relationship** — Lesson carries `teacher_id`/`teacher_name` (assigned) and optional `substitute_teacher_id`/`substitute_teacher_name`; completion is restricted to the assigned or recorded substitute **when a completer id is supplied** (BR-TEA-03, domain-enforced).
5. **Group relationship** — Lesson references `group_id` (string). No existence/active validation today (F-2). Group owns no position in code; Teaching reports, never advances, Group state.
6. **Subject relationship** — none (subjects attach via Group, not Teaching).
7. **Lesson lifecycle** — `SCHEDULED → IN_PROGRESS → COMPLETED`; `SCHEDULED|IN_PROGRESS → CANCELLED`; `SCHEDULED → POSTPONED → SCHEDULED` (reschedule). COMPLETED and CANCELLED are terminal. Illegal transitions raise `InvalidLessonStateError` → API 409.
8. **Completion semantics** — completion requires non-empty `topic` and `materials_covered` (BR-TEA-13); sets `end_time`; emits `LessonCompleted` plus milestone events when caller-supplied totals mark unit/level boundaries. **Precondition: callers must supply authoritative `unit_last_lesson_number`/`level_last_lesson_number`; milestone events are derived from these inputs, not from queries** (F-4).
9. **Attendance interaction** — none at runtime. Attendance anchors to its own `LearningSession` (free-text `lesson`), never to Teaching (ADR-032 R-8).
10. **Assessment interaction** — one-way: Teaching emits `UnitCompleted`, `LevelMidpoint`, `LevelCompleted`; Assessment is the documented consumer. Teaching never consumes assessment results and never gates on them.
11. **Progress semantics** — Teaching progress = lesson lifecycle states + milestone events (group-level). `LevelCompleted` means "last numbered lesson completed," **not** "all assessments passed."
12. **Workflow boundary** — Teaching defines no sequencing; it exposes commands and emits events. Step handlers, if ever needed, are invoked by the engine; Teaching code remains sequencing-free (BR-055 respected by construction).
13. **Scheduling boundary** — none exists at runtime (no session linkage). Teaching must not create/modify/cancel sessions under any future contract either (old-spec BR-051 is the standing intent).
14. **Tenant isolation** — every persistence operation is tenant-scoped; cross-tenant access yields 403 (never data); unscoped writes are refused in code.
15. **Authorization** — API-edge only: `teaching.view` / `teaching.create` / `teaching.update`; no delete permission exists. Super-admin bypass is platform policy (BR-AUTHZ-07), unchanged.
16. **Version/concurrency** — every domain state transition increments `version`; updates are version-guarded (`ConflictError` → 409). `version` is exposed read-only in responses; no client-supplied expected-version is accepted. *Exception being fixed under F-1: note writes.*
17. **Idempotency** — creation is **not** idempotent today; after F-3, `(tenant_id, group_id, lesson_number)` uniqueness makes duplicate creation fail safely (409/400), which is the V1 idempotency story.
18. **Historical integrity** — completed/cancelled lessons are terminal; no endpoint deletes lessons; BR-TEA-15 retention intent is restored by F-1's terminal guard.
19. **API contract** — 10 endpoints as tabled in §7; error mapping 400/401/403/404/409/500; `LessonDTO` response shape (including `version`) is stable and test-pinned.
20. **Events/signals** — 9 events, emitted post-commit, `event_version=1`, carrying aggregate ids and curriculum codes. *[Payloads lack `tenant_id` — frozen only after S-3.]*

### POLICY / DECISION REQUIRED (unresolved — do not implement against assumptions)

| # | Question | Blocked item |
|---|---|---|
| P/D-1 | Does `LevelCompleted` remain Teaching's lesson-count signal (certified catalog) with Workflow owning true level completion (BR-056)? | S-3, W-1 |
| P/D-2 | Which session object does Teaching consume, and what enforces once-only consumption? | S-1 |
| P/D-3 | Who owns Group curriculum position (`current_lesson`/`current_unit`): Group, Scheduling's dormant Session, or a Teaching-adjacent read model? | S-2, W-3 |
| P/D-4 | Must integration-event payloads carry `tenant_id` (platform norm says yes)? | S-3 |
| P/D-5 | Is caller-binding of completer identity (`teacher_id` from `current_user`) required at the API, or is permission-gating sufficient for V1? | A-5 |

---

## 18. Scheduling Readiness

**GO WITH CONDITIONS**

Scheduling's own internals (schedule generation, sessions, replacements, holidays) are dormant, decoupled, and can be built without touching Teaching. But Scheduling must not **wire to** Teaching until:

1. **S-1 ratified (ADR)**: session ownership + Teaching consumption contract (reference field, consumption command/event, once-only invariant). Implementation lands later as an additive Teaching change.
2. **S-2 ratified (ADR)**: Group position ownership. The dormant `Session.current_unit/current_lesson` fields must not be revived before this decision.
3. **S-3 ratified (RFC/ADR)**: frozen integration-event payloads (`tenant_id`, `LevelCompleted` semantics, create-vs-reschedule disambiguation).
4. **F-3 landed**: lesson identity uniqueness — consumption mapping must be 1:1 before any session links to a lesson.

No Teaching redesign is required; all Teaching-side work is additive.

---

## 19. Workflow Readiness

**GO WITH CONDITIONS**

1. **S-3 event-contract freeze** — Workflow policies must evaluate stable payloads with tenant context.
2. **P/D-1 decided** — Workflow's `LevelCompletionPolicy` must know whether Teaching's `LevelCompleted` is an input signal (certified) or the verdict (rejected).
3. **Df-8 transport** — a durable dispatch path (or explicit acceptance of in-process subscription wiring) must exist for Workflow to observe Teaching events at all; today zero subscribers are reachable from production wiring.
4. **W-2 interface** — Workflow defines the step-handler interface; Teaching implements handlers additively. No Teaching domain change is authorized by this audit.

---

## 20. Required Decisions

| # | Decision | Why evidence cannot resolve it | Recommended forum |
|---|---|---|---|
| P/D-1 | `LevelCompleted` semantics (Teaching signal vs cross-domain verdict) | Two blueprint artifacts conflict (certified event catalog vs old spec BR-056) | Single contract ADR (§21) |
| P/D-2 | Session ownership + consumption mechanism | Three evidence-supported candidates; choice is architectural policy | Single contract ADR |
| P/D-3 | Group position ownership | Old spec (Group/BR-026), dormant code (Session fields), and certified code (nobody) disagree | Single contract ADR |
| P/D-4 | `tenant_id` in Teaching integration events | Platform norm (attendance/assessment) vs current Teaching payloads | Single contract ADR |
| P/D-5 | API completer-identity binding (BR-TEA-03 effective enforcement) | Certified state accepts optional teacher_id; strictness is policy | Single contract ADR |

No ADR is drafted in this audit. No register is modified. No BCMP number is proposed.

---

## 21. Recommended Next Step

**One act:** Convene a single governance decision pack — one ADR ratifying the Teaching V1 Contract (§17) covering exactly P/D-1…P/D-5 — so that F-1…F-4 can proceed as ordinary certified-surface fixes and Scheduling gains a frozen counterpart contract.

Everything else (fixes, Scheduling, Workflow) waits for that ratification.

---

## 22. Final Verdict

The certified Teaching surface at `fbc6dde` is **structurally sound, fully tested, tenant-safe, and release-capable**. Its genuine gaps are four unenforced certified rules, one handler-level domain bypass, and five unresolved policy decisions — none of which endanger V1 as certified, and all of which are containable without redesign. The dominant risk is **not code** but proceeding into Scheduling with the session/position/event contracts unwritten.

⚠ **TEACHING: CERTIFIED SURFACE VALID — CONTRACT RATIFICATION REQUIRED BEFORE SCHEDULING WIRES IN.**

---
---

# FINAL OUTPUT FORMAT

**EDUNOVA V1 — TEACHING GAP CLOSURE AUDIT**

- Baseline: edunova-erp @ fbc6ddee2fe90dd530e73575e447c0bc58ef71d9
- HEAD: fbc6dde (`docs(bcmp-015): record stage-7 certification`)
- Working tree: 1 modified non-Teaching file (PROJECT_STATUS.yaml) + untracked governance docs; Teaching surface untouched
- Dev DB mutation: 0
- Code changes: 0
- Test changes: 0
- Schema/migration changes: 0
- API changes: 0
- Register/ADR/Constitution changes: 0

**Teaching status:**
- 🟢 KEEP: 10 (K-1…K-10 — lifecycle, events, tenant isolation, locking, API, UoW, migration, tests, decoupling, DTO contract)
- 🟡 FIX FOR V1: 4 (F-1 note-path domain bypass/BR-TEA-15 · F-2 cross-BC reference validation BR-TEA-01/11 · F-3 lesson identity uniqueness BR-TEA-02 · F-4 milestone-totals contract pin)
- 🔵 REQUIRED BEFORE SCHEDULING: 3 (S-1 session ownership/consumption · S-2 Group position ownership · S-3 integration-event freeze)
- 🟣 WORKFLOW-OWNED: 3 (W-1 LevelCompletionPolicy · W-2 step handlers/sequencing · W-3 position advancement reaction)
- ⚪ DEFER: 10 (Df-1…Df-10)
- 🔴 BLOCKERS: 0

**Previous findings:**
- Confirmed: 2 (assessment signal consumption; teacher assignment consistency)
- Partially resolved: 1 (progress ownership conflict with Group → decision required)
- Outdated/false: 3 (auto student progress; session dedup as stated; attendance interaction)
- Unknown: 0 (3 additional items NOT FOUND: assessment prerequisite enforcement, workflow integration, lesson/session consistency — all correctly absent from certified baseline; P-1 carries the one open decision)

**Scheduling readiness:** GO WITH CONDITIONS (S-1, S-2, S-3 ratified + F-3 landed)

**Workflow readiness:** GO WITH CONDITIONS (S-3 freeze, P/D-1 decided, durable transport, W-2 interface)

**V1 readiness:** GO WITH CONDITIONS (F-1…F-4 landed or explicitly accepted with §17 contract notes)

**Recommended next act:**
Ratify the Teaching V1 Contract via one governance decision pack (single ADR covering P/D-1…P/D-5: LevelCompleted semantics, session ownership/consumption, Group position ownership, event tenant context, completer-identity binding).

**FINAL VERDICT:** ⚠
