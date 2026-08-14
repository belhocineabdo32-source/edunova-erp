# EduNova — Release Certification Package (DRAFT) — Teaching Event Contract v2

**CORE-002-STYLE — CERTIFICATION DRAFT — NOT A CERTIFICATION DECISION**

- **Status:** DRAFT for independent certification authority review — **no certification outcome is issued by this document**
- **Date:** 2026-08-12
- **Certification target:** ADR-042 — Teaching Event Contract v2 (frozen architectural decision under review)
- **Baseline:** HEAD `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (branch `chore/tech-003-repository-hygiene`)
- **Prepared by:** Release Certification Preparation Agent (NOT the certifying authority)
- **Mode:** zero mutations — no code/tests/events/TEACH-002/ADR/registers/release changes. Sole deliverable: this draft.

**This draft follows the CORE-001 precedent** (`certification/CORE_DOMAIN_CERTIFICATION_REPORT.md`) and the certification definition established by ADR-021 (5 gate families), ADR-028 §14 (outcome rule), and Constitution §23 (independent read-only judgment against the frozen ADR).

---

## 1. Certification Scope

**Certify ONLY:** the already-approved Teaching Event Contract v2 change — `tenant_id` added to the three Teaching integration events (`UnitCompleted`, `LevelMidpoint`, `LevelCompleted`) with `event_version` 1 → 2, via application-layer enrichment from the authenticated tenant context.

**Explicitly NOT in scope:** Scheduling, Workflow, BCMP-013, BCMP-016, position ownership, session ownership, completer redesign, tenant architecture, event-versioning governance, unrelated domains.

## 2. Frozen Decision Under Review

**ADR-042 — Teaching Event Contract v2** (APPROVED → ARB-RATIFIED, 2026-08-12):

- `UnitCompleted` / `LevelMidpoint` / `LevelCompleted` → v2 + `tenant_id`
- application-layer enrichment (`_enrich_tenant`, post-commit / pre-publish)
- Lesson aggregate remains tenant-free
- six internal Teaching events remain v1 and tenant-free
- conditions C-1 (future transport replay) and C-2 (future consumer catalog adoption) — documented, remain OPEN

## 3. Evidence Inventory

| # | Artifact | Role |
|---|---|---|
| E-01 | `docs/architecture/adr/ADR-042-teaching-event-contract-v2.md` | Frozen decision under review |
| E-02 | `verification/RFC-001_TEACHING_EVENT_CONTRACT_V2.md` | Formal RFC (governance chain) |
| E-03 | `verification/ARCHITECTURE_REVIEW_RFC001_TEACHING_EVENT_V2.md` | Architecture Review (APPROVED WITH CONDITIONS) |
| E-04 | `verification/ADR_042_RATIFICATION_REVIEW.md` | IARB ratification review (RT-1…RT-7 CONFIRMED) |
| E-05 | `verification/ADR_042_BOARD_RATIFICATION.md` | ARB decision (RATIFIED, C-1/C-2) |
| E-06 | `edunova-blueprint/governance/TEACHING_EVENT_CATALOG.md` | TEACH-002 v2 (re-frozen 2026-08-12) |
| E-07 | `verification/EDUNOVA_V1_TEACHING_EVENT_CONTRACT_V2_IMPLEMENTATION_REPORT.md` | Implementation report |
| E-08 | Independent implementation review (PASS — READY FOR TEACH-002 RE-FREEZE) | Prior independent review |
| E-09 | `app/domains/teaching/events/{unit_completed,level_midpoint,level_completed}.py` | Implementation source (v2) |
| E-10 | `app/domains/teaching/events/lesson_*.py` + `teacher_replaced.py` | Implementation source (v1 internal) |
| E-11 | `app/application/teaching/handlers.py` | `_enrich_tenant` (application layer) |
| E-12 | `app/api/v1/lessons.py` + `app/api/v1/identity/dependencies.py` | Tenant source path |
| E-13 | `app/domains/teaching/entities/lesson.py` | Lesson aggregate (must be unchanged) |
| E-14 | `docs/git/VERSIONING_POLICY.md`, ADR-021, Constitution §12/§23, ADR-028 §14 | Governance policy sources |
| E-15 | `PROJECT_STATUS.yaml`, `HANDOFF.md`, `CHANGELOG.md`, `ADR_INDEX.md` | Project state |

## 4. Business Gate

**Requirement:** Teaching V1 business semantics preserved; integration-event scope exactly the ratified scope; no unauthorized business behavior. [ADR-021 Business certification; ADR-042 §3/§4]

**Evidence re-verified:**
- Lesson aggregate diff vs HEAD = **0 lines** — lifecycle, completion, milestone semantics unchanged [E-13]
- `_check_milestones` / `validate_transition` logic intact (7 references in aggregate) [E-13]
- Exactly **3** event files declare `event_version: int = 2` — scope exact [E-09]
- **0** internal event files (lesson_*, teacher_replaced) declare v2 — six internal events remain v1 tenant-free [E-10]
- TEACH-002 LevelCompleted semantics (Teaching producer, Assessment documented consumer) unchanged [E-06]
- `tenant_id` addition does not alter completion semantics — it is a payload field added post-domain-operation via enrichment [E-09/E-11]

**Result: PASS** — business scope and semantics conform to the frozen decision.

## 5. Architecture Gate

**Requirement:** ADR-042 architecture implemented exactly; tenant from authenticated context; aggregate tenant-free; enrichment post-commit/pre-publish; no HTTP/JWT/domain coupling; C-1/C-2 documented; zero consumers. [ADR-042 §5; Architecture Review Q2/Q8/Q9/Q10]

**Evidence re-verified:**
- Enrichment position: `uow.commit()` → `_enrich_tenant(lesson.pull_events(), tenant_id)` → `publish_many()` — post-commit, pre-publish [E-11]
- Tenant source: `get_current_tenant` reads `ICurrentUser.tenant_id`, raises `ForbiddenHTTP` (403) when absent [E-12]
- Aggregate: **0** tenant/jwt/HTTP/Request references in `lesson.py` [E-13]
- Consumers: **0** `.subscribe()` calls in `app/`; **0** outbox references [verified by grep]
- C-1/C-2: documented in ADR-042 (6 references) — remain OPEN future conditions [E-01]
- Event identity preserved through `dataclasses.replace` (verified in prior independent review)

**Result: PASS** — architecture conforms to the frozen decision; no deviation found.

## 6. Governance Gate

**Requirement:** complete chain RFC → AR → ADR → ARB; TEACH-002 v2 frozen; R-01 preserved; no retroactive authorization; artifacts internally consistent. [ADR-021 Governance certification; Constitution §12]

**Evidence re-verified:**
- Chain artifacts all exist: RFC-001, Architecture Review, ADR-042, ADR_042_RATIFICATION_REVIEW, ADR_042_BOARD_RATIFICATION, implementation report [E-02…E-05, E-07]
- ADR-042 status = APPROVED → ARB-RATIFIED (document + ADR_INDEX, 2 references each) [E-01/E-15]
- TEACH-002 re-frozen v2 (2026-08-12) [E-06]
- R-01 preserved; "retroactive" claims absent (0 claims of retroactive authorization; the word appears only in the negative/disclosure sense — verified: ADR-042 §2/§15 and Board ratification state no retroactive authorization) [E-01/E-05]
- P/D-1…P/D-5 remain labeled USER-PROVIDED GOVERNANCE CONTEXT (1 explicit reference in ADR-042 §17) [E-01]

**Result: PASS** — governance chain complete and internally consistent; R-01 disclosed; no retroactive authorization claimed.

## 7. Testing / Quality Gate

**Requirement:** test gates green; quality gates green. [ADR-021 Testing certification + compliance; ADR-028 §14]

**Evidence re-verified (independently re-run this act):**

| Check | Command | Result |
|---|---|---|
| Teaching-scoped suite | `pytest tests/domains/teaching/ tests/application/teaching/ tests/infrastructure/teaching/ tests/api/business/test_lessons_api.py` | **163 passed** |
| Full suite | `pytest tests/ -q` | **2,534 passed, 0 failed** (344 warnings, pre-existing) |
| ruff | `ruff check app/` | All checks passed |
| mypy | `mypy app/` | Success, 627 files |
| compileall | `compileall -q app tests` | OK |
| configure_mappers | `configure_mappers()` | OK |

**Result: PASS** — all repository-standard gates green; 6 v2 contract tests exist (`TestCompleteLessonHandlerEventContractV2`) protecting the contract.

## 8. Documentation Gate

**Requirement:** documentation accurately describes implementation; consistent between artifacts. [ADR-021 Documentation certification]

**Evidence re-verified:**
- TEACH-002 v2: 3 catalog entries at version 2 + `tenant_id` — matches 3 source v2 events [E-06 vs E-09]
- ADR-042, ADR_INDEX (row + closing, ARB-RATIFIED), RFC-001, Architecture Review, implementation report, ARB artifacts — all present and consistent [E-01…E-07]
- PROJECT_STATUS (10.74.0 project scale), HANDOFF, CHANGELOG — present; YAML parses [E-15]
- Product release evidence: tags `v1.0.0`, `v1.0.1` only; no release notes for this change (correct — release not authorized) [verified]
- Catalog-vs-source consistency: 3 v2 rows ↔ 3 v2 event classes [E-06/E-09]

**Result: PASS** — documentation consistent with implementation; no release documentation prematurely created.

## 9. R-01 Disclosure

**R-01: implementation preceded the formal RFC → Architecture Review → ADR governance sequence.**

- Classification: **NON-BLOCKING / INFORMATIONAL PROCESS NOTE** — the governance chain is now complete (RFC-001 → AR → ADR-042 → ARB all exist and are consistent); R-01 is a historical fact disclosed in ADR-042 §2/§15, RFC-001 §5, and the Board ratification.
- It is **not** a technical failure; **no retroactive authorization is claimed** anywhere in the chain.
- It must be disclosed in the final certification report as an informational process note, not treated as a blocker.

## 10. C-1 / C-2 Assessment

- **C-1 (future durable transport replay semantics):** no durable transport/outbox exists (verified: 0 outbox references); the current architecture is in-memory post-commit. **Future condition — NOT a current release blocker.**
- **C-2 (future consumer v2-catalog adoption):** zero consumers verified; no consumer migration is part of this change. **Future condition — NOT a current release blocker.**
- Both remain **OPEN** per ADR-042 §9 and the ARB ratification; neither is closed by this package.

## 11. Findings

| # | Type | Finding |
|---|---|---|
| F-01 | informational | R-01 governance-sequence non-conformance — historical, disclosed, chain now complete |
| F-02 | informational | C-1/C-2 future conditions — remain open; not release blockers |
| F-03 | informational | `tenant_id: str = ""` default is a pre-enrichment construction state (Enrollment precedent; MINOR per prior independent review) — production path always enriches |
| F-04 | non-blocking | No API-level event-observation test (events are in-memory post-commit; consistent with platform norm) |

**No blocker findings.** No finding invented.

## 12. Evidence Gaps

1. **Release-version assignment** — the actual next MAJOR product release number is not established (v1.0.1 is the current certified release; "2.0" is a classification, not an assigned number). OPEN release-governance question — outside certification scope.
2. **Signed-release mechanics** — the signing mechanism (key/tooling) is not documented in the repository (only "must be signed" per VERSIONING_POLICY). Release-act concern, not certification gate.
3. **Full-suite re-run at certification time** — re-run this act (2,534/0); the final certifying authority should record its own execution timestamp.

These gaps do not block certification of the v2 change; they belong to the release act.

## 13. Certification Readiness Recommendation

**READY FOR CERTIFICATION WITH POTENTIAL FINDINGS**

Evidence supports readiness: all five gate families PASS with zero blocker findings; only informational/non-blocking notes exist (R-01, C-1/C-2 future conditions, F-03/F-04). The recommendation is a preparation input — **the final CERTIFIED / CERTIFIED WITH FINDINGS / NOT CERTIFIED decision belongs to the independent certification authority.**

## 14. Release Boundary

**Certification ≠ release authorization.** This package:
- does NOT select a release version (next Major number = OPEN release-governance question; current product evidence = v1.0.1; project scale 10.74.0 is NOT the product version);
- does NOT create release notes;
- does NOT authorize, create, or sign a release tag;
- does NOT modify SemVer.

A future signed MAJOR release requires (per VERSIONING_POLICY.md): Certification (independent judgment on this package) → release-governance version decision → Board release authorization → signed tag + release notes.

## 15. Verification Summary

Exact checks performed this act (all read-only):
1. HEAD/branch/working-tree verified (10 tracked modifications — pre-existing; none touched)
2. Aggregate diff vs HEAD = 0 lines; milestone/lifecycle logic intact (7 references)
3. Exactly 3 v2 event files; 0 v1-event files with v2; catalog 3 v2 rows ↔ 3 source v2 classes
4. Enrichment position (commit → pull → enrich → publish) source-verified
5. Tenant source 403-guarded; aggregate 0 tenant/jwt/HTTP references
6. 0 consumers; 0 outbox references
7. Governance chain: 6 artifacts verified present; ADR-042 ARB-RATIFIED (2 refs each in doc + index); R-01 preserved; P/D classification correct
8. Tests re-run: 163 teaching + 2,534 full + ruff + mypy (627 files) + compileall + configure_mappers — all green
9. Documentation: state docs present, YAML parses, catalog-source consistent, no premature release notes
10. Zero mutations — sole deliverable is this draft

---

*DRAFT — for independent certification authority judgment. No certification outcome issued.*
