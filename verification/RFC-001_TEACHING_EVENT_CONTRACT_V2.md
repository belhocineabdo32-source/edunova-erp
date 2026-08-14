# EDUNOVA V1 — RFC-001: TEACHING EVENT CONTRACT V2

## 1. RFC Metadata

| Field | Value |
|---|---|
| **RFC** | RFC-001 |
| **Title** | Teaching Event Contract v2 — `tenant_id` on the three Teaching integration events |
| **Type** | Governance / Documentation (formal RFC for an integration-event contract change) |
| **Change class** | MAJOR (integration event contract change — `docs/git/VERSIONING_POLICY.md`) |
| **Repository** | `C:\Users\abdos\OneDrive\Desktop\EduNova\edunova-erp` |
| **HEAD** | `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (`fbc6dde`) |
| **Branch** | `chore/tech-003-repository-hygiene` |
| **Date** | 2026-08-12 |
| **Author** | Governance / Documentation Agent (this act) |
| **Mutations** | 0 code / 0 tests / 0 schema / 0 migrations / 0 API / 0 registers / 0 ADR / 0 commits. Only this RFC file is created. |

**Evidence classification legend** used throughout: [CERTIFIED EVIDENCE] repository-verified · [REPOSITORY GOVERNANCE POLICY] policy text · [USER-PROVIDED GOVERNANCE CONTEXT] supplied by user, not repository-verified · [IMPLEMENTATION FACT] source-verified implementation state · [RECOMMENDATION] proposed · [OPEN QUESTION] not established.

---

## 2. Executive Summary

This RFC formally documents the **Teaching Event Contract v2** change — adding `tenant_id` to the three Teaching integration events (`UnitCompleted`, `LevelMidpoint`, `LevelCompleted`) and evolving their event contract from **v1 → v2** — as required by the EduNova governance policy for an integration-event contract change (Major classification).

The change **is already implemented, tested, and independently reviewed** in the repository. This RFC records that fact transparently as a governance gap (see §5): implementation preceded the formal RFC → Architecture Review → ADR → ARB chain. This RFC does **not** retroactively authorize the implementation; it is the first formal artifact of the missing governance chain, enabling the Architecture Review to proceed as the next separate act.

The RFC's final gate is **READY FOR ARCHITECTURE REVIEW** — the technical content is complete and repository-verified. Governance completion (ADR, ARB, certification, release) remains outstanding and is explicitly NOT satisfied by this act.

---

## 3. Problem Statement

**Governance problem:** The repository's authoritative release policy classifies "Integration event contract changes" as a **MAJOR (2.0)** change requiring the process:

```
RFC → Architecture Review → ADR → Implementation → Testing → Certification → Release
```

[REPOSITORY GOVERNANCE POLICY — `docs/git/VERSIONING_POLICY.md` §Major (2.0)]

ADR-021 (Core Domain Freeze Policy) lists "Integration event contract changes" among **Forbidden Changes requiring a formal RFC and architectural review**. [REPOSITORY GOVERNANCE POLICY — ADR-021 §Forbidden Changes]

The Teaching Event Contract v2 change (adding `tenant_id` to three existing integration events) is exactly such a change. The governance audit established that the RFC → Architecture Review → ADR → ARB → Certification → Release chain was **not formally completed** for this change before implementation. This RFC is the first step of that chain, documenting the change precisely so the remaining gates can proceed.

**Technical problem (context):** Teaching integration events lacked tenant context in their payloads while certified peer domains (Attendance, Assessment) carry `tenant_id` on every event. The v2 change aligns Teaching with the established peer convention. [CERTIFIED EVIDENCE — peer event sources; see §10]

---

## 4. Governance Context

### 4.1 Authoritative governance rules (verified)

| Source | Rule |
|---|---|
| `docs/git/VERSIONING_POLICY.md` | "Integration event contract changes" → **MAJOR (2.0)**; process `RFC → Architecture Review → ADR → Implementation → Testing → Certification → Release` [REPOSITORY GOVERNANCE POLICY] |
| ADR-021 (Core Domain Freeze) | "Integration event contract changes" = **Forbidden Change** requiring "a formal RFC and architectural review"; change process chain includes "ADR (if required)" [REPOSITORY GOVERNANCE POLICY] |
| Constitution §12 (`docs/governance/BCMP_CONSTITUTION.md`, frozen v1.0) | Change pipeline: **Decision Matrix → ADR → ARB approval** (recorded in ADR_INDEX + PROJECT_STATUS version bump, appended not edited) [REPOSITORY GOVERNANCE POLICY] |
| ADR_INDEX | 65 ADR references; **no ADR ratifies Teaching Event Contract v2** (verified: no "event contract v2" entry) [CERTIFIED EVIDENCE] |

### 4.2 Governance chain state for this change (verified)

| Gate | State | Evidence |
|---|---|---|
| RFC | **THIS ACT** (RFC-001) | no prior RFC artifact existed (repo-wide search: zero RFC files) [CERTIFIED EVIDENCE] |
| Architecture Review | NOT YET PERFORMED | no architecture-review artifact for this change [CERTIFIED EVIDENCE] |
| ADR | NOT CREATED | no ADR covers this change [CERTIFIED EVIDENCE] |
| ARB approval | NOT PERFORMED | the only `*_BOARD_RATIFICATION*` artifact is ADR-041 (Teacher domain — different subject) [CERTIFIED EVIDENCE] |
| Implementation | ALREADY EXISTS (pre-chain) | §23 [IMPLEMENTATION FACT] |
| Testing | COMPLETE (2,534 full / 163 Teaching) | §23 [CERTIFIED EVIDENCE] |
| Certification | NOT SATISFIED for Major release | CORE-001 (2026-07-29) certifies Teaching V1, predates v2 [CERTIFIED EVIDENCE] |
| Release | NOT PERFORMED | no release tag for this change [CERTIFIED EVIDENCE] |

### 4.3 Prior Teaching governance artifacts (informational)

`verification/EDUNOVA_V1_TEACHING_GAP_CLOSURE_AUDIT.md` · `…_CONTRACT_RATIFICATION.md` (NOT READY) · `…_BOARD_DECISION_PACK.md` (P/D dockets, Board status UNKNOWN) · `…_EVENT_CONTRACT_V2_AUTHORIZATION_PACKAGE.md` (final gate: READY FOR BOARD AUTHORIZATION — not an issued authorization) · `…_EVENT_VERSIONING_GOVERNANCE_RESOLUTION.md` (RESOLVED — INDEPENDENT VERSIONING) · `…_EVENT_CONTRACT_V2_IMPLEMENTATION_REPORT.md`. [CERTIFIED EVIDENCE — files exist]

These artifacts are analysis/reporting instruments; **none is an RFC, ADR, or ARB decision**. [RECOMMENDATION — classification of their nature; verified: none claims RFC/ADR/ARB status]

---

## 5. Governance Gap Disclosure

**GOVERNANCE GAP / PROCESS NON-CONFORMANCE**

> Implementation of Teaching Event Contract v2 exists before completion of the formal RFC → Architecture Review → ADR → ARB governance chain.

This is recorded explicitly and transparently. It is classified as a **governance gap / process non-conformance**, **not** a technical failure: the implementation passed independent technical review (PASS — READY FOR TEACH-002 RE-FREEZE; 3 PASS / 2 MINOR / 0 MAJOR / 0 BLOCKER) and all test gates are green. [CERTIFIED EVIDENCE — implementation report, review output]

**Not fabricating authorization:** No repository artifact records who authorized the implementation or a Board/ARB decision for this change. This RFC does not claim any such authorization exists. [CERTIFIED EVIDENCE — no ARB/Board artifact for this change]

**P/D-1…P/D-5 source:** The five policy decisions were provided as Board-ratified governance context by the user, but **no repository Board/ARB artifact represents them**. They are labeled throughout this RFC as [USER-PROVIDED GOVERNANCE CONTEXT], never as repository-certified governance evidence. [CERTIFIED EVIDENCE — no `*_BOARD_RATIFICATION*` artifact for the Teaching contract; §14]

**This RFC does not repair the history, does not retroactively authorize the implementation, and does not substitute for the missing gates.** It documents the change so the remaining gates can proceed. [RECOMMENDATION]

---

## 6. Current Teaching Event Contract

### 6.1 All nine Teaching events — source-verified current state [CERTIFIED EVIDENCE — `app/domains/teaching/events/*.py`]

| Event | Type (TEACH-002) | Version | tenant_id | Payload fields (source) |
|---|---|---|---|---|
| `LessonScheduled` | Internal | 1 | absent | lesson_id, group_id, lesson_number, level_code, program_code, teacher_id, date, start_time |
| `LessonStarted` | Internal | 1 | absent | lesson_id, group_id, lesson_number, teacher_id, started_at |
| `LessonCompleted` | Internal | 1 | absent | lesson_id, group_id, lesson_number, level_code, program_code, unit_number, teacher_id, topic, materials_covered, completed_at |
| `LessonCancelled` | Internal | 1 | absent | lesson_id, group_id, lesson_number, reason |
| `LessonPostponed` | Internal | 1 | absent | lesson_id, group_id, lesson_number, reason |
| `TeacherReplaced` | Internal | 1 | absent | lesson_id, group_id, lesson_number, original_teacher_id, substitute_teacher_id |
| **`UnitCompleted`** | **Integration** | **2** | **present** | lesson_id, program_code, level_code, unit_number, completed_at, **tenant_id** |
| **`LevelMidpoint`** | **Integration** | **2** | **present** | lesson_id, program_code, level_code, completed_at, **tenant_id** |
| **`LevelCompleted`** | **Integration** | **2** | **present** | lesson_id, program_code, level_code, completed_at, **tenant_id** |

### 6.2 Shared base [CERTIFIED EVIDENCE — `app/domains/shared/domain_event.py`]

`DomainEvent` (shared kernel, ADR-025 frozen): `event_id, occurred_at, aggregate_id, aggregate_type, event_version=1, correlation_id, causation_id`; `to_dict()` serializes base metadata only (subclass payload fields are not included in `to_dict()`). **No `tenant_id` on the base** — tenant is a subclass field, matching peer convention.

### 6.3 Producers [CERTIFIED EVIDENCE]

All nine events are produced by the `Lesson` aggregate (`app/domains/teaching/entities/lesson.py`): `LessonScheduled` (create/reschedule), `LessonStarted` (begin), `LessonCompleted` + the three milestone events (`_check_milestones`: `UnitCompleted`, `LevelMidpoint`, `LevelCompleted`), `LessonCancelled` (cancel), `LessonPostponed` (postpone), `TeacherReplaced` (replace_teacher). No other producer exists (verified: the three v2 events are constructed only inside `_check_milestones`).

### 6.4 Consumers [CERTIFIED EVIDENCE]

**Zero verified consumers.** No `.subscribe()` calls in production `app/` code; no imports of Teaching events outside the Teaching BC; per-request `InMemoryEventPublisher` (no outbox, no durable transport). TEACH-002 documents Assessment BC as the intended consumer of the three integration events — **CONSUMER NOT VERIFIED in code** (documented intent only).

---

## 7. Proposed v2 Contract

The v2 contract is **already implemented**; this RFC ratifies its definition for the governance chain. [IMPLEMENTATION FACT — source-verified]

### 7.1 Integration events (v2)

```
UnitCompleted (v2):    lesson_id, program_code, level_code, unit_number, completed_at, tenant_id
LevelMidpoint (v2):    lesson_id, program_code, level_code, completed_at, tenant_id
LevelCompleted (v2):   lesson_id, program_code, level_code, completed_at, tenant_id
```

- All v1 fields preserved, names unchanged, no unrelated fields added, no business-meaning change [CERTIFIED EVIDENCE — source diff vs HEAD]
- `event_version: int = 2` declared on the event subclass (overrides the base default of 1) [IMPLEMENTATION FACT]
- `tenant_id: str = ""` default — required for aggregate construction (the tenant-free `Lesson` aggregate constructs events without tenant); application-layer enrichment overwrites it with the authenticated tenant before publication (see §8). This default was classified **ACCEPTABLE / repository-supported** by the independent review (Enrollment `EnrollmentCreated.tenant_id: str = ""` precedent, `app/domains/enrollment/events/enrollment_created.py:19`); MINOR residual: non-production callers could construct an empty-tenant event. [CERTIFIED EVIDENCE — review finding F-1/F-2]

### 7.2 Internal events (unchanged, v1)

The six internal events remain v1 and tenant-free. No change proposed. [CERTIFIED EVIDENCE — source]

### 7.3 Catalog

TEACH-002 re-frozen at v2 (2026-08-12): the three integration events documented at version 2 with `tenant_id`; internal events at v1; contract-evolution record and versioning-independence statement added. [CERTIFIED EVIDENCE — `edunova-blueprint/governance/TEACHING_EVENT_CATALOG.md`]

---

## 8. tenant_id Source

Verified path [CERTIFIED EVIDENCE — `app/api/v1/lessons.py`, `app/api/v1/identity/dependencies.py`, `app/application/teaching/handlers.py`]:

```
Authenticated request
        ↓
ICurrentUser.tenant_id        (JWT claim; ADR-027 tenancy = school, 1:1)
        ↓
get_current_tenant            (dependencies.py:345 — raises 403 when the principal has no active tenant)
        ↓
complete_lesson API adapter   (tenant_id: str = Depends(get_current_tenant))
        ↓
CompleteLessonHandler(repo, uow, publisher, tenant_id=tenant_id)   (constructor injection)
        ↓
_enrich_tenant(lesson.pull_events(), self._tenant_id)              (application-layer enrichment)
        ↓
publish_many(enriched_events)   (post-commit, pre-publish)
```

- **Source: authenticated tenant context** — never from request payload, never fabricated, never from aggregate state. [CERTIFIED EVIDENCE]
- **Mechanism: application-layer enrichment** — `dataclasses.replace(event, tenant_id=tenant_id)` applied only to the three integration event types, strictly between `pull_events()` and `publish_many()` (after `UnitOfWork.commit()`, before publication). Internal events pass through unchanged. [CERTIFIED EVIDENCE — `_enrich_tenant` in handlers.py]
- **No new tenancy abstraction** — uses the existing authenticated-tenant mechanism. [CERTIFIED EVIDENCE]
- **Domain isolation:** the `Lesson` aggregate has no tenant field, no HTTP/JWT imports (verified: zero `tenant/jwt/HTTP/Request` matches in `lesson.py`). [CERTIFIED EVIDENCE]

---

## 9. Event Versioning

### 9.1 Mechanism [CERTIFIED EVIDENCE]

- Version is encoded in the `event_version: int` field on the `DomainEvent` base (default 1), overridden per-subclass (v2 on the three integration events).
- Event names unchanged; version is **not** encoded in the class name, registry, or payload keys.
- The three integration events declare `event_version: int = 2`; the six internal events inherit the base default 1.

### 9.2 Why v1 → v2 [REPOSITORY GOVERNANCE POLICY — TEACH-002 §Event Versioning]

TEACH-002 (frozen 2026-07-28) states: "All events are version 1 at freeze time. Version increments when: Payload fields are added (non-breaking) — minor version bump; Payload fields are removed or renamed (breaking) — major version bump; Business meaning changes — major version bump."

Adding `tenant_id` = **added payload field** = non-breaking = **minor event-version bump** → **v1 → v2** for the three affected events. The independent governance resolution (`verification/EDUNOVA_V1_EVENT_VERSIONING_GOVERNANCE_RESOLUTION.md`) established that the event-level version is an **independent dimension** from the EduNova release SemVer. [CERTIFIED EVIDENCE]

### 9.3 Dimension separation [CERTIFIED EVIDENCE]

```
event_version            = 2          (TEACH-002 — per-event contract version)
project tracking scale   = 10.72.0    (project/act tracking; NOT a release)
product release SemVer   = MAJOR-classified (VERSIONING_POLICY — classification only; no release number)
```

---

## 10. Peer-Domain Precedent

[CERTIFIED EVIDENCE — event sources]

| Domain | Events | tenant_id | Version | Pattern |
|---|---|---|---|---|
| Attendance | `AttendanceRecorded`, `LearningSessionCreated` | required field on subclass | v1 | aggregate carries tenant; event populated at construction |
| Assessment | 6 events (`AssessmentScheduled`, `AssessmentStarted`, `AssessmentCompleted`, `AssessmentPublished`, `StudentPassed`, `StudentFailed`) | required field on subclass | v1 | aggregate/command context; "mission mandate — every event carries tenant_id" |
| Enrollment | `EnrollmentCreated` | `tenant_id: str = ""` (defaulted) | v1 | **defaulted-field precedent** — "defaults keep legacy instantiations/consumers compatible" |
| Teaching (v2) | 3 integration events | defaulted `""` + application-layer enrichment | v2 | aggregate-free tenant (deviation driven by the authorized "aggregate untouched" design) |

**Convention established:** `tenant_id` is placed on the **event subclass** (never the shared base); peer events carry tenant at v1; the defaulted-empty-string pattern has certified precedent (Enrollment). Teaching's application-layer enrichment is the authorization-prescribed mechanism for the tenant-free aggregate. [CERTIFIED EVIDENCE]

---

## 11. Compatibility Analysis

| Concern | Verified state | Classification |
|---|---|---|
| v1 consumer compatibility | **Zero consumers exist** — no code consumes Teaching events; TEACH-002 documents Assessment as intent only | No v1 consumer to break [CERTIFIED EVIDENCE] |
| v2 consumers | None yet (in-memory publisher, no subscribers, no outbox) | N/A [CERTIFIED EVIDENCE] |
| Dual publishing | Not implemented, not required (no consumers; prohibited by the authorization scope) | N/A [CERTIFIED EVIDENCE] |
| Migration requirements | **None** — events are not persisted; no schema/migration change (verified: zero alembic/db diffs) | None [CERTIFIED EVIDENCE] |
| Replay implications | No event storage exists — replay is not applicable today; a future outbox/transport would consume post-enrichment events | N/A [CERTIFIED EVIDENCE] |
| Historical v1 events | None stored; old v1 event classes remain importable/readable (class definitions unchanged except additive fields) | Compatible [CERTIFIED EVIDENCE] |
| Ordering | Unchanged — emission triggers and ordering semantics untouched (`_check_milestones` logic unchanged) | Compatible [CERTIFIED EVIDENCE] |
| Idempotency | Catalog idempotency keys unchanged (`program_code + level_code + unit_number + occurred_at` etc.); `tenant_id` addition does not alter them | Compatible [CERTIFIED EVIDENCE] |
| Consumer coordination | No consumers to coordinate; future consumers receive the additional field per catalog v2 | N/A [CERTIFIED EVIDENCE] |

**Compatibility conclusion:** additive, non-breaking at the event level; zero runtime consumers; no migration/replay/dual-publish requirements. [CERTIFIED EVIDENCE]

---

## 12. Consumer / Replay Analysis

- **Consumers:** zero verified (grep of `.subscribe()` = 0; no imports of Teaching events outside the BC; per-request in-memory publisher). TEACH-002's documented consumer (Assessment BC) is **CONSUMER NOT VERIFIED** in code. [CERTIFIED EVIDENCE]
- **Replay:** no event persistence exists; the catalog's outbox clause is unimplemented. Replay semantics are therefore **not applicable today** and **OPEN QUESTION** for any future durable transport (would need to define how v1/v2 events are distinguished and replayed). [CERTIFIED EVIDENCE + OPEN QUESTION]
- **Enrichment guarantees:** production path always enriches before publish (`get_current_tenant` raises 403 when absent; no skip branch in `_enrich_tenant`). [CERTIFIED EVIDENCE]

---

## 13. Security / Tenant Isolation

| Concern | Verified state |
|---|---|
| Cross-tenant leakage | No path for leakage: tenant comes from the authenticated claim; persistence remains tenant-scoped (unchanged repo `_scoped()`); events are in-memory post-commit with zero subscribers [CERTIFIED EVIDENCE] |
| Tenant fabrication | Impossible in production path — `get_current_tenant` 403-guards; enrichment passes the exact authenticated value (test-verified: `test_tenant_id_not_fabricated_from_arbitrary_data`) [CERTIFIED EVIDENCE] |
| Empty-tenant exposure | Not possible via production path; the `""` default is pre-enrichment construction state only; residual risk limited to non-production direct constructors (independent review F-2, MINOR) [CERTIFIED EVIDENCE] |
| Domain isolation | No tenant/JWT/HTTP in domain code [CERTIFIED EVIDENCE] |

---

## 14. P/D-1…P/D-5 Context

The five policy decisions were provided as Board-ratified governance context by the user. **No repository Board/ARB artifact represents them** (verified: the only `*_BOARD_RATIFICATION*` file is ADR-041, a different subject). They are therefore labeled **[USER-PROVIDED GOVERNANCE CONTEXT]** and are **not** treated as repository-certified governance evidence.

| Decision | Content | Repository status |
|---|---|---|
| P/D-1 | `LevelCompleted` keeps certified catalog semantics (Teaching lesson-count signal; Assessment consumer); BR-056 becomes future Workflow policy | Consistent with TEACH-002 catalog + code [CERTIFIED EVIDENCE]; decision itself [USER-PROVIDED GOVERNANCE CONTEXT] |
| P/D-2 | Attendance owns `learning_sessions` for V1; no Teaching/Scheduling session-ownership invention | Consistent with ADR-032 + production anchor [CERTIFIED EVIDENCE]; decision itself [USER-PROVIDED GOVERNANCE CONTEXT] |
| P/D-3 | Position ownership deferred; no authoritative position owner in V1 | Consistent with certified Group/Teaching/Attendance having zero position fields [CERTIFIED EVIDENCE]; decision itself [USER-PROVIDED GOVERNANCE CONTEXT] |
| P/D-4 | Teaching events require `tenant_id`; event contract v1 → v2 per authoritative versioning rules | **This RFC's subject**; versioning rule verified in TEACH-002 [CERTIFIED EVIDENCE]; decision itself [USER-PROVIDED GOVERNANCE CONTEXT] |
| P/D-5 | Existing permission-gating sufficient for V1; completer-identity binding is post-V1 hardening | Consistent with current API behavior (`teacher_id` optional at complete endpoint) [CERTIFIED EVIDENCE]; decision itself [USER-PROVIDED GOVERNANCE CONTEXT] |

---

## 15. Scope

**STRICTLY** the Teaching Event Contract v2 change:

- add `tenant_id` to the ratified Teaching integration-event contract (3 events)
- evolve the relevant Teaching integration-event version v1 → v2
- preserve Teaching V1 business semantics
- preserve the Teaching aggregate/domain model
- preserve existing Teaching lifecycle semantics
- preserve existing API semantics
- preserve database schema
- preserve Scheduling status (HOLD)
- preserve Workflow status (HOLD)

---

## 16. Explicit Non-Scope

This RFC does **not** propose, and its scope does **not** include:

- Scheduling implementation (BCMP-013 — NOT AUTHORIZED, unchanged)
- Workflow activation (HOLD, unchanged)
- BCMP-016 creation
- Universal Person
- GroupPriceSet
- Teaching-Advisor
- Finance changes
- new tenancy abstraction
- new event bus architecture / outbox / durable transport
- new aggregate model
- new state machine
- API redesign
- database migration
- unrelated Teaching refactor
- completer-identity redesign (P/D-5 post-V1 hardening)

This RFC also does **not** authorize: implementation, migration, API changes, Scheduling, Workflow, BCMP-013 activation, BCMP-016 creation, release, or production deployment. [REPOSITORY GOVERNANCE POLICY — Major process requires the full chain; §24]

---

## 17. Risks

| # | Risk | Classification |
|---|---|---|
| 1 | **Governance sequence violation** — implementation preceded RFC/AR/ADR/ARB; the chain must still be completed before any Major release | **CONFIRMED RISK** (recorded §5; remediation = complete the gates, not rewrite history) |
| 2 | **Consumer compatibility** — zero consumers today; a future consumer must read v2 payloads | **POTENTIAL RISK** (no consumer to break today; catalog v2 documents the contract) |
| 3 | **Event replay compatibility** — no event storage exists; future replay of mixed v1/v2 events undefined | **OPEN QUESTION** (no evidence; tied to the unimplemented outbox) |
| 4 | **Tenant propagation correctness** — enrichment always applied in production path; residual: non-production direct constructors can emit empty tenant | **POTENTIAL RISK** (MINOR, per independent review F-2; documented in event docstrings) |
| 5 | **Version ambiguity** — event v2 vs project 10.72.0 vs MAJOR release classification are three dimensions; risk of conflation | **POTENTIAL RISK** (mitigated by the governance resolution + this RFC's §9.3) |
| 6 | **Historical v1 event handling** — no v1 events stored; old classes remain importable | **POTENTIAL RISK** (low; no persisted history exists) |
| 7 | **Cross-tenant leakage** — tenant from authenticated claim only; persistence tenant-scoped | **POTENTIAL RISK** (no verified path; 403-guarded) |
| 8 | **Consumer coordination** — no consumers to coordinate today; future Assessment/Workflow consumers must be catalog-aware | **POTENTIAL RISK** (documented; catalog v2 re-frozen) |

---

## 18. Open Questions

1. Future durable transport (outbox) replay semantics for v1/v2 events — not established (no outbox exists). [OPEN QUESTION]
2. Whether the Board/ARB will accept the existing authorization package + governance resolution + independent review as satisfying any portion of the RFC/Architecture-Review gates — requires an explicit ARB decision; no repository evidence supports equivalence. [OPEN QUESTION]
3. Release-certification mechanics for a first MAJOR release — no precedent exists (only v1.0.0/v1.0.1 PATCH-class releases). [OPEN QUESTION]

---

## 19. Architecture Review Questions

The subsequent Architecture Review must answer, from repository evidence:

1. Is v1 → v2 the correct version transition for the three integration events (per TEACH-002's added-field rule)?
2. Is `tenant_id` sourced from the correct existing mechanism (authenticated `ICurrentUser.tenant_id`, application-layer enrichment)?
3. Is the v2 payload compatible with certified peer-domain conventions (subclass field, tenant at v1 for peers)?
4. Are existing consumers protected (zero consumers; Assessment = documented intent)?
5. Is dual publishing required (no consumers; not implemented)?
6. Are replay semantics safe (no storage; future outbox undefined)?
7. Are historical v1 events still valid (none stored; classes remain importable)?
8. Is the scope sufficiently narrow (3 events + enrichment; no non-scope touched)?
9. Does the change preserve Teaching V1 semantics (aggregate, lifecycle, milestone derivation unchanged)?
10. Does the change require any additional architectural component (no outbox/transport/schema added)?

This RFC does **not** answer these by assumption — they are inputs to the Architecture Review gate. [RECOMMENDATION]

---

## 20. Proposed ADR Scope

**No ADR is created by this RFC.** The proposed future ADR scope is:

> "Ratify Teaching Event Contract v2 as a Core Domain integration-event contract change, including `tenant_id` propagation, event versioning (v1 → v2), compatibility, and explicit non-scope."

ADR creation is a **separate governance act** after RFC + Architecture Review, per VERSIONING_POLICY (RFC → Architecture Review → ADR → …) and Constitution §12 (Decision Matrix → ADR → ARB). [REPOSITORY GOVERNANCE POLICY]

---

## 21. Proposed ARB Decision

**No ARB decision is created by this RFC.** The future ARB will need to approve:

- the RFC (this document)
- the Architecture Review outcome
- the proposed ADR (scope per §20)
- the change scope (§15) and non-scope (§16)
- the compatibility strategy (§11)
- the certification requirement (§23)
- the release requirement (§22)

Per Constitution §12, the ARB verdict is recorded in ADR_INDEX + PROJECT_STATUS version bump, appended not edited. [REPOSITORY GOVERNANCE POLICY]

---

## 22. Release Impact

This change is classified as a **MAJOR release change** per `docs/git/VERSIONING_POLICY.md` ("Integration event contract changes" → Major (2.0)). [REPOSITORY GOVERNANCE POLICY]

**No Major release should be declared complete until all of the following are satisfied:**

```
RFC → Architecture Review → ADR → ARB approval → Release Certification → Signed Release Tag → Release Notes
```

[REPOSITORY GOVERNANCE POLICY — VERSIONING_POLICY Major process; ADR-021 change process; Constitution §12]

- Release tags must be **signed** (`v<MAJOR>.<MINOR>.<PATCH>` format). [REPOSITORY GOVERNANCE POLICY — VERSIONING_POLICY §Tag Format]
- No release number is invented here; no tag is created by this act. [RECOMMENDATION]

---

## 23. Implementation / Testing / Review Status

| Item | Status | Evidence |
|---|---|---|
| Implementation | **ALREADY EXISTS** (pre-governance-chain) | 3 event classes at v2 + `tenant_id`; `_enrich_tenant` in handlers.py; `tenant_id` injected at API adapter; aggregate/shared-kernel untouched [IMPLEMENTATION FACT — source-verified] |
| Testing | **COMPLETE** | 2,534 full suite passed / 0 failed; 163 Teaching-scoped passed; 6 new v2 contract tests (`TestCompleteLessonHandlerEventContractV2`) [CERTIFIED EVIDENCE — independent re-run] |
| Independent review | **COMPLETE** | PASS — READY FOR TEACH-002 RE-FREEZE; 3 PASS / 2 MINOR / 0 MAJOR / 0 BLOCKER; `tenant_id=""` default ACCEPTABLE (Enrollment precedent) [CERTIFIED EVIDENCE] |
| TEACH-002 re-freeze | **COMPLETE** | Re-frozen 2026-08-12 at v2 [CERTIFIED EVIDENCE] |
| Certification | **NOT YET SATISFIED FOR MAJOR RELEASE** | CORE-001 (2026-07-29) certifies Teaching V1 only, predates v2 [CERTIFIED EVIDENCE] |
| Release | **NOT PERFORMED** | no tag; no release notes for this change [CERTIFIED EVIDENCE] |

**This RFC does not claim that the implementation was authorized by this RFC.** The implementation pre-existed the governance chain (recorded in §5). [RECOMMENDATION — transparency; no fabrication]

---

## 24. Governance Preconditions

Before any Major release containing this change can be authorized:

1. **RFC** — this document (created by this act) [THIS ACT]
2. **Architecture Review** — next separate act, answering §19 questions [NOT YET PERFORMED]
3. **ADR** — ratifying Teaching Event Contract v2 as a Core Domain integration-event contract change (§20) [NOT CREATED]
4. **ARB approval** — Architecture Board verdict per Constitution §12, recorded in ADR_INDEX + PROJECT_STATUS [NOT PERFORMED]
5. **Release Certification** — certification of the release content (CORE-001 predates v2 and does not satisfy this) [NOT SATISFIED]
6. **Signed Release Tag + Release Notes** — per VERSIONING_POLICY [NOT PERFORMED]

The implementation, testing, and independent review evidence exist and are cited; they **do not** substitute for gates 1–4 per policy (no repository evidence supports substitution). [REPOSITORY GOVERNANCE POLICY + RECOMMENDATION]

---

## 25. Final Recommendation

**Proceed to the Architecture Review as the next separate governance act.**

The technical change is fully implemented, tested, and independently reviewed; the RFC documents it completely and transparently, including the governance gap (implementation preceded the formal chain). The Architecture Review must answer the §19 questions from repository evidence. No ADR, ARB decision, certification, or release may be created by this act or claimed by this RFC.

---

# FINAL OUTPUT

**EDUNOVA V1 — RFC-001 — TEACHING EVENT CONTRACT V2**

- HEAD: `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (`fbc6dde`) — verified
- Branch: `chore/tech-003-repository-hygiene` — verified
- Working tree: pre-existing implementation + state docs (untouched by this act)
- Code modifications: **0** (this act)
- Test modifications: **0**
- Schema modifications: **0**
- API modifications: **0**
- Migration modifications: **0**
- Register modifications: **0**
- ADR modifications: **0**

Governance status:
- RFC: **THIS ACT** (RFC-001 created)
- Architecture Review: **NOT YET PERFORMED**
- ADR: **NOT CREATED**
- ARB approval: **NOT PERFORMED**
- Release Certification: **NOT SATISFIED**
- Release: **NOT PERFORMED**

Implementation status:
- Implementation: **ALREADY EXISTS** (pre-governance-chain — recorded as governance gap, not fabricated as authorized)
- Testing: **COMPLETE** (2,534 full / 163 Teaching)
- Independent Review: **COMPLETE** (PASS — READY FOR TEACH-002 RE-FREEZE)

Change classification:
**MAJOR** (integration event contract change — VERSIONING_POLICY.md)

Governance gap:
**Implementation of Teaching Event Contract v2 exists before completion of the formal RFC → Architecture Review → ADR → ARB governance chain** — classified GOVERNANCE GAP / PROCESS NON-CONFORMANCE (not technical failure). P/D-1…P/D-5 = USER-PROVIDED GOVERNANCE CONTEXT (no repository Board/ARB artifact).

Technical recommendation:
Proceed to Architecture Review (next separate act) answering the §19 questions; then ADR → ARB → Release Certification → Signed Release Tag → Release Notes. No release number invented; no tag created.

Architecture Review readiness:
**READY**

FINAL VERDICT:
**✓ READY FOR ARCHITECTURE REVIEW**
