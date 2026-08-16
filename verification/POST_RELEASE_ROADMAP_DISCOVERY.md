# POST-RELEASE ROADMAP DISCOVERY

## Next-Cycle Decision — READ ONLY (Board / Governance role)

- **Governance state:** PROJECT_STATUS **10.65.0** · HEAD `de9cd3a` · Constitution v1.0 FROZEN · pointer **POST-RELEASE ROADMAP DECISION REQUIRED**
- **Completed program (verified at this HEAD):** BCMP-009…012 CERTIFIED · TECH-003/004/005 CERTIFIED + STAGE-7 · Release Hardening / Deployment Closure CERTIFIED (18/18 PASS, 0 FAIL, 3 INFO) + STAGE-7
- **Mode:** zero mutations — no code/tests/schema/migrations/API/ADR/Constitution/register changes, no commits. Deliverable only: this document.

---

## SECTION 1 — CURRENT SYSTEM STATE (independently re-established)

| Item | Evidence (probed at HEAD `de9cd3a`, read-only) | State |
|---|---|---|
| Certified contexts | BCMP-001…012 CERTIFIED (12 BCMP BCs: Teaching, Enrollment, Group, Program, Attendance, Admission, Assessment, Finance, Subjects, Students, Academic Years, Classes) + Identity platform certified = **13** | COMPLETE |
| Identity platform | users/schools/roles/permissions live (probed PG); RBAC canonical **90** codes (super_admin 27 / School Admin 55 / Teacher 8); permission snapshot + claim authorization certified (TECH-003); provisioning certified (TECH-004) | COMPLETE |
| Legacy runtime status | `app/services/` contains **0 source files** (only stale `__pycache__/*.pyc` build artifacts); last live runtime (teachers) retired by TECH-004 | 0 LIVE |
| Orphan service status | 0-importer retirement candidates = **0** (TECH-005 swept the last 6; re-grepped: no remaining orphan services) | 0 |
| Frozen-reader inventory | 7 readers: `base`, `enrollment`, `group`, `level`, `program`, `student`, `subject` repositories (Section 3) | 7, all consumed |
| Alembic state | single head `a98ef970128f`, dev DB `current == head`, 14 migrations, zero pending (probed PG `alembic_version` 2026-08-10) | CLEAN |
| OpenAPI state | **85 paths / 114 methods** measured live (post-commit gate re-run 2026-08-10) | STABLE |
| Test state | full pytest **2,416 passed / 0 failed** (re-run on committed tree 2026-08-10; +8 seed-convergence tests) | GREEN |
| Deployment readiness | runbook `docs/operations/DEPLOYMENT_RUNBOOK.md`, env docs `docs/operations/ENVIRONMENT.md`, `.env.example` (placeholders), CI authoritative full-suite gate with PG 17 service (no continue-on-error), seed convergent/idempotent (byte-identical re-runs on throwaway PG), `/health` 200 | **READY** |
| Known deferred capabilities | Finance v1.1 refunds (ADR-035 C9 / ADR-022-N4), GroupPriceSet (ADR-030 R-7), teaching-advisor/current-user future work (TECH-002) — all ratified-in-ADR deferrals; Scheduling + Workflow dormant islands (never approved) (Section 5) | RECORDED |

Cross-checked against ARCHITECTURE_HISTORY.md (Future Milestones §353–372), BCMP Constitution, PROJECT_STATUS.yaml (59-row program history), HANDOFF.md, CHANGELOG.md, ADR_INDEX.md (15 APPROVED ADR-025…039 + ADR-038 §11 correction note present). No register modified.

## SECTION 2 — LEGACY / ARCHITECTURE AUDIT

| Surface | Classification | Evidence |
|---|---|---|
| `app/services/` | **A — empty (0 source files)** | only `__pycache__/*.pyc` remains; all service sources retired (BCMP-009…011, TECH-004, TECH-005) |
| `app/repositories/` (7 files) | **B — frozen readers** | each has live certified consumers (Section 3) |
| `app/api/v1/` (14 routers + identity package) | **A — production runtime** | all mounted: academic_years, admission, assessment, attendance, classes, enrollments, finance, groups, identity/, lessons, levels, programs, students, subjects, teachers |
| `app/domains/` — certified BCs (12 + identity + shared) | A production | 0 islands among them |
| `app/domains/scheduling/` (839 LOC) | **G — dormant island (0 consumers)** | grep: zero production importers; only shared framework-walk test (`tests/domains/shared/test_read_repository.py`); no `application/scheduling`, no `infrastructure/persistence/scheduling`, no router, no dedicated tests, no tables |
| `app/domains/workflow/` (1,647 LOC) | **G — dormant island (0 consumers)** | grep: zero production importers; only the shared framework-walk test; same missing layers/tables |
| `app/application/`, `app/infrastructure/persistence/` | A production (12 certified contexts + identity) | no scheduling/workflow layers exist |

**Expected: live legacy services = 0 → CONFIRMED. 0-importer retirement candidates = 0 → CONFIRMED.** Scheduling/workflow are NOT retirement candidates: inert ADR-028-deferred skeletons; removal would itself need an ADR and yields no production benefit (POST-TECH-005 Option 7 precedent).

## SECTION 3 — FROZEN READERS (all 7, none removed)

| Reader | Consumers | Purpose | Certified dependency | Retirement risk | BC redesign required to retire? |
|---|---|---|---|---|---|
| `base_repository` | all 6 other frozen readers | shared legacy read base | ADR-023 repository-first; TECH-005 kept | none (zero certified-code deps) | No |
| `enrollment_repository` | finance reference validator, admission/attendance probes | same-tenant Enrollment parity | ADR-029/BCMP-002 | conflict if removed before Finance v1.1 re-anchors | Finance v1.1 could eliminate; else No |
| `group_repository` | attendance reader/handlers | group parity probes | ADR-030/BCMP-003 | none | No |
| `level_repository` | legacy read parity (attendance/admission probes) | level snapshots | ADR-031/BCMP-004 | none | No |
| `program_repository` | admission/group handlers — same-tenant Program probes | Program identity anchors | BCMP-012 retained-by-note | none | No |
| `student_repository` | admission + assessment validators | student existence probes | ADR-037/BCMP-010 | none | No |
| `subject_repository` | group invariant-3 reader | subject refs | ADR-036/BCMP-009 | none | No |

All 7 are frozen, consumed, certified-adjacent — not debt. Retiring any requires its owning BC's Discovery/ADR.

## SECTION 4 — PLATFORM / RELEASE STATE (Release Hardening recheck)

| Claim | Verdict | Evidence at HEAD `de9cd3a` |
|---|---|---|
| RBAC canonical = 90 | PASS | super_admin 27 / School Admin 55 / Teacher 8; seed re-runs byte-identical |
| Seed convergence | PASS | throwaway PG: 93-row historical state → one run → exact 90; stale `students.delete` ×2 + `subjects.delete` ×1 pruned; `teachers.delete` preserved; dev DB still 93 (canonical 90 + 3 stale by policy — converges at deployment step) |
| Deployment runbook | present | `docs/operations/DEPLOYMENT_RUNBOOK.md` (env → DB → migration → seed → startup → health → rollback) |
| Environment docs | present | `docs/operations/ENVIRONMENT.md` + `backend/.env.example` (placeholders only) |
| CI authoritative gate | present | `.github/workflows/ci.yml`: PostgreSQL 17 service + throwaway env + `pytest tests/ -q --tb=short`, no continue-on-error |
| INFO-1 | RESOLVED | convergent/idempotent seed + runbook step; resolution recorded in registers 10.65.0 |
| Schema/API drift | NONE | alembic single head unchanged from baseline; OpenAPI 85/114 unchanged; zero migrations introduced |

**Release blockers remaining: 0.** PSR-001 residual items (Section 10) are INFO/OPTIONAL — not converted into artificial projects (per directive).
## SECTION 5 — DEFERRED BUSINESS CAPABILITIES

**A. Finance v1.1** — REFUNDS explicitly deferred in ratified ADR-035 ("cancellation → refund … **DEFERRED v1.1**"; "cash management, refunds requires its own Discovery + ADR", ADR-035 §89/§95) + ADR-022-N4 / C9 + ARCHITECTURE_HISTORY Future Milestones lists **refunds (ADR-035 C9 / ADR-022-N4)** as deferred-by-rating v1.1. Live anchors probed: `financial_contracts` / `invoices` / `payments` (0-row dev data; certified BCMP-008 surface; statuses contractstatus ×4, invoicestatus ×4, paymentmethod ×6). Deferred **ledger/cash-session machinery** was REJECTED as invented (C9) — not deferred; remains rejected unless a v1.1 Discovery surfaces production evidence.

**B. Scheduling / Timetable** — dormant island `app/domains/scheduling/` (839 LOC: entities holiday/room_replacement/schedule/session/teacher_replacement/time_slot + 7 events + policies + `ScheduleRepository` + domain service). Zero production consumers (grep), zero dedicated tests, zero live tables (probed PG: no schedule* table among 34 public), no application/infrastructure layers. Never approved — a frozen skeleton, not a deferral. Island-pattern risk (BCMP-001…005 precedent) applies if green-lit without re-anchoring. Anchor availability has improved since it was shelved (Section 7).

**C. Teacher BC** — TECH-004 retired the legacy runtime; legacy `teachers` table + `users` anchor remain (ID-008). Live surface: certified router (5 endpoints via `_TeacherAnchor`), Identity provisioning, seed family `teachers.view/create/update/delete` (super_admin + School Admin; view on Teacher). No FK consumers (probed PG: **FK→teachers = NONE**); Teaching BC snapshots `teacher_id`/`teacher_name` at lesson grain (`lessons` table has teacher_id/teacher_name/notes columns, no constraint); teachers carry no tenant_id/version. Residual documented gap: R-02/INFO-03 — DELETE removes teacher + anchor rows while the Identity principal survives; no deactivation concept exists.

**D. Universal Person** — rejected at BCMP-006 Discovery (fictional Person/Guardian duplicating real `students.guardian_name/guardian_phone/enrollment_date`; zero live artifacts; probed PG: no person/guardian tables). No new repository evidence changes this. Direction stands: rejected unless new evidence emerges — none does.

**E. Other** — Workflow island (1,647 LOC, 0 consumers, no tables — dormant skeleton); GroupPriceSet (ADR-030 R-7, deferred v1.1, Group-BC-owned); teaching-advisor/current-user stack future work (TECH-002 note, non-BC). No new capability discovered in the live repository beyond these.

**Officially-deferred business capabilities: 3 (refunds, GroupPriceSet, teaching-advisor work). Dormant skeletons never approved: 2 (Scheduling, Workflow).**

## SECTION 6 — BUSINESS VALUE (viable candidates)

| Candidate | Business value | User impact | Repo demand evidence | Arch readiness | Scope clarity | Dependency readiness | Migration risk | Tenant impact | Identity impact | Cert complexity |
|---|---|---|---|---|---|---|---|---|---|---|
| Finance v1.1 (refunds) | HIGH | HIGH (customer money; contract cancel + paid invoices) | deferred in frozen ADR-035; live certified parent tables; ARCHITECTURE_HISTORY future list | MEDIUM-HIGH (patterns frozen; additive tables) | MEDIUM-HIGH (refund lifecycle: partial/full, method reversal, invoice linkage) | HIGH (contracts/invoices/payments live; enrollment reader certified) | MEDIUM (additive, single head) | MEDIUM (new tables, tenant-by-construction) | NONE (finance.contract_view etc. exist) | MEDIUM |
| Scheduling BCMP | MEDIUM (edu-ERP core feature) | MEDIUM-HIGH (timetable ops) | NONE in repo (no tables, no consumers, no docs) | LOW-MEDIUM (anchors now modernized — classes/academic-years/groups/lessons; island itself unusable) | LOW (rooms/teacher assignments/constraints open) | LOW-MEDIUM (would key off classes/groups/academic-years/teachers anchors) | MEDIUM-HIGH (greenfield schema) | MEDIUM (new tables) | NONE | HIGH (largest scope) |
| Teacher BC | MEDIUM | LOW-MEDIUM (metadata lifecycle; no money) | residual INFO-03 + last tenant-less legacy table; no demand artifact | MEDIUM (surface certified; anchor exists) | MEDIUM-HIGH (tenant/version/deactivate) | MEDIUM (teaching snapshots unaffected) | LOW-MEDIUM | MEDIUM (add tenant to teachers) | MEDIUM (provisioning owner — principal survival semantics) | MEDIUM |
| Universal Person | LOW | LOW | prior rejection record; zero artifacts | LOW (greenfield identity redesign) | LOW (unratified concept) | LOW | HIGH | HIGH | HIGH | HIGH (rejected direction) |
| Platform stabilization | LOW (immediate) | LOW | 0 blockers; residual items INFO (Section 10) | HIGH | HIGH | HIGH | NONE | NONE | NONE | LOW (no scope) |

No invented business requirements; demand is judged strictly from repository/domain evidence.

## SECTION 7 — SCHEDULING RE-ANCHOR ANALYSIS (read-only)

| Question | Finding |
|---|---|
| Existing scheduling code | 839 LOC dormant island: invented time-slot/holiday/room-replacement/teacher-replacement entities, `ScheduleRepository`, generation policies — **no live counterpart** (BCMP-001…005 island pattern) |
| Consumers | 0 production; shared framework-walk test only (`test_read_repository.py`) |
| Models/tables | NONE — no schedule* table among 34 public (probed PG); no alembic migration ever created one |
| Dependencies | none at runtime; island references `teacher_id`/`group`/`class` concepts by string |
| Relation to Classes | classes modernized + certified (BCMP-012) → usable anchor (was legacy when island was shelved) |
| Relation to Groups | groups modernized + certified (BCMP-003) → usable anchor |
| Relation to Teachers | teachers table + certified anchor/API (TECH-004) → usable identity anchor; lessons snapshot teacher_id (no FK) |
| Relation to Academic Years | modernized + certified (BCMP-011) → usable anchor (close-guard semantics exist) |
| Tenant model | none in island; platform requires tenant-by-construction (ADR-027) — island is pre-tenant, unusable as-is |

**Verdict: NOT ready for Phase-0 as "re-anchor" (nothing to re-anchor — code is fiction); would be a GREENFIELD BC with a renamed island. Verdict: 2 — blocked by missing business anchors (no live timetable/session artifacts, no demand evidence) → remains deferred.** A Phase-0 Discovery could qualify it later, but there is no evidence-driven reason to spend the board's next cycle on a context with zero repository demand while an officially deferred, money-touching gap exists.

## SECTION 8 — FINANCE V1.1 ANALYSIS (read-only)

- **Explicitly deferred (ratified):** refunds (ADR-035 C9 / ADR-022-N4; §89 cancellation→refund, §95 own-Discovery+ADR required); ledger/cash-session machinery REJECTED (C9) — no live artifacts, remains rejected.
- **Prerequisites now satisfied:** release pipeline exists (runbook + CI full-suite gate + convergent seed — was the express blocker at the POST-TECH-005 decision); Finance BC itself certified and stable (BCMP-008/008AR, zero findings in latest certification; parent tables live; permission family seeded).
- **Architecture stability:** Accounts Receivable contract→invoice→payment with payment-guard and balance==0 rule is certified; nothing pending that alters it.
- **Refunds would require:** own Discovery + new ADR (ADR-035 §95 explicit) + additive tables (refund rows tied to invoices/payments; possibly method reversal semantics) — single-head migration chain preserved; ARB approval per Constitution §12.
- **Start shape:** BCMP Phase-0 Discovery (read-only): refund trigger mapping (contract cancel, invoice states), partial/full semantics, payment-method reversal evidence from live schema, decision matrix → ADR. NO implementation authorized by this decision.

## SECTION 9 — TEACHER ANALYSIS (read-only)

**TECH-004 retired the last live legacy RUNTIME (router re-pointed onto ORM anchors; service+repository retired).** The distinction:

- **Runtime retirement — DONE.** Certified contract, Identity provisioning, R-02 semantics preserved.
- **Teacher BC modernization — NOT done and NOT evidenced as urgent.** Remaining surface: legacy `teachers` table (no tenant_id/version/is_active), anchor users row, 5-endpoint certified surface. Genuine residual gap: **INFO-03 semantics (principal survives hard DELETE; no deactivation notion)** — an operational inconsistency, not a business crash: no money, no compliance driver, no FK consumers (probed PG), teaching lessons snapshot teacher strings by design (legacy-parity).

**Verdict: a real but LOW-MEDIUM capability gap; no repository demand artifact; would be a BCMP modernization sprint (Decision Matrix + ADR) — plausible second-cycle candidate, NOT the next milestone.** Do not recommend a Teacher BC merely because Teacher legacy code existed — the runtime is already gone.

## SECTION 10 — PLATFORM STABILIZATION (residual item classification)

| Item | Evidence | Classification |
|---|---|---|
| tests/ ruff 21-site baseline (9 F401/7 E741/2 E402/2 F811/1 E711) | pre-existing, frozen, documented in `backend/lint-baseline.md` | INFO (not a project) |
| CI Formatting/Lint steps pre-existing red | zero run history; independent of the authoritative full-suite gate (certification F-1) | INFO |
| Tooling pin drift (requirements ruff==0.16.1 vs certified 0.15.22; fastapi/uvicorn/pytest-cov) | tracked in `lint-baseline.md` §3 | OPTIONAL (governance decision at next tooling touchpoint) |
| Rate limiting on login | absent; mitigated by credential lockout (F-07) | OPTIONAL (gateway/app layer) |
| Observability (metrics/logging config) | `/health` present; no metrics endpoint; no structured logging config beyond defaults | OPTIONAL (release-adjacent, not a release blocker) |
| graphify-out / hygiene | graphify-out now gitignored; decision docs intentionally untracked | INFO (documented) |
| ADR_INDEX ADR-038 §11 note | already appended (2026-08-07) | DONE |
| `backend/file` (0 bytes) / `check_metadata` no-op / reference/ stale refs | cosmetic debt, frozen | OPTIONAL (pure-debt, single-line, no milestone) |

**BLOCKING: 0 · RELEASE BLOCKER: 0 · IMPORTANT: 0 · OPTIONAL: 5 · INFO: 3.** Nothing here justifies a dedicated stabilization milestone (directive: do not turn non-blocking INFO into artificial projects).

## SECTION 11 — V1 READINESS

**Classification: A — READY FOR NEW BUSINESS CAPABILITY.**

Evidence: legacy surface exhausted (0 services, 0 candidates); schema/migrations clean single-head; OpenAPI 85/114 stable; full suite 2,416/0; RBAC canonical 90 with convergent seeding; deployment runbook + env docs + authoritative CI gate in place; throwaway-PG release rehearsal executed (seed idempotency, migration roundtrip, startup/health smoke); 0 release blockers (Section 4), 0 platform blockers (Section 10). Not B (no required stabilization), not C (nothing left to retire), not D (no architectural blocker), not E (hardening complete and certified).

## SECTION 12 — RISK REGISTER

| ID | Finding | Evidence | Severity | Impact | Disposition |
|---|---|---|---|---|---|
| R-01 | Dormant scheduling/workflow islands (839 + 1,647 LOC) | zero consumers/tables; probe PG; framework-walk only | MEDIUM (conditional on Scheduling being selected) | green-light without Discovery → island-pattern repeat | require fresh Phase-0 Discovery + re-anchor; never reuse island code as-is |
| R-02 | Refund gap is live money risk | ADR-035 C9 deferral; contract cancel + paid invoice path | MEDIUM (business) | customer-money exposure grows with adoption | Finance v1.1 Discovery next cycle (this decision) |
| R-03 | Teachers DELETE semantics (principal survives) | INFO-03 / R-02 of TECH-004 | LOW | operational inconsistency, no crash | future Teacher BC modernization only; needs ADR |
| R-04 | Tooling pin drift | certified ruff 0.15.22 vs requirements 0.16.1 | LOW | CI lint/format noise; full-suite gate unaffected | governance decision at next tooling touchpoint (lint-baseline §3) |
| R-05 | Frozen readers misread as debt | 7 readers, all consumed | INFO | misdirected cleanup | retain; retiring needs owning-BC Discovery |
| R-06 | Rate limiting absent on login | grep 0; F-07 | LOW | brute force (mitigated by lockout) | optional gateway/app-layer work |
| R-07 | Observability metrics absent | main.py defaults; /health only | LOW | operational visibility | optional, next release hardening if board wants |
| R-08 | Finance v1.1 scope creep into REJECTED ledger machinery | C9 rejection record | MEDIUM (conditional) | reinventing cash-session/ledger | Discovery must re-verify production evidence before any ledger vocabulary |

**Blocking/High unconditional: 0. High conditional: 0 (R-01/R-08 conditional on selection paths being chosen).**

## SECTION 13 — CANDIDATE MATRIX

| Criterion | 1 Finance v1.1 Discovery | 2 Scheduling Phase-0 | 3 Teacher BC Discovery | 4 Universal Person | 5 Platform Stabilization |
|---|---|---|---|---|---|
| Business value | HIGH | MEDIUM | MEDIUM | LOW | LOW |
| Architectural readiness | MEDIUM-HIGH | LOW-MEDIUM | MEDIUM | LOW | HIGH |
| Scope clarity | MEDIUM-HIGH | LOW | MEDIUM-HIGH | LOW | HIGH (0 scope) |
| Production risk reduction | MEDIUM-HIGH (money) | LOW | LOW | LOW | LOW |
| Migration risk | MEDIUM | MEDIUM-HIGH | LOW-MEDIUM | HIGH | NONE |
| Tenant compatibility | MEDIUM (additive) | MEDIUM (greenfield) | MEDIUM (add tenant) | HIGH (redesign) | NONE |
| Identity dependency | LOW | NONE | MEDIUM | HIGH | NONE |
| Backward compatibility | HIGH care | N/A (greenfield) | HIGH care | HIGH risk | N/A |
| Certification complexity | MEDIUM | HIGH | MEDIUM | HIGH | LOW (no scope) |
| Constitution compliance (§12) | FULL (Discovery → ADR → ARB) | FULL | FULL | FULL | exempt (nothing to do) |
| Evidence weight | **frozen-ADR deferral + live parent tables + release prereq met** | no repo demand | INFO-03 only | rejected record, no new evidence | 0 blockers remaining |

## SECTION 14 — RECOMMENDATION

**NEXT MILESTONE = OPTION 1 — FINANCE V1.1: BCMP PHASE-0 DISCOVERY (refunds).**

Evidence chain (not convenience-based):

1. **It is the only business capability with a ratified deferral instrument**: ADR-035 (frozen legal instrument) §89/§95 + ADR-022-N4/C9 explicitly defer refunds to v1.1 and require "its own Discovery + ADR". ARCHITECTURE_HISTORY Future Milestones carries it as deferred-by-rating. It is the *official* next business item on record.
2. **The express prerequisite is now met**: the POST-TECH-005 decision deferred ALL business options until the release pipeline existed — Release Hardening delivered it (runbook, env docs, convergent seed, authoritative CI gate, INFO-1 resolved, 0 blockers). The conditional is discharged.
3. **The parent architecture is certified and stable**: BCMP-008 Accounts Receivable (contract→invoice→payment, payment-guard, balance==0) — refunds extend it additively; no redesign, single-head migrations, tenant-by-construction patterns frozen.
4. **Business severity is highest of all candidates**: money on cancellation of paid contracts (R-02) — only Finance v1.1 and Scheduling are real capability gaps; Scheduling has zero repository demand and HIGH complexity (R-01), Finance has maximal demand evidence (deferral + live parent tables).
5. **Scheduling is explicitly NOT selected**: island is fiction (no tables/consumers), scope LOW, certification HIGH, no demand artifact — Section 7 verdict "remains deferred".
6. **Teacher BC NOT selected**: runtime already retired; gap is INFO-03 operational semantics, LOW-MEDIUM value, no demand artifact (Section 9).
7. **Universal Person NOT selected**: rejected direction with no new evidence (Section 5D).
8. **Stabilization NOT selected**: nothing qualifies above OPTIONAL/INFO; a "cleanup sprint" default is prohibited by directive (Section 10).

## SECTION 15 — GOVERNANCE VEHICLE

Vehicle candidates: A TECH sprint · B BCMP Phase-0 Discovery · C ADR + ARB · D Release/Hardening · E No immediate implementation. **Selected: B — BCMP Phase-0 Discovery** (the capability is a certified-context extension, not a tech sprint; not a new-ADR-only act — Discovery precedes the ADR; not a hardening cycle; not "nothing").

**B — BCMP Phase-0 Discovery** (Constitution §12: Decision Matrix → ADR → ARB approval before implementation; ADR-035 §95 mandates its own Discovery + ADR; ADR-041 would be the natural ratification instrument once Discovery completes — NOT authorized by this decision).

- Phase-0 scope (read-only): refund trigger map (contract cancel, invoice statuses), partial/full semantics, payment-method reversal evidence, additive table shape vs ledger rejection guard (R-08), OpenAPI/seed/certification checklist — per BCMP Constitution Discovery discipline.
- No implementation, no schema, no ADR, no master-data changes in this phase.
- Registers are NOT modified by this decision (per directive); any Board/ARB record is a separate governance act.

## SECTION 16 — GO / STOP

**DECISION: GO** — authorizes ONLY the selected next milestone's planning phase: **Finance v1.1 BCMP Phase-0 Discovery (refunds)**.

- It does NOT authorize implementation, schema, ADR, or BCMP-013 Scheduling.
- Scheduling / Teacher BC / Universal Person / Workflow remain NOT authorized.
- Following the Discovery, the standard chain applies: Decision Matrix → ADR (ARB approval) → implementation authorization — each a separate decision.

---

# FINAL OUTPUT

POST-RELEASE ROADMAP DISCOVERY

Certified contexts: 13 (12 BCMP BCs 001–012 + Identity)
Live legacy services: 0
0-importer candidates: 0
Frozen readers: 7
Release blockers: 0
Deferred business capabilities: 3 official (refunds, GroupPriceSet, teaching-advisor work) + 2 dormant skeletons never approved (Scheduling, Workflow)
Platform blockers: 0

Recommended NEXT MILESTONE: **Finance v1.1 — BCMP Phase-0 Discovery (refunds)**

Governance vehicle: **BCMP Phase-0 Discovery** (Decision Matrix → ADR → ARB per Constitution §12)

Decision: **GO**

Final Verdict:

✓ **POST-RELEASE ROADMAP DISCOVERY COMPLETE**

Nothing implemented.
Nothing authorized beyond the selected next planning/discovery phase (Finance v1.1 Phase-0 Discovery).
BCMP-013 Scheduling remains NOT authorized.
