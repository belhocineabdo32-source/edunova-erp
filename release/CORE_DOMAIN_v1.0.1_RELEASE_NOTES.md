# EduNova Core Domain — Release Notes v1.0.1

**Release Date:** 2026-07-29
**Status:** CERTIFIED

---

## Summary

CORE-001A resolves all 8 certification notes identified during CORE-001. The Core Domain status is upgraded from **CERTIFIED WITH NOTES v1.0** to **CERTIFIED v1.0.1**.

No new features. No architectural changes. No implementation changes.

---

## Changes

### Documentation (5 items closed)

| Change | Description |
|---|---|
| Boundary Review Docs | Created governance/PROGRAM_BOUNDARY_REVIEW.md, GROUP_BOUNDARY_REVIEW.md, ENROLLMENT_BOUNDARY_REVIEW.md |
| Domain Event Catalog | Created governance/DOMAIN_EVENT_CATALOG.md — 87 events with complete payloads and consumers |
| Traceability Index | Created TRACEABILITY_INDEX.md — unified cross-BC traceability from capability to tests |
| ADR Index | Created ADR_INDEX.md — registers ADR-020 and ADR-021 resolution decisions |

### Deferred Features (2 items, v1.1 target)

| Item | Description | Target |
|---|---|---|
| N4 — Finance Consumed Event Handlers | LessonConsumed, LessonNotConsumed, SupplementaryRequired, BookPackageAssigned handlers | v1.1 |
| N8 — C8/C9 from ADR-020 | Price snapshot for billing, enrollment cancellation → refund coordination | v1.1 |

### Accepted Risks (1 item)

| Item | Rationale |
|---|---|
| BR-001–007 Numbering Collision | Per-BC prefixes used in code; governance secondary concern |

### Verified (1 item closed by inspection)

| Item | Finding |
|---|---|
| Shared DomainEvent Metadata | Shared DomainEvent already has event_id, occurred_at, aggregate_id, aggregate_type, event_version, correlation_id, causation_id. |

---

## Certification Status

| Attribute | Value |
|---|---|
| Core Domain Version | **v1.0.1** |
| Certification Status | **CERTIFIED** |
| Known Blocking Issues | **0** |
| Known Certification Notes | **0** |
| Total Tests (all BCs) | **1,094+** |
| Quality Gate Violations | **0** |

---

## Files Changed/Added

| File | Action |
|---|---|
| governance/PROGRAM_BOUNDARY_REVIEW.md | ADDED |
| governance/GROUP_BOUNDARY_REVIEW.md | ADDED |
| governance/ENROLLMENT_BOUNDARY_REVIEW.md | ADDED |
| governance/DOMAIN_EVENT_CATALOG.md | ADDED |
| TRACEABILITY_INDEX.md | ADDED |
| ADR_INDEX.md | ADDED |
| verification/CORE-001A_NOTE_CLOSURE_REPORT.md | ADDED |
| verification/CORE-001A_RELEASE_AUDIT.md | ADDED |
| release/CORE_DOMAIN_v1.0.1_RELEASE_NOTES.md | ADDED |
| PROJECT_STATUS.yaml | UPDATED |
| HANDOFF.md | UPDATED |
| CHANGELOG.md | UPDATED |
