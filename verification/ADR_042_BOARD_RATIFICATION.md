# ADR-042 — BOARD RATIFICATION DECISION: TEACHING EVENT CONTRACT V2

## Architecture Review Board — Formal Policy Decision — Governance Act (2026-08-12)

- **Baseline:** HEAD `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (unchanged); PROJECT_STATUS 10.73.0 (unchanged by this act)
- **Subject:** ADR-042 Teaching Event Contract v2 — APPROVED; IARB ratification review (`verification/ADR_042_RATIFICATION_REVIEW.md`) classified RT-1…RT-7 **CONFIRMED**, RT-8 (the ARB verdict) **BOARD DECISION REQUIRED**
- **Mode:** governance only — no code/tests/schema/migrations/API/seed/event/TEACH-002/Constitution/release changes, no commits; registers updated only per Constitution §12 (append, not edit)
- **Source of truth:** ADR-042 · ADR_042_RATIFICATION_REVIEW.md · RFC-001 · ARCHITECTURE_REVIEW_RFC001_TEACHING_EVENT_V2.md · TEACH-002 (v2) · VERSIONING_POLICY.md · ADR-021 · Constitution §12 · verified source implementation
- **Rule:** no policy invented from general architectural assumptions — every decision cites repository evidence; architecture evidence and business policy remain distinct.

---

## DECISION

**The Architecture Board ratifies ADR-042 — Teaching Event Contract v2 — WITH EXISTING CONDITIONS C-1 AND C-2.**

**Decision: RATIFIED**

**Subject:** ADR-042 — Teaching Event Contract v2

**Ratified scope:**
- `UnitCompleted` → v2 + `tenant_id`
- `LevelMidpoint` → v2 + `tenant_id`
- `LevelCompleted` → v2 + `tenant_id`
- application-layer enrichment (`_enrich_tenant`, post-commit / pre-publish)
- aggregate remains tenant-free

**Versioning:** `event_version` 1 → 2 per TEACH-002 (added payload field = non-breaking minor event-version bump). Event versioning is independent from product release SemVer.

**Tenant source:** `ICurrentUser.tenant_id` (authenticated JWT context, ADR-027) → `get_current_tenant` (403-guard) → application-layer constructor injection → `_enrich_tenant` → post-commit / pre-publish.

**Compatibility:** six internal Teaching events remain v1 and tenant-free; zero current consumers.

---

## EVIDENCE BASIS (re-verified, cited as E-IDs from the ratification review)

| E-ID | Evidence |
|---|---|
| E-04 | 3 integration events: `event_version: int = 2` + `tenant_id` on subclass; all v1 fields preserved |
| E-05 | 6 internal events: no `event_version = 2`, no `tenant_id` |
| E-06 | `_enrich_tenant`: per-type enrichment of exactly the 3 integration event types; commit → pull_events → enrich → publish |
| E-07 | `get_current_tenant` 403-guard; constructor injection at API adapter |
| E-08 | Lesson aggregate: zero tenant/JWT/HTTP references; diff vs HEAD = 0 lines |
| E-09 | TEACH-002 re-frozen v2 (2026-08-12): 3 integration events at version 2 + `tenant_id`; 6 internal at v1 |
| E-10 | VERSIONING_POLICY.md: integration event contract changes → MAJOR |
| E-15 | Zero consumers: 0 `.subscribe()` calls; 0 external imports; no outbox |

---

## CONDITIONS (preserved exactly as existing future conditions)

**C-1 — Future durable transport:** If/when durable event transport is introduced, the transport architecture must define: v1 replay semantics; v2 replay semantics; pre-v2 tenant recovery. This is a **future architecture requirement** — no durable transport, outbox, event persistence, or replay implementation is created now.

**C-2 — Future consumers:** Future consumers must adopt the v2 event catalog (TEACH-002 v2). Consumer wiring/migration is a **separate governance act**. Current verified consumer count: **0**. No consumers are created now.

Both conditions remain **OPEN** — not implemented, not closed by this ratification.

---

## HISTORICAL GOVERNANCE-SEQUENCE NON-CONFORMANCE (preserved)

**R-01:** the implementation of Teaching Event Contract v2 pre-existed the formal RFC → Architecture Review → ADR → ARB chain. This is recorded as **GOVERNANCE GAP / PROCESS NON-CONFORMANCE** (not a technical failure) in ADR-042 §2/§15 and RFC-001 §5.

**This ratification does NOT retroactively authorize the implementation.** The ARB ratification records the Board's acceptance of ADR-042's decision; it does not rewrite the historical sequence. Future changes of this class must follow RFC → Architecture Review → ADR → Implementation.

---

## RATIFICATION SUMMARY

```
Decision:             RATIFIED (with existing conditions C-1 and C-2)
Subject:              ADR-042 — Teaching Event Contract v2
RT-1..RT-7:           CONFIRMED (per ADR_042_RATIFICATION_REVIEW.md)
RT-8 (ARB verdict):   DECIDED — RATIFY
Cross-consistency:    CONSISTENT — no contradictions
ADR-042 status:       APPROVED → ARB-RATIFIED
Release:              NOT AUTHORIZED
Release Certification:NOT SATISFIED
BCMP-013 Scheduling:  NOT AUTHORIZED
Registers:            updated per Constitution §12 (ADR_INDEX + PROJECT_STATUS
                      version bump — appended, not edited)
HEAD:                 fbc6dde unchanged · commits 0 · code/tests/schema/
                      migrations/API/seed/events/TEACH-002 untouched
Sole artifact:        verification/ADR_042_BOARD_RATIFICATION.md
```

✓ ADR-042 ARB-RATIFIED
Release remains NOT AUTHORIZED. Release Certification remains NOT SATISFIED. Next governance act: RELEASE CERTIFICATION PLANNING (separate act — not performed here).
