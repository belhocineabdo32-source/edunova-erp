# EDUNOVA V1 — TEACHING CONTRACT RATIFICATION / DECISION PACK

| | |
|---|---|
| **Act type** | Governance / decision-pack preparation — READ-ONLY. No implementation authorized. |
| **Repository** | `edunova-erp` @ HEAD `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` |
| **Inputs** | `verification/EDUNOVA_V1_TEACHING_GAP_CLOSURE_AUDIT.md` (complete) · ADR-041 + ratification review + board ratification · TEACHING_* governance series (certified) · live repository evidence · executed test baseline |
| **Date** | 2026-08-12 |
| **Mutations** | 0 code / 0 tests / 0 schema / 0 migrations / 0 API / 0 seeds / 0 DB / 0 commits. Only this governance artifact is created. |

---

## 1. Executive Summary

The five decision items P/D-1…P/D-5 are **explicitly defined** in the authoritative source (`EDUNOVA_V1_TEACHING_GAP_CLOSURE_AUDIT.md` §17, lines 360–364; corroborated §20). No definition is missing, and **none was invented**.

However, **none of the five decisions has an evidence-backed resolution**. Each is classified **BOARD DECISION REQUIRED**, and two are additionally **CONTRADICTED BY CURRENT EVIDENCE** at the repository level:

- **Session ownership is contradicted**: production code has Attendance creating and persisting `learning_sessions` (with a live API and table), while the blueprint assigns session ownership to Scheduling (BCMP-013 — NOT AUTHORIZED, dormant).
- **`LevelCompleted` semantics are contradicted**: the certified TEACHING_EVENT_CATALOG (frozen 2026-07-28) defines it as a Teaching milestone signal consumed by Assessment (→ create FinalAssessment READY); the old TEACHING_DOMAIN_SPEC BR-056 defines level completion as a cross-domain verdict owned by a Workflow `LevelCompletionPolicy`.

Because the ratification gate requires **unambiguous** session ownership, position ownership, event ownership/payload, and Teaching/Scheduling + Teaching/Workflow boundaries — and all four are currently ambiguous or contradicted — the contract is:

**FINAL STATUS: NOT READY FOR RATIFICATION.**

This pack does not manufacture a decision. It presents the exact evidence, the exact contradiction, and the exact question the Board must answer for each P/D item.

---

## 2. Baseline Integrity

| Check | Evidence | Result |
|---|---|---|
| HEAD | `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (`docs(bcmp-015): record stage-7 certification`) | ✅ matches mandated baseline |
| Working tree | `M PROJECT_STATUS.yaml` (pre-existing, non-Teaching) + untracked governance docs incl. this act's inputs | ✅ no Teaching impact |
| Teaching surface | zero tracked modifications since audit; audit verified 157/157 teaching-scoped + 2,528/2,528 full suite | ✅ frozen |
| ADR-041 | FROZEN, FULLY RATIFIED (RT-1…RT-9 CONFIRMED); implementation NOT AUTHORIZED; BCMP-013 Scheduling NOT AUTHORIZED | ✅ cited, not re-litigated |
| Dev DB | untouched (no connection made during this act) | ✅ 0 mutations |

---

## 3. Source Authority

Order of authority used (per mandate):

1. **Current repository evidence** — `app/domains/teaching/`, `app/api/v1/lessons.py`, `app/infrastructure/persistence/teaching/`, `app/domains/attendance/`, `app/domains/group/`, `app/domains/scheduling/` (dormant), migrations.
2. **Completed Teaching Gap Closure Audit** — `verification/EDUNOVA_V1_TEACHING_GAP_CLOSURE_AUDIT.md` — **the authoritative definition source for P/D-1…P/D-5**.
3. **ADR-041 + ratification records** — `docs/architecture/adr/ADR-041-teacher-domain-modernization.md`, `verification/ADR_041_RATIFICATION_REVIEW.md`, `verification/ADR_041_BOARD_RATIFICATION.md` — corroborate teacher-snapshot and Scheduling-reservation facts; **do not define P/D items**.
4. **Certified BC contracts** — `edunova-blueprint/governance/TEACHING_*.md` (boundary review, certification, event catalog, policy catalog, state machine, traceability matrix).
5. **Explicit architecture docs** — ADR-021 (core freeze), ADR-027 (tenancy), ADR-028 (tenant/concurrency/additive), ADR-030 (Group production anchor), ADR-032 (Attendance production anchor), BCMP-013 reservation records.
6. **Tests** — 157 teaching-scoped + full suite executed green at audit time (unchanged at this HEAD).

**Where an authority conflicts, the conflict is reported; it is not silently resolved.**

---

## 4. P/D-1 Definition

**Source (verbatim):** audit §17 line 360: *"Does `LevelCompleted` remain Teaching's lesson-count signal (certified catalog) with Workflow owning true level completion (BR-056)?"* — blocked items **S-3, W-1**.

**Evidence supporting:**
- Certified catalog (`TEACHING_EVENT_CATALOG.md` §9, frozen 2026-07-28): `LevelCompleted` = Integration, Producer = Teaching BC `Lesson.complete()` milestone check, Consumer = **Assessment BC** (action: create FinalAssessment status=READY), idempotency key `program_code + level_code + occurred_at`.
- Code matches catalog: `app/domains/teaching/entities/lesson.py:_check_milestones` emits `LevelCompleted` when `lesson_number == level_last_lesson_number` (caller-supplied total); payload `lesson_id, program_code, level_code, completed_at` — no `tenant_id`, no assessment fields.
- Old spec (`TEACHING_DOMAIN_SPEC.md` BR-056): *"A Level is complete only when all its Units are completed and all Unit Tests and Final Assessment are passed… enforced by the Workflow Engine via a `LevelCompletionPolicy`"* — a **verdict** semantic, not a start signal.
- ADR-041 §18: Workflow island = dormant, no owner, retained inert.

**Current implementation state:** Teaching emits lesson-count `LevelCompleted`; zero consumers wired (in-memory publisher, zero subscribers — audit §8).

**Dependency:** S-3 (event freeze) and W-1 (workflow-owned LevelCompletionPolicy) both hang on this decision.

**Classification:** **CONTRADICTED BY CURRENT EVIDENCE** (certified catalog vs old-spec BR-056 disagree on the meaning of the event; code follows the catalog) → **BOARD DECISION REQUIRED** to pick the binding semantic.

**Consequences:** Teaching — decides whether the event name/meaning must be narrowed (e.g., `AllLessonsTaught`) or kept; Scheduling — LevelCompleted is Assessment-facing, not Scheduling-facing, so impact is indirect (event freeze); Workflow — decides whether Workflow implements `LevelCompletionPolicy` consuming Teaching signal + Assessment results (BR-056) or whether Assessment consumes directly (catalog).

**Implementation required:** No, pending decision. **Changes certified surface:** Yes — the integration-event semantic (S-3) is a certified-surface contract change requiring RFC per ADR-021; the decision itself changes no code.

---

## 5. P/D-2 Definition

**Source (verbatim):** audit §17 line 361: *"Which session object does Teaching consume, and what enforces once-only consumption?"* — blocked item **S-1**.

**Evidence supporting:**
- Production: `POST /sessions` (`app/api/v1/attendance.py:203`) creates `LearningSession` via `CreateLearningSessionHandler` with `_LearningSessionReferenceValidator(GroupRepository(db))`; table `learning_sessions` (BCMP-005 additive: `tenant_id`, `version`) with columns `group_id, starts_at, duration_minutes, room, lesson (free-text), homework, notes` — **no `teacher_id`, no `lesson_id`, no session-type, no position**.
- Dormant: `app/domains/scheduling/entities/session.py` (BCMP-013, NOT AUTHORIZED) has `schedule_id, group_id, date, start_time, end_time, teacher_id, room, status, session_type, current_unit, current_lesson` — unwired, no table, no API.
- Teaching: **zero** session references; `lessons` table has **no `session_id`**; no consumption command/event; no dedup mechanism (audit §11).
- ADR-041 §18 / POST_BCMP015 §7: Scheduling dormant island, BCMP-013 NOT AUTHORIZED, reservation intact.

**Current implementation state:** Sessions are created and persisted by **Attendance** today. Teaching has no linkage. Scheduling is dormant.

**Dependency:** none upstream; S-1 itself blocks Scheduling gate.

**Classification:** **BOARD DECISION REQUIRED** — and the underlying production-vs-blueprint ownership split is a **contradiction** (see §9).

**Consequences:** Teaching — determines future additive surface (session_id column, consumption command/event, once-only invariant); Scheduling — determines whether its dormant Session entity is revived, replaced, or bridged to Attendance's LearningSession; Attendance — determines whether `learning_sessions` remains the session owner or is consumed by a Scheduling bridge.

**Implementation required:** No, pending decision. **Changes certified surface:** Yes (future additive Teaching change; integration event/contract change per ADR-021 RFC).

---

## 6. P/D-3 Definition

**Source (verbatim):** audit §17 line 362: *"Who owns Group curriculum position (`current_lesson`/`current_unit`): Group, Scheduling's dormant Session, or a Teaching-adjacent read model?"* — blocked items **S-2, W-3**.

**Evidence supporting:**
- Production Group (`app/domains/group/entities/group.py`, ADR-030): **0** position fields (`grep -c` = 0).
- Production Teaching (`lesson.py`): **0** position fields (lesson_number is identity, not tracking).
- Production Attendance (`learning_sessions`): **0** position columns.
- Dormant Scheduling: **both** `schedule.py` (lines 167–168, 207–208) **and** `session.py` carry `current_unit`/`current_lesson`.
- Blueprint old spec: Group owns authoritative current position (BR-026).

**Current implementation state:** Position is owned by **nobody** in production; claimed by two dormant entities + one blueprint rule.

**Dependency:** S-2 (Scheduling) and W-3 (Workflow position-advancement reaction) both hang on this.

**Classification:** **BOARD DECISION REQUIRED** (four-way claim on an unowned property; no evidence resolves it).

**Consequences:** Teaching — position must NOT be added to Lesson without ratification; Scheduling — dormant entities' position fields must not be revived before decision; Workflow — the "advance position on completion" reaction belongs to the ratified owner, orchestrated by Workflow (W-3).

**Implementation required:** No. **Changes certified surface:** Only if a later additive change implements the ratified owner.

---

## 7. P/D-4 Definition

**Source (verbatim):** audit §17 line 363: *"Must integration-event payloads carry `tenant_id` (platform norm says yes)?"* — blocked item **S-3**.

**Evidence supporting:**
- Platform norm: `app/domains/attendance/events/attendance_recorded.py:19` (`tenant_id: str`), `app/domains/assessment/events/assessment_scheduled.py:20` (`tenant_id: str`) — certified peers carry tenant context.
- Teaching events: **none** of the 9 events carries `tenant_id` (verified all 9 payloads; e.g., `UnitCompleted` = lesson_id, program_code, level_code, unit_number, completed_at).
- Certified catalog payloads list only `event_id, aggregate_id, occurred_at` + curriculum codes — no `tenant_id` field.
- Catalog §Event Storage: events intended for an `outbox` table — **not implemented** (no outbox; in-memory publisher, zero subscribers — audit §8).

**Current implementation state:** Payloads lack tenant context; no durable transport exists.

**Dependency:** S-3; part of the same event-freeze as P/D-1.

**Classification:** **BOARD DECISION REQUIRED** (norm vs current certified payloads; changing payload = integration-contract change per ADR-021).

**Consequences:** Teaching — additive payload field (event_version bump per catalog versioning rules); Scheduling/Workflow — multi-tenant consumers need tenant context before wiring.

**Implementation required:** No, pending decision. **Changes certified surface:** Yes if ratified (integration event payload contract).

---

## 8. P/D-5 Definition

**Source (verbatim):** audit §17 line 364: *"Is caller-binding of completer identity (`teacher_id` from `current_user`) required at the API, or is permission-gating sufficient for V1?"* — blocked item **A-5**.

**Evidence supporting:**
- `app/api/v1/lessons.py` complete endpoint: `teacher_id=data.teacher_id or ""` — the domain check (`lesson.complete(teacher_id=...)` vs assigned/substitute) is **skipped when the caller omits teacher_id**.
- Domain rule BR-TEA-03 is enforced **only when a teacher_id is supplied** (audit §6 A-5).
- Authorization: `teaching.update` permission gate is the effective enforcement today.
- ADR-041 RT-4 (Teacher BC owns profile; lessons keep snapshot strings by design — teacher history survives) corroborates that lesson teacher fields are **snapshots**, not live references.

**Current implementation state:** Permission-gating only; completer binding optional.

**Dependency:** none upstream; related to F-2 (teacher reference validation) but distinct (identity binding vs reference existence).

**Classification:** **BOARD DECISION REQUIRED** (strictness is policy; certified state accepts the optional path).

**Consequences:** Teaching — if ratified, `CompleteLessonCommand.teacher_id` is bound from `ICurrentUser` at the API (application-layer change only); Scheduling/Workflow — none directly; audit-trail quality improves for consumers.

**Implementation required:** No, pending decision. **Changes certified surface:** Yes (Teaching API behavior — application layer only; response contract unchanged).

---

## 9. Session Ownership (Question A)

**Production evidence (authoritative today):**

| Question | Evidence-backed answer |
|---|---|
| Who creates Session? | **Attendance BC** — `POST /sessions` (`app/api/v1/attendance.py:203`, permission `attendance.create`) → `CreateLearningSessionHandler` |
| Who owns Session persistence? | **Attendance BC** — `learning_sessions` table (BCMP-005 additive tenant/version) |
| Who assigns Teacher? | **NOBODY** — no `teacher_id` column in `learning_sessions`; dormant Scheduling `Session.teacher_id` has no production path |
| Who assigns Room? | **Attendance** — free-text `room` column, set at session create |
| Who links Session to Group? | **Attendance** — `group_id` + `_LearningSessionReferenceValidator` (group existence, 404 on missing) |
| Who links Session to Lesson? | **NOBODY** — `lesson` is free-text VARCHAR(255); **no `lesson_id` anywhere** (ADR-032 R-8: attendance anchors to `learning_sessions`, NOT `lessons`) |
| Who records Attendance? | **Attendance BC** — `AttendanceRecord` with `session_id` FK to `LearningSession` |
| Can a Session be consumed by more than one Lesson? | **UNDEFINED** — no consumption mechanism exists |
| What makes a Session consumed? | **UNDEFINED** — no consumption command/event/state |
| What prevents duplicate consumption? | **NOTHING** — no mechanism, no constraint, no invariant |

**Blueprint intent (contradicting):** Scheduling owns session creation/modification/cancellation/makeup/carry-forward (old spec BR-051; BCMP-013 reservation) — **NOT AUTHORIZED, dormant**.

**Verdict:** Session ownership is **contradicted between production (Attendance) and blueprint (Scheduling)** and **unresolved for consumption**. P/D-2 is the exact decision required. No answer is manufactured here.

---

## 10. Group Position Ownership (Question B)

| Question | Evidence-backed answer |
|---|---|
| Who owns lesson/session position? | **NOBODY in production** — Group (0 fields), Teaching Lesson (0 fields), Attendance (0 columns) |
| Is position a Group property? | Blueprint claim only (old spec BR-026); **not in certified Group entity** (ADR-030) |
| Is position a Schedule property? | Dormant claim only — `schedule.py:167–168,207–208` carry `current_unit`/`current_lesson`; unwired |
| Is position a Session property? | Dormant claim only — `session.py` carries `current_unit`/`current_lesson`; unwired |
| Is position a Teaching/Lesson property? | **NO** — `lesson_number` is identity, not position tracking |
| Which component is authoritative? | **UNDECIDED** — P/D-3 |

**Verdict:** Position is an **unowned production property with four claimants** (Group-BR-026 blueprint, dormant Schedule, dormant Session, unassigned). Unambiguous ownership requires the P/D-3 Board decision.

---

## 11. Event Contract (Question C)

| Event | Type (catalog) | Payload (code-verified) | tenant_id | Producer | Documented consumer | Code consumer |
|---|---|---|---|---|---|---|
| `LessonScheduled` (create **and** reschedule) | internal | lesson_id, group_id, lesson_number, level_code, program_code, teacher_id, date, start_time | ❌ | Lesson.create / reschedule | — (state machine) | none |
| `LessonStarted` | internal | lesson_id, group_id, lesson_number, teacher_id, started_at | ❌ | Lesson.begin | — | none |
| `LessonCompleted` | internal | lesson_id, group_id, lesson_number, level_code, program_code, unit_number, teacher_id, topic, materials_covered, completed_at | ❌ | Lesson.complete | — | none |
| `LessonCancelled` | internal | lesson_id, group_id, lesson_number, reason | ❌ | Lesson.cancel | — | none |
| `LessonPostponed` | internal | lesson_id, group_id, lesson_number, reason | ❌ | Lesson.postpone | — | none |
| `TeacherReplaced` | internal | lesson_id, group_id, lesson_number, original_teacher_id, substitute_teacher_id | ❌ | Lesson.replace_teacher | — | none |
| `UnitCompleted` | **integration** | lesson_id, program_code, level_code, unit_number, completed_at | ❌ | Lesson.complete milestone | **Assessment** (create AssessmentSessions READY) | **none** |
| `LevelMidpoint` | **integration** | lesson_id, program_code, level_code, completed_at | ❌ | Lesson.complete milestone | **Assessment** (create MidpointAssessment READY) | **none** |
| `LevelCompleted` | **integration** | lesson_id, program_code, level_code, completed_at | ❌ | Lesson.complete milestone | **Assessment** (create FinalAssessment READY) | **none** |

**Event ownership:** Teaching owns emission; catalog names Assessment as the sole integration consumer; **Workflow appears nowhere in the certified catalog** (BR-056's Workflow role is old-spec only).

**`LevelCompleted` semantics:** Catalog = start signal for FinalAssessment (Teaching emits on lesson count). BR-056 = cross-domain verdict (needs all assessments passed). **Contradiction — P/D-1.**

**Domain vs integration events:** Catalog classifies 6 internal + 3 integration. Code has no transport distinction (all in-memory, post-commit, zero subscribers). Catalog's `outbox` storage clause is **unimplemented** — payload freeze is therefore the only stable surface today.

**Payload stability:** Payloads are stable and test-pinned, **except** the two P/D items: no `tenant_id` (P/D-4) and `LessonScheduled` doubles as create+reschedule (audit D-5) — the catalog does not define a reschedule variant, so consumers cannot distinguish.

**Verdict:** Freezeable **only after** P/D-1 and P/D-4 are decided. Currently **not unambiguous**.

---

## 12. Teaching / Scheduling Boundary

**Evidence:**
- Teaching: no session reference, no session_id column, no consumption surface (audit §11).
- Scheduling: dormant domain-only island; BCMP-013 NOT AUTHORIZED (ADR-041 §18; POST_BCMP015 §7: "0 producers/consumers, 0 tables"); its Session/Schedule entities carry position fields and teacher_id/room — none wired.
- Attendance: production session owner (see §9).
- No code coupling between Teaching and Scheduling in either direction (audit §8).

**Boundary statement (evidence-only):** Today the boundary is **vacuous** — the two BCs do not interact. The intended boundary (Scheduling generates; Teaching consumes via a once-only link) is **blueprint intent only** and requires P/D-2 (which session object, which consumption mechanism, what enforces once-only) before it can be stated as contract.

**Verdict:** **Not ratifiable as-is.** Unambiguous Teaching/Scheduling boundary = P/D-2 decision + subsequent additive contract.

---

## 13. Teaching / Workflow Boundary (Question D)

**Teaching owns (exact evidence):**
- Lesson aggregate + 5-state lifecycle (`lesson.py`, `LessonStatus`).
- 9 event emissions at defined triggers (catalog + code).
- BR-TEA-01…15 rule set (certified traceability matrix; 4 rules partially/not enforced — F-1…F-4).
- No workflow sequencing, no step handlers, no workflow imports (audit §13; old-spec BR-055 respected by construction).

**Workflow owns (exact evidence):**
- Nothing in production: domain island dormant, no owner, retained inert (ADR-041 §18; POST_BCMP015 §7: "Workflow island (1,647 LOC, 0 consumers, no tables — dormant skeleton)").
- Blueprint intent: sequencing/transitions/conditions (BR-055) and `LevelCompletionPolicy` (BR-056) — **old-spec only, contradicted by the certified catalog's direct Assessment consumption** (P/D-1).

**Scheduling owns (exact evidence):**
- Nothing in production (dormant, BCMP-013 NOT AUTHORIZED).
- Blueprint intent: session generation/modification/cancellation/makeup/carry-forward (BR-051) — contradicted by production Attendance session ownership (P/D-2).

**Verdict:** No business rule may be moved between BCs by this pack. The boundary questions are exactly P/D-1 (Workflow vs Assessment role in level completion) and P/D-2 (Scheduling vs Attendance session ownership) — both **BOARD DECISION REQUIRED**.

---

## 14. Tenant Contract (Question E)

| Confirm | Evidence | Status |
|---|---|---|
| Tenant isolation | Every Teaching repo query `_scoped()`; unscoped writes refused; cross-tenant 403 (probe pattern); tests pass | ✅ CONFIRMED |
| Tenant ownership of Teaching | `lessons.tenant_id` NOT NULL, indexed, stamped from `get_current_tenant` at create; ADR-027 school=tenant 1:1 | ✅ CONFIRMED |
| Tenant propagation in events | **ABSENT** — no Teaching event carries `tenant_id`; peers (attendance, assessment) do | ❌ GAP (P/D-4) |
| Cross-tenant event safety | Currently moot (zero subscribers, in-memory); becomes a real risk once consumers wire in without tenant context | ⚠ CONDITIONAL (P/D-4) |

**Verdict:** Persistence tenancy is certified and sound. Event tenancy is the open P/D-4 decision.

---

## 15. Version / Concurrency Contract (Question F)

| Confirm | Evidence | Status |
|---|---|---|
| Optimistic locking | `update()` guarded `WHERE id AND version = base_token`; rowcount 0 → `ConflictError` → 409 | ✅ CONFIRMED |
| Version increment behavior | Every domain transition (`begin/complete/cancel/postpone/reschedule/replace_teacher`) increments `_concurrency_token` | ✅ CONFIRMED |
| Terminal-state mutation behavior | Domain methods guard terminal states (`validate_transition`, `is_terminal` in `replace_teacher`); **exception: note path** | ⚠ PARTIAL (F-1) |
| Note mutation behavior | `AddLessonNoteHandler` writes `lesson.teacher_notes` directly: no version increment, no event, no terminal guard — defeats optimistic lock for notes; mutates COMPLETED/CANCELLED lessons (BR-TEA-15 violation) | ❌ GAP (F-1) |
| Lesson update behavior | All other updates flow through domain methods with version increment + event emission | ✅ CONFIRMED |

**Verdict:** Concurrency contract is sound except the note path (F-1) — a defect-repair candidate independent of P/D decisions.

---

## 16. Teaching V1 Contract Table

| Contract | Owner | Consumer | Evidence | Status |
|---|---|---|---|---|
| Lesson | Teaching (sole aggregate) | Teaching API/Assessment (via events) | audit §3, §5 | ✅ KEEP |
| Session | **CONTRADICTED**: Attendance (production) vs Scheduling (blueprint, dormant) | Attendance records; Teaching consumption UNDEFINED | §9; P/D-2 | 🔴 DECISION REQUIRED |
| Teacher assignment | Teaching holds **snapshot strings** (teacher_id/teacher_name/substitute) by design; Teacher BC owns business representation (ADR-041 RT-4) | Teaching completion check (BR-TEA-03, optional); F-2 validation gap | ADR-041 §1/RT-4; audit F-2 | ⚠ FIX CANDIDATE (F-2) |
| Group relation | Teaching references `group_id` (string); no existence/active validation (BR-TEA-01 unenforced) | none | audit F-2; BR-TEA-01 | ⚠ FIX CANDIDATE (F-2) |
| Student/Enrollment | **No relationship** in certified Teaching (group-level only) | — | audit §10 | ✅ KEEP (absence confirmed) |
| Attendance | Attendance owns sessions + records; **no link to Teaching** (free-text `lesson`; ADR-032 R-8) | — | §9 | ✅ KEEP (absence confirmed) |
| Assessment | Teaching emits 3 integration events; Assessment documented consumer (catalog) — **0 wired consumers** | Assessment (documented) | §11 | 🔴 P/D-1 + S-3 |
| Progress | Teaching = lesson lifecycle + milestone events (group-level) | Assessment (documented) | audit §10, §17 | ✅ KEEP |
| Position | **NOBODY in production**; 4 claimants | — | §10; P/D-3 | 🔴 DECISION REQUIRED |
| Events | Teaching emits (9); payloads lack tenant_id; catalog = contract | Assessment (documented, unwired) | §11; P/D-1/P/D-4 | 🔴 FREEZE PENDING |
| Workflow | **Nothing** (dormant island; BR-055/BR-056 old-spec) | — | §13; P/D-1 | 🔴 DECISION REQUIRED |
| Scheduling | **Nothing** (dormant; BCMP-013 NOT AUTHORIZED) | — | §12; P/D-2 | 🔴 DECISION REQUIRED |

---

## 17. F-1…F-4 Assessment

These are the audit's 🟡 FIX FOR V1 findings. They are evaluated **separately**; this pack does **not** authorize their implementation.

| Finding | Evidence | Depends on P/D? | Can proceed independently? | Authorization needed |
|---|---|---|---|---|
| **F-1** — Note-path domain bypass (no version increment, no event, no terminal guard; BR-TEA-15 violation) | audit §6 A-1; §15 above | **No** — pure Teaching defect repair | **Yes** — independent of all P/D decisions | Separate defect-repair authorization (ADR-021 "critical bug fix" class; no new ADR required) |
| **F-2** — Missing cross-BC reference validation (BR-TEA-01 group; BR-TEA-11 substitute) | audit §6 A-2; BR-TEA matrix | **Partially** — teacher-reference validation interacts with ADR-041 RT-4/Teacher BC state (snapshot vs live); group validation is independent | Group-validation part: **Yes**. Teacher part: **No** until Teacher BC modernization state is settled (ADR-041 implementation not authorized) | **RFC/ADR required** (new cross-context dependency per ADR-021) |
| **F-3** — Lesson identity uniqueness (`(tenant_id, group_id, lesson_number)`); BR-TEA-02 | audit §5 D-1, §6 A-3 | **No** — additive index + create-time check | **Yes** — independent | No ADR for additive index; numbering policy note goes in the ratified Contract |
| **F-4** — Milestone-totals contract unpinned (caller-supplied `unit_last_lesson_number`/`level_last_lesson_number`) | audit §5.2 | **No** — documentation + optional validation | Documentation: **Yes**. Hard validation: needs Program read model (deferred) | No ADR for documentation; validation would need RFC (cross-BC read) |

**Verdict:** F-1, F-3, and F-4-documentation are P/D-independent and could proceed under separate authorization. F-2 is split (group part independent; teacher part blocked on ADR-041 implementation state). **No implementation is authorized by this pack.**

---

## 18. Ratification Matrix

| Gate requirement | Status | Evidence |
|---|---|---|
| P/D-1…P/D-5 explicitly defined | ✅ **CONFIRMED** — audit §17 lines 360–364 (verbatim quoted in §4–§8) | source found; not invented |
| No unresolved ownership contradiction | ❌ — session ownership contradicted (Attendance-prod vs Scheduling-blueprint); `LevelCompleted` semantics contradicted (catalog vs BR-056) | §9, §11 |
| Session ownership unambiguous | ❌ — P/D-2 unresolved | §9 |
| Position ownership unambiguous | ❌ — P/D-3 unresolved (4 claimants) | §10 |
| Event ownership/payload unambiguous | ❌ — P/D-1 + P/D-4 unresolved (no tenant_id; LevelCompleted meaning; create-vs-reschedule ambiguity) | §11 |
| Teaching/Workflow boundary unambiguous | ❌ — P/D-1 unresolved (BR-056 vs catalog) | §13 |
| Teaching/Scheduling boundary unambiguous | ❌ — P/D-2 unresolved (no consumption contract) | §12 |

**FINAL STATUS: NOT READY FOR RATIFICATION.**

No decision is manufactured. The correct outcome is: the Board must answer P/D-1…P/D-5 before the contract can be ratified.

---

## 19. Scheduling Gate

**Can Scheduling implementation begin after this decision pack? — HOLD**

Exactly what remains unresolved:
1. **P/D-2** — which session object Teaching consumes; who owns session creation (production Attendance vs blueprint Scheduling); once-only consumption invariant. Scheduling cannot safely define its session model against an unratified owner.
2. **P/D-3** — position ownership; dormant `Session`/`Schedule` position fields must not be revived before this decision.
3. **P/D-1 + P/D-4** — event contract freeze (LevelCompleted semantics; tenant context) before any Scheduling-side reactions wire in.
4. **F-3** — lesson identity uniqueness must land before consumption mapping can be 1:1.

Additionally: BCMP-013 remains **NOT AUTHORIZED** (ADR-041 §18, POST_BCMP015 §7). This pack does not authorize it.

---

## 20. Workflow Gate

**Can Workflow integration proceed? — HOLD**

Exactly what remains unresolved:
1. **P/D-1** — `LevelCompleted` semantics: Workflow-owned `LevelCompletionPolicy` (BR-056) vs direct Assessment consumption (certified catalog). Workflow cannot implement a level-completion policy against a contradicted signal meaning.
2. **P/D-4** — event payload freeze (tenant context).
3. **Transport** — no outbox/durable subscribers exist (catalog's outbox clause unimplemented); Workflow has no way to observe Teaching events today.
4. **W-2** — step-handler interface is undefined (Workflow-side design, not Teaching).

Workflow remains a dormant island with no owner (ADR-041 §18). This pack does not change that.

---

## 21. V1 Gate

**Does Teaching require implementation changes before EduNova v1? — GO WITH CONDITIONS**

- The certified Teaching surface (Lesson lifecycle, tenant isolation, locking, API, 2,528 green tests) is **V1-capable as-is** (0 blockers per audit).
- Conditions: F-1 (note-path domain bypass), F-3 (lesson identity uniqueness), and F-4 (contract documentation) are **recommended** to land before V1 — each under its **own separate authorization**, not by this pack. F-2's group-validation part is recommended with an RFC; its teacher part waits on ADR-041 implementation state.
- The P/D decisions do **not** gate V1 of the certified Teaching surface; they gate Scheduling/Workflow wiring.

---

## 22. Remaining Decisions

| # | Decision (verbatim question) | Source | Classification | Blocks |
|---|---|---|---|---|
| P/D-1 | Does `LevelCompleted` remain Teaching's lesson-count signal (certified catalog) with Workflow owning true level completion (BR-056)? | audit §17:360 | CONTRADICTED BY CURRENT EVIDENCE → BOARD DECISION REQUIRED | S-3, W-1 |
| P/D-2 | Which session object does Teaching consume, and what enforces once-only consumption? | audit §17:361 | BOARD DECISION REQUIRED (production/blueprint contradiction) | S-1 |
| P/D-3 | Who owns Group curriculum position: Group, Scheduling's dormant Session, or a Teaching-adjacent read model? | audit §17:362 | BOARD DECISION REQUIRED (4 claimants) | S-2, W-3 |
| P/D-4 | Must integration-event payloads carry `tenant_id` (platform norm says yes)? | audit §17:363 | BOARD DECISION REQUIRED (norm vs certified payloads) | S-3 |
| P/D-5 | Is caller-binding of completer identity required at the API, or is permission-gating sufficient for V1? | audit §17:364 | BOARD DECISION REQUIRED | A-5, F-2(teacher part) |

---

## 23. Governance Recommendation

**One recommendation (not created here):** A single Board decision act — an ADR (or Board minute) answering P/D-1…P/D-5 with the evidence above, followed by re-running this ratification gate. If the Board ratifies:
- P/D-1 → catalog semantics (Teaching signal; Assessment consumer; Workflow excluded or explicitly assigned `LevelCompletionPolicy`),
- P/D-2 → one session owner + one consumption mechanism + once-only invariant,
- P/D-3 → one position owner,
- P/D-4 → tenant context in integration payloads (event_version bump per catalog rules),
- P/D-5 → completer binding or permission-gating,

then the Teaching V1 Contract table (§16) becomes ratifiable, and F-1…F-4 may proceed under separate authorizations.

This pack: **creates no ADR, no BCMP-016, no register change, no implementation authorization.** BCMP-013 reservation untouched.

---

## 24. Final Verdict

The P/D-1…P/D-5 definitions exist and are quoted verbatim from the authoritative audit. The ratification **cannot proceed** because four of the five decisions are unresolved Board matters and two are contradicted by live repository evidence (session ownership; `LevelCompleted` semantics). The correct, non-manufactured outcome is recorded: **NOT READY FOR RATIFICATION**, with Scheduling and Workflow gates at **HOLD** until the Board decides.

⚠ **CONTRACT NOT READY — BOARD DECISIONS P/D-1…P/D-5 REQUIRED. NO IMPLEMENTATION AUTHORIZED.**

---

# FINAL OUTPUT

**EDUNOVA V1 — TEACHING CONTRACT RATIFICATION**

Baseline:
- HEAD: `fbc6dde` (`docs(bcmp-015): record stage-7 certification`) — verified
- Working tree: `M PROJECT_STATUS.yaml` (pre-existing, non-Teaching); untracked governance docs only
- Code changes: **0**
- Test changes: **0**
- Schema/migration changes: **0**
- API changes: **0**
- DB mutations: **0**
- Governance changes: **0** (only this decision-pack artifact created)

P/D decisions:
- P/D-1: **CONTRADICTED BY CURRENT EVIDENCE → BOARD DECISION REQUIRED** (certified catalog: Teaching signal → Assessment FinalAssessment READY; old-spec BR-056: Workflow LevelCompletionPolicy verdict)
- P/D-2: **BOARD DECISION REQUIRED** (session ownership contradicted: Attendance-prod vs Scheduling-blueprint; consumption mechanism undefined)
- P/D-3: **BOARD DECISION REQUIRED** (position unowned in production; 4 claimants: Group-BR-026, dormant Schedule, dormant Session, unassigned)
- P/D-4: **BOARD DECISION REQUIRED** (platform norm carries tenant_id; certified Teaching payloads do not)
- P/D-5: **BOARD DECISION REQUIRED** (permission-gating today; completer binding is policy)
- All five: **explicitly defined in authoritative source — NOT invented, NOT missing**

Contract status:
- Session ownership: **NOT UNAMBIGUOUS** (Attendance owns production; Scheduling blueprint intent; consumption undefined)
- Position ownership: **NOT UNAMBIGUOUS** (nobody in production; 4 claimants)
- Event contract: **NOT FREEZEABLE** (no tenant_id; LevelCompleted semantics contradicted; create-vs-reschedule ambiguity; outbox unimplemented)
- Scheduling boundary: **NOT RATIFIABLE** (vacuous today; P/D-2 required)
- Workflow boundary: **NOT RATIFIABLE** (dormant; P/D-1 required)
- Tenant contract: **CONFIRMED** for persistence; **OPEN** for events (P/D-4)
- Concurrency contract: **CONFIRMED** except note path (F-1)

F-1…F-4:
- F-1: P/D-independent defect repair; separate authorization required; **not authorized here**
- F-2: split — group part P/D-independent (RFC); teacher part blocked on ADR-041 implementation state; **not authorized here**
- F-3: P/D-independent additive uniqueness fix; separate authorization required; **not authorized here**
- F-4: documentation P/D-independent; hard validation deferred (Program read model); **not authorized here**

Scheduling: **HOLD** (P/D-2, P/D-3, event freeze, F-3; BCMP-013 NOT AUTHORIZED — untouched)

Workflow: **HOLD** (P/D-1, P/D-4, no transport/outbox, W-2 interface undefined; island remains dormant, ownerless)

Teaching V1: **GO WITH CONDITIONS** (certified surface V1-capable, 0 blockers; conditions = F-1/F-3/F-4-doc under separate authorization; F-2 group part via RFC)

Ratification: **NOT READY**

Recommended next act:
Board decision act answering P/D-1…P/D-5 (single ADR/Board minute, evidence-cited), then re-run this ratification gate; no implementation of any kind begins before that decision and the subsequent separate authorizations.

FINAL VERDICT: ⚠
