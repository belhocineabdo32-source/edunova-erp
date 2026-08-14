# EDUNOVA V1 — ARCHITECTURE REVIEW — RFC-001: TEACHING EVENT CONTRACT V2

## 1. Review Metadata

| Field | Value |
|---|---|
| **Review** | Architecture Review of RFC-001 (Teaching Event Contract v2) |
| **Type** | READ-ONLY governance review — the second gate of the Major-change chain (RFC → Architecture Review → ADR → ARB → Certification → Release) |
| **Repository** | `C:\Users\abdos\OneDrive\Desktop\EduNova\edunova-erp` |
| **HEAD** | `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (`fbc6dde`) |
| **Branch** | `chore/tech-003-repository-hygiene` |
| **RFC under review** | `verification/RFC-001_TEACHING_EVENT_CONTRACT_V2.md` (status: READY FOR ARCHITECTURE REVIEW) |
| **Date** | 2026-08-12 |
| **Mutations** | 0 code / 0 tests / 0 schema / 0 migrations / 0 API / 0 seed / 0 DB / 0 ADR / 0 registers / 0 commits. Only this review artifact is created. |

**Evidence classes:** [CERTIFIED EVIDENCE] repository-verified · [REPOSITORY GOVERNANCE POLICY] policy text · [RFC PROPOSAL] the RFC under review · [USER-PROVIDED GOVERNANCE CONTEXT] user-supplied, not repository-verified · [ARCHITECTURE FINDING] this review's conclusion · [RECOMMENDATION] · [OPEN QUESTION].

---

## 2. Baseline Integrity

| Check | Result |
|---|---|
| HEAD | `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` — matches mandated baseline [CERTIFIED EVIDENCE] |
| Branch | `chore/tech-003-repository-hygiene` — matches [CERTIFIED EVIDENCE] |
| Working tree | 9 tracked modifications — all pre-existing Teaching v2 implementation + state docs (verified: aggregate/shared-kernel diffs empty; code changes confined to the 3 event classes + handlers + 1-line API + tests) [CERTIFIED EVIDENCE] |
| RFC-001 | Present, 32.6 KB, status READY FOR ARCHITECTURE REVIEW [CERTIFIED EVIDENCE] |

No unexpected or unexplained state. No STOP condition triggered.

---

## 3. RFC-001 Scope

The RFC proposes: add `tenant_id` to the three Teaching integration events (`UnitCompleted`, `LevelMidpoint`, `LevelCompleted`), evolving their event contract v1 → v2, preserving Teaching V1 business semantics, aggregate/domain model, lifecycle, API, database schema, Scheduling (HOLD) and Workflow (HOLD) status. [RFC PROPOSAL — §7, §15, §16]

The RFC explicitly discloses that implementation preceded the formal governance chain and classifies this as a governance gap / process non-conformance, not a technical failure. [RFC PROPOSAL — §5]

---

## 4. Governance Context

- `docs/git/VERSIONING_POLICY.md`: "Integration event contract changes" → **MAJOR (2.0)**; process `RFC → Architecture Review → ADR → Implementation → Testing → Certification → Release` [REPOSITORY GOVERNANCE POLICY]
- ADR-021: "Integration event contract changes" = Forbidden Change requiring formal RFC + architectural review [REPOSITORY GOVERNANCE POLICY]
- Constitution §12: Decision Matrix → ADR → ARB approval (recorded in ADR_INDEX + PROJECT_STATUS) [REPOSITORY GOVERNANCE POLICY]
- No ADR, no ARB record, no RFC (before RFC-001) existed for this change; CORE-001 (2026-07-29) certifies Teaching V1 only [CERTIFIED EVIDENCE]
- P/D-1…P/D-5 = [USER-PROVIDED GOVERNANCE CONTEXT] — no repository Board/ARB artifact represents them; not treated as certified governance evidence [CERTIFIED EVIDENCE]

**This review is a governance gate only.** It does not retroactively authorize the pre-existing implementation. [ARCHITECTURE FINDING]

---

## 5. Repository Evidence

Verified this review (source-level):

| Evidence | Location |
|---|---|
| `event_version: int = 1` base default; serialized in `to_dict()` | `app/domains/shared/domain_event.py:15,25` |
| `event_version: int = 2` + `tenant_id: str = ""` on the 3 integration events | `unit_completed.py`, `level_midpoint.py`, `level_completed.py` |
| 6 internal events: no `event_version = 2`, no `tenant_id` (grep) | `app/domains/teaching/events/lesson_*.py`, `teacher_replaced.py` |
| TEACH-002: added payload field = non-breaking minor bump; re-frozen v2 2026-08-12 | `edunova-blueprint/governance/TEACHING_EVENT_CATALOG.md` |
| `get_current_tenant`: `ICurrentUser.tenant_id`, 403 when absent | `app/api/v1/identity/dependencies.py:345-354` |
| Enrichment: `_enrich_tenant` — per-type `isinstance` for exactly 3 event types, `dataclasses.replace`; internal events pass through | `app/application/teaching/handlers.py:42-62` |
| Publish path: `commit()` → `pull_events()` → `_enrich_tenant` → `publish_many` | `handlers.py` CompleteLessonHandler |
| Aggregate: zero tenant/JWT/HTTP references; `git diff` vs HEAD = 0 lines | `app/domains/teaching/entities/lesson.py` |
| Peers: attendance 2 events + assessment 6 events all carry `tenant_id: str`; enrollment `EnrollmentCreated.tenant_id: str = ""` (defaulted precedent) | `app/domains/attendance/events/`, `app/domains/assessment/events/`, `app/domains/enrollment/events/enrollment_created.py:19` |
| Consumers: 0 `.subscribe()` calls; 0 imports of teaching events outside the BC | grep over `app/` |
| Outbox / event persistence: 0 matches | grep over `app/` |
| Repo commit-free; tenant scoping unchanged (`_scoped()`) | `app/infrastructure/persistence/teaching/lesson_repository.py` |
| API diff: 1 line (handler constructor injection) | `git diff app/api/v1/lessons.py` |
| No scheduling/workflow/migration/db files in diff | `git diff --name-only` |

---

## 6. Review Question 1 — Versioning

**Question:** Is v1 → v2 the correct event-contract version transition?

**Evidence:**
- Mechanism: `event_version` is an integer field on `DomainEvent` (default 1), serialized in `to_dict()`; the 3 integration events declare `event_version: int = 2` on the subclass; the 6 internal events inherit 1. [CERTIFIED EVIDENCE]
- TEACH-002 rule: "Payload fields are added (non-breaking) — minor version bump." Adding `tenant_id` is an added payload field → minor bump → v1 → v2. [REPOSITORY GOVERNANCE POLICY]
- Event version is an independent dimension from release SemVer (established by `verification/EDUNOVA_V1_EVENT_VERSIONING_GOVERNANCE_RESOLUTION.md`). [CERTIFIED EVIDENCE]
- No field removed/renamed; no business-meaning change; names unchanged. [CERTIFIED EVIDENCE]

**Verdict: PASS** — v1 → v2 is the correct transition under TEACH-002's authoritative rule; the mechanism (subclass override, not class-name/registry encoding) matches the existing architecture. [ARCHITECTURE FINDING]

---

## 7. Review Question 2 — Tenant Source

**Question:** Is `tenant_id` sourced from the correct existing mechanism?

**Evidence:**
- Source: `ICurrentUser.tenant_id` (JWT claim, ADR-027) → `get_current_tenant` (403 when no active tenant) → injected into `CompleteLessonHandler` at the API adapter. [CERTIFIED EVIDENCE]
- Enrichment: application-layer `_enrich_tenant` between `pull_events()` and `publish_many()`, after `UnitOfWork.commit()`. [CERTIFIED EVIDENCE]
- Aggregate mutation avoided: `Lesson` has zero tenant/JWT/HTTP references; diff vs HEAD = 0 lines. [CERTIFIED EVIDENCE]
- No new tenancy abstraction introduced — uses the existing authenticated-tenant mechanism. [ARCHITECTURE FINDING]

**Verdict: PASS** — tenant comes from the authenticated context (never request payload, never fabricated, never aggregate state); enrichment occurs at the correct application boundary; the aggregate remains tenant-free. [ARCHITECTURE FINDING]

---

## 8. Review Question 3 — Peer-Domain Precedent

**Question:** Does the v2 payload match certified peer conventions?

**Evidence:**
- Attendance: `AttendanceRecorded`, `LearningSessionCreated` — `tenant_id: str` on subclass. [CERTIFIED EVIDENCE]
- Assessment: all 6 events (`AssessmentScheduled/Started/Completed/Published`, `StudentPassed/Failed`) — `tenant_id: str` on subclass. [CERTIFIED EVIDENCE]
- Enrollment: `EnrollmentCreated.tenant_id: str = ""` — **defaulted-field precedent** ("defaults keep legacy instantiations/consumers compatible"). [CERTIFIED EVIDENCE]
- Convention: tenant is a **subclass field**, never on the shared base; peers carry tenant at v1; serialization via the shared base `to_dict()` (metadata only). [CERTIFIED EVIDENCE]
- Teaching v2 uses subclass field + defaulted `""` + application-layer enrichment — consistent with the subclass-field convention and the Enrollment defaulted pattern; the enrichment mechanism differs from peers (aggregate-carried) but is the authorization-prescribed adaptation for the tenant-free aggregate. [ARCHITECTURE FINDING]

**Verdict: PASS** — payload convention is consistent with certified peers; the defaulted-field pattern has direct certified precedent (Enrollment). [ARCHITECTURE FINDING]

---

## 9. Review Question 4 — Event Contract Integrity

**Question:** Is the v2 contract internally coherent?

**Evidence (source-verified):**

| Event | Version | tenant_id | Payload | Producer | Aggregate | Catalog entry |
|---|---|---|---|---|---|---|
| `UnitCompleted` | 2 | `""` default + enrichment | lesson_id, program_code, level_code, unit_number, completed_at | `Lesson._check_milestones` | Lesson (tenant-free) | TEACH-002 v2 |
| `LevelMidpoint` | 2 | `""` default + enrichment | lesson_id, program_code, level_code, completed_at | `Lesson._check_milestones` | Lesson | TEACH-002 v2 |
| `LevelCompleted` | 2 | `""` default + enrichment | lesson_id, program_code, level_code, completed_at | `Lesson._check_milestones` | Lesson | TEACH-002 v2 |

- Names unchanged; no unrelated fields; all v1 fields preserved; business meaning unchanged. [CERTIFIED EVIDENCE]
- Serialization: base `to_dict()` emits base metadata incl. `event_version`; subclass payload (incl. `tenant_id`) is not in `to_dict()` — pre-existing behavior, unchanged. [CERTIFIED EVIDENCE]
- Catalog: TEACH-002 re-frozen at v2 with the 3 integration events at version 2 + `tenant_id` rows. [CERTIFIED EVIDENCE]

**Verdict: PASS** — the v2 contract is internally coherent: version, payload, tenant field, producer, catalog entry all consistent. [ARCHITECTURE FINDING]

---

## 10. Review Question 5 — Consumer Compatibility

**Question:** Are consumers protected?

**Evidence:**
- **Zero consumers confirmed**: 0 `.subscribe()` calls in production `app/`; 0 imports of Teaching events outside the Teaching BC; per-request `InMemoryEventPublisher`; no outbox. [CERTIFIED EVIDENCE]
- No consumer expects v1; no consumer expects v2 (none exist). [CERTIFIED EVIDENCE]
- TEACH-002 documents Assessment BC as the intended consumer of the 3 integration events — documentation intent only, no code consumer. [CERTIFIED EVIDENCE]
- Dual publishing: not implemented, not required (no consumers). Consumer migration: not required (none exist). [ARCHITECTURE FINDING]

**Verdict: PASS** — zero consumers verified explicitly; the additive field cannot break a non-existent consumer; future consumers read the v2 catalog. [ARCHITECTURE FINDING]

---

## 11. Review Question 6 — Replay / Historical Events

**Evidence:**
- No event persistence exists (no outbox, no event table — grep = 0). [CERTIFIED EVIDENCE]
- No historical v1 events are stored anywhere. [CERTIFIED EVIDENCE]
- Old v1 event classes remain importable/readable (class definitions unchanged except additive fields on the 3 integration classes). [CERTIFIED EVIDENCE]
- Replay transformation: not applicable today (no storage). v1/v2 coexistence historically: no stored history to coexist. [ARCHITECTURE FINDING]
- `tenant_id` recovery for old events: **OPEN QUESTION** — if a durable transport is ever introduced, pre-v2 historical events would lack tenant context; recovery policy is undefined. [OPEN QUESTION]

**Verdict: CONDITIONAL** — the current architecture has no replay surface, so the change is safe today; a future transport must define v1/v2 replay and tenant-recovery semantics (condition C-1). [ARCHITECTURE FINDING]

---

## 12. Review Question 7 — Tenant Isolation / Security

**Evidence:**
- Tenant source: authenticated claim only; `get_current_tenant` raises 403 when absent. [CERTIFIED EVIDENCE]
- Enrichment: always applied in the production path (no skip branch in `_enrich_tenant`); the exact authenticated value is propagated (test-verified). [CERTIFIED EVIDENCE]
- Cross-tenant protection: persistence remains tenant-scoped (`_scoped()` in `SqlAlchemyLessonRepository` — unchanged); events are in-memory post-commit with zero subscribers. [CERTIFIED EVIDENCE]
- Leakage: no verified path — the enrichment value cannot be incorrect in production (single source: `ICurrentUser.tenant_id`). [ARCHITECTURE FINDING]
- Residual: non-production direct constructors could create an empty-tenant event (independent review F-2, MINOR; Enrollment shares this pattern). [CERTIFIED EVIDENCE]

**Verdict: PASS** — tenant isolation preserved; no cross-tenant leakage path; the 403-guarded authenticated source prevents incorrect tenant context in the production path. [ARCHITECTURE FINDING]

---

## 13. Review Question 8 — Lifecycle / Transaction Boundary

**Question:** Does commit → enrich → publish occur at the correct lifecycle point?

**Evidence:**
- Verified order in `CompleteLessonHandler.handle()`: `lesson.complete(...)` → `repo.update(lesson)` → `uow.commit()` → `_enrich_tenant(lesson.pull_events(), tenant_id)` → `publish_many(...)`. [CERTIFIED EVIDENCE]
- Repository is commit-free (0 commit/rollback calls) — commit happens only in the UoW, matching the certified pattern. [CERTIFIED EVIDENCE]
- Enrichment occurs post-commit, pre-publish — the event payload cannot be observed without tenant context by any subscriber (there are none today). [ARCHITECTURE FINDING]
- Failure behavior: if commit fails, no events are pulled/published (exception propagates before publish). [CERTIFIED EVIDENCE — control flow]
- Ordering: emission triggers unchanged (`_check_milestones` logic untouched); enrichment preserves `event_id`/`occurred_at` via `dataclasses.replace`. [CERTIFIED EVIDENCE]

**Verdict: PASS** — commit → enrich → publish is the correct sequence within the existing event architecture; no redesign introduced. [ARCHITECTURE FINDING]

---

## 14. Review Question 9 — Teaching V1 Preservation

**Evidence:**
- `Lesson` aggregate: `git diff` vs HEAD = 0 lines; zero tenant/JWT/HTTP references. [CERTIFIED EVIDENCE]
- Lifecycle, completion semantics, milestone derivation (`_check_milestones`), `LevelCompleted` meaning: unchanged. [CERTIFIED EVIDENCE]
- Attendance ownership: untouched (no diff in attendance; ADR-032 anchor intact). [CERTIFIED EVIDENCE]
- Permission gating: unchanged (API diff = 1 line, handler constructor only; no authz change). [CERTIFIED EVIDENCE]
- Database behavior: no schema/migration/seed changes. [CERTIFIED EVIDENCE]
- API behavior: `LessonDTO` and endpoints unchanged; the only API-file change is the tenant injection into the handler constructor. [CERTIFIED EVIDENCE]
- P/D-1…P/D-5: not reinterpreted in this review — the review evaluates event-contract architecture only. [ARCHITECTURE FINDING]

**Verdict: PASS** — Teaching V1 semantics fully preserved; v2 is payload-additive at the event level only. [ARCHITECTURE FINDING]

---

## 15. Review Question 10 — Scope / Architectural Fitness

**Evidence:**
- Diff confined to: 3 event classes (additive), handlers.py (enrichment + constructor), lessons.py (1 line), test file (6 new tests + 2 construction updates). [CERTIFIED EVIDENCE]
- No Scheduling, Workflow, Universal Person, GroupPriceSet, Teaching-Advisor, Finance, event-bus, tenancy-abstraction, API-redesign, or schema changes in the diff. [CERTIFIED EVIDENCE]
- BCMP-013 untouched; BCMP-016 not created; release version untouched. [CERTIFIED EVIDENCE]

**Verdict: PASS** — "Add `tenant_id` to the ratified Teaching integration-event contract and evolve v1 → v2" is sufficiently narrow and architecturally appropriate; no implicit scope expansion. [ARCHITECTURE FINDING]

---

## 16. Risk Matrix

| ID | Risk | Classification | Evidence |
|---|---|---|---|
| R-01 | Governance sequence gap (implementation preceded RFC/AR/ADR/ARB) | **CONFIRMED** | RFC-001 §5; no ARB/ADR artifact [CERTIFIED EVIDENCE] — process risk, not technical; remediated by completing the chain, not rewriting history |
| R-02 | Tenant propagation correctness | **POTENTIAL** | Production path always enriches from 403-guarded authenticated source; residual: direct non-production constructors can emit `""` (F-2, MINOR) |
| R-03 | Event version compatibility | **NOT APPLICABLE** (today) / POTENTIAL (future) | Zero consumers; additive field; future consumers read catalog v2 |
| R-04 | Historical v1 replay | **OPEN QUESTION** | No event storage exists; future transport replay semantics undefined (Q6 condition C-1) |
| R-05 | Future consumer compatibility | **POTENTIAL** | Assessment is documented intent only; future consumers must be catalog-aware (v2) |
| R-06 | Post-commit publication behavior | **NOT APPLICABLE** | Zero subscribers; commit → enrich → publish ordering verified correct |
| R-07 | Cross-tenant leakage | **NOT APPLICABLE** (no verified path) | Authenticated source only; tenant-scoped persistence unchanged; 403 guard |
| R-08 | Contract drift (catalog vs implementation) | **POTENTIAL** | TEACH-002 re-frozen at v2 matches source (3 v2 rows verified); drift would require a future catalog/code divergence — none today |

No risk is elevated to a blocker without evidence. [ARCHITECTURE FINDING]

---

## 17. Cross-Consistency Review

| Check | Result |
|---|---|
| RFC-001 claims vs repository | All 10 starting facts independently re-verified; **no contradiction found** [CERTIFIED EVIDENCE] |
| TEACH-002 vs source | 3 v2 catalog rows match 3 v2 event classes; 6 v1 internal events match source [CERTIFIED EVIDENCE] |
| Peer precedent vs v2 design | Consistent (subclass field; Enrollment defaulted precedent) [CERTIFIED EVIDENCE] |
| Governance policy vs artifacts | No RFC/ADR/ARB existed pre-RFC-001 — consistent with the disclosed gap; no policy contradiction [CERTIFIED EVIDENCE] |

No contradiction requiring STOP. [ARCHITECTURE FINDING]

---

## 18. Conditions

If the review is approved with conditions, the conditions are concrete and testable:

- **C-1 (replay/transport)**: Any future durable event transport (outbox) must define v1/v2 replay semantics and a policy for tenant recovery of pre-v2 historical events, before that transport is adopted. Not required for the current in-memory architecture. [RECOMMENDATION]
- **C-2 (consumer onboarding)**: Any future consumer (e.g., Assessment wiring) must consume the v2 catalog contract and treat `tenant_id` as mandatory context; consumer design must be a separate governance act. [RECOMMENDATION]

These conditions do not block the current architecture; they bound future extension. [ARCHITECTURE FINDING]

---

## 19. Proposed ADR Scope

The ADR (NOT created by this review) should cover **ONLY**:

> "Ratify Teaching Event Contract v2 as a Core Domain integration-event contract change, including `tenant_id` propagation, event versioning (v1 → v2), compatibility, and explicit non-scope."

Per the governance chain, ADR creation is the next separate act after this review. ADR_INDEX and PROJECT_STATUS must NOT be modified by this review. [RECOMMENDATION]

---

## 20. Governance Gate Status

| Gate | State |
|---|---|
| RFC | COMPLETE (RFC-001) |
| **Architecture Review** | **THIS ACT** |
| ADR | NOT CREATED (next act, per §19 scope) |
| ARB approval | NOT PERFORMED |
| Release Certification | NOT SATISFIED |
| Release (signed Major tag) | NOT PERFORMED |

Future release chain remains: **ADR → ARB approval → Release Certification → Signed Major Release**. [REPOSITORY GOVERNANCE POLICY]

---

## 21. Final Verdict

All 10 architecture questions verified PASS or PASS-CONDITIONAL against repository evidence. The v2 event contract is architecturally sound: correct version transition, correct tenant source, peer-consistent payload convention, internally coherent contract, zero-consumer compatibility, preserved tenant isolation, correct commit→enrich→publish lifecycle, full Teaching V1 preservation, narrow scope. The governance gap (implementation preceded the chain) is preserved as disclosed and is a process finding, not a technical failure.

---

# FINAL OUTPUT

**EDUNOVA V1 — ARCHITECTURE REVIEW — RFC-001: TEACHING EVENT CONTRACT V2**

Baseline:
- HEAD: `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (`fbc6dde`) — verified
- Branch: `chore/tech-003-repository-hygiene` — verified
- Working tree: 9 pre-existing tracked modifications (Teaching v2 implementation + state docs); untouched by this review
- Code changes: **0** · Test changes: **0** · Schema changes: **0** · API changes: **0** · Migration changes: **0** · ADR changes: **0** · Register changes: **0**

RFC:
**READY FOR ARCHITECTURE REVIEW** (verified; reviewed as the formal proposal)

Review results:
- Q1 Versioning: **PASS** (v1 → v2 correct per TEACH-002 added-field rule; subclass `event_version` override; independent from release SemVer)
- Q2 Tenant Source: **PASS** (authenticated `ICurrentUser.tenant_id` → `get_current_tenant` → application-layer enrichment; aggregate untouched; no new tenancy abstraction)
- Q3 Peer Precedent: **PASS** (subclass-field convention matches Attendance/Assessment; Enrollment defaulted-field precedent)
- Q4 Contract Integrity: **PASS** (3 events v2 + tenant_id, names/payloads coherent, catalog v2 matches source)
- Q5 Consumers: **PASS** (zero consumers verified explicitly; no dual publishing/migration required)
- Q6 Replay: **CONDITIONAL** (no storage today; future transport must define replay/tenant-recovery — condition C-1)
- Q7 Tenant Isolation: **PASS** (403-guarded authenticated source; no leakage path; scoped persistence unchanged)
- Q8 Lifecycle: **PASS** (commit → enrich → publish verified correct; repo commit-free)
- Q9 Teaching V1 Preservation: **PASS** (aggregate byte-identical; lifecycle/completion/LevelCompleted meaning unchanged; API/db/permissions untouched)
- Q10 Scope: **PASS** (narrow; no Scheduling/Workflow/Finance/event-bus/API/schema changes)

Risk summary:
- Confirmed: 1 (R-01 governance sequence gap — process, not technical)
- Potential: 4 (R-02, R-03-future, R-05, R-08)
- Open: 1 (R-04 historical v1 replay)
- Blocking: **0**

Architecture decision:
**ARCHITECTURALLY APPROVED WITH CONDITIONS**

Conditions:
- C-1: future durable transport must define v1/v2 replay semantics and pre-v2 tenant recovery before adoption
- C-2: future consumers must adopt the v2 catalog contract; consumer wiring is a separate governance act

Next governance act:
**ADR CREATION — NOT YET PERFORMED** (scope per §19; separate act after this review)

Implementation:
**ALREADY EXISTS — NOT AUTHORIZED BY THIS REVIEW**

Release:
**NOT AUTHORIZED**

BCMP-013:
**NOT AUTHORIZED**

BCMP-016:
**NOT CREATED**

FINAL VERDICT:
**⚠ ARCHITECTURE REVIEW PASSED WITH CONDITIONS** — READY FOR ADR
