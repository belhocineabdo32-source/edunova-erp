# BCMP Execution Standard

| | |
|---|---|
| **Type** | Program governance standard (BCMP — Business Context Modernization Program) |
| **Authority** | ADR-028 (strategy + §14 exit criteria) · ADR-029 (catalog precedent) · ADR-021 (bounded exception) · BCMP-PROGRAM-001 (patterns P1–P11, recommendations R-1…R-8) |
| **Status** | RATIFIED — derived from executed sprints: BCMP-001, BCMP-001R, BCMP-002, BCMP-002R, BCMP-002A, BCMP-002AR |
| **Date** | 2026-08-02 |
| **Scope** | Every future BCMP sprint (BCMP-003 onward). Changes to this standard require a governance review (BCMP-PROGRAM-XXX). |

---

## 0. Purpose

Define the mandatory end-to-end lifecycle for modernizing one bounded context. The pipeline is the codified outcome of the first two sprints and their reviews: what worked once is now required; what failed once is now gated.

```
Phase 0 Discovery
      ↓
Architecture Decision (if required)
      ↓
Implementation
      ↓
Independent Review
      ↓
Corrective Sprint (if required)
      ↓
Focused Review
      ↓
Commit
      ↓
Next BC
```

**Core principles (non-negotiable):**
1. **READ-ONLY phases stay read-only** — Discovery, Independent Review, Focused Review modify nothing but their own report.
2. **Trust nothing; verify everything** — every review re-executes gates from live code; reports are evidence, never authority.
3. **No fabrication** — an unfillable field is a STOP, never an ACL invention (the R-1 lesson).
4. **Additive-only schema** — no drops, renames, or rewrites of legacy tables without a ratified ADR.
5. **ADR-021 bounded exception** — domain changes only via a ratified ADR (ADR-029 precedent); B sprints touch zero domain files.
6. **Commit-per-sprint** — a sprint's changeset is committed before the next sprint starts (R-6).

---

## 1. Phase 0 — Discovery (READ-ONLY, mandatory)

**Artifact:** `verification/BCMP-XXX_DISCOVERY_REPORT.md`

**Mandatory matrices (7 + 3):**

| Matrix | Content |
|---|---|
| Schema | Legacy vs DDD table shapes: columns (NOT NULL), indexes, FKs, tenant column, version, audit — per shared table |
| Lifecycle | Status-to-status mapping; missing commands; diverging guards; mutual readability of rows |
| API | Endpoint-by-endpoint compatibility (request/response contract, error codes, scoping) |
| Repository | Persistence target, history tables, concurrency, UoW, test substrate |
| Data Mapping | Field-by-field transformation feasibility — **any "unfillable" = CRITICAL** |
| Tenant | `school_id = tenant_id` mapping; tenant-blind queries/commands; uniqueness rules |
| Risk | Severity-ranked register (CRITICAL…LOW) with source references |
| **D1 ACL-requirement** | Per shared table: which fields diverge, who translates, **where** the translation lives (mapper/app/infra — never `app/domains/`) |
| **D2 Writer/consumer inventory** | Per table: who writes, who reads (incl. frozen-BC consumers) → drives ACL lifetime and legacy-retention decisions |
| **D3 Test-substrate parity** | What sqlite cannot exercise (PG native enum, partial-index predicates) and how the gap is covered (live-PG smoke) |

**STOP GATE:** any CRITICAL risk (schema irreconcilability, lifecycle incompatibility, API-contract break, business-rule absence requiring outside-domain logic) → **STOP. No Phase 1.** Produce remediation directions (Option X domain-extension ADR / Option Y dual-write ADR / Option Z descope) — never implement around the gate.

**Exit:** Discovery verdict + (if STOP) recommendation. Zero code/schema/migration changes.

## 2. Architecture Decision (if required)

**Trigger:** STOP GATE remediation, roadmap renumbering, or any domain/schema change beyond additive.

**Rules:**
- A new ADR (ADR-029 precedent) or an ADR-028 amendment (A1 precedent) ratifies the change **before** implementation.
- The ratified catalog is the sprint's contract: states, transitions, commands, events (incl. exact event payloads), guards, invariants, ACL equivalences. **No additional semantics may be introduced during implementation** (the F-2 lesson).
- ADR-021 bounded exception applies only to the named BC; Shared Kernel (`app/domains/shared/`) is never touched.
- Governance-only release: docs synced, zero code.

**Exit:** ADR APPROVED + catalog frozen; Discovery re-run if the decision materially changes the Phase-0 facts.

## 3. Implementation

**Artifact:** `verification/BCMP-XXX_IMPLEMENTATION_REPORT.md` (+ `BCMP-XXX_CERTIFICATION_REPORT.md` at the end, 13-criteria evidence table per ADR-028 §14)

**Phases (per ADR-028):** 1 domain extension (only if ADR-ratified) → 2 additive schema (single migration) → 3 ACL (mapper-only) → 4 application layer → 5 router replacement (legacy surface preserved) → 6 cut-over → 7 data-validation parity → 8 legacy removal (zero-consumer audit) → 9 rollback plan.

**Mandatory patterns (P1–P11, from BCMP-PROGRAM-001):**

| # | Pattern |
|---|---|
| P1 | Phase-0 Discovery (above) |
| P2 | Additive-only migration: NOT NULL + `server_default`; columns → backfill → indexes; dialect-safe backfills; PG-only ops guarded; partial-index predicates with **both** dialect kwargs; downgrade always defined (documented limitations) |
| P3 | Tenant-scoped repository: `_scoped` on every query; unscoped `add`/`update`/`remove` refused; boolean-only unscoped existence probe (F4 403/404); **no commit/rollback in repo (UoW only)** |
| P4 | Optimistic locking: `UPDATE … WHERE version = base` → `ConflictError` → 409 |
| P5 | Mapper-only ACL: translation confined to the persistence mapper; documented equivalence tables; never in `app/domains/` |
| P6 | Dual enforcement of uniqueness invariants: application check + partial unique index |
| P7 | Legacy-consumer parity tests: legacy ORM reads DDD rows and vice versa |
| P8 | Zero-consumer audit before legacy removal; retain what frozen BCs consume |
| P9 | Permission-gated router: `require_permission` + `get_current_tenant` + ownership probe + error-mapping table + legacy alias fields during the strangler window |
| P10 | 13-criteria certification evidence table with reproducible commands |
| P11 | Migration roundtrip (upgrade → downgrade → re-upgrade, throwaway DB) + live-PG smoke (**mandatory for B+C**) |

**Quality gates (G1–G8, printed in every report):**

| Gate | Requirement |
|---|---|
| G1 | Domain-freeze diff line: 0 files under `app/domains/` (B) or ADR-ratified-only (B+C); 0 files under `app/domains/shared/` always |
| G2 | Live-PG smoke mandatory for B+C; greenfield keeps sqlite roundtrip + optional PG |
| G3 | Untracked-files inventory in the report |
| G4 | OpenAPI delta enumeration (baseline → new, path-by-path) |
| G5 | Test-count arithmetic: baseline − removed + new = total (per-file counts) |
| G6 | Test-lint statement: `ruff tests/` clean **or** explicit F-06-style baseline |
| G7 | `alembic heads` AND `alembic current` both verified |
| G8 | Seed idempotency check when permission codes change |

**Exit:** gates green; certification report 13/13; rollback plan verified; docs version-aligned.

## 4. Independent Review (mandatory)

**Artifact:** `verification/BCMP-XXXR_CERTIFICATION_REVIEW.md`

**Rules:**
- **READ-ONLY** — no code, schema, migration, doc edits, commits.
- **Mandatory for B+C sprints; optional for greenfield B** (R-2).
- **Method (BCMP-001R template, 12+ reviews):** runtime-flow matrix (every endpoint traced), import audit (zero legacy imports), repository audit (scoping/concurrency/commit-free/ORM-free), authorization matrix, tenant isolation, migration audit (re-executed on throwaway DB), rollback audit, documentation audit, ADR compliance, security audit, findings + risk matrix.
- **Trust nothing:** every claim re-verified; gates re-run; `git show HEAD` used to diff legacy surfaces.

**Decision:** PASS / PASS WITH FINDINGS / FAIL. Findings carry Severity + Evidence + Affected files + Reason + Recommendation.

**Exit:** decision recorded; findings (if any) become the corrective sprint's scope.

## 5. Corrective Sprint (if required)

**Artifact:** `verification/BCMP-XXXA_IMPLEMENTATION_REPORT.md`

**Rules:**
- Scope = findings only. No feature work, no redesign, no opportunistic refactoring, no ADR amendment inside the sprint.
- **STOP-before-implement** for any semantic question: determine authorization from ratified artifacts (ADR text, legacy `HEAD` surface, aggregate source). If authorized → produce exact evidence. If NOT → remove the behavior (the F-2 directive). If architectural clarification is needed → STOP and produce a recommendation.
- Every finding becomes **Resolved** or **Explicitly Deferred with architectural justification**.
- Regression must remain green; only proof tests added.

**Exit:** 6/6-style closure table; gates green; no API-surface/schema change unless the finding demands it.

## 6. Focused Review (mandatory after every corrective sprint — OGR-001)

**Artifact:** `verification/BCMP-XXXAR_CERTIFICATION_REVIEW.md`

**Rules:**
- READ-ONLY; scope = **only** the closures from the corrective sprint.
- Do NOT trust the corrective sprint's report — re-verify every closure from live source + re-run gates.
- Include: Finding Closure Matrix, Evidence Matrix, Regression Summary, Quality Gates, Final Decision.

**Decision:** PASS / PASS WITH LOW FINDINGS / FAIL. **Certification is restored only on PASS** (OGR-001).

**Exit:** certification restored; proceed to Commit.

## 7. Commit

- **Commit-per-sprint (R-6):** each sprint's changeset is committed before the next sprint starts. No accumulation of uncommitted multi-sprint trees.
- Commit message: `bcmp-XXX(scope): <summary>` with the sprint id; certification/review reports included in the same commit.
- The working tree at sprint start must be clean (or the residual changeset explicitly tracked as a known debt item).

## 8. Next BC

- Order per the ADR-028 roadmap, revisited by BCMP-PROGRAM-001 (BCMP-003 Group → BCMP-004 Program → BCMP-005 Attendance; B greenfield ahead of high-coupling B+C).
- Pre-requisites for a B+C sprint: storage-vocabulary freeze of tables with frozen-BC readers (RR-2), parity suite from the previous sprint, independent-review capacity.
- Risk register refreshed per sprint (RR-1…RR-10 from BCMP-PROGRAM-001 + new).

---

## 9. Artifact naming (fixed)

| Stage | File |
|---|---|
| Discovery | `verification/BCMP-XXX_DISCOVERY_REPORT.md` |
| Implementation + certification | `verification/BCMP-XXX_IMPLEMENTATION_REPORT.md` + `BCMP-XXX_CERTIFICATION_REPORT.md` |
| Independent review | `verification/BCMP-XXXR_CERTIFICATION_REVIEW.md` |
| Corrective sprint | `verification/BCMP-XXXA_IMPLEMENTATION_REPORT.md` |
| Focused review | `verification/BCMP-XXXAR_CERTIFICATION_REVIEW.md` |
| Program review | `verification/BCMP_PROGRAM_XXX_REVIEW.md` |

## 10. Definition of Done (per sprint)

- [ ] Own artifact(s) written with live evidence
- [ ] All applicable gates green (G1–G8) and printed in the report
- [ ] Regression: full suite green; count arithmetic verified (G5)
- [ ] Read-only phases modified nothing but their report
- [ ] Docs version-aligned (PROJECT_STATUS / CHANGELOG / HANDOFF) in the same sprint
- [ ] Risk register refreshed
- [ ] Changeset committed (stage 7) — working tree clean for the next BC

---

*Ratified 2026-08-02 from executed evidence: BCMP-001 (greenfield, STOP GATE descope, A1), BCMP-001R (PASS), BCMP-002 (B+C, ADR-029), BCMP-002R (PASS WITH FINDINGS — F-1…F-6), BCMP-002A (6/6 resolved), BCMP-002AR (PASS, OGR-001), BCMP-PROGRAM-001 (patterns + recommendations).*
