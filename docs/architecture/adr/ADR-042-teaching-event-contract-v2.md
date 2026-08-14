# ADR-042 — Teaching Event Contract v2 (tenant_id on Integration Events)

| | |
|---|---|
| **Status** | **APPROVED → ARB-RATIFIED — 2026-08-12** (drafted and recorded after the RFC-001 + Architecture Review gates; ARB ratification 2026-08-12 — `verification/ADR_042_BOARD_RATIFICATION.md` — Decision: RATIFIED with existing conditions C-1/C-2; R-01 historical governance-sequence non-conformance preserved; no retroactive authorization; **not** a release authorization) |
| **Date** | 2026-08-12 |
| **Governing** | BCMP Constitution v1.0 (FROZEN) — §12 chain (Decision Matrix → ADR → ARB); `docs/git/VERSIONING_POLICY.md` (integration event contract changes → MAJOR; process RFC → Architecture Review → ADR → Implementation → Testing → Certification → Release); ADR-021 (Core Domain Freeze — integration event contract changes are Forbidden Changes requiring formal RFC + architectural review); ADR-027 (tenancy = school 1:1, `school_id = tenant_id`); TEACH-002 (Teaching Event Catalog — event-level versioning, frozen 2026-07-28, re-frozen v2 2026-08-12); SK-005 (DomainEvent `event_version` = per-event schema dimension) |
| **Sequence** | ADR-041 → ADR-042 (17 → **18 APPROVED**) |
| **Precedes** | ARB ratification (separate governance act); future MAJOR release classification (separate release-governance act) |
| **Type** | Core Domain integration-event contract change (event-level, additive payload) |

**Mode: GOVERNANCE ONLY.** This document contains no code, no schema
changes, no migrations, no tests, no API changes, no seed changes, no
CI/deployment changes, no commits. It records the architectural decision
reached through RFC-001 and the Architecture Review for the
already-implemented Teaching Event Contract v2 change. Unsupported points
are explicitly marked **UNKNOWN / BOARD DECISION REQUIRED**. Nothing is
fabricated.

---

## 1. Context

Teaching's three integration events — `UnitCompleted`, `LevelMidpoint`, `LevelCompleted` — are the cross-boundary signals from the Teaching BC to Assessment (per TEACH-002, the certified Teaching Event Catalog). At the original freeze (2026-07-28) they were v1 payloads without tenant context.

Certified peer domains carry `tenant_id` on every event: Attendance (`AttendanceRecorded`, `LearningSessionCreated`) and Assessment (all six events) declare `tenant_id: str` on the event subclass. The shared `DomainEvent` base (`app/domains/shared/domain_event.py`, ADR-025 frozen) carries no tenant field; tenant is a per-event subclass field by established convention. Enrollment's `EnrollmentCreated` provides the certified defaulted-field precedent (`tenant_id: str = ""`).

The Lesson aggregate is certified tenant-free by design (ADR-028 §9 tenant scoping lives at the repository/API layer, not in the aggregate). This created a gap: Teaching integration events carried no tenant context, diverging from the peer convention.

## 2. Problem

The three Teaching integration events lacked `tenant_id` in their payloads while every certified peer event carries it. Any future cross-BC consumer (Assessment is the documented consumer in TEACH-002) would receive events without tenant context, making multi-tenant dispatch ambiguous. Closing this gap requires evolving the integration-event contract — a change class that VERSIONING_POLICY.md and ADR-021 classify as **Major** with the formal RFC → Architecture Review → ADR → … chain.

**Governance-sequence fact (recorded, not repaired):** the implementation of Teaching Event Contract v2 pre-existed the formal governance chain. This ADR records the architectural decision and the Architecture Review outcome **after** implementation. **No retroactive authorization is claimed** — the implementation is not authorized by this ADR; the Architecture Review identified this as **R-01 governance-sequence gap / process non-conformance** (not a technical failure). Future changes of this class must follow RFC → Architecture Review → ADR → Implementation.

## 3. Decision

**Ratify Teaching Event Contract v2:** the three Teaching integration events evolve `event_version` **1 → 2** by adding **`tenant_id`**:

| Event | Version | Added field | Preserved fields |
|---|---|---|---|
| `UnitCompleted` | 2 | `tenant_id` | lesson_id, program_code, level_code, unit_number, completed_at |
| `LevelMidpoint` | 2 | `tenant_id` | lesson_id, program_code, level_code, completed_at |
| `LevelCompleted` | 2 | `tenant_id` | lesson_id, program_code, level_code, completed_at |

Teaching V1 business semantics, the Lesson aggregate, lifecycle rules, milestone derivation, API contract, and database schema are **unchanged**. The six internal Teaching events remain **v1 and tenant-free**.

## 4. Scope

- Add `tenant_id` to the three ratified Teaching integration events.
- Evolve their event contract v1 → v2 (non-breaking minor event bump per TEACH-002).
- Preserve: Teaching V1 business semantics; aggregate/domain model; lifecycle semantics; API semantics; database schema; Scheduling status (HOLD); Workflow status (HOLD).

## 5. Tenant Propagation Architecture

Verified implementation path:

```
Authenticated request
        ↓
ICurrentUser.tenant_id              (JWT claim; ADR-027 tenancy = school 1:1)
        ↓
get_current_tenant                  (app/api/v1/identity/dependencies.py:345 — 403 when no active tenant)
        ↓
complete_lesson API adapter         (tenant_id: str = Depends(get_current_tenant))
        ↓
CompleteLessonHandler(repo, uow, publisher, tenant_id=tenant_id)   (application-layer constructor injection)
        ↓
_enrich_tenant(lesson.pull_events(), self._tenant_id)              (app/application/teaching/handlers.py)
        ↓
publish_many(enriched_events)       (post-commit, pre-publish)
```

- **Source:** authenticated tenant context only — never from request payload, never fabricated, never from aggregate state. [CERTIFIED EVIDENCE]
- **Mechanism:** application-layer enrichment via `dataclasses.replace` on exactly the three integration event types; internal events pass through untouched.
- **Aggregate isolation:** the Lesson aggregate remains tenant-free; zero HTTP/JWT dependencies in domain code (verified: no tenant/JWT/HTTP references in `app/domains/teaching/entities/lesson.py`; diff vs HEAD = 0 lines).
- **No new tenancy abstraction** is introduced.

## 6. Event Versioning

- TEACH-002 governs event-level contract versioning: "Payload fields are added (non-breaking) — minor version bump."
- Adding `tenant_id` = added payload field → non-breaking → **minor event-version bump** → **event_version 1 → 2** for the three integration events. [REPOSITORY GOVERNANCE POLICY]
- Mechanism: `event_version: int = 2` declared on the event subclass, overriding the `DomainEvent` base default of 1; names unchanged; version not encoded in class names or registries.
- **Independence:** event version is an independent dimension from EduNova product release SemVer (established by `verification/EDUNOVA_V1_EVENT_VERSIONING_GOVERNANCE_RESOLUTION.md`). A future product release containing this change is classified **MAJOR** under VERSIONING_POLICY.md ("Integration event contract changes"). No release is created or modified by this ADR.

## 7. Alternatives Considered

| Alternative | Verdict | Rationale (evidence) |
|---|---|---|
| Keep events at v1 without tenant | Rejected | Diverges from certified peer convention (Attendance/Assessment carry tenant on every event); future consumers lack tenant context |
| Add `tenant_id` to the shared `DomainEvent` base | Rejected | Shared kernel is ADR-025 frozen; peer convention places tenant on the subclass, never the base |
| Aggregate-carried tenant (peer pattern: `LearningSession.tenant_id`) | Rejected for this change | Lesson aggregate is certified tenant-free; the authorized architecture preserves the aggregate untouched via application-layer enrichment |
| Required (non-defaulted) `tenant_id` field | Rejected | The tenant-free aggregate constructs events without tenant; a required field would break aggregate construction. Defaulted `""` + mandatory enrichment matches the certified Enrollment precedent |
| Full event-bus/outbox redesign | Rejected (out of scope) | No durable transport exists; not required for the in-memory post-commit architecture; explicitly non-scope |

## 8. Consequences

**Positive:**
- Teaching integration events align with the certified peer convention (tenant context on integration signals).
- Future cross-BC consumers receive tenant-scoped events.
- Event-level change is additive and non-breaking (TEACH-002 classification).

**Negative / bounded:**
- The `tenant_id` default `""` is a pre-enrichment construction state; a non-production direct constructor could emit an empty tenant (independent review F-2, MINOR; Enrollment shares the pattern).
- Governance sequence: implementation preceded the formal chain (R-01) — recorded, not repaired.

## 9. Conditions

**C-1 — Future durable transport:** If/when durable event transport is introduced, the transport architecture must define: v1 replay semantics; v2 replay semantics; pre-v2 tenant recovery. This is a **future architecture requirement** — no durable transport, outbox, event persistence, or replay implementation is created now.

**C-2 — Future consumers:** Future consumers must adopt the v2 event catalog (TEACH-002 v2). Consumer wiring/migration is a **separate governance act**. Current verified consumer count: **0** (no `.subscribe()` calls, no external imports of Teaching events, no outbox). No consumers are created now.

## 10. Security / Tenant Isolation Implications

- Tenant source is the authenticated claim only (`ICurrentUser.tenant_id`), 403-guarded by `get_current_tenant` when absent.
- Enrichment always applies in the production path (no skip branch); the exact authenticated value is propagated (test-verified).
- Persistence tenant scoping (`SqlAlchemyLessonRepository._scoped()`) is unchanged.
- No cross-tenant leakage path verified; events are in-memory post-commit with zero subscribers.

## 11. Compatibility Implications

- Additive, non-breaking at the event level (TEACH-002 rule).
- Zero consumers today — no v1 consumer to break, no v2 consumer to coordinate.
- No dual publishing, no migration, no API/schema change.
- Catalog idempotency keys unchanged.

## 12. Consumer Implications

- Consumers: **0 verified**. TEACH-002 documents Assessment as intended consumer — documentation intent only, no code consumer.
- Future consumers adopt the v2 catalog (condition C-2).

## 13. Replay Implications

- No event storage exists; replay is not applicable in the current architecture.
- Any future transport must define replay semantics (condition C-1); pre-v2 tenant recovery policy is undefined (open question carried from the Architecture Review, R-04).

## 14. Release-Governance Boundary

- This ADR is **not** a release authorization.
- After this ADR: **ARB/Board governance remains required** per Constitution §12 (Decision Matrix → ADR → ARB).
- Release Certification is **NOT SATISFIED** (CORE-001, 2026-07-29, certifies Teaching V1 only, predates v2).
- Release is **NOT AUTHORIZED**. A future Major release containing this change requires: ADR → ARB approval → Release Certification → Signed Major Release (per VERSIONING_POLICY.md).

## 15. Governance Sequence Note

The correct historical sequence is:

```
Authorization (governance context)
→ Implementation
→ Independent Review (PASS — READY FOR TEACH-002 RE-FREEZE)
→ TEACH-002 v2 Re-freeze
→ RFC-001
→ Architecture Review (APPROVED WITH CONDITIONS)
→ ADR-042 (this ADR)
```

The implementation pre-existed the ADR. **This ADR does not authorize the implementation**; it records the architectural decision and review outcome. The Architecture Review identified **R-01** (governance-sequence gap) as a CONFIRMED process risk — not a technical failure. Future changes of this class must follow RFC → Architecture Review → ADR → Implementation.

## 16. References

- `verification/RFC-001_TEACHING_EVENT_CONTRACT_V2.md` — formal RFC (READY FOR ARCHITECTURE REVIEW → reviewed)
- `verification/ARCHITECTURE_REVIEW_RFC001_TEACHING_EVENT_V2.md` — Architecture Review (**ARCHITECTURALLY APPROVED WITH CONDITIONS**; Q1–Q10 PASS/CONDITIONAL; 0 blockers)
- `verification/EDUNOVA_V1_TEACHING_EVENT_CONTRACT_V2_IMPLEMENTATION_REPORT.md` — implementation report (pre-chain)
- `verification/EDUNOVA_V1_EVENT_VERSIONING_GOVERNANCE_RESOLUTION.md` — event versioning independent from release SemVer
- `edunova-blueprint/governance/TEACHING_EVENT_CATALOG.md` — TEACH-002, re-frozen v2 2026-08-12
- `docs/git/VERSIONING_POLICY.md` — MAJOR classification + process chain
- `ADR-021-Core-Domain-Freeze-Policy.md` — Forbidden Changes (integration event contract changes)
- `docs/governance/BCMP_CONSTITUTION.md` — §12 (Decision Matrix → ADR → ARB)
- `docs/architecture/adr/ADR-027-identity-tenant-strategy.md` — tenancy = school 1:1
- `SK-005-CONCURRENCYTOKEN-ARCHITECTURE-BLUEPRINT.md` — event_version = per-event schema dimension
- `app/domains/teaching/events/{unit_completed,level_midpoint,level_completed}.py` — v2 implementation (source)
- `app/application/teaching/handlers.py` — `_enrich_tenant` application-layer enrichment (source)
- `app/domains/enrollment/events/enrollment_created.py:19` — defaulted `tenant_id` precedent (source)

---

## 17. Ratification

**Status: APPROVED → ARB-RATIFIED — 2026-08-12.** The Architecture Board ratified ADR-042 with existing conditions C-1 and C-2 (Board decision `verification/ADR_042_BOARD_RATIFICATION.md`; ratification review `verification/ADR_042_RATIFICATION_REVIEW.md`). Conditions C-1/C-2 remain OPEN future conditions. R-01 (governance-sequence non-conformance) remains a recorded historical fact — this ratification does not retroactively authorize the implementation. Release NOT AUTHORIZED; Release Certification NOT SATISFIED. P/D-1…P/D-5 remain **USER-PROVIDED GOVERNANCE CONTEXT** — no repository Board/ARB artifact represents them beyond this ADR's own ratification; they are not treated as repository-certified governance evidence by this ADR.
