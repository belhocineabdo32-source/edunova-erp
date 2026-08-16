# EduNova Core Domain — Release Notes v2.0.0

**Release Date:** 2026-08-14
**Status:** RELEASED — MAJOR (v2.0.0)

---

## Summary

**EduNova ERP v2.0.0 — MAJOR release** containing the certified **Teaching Event Contract v2** change (integration-event contract change, classified MAJOR per `docs/git/VERSIONING_POLICY.md`).

The v2.0.0 release was authorized by the ARB / Architecture Board (`verification/RELEASE_2_0_0_BOARD_AUTHORIZATION.md`), following the complete governance chain: RFC-001 → Architecture Review (APPROVED WITH CONDITIONS) → ADR-042 (ARB-RATIFIED) → TEACH-002 v2 re-freeze → Independent Certification (**CERTIFIED WITH FINDINGS**). Release governance, GPG signing decisions (D-1…D-5), and the public-key attestation are recorded in `verification/RELEASE_2_0_0_SIGNING_PIPELINE_DECISION.md` and `docs/security/EduNova-Release-Public-Key.asc`.

The v2.0.0 tag is **cryptographically signed** (GPG/OpenPGP) per policy, using the dedicated EduNova release identity.

## Changes

### Teaching Event Contract v2 (integration-event contract change)

- `tenant_id` added to the three Teaching **integration** events:
  - `UnitCompleted`
  - `LevelMidpoint`
  - `LevelCompleted`
- `event_version` evolved **1 → 2** on those three events (TEACH-002 rule: added payload field = non-breaking minor event-version bump).
- **Six internal Teaching events remain v1 and tenant-free** (`LessonScheduled`, `LessonStarted`, `LessonCompleted`, `LessonCancelled`, `LessonPostponed`, `TeacherReplaced`).
- The **Lesson aggregate remains tenant-free** — tenant context is supplied by **application-layer enrichment** (`_enrich_tenant`) from the authenticated tenant context (`ICurrentUser.tenant_id` via `get_current_tenant`), post-commit / pre-publish.
- No database migration, no schema change, no API redesign, no shared-kernel change.
- Event versioning is independent from product release SemVer.

### Release governance

- Full governance chain completed and recorded (RFC-001, Architecture Review, ADR-042, ARB ratification, certification, Board v2.0.0 authorization, D-1…D-5 signing/pipeline decisions, GPG runbook, public-key attestation).
- Release pipeline (`release.yml`) executes the full repository-standard test suite before publication (D-5).

## Certification Status

| Attribute | Value |
|---|---|
| Core Domain Version (prior) | **v1.0.1** (CERTIFIED — frozen baseline per ADR-021) |
| Release Version | **v2.0.0** (MAJOR) |
| Certification | **CERTIFIED WITH FINDINGS** (`verification/INDEPENDENT_RELEASE_CERTIFICATION_RFC001_TEACHING_EVENT_V2.md`) |
| Known Blocking Issues | **0** |
| Findings | F-01, F-02, F-03 INFORMATIONAL — **OPEN** · F-04 NON-BLOCKING — **OPEN** |
| Total Tests | **2,534 passed / 0 failed** (full repository-standard suite) |

### Open findings (not closed by this release)

- **F-01** (informational): R-01 historical governance-sequence non-conformance — acknowledged, **not closed**, no retroactive authorization.
- **F-02** (informational): C-1/C-2 future architectural conditions — **remain OPEN** future conditions, not current release items.
- **F-03** (informational): `tenant_id=""` default is a pre-enrichment construction state (certified Enrollment precedent; production path always enriches).
- **F-04** (non-blocking): no API-level event-observation test (events are in-memory post-commit; platform norm).

### Historical note

- **R-01**: the Teaching Event Contract v2 implementation preceded the formal RFC → Architecture Review → ADR governance sequence. Recorded as process non-conformance in ADR-042 §2/§15 and RFC-001 §5. Acknowledged, not closed; this release does not retroactively authorize the implementation.

## Files Changed/Added

- `backend/app/domains/teaching/events/unit_completed.py` — v2 + `tenant_id`
- `backend/app/domains/teaching/events/level_midpoint.py` — v2 + `tenant_id`
- `backend/app/domains/teaching/events/level_completed.py` — v2 + `tenant_id`
- `backend/app/application/teaching/handlers.py` — `_enrich_tenant` application-layer enrichment
- `backend/app/api/v1/lessons.py` — tenant injection into `CompleteLessonHandler`
- `backend/tests/application/teaching/test_teaching_application.py` — v2 contract tests
- `edunova-blueprint/governance/TEACHING_EVENT_CATALOG.md` — TEACH-002 re-frozen v2 (blueprint repo)
- `.github/workflows/release.yml` — full repository-standard suite before publication (D-5)
- `docs/git/RELEASE_PROCESS.md` — GPG signing runbook (D-1…D-4)
- `docs/security/EduNova-Release-Public-Key.asc` — public-key attestation (D-4)
- Governance/verification artifacts (RFC-001, Architecture Review, ADR-042 + ratification, certification, Board authorization, D-1…D-5 decision, implementation report)

---

*Release governance: ARB / Architecture Board · Signed tag required by `docs/git/VERSIONING_POLICY.md` · See `verification/` for the full governance chain.*
