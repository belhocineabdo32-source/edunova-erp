# BCMP Program Checkpoint 002 (BCMP-PC-002)

| | |
|---|---|
| **Program** | Business Context Modernization Program |
| **Checkpoint** | BCMP-PC-002 |
| **Mode** | **READ ONLY** — governance only; no implementation, no fixes, no migrations, no commits |
| **Baseline** | BCMP-PC-001 (approved 2026-08-04; coverage BCMP-001…007) |
| **Coverage** | BCMP-008 (Finance) + BCMP-009 (Subjects) |
| **Branch** | `chore/tech-003-repository-hygiene`; HEAD `d80d560` |
| **Date** | 2026-08-05 |

**Every statement below was verified from live evidence in this session**
(git history, live repository, approved ADRs, certified verification
reports, live PostgreSQL, OpenAPI, Alembic, runtime, BCMP-PC-001).
Implementation reports were used only as pointers to artifacts, never as
authority.

---

## 1. Executive Summary

BCMP-PC-002 captures the program state after **nine certified sprints**
(BCMP-001…009). Since PC-001: **BCMP-008 (Finance) and BCMP-009
(Subjects) completed full certification chains** — both with additive-only
migrations (`c9d4e5f6a7b8`, `d7a1b2c3e4f5`), both **CERTIFIED** (008 via
008R → 008A → 008AR; 009 via 009R PASS with zero findings). ADRs
025…036 = **12 APPROVED**. Live metrics: **2,097 tests / 0 failed** ·
mypy 559 files · **OpenAPI 85 paths / 117 methods** · alembic **single
head `d7a1b2c3e4f5`** · **34 public tables / 11 enums — unchanged since
PC-001** (additive-only confirmed against live PG). No new architectural
pattern appeared outside approved ADRs; all 13 certified patterns from
PC-001 were re-executed by BCMP-008/009. **Checkpoint APPROVED —
program baseline refreshed; ready for BCMP-010 Discovery.**

## 2. Program Timeline

| Sprint | BC | Discovery | ADR | Implementation | Review chain | Certification | Stage-7 |
|---|---|---|---|---|---|---|---|
| BCMP-001 | Teaching (lessons) | STOP GATE → descope (A1); Teaching greenfield ratified | ADR-028 (A1 + §14) | greenfield `lessons` (`9c4a7e2f6b10`) | 001R — PASS | **CERTIFIED** 2026-08-02 | `2ac7157` (bundled, pre-standard) |
| BCMP-002 | Enrollment | inherited from 001 | ADR-029 | additive; `d3e8b5f1a902` | 002R F-1…F-6 → 002A → 002AR PASS (OGR-001) | **CERTIFIED** 2026-08-02 | `2ac7157`+`5d64c0a`+`0a03378` |
| BCMP-003 | Group | STOP GATE (CRITICAL) | ADR-030 | island retired; greenfield | 003R — **PASS, zero findings** | **CERTIFIED** 2026-08-02 | `78c854a`+`5a2b119` |
| BCMP-004 | Program | STOP GATE (R-1/R-2) | ADR-031 | island retired | 004R F-1…F-3 → 004A → 004AR PASS | **CERTIFIED** 2026-08-03 | `168b338` |
| BCMP-005 | Attendance | STOP GATE | ADR-032 | island retired; additive `7b1e5d9c2a83` | 005R F-2/F-3/G3/G6/G7 → 005A → 005AR PASS | **CERTIFIED** 2026-08-03 | `5515a86` |
| BCMP-006 | Admission | STOP GATE (R-1…R-7) | ADR-033 | island retired; greenfield `a4e8c2f9b1d6` | 006R F-1/F-2/INFO → 006A → 006AR PASS | **CERTIFIED** 2026-08-03 | `597cde0` |
| BCMP-007 | Assessment | STOP GATE (R-1…R-7) | ADR-034 | island retired; greenfield `b5f9d3e7c1a2` | 007R → 007A → 007AR → 007B → **007BR PASS** | **CERTIFIED** 2026-08-04 | `9f1da97` (+`862daf0`) |
| **BCMP-008** | **Finance (AR)** | STOP GATE HIT / GO GATE MET (Accounts Receivable — single BC) | ADR-035 | island retired (83 files/4,787 LOC); additive `c9d4e5f6a7b8` | 008R PASS WITH FINDINGS (F-1 LOW docs-only + INFO-1/2/3) → 008A docs-only → **008AR PASS** | **CERTIFIED** 2026-08-05 | `2f55015` (+`85cc9cb`) |
| **BCMP-009** | **Subjects** | STOP GATE HIT / GO GATE MET (subjects — legacy-ratified island) | ADR-036 | legacy runtime retired; additive `d7a1b2c3e4f5` | **009R PASS — 0 findings** (4 INFO) | **CERTIFIED** 2026-08-05 | `f682095` (+`d80d560`) |

All nine sprints evidenced by committed reports in `verification/`
(Discovery / Implementation / R / A / AR / BR / B per sprint — verified
on disk this session: 41 BCMP files, BCMP-001…009 complete).

## 3. Certified BC Matrix

| BC | ADR | Certification | Stage-7 commits |
|---|---|---|---|
| Teaching (lessons) | ADR-028 §14 (A1) | CERTIFIED — 001R PASS | `2ac7157` |
| Enrollment | ADR-029 | CERTIFIED — 002AR PASS (OGR-001) | `2ac7157` `5d64c0a` `0a03378` |
| Group | ADR-030 | CERTIFIED — 003R PASS (zero findings) | `78c854a` `5a2b119` |
| Program | ADR-031 | CERTIFIED — 004AR PASS | `168b338` |
| Attendance | ADR-032 | CERTIFIED — 005AR PASS | `5515a86` |
| Admission | ADR-033 | CERTIFIED — 006AR PASS | `597cde0` |
| Assessment | ADR-034 | CERTIFIED — 007BR PASS | `9f1da97` `862daf0` |
| **Finance** | **ADR-035** | **CERTIFIED — 008AR PASS** | **`2f55015` `85cc9cb`** |
| **Subjects** | **ADR-036** | **CERTIFIED — 009R PASS (0 findings)** | **`f682095` `d80d560`** |

**9 BCMP-certified contexts** (+ Identity BC certified outside BCMP =
**10 certified contexts total**). Core domain FROZEN (PROJECT_STATUS
`status: CORE_FROZEN`, phase 3).

## 4. ADR Matrix

| ADR | Title | Status | Date |
|---|---|---|---|
| ADR-025 | Shared Kernel API Freeze | APPROVED | 2026-07-31 |
| ADR-026 | Identity Bounded Context | APPROVED | 2026-07-31 |
| ADR-027 | Identity Tenant Strategy | APPROVED | 2026-08-01 |
| ADR-028 | Business Context Modernization Strategy | APPROVED | 2026-08-02 |
| ADR-029 | Enrollment Domain Extension Strategy | APPROVED | 2026-08-02 |
| ADR-030 | Group Domain Modernization Strategy | APPROVED | 2026-08-02 |
| ADR-031 | Program Domain Modernization Strategy | APPROVED | 2026-08-02 |
| ADR-032 | Attendance Domain Modernization Strategy | APPROVED | 2026-08-03 |
| ADR-033 | Admission Domain Modernization Strategy | APPROVED | 2026-08-03 |
| ADR-034 | Assessment Domain Modernization Strategy | APPROVED | 2026-08-03 |
| ADR-035 | Finance Domain Modernization Strategy | APPROVED → FROZEN | 2026-08-04 |
| ADR-036 | Subjects Domain Modernization Strategy | APPROVED → FROZEN | 2026-08-05 |

**12 APPROVED** (ADR-025…036); **9 BCMP-governing** (ADR-028…036).
Verified live: 12 files in `docs/architecture/adr/`, 12 rows in
`ADR_INDEX.md`, all APPROVED. ADR-036 row carries the appended correction
note (OpenAPI estimate 84 → empirical 85; frozen ADR untouched — history
preserved, BCMP-007B precedent).

## 5. Stage-7 History (verified from live git)

Every certification commit verified this session (`git log --reverse`):

| Sprint | feat commit | docs hash-record commit | Hash recorded matches |
|---|---|---|---|
| 007 Assessment | `9f1da97` | `862daf0` "record stage-7 commit hash (9f1da97)" | ✅ verified |
| 008 Finance | `2f55015` | `85cc9cb` "record stage-7 commit hash (2f55015)" | ✅ verified |
| 009 Subjects | `f682095` (41 files; +3,833/−309) | `d80d560` "record stage-7 commit hash (f682095)" (3 files; +14/−3) | ✅ verified |

HEAD = `d80d560` on `chore/tech-003-repository-hygiene`; working tree
clean except `graphify-out/` (untracked tool output — program rule).
Earlier sprints (001–006) have their stage-7 hashes recorded in the
PC-001 baseline and in PROJECT_STATUS rows (verified: `2ac7157`…`597cde0`).

## 6. Architecture Patterns

The **13 certified patterns** from PC-001 were re-executed by BCMP-008/009
with **no new pattern introduced outside approved ADRs** (verified in
008R/009R: D1 — NO ACL on both; zero anti-corruption layers invented):

| Pattern | BCMP-008 (Finance) | BCMP-009 (Subjects) |
|---|---|---|
| Tenant-by-construction | tenant_id on 3 tables; aggregate tenant mandatory | tenant_id mandatory; repo `_scoped()` |
| Repository pattern (ABC + SqlAlchemy) | ✅ FinancialContract/Invoice/Payment repos | ✅ SqlAlchemySubjectRepository |
| Version token | version server_default 1 ×3 | version server_default 1 |
| Optimistic locking | ConflictError → 409 | ConflictError → 409 (live PG verified) |
| Delete guard | payment-guarded cancel 409 | **deactivate-guard** 409 (non-terminal enrollments + any group) |
| Reference-only ownership | Enrollment anchor (one-contract-per-enrollment 409) | Enrollment + Group anchors (R-4) |
| Same-tenant validation | 404 parity probes | ownership probes 403/404; cross-tenant refs don't count |
| Zero-translation mapper | ✅ (school_id == tenant_id on PG) | ✅ (verified on live PG) |
| Commit-free repositories | ✅ | ✅ (UoW owns commit) |
| Post-commit events | 6-event catalog | 4-event catalog (0 subscribers verified) |
| Vocabulary freeze | billing/refund/credit rejected | course/curriculum/etc. rejected |
| Single writer | finance tables by finance stack only | subjects by subjects stack only (live grep re-verified) |
| Additive migration | `c9d4e5f6a7b8` | `d7a1b2c3e4f5` |

## 7. Cross-BC Contracts (re-verified live this session)

| Relationship | Contract | Live verification |
|---|---|---|
| Enrollment ↔ Finance | ADR-035 — reference-only anchor; one-contract-per-enrollment | `financial_contracts.enrollment_id` FK identity; zero finance writes outside finance island (grep: writers only in `infrastructure/persistence/finance/`) |
| Enrollment ↔ Subjects | ADR-036 R-4 — stored `subject_id` identity-only; no propagation | enrollments untouched by 009 (no diff); subjects BC never writes enrollments |
| Group ↔ Subjects | ADR-036 R-4 — live validation via **frozen legacy `SubjectRepository`** | live grep: `groups.py` + `group/handlers.py` + `group_service.py` import it (Group invariant-3); new subject stack imports zero legacy modules |
| Subjects ↔ schools | FK `school_id → schools.id`; tenant mirror | live PG: FK intact; `school_id == tenant_id` on every subject write |
| Program ↔ Level | level↔program pairing parity → 422 | unchanged (verified in 008/009 reference validators) |
| GroupPriceSet / refunds | ADR-030 R-7 / ADR-035 R-7 + C9 — **DEFERRED** | live grep: zero `GroupPriceSet`/refund references in `app/` |

**Single-writer discipline re-verified by live grep:** no module outside
the owning BC island performs INSERT/UPDATE on `subjects`,
`financial_contracts`, `invoices`, or `payments`.

## 8. Repository Standards

All 9 modernized BCs implement the shared `IReadRepository` contract +
domain ABC: **tenant-scoped** (`_scoped()`; unscoped writes refuse —
verified for subjects), **commit-free** (UoW owns commit), **conflict-safe**
(version-guarded UPDATE → ConflictError → 409 — live PG verified for
subjects: stale update raised ConflictError), **delete-guarded** (finance
payment guard; subjects deactivate guard — live PG verified: group ref →
CONFLICT, no half-apply), **zero-translation** (school_id == tenant_id
mirror on live PG), **single-writer** (grep-verified §7).

## 9. Migration Standards

| Principle | Live state (2026-08-05) |
|---|---|
| **Additive only** | `c9d4e5f6a7b8` + `d7a1b2c3e4f5` both additive — **live PG: 34 public tables / 11 enums, identical to PC-001** (no new tables/enums) |
| **Roundtrip verified** | 009: upgrade → backfill `tenant_id == school_id` → downgrade (columns+index dropped, data intact) → re-upgrade (backfill re-applied) on throwaway PG (009R evidence) |
| **Single head** | `d7a1b2c3e4f5` (single); dev DB `current == head`; chain `… b5f9d3e7c1a2 → c9d4e5f6a7b8 → d7a1b2c3e4f5` linear |
| **Version columns** | `version INTEGER NOT NULL server_default 1` on financial_contracts/invoices/payments + subjects (live PG verified) |
| **Tenant columns** | `tenant_id` NOT NULL, backfilled from `school_id` (ADR-027 mirror) — live verified (subjects backfill on throwaway DB; dev 0 rows) |
| **Delete guards** | guards at application layer → 409 (payment cancel, subject deactivation); DELETE routes absent (no DELETE in OpenAPI for finance/subjects) |
| **Greenfield enums** | `PgEnum(create_type=False)` — assesssment/admission/attendance statuses; **no new enums in 008/009** (contractstatus/invoicestatus/paymentmethod pre-existed; subjects has none) |

## 10. Quality Metrics (live values, re-run 2026-08-05)

| Metric | PC-001 (2026-08-04) | **PC-002 (live)** | Source |
|---|---|---|---|
| Certified BC count (BCMP) | 7 | **9** (…, Finance, Subjects) | PROJECT_STATUS + certification reports |
| Certified contexts total | 8 (+Identity) | **10** (+Identity) | PROJECT_STATUS phase comment |
| Approved ADRs | 10 (025–034) | **12 (025–036)** | ADR_INDEX + adr/ directory |
| pytest | 2,204 / 0 | **2,097 / 0** (293 warnings; = 2,020 + 77 exact) | live `pytest -q` |
| mypy | 591 files | **559 files** (591 → 540 at 008R after finance island retirement; +19 at 009R subjects stack) | live `mypy app` |
| OpenAPI | 75 paths | **85 paths / 117 methods** (2 subject paths, 8 finance, 0 billing) | live `app.openapi()` |
| Alembic head | `b5f9d3e7c1a2` | **`d7a1b2c3e4f5`** single; current == head | live `alembic heads/current` |
| ruff | app clean; tests 11-site baseline | app clean; tests 11-site baseline | live `ruff check` |
| compileall / configure_mappers | OK | **OK** (re-run) | live |
| PG tables / enums | 34 / 11 | **34 / 11** (unchanged — additive confirmed) | live psql |
| Runtime smoke | 200/200/401 | openapi/docs 200; subjects 401 (009R) | curl |

## 11. Vocabulary Governance

Frozen vocabulary re-probed live this session (source-only scans):

- **ADR-035 (Finance):** `billing`, `refund`, `payment_request`, `cash_session` — zero in `app/` outside finance docstrings stating retirement; `app/api/v1/billing.py` absent; 0 `/billing` in OpenAPI. **Compliant.**
- **ADR-036 (Subjects):** `course`, `curriculum`, `subject-category`, `discipline`, `module`, `subject-type` — zero in the subject stack except rejection docstrings; `subjects.delete` only in seed comments + docstrings (R-1); no DELETE route (405). **Compliant.**
- **ADR-034 (Assessment):** `skill_results`, `teacher_recommendation`, `unit_number` — absent from the assessment surface; `unit_number` hits are the **certified Teaching BC's** `lessons` column (ratified at BCMP-001, migration `9c4a7e2f6b10`; live PG column verified). **Compliant.**
- **Legacy billing imports:** zero (retired). **Legacy subject service:** deleted, zero importers. **Frozen readers:** legacy `SubjectRepository` used only by Group BC (ratified R-4).

## 12. Lessons Learned

PC-001's eight lessons all held across BCMP-008/009, with two additions:

1. Never implement before Discovery — 008/009 both hit STOP GATEs and required ADRs (035/036) before coding.
2. Never invent concepts — Finance rejected cash-session/ledger/refund machinery; Subjects rejected delete + status machines (ADR-035 R-1…R-9 / ADR-036 R-1…R-9).
3. No ACL without evidence — both new BCs are D1 (zero-translation), no anti-corruption layer.
4. Ratify before coding — deviations resolved inside ratified catalogs (OpenAPI 84→85 reconciliation documented, ADR frozen).
5. Certification restored only by PASS (OGR-001) — 008 chain: 008R PASS WITH FINDINGS → 008A → 008AR PASS; 009 chain: 009R PASS directly (clean chain, second in the program after 001/003).
6. Reviews are READ-ONLY and evidence-first — 009R re-ran every gate and the PG roundtrip on a throwaway DB; dev DB untouched.
7. Commit-per-sprint — two-commit pattern (feat + docs hash-record) now standard since 007; verified for 008/009.
8. Documentation is part of the artifact — OpenAPI estimate drift (ADR-036 §14 84 vs live 85) documented as INFO-2 with ADR_INDEX note, history preserved (007B precedent).
9. **Additive migrations keep the PG shape stable** — 34 tables / 11 enums across 008+009; checkpoint-level verification of table/enum counts catches accidental schema invention in one query.
10. **INFO-class items are the program's living list** — INFO-1 (dev-DB seed lag) carried from 008 into 009 (both sprints deferred the live seed re-run; deployment-time closure queued).

## 13. Deferred Items

| Item | Governing record | State |
|---|---|---|
| Refunds v1.1 (Finance) | ADR-035 C9 + ADR-022-N4 | DEFERRED — no production artifacts |
| GroupPriceSet | ADR-030 R-7 / ADR-035 R-7 | DEFERRED — 0 references live |
| Dormant Enrollment `AcademicYear` entity | ADR-036 R-8 | OUT OF SCOPE (recorded) |
| Identity legacy tables | ADR-036 R-9 | OUT OF SCOPE (ID program owns) |
| TECH-002 retained legacy current-user stack | BCMP-PC-001 §12 | pending (after Identity tenant-scoping) |
| Option-D surfaces `students` / `classes` / `academic_years` | ADR-028 | future BCMP Discovery candidates |
| **INFO-1: dev-DB permission seed** | 008/009 INFO | open — idempotent seed re-run queued at deployment (School Admin still holds `subjects.delete`; super_admin lacks subject codes — live verified) |

## 14. Roadmap

| Position | Item | State |
|---|---|---|
| Completed | BCMP-001 … BCMP-009 (9 certified BCs) | ✅ certified |
| **Next** | **BCMP-010 Phase 0 Discovery** — per ADR-028: remaining Option-D surfaces (`students`/`classes`/`academic_years`) or R-7 adjacent work (ADR-030 §2); READ-ONLY; STOP GATE if irreconcilable | queued |
| Deployment | INFO-1 seed closure (idempotent `seed_identity_roles` re-run) | queued |
| v1.1 | Finance refunds; GroupPriceSet | deferred (ADR-035/030) |

## 15. Program Health

- **Architecture stability:** core domain FROZEN; 10 certified contexts;
  single alembic head; single-writer discipline grep-verified; live gates
  green (2,097/0; ruff; mypy 559; OpenAPI 85/117); PG shape stable
  (34/11). Program state internally consistent: **ADR_INDEX = ADR files =
  live OpenAPI = 85 paths** (correction note appended to the ADR-036 row).
- **Open risks:** none blocking. INFO-1 (seed lag) is deployment-time,
  documented in 008/009 reports + PROJECT_STATUS next-items.
- **Technical debt (known, accepted):** retained legacy current-user
  stack (TECH-002); `graphify-out/` untracked tool output; BCMP-001/002
  bundled commits (pre-standard, recorded); 293 pre-existing pytest
  warnings (frozen baseline); 11-site ruff baseline in tests.
- **No speculative risks recorded** (risk control = Discovery STOP GATE
  per precedent).

## 16. Success Criteria

| Criterion | State |
|---|---|
| Nine Business Contexts certified | ✅ Teaching, Enrollment, Group, Program, Attendance, Admission, Assessment, **Finance, Subjects** |
| ADR-025 … ADR-036 active | ✅ 12 APPROVED (9 BCMP-governing, 028…036) |
| Execution Standard validated | ✅ all 9 sprints executed the full pipeline; OGR-001 exercised (008A→008AR); clean PASS chains (003R, 009R) |
| No new architecture outside ADRs | ✅ 13/13 patterns re-executed; no new patterns |
| Vocabulary freeze | ✅ live probes: billing/refund, course/curriculum/…, skill machinery — all absent |
| Program governance synchronized | ✅ PROJECT_STATUS / HANDOFF / CHANGELOG / ADR_INDEX current; this checkpoint registered |
| BCMP-010 ready | ✅ `next:` = BCMP-010 Phase 0 Discovery |

---

## Final Status

**BCMP Program Checkpoint 002 — APPROVED.**

Program baseline refreshed after BCMP-008 + BCMP-009 (9 certified BCs,
12 approved ADRs, gates green, single alembic head `d7a1b2c3e4f5`).
Program ready for **BCMP-010 Phase 0 Discovery**.
