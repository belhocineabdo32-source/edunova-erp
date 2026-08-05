# BCMP Program Checkpoint 001

| | |
|---|---|
| **Artifact** | BCMP Program Checkpoint (governance state capture) |
| **Identifier** | BCMP-PC-001 |
| **Program** | Business Context Modernization Program (EduNova ERP) |
| **Status** | **APPROVED** |
| **Scope** | Architectural state after BCMP-001 … BCMP-007 (all certified) |
| **Nature** | NOT an ADR · NOT a BCMP sprint · NOT an implementation · zero code/schema/migration changes · no commits |
| **Evidence base** | Live repository (committed history only) · approved ADRs · committed BCMP reports · live PostgreSQL/OpenAPI/pytest/mypy |
| **Date** | 2026-08-04 |
| **Branch** | `chore/tech-003-repository-hygiene` |

---

## 1. Executive Summary

The Business Context Modernization Program (BCMP) has modernized **seven
business contexts — Teaching, Enrollment, Group, Program, Attendance,
Admission, Assessment — each independently CERTIFIED** under the
ratified Execution Standard (Discovery → ADR → Implementation →
Independent Review → Corrective → Focused Review → Stage-7 Commit;
OGR-001). Every modernization was ratified in an **approved ADR
(ADR-028 … ADR-034)** before implementation; no unratified concept was
ever shipped. The core domain is **FROZEN** (phase 3 — development
occurs around, not inside, 8 certified BCs: the seven BCMP contexts +
Identity). Live program state: **2,204 tests passed / 0 failed**, ruff
app clean, mypy **591 files**, OpenAPI **75 paths**, alembic **single
head `b5f9d3e7c1a2`** (dev DB current==head). Roadmap position: next is
**BCMP-008 Phase 0 Discovery (Finance BC)** per the ADR-028 roadmap.

## 2. Program Timeline

| Sprint | BC | Discovery | ADR | Implementation | Review | Corrective | Focused Review | Certification | Stage-7 Commit |
|---|---|---|---|---|---|---|---|---|---|
| BCMP-001 | Teaching (lessons) | STOP GATE: Enrollment irreconcilable → descope (A1); Teaching greenfield ratified | ADR-028 (A1 + §14) | greenfield `lessons` table (migration `9c4a7e2f6b10`) + router `lessons.py` + `teaching.*` gates | BCMP-001R — PASS | — | — | **CERTIFIED** 2026-08-02 | `2ac7157` (bundled with 002 — pre commit-per-sprint era) |
| BCMP-002 | Enrollment | (inherited from 001 Discovery) | ADR-029 (domain extension) | additive: 11-state lifecycle, GroupAssignment history, `d3e8b5f1a902`; legacy intact then zero-consumer removal | BCMP-002R — PASS WITH FINDINGS (F-1…F-6) | BCMP-002A — 6/6 resolved (2,496 tests) | BCMP-002AR — PASS (OGR-001) | **CERTIFIED** 2026-08-02 | `2ac7157` + `5d64c0a` + `0a03378` (standard ratified) |
| BCMP-003 | Group | STOP GATE HIT (CRITICAL) | ADR-030 (ratified 2026-08-02) | island retired; greenfield per catalog | BCMP-003R — **PASS, zero findings** | — | — | **CERTIFIED** 2026-08-02 | `78c854a` + `5a2b119` |
| BCMP-004 | Program | STOP GATE HIT (CRITICAL R-1/R-2) | ADR-031 (ratified 2026-08-02) | island retired (2,438 tests) | BCMP-004R — PASS WITH FINDINGS (F-1 ruff E741, F-2 dead `__all__` tokens, F-3 report sync) | BCMP-004A — 3/3 closed | BCMP-004AR — PASS | **CERTIFIED** 2026-08-03 | `168b338` |
| BCMP-005 | Attendance | STOP GATE HIT | ADR-032 (ratified 2026-08-03) | island retired; additive `7b1e5d9c2a83` (2,361 tests) | BCMP-005R — PASS WITH FINDINGS (F-2/F-3/G3/G6/G7) | BCMP-005A — docs-only (+5 lines) | BCMP-005AR — PASS | **CERTIFIED** 2026-08-03 | `5515a86` |
| BCMP-006 | Admission | STOP GATE HIT (R-1…R-7) | ADR-033 (ratified 2026-08-03) | island retired; greenfield `a4e8c2f9b1d6` (2,279 tests) | BCMP-006R — PASS WITH FINDINGS (F-1/F-2/INFO) | BCMP-006A — closed (exports + docs) | BCMP-006AR — PASS | **CERTIFIED** 2026-08-03 | `597cde0` |
| BCMP-007 | Assessment | STOP GATE HIT (R-1…R-7) | ADR-034 (ratified 2026-08-03) | island retired; greenfield `b5f9d3e7c1a2` (2,204 tests) | BCMP-007R — PASS WITH FINDINGS (F-1/F-2/F-3 + INFO) | BCMP-007A — F-1 lifecycle→409, F-2 contract row, F-3 dev-DB docs | BCMP-007AR — PASS WITH FINDINGS (F-4 ADR_INDEX, INFO-3) → BCMP-007B docs-only → **BCMP-007BR — PASS** | **CERTIFIED** 2026-08-04 | `9f1da97` (+ `862daf0` hash record) |

Every sprint is evidenced by committed reports in `verification/`
(Discovery / Implementation / R / A / AR / BR per sprint).

## 3. Certified Business Contexts

| BC | ADR | Certification Status | Stage-7 Commit |
|---|---|---|---|
| Teaching (lessons) | ADR-028 §14 (A1) | **CERTIFIED** — 001R PASS | `2ac7157` |
| Enrollment | ADR-029 | **CERTIFIED** — 002R F-1…F-6 → 002A → 002AR PASS (OGR-001) | `2ac7157`, `5d64c0a`, `0a03378` |
| Group | ADR-030 | **CERTIFIED** — 003R PASS (zero findings) | `78c854a`, `5a2b119` |
| Program | ADR-031 | **CERTIFIED** — 004R F-1/F-2/F-3 → 004A → 004AR PASS | `168b338` |
| Attendance | ADR-032 | **CERTIFIED** — 005R F-2/F-3/G3/G6/G7 → 005A → 005AR PASS | `5515a86` |
| Admission | ADR-033 | **CERTIFIED** — 006R F-1/F-2/INFO → 006A → 006AR PASS | `597cde0` |
| Assessment | ADR-034 | **CERTIFIED** — 007R F-1/F-2/F-3/INFO → 007A → 007AR F-4/INFO-3 → 007B → 007BR PASS | `9f1da97` (+`862daf0`) |

(Identity BC is separately certified outside BCMP; total certified
contexts = 8 per PROJECT_STATUS phase comment.)

## 4. Certified Architectural Patterns

Patterns proven across **multiple** certified BCs (BCMP-PROGRAM-001 P1–P11
origin; each re-executed by BCMP-003…007):

| Pattern | Evidence (BCs) |
|---|---|
| **Tenant-by-construction** | every aggregate/table carries `tenant_id` from day one (001–007); repo `_scoped()` on every query |
| **Repository pattern** | domain repository ABC + `SqlAlchemy*Repository` implementing `IReadRepository` (shared kernel) |
| **Version token** | `version` column `server_default '1'`; `ConcurrencyToken` shared kernel |
| **Optimistic locking** | version-guarded UPDATE (`WHERE version = base` → `ConflictError` → 409) |
| **Delete guard** | raw COUNT over children rows → 409 (attendance, admission, assessment) |
| **Reference-only ownership** | cross-BC probes read via frozen legacy readers; writes only to own tables (single-writer) |
| **Same-tenant validation** | every reference probe checks tenant equality → 404 (identity-only FK anchors) |
| **Zero Translation Mapper** | mappers restore `_version`/`_base_version`; no domain↔persistence concept translation |
| **Commit-free repositories** | UoW owns commit/rollback; repos never commit |
| **Post-commit events** | aggregate events published only after UoW commit (001–007) |
| **Vocabulary freeze** | each ADR ratifies approved + forbidden vocabulary; island concepts rejected (029–034) |
| **Single Writer** | one BC writes each table; others read (Enrollment↔Admission contract, ADR-033 §8) |
| **Additive migration** | additive-only schema changes; greenfield tables for B sprints; no legacy drops without ADR |

No new patterns are introduced by this checkpoint.

## 5. Execution Standard Validation

Every certified BC followed the ratified pipeline
(`docs/governance/BCMP_EXECUTION_STANDARD.md`, ratified 2026-08-02 from
BCMP-001/002 evidence):

```
Phase 0 Discovery → Architecture Decision (if required) → Implementation
→ Independent Review → Corrective Sprint (if required) → Focused Review
→ Commit → Next BC
```

| BC | Discovery | ADR | Implementation | Independent Review | Corrective | Focused Review | Stage-7 Commit |
|---|---|---|---|---|---|---|---|
| 001 Teaching | ✅ (STOP GATE → A1 descope) | ✅ ADR-028 | ✅ | ✅ 001R | — | — | ✅ |
| 002 Enrollment | ✅ (from 001) | ✅ ADR-029 | ✅ | ✅ 002R (F-1…F-6) | ✅ 002A (6/6) | ✅ 002AR PASS | ✅ |
| 003 Group | ✅ STOP GATE | ✅ ADR-030 | ✅ | ✅ 003R (zero findings) | — | — | ✅ |
| 004 Program | ✅ STOP GATE | ✅ ADR-031 | ✅ | ✅ 004R (F-1…F-3) | ✅ 004A (3/3) | ✅ 004AR PASS | ✅ |
| 005 Attendance | ✅ STOP GATE | ✅ ADR-032 | ✅ | ✅ 005R (F-2/F-3/G3/G6/G7) | ✅ 005A (docs-only) | ✅ 005AR PASS | ✅ |
| 006 Admission | ✅ STOP GATE | ✅ ADR-033 | ✅ | ✅ 006R (F-1/F-2/INFO) | ✅ 006A | ✅ 006AR PASS | ✅ |
| 007 Assessment | ✅ STOP GATE | ✅ ADR-034 | ✅ | ✅ 007R (F-1/F-2/F-3/INFO) | ✅ 007A | ✅ 007AR → 007B → **007BR PASS** | ✅ |

**OGR-001 (execution standard §6):** certification is restored **only
on PASS** of the focused review — exercised at every corrective chain
(002AR, 004AR, 005AR, 006AR, 007BR). Reviews are READ-ONLY (trust
nothing; gates re-executed from live code; reports are evidence, never
authority).

## 6. Cross-BC Contracts

Identity-only references; same-tenant probes; no ownership duplication
(single-writer per table):

| Relationship | Contract (governing ADR) |
|---|---|
| **Enrollment ↔ Group** | ADR-029 — group optional at create; group-required activate; GroupAssignment history aggregate-owned; group refs tenant-probed |
| **Attendance ↔ LearningSession** | ADR-032 — attendance_records reference learning_sessions + enrollments; same-tenant group probe → 404; duplicate probe → 409 |
| **Admission ↔ Enrollment** | ADR-033 §8 — Admission **never writes** students/enrollments; ENROLLED terminal only on confirmed intake; `EnrollmentRequested` is a post-commit confirmation event |
| **Assessment ↔ Student** | ADR-034 — `student_id` FK identity; roster ≥ 1 persisted as per-student results; same-tenant probe → 404 |
| **Assessment ↔ Group** | ADR-034 — optional `group_id` FK identity anchor; same-tenant probe → 404 |
| **Program ↔ Level** | ADR-031/ADR-034 — level belongs to program; level↔program pairing parity → 422 in every reference validator (003/004/005/006/007 precedent) |
| **Assessment ↔ Program/Level** | ADR-034 — NOT NULL FK identity anchors; same-tenant probe → 404; no enrollment/attendance/teaching references ratified |

## 7. Vocabulary Freeze

Each governing ADR (029–034) ratifies an explicit vocabulary pair —
approved tokens and forbidden tokens — binding implementation, tests,
and docs. Examples of rejected island vocabulary (no production
evidence): ADR-034 — 6 assessment types, skill machinery, policies,
`teacher_recommendation`, `unit_number`, 28 dead events; ADR-033 —
contact attempts, Person/Guardian entities, pipeline statuses; ADR-032 —
lifecycle states absent from production. Enforcement is verified in
every review by AST/source scans and zero-legacy-import audits. See the
individual ADRs for the full lists (not duplicated here).

## 8. Migration Principles

| Principle | Live state |
|---|---|
| **Additive only** | no drops/renames/rewrites of legacy tables without a ratified ADR (ADR-021 bounded exception) |
| **Roundtrip verified** | sqlite + live-PG roundtrips on throwaway DBs (upgrade → inspect → downgrade → re-upgrade) for every BC migration |
| **Single head** | alembic head = `b5f9d3e7c1a2` (single); dev DB current == head |
| **Version columns** | `version INTEGER NOT NULL server_default '1'` on every modernized core table |
| **Tenant columns** | `tenant_id` NOT NULL by construction; backfilled from `school_id` where additive (0-row no-ops) |
| **Delete guards** | child COUNT probes before delete/terminal operations → 409 |
| **Greenfield enums** | new status enums (`PgEnum(create_type=False)`) — `attendancestatus`, `admissionstatus`, `assessmentstatus` live-verified |

## 9. Repository Standards

All modernized repositories implement the shared `IReadRepository`
contract + domain ABC, and are:
- **tenant-scoped** — `_scoped()` on every read; unscoped writes refused;
- **commit-free** — UoW owns `commit()`; repos never commit (rollback-free
  by construction);
- **conflict-safe** — version-guarded UPDATE → `ConflictError` → HTTP 409;
- **delete-guarded** — raw COUNT over children → 409;
- **core-table mapped** — zero-translation mappers; `PgEnum(create_type=False)`;
- **single-writer** — write only own BC tables; legacy ORM readers frozen
  for cross-BC probes (program/level/group/student readers — read-only).

## 10. Quality Metrics (live values, 2026-08-04)

| Metric | Value | Source |
|---|---|---|
| Certified BC count (BCMP) | **7** (Teaching, Enrollment, Group, Program, Attendance, Admission, Assessment) | PROJECT_STATUS + certification reports |
| Certified contexts total | **8** (+ Identity BC) | PROJECT_STATUS phase comment |
| Approved ADR count (index) | **10** (ADR-025 … ADR-034); BCMP-governing: **7** (ADR-028 … ADR-034) | ADR_INDEX |
| Test count | **2,204 passed / 0 failed** (289 warnings pre-existing) | live `pytest -q` |
| mypy | **591 source files** — Success | live `mypy app` |
| OpenAPI paths | **75** (10 assessment endpoints / 9 unique assessment paths) | live `app.openapi()` |
| Alembic head | **`b5f9d3e7c1a2`** (single; dev current == head) | live `alembic heads/current` |
| ruff | app clean; tests = frozen 11-site baseline | live `ruff check` |
| PG tables / enums | 34 public tables / 11 enums at head | live PG (BCMP-007R evidence) |

## 11. Lessons Learned

Recurring discoveries codified by the Execution Standard and
BCMP-PROGRAM-001 (P1–P11, R-1…R-8):

1. **Never implement before Discovery** — every BCMP-003…007 Discovery
   hit a STOP GATE; an ADR was mandatory before coding (R-1 lesson:
   unfillable field = STOP, never an ACL invention).
2. **Never invent concepts** — every island carried fabricated machinery
   (fictional tables, dead events, unanchored refs); ratification rejects
   anything without production evidence (R-2/R-3/R-5 classes).
3. **No ACL without evidence** — all modernized BCs are D1 (direct
   mapping, zero ACL); no anti-corruption layer was needed because
   catalogs were ratified to production reality.
4. **Ratify before coding** — zero implementation precedes ADR approval;
   deviations during implementation are resolved inside the ratified
   catalog (BCMP-002 execution discoveries), never by redesign.
5. **Certification restored only by PASS** (OGR-001) — PASS WITH FINDINGS
   withholds certification until the corrective chain closes (007R→007A→
   007AR→007B→007BR is the longest chain; each step docs/runtime-scoped).
6. **Reviews are READ-ONLY and evidence-first** — reports are never
   authority; gates re-executed from live source/tests/PG each review.
7. **Commit-per-sprint** (from BCMP-003; R-6) — stage-7 commits after
   certification; BCMP-001/002 were bundled pre-standard (accepted
   historical observation).
8. **Documentation is part of the artifact** — stale claims (dev-DB
   state, OpenAPI estimates, ADR index rows) surface as findings
   (F-3/F-4) and are corrected without rewriting history.

## 12. Remaining Roadmap

| Position | Item | State |
|---|---|---|
| Completed | BCMP-001 … BCMP-007 (7 certified BCs) | ✅ certified |
| In progress | none — checkpoint baseline | — |
| Remaining | R-7 adjacent islands (assessment layer, finance GroupPriceSet) per ADR-030 §2; TECH-002 (retained legacy current-user stack migration after Identity tenant-scoping) | pending |
| **Next** | **BCMP-008 Phase 0 Discovery — Finance BC modernization** (READ-ONLY; STOP GATE if irreconcilable; per ADR-028 roadmap) | queued |

## 13. Program Health

- **Architecture stability:** core domain FROZEN; 8 certified contexts;
  single alembic head; single-writer discipline; 2,204/0 green; ruff app
  clean; mypy clean; OpenAPI 75 — program state internally consistent.
- **Technical debt (known, accepted):** retained legacy current-user
  stack (TECH-002 unblock planned via Identity tenant-scoping); subjects
  router authored but not mounted (deferred, out of ID-008A scope);
  `graphify-out/` untracked tool output; BCMP-001/002 bundled commit
  (pre-commit-per-sprint era, recorded).
- **Known accepted observations (INFO-class, closed):** OpenAPI
  endpoint-count vs path-count reconciliation (66→75; 10 endpoints / 9
  unique paths); permission-count figure drift (43→48 estimate vs live);
  ADR_INDEX staleness corrected at BCMP-007B.
- **Current risks:** no open blocking risks. BCMP-008 Discovery is a
  process gate (STOP GATE if the Finance BC proves irreconcilable — the
  gate is the risk-control mechanism, per precedent). No speculative
  risks are recorded.

## 14. Success Criteria

| Criterion | State |
|---|---|
| Seven Business Contexts certified | ✅ Teaching, Enrollment, Group, Program, Attendance, Admission, Assessment |
| ADR-029 … ADR-034 active | ✅ all APPROVED (FROZEN), governing their BCs |
| Execution Standard validated | ✅ all 7 BCs executed the full pipeline; OGR-001 exercised at every corrective chain |
| Program governance synchronized | ✅ PROJECT_STATUS / HANDOFF / CHANGELOG / ADR_INDEX current; this checkpoint registered |
| BCMP-008 ready | ✅ `next:` = BCMP-008 Phase 0 Discovery (Finance BC) |

---

## Final Status

**BCMP Program Checkpoint 001 — APPROVED.**

Governance baseline established. Program ready for BCMP-008.
