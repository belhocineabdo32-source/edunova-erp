# BCMP Constitution

| | |
|---|---|
| **Document** | BC Modernization Program (BCMP) Constitution — v1.0 |
| **Type** | Program governance constitution (normative) |
| **Authority** | Three consecutive certified modernization cycles: BCMP-009 (Subjects) · BCMP-010 (Students) · BCMP-011 (Academic Years) — each certified by independent review (R suffix) with zero findings across all three; precedents ratifying the pipeline: ADR-028 (overall modernization strategy + exit criteria) · ADR-029 (catalog precedent) · ADR-021 (bounded exception) · BCMP-PROGRAM-001 (patterns P1–P11) · BCMP Execution Standard (pre-constitution operational draft) |
| **Status** | **FROZEN v1.0** — approved by the Architecture Board (ARB), 2026-08-06 |
| **Date** | 2026-08-06 |
| **Scope** | Every future BC migration cycle — this document defines **HOW** modernization is performed, and the mandatory gates each cycle must pass. It describes **no individual bounded context**. |
| **Precedence** | This Constitution supersedes the earlier `BCMP_EXECUTION_STANDARD.md` (2026-08-02, derived from sprints 001–002) wherever the two conflict. Where this Constitution is silent, the Execution Standard continues to supply operational detail. |

---

## 1. Purpose

The BC Modernization Program (BCMP) exists to modernize the legacy EduNova ERP runtime into a certified, tenant-scoped, versioned, event-published architecture — one bounded context (BC) at a time, with **zero regression** at every step.

The mandate has three pillars:

1. **Safety** — every bounded context that is touched ends the cycle in a state that is *more* correct than it started: tenant-scoped, version-guarded, assertively tested, backward compatible with live data.
2. **Verifiability** — nothing is trusted because it was written down; every claim is re-executed from the live repository, live runtime, live database, live OpenAPI, and certified baselines.
3. **Rule of law** — each cycle is ratified by an Architecture Decision Record (ADR) *before* implementation; implementation does exactly what the ADR says, nothing more, nothing less; certification is an independent, read-only judgment against that frozen ADR.

Why freeze the process now: three consecutive cycles (Subjects → Students → Academic Years) completed the full pipeline — Discovery → ADR → Implementation → Independent Certification → Stage-7 two-commit certification — with **zero findings** at certification and **zero post-certification regressions** (all gates green at every stage). The process has proven itself; the process is now the contract.

### What BCMP is not

- Not a rewrite engine: legacy service layers are retired only as the modern BC replaces them; frozen readers survive where a legacy consumer still needs them.
- Not a sprint factory: BCMP has no plan to produce new features; the modernized BC is a 1:1 faithful replacement of the ratified catalog.
- Not an excuse for redesign: the ADR freezes the design; implementation does the ADR.

---

## 2. Scope

### 2.1 Which bounded contexts require BCMP

Every **certifiable business context** in `docs/architecture/…` belongs to the modernization pipeline. A context is certifiable when it satisfies all of:

- It has a canonical catalog — either a live table (columns verbatim) or a ratified replacement catalog (precedent: Program BC).
- It participates in identity/tenant semantics (ADR-024/ADR-027) with an existing or expected `tenant_id`.
- It is referenced by or references at least one other context (so regression is measurable).

The backlog and order of contexts are defined and re-ranked in the Discovery phase of each cycle (ADR-028 §1 precedent: hardest first, leaf last — the leaf context (Classes) is ranked **last** because its only modernization surface is a frozen-reader consumer of an earlier BC).

### 2.2 Exempt changes (no BCMP required)

The following do **not** create a BCMP sprint:

1. **Bugfixes** that touch zero domain/application/infrastructure boundaries of any modernized BC (defect to configuration, constraints, seed data).
2. **Read-only surface additions** — GET-only endpoints and queries on already-certified aggregates, unless an ADR-less addition would alter a certified schema/repo contract.
3. **Data operations** — backfills, migrations, or corrections executed as discrete, evidence-recorded maintenance ops (never schema changes: schema change = BCMP).
4. **Seed/role data** — permission code addition/removal executed under a ratified seeding practice (BCMP-PC-001/PC-002 precedent: idempotent seed re-runs at deployment; dev-DB lag is a documented INFO, not a defect).

### 2.3 Boundary rule

A BCMP sprint modernizes **exactly one bounded context** (the ADR "boundary" verdict). Related contexts are either:

- **Frozen-reader** — the legacy reader is retained byte-for-byte for a legacy consumer (ACADEMIC-R4), or
- **Identity-only** — a related aggregate records no owned reference (ENROLLMENT-precedent: zero certified-code changes).

Any touch of a second context's domain files is a **STOP** (ownership drift).

---

## 3. Lifecycle

The lifecycle has **seven phases**. A phase either produces its required evidence or must not advance. Phases are *sequential*; there are no concurrent modernizations of the same database state.

```
Phase 0  Business Discovery          (READ ONLY)
   │  STOP/GO decision evidenced
   ▼
Phase 1  Architecture Decision      (governance only)
   │  ADR APPROVED → FROZEN
   ▼
Phase 2  Implementation             (code + tests + migration + reports)
   │
   ▼
Phase 3  Independent Certification (READ ONLY)
   │  PASS / FAIL
   ▼
Phase 4  Stage-7 Certification     (two-commit pattern)
   │
   ▼
Phase 5  Freeze                    (frozen files; next cycle)
```

### Phase 0 — Business Discovery (READ ONLY)

Understands the legacy runtime and the modernization contract. Its only artifacts are the Discovery Report and a decision-making verdict traveling to the ADR.

**Input:** inventory of the legacy context + the certified baseline of the previous sprint.
**Output:** `verification/BCMP-0XX_DISCOVERY_REPORT.md` + a GO/STOP direction.

### Phase 1 — ADR (governance)

The ADR is the *frozen legal instrument* of the cycle. It captures the decision matrix (Ratification R-1…R-N), the catalog of the legacy surface, the approved migration shape, the API boundary, the testing/regression gates, the OpenAPI measurement, the permission matrix, and (where precedent allows) an explicit certification checklist (`§14 BCMP-0XXR checklists`).

**Output:** `docs/architecture/adr/ADR-0XX-<bc>-domain-modernization.md` (APPROVED → FROZEN); ADR_INDEX and PROJECT_STATUS registered.

### Phase 2 — Implementation

Implementation performs exactly the frozen ADR: each ratified decision has one implementation site, tests for every sentence, and **no** post-frozen innovation. Mending to the ADR during implementation is a FAIL.

**Output:** code (domain/application/infrastructure/API), the Alembic migration (single head), seed changes, tests, `verification/BCMP-0XX_IMPLEMENTATION_REPORT.md`, zero commits (by default).

### Phase 3 — Independent Certification Review (READ ONLY)

An reviewer who did not implement the sprint re-executes every gate against the authoritative real thing (live repo, live app, live PG, OpenAPI, certified baselines) and issues **PASS / FAIL only** — no fixes, no suggestions for implementation changes, no amendments to the ADR.

**Output:** `verification/BCMP-0XXR_CERTIFICATION_REVIEW.md`.

### Phase 4 — Stage-7 two-commit certification

On PASS, the cycle is committed in exactly two commits:

1. `feat(bcmp-0XX)` — implementation + verification reports + ADR + Discovery + registration.
2. `docs(bcmp-0XX): record stage-7 commit hash (<hash>) in certification row` — writes the SHA of commit 1 into the PROJECT_STATUS certification row.

`graphify-out/` is excluded from both commits.

**Output:** PROJECT_STATUS row `…CERTIFIED <date> (…R PASS — 0 findings, N INFO)`.

### Phase 5 — Freeze

Legacy surfaces are either retired (deleted, zero importers) or frozen (byte-for-byte retention for legacy consumers). All certified artifacts become PC baselines (program checkpoints) for the next cycle.

---

## 4. Mandatory Gates

Every phase has entry criteria, exit criteria, and evidence of both. A gate that is not provably met is not met.

### Phase 0

| Dimension | Criterion |
|---|---|
| Enter | Previous cycle CERTIFIED (PC baseline) |
| Exit | Discovery Report (19 sections) with E-* evidence inventory, GO/STOP verdict, ADR input ratified |
| Evidence | commands + observed outputs (file paths, counts, rows) |

### Phase 1

| Dimension | Criterion |
|---|---|
| Enter | GO verdict from Discovery |
| Exit | ADR APPROVED → FROZEN; ADR_INDEX row; registered in PROJECT_STATUS/HANDOFF/CHANGELOG; zero code changes |
| Evidence | ADR file + governance rows |

### Phase 2

| Dimension | Criterion |
|---|---|
| Enter | ADR FROZEN |
| Exit | All ADR decisions implemented exactly; every gate green; performance report delivered; zero commits (stage-3 default) |
| Evidence | live re-runs: pytest (count/0), ruff, mypy (files), OpenAPI path/method counts, alembic heads == current, roundtrip run, live smoke run, runtime tokens |

**Definition of green:** the full battery below passes with **zero failures** and with every count explicitly recorded (baseline + delta identical to the performance report).

### Phase 3

| Dimension | Criterion |
|---|---|
| Enter | Implementation report claims green |
| Exit | Every gate re-executed independently; findings (0 / N) + INFO items documented with Evidence IDs; verdict PASS / FAIL only |
| Evidence | Evidence ID + file/line (or command) + observed result per finding |

### Phase 4

| Dimension | Criterion |
|---|---|
| Enter | Certification PASS |
| Exit | Two commits; hash recorded in governance row |
| Evidence | `git log` for both SHAs; row content |

### Phase 5

| Dimension | Criterion |
|---|---|
| Enter | Stage-7 committed |
| Exit | Frozen set defined with zero-diff checks; next BC ranked |
| Evidence | `git diff` empty for certified BCs/frozen files |

---

## 5. Architecture Rules

Applied to every cycle:

1. **No ownership drift** — the cycle owns its BC only. All other BCs, certified or legacy, have zero diffs after the cycle.
2. **No cross-BC imports** — a modernized BC's domain/application/config. only the shared kernel; consuming the legacy model is allowed **only** for a frozen reader purpose (read-only probe, e.g., the close-guard COUNT over the legacy consumer table) — and that probe never writes.
3. **No redesign during implementation** — the ADR is the only truth. Every discrepancy is a STOP.
4. **No ADR modification after freeze** — an AD is immutable once FROZEN. A real defect requires a return to the Board, not an edit (fast-track correction precedent).
5. **Reuse certified patterns** — the modernized surface mirrors the previous certified BC (mapper shape, repo shape, domain/application/API layering, migration pattern) unless the ADRecorded differentiates (R-8 etc.).
6. **The repository remains commit-free** — the infra repository only persists; the application's Unit of Work owns the transaction; scoped writes only; `ConflictError` on version-guarded UPDATE.
7. **Business rules live in the Domain** — the aggregate owns invariants (guards, transitions); the application layer orchestrates; the API layer bounds (validation, probes, routing semantics).
8. **Storage is the contract** — enums PG-verbatim; a stored flag/category is legacy-parity state with a dyadic rule, never a new invention.
9. **Tenant isolation first** — every query tenant-scoped; every write tenant-mandatory; ownership probe semantics are 403 vs 404 (never data, never 404 for cross-tenant access of an existing row).

---

## 6. Migration Rules

1. **Additive first** — a modification to a modernized BC is an additive (new column, new index, backfill) — no drops, no renames, no table/enum rebuilds. When a destructive change is unavoidable it requires a new ADR (and the ADR owns the trade-off).
2. **Backfill** — prerequisites only where the previous column carries the source of truth (tenant_id ← FK); backfill runs in-migration, in the same transaction.
3. **Rollback required** — every migration must be downgradable; the roundtrip executes the downgrade and the upgrade re-run (including backfill re-run with data present).
4. **Single head** — one head at every stage; the migration's `down_revision` continues the certified chain.
5. **Roundtrip required** — complete roundtrip on a throwaway PostgreSQL database, upgrade → seed a pre-modernization 9-column row through raw SQL → downgrade (row intact) → re-upgrade (backfill correct / index recreated). The throwaway DB is dropped after execution.
6. **Smoke required** — a live PostgreSQL smoke run through the real application classes (real repo) exercising the modern surface (create/conflict/guard/switch/isolation/stale) — while commands, script in `backend/scripts/` must be executable and green.
7. **Server defaults for NOT NULL additions** — every NOT NULL column adds at server_default (version 1, tenant '' then backfill) so bulk ALTER is safe on every live row.
8. **No unique added without evidence** — the uniqueness contract is dual-enforced when we added one; if the DB unique already exists (`uq_*` pre-existing), it is retained, not duplicated.
9. **Shared-sqlite-chain protected** — the full chain must still run on sqlite (`tests/infrastructure/identity/test_identity_migration.py`) — a native ALTER (no constraint) or batch-mode (with constraint) whichever works; the chain must stay green.
10. **Alembic head / `current` evidence** must be captured per gate.

---

## 7. Testing Rules

The test battery is layered; each layer has a count; the sum is the sprint's approved arithmetic (baseline + N).

| Layer | Scope | Placement |
|---|---|---|
| Unit | Domain (aggregate, invariants, status machines, events, identifiers) | `tests/domains/<bc>/` |
| Application | Compositions (commands/queries, Result/Failure, UoW, event publishing post-commit) | `tests/application/<bc>/` |
| Infrastructure | Repository contracts (read/write, scoping, version guard → ConflictError, mapper) | `tests/infrastructure/<bc>/` |
| API | Endpoint semantics (405/404/409/400/422, permissions, probes, schema boundaries) | `tests/api/business/test_<bc>_api.py` |
| Runtime | Router smoke over a live app: openapi/docs 200, unauthed 401, missing routes 405 | runtime smoke script |
| Migration | Roundtrip (PG throwaway) + sqlite chain | migration tests + scripts |
| Architecture | Framework-independence walk (domain package has no infra imports), read-repository contract table | `tests/domains/shared/` |
| Regression | Full suite (baseline count + N = approved count), F3 authorization snapshot, certified-BCs zero-diff | root tests |

**Testing discipline (non-negotiable):**
- Every ADR sentence that can be asserted has an assertion; the test tells the rule.
- Counts are recorded in the report and re-executed at certification; a count that is not reproduced by a reviewer is a defect.
- `mypy app/` (not scripts/) + ruff clean + compileall + `configure_mappers` are quarantine gates.
- Enums are asserted PG-verbatim at the API boundary (schema tokens).

---

## 8. Certification Rules

1. **Independent reviewer** — appointed by the ARB; did not implement; performs no code/schema/migration/format/refactor/commit changes.
2. **READ ONLY** — the only writes a certification phase may perform are: the throwaway PG DB (created/exercised/dropped), its own report file, and the certified governance docs (PROJECT_STATUS/HANDOFF/CHANGELOG) at PASS. Zero changes to code, schema, migrations, seeds, tests.
3. **No fixes** — an observed defect is reported, never fixed, per the reviewer (a defect found during certification = stop, report, return).
4. **Evidence-based** — every finding requires an Evidence ID + file/line or command + observed result. Reports are never authority; execution is.
5. **PASS / FAIL only** — verdict: ✓ CERTIFIED or ✗ NOT CERTIFIED. Long notes/INFO items are allowed but never alter the two-state verdict. (Precedents: 008R/009R/010R/011R all PASS with documented INFOs.)
6. **Never trust the implementation claim** — all gates re-executed independently (pytest, ruff, mypy, OpenAPI measure, migration roundtrip on throwaway PG, live runtime smoke, dev DB static checks, frozen-file zero-diff).

---

## 9. Governance Rules

Every cycle registers at every phase. The register is the "machine state" of the program.

| Artifact | Update when | Content |
|---|---|---|
| `PROJECT_STATUS.yaml` | Discovery, ADR, Implementation, Certification, Stage-7, Freeze | version bump (X.Y.Z), status rows (APPROVED/IMPLEMENTED/CERTIFIED rows with date + report + counts), `next` |
| `HANDOFF.md` | same | concise current-state block with the champion evidence ties of the phase |
| `CHANGELOG.md` | same, versioned `[X.Y.0]` headers | the change entry with the counts and the evidence titles |
| `ADR_INDEX.md` | ADR stage | ADR row + status; correction notes if the ADR's estimates diverged from empirics |
| `verification/` | each phase | `…_DISCOVERY_REPORT.md` · `…_IMPLEMENTATION_REPORT.md` · `…R_CERTIFICATION_REVIEW.md` · corrective reports and focused reviews (when applicable) · stage-7 hash record in PROJECT_STATUS |

**Protocol rules:**

- Governance only; zero code/schema/migrations/tests changes in governance phases.
- Rows in list-valued YAML are APPENDED — never replaced; verify row count after every edit (a prior close-call precedent documented the near-miss).
- Zero commits until stage-7 (unless the cycle explicitly orders commits earlier).
- A sprint that is "no further work — no commits" is a valid final state before certification (e.g., "zero commits deferred to certification").

---

## 10. Official Reusable Templates

| Template | Location | Notes |
|---|---|---|
| **ADR** | `docs/architecture/adr/` — model: ADR-037/038 | Decision matrix (R-1…R-N), legacy-surface inventory, ratified spec, boundary, gates, certification checklist (§14), OpenAPI estimate |
| **Discovery report** | `verification/BCMP-0XX_DISCOVERY_REPORT.md` (model: BCMP-011) | 19 sections at minimum; E evidence inventory; GO/STOP verdict |
| **Implementation report** | `verification/BCMP-0XX_IMPLEMENTATION_REPORT.md` (model: BCMP-011) | 16 sections; phases + gates + evidence; zero-commit statement |
| **Certification review** | `verification/BCMP-0XXR_CERTIFICATION_REVIEW.md` (model: BCMP-011R) | Evidence ID per finding; checklist echo; INFO items; verdict |
| **Migration** | `backend/alembic/versions/` (model: `e4f8a1b2c9d6`, `f6b1a2c3d4e5`) | single-head, additive, server_default, backfill, index; batch/native per constraint |
| **Verification** | `backend/scripts/smoke_<context>_pg.py` (model: students/academic_years) | runnable with `DATABASE_URL` + `PYTHONPATH=.`; prints SMOKE PASS/FAIL |
| **Governance rows** | `PROJECT_STATUS.yaml` `program:` block; HANDOFF block; CHANGELOG entry | wording includes the counts + report citation |

---

## 11. Success Metrics

The program counts success in **post-certification regressions** — not features. The metrics set (each measured at every phase):

1. **Zero ownership drift** — `git diff` on certified BCs and all non-target contexts is empty at certification and afterwards.
2. **Zero certification regressions** — 0 of N cycles failed at certification (current: 0/0 among BCMP-003…011; three cycles, three certifications, zero fails).
3. **Single migration head** — 1 head before, during, after each cycle (`alembic heads` = chain of migration heads).
4. **Backward compatibility** — legacy readers/data preserved: roundtrip row intact after downgrade/re-upgrade; live tables carry zero dead rows; dev DB starts 0 rows for the target.
5. **Architecture compliance** — every layering gate (framework independence, no cross-imports, kernel-only domain imports) green in the certified baseline and re-verified.
6. **Gate throughput** — a cycle leaves everything green (tests at the exact approved count, ruff/mypy clean); a certification opening with red is a failure.
7. **Documented INFO** — INFO items are explicit and few; each maps to a precedent or a deployment action (e.g., seed re-run).

---

## 12. Change Policy

The BCMP process itself is **frozen** as of this document v1.0.

- Process change requires the full governance pipeline — same as a BC change:
  1. **Decision Matrix** — the change is assessed against the metrics above and the existing precedents (R-1… patterns);
  2. **ADR** — a ratified ADR that explicitly amends this Constitution (section-level);
  3. **ARB approval** — Architecture Board verdict, recorded in ADR_INDEX + PROJECT_STATUS version bump, appended not edited.
- A process amendment does not require BDMP for itself (it is not a BC); but changes to the pipeline (add/remove a phase, change a gate, change a freeze scope) are null without the ADR+approval.
- The Constitution is versioned: **v1.0** at freeze; amendments bump the minor (constitutional) / patch (errata, canonical) versions; major version requires a review of the last three full cycles.
- Amendments take effect from the **next cycle**, never mid-cycle; a mid-cycle constitutional change would make the reviewer evidence-based judgment impossible.

---

## 13. Exit Criteria — Freezing a Boundary Context (per BCMP-PC-001 / ADR-028 §14)

For completeness, the constitution re-states the cycle's terminal criterion: with all response gates in phases 0–5 green and certification PASS with zero findings, the BC is **FROZEN** — its certified code becomes an immutable baseline; subsequent cycles may only read it (`git diff` must stay empty across every later sprint).

---

**Verdict of the Architecture Board — 2026-08-06:** the process has been validated through three consecutive successful modernization cycles (002→009→010→011 certified; 0 failures), the gates have been exercised adversarially (independent certification reviews passed under read-only authority), and every ratable rule now frozen above. **✓ BCMP PROCESS v1.0 FROZEN.**

---

*End of Constitution — supersedes working draft `docs/governance/BCMP_EXECUTION_STANDARD.md` where the two conflict. Next amendment: ADR + Board only.*