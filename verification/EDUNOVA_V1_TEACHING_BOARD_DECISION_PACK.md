# EDUNOVA V1 — TEACHING CONTRACT BOARD DECISION PACK (P/D-1…P/D-5)

| | |
|---|---|
| **Act type** | Governance decision docket — prepared for Board ratification. READ-ONLY. Nothing is decided by this document. |
| **Repository** | `edunova-erp` @ HEAD `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` |
| **Preceding acts** | `verification/EDUNOVA_V1_TEACHING_GAP_CLOSURE_AUDIT.md` (complete) → `verification/EDUNOVA_V1_TEACHING_CONTRACT_RATIFICATION.md` (decision pack — **NOT READY FOR RATIFICATION**, gates HOLD) |
| **Purpose** | Present P/D-1…P/D-5 to the Board with verbatim questions, evidence, options, and evidence-based recommendations — so the Board can ratify, after which the ratification gate is re-run. |
| **Date** | 2026-08-12 |
| **Mutations** | 0 code / 0 tests / 0 schema / 0 migrations / 0 API / 0 seeds / 0 DB / 0 commits / 0 ADR created. Only this governance artifact is created. |

**Process precedent:** ADR-041 followed the identical chain: ADR (with UNKNOWN / BOARD DECISION REQUIRED items RT-1…RT-9) → IARB ratification review → Board ratification (`verification/ADR_041_BOARD_RATIFICATION.md`). This pack is the analog of the ADR's §20 ratification matrix for the Teaching contract's five decision items.

---

## 1. Executive Summary

Five decisions must be ratified before the Teaching V1 Contract can be frozen and Scheduling/Workflow may wire to Teaching. Each docket below gives:

1. the **verbatim question** (source: `EDUNOVA_V1_TEACHING_GAP_CLOSURE_AUDIT.md` §17 lines 360–364 — authoritative; nothing invented),
2. the **evidence** (repository + certified blueprint + tests),
3. the **options** with consequences for Teaching / Scheduling / Workflow,
4. a **recommendation** — explicitly a recommendation for Board consideration, not a decision,
5. **Board status: UNKNOWN / BOARD DECISION REQUIRED** (unchanged until the Board ratifies).

Summary of recommendations (evidence-ranked, see dockets):

| Item | Recommendation |
|---|---|
| P/D-1 | Ratify the **certified catalog semantics** (TEACH-002, frozen 2026-07-28): `LevelCompleted` = Teaching lesson-count milestone signal; Assessment = consumer. Document (not re-route) that a future Workflow `LevelCompletionPolicy` (BR-056) would evaluate Teaching signal + Assessment results as an orchestrator — a Workflow-side policy, not a Teaching event change. |
| P/D-2 | Ratify **Attendance `LearningSession` as the V1 session owner** (production-anchored, certified ADR-032, live API/table). Do not revive dormant Scheduling `Session`. Define the Teaching consumption bridge as a **future additive contract** (nullable `lessons.session_id` → `learning_sessions.id`, consumption command, once-only invariant) — implemented only under a later, separately authorized act. |
| P/D-3 | Ratify **DEFER position ownership**: no production owner exists, no consumer exists, certified Group explicitly excludes schedule/position concepts (ADR-030). Do not revive dormant position fields. A future ADR defines the owner when a consumer exists. |
| P/D-4 | Ratify **YES — add `tenant_id`** to the 3 integration events (platform norm; certified peers carry it), `event_version` 1 → 2 (catalog minor-bump rule for added fields), as a ratified integration-contract change (RFC per ADR-021). |
| P/D-5 | Ratify **permission-gating as sufficient for V1** (certified, tested, BCMP-001R-verified behavior), with completer-identity binding recorded as post-V1 hardening (bundled with the F-1 fix act, not required for V1). |

No option is decided here. The Board's ratification is a separate governance act. This pack authorizes nothing.

---

## 2. Authority & Process

- **Who decides:** the EduNova Board (same body that ratified ADR-040/041 RT-items).
- **What they decide:** P/D-1…P/D-5 exactly as worded in §3–§7.
- **What happens after ratification (per the decision pack §23):** re-run the ratification gate (`EDUNOVA_V1_TEACHING_CONTRACT_RATIFICATION.md` §18). If all five are answered and no ownership contradiction remains, the Teaching V1 Contract table becomes ratifiable, and F-1…F-4 may proceed under **separate** implementation authorizations.
- **What this pack is NOT:** an ADR (not created), a ratification decision (not made), an implementation authorization (not granted), a BCMP creation (none), a register change (none).
- **Evidence hierarchy observed:** repository evidence > completed audit > ADR-041 + ratification records > certified BC contracts > architecture docs > tests. Generic architecture knowledge is not used to fill gaps.

---

## 3. Decision Docket — P/D-1: `LevelCompleted` Semantics

### Verbatim question (audit §17 line 360)
> "Does `LevelCompleted` remain Teaching's lesson-count signal (certified catalog) with Workflow owning true level completion (BR-056)?"

### Evidence
- **Certified catalog** (`edunova-blueprint/governance/TEACHING_EVENT_CATALOG.md`, TEACH-002, *Frozen: 2026-07-28*): `LevelCompleted` = **Integration**; Producer = Teaching BC `Lesson.complete()` milestone check; Consumer = **Assessment BC** (action: create FinalAssessment status=READY); idempotency `program_code + level_code + occurred_at`.
- **Code follows catalog**: `app/domains/teaching/entities/lesson.py:_check_milestones` emits on `lesson_number == level_last_lesson_number` (caller-supplied total); payload `lesson_id, program_code, level_code, completed_at`; 92 domain tests pin emission.
- **Old spec** (`edunova-blueprint/docs/TEACHING_DOMAIN_SPEC.md` BR-056, lines 431–441): "A Level is complete only when all its Units are completed (all Lessons taught) and all Unit Tests and Final Assessment are passed… enforced by the Workflow Engine via a `LevelCompletionPolicy`, not by Teaching alone." — a **verdict** semantic.
- **Workflow is dormant and ownerless** (ADR-041 §18; POST_BCMP015 §7: "Workflow island (1,647 LOC, 0 consumers, no tables — dormant skeleton)"). No Workflow consumer exists to receive either semantic.
- **Assessment has zero wired consumers** of Teaching events today (audit §8: per-request in-memory publisher, zero subscribers).

### Current implementation state
Teaching emits the lesson-count signal exactly per catalog. No consumer is wired. The catalog (certified, frozen, code-aligned) and the old spec (superseded in scope — audit §3) disagree on meaning.

### Dependency on other decisions
Part of S-3 (event freeze) with P/D-4. Blocks W-1 (Workflow's `LevelCompletionPolicy`).

### Classification
**CONTRADICTED BY CURRENT EVIDENCE** (certified catalog vs old-spec BR-056) → **BOARD DECISION REQUIRED**.

### Options

| Option | Meaning | Consequence Teaching | Consequence Scheduling | Consequence Workflow |
|---|---|---|---|---|
| **A — Ratify catalog semantics** (recommended) | `LevelCompleted` = Teaching milestone signal ("last numbered lesson taught"); Assessment = documented consumer; BR-056 becomes a documented *future Workflow orchestration policy* that consumes Teaching signal + Assessment results — no Teaching event change | No change; event contract frozen as-is (plus P/D-4 tenant field) | Indirect: event freeze unblocks scheduling reactions; no scheduling-facing semantic | May implement `LevelCompletionPolicy` later as orchestrator over Teaching + Assessment signals; not required for V1 |
| **B — Ratify BR-056 verdict semantics** | `LevelCompleted` means "level fully passed"; Teaching emission alone is insufficient; signal would need renaming (e.g., `AllLessonsTaught`) or suppression until Workflow exists | Event name/semantic change = **major version bump** (catalog: "Business meaning changes — major"); certified surface + tests change | No direct impact; same freeze dependency | Workflow becomes mandatory owner before any consumer can act; contradicts certified catalog and code |

### Recommendation (for Board consideration — not a decision)
**Option A.** Grounds: certified catalog is the frozen, code-implemented, test-pinned contract; the old spec is explicitly superseded in scope by the TEACH-002 series (audit §3). Option A changes nothing in Teaching, keeps the certified surface intact, and preserves BR-056's intent as a *documented future Workflow policy* without moving any business rule between BCs today. Option B would require a certified-surface event-contract change (major bump) with no consumer to justify it.

### Consequence for Teaching / Scheduling / Workflow
Teaching: event contract frozen (with P/D-4). Scheduling: event freeze unblocks its wiring. Workflow: BR-056 remains a documented, future, workflow-owned policy — no implementation now.

### Implementation required? **No** (pending Board).
### Changes certified surface? **No** under Option A; **Yes (major event bump)** under Option B.
### Board status: **UNKNOWN / BOARD DECISION REQUIRED**

---

## 4. Decision Docket — P/D-2: Session Ownership & Consumption

### Verbatim question (audit §17 line 361)
> "Which session object does Teaching consume, and what enforces once-only consumption?"

### Evidence
- **Production session owner = Attendance BC** (certified): `POST /sessions` (`app/api/v1/attendance.py:203`, permission `attendance.create`) → `CreateLearningSessionHandler` → `_LearningSessionReferenceValidator(GroupRepository(db))` (group existence → 404); table `learning_sessions` (BCMP-005 additive `tenant_id`, `version`; columns `group_id, starts_at, duration_minutes, room, lesson (free-text), homework, notes`; **no `teacher_id`, no `lesson_id`, no position**). ADR-032 §4.3 production anchor; R-8: "attendance anchors to `learning_sessions`, NOT `lessons`" (verified `learning_session.py:27–28`).
- **Dormant Scheduling** (BCMP-013 — NOT AUTHORIZED; ADR-041 §18): `app/domains/scheduling/entities/session.py` with `schedule_id, group_id, date, start_time, end_time, teacher_id, room, status, session_type, current_unit, current_lesson` — no table, no API, no wiring ("0 producers/consumers, 0 tables" — POST_BCMP015 §7).
- **Teaching**: zero session references; `lessons` table has **no `session_id`**; no consumption command/event; no dedup mechanism (audit §11).
- Old-spec BR-051 (Scheduling owns session lifecycle) is blueprint intent only.

### Current implementation state
Attendance creates and persists sessions; teacher assignment, lesson linkage, consumption, and dedup are **undefined/absent** (audit §9 answers the 10 ownership questions: who assigns Teacher = NOBODY; who links Lesson = NOBODY; consumed = UNDEFINED; dedup = NOTHING).

### Dependency on other decisions
None upstream. Blocks S-1 and the Scheduling gate.

### Classification
**BOARD DECISION REQUIRED** (production/blueprint contradiction: Attendance-certified vs Scheduling-reserved).

### Options

| Option | Meaning | Consequence Teaching | Consequence Scheduling | Consequence Workflow |
|---|---|---|---|---|
| **A — Attendance owns sessions for V1; consumption is a future additive Teaching contract** (recommended) | `LearningSession` remains the session object; a later additive act adds `lessons.session_id` (nullable, FK to `learning_sessions.id`), a consumption command/event, and a once-only invariant; Scheduling (when/if authorized) generates **into** `learning_sessions` via the Attendance surface or a ratified bridge | No change now; future additive Teaching surface (session_id column + consumption) under separate authorization | BCMP-013, when authorized, must target/consume the ratified `learning_sessions` owner — dormant `Session` entity not revived | No impact; consumption events become available signals later |
| **B — Scheduling owns sessions (blueprint BR-051)** | Revive dormant Scheduling domain as the session owner; Attendance `learning_sessions` becomes legacy or bridged | Consumption contract defined against Scheduling `Session`; requires Scheduling implementation first (not authorized) | Contradicts production-anchored certified Attendance (ADR-032); requires a major BC migration or bridge; BCMP-013 not authorized | No direct impact; waits on Scheduling |
| **C — New session bridge entity** | A new Teaching-adjacent consumption record decoupled from both | New table/aggregate; violates additive-minimal discipline without evidence of need | Neutral | Neutral |

### Recommendation (for Board consideration — not a decision)
**Option A.** Grounds: Attendance `learning_sessions` is the only certified, production-anchored, live session surface (ADR-032; tenant/version; group validator; API). Scheduling is explicitly NOT AUTHORIZED and dormant. Option A freezes the *owner* today and defers the *consumption mechanism* to a separately authorized additive act — matching ADR-021 additive discipline and the audit's S-1 framing ("DECISION (ADR) + later additive Teaching BCMP"). Option B would require reviving an unauthorized BC; Option C invents a structure with no evidence of need.

### Consequence for Teaching / Scheduling / Workflow
Teaching: session reference/consumption remain **absent by contract** until the future additive act. Scheduling: BCMP-013 (when authorized) must produce `learning_sessions`-compatible sessions or a ratified bridge. Workflow: no impact.

### Implementation required? **No** (pending Board; consumption bridge is a later, separate act).
### Changes certified surface? **No** now; **Yes** (additive) when the consumption bridge is implemented.
### Board status: **UNKNOWN / BOARD DECISION REQUIRED**

---

## 5. Decision Docket — P/D-3: Group Position Ownership

### Verbatim question (audit §17 line 362)
> "Who owns Group curriculum position (`current_lesson`/`current_unit`): Group, Scheduling's dormant Session, or a Teaching-adjacent read model?"

### Evidence
- **Production: NOBODY owns position.** Group (`app/domains/group/entities/group.py`, ADR-030) — 0 position fields; its docstring: "No invented concepts: no occupancy, no tuition, no schedule/teacher assignments (finance/teaching BC territory)" (line 39). Teaching Lesson — 0 position fields (`lesson_number` is identity, not tracking). Attendance `learning_sessions` — 0 position columns.
- **Dormant claimants:** `schedule.py:167–168,207–208` and `session.py` both carry `current_unit`/`current_lesson` — unwired, BCMP-013 NOT AUTHORIZED.
- **Blueprint claim:** old spec BR-026 (Group owns authoritative current position) — not present in the certified Group entity (ADR-030 production anchor).

### Current implementation state
Position is unowned in production; four claimants (Group-BR-026 blueprint, dormant Schedule, dormant Session, unassigned); zero consumers.

### Dependency on other decisions
Blocks S-2 (Scheduling) and W-3 (Workflow position-advancement reaction).

### Classification
**BOARD DECISION REQUIRED** (no evidence resolves a 4-way claim on an unowned property).

### Options

| Option | Meaning | Consequence Teaching | Consequence Scheduling | Consequence Workflow |
|---|---|---|---|---|
| **A — DEFER position ownership** (recommended) | Ratify that **no component owns position in V1**; dormant position fields are not revived; a future ADR assigns the owner when a real consumer exists | No change; `lesson_number` remains identity only | Dormant `Session`/`Schedule` position fields stay dormant; when Scheduling is authorized, position ownership is decided by the future ADR before any wiring | W-3 (position-advancement reaction) stays deferred; Workflow orchestrates only ratified signals |
| **B — Group owns position (BR-026)** | Add position to certified Group aggregate | Teaching reports; Group advances (would need cross-BC reaction wiring — none exists) | Scheduling reads Group position | W-3 becomes implementable on Group |
| **C — Teaching-adjacent read model** | New read model owned by Teaching | New Teaching surface/table — contradicts additive-minimal discipline without a consumer | Neutral | Neutral |

### Recommendation (for Board consideration — not a decision)
**Option A.** Grounds: production evidence shows **zero consumers** of position today; the certified Group aggregate explicitly excludes schedule/position concepts (ADR-030); the only claimants are unauthorized dormant code and a superseded spec. Ratifying "nobody, for now" is the only option that does not manufacture a structure (Option B/C) or revive unauthorized code. The decision pack's P/D-3 framing itself lists "a Teaching-adjacent read model" as one candidate — but no evidence supports choosing it over the others, and no consumer exists to justify any choice. Deferral is the evidence-honest answer; it does not block V1 (certified surface has no position dependency).

### Consequence for Teaching / Scheduling / Workflow
Teaching: unchanged. Scheduling: position fields in dormant entities remain inert; future authorization must first resolve ownership. Workflow: W-3 deferred with the position question.

### Implementation required? **No**.
### Changes certified surface? **No**.
### Board status: **UNKNOWN / BOARD DECISION REQUIRED**

---

## 6. Decision Docket — P/D-4: `tenant_id` in Integration Events

### Verbatim question (audit §17 line 363)
> "Must integration-event payloads carry `tenant_id` (platform norm says yes)?"

### Evidence
- **Platform norm (certified peers):** `attendance_recorded.py:19` (`tenant_id: str`, "ADR-032 §7 v1 — ratified payload (attendance_id + tenant_id ambient…)") and `assessment_scheduled.py:20` (`tenant_id: str`) — both carry tenant context.
- **Teaching events:** none of the 9 carries `tenant_id` (all payloads verified in the decision pack §11).
- **Certified catalog payloads** list only `event_id, aggregate_id, occurred_at` + curriculum codes — no `tenant_id` field.
- **Catalog versioning rule** (frozen): "Payload fields are added (non-breaking) — minor version bump."
- **Transport:** catalog's outbox clause is unimplemented; events dispatch in-memory to zero subscribers (audit §8). Cross-tenant event safety is therefore *moot today*, *mandatory once consumers exist*.

### Current implementation state
Payloads lack tenant context; no durable transport; zero consumers.

### Dependency on other decisions
Part of S-3 (event freeze) with P/D-1.

### Classification
**BOARD DECISION REQUIRED** (norm vs certified payloads; change = integration-contract change per ADR-021).

### Options

| Option | Meaning | Consequence Teaching | Consequence Scheduling | Consequence Workflow |
|---|---|---|---|---|
| **A — Add `tenant_id` to the 3 integration events** (recommended) | `UnitCompleted`, `LevelMidpoint`, `LevelCompleted` gain `tenant_id: str`; `event_version` 1 → 2 (minor bump per catalog rule); ratified via RFC per ADR-021 | Additive payload change in 3 event classes + mapper/emission sites; domain tests updated; API contract unchanged | Consumers (when wired) can route by tenant from day one | Same; multi-tenant safety established before any wiring |
| **B — Keep payloads tenant-free** | Preserve catalog payloads verbatim; tenant context conveyed by transport/ambient | No change | Consumers must derive tenant from aggregate refs or transport — fragile in multi-tenant dispatch | Same fragility |

### Recommendation (for Board consideration — not a decision)
**Option A.** Grounds: the certified peer norm (attendance/assessment) already carries `tenant_id`; the catalog's own versioning rule classifies added fields as a non-breaking minor bump; and the audit's S-3 explicitly names "add `tenant_id` to the 3 integration events (platform norm)". Option B would freeze a payload that contradicts the platform's ratified event convention and defer a mandatory safety field to an unbuilt transport.

### Consequence for Teaching / Scheduling / Workflow
Teaching: 3 additive payload fields + version bump (certified-surface change, ratified via RFC). Scheduling/Workflow: tenant-safe event consumption available.

### Implementation required? **No** (pending Board; implementation would be a separate authorized act).
### Changes certified surface? **Yes** — integration-event payload contract (event_version 1→2), per catalog versioning.
### Board status: **UNKNOWN / BOARD DECISION REQUIRED**

---

## 7. Decision Docket — P/D-5: Completer-Identity Binding

### Verbatim question (audit §17 line 364)
> "Is caller-binding of completer identity (`teacher_id` from `current_user`) required at the API, or is permission-gating sufficient for V1?"

### Evidence
- **API:** `app/api/v1/lessons.py` complete endpoint passes `teacher_id=data.teacher_id or ""` — the domain check (`lesson.complete` vs assigned/substitute) is **skipped when omitted** (audit A-5).
- **Domain:** BR-TEA-03 check exists and is enforced when a `teacher_id` is supplied (domain tests cover wrong-teacher rejection).
- **Authorization:** `teaching.update` permission gate is the effective enforcement (BCMP-001R certified this behavior; 15/15 API tests green).
- **Teacher fields are snapshots by design** (ADR-041 §1/RT-4; board ratification P-5: "lessons snapshot strings preserve history regardless of Teacher row deletion — history is not at risk").

### Current implementation state
Permission-gating only; completer binding optional; certified and tested as-is.

### Dependency on other decisions
None upstream. Related (not blocking) to F-1 (note path) and F-2 (teacher reference validation).

### Classification
**BOARD DECISION REQUIRED** (strictness is policy; certified state accepts the optional path).

### Options

| Option | Meaning | Consequence Teaching | Consequence Scheduling | Consequence Workflow |
|---|---|---|---|---|
| **A — Permission-gating sufficient for V1** (recommended) | Ratify current certified behavior; `teacher_id` remains optional at the API; BR-TEA-03 domain check remains defense-in-depth | No change; certified contract preserved | None | None (attribution quality noted for future consumers) |
| **B — Bind completer identity at the API** | `CompleteLessonCommand.teacher_id` sourced from `ICurrentUser`; caller-supplied value rejected or ignored | Application-layer change in the complete endpoint; response contract unchanged; behavior change (completer always recorded) | None | Better audit attribution for future consumers |

### Recommendation (for Board consideration — not a decision)
**Option A for V1**, with Option B recorded as **post-V1 hardening bundled with the F-1 fix act** (both touch the complete/note path; doing them together minimizes certified-surface churn). Grounds: Option A is the certified, tested, BCMP-001R-verified state; the domain rule already exists as defense-in-depth; V1 has no consumer requiring strict attribution. Option B changes API behavior and is better executed in one coordinated act with F-1.

### Consequence for Teaching / Scheduling / Workflow
Teaching: unchanged under A; application-layer behavior change under B (later). Scheduling/Workflow: none.

### Implementation required? **No** (pending Board; B would be a later separate act).
### Changes certified surface? **No** under A; **Yes (application-layer)** under B.
### Board status: **UNKNOWN / BOARD DECISION REQUIRED**

---

## 8. Cross-Decision Dependencies

```
P/D-1 (LevelCompleted semantics) ──┐
P/D-4 (tenant_id in events) ──────┴─► S-3 event freeze ──► gates re-run
P/D-2 (session ownership) ──────────► S-1 consumption contract ──► Scheduling gate
P/D-3 (position ownership) ─────────► S-2 + W-3 ──► Scheduling/Workflow gates
P/D-5 (completer binding) ──────────► (A-5) + F-1/F-2 (related, non-blocking)
```

- S-3 (event freeze) requires **P/D-1 + P/D-4**.
- S-1 (session consumption contract) requires **P/D-2**.
- S-2 (position) and W-3 (position reaction) require **P/D-3**.
- F-1/F-2 teacher-part are **related but not blocked** by P/D-5; F-1/F-3/F-4 remain P/D-independent (decision pack §17).

---

## 9. Board Options Matrix (summary)

| Item | Option A (recommended) | Option B | Option C | Certified-surface change if A ratified |
|---|---|---|---|---|
| P/D-1 | Catalog semantics (Teaching signal; Assessment consumer; BR-056 = future Workflow policy, documented) | BR-056 verdict semantics (major event bump) | — | **No** |
| P/D-2 | Attendance owns sessions for V1; consumption = future additive contract | Scheduling revival (contradicts certified ADR-032; BCMP-013 not authorized) | New bridge entity (no evidence) | **No** (now) |
| P/D-3 | DEFER — nobody owns position in V1 | Group owns (BR-026) | Teaching-adjacent read model | **No** |
| P/D-4 | Add `tenant_id` to 3 integration events (minor bump to v2) | Keep tenant-free payloads | — | **Yes** (event payload, ratified RFC) |
| P/D-5 | Permission-gating sufficient for V1; binding = post-V1 hardening with F-1 | Bind completer identity at API now | — | **No** (A); **Yes** (B, later) |

---

## 10. Consequences of Ratification

If the Board ratifies the recommended options (A for P/D-1, P/D-2, P/D-3, P/D-5; A for P/D-4):

1. **Ratification gate re-run** (`EDUNOVA_V1_TEACHING_CONTRACT_RATIFICATION.md` §18) — every row can then flip to CONFIRMED: session ownership unambiguous (Attendance), position ownership unambiguous (deferred = nobody), event contract unambiguous (catalog + tenant_id v2), Teaching/Workflow boundary unambiguous (catalog; BR-056 documented-future), Teaching/Scheduling boundary unambiguous (no consumption until future additive act).
2. **Teaching V1 Contract table (§16 of the decision pack)** becomes ratifiable.
3. **F-1…F-4** become eligible for **separate implementation authorizations** (F-1/F-3/F-4-doc P/D-independent; F-2 group part via RFC; F-2 teacher part after ADR-041 implementation state).
4. **Scheduling/Workflow gates** re-evaluated (expect GO WITH CONDITIONS — HOLDs lifted on the P/D items; remaining conditions: F-3 for Scheduling; transport/W-2 for Workflow).
5. **No BCMP number is created; BCMP-013 reservation is unchanged; no register modification.**

---

## 11. Explicit Non-Authorizations

This decision pack, and any Board ratification of it, does **not**:

- authorize Teaching implementation (F-1…F-4 require separate authorization),
- authorize Scheduling implementation (BCMP-013 NOT AUTHORIZED — unchanged),
- authorize Workflow implementation (island remains dormant, ownerless),
- create BCMP-016 or any BCMP,
- modify any certified code, migration, API, seed, or register,
- create an ADR (the ratification record is a Board minute; a future ADR may be recommended by a separate governance act if the Board requires one),
- alter the Constitution.

---

## 12. Final Verdict

The five questions are precisely defined, fully evidenced, and presented with options and recommendations. **Nothing is decided by this pack.** The Board's ratification (a separate act) is the single prerequisite to re-running the ratification gate and unblocking the Teaching V1 Contract, the F-1…F-4 authorizations, and ultimately the Scheduling/Workflow gates.

⚠ **PENDING BOARD RATIFICATION — P/D-1…P/D-5 OPEN. NO IMPLEMENTATION AUTHORIZED.**

---

# FINAL OUTPUT

**EDUNOVA V1 — TEACHING CONTRACT RATIFICATION (BOARD DECISION PACK)**

Baseline:
- HEAD: `fbc6dde` — verified
- Working tree: `M PROJECT_STATUS.yaml` (pre-existing, non-Teaching); governance docs only
- Code changes: **0** · Test changes: **0** · Schema/migration changes: **0** · API changes: **0** · DB mutations: **0** · Governance changes: **0** (one docket artifact created; no ADR)

P/D decisions (Board status — **UNKNOWN / BOARD DECISION REQUIRED**; recommendation in parentheses):
- P/D-1: LevelCompleted semantics — CONTRADICTED BY CURRENT EVIDENCE (catalog vs BR-056) → ratify catalog (recommended)
- P/D-2: Session ownership/consumption — BOARD DECISION REQUIRED (Attendance-certified vs Scheduling-blueprint) → Attendance for V1; consumption = future additive contract (recommended)
- P/D-3: Position ownership — BOARD DECISION REQUIRED (4 claimants, 0 owners, 0 consumers) → DEFER (recommended)
- P/D-4: tenant_id in integration events — BOARD DECISION REQUIRED (norm vs payloads) → add, event_version 1→2 (recommended)
- P/D-5: Completer-identity binding — BOARD DECISION REQUIRED → permission-gating for V1; binding = post-V1 hardening with F-1 (recommended)

Contract status:
- Session ownership: unambiguous **only after** P/D-2 (recommended: Attendance `LearningSession`)
- Position ownership: unambiguous **only after** P/D-3 (recommended: deferred)
- Event contract: freezeable **only after** P/D-1 + P/D-4
- Scheduling boundary: ratifiable **after** P/D-2 (+ F-3 for consumption)
- Workflow boundary: ratifiable **after** P/D-1 (BR-056 documented as future Workflow policy)
- Tenant contract: persistence CONFIRMED; events pending P/D-4
- Concurrency contract: CONFIRMED except F-1 note path (P/D-independent)

F-1…F-4: **not authorized by this pack** — eligible for separate authorization after ratification (F-1/F-3/F-4-doc P/D-independent; F-2 split: group part RFC, teacher part after ADR-041 implementation state)

Scheduling: **HOLD** (pending P/D-2/P/D-3 + event freeze + F-3; BCMP-013 NOT AUTHORIZED — untouched)
Workflow: **HOLD** (pending P/D-1/P/D-4 + transport + W-2)
Teaching V1: **GO WITH CONDITIONS** (certified surface V1-capable, 0 blockers; conditions = F-1/F-3/F-4-doc under separate authorization, F-2 group part via RFC)

Ratification: **NOT READY** (awaiting Board decision on P/D-1…P/D-5)

Recommended next act:
**Board ratification of P/D-1…P/D-5** (separate governance act by the Board, evidence-cited per this docket), then re-run the ratification gate; no implementation of any kind begins before that decision and subsequent separate authorizations.

FINAL VERDICT: ⚠
