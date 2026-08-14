# EduNova — Independent Release Certification Report — Teaching Event Contract v2

**CERT-002 — Date: 2026-08-12**

| | |
|---|---|
| **Certification target** | ADR-042 — Teaching Event Contract v2 (frozen architectural decision) |
| **Certifying authority** | Independent Release Certifying Authority (read-only judgment) |
| **Standard** | Constitution §23 (independent read-only judgment against the frozen ADR) · ADR-021 (5 gate families) · ADR-028 §14 (outcome rule) · CORE-001 precedent |
| **Baseline** | HEAD `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (branch `chore/tech-003-repository-hygiene`) |
| **Mode** | Zero mutations — no code/test/event/schema/API/register/release changes. Sole artifact: this report. |

---

## 1. Certification Scope

Certify ONLY the already-approved Teaching Event Contract v2: `tenant_id` on `UnitCompleted`, `LevelMidpoint`, `LevelCompleted`; `event_version` 1 → 2; application-layer enrichment; aggregate tenant-free; six internal events v1 tenant-free.

NOT in scope: Scheduling, Workflow, BCMP-013, BCMP-016, position/session ownership, completer redesign, tenant architecture, event-versioning governance, unrelated domains.

## 2. Frozen ADR Under Review

**ADR-042 — Teaching Event Contract v2** (APPROVED → ARB-RATIFIED, 2026-08-12):

- 3 integration events → v2 + `tenant_id`; application-layer enrichment (post-commit/pre-publish); aggregate tenant-free; 6 internal events v1 tenant-free; conditions C-1/C-2 documented and open.

## 3. Certification Authority / Date

Independent Release Certifying Authority · **2026-08-12** · read-only · judgment against the frozen ADR, not against prior reports.

## 4. Evidence Base

Independently re-verified this act (not copied from the draft): ADR-042 · RFC-001 · Architecture Review · ARB ratification · TEACH-002 v2 · implementation report · independent implementation review · source events (3 v2 + 6 v1) · `handlers.py` · `lessons.py` · `dependencies.py` · `lesson.py` · VERSIONING_POLICY · ADR-021 · Constitution §12/§23 · ADR-028 §14 · PROJECT_STATUS · HANDOFF · CHANGELOG · ADR_INDEX.

## 5. Business Gate

**Verified:**
- Lesson aggregate diff vs HEAD = **0 lines** — lifecycle, completion, milestone semantics unchanged.
- Exactly **3** event files declare `event_version: int = 2`; **0** internal event files (lesson_*, teacher_replaced) do — scope exact.
- TEACH-002 `LevelCompleted`: Version 2, Type Integration, Producer Teaching BC (`Lesson.complete()` milestone check), Consumer Assessment BC — consistent with ADR-042 and implementation.
- `tenant_id` is a payload field added via enrichment post-domain-operation; no completion-semantic change.

**Result: PASS.**

## 6. Architecture Gate

**Verified:**
- Enrichment position (source): `uow.commit()` → `_enrich_tenant(lesson.pull_events(), self._tenant_id)` → `publish_many(...)` — post-commit, pre-publish.
- Tenant source: `get_current_tenant` → `ICurrentUser.tenant_id`; raises `ForbiddenHTTP` (403) when absent — authenticated context only.
- Aggregate: **0** tenant/jwt/HTTP/Request references in `lesson.py`.
- Consumers: **0** `.subscribe()` calls; **0** outbox references.
- C-1/C-2: documented in ADR-042 (remain OPEN).

**Result: PASS.**

## 7. Governance Gate

**Verified:**
- Chain complete: RFC-001 · Architecture Review (APPROVED WITH CONDITIONS) · ADR-042 (APPROVED → **ARB-RATIFIED**) · TEACH-002 v2 re-frozen (2026-08-12).
- R-01 disclosed (4 references in ADR-042: governance-sequence gap; no retroactive authorization claimed).
- P/D-1…P/D-5 remain labeled **USER-PROVIDED GOVERNANCE CONTEXT** (no repository Board/ARB artifact proves them).

**Result: PASS.**

## 8. Testing / Quality Gate

**Verified (independently re-run this act):**

| Check | Result |
|---|---|
| Teaching-scoped suite | **163 passed** |
| Full suite | **2,534 passed, 0 failed** (344 warnings, pre-existing) |
| ruff `app/` | All checks passed |
| mypy `app/` | Success, 627 files |
| compileall | OK |
| configure_mappers | OK |

**Result: PASS.**

## 9. Documentation Gate

**Verified:**
- Catalog ↔ source: **3** v2 rows ↔ **3** v2 event classes; 6 internal events v1 tenant-free.
- State docs present and consistent: PROJECT_STATUS (10.74.0 project scale, YAML parses), HANDOFF, CHANGELOG, ADR_INDEX (ADR-042 ARB-RATIFIED).
- Implementation report + ratification review present.
- No premature release notes (only v1.0.1 exists — correct).

**Result: PASS.**

## 10. Findings

| # | Type | Finding |
|---|---|---|
| F-01 | INFORMATIONAL | R-01 historical governance-sequence non-conformance — disclosed, chain now complete, no retroactive authorization |
| F-02 | INFORMATIONAL | C-1/C-2 future architectural conditions — remain open; not current blockers |
| F-03 | INFORMATIONAL | `tenant_id: str = ""` default — pre-enrichment construction state; production always enriches; certified Enrollment precedent (`enrollment_created.py:19`) |
| F-04 | NON-BLOCKING | No API-level event-observation test — events are in-memory post-commit, not externally exposed; consistent with platform norm |

**No blocker findings. No findings invented.**

## 11. R-01 Disclosure

**Classification: INFORMATIONAL PROCESS NOTE (non-blocking).** The implementation preceded the formal RFC → Architecture Review → ADR sequence. This is disclosed in ADR-042 §2/§15, RFC-001 §5, and the ARB ratification. The governance chain is now complete and internally consistent. Repository governance does not preclude certification with this disclosed historical gap: the certification standard (Constitution §23) judges the implementation **against the frozen ADR** — which now exists, was ARB-ratified, and matches the implementation. No retroactive authorization is claimed or implied.

## 12. C-1 / C-2 Assessment

- **C-1** (future durable transport replay semantics): no durable transport/outbox/event persistence exists (verified). **Future condition — NOT a current release blocker.**
- **C-2** (future consumer v2-catalog adoption): zero consumers verified. **Future condition — NOT a current release blocker.**
- Both remain OPEN; neither is closed by this certification.

## 13. Certification Decision

**CERTIFIED WITH FINDINGS**

Rationale: all five gate families PASS with zero blocker findings; the only findings are **informational** (F-01, F-02, F-03) and **one non-blocking** (F-04). Per ADR-028 §14, CERTIFIED WITH FINDINGS applies when only non-blocking items exist. The decision is a judgment against the frozen ADR-042, which the implementation matches exactly (verified at source).

## 14. Conditions / Follow-up

- C-1 and C-2 remain OPEN future conditions (no action required for this certification; they bind future transport/consumer work).
- F-04 (API-level event-observation test): optional, non-blocking — may be addressed in future transport work if the platform evolves.

## 15. Release Boundary

**Certification ≠ Release Authorization.**

- Release: **NOT AUTHORIZED** by this certification.
- Release version: **NOT selected** (next Major number is a separate release-governance decision; v1.0.1 is the current product release evidence; 10.74.0 is the project tracking scale, NOT the product version).
- No tag created; nothing signed; nothing published.

A future signed MAJOR release requires, per VERSIONING_POLICY.md: release-governance version decision → Board release authorization → signed tag + release notes.

## 16. References

ADR-042 · RFC-001 · ARCHITECTURE_REVIEW_RFC001 · ADR_042_RATIFICATION_REVIEW · ADR_042_BOARD_RATIFICATION · TEACH-002 (v2) · EDUNOVA_V1_TEACHING_EVENT_CONTRACT_V2_IMPLEMENTATION_REPORT · RELEASE_CERTIFICATION_PACKAGE_RFC001_TEACHING_EVENT_V2_DRAFT · VERSIONING_POLICY.md · ADR-021 · BCMP_CONSTITUTION §12/§23 · ADR-028 §14 · CORE_DOMAIN_CERTIFICATION_REPORT (CORE-001 precedent) · source: `app/domains/teaching/events/*.py`, `app/application/teaching/handlers.py`, `app/api/v1/lessons.py`, `app/api/v1/identity/dependencies.py`, `app/domains/teaching/entities/lesson.py`.

## 17. Verification Summary

Exact checks performed (all read-only, all re-run independently this act):
1. HEAD/branch/working tree verified (10 pre-existing tracked modifications, untouched)
2. Aggregate diff vs HEAD = 0 lines; lifecycle/milestone logic intact
3. Exactly 3 v2 event files; 0 internal v2; catalog 3 v2 rows ↔ source
4. Enrichment position source-verified (commit → pull → enrich → publish)
5. Tenant source 403-guarded; aggregate 0 tenant/JWT/HTTP refs
6. 0 consumers; 0 outbox
7. Governance chain: 4 core artifacts + ratification review verified; ADR-042 ARB-RATIFIED; TEACH-002 re-frozen; R-01 disclosed; P/D classification correct
8. Tests re-run: 163 teaching + 2,534 full + ruff + mypy (627) + compileall + configure_mappers — all green
9. Documentation: state docs present, YAML parses, catalog-source consistent, no premature release notes
10. Zero mutations — sole artifact is this report

---

**CERTIFICATION DECISION: CERTIFIED WITH FINDINGS**
