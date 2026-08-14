# ADR-042 — RATIFICATION REVIEW

## Independent Architecture Certification Board (IARB) — Read-Only Governance Act

- **Baseline:** HEAD `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (unchanged); PROJECT_STATUS **10.73.0** (ADR-042 registered)
- **Subject:** ADR-042 Teaching Event Contract v2 — STATUS **APPROVED** (awaiting ARB ratification per Constitution §12; RFC-001 COMPLETE; Architecture Review ARCHITECTURALLY APPROVED WITH CONDITIONS)
- **Mode:** zero mutations — no code/schema/migrations/tests/API/seed/ADR/register/release changes, no commits. Sole deliverable: this document.
- **Standard (per ADR-041 precedent):** every item classified **CONFIRMED / BOARD DECISION REQUIRED / DEFERRED / NOT APPLICABLE**. Architecture evidence and business policy are kept distinct. **This review is prepared by the governance support agent; it is NOT the ARB decision.** No ratification is recorded by this artifact.

---

## 1. EVIDENCE INVENTORY (independently re-verified this session)

| # | Source | What was re-checked | Result |
|---|---|---|---|
| E-01 | `docs/architecture/adr/ADR-042-teaching-event-contract-v2.md` | All 17 sections; decision, scope, tenant architecture, versioning, alternatives, consequences, C-1/C-2, release boundary, governance sequence note | Read in full; consistent with RFC-001 + AR review |
| E-02 | `verification/RFC-001_TEACHING_EVENT_CONTRACT_V2.md` | 25 sections; governance-gap disclosure §5; P/D labeling §14; final gate READY FOR ARCHITECTURE REVIEW | Read in full; consistent |
| E-03 | `verification/ARCHITECTURE_REVIEW_RFC001_TEACHING_EVENT_V2.md` | Q1–Q10 verdicts; risk matrix; C-1/C-2 conditions; ARCHITECTURALLY APPROVED WITH CONDITIONS; 0 blockers | Re-verified |
| E-04 | `app/domains/teaching/events/{unit_completed,level_midpoint,level_completed}.py` | `event_version: int = 2` + `tenant_id: str = ""` on each; all v1 fields preserved | Re-verified (source) |
| E-05 | `app/domains/teaching/events/lesson_*.py` + `teacher_replaced.py` | 6 internal events: no `event_version = 2`, no `tenant_id` | Re-verified (source) |
| E-06 | `app/application/teaching/handlers.py` | `_enrich_tenant` — per-type enrichment of exactly 3 integration event types; commit → pull_events → enrich → publish | Re-verified (source) |
| E-07 | `app/api/v1/lessons.py` + `app/api/v1/identity/dependencies.py` | `tenant_id: str = Depends(get_current_tenant)`; 403 when no active tenant; constructor injection into `CompleteLessonHandler` | Re-verified (source) |
| E-08 | `app/domains/teaching/entities/lesson.py` | Zero tenant/JWT/HTTP references; diff vs HEAD = 0 lines | Re-verified |
| E-09 | `edunova-blueprint/governance/TEACHING_EVENT_CATALOG.md` (TEACH-002) | Re-frozen 2026-08-12; 3 integration events at version 2 + `tenant_id`; 6 internal at v1; versioning rule preserved | Re-verified |
| E-10 | `docs/git/VERSIONING_POLICY.md` | "Integration event contract changes" → MAJOR; process RFC → Architecture Review → ADR → Implementation → Testing → Certification → Release | Re-verified |
| E-11 | `ADR-021-Core-Domain-Freeze-Policy.md` | Integration event contract changes = Forbidden Change requiring formal RFC + architectural review | Re-verified |
| E-12 | `docs/governance/BCMP_CONSTITUTION.md` §12 | ARB approval = Architecture Board verdict, recorded in ADR_INDEX + PROJECT_STATUS version bump, appended not edited | Re-verified |
| E-13 | `ADR_INDEX.md` | ADR-042 row: APPROVED 2026-08-12, ARB pending; 18 APPROVED (020–042) | Re-verified |
| E-14 | Peer precedent | Attendance (2) + Assessment (6) events carry `tenant_id` on subclass; Enrollment `EnrollmentCreated.tenant_id: str = ""` defaulted precedent | Re-verified |
| E-15 | Consumers | 0 `.subscribe()` calls in `app/`; 0 imports of Teaching events outside the BC; no outbox | Re-verified (grep) |
| E-16 | No ARB/Board artifact for ADR-042 | `verification/` contains no `ADR_042_*RATIFICATION*` or Board-decision file; ADR-042 document status = APPROVED (awaiting ARB) | Re-verified |

**New evidence since ADR-042 (none required — the architecture was fully established by RFC-001 + AR review):** E-04/E-05/E-06/E-07/E-08 re-verified at source; no contradiction found.

---

## 2. INDEPENDENT FINDINGS

- **F-01 (architecture, verified):** the v2 contract is implemented exactly as ADR-042 records — 3 integration events at `event_version = 2` with `tenant_id` (defaulted `""` + application-layer enrichment), all v1 fields preserved, names unchanged, six internal events v1 tenant-free.
- **F-02 (architecture, verified):** tenant propagation uses only the existing authenticated mechanism (`ICurrentUser.tenant_id` → `get_current_tenant` 403-guard → constructor injection → `_enrich_tenant` post-commit/pre-publish). No new tenancy abstraction; aggregate tenant-free (zero tenant/JWT/HTTP in `lesson.py`).
- **F-03 (architecture, verified):** compatibility surface is empty — zero consumers, no outbox, no event persistence; additive non-breaking event bump per TEACH-002.
- **F-04 (architecture, verified):** conditions C-1 (future transport replay semantics) and C-2 (future consumer v2-catalog adoption) are FUTURE conditions — nothing to implement or close now.
- **F-05 (evidence boundary):** the ratification verdict itself (RATIFY / RATIFY WITH CONDITIONS / DEFER / REJECT) is a **BOARD/ARB decision** — no repository artifact records it for ADR-042. **This review cannot and does not supply it.**
- **F-06 (governance):** R-01 (implementation preceded the formal RFC → Architecture Review → ADR chain) is recorded in ADR-042 §2/§15 as process non-conformance; no retroactive authorization is claimed anywhere in the chain.

---

## 3. RATIFICATION ITEMS

| # | Item | Classification | Evidence |
|---|---|---|---|
| RT-1 | Decision: `tenant_id` on `UnitCompleted`/`LevelMidpoint`/`LevelCompleted`; event v1 → v2 | **CONFIRMED** (architecture) — implemented exactly as recorded | E-04, E-09 |
| RT-2 | Tenant source: authenticated `ICurrentUser.tenant_id` → `get_current_tenant` → application-layer enrichment | **CONFIRMED** | E-06, E-07 |
| RT-3 | Aggregate remains tenant-free; no HTTP/JWT in domain | **CONFIRMED** | E-08 |
| RT-4 | Six internal Teaching events remain v1 tenant-free | **CONFIRMED** | E-05 |
| RT-5 | Event versioning independent from release SemVer; future release MAJOR-classified | **CONFIRMED** | E-10, E-11 |
| RT-6 | Conditions C-1/C-2 — future requirements, not closed now | **CONFIRMED** (as recorded future conditions) | E-03 |
| RT-7 | R-01 governance-sequence gap — recorded, not repaired | **CONFIRMED** (historical fact) | E-01, E-02 |
| RT-8 | **The ARB ratification verdict itself** (RATIFY / RATIFY WITH CONDITIONS / DEFER / REJECT) | **BOARD DECISION REQUIRED** — no repository artifact records it; this review is not the Board | E-16 |

---

## 4. RELEASE BOUNDARY

ARB ratification of ADR-042 does NOT authorize: release creation, release tag, product SemVer change, release certification, or deployment. After ratification, the release chain remains: **ARB → Release Certification → Signed Major Release** (VERSIONING_POLICY.md). Release Certification is NOT SATISFIED (CORE-001, 2026-07-29, certifies Teaching V1 only, predates v2). Release = NOT AUTHORIZED.

---

## 5. GOVERNANCE SUMMARY

```
RFC-001:              COMPLETE
Architecture Review:  ARCHITECTURALLY APPROVED WITH CONDITIONS (C-1/C-2; 0 blockers)
ADR-042:              APPROVED (awaiting ARB)
ARB:                  NOT PERFORMED — BOARD DECISION REQUIRED
Release Certification:NOT SATISFIED
Release:              NOT AUTHORIZED
```

**This review NEVER claims ratification.** A separate Board/ARB act must record the verdict for ADR-042 (per Constitution §12: verdict recorded in ADR_INDEX + PROJECT_STATUS version bump, appended not edited — ADR-040/041 precedent).

---

## 6. CONCLUSION

```
Item tally:           CONFIRMED x7 (RT-1..RT-7)
                      BOARD DECISION REQUIRED x1 (RT-8 — the ARB verdict)
                      DEFERRED x0 · NOT APPLICABLE x0
Cross-consistency:    COHERENT — ADR-042 consistent with RFC-001, AR review,
                      TEACH-002, source implementation; no contradictions
Ratification:         NOT RECORDED — awaiting the ARB/Board verdict
ADR-042 status:       APPROVED (unchanged; NOT ARB-RATIFIED)
Registers:            untouched by this review (10.73.0)
HEAD:                 fbc6dde unchanged · commits 0 · code/tests/schema/
                      migrations/API/seed untouched
Sole artifact:        verification/ADR_042_RATIFICATION_REVIEW.md
```

**ARB DECISION REQUIRED** — the Architecture Board must record the ADR-042 verdict before any ratification is claimed.
