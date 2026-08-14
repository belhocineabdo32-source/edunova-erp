# EDUNOVA V1 — TEACHING EVENT CONTRACT V2 AUTHORIZATION PACKAGE

| | |
|---|---|
| **Act type** | Authorization package preparation — READ-ONLY. No implementation. No contract change. |
| **Repository** | `edunova-erp` @ HEAD `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` |
| **Branch** | `chore/tech-003-repository-hygiene` |
| **Preceding acts** | `verification/EDUNOVA_V1_TEACHING_GAP_CLOSURE_AUDIT.md` · `verification/EDUNOVA_V1_TEACHING_CONTRACT_RATIFICATION.md` · `verification/EDUNOVA_V1_TEACHING_BOARD_DECISION_PACK.md` |
| **Date** | 2026-08-12 |
| **Mutations** | 0 code / 0 tests / 0 schema / 0 migrations / 0 API / 0 seeds / 0 DB / 0 commits / 0 ADR. Only this governance artifact is created. |

**Evidence labeling used throughout:** CERTIFIED EVIDENCE (verified from repository/certified artifacts) · BOARD-RATIFIED DECISION (documented in repository governance artifacts) · USER-PROVIDED GOVERNANCE CONTEXT (stated by user, not verified) · RECOMMENDATION (proposed, derived from evidence) · OPEN QUESTION (not established) · IMPLEMENTATION REQUIREMENT (applies only after authorization).

---

## 1. Executive Summary

The proposed evolution — **Teaching Event Contract v1 → v2 by adding `tenant_id` only** — is **technically coherent and sufficiently bounded** to be presented for Board authorization, with the exact scope stated below.

Repository verification establishes:

- All 9 Teaching events are implemented at `event_version = 1` and **none carries `tenant_id`** (source-verified, all 9 files). [CERTIFIED EVIDENCE]
- The authoritative versioning policy (TEACH-002 catalog, frozen 2026-07-28) classifies **added payload fields as non-breaking → minor version bump** — supporting `v1 → v2` for the affected events. [CERTIFIED EVIDENCE]
- The **certified peer norm** (attendance ×2, assessment ×6 events) carries `tenant_id` as a first-class payload field on **every** event — the change aligns Teaching with the platform convention, not against it. [CERTIFIED EVIDENCE]
- **Zero consumers** of Teaching events exist in production code (no `.subscribe()` calls, no imports outside Teaching BC, no outbox). Adding a field therefore requires **no consumer, schema, API, migration, replay, or compatibility work**. [CERTIFIED EVIDENCE]
- The `tenant_id` **source of truth already exists** in the certified architecture: `ICurrentUser.tenant_id` (JWT claim, ADR-027) → `get_current_tenant` (403 when absent) → API dependency. [CERTIFIED EVIDENCE]

Two items must be resolved **by the Board within the authorization**, not by repository evidence:

1. **Exact event set**: 3 integration events (recommended, per prior decision-pack recommendation P/D-4) vs all 9 events (peer-norm-consistent alternative). [RECOMMENDATION / OPEN QUESTION]
2. **Transport mechanism** into events: application-layer enrichment (certified surface untouched — recommended) vs aggregate-carried tenant (peer pattern, but changes the certified Lesson aggregate). [RECOMMENDATION / OPEN QUESTION]

**Governance classification:** The user's stated Board ratification of P/D-1…P/D-5 is **USER-PROVIDED GOVERNANCE CONTEXT** — **no ratification record exists in the repository** (verified; the prior artifacts record the items as UNKNOWN / BOARD DECISION REQUIRED). This does not block this package: the v2 authorization is a **new, narrow Board authorization** whose technical basis is fully repository-certified. The claimed P/D-1…P/D-5 ratification is recorded as context, not as evidence.

**Final gate: READY FOR BOARD AUTHORIZATION** (§17–§18), with the exact scope and the two open items stated.

---

## 2. Verified Repository Baseline

| Check | Result | Evidence |
|---|---|---|
| HEAD | `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` = claimed `fbc6dde` | `git log -1` — ✅ matches |
| Branch | `chore/tech-003-repository-hygiene` | `git branch --show-current` |
| Working tree | 1 modified (`PROJECT_STATUS.yaml`, pre-existing, non-Teaching) + untracked governance docs (prior acts' outputs) | `git status --porcelain` — ✅ no Teaching source touched |
| Claimed baseline | verified at `fbc6dde` | above |
| Teaching certification artifacts | `verification/EDUNOVA_V1_TEACHING_GAP_CLOSURE_AUDIT.md` (10 KEEP / 4 FIX / 3 PRE-SCHED / 3 WORKFLOW / 10 DEFER / 0 BLOCKERS); `verification/BCMP-001R_CERTIFICATION_REVIEW.md` (Teaching certified, PASS) | files present |
| P/D-1…P/D-5 ratification record | **NOT PRESENT** — see §3–§4 | grep of all P/D references |

**No STOP condition triggered:** HEAD matches; Teaching certification state matches the stated context; no event-version, catalog, peer-precedent, or tenant-source contradiction was found (see §8, §9, §7). The only governance divergence (missing P/D ratification record) is handled by classification per the source-of-truth rule, not by reinterpretation.

---

## 3. Governance Context Classification

| Stated context (user) | Repository status | Classification |
|---|---|---|
| Baseline `fbc6dde` | Verified identical | ✅ CERTIFIED EVIDENCE |
| Teaching V1 must not be redesigned | Consistent with ADR-021 freeze + certified surface | ✅ consistent with CERTIFIED EVIDENCE |
| P/D-1…P/D-5 Board-ratified | **No ratification record anywhere** (only the three prior verification artifacts reference P/D; all record "UNKNOWN / BOARD DECISION REQUIRED", "NOT READY FOR RATIFICATION") | ⚠ **USER-PROVIDED GOVERNANCE CONTEXT** |
| No code/schema/API/test/migration changes this act | Honored (0 mutations) | ✅ |
| No BCMP-016 | Not created | ✅ |
| Scheduling/Workflow inactive | Verified dormant (domain-only; no app/infra/API/wiring; ADR-041 §18) | ✅ CERTIFIED EVIDENCE |
| BCMP-013 NOT AUTHORIZED | Verified (`ADR-041` §18; `POST_BCMP015_ROADMAP_DISCOVERY.md` §7) | ✅ CERTIFIED EVIDENCE |
| No ADR at this stage | Not created | ✅ |
| Scope = add `tenant_id` to Teaching Event Contract only | Technically coherent per §7–§10 | ✅ (with §11 exact scope) |

---

## 4. P/D-1…P/D-5 Ratification Evidence

**Verified fact:** P/D references exist in exactly three files — all prior verification artifacts created in earlier acts:

1. `verification/EDUNOVA_V1_TEACHING_GAP_CLOSURE_AUDIT.md` — defines P/D-1…P/D-5 (§17 lines 360–364).
2. `verification/EDUNOVA_V1_TEACHING_CONTRACT_RATIFICATION.md` — records the five items and concludes **NOT READY FOR RATIFICATION**.
3. `verification/EDUNOVA_V1_TEACHING_BOARD_DECISION_PACK.md` — dockets the five items with **Board status: UNKNOWN / BOARD DECISION REQUIRED** and states "nothing is decided by this pack".

**No `*_BOARD_RATIFICATION*` artifact exists for the Teaching contract.** The only Board-ratification artifact in the repository (`verification/ADR_041_BOARD_RATIFICATION.md`) ratifies ADR-041 (Teacher domain modernization RT-1…RT-9) — unrelated to P/D-1…P/D-5. [CERTIFIED EVIDENCE]

**Conclusion:** The user's statement "P/D-1…P/D-5 are stated by the user as Board-ratified" is classified **USER-PROVIDED GOVERNANCE CONTEXT**. It is **not** treated as repository-certified evidence. [Per source-of-truth rule #2]

**Impact on this package: none that blocks.** The v2 `tenant_id` scope rests on:
- P/D-4's **recommendation** (add `tenant_id` to the 3 integration events — RECOMMENDATION from the board decision pack, not a ratified decision), and
- the platform peer norm + catalog versioning rules (CERTIFIED EVIDENCE, §7–§9).

The proposed Board authorization (§17) is therefore a **fresh, self-contained authorization** whose technical basis does not depend on P/D-1…P/D-5 ratification status. If the Board considers P/D ratification a precondition, it should say so in the authorization — noted in §15 (Open Questions).

---

## 5. Current Teaching Event Contract

Verified from source (`app/domains/teaching/events/*.py`, 9 files) and the certified catalog. [CERTIFIED EVIDENCE]

| # | Event | Payload fields (source-verified) | tenant_id | event_version | Catalog type |
|---|---|---|---|---|---|
| 1 | `LessonScheduled` | lesson_id, group_id, lesson_number, level_code, program_code, teacher_id, date, start_time | ❌ absent | 1 | Internal |
| 2 | `LessonStarted` | lesson_id, group_id, lesson_number, teacher_id, started_at | ❌ absent | 1 | Internal |
| 3 | `LessonCompleted` | lesson_id, group_id, lesson_number, level_code, program_code, unit_number, teacher_id, topic, materials_covered, completed_at | ❌ absent | 1 | Internal |
| 4 | `LessonCancelled` | lesson_id, group_id, lesson_number, reason | ❌ absent | 1 | Internal |
| 5 | `LessonPostponed` | lesson_id, group_id, lesson_number, reason | ❌ absent | 1 | Internal |
| 6 | `TeacherReplaced` | lesson_id, group_id, lesson_number, original_teacher_id, substitute_teacher_id | ❌ absent | 1 | Internal |
| 7 | `UnitCompleted` | lesson_id, program_code, level_code, unit_number, completed_at | ❌ absent | 1 | **Integration** |
| 8 | `LevelMidpoint` | lesson_id, program_code, level_code, completed_at | ❌ absent | 1 | **Integration** |
| 9 | `LevelCompleted` | lesson_id, program_code, level_code, completed_at | ❌ absent | 1 | **Integration** |

**Shared base** (`app/domains/shared/domain_event.py` — shared kernel, ADR-025 frozen): `event_id, occurred_at, aggregate_id, aggregate_type, event_version=1, correlation_id, causation_id`; `to_dict()` serializes **base metadata only** (subclass payload fields are not included in `to_dict()`). [CERTIFIED EVIDENCE]

**Emission path:** events are `record_event()`-ed by the `Lesson` aggregate and published post-commit via `publish_many(lesson.pull_events())` in each command handler (`app/application/teaching/handlers.py`, 7 sites). [CERTIFIED EVIDENCE]

**Aggregate context:** the `Lesson` aggregate has **no `tenant_id` field**; Teaching commands have **no `tenant_id` field**; tenant exists only at the API boundary (`Depends(get_current_tenant)`) and repository constructor. [CERTIFIED EVIDENCE]

---

## 6. Current Event Catalog

**Authoritative catalog:** `edunova-blueprint/governance/TEACHING_EVENT_CATALOG.md` — *TEACH-002, Frozen: 2026-07-28*. [CERTIFIED EVIDENCE]

| Aspect | Catalog statement |
|---|---|
| Total events | 9 |
| Internal | 6 (LessonScheduled, LessonStarted, LessonCompleted, LessonCancelled, LessonPostponed, TeacherReplaced) — consumers: "Teaching BC (state machine)" |
| Integration | 3 (UnitCompleted, LevelMidpoint, LevelCompleted) — consumer: **Assessment BC** |
| Producer | Teaching BC (1) |
| Consumer domains | 1 (Assessment BC) |
| Versioning | "All events are **version 1** at freeze time. Version increments when: **Payload fields are added (non-breaking) — minor version bump**; Payload fields are removed or renamed (breaking) — major version bump; Business meaning changes — major version bump." |
| Storage | "Stored in an `outbox` table for reliable delivery (infrastructure concern)" |
| Freeze | 2026-07-28 |

**Catalog ↔ implementation mismatches (documented, not resolved — per mandate):**

1. **Outbox clause unimplemented.** No `outbox` table or code exists anywhere in `app/` (grep verified). Events are in-memory only. [CERTIFIED EVIDENCE — mismatch with catalog §Event Storage]
2. **Catalog payload tables omit inherited metadata.** Catalog lists `event_id, aggregate_id, occurred_at` + domain fields; implementation events also inherit `event_version, correlation_id, causation_id` and carry explicit `lesson_id` (catalog's `aggregate_id` = "Lesson ID", consistent). [CERTIFIED EVIDENCE — minor catalog doc gap]
3. **No catalog-consistency test exists** for Teaching events (grep of `tests/` for catalog references found none in teaching tests). [CERTIFIED EVIDENCE]

Neither mismatch blocks the proposed change; both are pre-existing and should be addressed in the catalog update that accompanies v2 (see §16).

---

## 7. `tenant_id` Evidence

**Absence in Teaching events:** all 9 events verified — **no `tenant_id` field** on any event class or the shared base. [CERTIFIED EVIDENCE]

**Existing source of truth (certified architecture):** [CERTIFIED EVIDENCE]

```
ICurrentUser.tenant_id  (JWT claim; ADR-027 tenancy = school, 1:1)
        ↓
get_current_tenant      (app/api/v1/identity/dependencies.py:345 — raises 403 when no active tenant)
        ↓
API dependency          (every /lessons endpoint: tenant_id: str = Depends(get_current_tenant))
        ↓
SqlAlchemyLessonRepository(db, tenant_id=tenant_id)   (persistence scoping)
```

**Peer pattern for events:** certified peers carry `tenant_id` as a **first-class field on the event subclass** (not on the shared base), populated from aggregate/command state:

- Attendance: `LearningSessionCreated(session_id, tenant_id, group_id, …)`; `AttendanceRecorded(attendance_id, tenant_id, …)` — docstring: "ADR-032 §7 v1 — ratified payload (attendance_id + tenant_id ambient context…)". [CERTIFIED EVIDENCE]
- Assessment: all 6 events carry `tenant_id` — docstring: "mission mandate — every event carries tenant_id + assessment_id + student_id + group_id". [CERTIFIED EVIDENCE]

**Conclusion:** The existing authenticated-tenant mechanism **can** support the proposed contract change **without changing Teaching V1 business semantics** — the tenant value is already resolved at the API boundary of every lesson endpoint. The only design question is the transport into the event (see §11.3). No new tenancy mechanism is needed and none is proposed. [CERTIFIED EVIDENCE + RECOMMENDATION]

---

## 8. Event Versioning Analysis

**Question: does adding `tenant_id` require `v1 → v2`?**

**Answer: YES — supported by repository evidence.** [CERTIFIED EVIDENCE]

| Rule | Source (verbatim) | Application to `tenant_id` |
|---|---|---|
| "All events are **version 1** at freeze time" | TEACH-002 catalog, §Event Versioning | Current state: all 9 at v1 (source-verified; no event overrides `event_version`) |
| "Payload fields are added (non-breaking) — **minor version bump**" | TEACH-002 catalog, §Event Versioning | `tenant_id` is an **added field** → **non-breaking** → **minor version bump** → **v1 → v2** |
| "Payload fields are removed or renamed (breaking) — major version bump" | TEACH-002 catalog | Not applicable (additive only) |
| "Business meaning changes — major version bump" | TEACH-002 catalog | Not applicable — `tenant_id` is ambient context, not a semantic change |

**Corroboration:** peer-domain events document their own contracts as "ADR-032 §7 **v1** — ratified payload" with `tenant_id` already included at v1 (they were born with it — no peer bump precedent exists, but none is needed: the catalog rule governs Teaching's evolution). [CERTIFIED EVIDENCE]

**Conclusion:** `v1 → v2` for the affected events is the **catalog-mandated treatment** for an added payload field. No alternative treatment (version-neutral, major bump, dual version) is supported by the catalog rule. [CERTIFIED EVIDENCE]

---

## 9. Peer-Domain Precedent

| Domain | Events | tenant_id in payload | event_version | Contract doc |
|---|---|---|---|---|
| Attendance | `LearningSessionCreated`, `AttendanceRecorded` | ✅ both (field on subclass) | 1 | "ADR-032 §7 v1 — ratified payload (… tenant_id ambient context…)" |
| Assessment | `AssessmentScheduled`, `AssessmentStarted`, `AssessmentCompleted`, `AssessmentPublished`, `StudentPassed`, `StudentFailed` | ✅ all 6 (field on subclass) | 1 | "mission mandate — every event carries tenant_id + assessment_id + student_id + group_id" |
| **Teaching** | 9 events | ❌ none | 1 | TEACH-002 (no tenant_id) |

**Conventions established from repository evidence:** [CERTIFIED EVIDENCE]
1. `tenant_id` is placed on the **event subclass**, never on the shared `DomainEvent` base (base is frozen by ADR-025 — modifying it would be a shared-kernel change and is **out of scope**).
2. `tenant_id` is documented as "ambient context" — identity/tenant context, not business payload.
3. Peers populate it from aggregate state carried through commands (attendance/assessment commands carry `tenant_id`).

**Precedent direction:** the proposed change **aligns Teaching with the certified platform norm**. It does not contradict peer precedent. [CERTIFIED EVIDENCE]

---

## 10. Consumer and Compatibility Analysis

**Verified consumers of the 3 integration events (and all 9 Teaching events): ZERO.** [CERTIFIED EVIDENCE]

| Check | Result |
|---|---|
| `.subscribe()` calls in production `app/` code | **0** (grep, whole tree) |
| Imports of Teaching events outside Teaching BC | **0** (grep; assessment/group/scheduling/workflow domains have no references — re-verified) |
| Publisher wiring | `InMemoryEventPublisher()` constructed **per request** in `lessons.py` (lines 204, 249, 264, 288); no handlers ever registered |
| Outbox / durable transport | **none** (grep `outbox` in `app/` = 0) |
| Event persistence | none — events are never stored |

**Catalog-documented consumer:** Assessment BC (for the 3 integration events) — **CONSUMER NOT VERIFIED** in code. No Assessment code consumes Teaching events today. [CERTIFIED EVIDENCE — documented consumer, unverified in implementation]

**Compatibility impact of adding `tenant_id` (a required-field vs defaulted-field choice is an implementation detail, §11.3):**

| Concern | Impact |
|---|---|
| Consumer changes | **None required** — no consumers exist. Future Assessment consumers receive the additional field per catalog v2 |
| Schema changes | **None** — events are not persisted |
| API changes | **None** — event payload is internal; API response contract (LessonDTO) untouched |
| Migrations | **None** |
| Dual publishing | **Not required** — no consumers to dual-serve; and prohibited by this act's constraints |
| Replay handling | **Not applicable** — no event storage exists |
| Compatibility shims | **Not required** — no consumers; and prohibited by this act's constraints |
| Event envelope changes | Only the event class payloads + `event_version` 1→2 for affected events |

**Idempotency keys (catalog):** `program_code + level_code + unit_number + occurred_at` (UnitCompleted), `program_code + level_code + occurred_at` (LevelMidpoint/LevelCompleted) — **unchanged** by adding `tenant_id`. Note: whether future consumers should scope idempotency per tenant is a **future consumer-design question** (§15), not a Teaching-contract question. [CERTIFIED EVIDENCE]

---

## 11. Exact Proposed Scope

### 11.1 The authorization (subject to Board)

> **Evolve the Teaching Event Contract v1 → v2 by adding `tenant_id` to the event payloads, without changing Teaching V1 business semantics.**

### 11.2 Exact events affected — OPEN QUESTION for the Board (two evidence-supported readings)

| Option | Events | Grounds | Classification |
|---|---|---|---|
| **A (recommended)** | **3 integration events** — `UnitCompleted`, `LevelMidpoint`, `LevelCompleted` | Prior decision-pack recommendation (P/D-4: "add `tenant_id` to the 3 integration events"); these are the events that cross BC boundaries (catalog: consumer = Assessment) and are the ones future cross-tenant consumers will receive | RECOMMENDATION |
| **B (alternative)** | **All 9 events** | Peer norm: attendance/assessment carry `tenant_id` on **every** event including internal ones (`LearningSessionCreated` is internal-facing, carries `tenant_id`); consistent contract across the BC | CERTIFIED EVIDENCE (peer norm) — application to internal Teaching events is a scope choice |

**Note:** Option B is broader but still within "adding `tenant_id` only" — no business semantics change. The Board must choose; this package does not decide. [OPEN QUESTION — Board scope choice]

### 11.3 Transport mechanism — OPEN QUESTION (implementation design, specified at authorization)

| Mechanism | Effect on certified surface | Classification |
|---|---|---|
| **A (recommended): application-layer enrichment** — resolve `tenant_id` at the API boundary (existing `get_current_tenant`) and attach to affected events before/at publish (post-`pull_events()`, pre-`publish_many()`), or add `tenant_id` to the affected event classes with the value supplied by handlers from the existing command/request context | **Lesson aggregate untouched**; domain emission logic untouched; certified domain surface unchanged | RECOMMENDATION — narrowest boundary, consistent with "without changing Teaching V1 business semantics" |
| **B: aggregate-carried tenant** — add `tenant_id` to `Lesson` aggregate (peer pattern: `LearningSession` carries it) | **Changes the certified Lesson aggregate** (new field on a certified aggregate; domain create signature change) | OPEN QUESTION — requires explicit Board acknowledgment that the aggregate changes, or a separate authorization |

**This package recommends A.** Mechanism B would require its own authorization as it alters a certified aggregate. [RECOMMENDATION]

### 11.4 Version treatment (supported by repository evidence)

`event_version` **1 → 2** for the affected events (added payload field = non-breaking minor bump per TEACH-002 catalog). [CERTIFIED EVIDENCE]

### 11.5 `tenant_id` source (exact)

`ICurrentUser.tenant_id` (JWT claim; ADR-027) via the existing `get_current_tenant` dependency — already resolved on every `/lessons` endpoint. No new tenancy mechanism. [CERTIFIED EVIDENCE]

### 11.6 Catalog update (in scope)

`TEACHING_EVENT_CATALOG.md` must be updated to v2: add `tenant_id` to the affected events' payload tables, record `event_version` 2, and re-freeze with a new date. This is a **documentation change to a certified artifact** — included in the authorization explicitly. [RECOMMENDATION / IMPLEMENTATION REQUIREMENT]

---

## 12. Explicit Non-Scope

The authorization **must not** include, and this package does not propose: [USER-PROVIDED GOVERNANCE CONTEXT + CERTIFIED EVIDENCE constraints]

- Position ownership (P/D-3) — no position fields added anywhere
- Session ownership / consumption (P/D-2) — no `session_id`, no consumption command
- Workflow activation — island remains dormant, ownerless (ADR-041 §18)
- Scheduling activation — BCMP-013 remains **NOT AUTHORIZED** (ADR-041 §18; reservation intact)
- Completer-identity redesign (P/D-5) — `CompleteLessonCommand.teacher_id` binding unchanged
- New aggregates, new APIs, new tables, new migrations
- DB schema changes (event data is not persisted)
- BCMP-016 creation
- Shared-kernel change — `DomainEvent` base (`app/domains/shared/domain_event.py`) is **not** modified (ADR-025 freeze; peers place `tenant_id` on subclasses)
- Business-rule or lifecycle changes to `Lesson` (state machine, milestone derivation, BR-TEA rules)
- Dual events, compatibility shims, replay machinery

---

## 13. Certified Surface Protection

The following certified Teaching V1 components **must remain unchanged** during any v2 implementation (unless a separate authorization says otherwise): [CERTIFIED EVIDENCE — ADR-021 freeze + BCMP-001R certification]

| Component | Protection rationale |
|---|---|
| `Lesson` aggregate (`app/domains/teaching/entities/lesson.py`) | Certified aggregate; all lifecycle/milestone logic; **unchanged under recommended mechanism 11.3-A** |
| `LessonStatus`, `LessonNumber` VOs | Certified value objects |
| Lesson lifecycle state machine + BR-TEA-01…15 rule set | Certified business rules; v2 adds tenant context only |
| Teaching commands/queries/handlers logic | Certified application surface; only the publish path may gain enrichment under 11.3-A |
| `app/api/v1/lessons.py` endpoints + LessonDTO response contract | Certified API; no request/response change |
| `SqlAlchemyLessonRepository` + `lesson_table` + migration `9c4a7e2f6b10` | Certified persistence; no schema change |
| 157 teaching-scoped tests / 2,528 full suite | Certified regression baseline; tests may only be **added** (v2 contract tests), not altered in meaning |

**What may change under v2 (and only after authorization):** the affected event classes' payload fields, `event_version` 1→2, the emission/enrichment site, the catalog document, and additive tests. [IMPLEMENTATION REQUIREMENT]

---

## 14. Risks

| Risk | Assessment | Mitigation |
|---|---|---|
| Scope creep (transport mechanism B changing the aggregate) | Medium if mechanism B chosen silently | Board must explicitly choose 11.3-A (recommended) or authorize B separately |
| Event-set ambiguity (3 vs 9) | Low — both readings are "tenant_id only" | Board decides in the authorization text (§11.2) |
| Catalog drift (outbox clause, payload-table gaps) | Pre-existing, documented §6 | Catalog v2 update corrects payload tables; outbox remains a separate future capability (not authorized) |
| Future consumer assumptions | Zero consumers today; catalog documents Assessment | v2 catalog records `event_version` 2 + tenant field so future consumers can discriminate |
| Shared-kernel accident | If implemented by editing `DomainEvent` base | Prohibited explicitly (§12); peers set precedent (subclass field) |
| P/D ratification absence misread as evidence | Governance risk | This package classifies it USER-PROVIDED GOVERNANCE CONTEXT (§3–§4); the v2 authorization is self-contained |

---

## 15. Open Questions

1. **Exact event set** — 3 integration events (Option A, recommended) or all 9 (Option B)? [OPEN QUESTION — Board scope choice; §11.2]
2. **Transport mechanism** — application-layer enrichment (recommended) vs aggregate-carried tenant (certified-surface change)? [OPEN QUESTION — §11.3]
3. **Field cardinality** — is `tenant_id` a required field (breaking for hypothetical constructors) or defaulted? Repository evidence is silent; catalog rule treats the field addition as non-breaking. Recommendation: **required field** supplied by the existing tenant context (peer pattern — peers' tenant_id is required); this preserves the non-breaking classification because **no consumers or external constructors exist**. [RECOMMENDATION / OPEN QUESTION on exact cardinality]
4. **Catalog re-freeze** — new freeze date + version marker for TEACH-002 update; whether the catalog retains the unimplemented outbox clause. [OPEN QUESTION — documentation governance]
5. **P/D-1…P/D-5 ratification status** — the Board may wish to treat the missing ratification record as a precondition for any Teaching-contract change. This package does not require it (the v2 scope is self-contained); the Board decides. [OPEN QUESTION — governance sequencing]

---

## 16. Implementation Requirements

*Apply only after Board authorization — NOT part of this act.* [IMPLEMENTATION REQUIREMENT]

1. Add `tenant_id: str` to the payloads of the affected events (per §11.2 choice) — **on the event subclasses**, never on the shared base.
2. Set `event_version = 2` on the affected events (catalog-mandated minor bump for added fields).
3. Source the value from the existing `ICurrentUser.tenant_id` → `get_current_tenant` context at the API boundary; per §11.3 choice (recommended: application-layer enrichment; aggregate and commands untouched).
4. Update `TEACHING_EVENT_CATALOG.md` to v2: payload tables, version markers, new freeze date.
5. Add tests pinning the new payload/version; existing 157 teaching tests must remain green unchanged.
6. **No** schema/migration/API/seed changes; **no** outbox, dual events, or shims.
7. Post-implementation: re-run full suite (2,528 baseline) + teaching scoped (157) + independent certification review (BCMP-001R precedent).

---

## 17. Proposed Board Authorization

**Recommended authorization text (for the Board to issue or amend):**

> **Authorization — Teaching Event Contract v2 (`tenant_id`).**
> The Board authorizes the evolution of the Teaching Event Contract from v1 to v2 by adding `tenant_id` to **<Option A: the three integration events UnitCompleted, LevelMidpoint, LevelCompleted | Option B: all nine Teaching events>**, with `event_version` 1 → 2, sourced from the existing authenticated tenant context (`ICurrentUser.tenant_id` / `get_current_tenant`), delivered via **<Option A: application-layer enrichment — Lesson aggregate and Teaching V1 business semantics unchanged>**. Scope is strictly limited to event payloads, event_version, the TEACH-002 catalog document, and additive tests. All other components of certified Teaching V1 remain frozen. No schema, migration, API, seed, or shared-kernel changes are authorized. No BCMP-016. Scheduling (BCMP-013) and Workflow remain NOT AUTHORIZED. This authorization does not constitute or imply ratification of P/D-1…P/D-5.

**If the Board authorizes:**
1. **Exactly what is authorized:** add `tenant_id` to Teaching event payloads; bump `event_version` 1→2; update the catalog; add tests. Nothing else.
2. **Exact events affected:** per §11.2 choice (recommended: 3 integration events).
3. **Exact version treatment (repository-supported):** `v1 → v2` — added-field minor bump per TEACH-002 catalog rule. [CERTIFIED EVIDENCE]
4. **Exact `tenant_id` source:** existing `ICurrentUser.tenant_id` (JWT claim, ADR-027) via `get_current_tenant`. [CERTIFIED EVIDENCE]
5. **Exact implementation boundaries:** event subclass payloads + version; publish-path enrichment (recommended); catalog doc; additive tests. Aggregate, domain rules, API contract, persistence, shared kernel untouched.
6. **Remains prohibited:** aggregate changes (unless mechanism B chosen explicitly), business-semantics changes, schema/migration/API/seed changes, shared-kernel edits, dual events, shims, BCMP-016, Scheduling/Workflow activation.

---

## 18. Governance Gate Status

| Gate | Status |
|---|---|
| HEAD/baseline verified | ✅ `fbc6dde` |
| P/D-1…P/D-5 ratification in repository | ❌ NOT PRESENT → classified USER-PROVIDED GOVERNANCE CONTEXT (does not block; §4) |
| Current event contract verified from source | ✅ 9 events, all v1, no `tenant_id` (§5) |
| Catalog verified | ✅ TEACH-002 frozen 2026-07-28; versioning rule = added field → minor bump (§6, §8) |
| `tenant_id` source established | ✅ existing authenticated-tenant mechanism (§7) |
| Peer precedent | ✅ aligns with platform norm (§9) |
| Consumer/compatibility impact | ✅ zero consumers; no schema/API/migration/replay work (§10) |
| Version treatment | ✅ `v1 → v2` supported by catalog rule (§8) |
| Contradiction protocol | ✅ no STOP condition triggered; one governance divergence classified, not reinterpreted (§3–§4) |
| Scope bounded | ✅ §11–§12 |

**FINAL GATE: READY FOR BOARD AUTHORIZATION**

The proposed authorization is technically coherent and sufficiently bounded. The two open items (exact event set §11.2; transport mechanism §11.3) are **Board scope choices stated in the authorization text** — they do not block presentation; they must be **stated in the authorization**, not left implicit.

---

# FINAL OUTPUT

**EDUNOVA V1 — TEACHING EVENT CONTRACT V2 AUTHORIZATION PACKAGE**

Baseline:
- HEAD: `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (= `fbc6dde`) — verified ✅
- Branch: `chore/tech-003-repository-hygiene`
- Working tree: `M PROJECT_STATUS.yaml` (pre-existing, non-Teaching) + untracked governance docs — Teaching source untouched
- Code changes: **0** · Test changes: **0** · Schema/migration changes: **0** · API changes: **0** · DB mutations: **0** · ADR created: **0** · Governance changes: **0** (one artifact created)

Governance classification:
- P/D-1…P/D-5 Board ratification: **USER-PROVIDED GOVERNANCE CONTEXT** — no repository ratification record exists (verified: only the three prior verification artifacts reference P/D; they record UNKNOWN / BOARD DECISION REQUIRED / NOT READY)
- All technical claims: independently verified from repository (9 event files, DomainEvent base, TEACH-002 catalog, peer events ×8, `get_current_tenant`, consumers, outbox)
- No contradiction found requiring STOP; the one governance divergence is classified, not reinterpreted

Event contract (CERTIFIED EVIDENCE):
- 9 events, all `event_version = 1`, **none carries `tenant_id`**
- Base `DomainEvent` (shared kernel, ADR-025): no `tenant_id`; `to_dict()` serializes base metadata only
- Catalog TEACH-002 frozen 2026-07-28; versioning rule: **added payload field = non-breaking = minor version bump**
- Peer norm: attendance (2) + assessment (6) events **all** carry `tenant_id` on the subclass at v1
- Consumers: **ZERO verified** (no subscribe calls, no imports outside Teaching BC, no outbox); Assessment = documented consumer, **CONSUMER NOT VERIFIED**
- `tenant_id` source: existing `ICurrentUser.tenant_id` (JWT, ADR-027) → `get_current_tenant` — resolved on every `/lessons` endpoint
- Compatibility: no consumer/schema/API/migration/replay/dual-publish/shims required

Version treatment (CERTIFIED EVIDENCE): **`v1 → v2`** — catalog-mandated minor bump for the added field; not assumed, established from TEACH-002 §Event Versioning.

Exact scope (Board choices in brackets):
- Events: **3 integration events** (UnitCompleted, LevelMidpoint, LevelCompleted) [Option A — recommended] | all 9 [Option B]
- Transport: **application-layer enrichment** (aggregate untouched) [recommended] | aggregate-carried tenant [changes certified aggregate — separate authorization]
- Source: existing authenticated tenant context; no new tenancy mechanism
- Catalog v2 doc update + additive tests included

Non-scope: position, session ownership, Workflow, Scheduling (BCMP-013 NOT AUTHORIZED), completer identity, new aggregates/APIs/tables, shared-kernel change, BCMP-016, dual events, shims.

Risks: scope creep via mechanism B (mitigated: Board must choose); event-set ambiguity (Board decides); pre-existing catalog drift (documented §6); P/D ratification misread (classified §3–§4).

Open questions: event set (3 vs 9); transport mechanism; `tenant_id` cardinality (required — recommended); catalog re-freeze; P/D ratification as precondition (Board's sequencing choice).

Implementation requirements (post-authorization only): subclass-field addition; `event_version=2`; source from `get_current_tenant`; catalog v2 update; additive tests; 157/2,528 suite must stay green; no schema/migration/API/seed/shared-kernel changes; independent certification review.

Scheduling: **HOLD / NOT AUTHORIZED** (BCMP-013 unchanged)
Workflow: **HOLD / NOT AUTHORIZED** (dormant, unchanged)
Teaching V1: **GO WITH CONDITIONS** (certified surface intact; v2 change authorized separately)

Ratification: **READY FOR BOARD AUTHORIZATION**

Recommended next act:
**Board issues the Teaching Event Contract v2 authorization** (§17 text, with §11.2 event-set and §11.3 transport choices stated explicitly); implementation begins only after that authorization and remains strictly bounded to event payloads, event_version 1→2, catalog v2, and additive tests.

FINAL VERDICT: ⚠
