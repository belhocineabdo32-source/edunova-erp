# BCMP-PROGRAM-001 — Business Context Modernization Program Review

| | |
|---|---|
| **Program** | Business Context Modernization |
| **Sprint** | BCMP-PROGRAM-001 — Program Governance Review |
| **Type** | Governance Review — **READ ONLY** (no code, schema, migration, or API modified; docs updated only per "update program governance if needed") |
| **Architecture baseline** | LOCKED |
| **Prerequisites** | ADR-028 ✅ · ADR-029 ✅ · BCMP-001 CERTIFIED ✅ · BCMP-001R PASS ✅ · BCMP-002 CERTIFIED ✅ |
| **Method** | Comparative analysis of both sprints against live repository evidence (reports re-read, code/migrations/routers/tests compared, gates re-verified, git state inspected) |
| **Date** | 2026-08-02 |

---

## 1. Executive Summary

**DECISION: ✅ PASS WITH RECOMMENDATIONS**

The BCMP program is **healthy and producing a repeatable modernization process**. Two sprints executed in one day against the same 13-criterion exit framework (ADR-028 §14):

| Sprint | Type | Result | Scale |
|---|---|---|---|
| BCMP-001 (Teaching) | B greenfield | CERTIFIED 13/13 + **BCMP-001R independent review PASS** (22 live-evidence items, 12 review matrices) | migration `9c4a7e2f6b10`; +17 tests; 2,403 total; 57 OpenAPI paths |
| BCMP-002 (Enrollment) | B+C strangler (ADR-029 domain-extension prerequisite) | CERTIFIED 13/13 | migration `d3e8b5f1a902`; +94 tests; 2,489 total; 60 OpenAPI paths; live-PG smoke (11 checks) |

**What the program proved:**

1. **The STOP GATE works.** BCMP-001 Discovery (Phase 0, read-only) caught the Enrollment shared-table irreconcilability (R-1…R-5) *before a single line of code*: unfillable NOT NULL `subject_id`/`program_id`, 5 unmappable statuses, missing pause/resume/assign-group commands, GroupAssignment not persisted. The program descoped (Option Z → Teaching), ratified a domain-extension ADR (Option X → ADR-029), and BCMP-002 then executed the same catalog without a single fabrication — every Discovery-predicted conflict was real and was resolved by the ratified ADR, not by invention.
2. **Both ADR-028 options are now proven end-to-end.** Option B (greenfield: Teaching) — additive migration, tenant-scoped repo, permission-gated API, zero legacy entanglement. Option D (hybrid: Enrollment) — additive domain extension bounded by ADR, additive-only schema on a live legacy table, mapper-confined ACL, legacy model/repo retained for frozen-BC consumers, live Postgres parity verified.
3. **The 13-criteria certification framework is consistently applied** (both reports use the same evidence-table format and reproducible commands).
4. **Two governance gaps** (non-blocking, actionable): (a) BCMP-002 was self-certified — **BCMP-002R independent review is outstanding**; (b) BCMP-002 had **no standalone Discovery report** (recon was informal). Plus a process observation: the program delivers as an **uncommitted working tree (60 files)** — commit-per-sprint discipline is missing.

Recommendations (R-1…R-8, §9) are all process/governance-level; none require code or schema change. **BCMP-003 is UNBLOCKED.**

---

## 2. Review 1 — Program Health

| Dimension | Assessment | Evidence |
|---|---|---|
| **Schedule** | ✅ Healthy. 2 sprints + 1 architecture-decision cycle (STOP GATE → ADR-029) executed in one day; the ADR cycle absorbed the discovery risk before implementation. BCMP-002 re-used BCMP-001's hardened stack (tenant scoping, UoW, error mapping, probe pattern) with zero pattern rework. | reports timeline 2026-08-02; ADR-029 APPROVED before BCMP-002 impl |
| **Risk** | ✅ Risk exposure correctly concentrated in Phase 0: the 2 CRITICAL risks (R-1 schema, R-2 lifecycle) were identified and retired *before* implementation. BCMP-002 execution encountered 2 new technical discoveries (PG enum stores NAMES; PG 12+ `ADD VALUE` transaction restriction) — both resolved within the ratified catalog, zero scope deviation. | BCMP-001_DISCOVERY_REPORT §1/§2/§7; BCMP-002_IMPLEMENTATION_REPORT §0 |
| **Architecture** | ✅ Option D hybrid validated twice. Greenfield (B) clean; B+C with a domain-extension prerequisite works and stays within ADR-021 bounded exception (0 files under `app/domains/shared/` in both sprints). | BCMP-001R §10; BCMP-002 cert criterion 2 |
| **Governance** | ✅ ADR chain operated exactly as designed: ADR-028 → Discovery STOP GATE → Amendment A1 (descope) + ADR-029 (extension) → BCMP-002. Exit criteria enforced twice (13/13). ⚠️ Independent review applied only once (BCMP-001R; BCMP-002R outstanding). | BCMP-001R; BCMP-002_CERTIFICATION_REPORT |
| **Delivery** | ✅ Reports complete and reproducible (evidence tables cite commands); docs version-aligned (10.28.0 → 10.29.0 → 10.30.0). ⚠️ Working tree: **60 files uncommitted** across both sprints — commit-per-sprint discipline missing (last commit `f7161de` = ID-008A). | `git log`; `git status` |

## 3. Review 2 — Reusable Patterns (→ mandatory, see §10)

| # | Pattern | First proven | Repeated in | Rule |
|---|---|---|---|---|
| P1 | **Phase-0 Discovery with 7 matrices** (Schema / Lifecycle / API / Repository / Data Mapping / Tenant / Risk) + STOP GATE rule ("no Phase 1 if any CRITICAL") | BCMP-001 | — (BCMP-002 informal) | **MANDATORY** for every BCMP |
| P2 | **Additive-only migration** with NOT NULL + `server_default`, columns → backfill → indexes order, downgrade always defined | BCMP-002 | BCMP-001 (create-table variant) | **MANDATORY** (ADR-028) |
| P3 | **Tenant-scoped repository**: `_scoped` on every query; unscoped `add`/`remove` refused; boolean-only unscoped existence probe for F4 403-vs-404; **no commit/rollback in repo (UoW only)** | BCMP-001 | BCMP-002 | **MANDATORY** (ADR-028 §9) |
| P4 | **Optimistic locking**: `UPDATE … WHERE version = base` → `ConflictError` → 409; `ConcurrencyToken` via `object.__setattr__` on read | BCMP-001 | BCMP-002 | **MANDATORY** |
| P5 | **Mapper-only ACL**: all status/reference translation confined to the persistence mapper; zero translation in `app/domains/` | BCMP-002 | — | **MANDATORY** (ADR-028 §2/§6) |
| P6 | **Dual enforcement of invariants**: application check + partial unique index (open-enrollment rule) | BCMP-002 | — | **MANDATORY** for uniqueness invariants on legacy tables |
| P7 | **Legacy-consumer parity tests**: legacy ORM reads DDD-written rows (and vice versa) — the exact frozen-BC reader path | BCMP-002 | — | **MANDATORY** for B+C sprints |
| P8 | **Zero-consumer audit before legacy removal** (grep-based, documented; remove only what nothing imports; retain what frozen BCs consume) | BCMP-002 | — | **MANDATORY** |
| P9 | **Permission-gated router**: `require_permission` on every endpoint + `get_current_tenant` + `_probe_owned` + error-mapping table (404/409/422/400) + legacy alias fields in responses | BCMP-001 | BCMP-002 | **MANDATORY** |
| P10 | **13-criteria certification evidence table** with reproducible commands (ADR-028 §14) | BCMP-001 | BCMP-002 | **MANDATORY** |
| P11 | **Migration roundtrip** (upgrade → downgrade -1 → re-upgrade on throwaway DB, full chain) + live-PG smoke for B+C | BCMP-001 | BCMP-002 | **MANDATORY** (live-PG for B+C) |

## 4. Review 3 — Discovery (Phase 0)

**Did the STOP GATE work? YES — decisively.** The BCMP-001 Discovery triggered STOP on the original Enrollment sprint with 3 CRITICAL + 2 HIGH risks (R-1…R-5). BCMP-002 execution later confirmed every prediction: the production table really was unfillable (NOT NULL refs absent from the aggregate), the lifecycle really was irreconcilable (5 unmappable states), the API contract really was unservable, the business rules really were absent, and GroupAssignment really was unpersisted. **The gate saved the program from a fabrication-driven implementation.**

**Was Discovery sufficient?** For BCMP-001 (as template) — yes: 7 matrices, all evidence source-referenced, read-only discipline held (repo clean at `f7161de` after discovery). For BCMP-002 — **no standalone Discovery report was produced** (recon was informal; the ADR-029 catalog was adopted directly). The gap is masked by the fact that BCMP-001's Discovery *was* the Enrollment discovery; future BCMPs (003/005) have no such mask.

**Can Discovery be improved?** Yes — extend the template with three matrices:
- **D1 ACL-requirement matrix** — per shared table: which fields diverge, who translates, where the translation lives (mapper/app/infra) → forces the ACL decision in Phase 0 (BCMP-002's ACL design emerged during implementation).
- **D2 Writer/consumer inventory** — per table: which modules write, which read (incl. frozen BCs). Would have made the attendance/billing retention decision explicit at Phase 0 instead of mid-sprint.
- **D3 Test-substrate parity statement** — what sqlite cannot exercise (PG native enum, partial-index predicates) and how the gap will be covered (live-PG smoke). BCMP-002 discovered the sqlite/PG divergence mid-sprint.

## 5. Review 4 — Migration (comparison + template)

| Aspect | BCMP-001 `9c4a7e2f6b10` | BCMP-002 `d3e8b5f1a902` |
|---|---|---|
| Nature | greenfield create table | additive on legacy `enrollments` + `enrollment_group_assignments` |
| Table | `lessons` (25 cols, 3 indexes) | +4 cols, +2 tenant indexes, +1 partial unique index |
| Enum | n/a | PG native `enrollmentstatus` +4 members (NAME tokens, `autocommit_block` for PG 12+ restriction, dialect-guarded) |
| Backfill | n/a | `tenant_id = school_id` (ADR-027 1:1); ega via correlated subquery (sqlite-safe) |
| Server defaults | `version` DEFAULT '1'; tenant app-enforced | `tenant_id`/`version`/`level_code`/`level_name` DEFAULTs |
| Dialect handling | — | `postgresql_where` + `sqlite_where` on partial index; PG-only enum block |
| Downgrade | drop table | drop columns/indexes; **enum members retained** (PG<16 limitation, documented) |
| Verification | roundtrip (sqlite chain) + dev-PG apply + info_schema | roundtrip (full 4-revision chain) + dev-PG apply + info_schema + 11-check live smoke |

**Migration template (10 steps, mandatory):**
1. Additive-only: no drops, no renames, no rewrites (ADR-028); greenfield exceptions only for genuinely new tables.
2. Every new NOT NULL column gets a `server_default` (empty string or '1').
3. Order: add columns → backfill → create indexes.
4. Backfills must be dialect-safe (correlated subqueries, no UPDATE aliases — sqlite).
5. PG-only operations (enum) behind `context.get_bind().dialect.name` guard, with `autocommit_block()` and `IF NOT EXISTS`.
6. Partial index predicates get **both** `postgresql_where` and `sqlite_where` kwargs (tests must run on sqlite).
7. Downgrade always defined; PG<16 enum-member retention documented as limitation (not silently ignored).
8. Roundtrip on throwaway DB: full chain `upgrade head` → `downgrade -1` → `upgrade head`; single head, zero orphans.
9. Apply to dev Postgres; inspect via information_schema (columns + indexes).
10. For B+C: live-PG smoke of the affected tables (DDD→legacy and legacy→DDD read paths).

## 6. Review 5 — ACL rules

**When ACL is REQUIRED** (Option C):
- The BC shares a table name/rows with a legacy stack that must keep working (B+C strangler), **and**
- Semantics diverge: status vocabulary (BCMP-002: DRAFT→PENDING, GRADUATED→COMPLETED per §7.4), reference naming (`current_group_id`↔`group_id`), or validation rules differ between stacks.
- Legacy consumers that cannot be migrated in the same sprint (frozen BCs — attendance/billing read `EnrollmentStatus`/`current_group_id`/legacy repo).

**When ACL is UNNECESSARY** (Option B):
- Greenfield BC with no legacy counterpart (BCMP-001: zero ACL — identity translation only).

**Rules (documented, mandatory):**
1. ACL lives **only** in infrastructure/mapper/application adapters — never in `app/domains/` (both sprints: 0 files under `app/domains/` for B; ADR-ratified changes only for B+C).
2. ACL **translates; it never fabricates** (the R-1 lesson: unfillable fields are a STOP, not an ACL problem).
3. Every translation is a documented equivalence table (ADR-029 §7.4); defensive legacy-token entries allowed.
4. ACL lifetime = lifetime of legacy consumers. Residual ACL is removed after cut-over when zero legacy consumers remain; otherwise it is retained and re-audited per sprint (BCMP-002 retains it — attendance/billing still read legacy columns).
5. When a legacy consumer's read semantics constrain storage vocabulary, the vocabulary is a **frozen contract** — changing it requires a new ADR (see RR-2).

## 7. Review 6 — Quality gates

Current gates (both sprints): pytest full suite · ruff `app/` · mypy · compileall · configure_mappers · alembic single head (+current) · migration roundtrip · OpenAPI inventory · live-PG smoke · docs version alignment.

| Gate | Assessment | Strengthen? |
|---|---|---|
| Regression (full suite) | 2,403 → 2,489, zero failures; count arithmetic documented (baseline − removed + new) | ✅ make the arithmetic explicit in every report (G5) |
| ruff `app/` | clean both sprints | ⚠️ add a **baselined** `tests/` statement (F-06 pre-existing findings are real and must be tracked, not silently skipped) (G6) |
| mypy | 695 files clean both sprints | — |
| compileall / configure_mappers | OK both sprints | — |
| alembic | single head; BCMP-001R verified head AND current | ✅ standardize head + current (G7) |
| Migration roundtrip | both sprints (throwaway DB) | — |
| OpenAPI inventory | 48 → 57 → 60 paths, deltas enumerated | ✅ make delta enumeration mandatory (G4) |
| Live-PG smoke | BCMP-002: 11 checks (legacy reads, partial-index UniqueViolation, stale-write) | ✅ **mandatory for all B+C sprints** (G2); greenfield keeps it optional-but-recommended |
| Domain-freeze check | BCMP-001R verified `git diff` 0 files under `app/domains/`; BCMP-002 changed only ADR-ratified domain files | ✅ add as explicit gate line in every report (G1) |
| Untracked inventory | BCMP-001R only | ✅ standardize (G3) |
| Seed idempotency | BCMP-001 added `teaching.*` codes | ✅ add gate when permission codes change (G8) |

## 8. Review 7 — Certification consistency

| Dimension | BCMP-001 | BCMP-002 |
|---|---|---|
| Criteria table (13, ADR-028 §14) | ✅ evidence table, reproducible commands | ✅ same format |
| Evidence quality | ✅ live re-verification by BCMP-001R (22 items) | ✅ executed gates + live-PG smoke cited; self-verified |
| Documentation quality | ✅ Implementation + Certification + Discovery + R review (4 artifacts) | ✅ Implementation + Certification (2 artifacts); **no Discovery, no R review** |
| Independence | ✅ BCMP-001R (separate read-only review, "no reports trusted") | ⚠️ **self-certified by implementer** |

**Assessment:** the criteria framework is applied consistently; the *independence layer* is inconsistent. BCMP-002's evidence is credible (gates re-run, PG smoke executed) but was not independently re-verified. For a B+C strangler touching a live production table, independent verification is higher-value than for a greenfield — the current policy has it backwards.

**Recommendation:** schedule **BCMP-002R** (same 12-review template as BCMP-001R) before BCMP-003; make independent review **mandatory for B+C sprints**, optional for greenfield B.

## 9. Review 8 — Risk register

**Known (carried from PSR-001/BCI-001):**

| ID | Risk | Status |
|---|---|---|
| F-01 | BCs not on runtime path | **PARTIALLY RESOLVED** — teaching + enrollment now runtime; remaining legacy islands: students/classes/subjects/academic_years (ADR-028 legacy-ratified) |
| F-02 | Duplicate `academic/group/` island (13 files, 0 consumers) | OPEN — **resolve before/with BCMP-003** (same aggregate domain) |
| F-03 | Dangling `reference/` doc references | OPEN (low) |
| F-04 | Tracked zero-byte `backend/file` | OPEN (low) |
| F-05 | `check_metadata.py` no-op | OPEN (low) |
| F-06 | Pre-existing test-file lint findings (RUF012/015/059 in 4 files) | OPEN (low) — must be baselined in future gate statements |

**Recurring BCMP risks (new):**

| ID | Severity | Risk | Mitigation |
|---|---|---|---|
| RR-1 | MEDIUM | PG-only enum/type operations create sqlite test gaps | dialect guards + live-PG smoke mandatory (G2) |
| RR-2 | HIGH | Frozen-BC consumers read shared tables (attendance/billing → `enrollments`) — any future vocabulary change breaks them | storage vocabulary = frozen contract; parity tests are the guard; vocabulary change requires new ADR |
| RR-3 | MEDIUM | Single-writer rule during parallel window (`version` must not be bumped by legacy writers) | writer inventory in Discovery (D2); audit before cut-over; BCMP-002 retired its legacy writers |
| RR-4 | MEDIUM | Self-certification bias in B+C sprints | mandatory independent review (R-2) |
| RR-5 | MEDIUM | Uncommitted working-tree accumulation (currently 60 files across 2 sprints) | commit-per-sprint policy (R-6); single-commit granularity documented |
| RR-6 | LOW | sqlite/PG divergence (partial-index predicates, enum labels) | both-dialect kwargs + PG smoke (already executed in BCMP-002) |
| RR-7 | LOW | Single-implementer knowledge concentration | BCMP-001R review template + HANDOFF updates per sprint |
| RR-8 | LOW | Domain creep in B+C sprints (un-ADR'd domain changes) | ADR-029 bounded-exception precedent; domain changes only via ratified ADR |
| RR-9 | MEDIUM | BCMP-003 generic PUT/DELETE ACL complexity; `enrollment_group_assignments.group_id` FK depends on `groups` table identity | BCMP-003 Discovery must include D1/D2 matrices; keep `groups.id`/name stable; F-02 resolution first |
| RR-10 | MEDIUM | BCMP-005 attendance couples enrollment + teaching + billing data | order after BCMP-002/003/004; reuse P7 parity suite; D3 test-substrate statement |

## 10. Review 9 — Roadmap

| Sprint | Type | Dependencies | Risk | Recommended order |
|---|---|---|---|---|
| **BCMP-003 Group** | B+C | patterns P1–P11 (ready); **F-02 island resolution**; `groups` table identity stability (FK from `enrollment_group_assignments`) | MEDIUM — generic PUT/DELETE ACL (ADR-028 flagged); duplicate aggregate must not confuse the sprint | **NEXT — UNBLOCKED** ✅ |
| **BCMP-004 Program** | B greenfield | none | LOW | after BCMP-003 |
| **BCMP-005 Attendance** | B+C | BCMP-002 ✅ (enrollment vocabulary frozen), BCMP-001 ✅ (lesson refs), BCMP-003 (group refs), billing patterns | MEDIUM-HIGH — couples 3 BCs' data; legacy `EnrollmentStatus` reads (RR-2/RR-10) | after BCMP-003 + BCMP-004 |

**Blockers:** none for BCMP-003. Prerequisites for BCMP-005: RR-2 parity guard in place (✅ via `test_enrollment_parity.py`), BCMP-003 complete (group references), independent reviews for B+C (R-2).

## 11. Recommendations

| # | Priority | Recommendation | Owner |
|---|---|---|---|
| R-1 | HIGH | Run **BCMP-002R** independent review (BCMP-001R template) before BCMP-003 implementation | governance |
| R-2 | HIGH | Mandate independent read-only review for all **B+C** sprints; optional for greenfield B | program policy |
| R-3 | HIGH | Make Phase-0 Discovery a mandatory deliverable per BCMP with 7 matrices + D1 (ACL requirement), D2 (writer/consumer inventory), D3 (test-substrate parity) | program policy |
| R-4 | MEDIUM | Add quality gates G1 (domain-freeze diff line), G2 (live-PG mandatory for B+C), G3 (untracked inventory), G4 (OpenAPI delta), G5 (test arithmetic), G6 (F-06 baseline), G7 (alembic head+current), G8 (seed idempotency) | program policy |
| R-5 | MEDIUM | Freeze storage vocabulary of tables with frozen-BC readers; changes require a new ADR (RR-2) | governance |
| R-6 | MEDIUM | Commit-per-sprint: each BCMP ships as ≥1 commit before the next sprint starts (current 60-file tree must be committed at once with BCMP-001+002+PROGRAM-001) | delivery |
| R-7 | LOW | Resolve F-02 island before/with BCMP-003; baseline F-06 in gate statements | backlog |
| R-8 | LOW | Reuse BCMP-001R's 12-review template as the standard independent-review checklist | governance |

## 12. Updated BCMP Guidance (governance consolidated)

1. **Phase 0 (Discovery, READ-ONLY, mandatory):** 7 matrices + D1/D2/D3; STOP GATE on any CRITICAL (R-1-style fabrication = STOP, never ACL); writer/consumer inventory drives ACL and retention decisions.
2. **Domain changes:** only via ratified ADR (ADR-029 bounded-exception precedent); B sprints touch zero domain files.
3. **Schema:** additive-only (template §5); both-dialect kwargs; roundtrip + live-PG for B+C.
4. **ACL:** mapper-only, translation-not-fabrication, documented equivalences, lifetime = legacy-consumer lifetime (§6).
5. **Repositories:** tenant-scoped everywhere, unscoped writes refused, boolean-only unscoped probe, version-guarded updates, no commit in repo (§3 P3/P4).
6. **Invariants:** application check + partial unique index (P6).
7. **API:** permission-gated every endpoint, ownership probe 403/404, legacy alias fields during strangler window, error-mapping table (P9).
8. **Legacy removal:** zero-consumer audit documented; frozen-BC consumers retained (P8).
9. **Tests:** parity suite mandatory for B+C (P7); test-count arithmetic in reports.
10. **Gates:** G1–G8 (§7) printed in every report.
11. **Certification:** 13/13 evidence table (ADR-028 §14); independent review mandatory for B+C (R-2).
12. **Delivery:** commit-per-sprint (R-6); docs version-aligned in the same sprint; risk register refreshed per sprint (RR-1…RR-10).

---

## 13. Success Criteria

| Criterion | Status |
|---|---|
| Program reviewed (9 reviews) | ✅ |
| Reusable patterns documented (P1–P11) | ✅ |
| Governance validated | ✅ (PASS WITH RECOMMENDATIONS; 8 recommendations, none blocking) |
| Risks updated (6 carried + 10 recurring/new) | ✅ |
| **BCMP-003 unblocked** | ✅ — patterns certified, prerequisites satisfied, F-02 flagged as first work item |

---

## 14. Final Status

**BCMP-PROGRAM-001 — COMPLETE. Program Governance Reviewed. DECISION: PASS WITH RECOMMENDATIONS.**

*Read-only with respect to code, schema, migrations, and APIs. The only modifications are this report and governance/doc records (PROJECT_STATUS.yaml, CHANGELOG.md, HANDOFF.md) reflecting the review outcome.*
