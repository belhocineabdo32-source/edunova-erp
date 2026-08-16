# POST-BCMP-015 ROADMAP DISCOVERY

**Act type:** READ-ONLY governance / discovery
**Authoritative baseline HEAD:** `fbc6dde`
**Commit chain:** `fbc6dde` ← `c2bfa93` ← `a7672b6`
**BCMP-015 status:** IMPLEMENTED + CERTIFIED + STAGE-7 COMPLETE (30/30 PASS, 0 FAIL, 0 BLOCKING)
**ADR-041:** FROZEN · **ADR-040:** FROZEN · **BCMP-013 Scheduling:** NOT AUTHORIZED
**Read-only guarantee:** No code/tests/schema/migrations/API/seed/CI/registers/ADRs/Constitution modified. No commits created. Only this report is newly created.

---

## 1. Executive summary

BCMP-015 Teacher Domain Modernization is the final business capability on the current
roadmap that had documented demand. It is now **IMPLEMENTED + CERTIFIED + STAGE-7 COMPLETE**,
and the platform is in a fully certified, frozen state: 14 certified surfaces
(12 BCMP bounded contexts + Identity + Finance v1.1), single Alembic head
`c2a3b4c5d6e7`, 89 OpenAPI paths / 117 operations, legacy `app/services/` fully retired,
and only frozen reader repositories retained byte-for-byte under ADR-021/025.

Every candidate next capability was audited for evidence of demand, governance instrument,
implementation surface, and architecture readiness. **No candidate has evidence that
justifies a new Phase-0 Discovery.** All are either explicitly NOT AUTHORIZED
(Scheduling/BCMP-013, Universal Person, Workflow island) or DEFERRED behind an existing
governance instrument (GroupPriceSet ADR-030 R-7, Finance v1.2 ADR-040 §17/18, C8 price
snapshot ADR-022 C8/N8, teaching-advisor non-BC note). Platform/hardening gaps documented
in the registers are OPTIONAL/INFO only (0 BLOCKING).

**Outcome:** HOLD. No business capability is evidenced to warrant the next milestone. No
BCMP number (including BCMP-016) is assigned by this report. Only OPTIONAL hardening hygiene
remains. Authorization for any future capability must come from a fresh Constitution §12
Decision Matrix + ADR + ARB approval.

---

## 2. Baseline / HEAD

- **HEAD (before discovery):** `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` = `fbc6dde`
- **HEAD (after discovery):** `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` = `fbc6dde` (unchanged)
- **Commits since baseline `a7672b6`:** 2 (`c2bfa93` feat, `fbc6dde` docs) — exactly the mandated chain
- **Tracked modifications:** 0 (`git diff` empty, `git diff --name-status` empty)
- **Schema/migration/API changes:** 0
- **Register changes:** 0 · **ADR changes:** 0 · **Constitution changes:** 0
- **Untracked before:** decision instruments (ADR-040/041 + verification reviews) — pre-existing, intentionally untracked per BCMP-012R INFO-03
- **Untracked after:** + `verification/POST_BCMP015_ROADMAP_DISCOVERY.md` (this report only)
- **Version / platform:** v10.70.0, CORE_FROZEN, BCMP Constitution v1.0 FROZEN

---

## 3. Certified milestone state

| ID | Scope | Status | Governing ADR (FROZEN) | Evidence |
|----|-------|--------|------------------------|----------|
| BCMP-001 | Teaching / `lessons` (greenfield) | CERTIFIED | ADR-028 + A1 | `ARCHITECTURE_HISTORY.md:201`; `ADR_INDEX.md:153` |
| BCMP-002 | Enrollment (B+C) | CERTIFIED 13/13 | ADR-029 | `ADR_INDEX.md:64` |
| BCMP-003 | Group (B+C) | CERTIFIED | ADR-030 | `ADR_INDEX.md:68` |
| BCMP-004 | Program (B, reference domain) | CERTIFIED | Reference Domain | `ARCHITECTURE_HISTORY.md:204`; `PROJECT_STATUS.yaml:8-20` |
| BCMP-005 | Attendance (B+C) | CERTIFIED | ADR-032 | `ADR_INDEX.md:75` |
| BCMP-006 | Admission (B greenfield) | CERTIFIED | ADR-033 | `ADR_INDEX.md:82` |
| BCMP-007 | Assessment (B greenfield) | CERTIFIED | ADR-034 | `ADR_INDEX.md:89` |
| BCMP-008 | Finance / AR (B greenfield) | CERTIFIED | ADR-035 | `ADR_INDEX.md:98` |
| BCMP-009 | Subjects | CERTIFIED | ADR-036 | `ADR_INDEX.md:156` |
| BCMP-010 | Students | CERTIFIED | ADR-037 | `ADR_INDEX.md:155` |
| BCMP-011 | Academic Years | CERTIFIED | ADR-038 | `ADR_INDEX.md:170` |
| BCMP-012 | Classes | CERTIFIED (PASS WITH NOTES) | ADR-039 | `CHANGELOG.md:89` |
| BCMP-013 | Scheduling | **NOT AUTHORIZED** | — | `PROJECT_STATUS.yaml:210`; `CHANGELOG.md:9,25,47,54,69` |
| BCMP-014 | Finance v1.1 Refunds | IMPLEMENTED+CERTIFIED+STAGE-7 | ADR-040 FROZEN | `CHANGELOG.md:23`; `verification/BCMP-014R_CERTIFICATION_REVIEW.md` (27/27) |
| BCMP-015 | Teacher Domain Modernization | IMPLEMENTED+CERTIFIED+STAGE-7 | ADR-041 FROZEN | `CHANGELOG.md:7`; `verification/BCMP-015R_CERTIFICATION_REVIEW.md` (30/30) |

**Migration head:** `c2a3b4c5d6e7 (head)` — `c2a3b4c5d6e7_bcmp015_teacher_modernization.py`.
16 migration files total, single (unbranched) head.

**OpenAPI surface:** 89 paths / 117 operations. Top-level tags: Students 4, Teachers 4,
Academic Years 4, Programs 5, Classes 4, Levels 5, Groups 6, Enrollments 13, Attendance 4,
Admission 6, Assessment 10, Lessons 10, Finance 14, Subjects 4, Authentication 3, Users 6,
Roles 6, Sessions 3, Authorization 2, Tenants 2.

**Registered tables (25):** schools, classes, enrollments, enrollment_group_assignments,
levels, programs, students, groups, attendance_records, subjects, users, academic_years,
financial_contracts, invoices, payments, refunds, learning_sessions, teachers,
identity_users, identity_credentials, identity_roles, identity_role_permissions,
identity_role_assignments, identity_sessions, lessons.

---

## 4. Legacy runtime state

- **`app/services/`**: contains **only `__pycache__/*.pyc` orphan bytecode**. Every live
  legacy service module (academic_year_service, attendance_service, base_service,
  class_service, group_service, level_service, program_service, student_service,
  subject_service, teacher_service) was **deleted** during BCMP retirements / TECH-005
  (`CHANGELOG.md:54`). **Zero `.py` service sources remain; zero importers**
  (grep `from app.services` / `import services` in `app/api`,`app/application` = none).
  → All legacy services are **orphaned dead artifacts**.
- **`app/repositories/`**: 7 modules retained byte-for-byte as **frozen compatibility
  readers** (`CHANGELOG.md:54`): `base_repository.py`, `enrollment_repository.py`,
  `group_repository.py`, `level_repository.py`, `program_repository.py`,
  `student_repository.py`, `subject_repository.py`. These are actively consumed by certified
  BCs (Admission, Assessment, Group, Finance, Attendance, Levels) as read-only anchor/validator
  paths under ADR-021 (Core Domain Freeze) / ADR-025 (Shared Kernel Freeze). They are NOT
  orphaned. See §6.

---

## 5. Teacher residual state (post-BCMP-015)

All ratified endpoints, RT-1…RT-8, tenant scoping, RBAC, and `teachers.delete` removal are
present and wired (commit `c2bfa93`, ADR-041 FROZEN).

- **Schema columns (additive, migration `c2a3b4c5d6e7`):** `tenant_id` (lines 55–63),
  `version` (64–72), `is_active` (73–81), plus `first_name`/`last_name`/`email`/`phone`.
  Authoritative runtime definition lives in Core table `app/infrastructure/persistence/teachers/teacher_tables.py`
  (lines 45–62), consumed by the repository; the domain entity `app/domains/teachers/entities/teacher.py`
  (61–74) carries all of them.
- **Identity ↔ Teacher mapping (`app/api/v1/teachers.py`, `app/application/teachers/handlers.py`):**
  `PUT is_active=false` → `DeactivateUserHandler` (`User.disable()` → SUSPENDED + credential
  deactivation, RT-2), then flips business boolean — fail-closed order (`handlers.py:184–252`).
  `PUT is_active=true` → `ReactivateUserHandler` → SUSPENDED→ACTIVE + credential re-activation,
  same record, no re-provisioning (RT-5; `entities/user.py:179–189`, `handlers.py:254–277`).
- **DELETE retirement:** no `@router.delete` in `teachers.py`; un-routed DELETE → 405
  (documented line 27/285). `teachers.delete` removed from seed
  (`scripts/seed_identity_roles.py:54–59,105–109`).
- **RT-8 (inactive→inactive → 400):** `handlers.py:178–183` → 400 via router `_fail`
  (`teachers.py:239–242`); asserted by `smoke_teachers_lifecycle_pg.py:348–356`.
- **Legacy `users` anchor:** created once at provisioning (`teachers.py:158–181`) with
  `is_active=True` + `LEGACY_AUTH_DISABLED_HASH`; **never flipped** on deactivate/reactivate.
  `TeacherResponse`/`TeacherDTO` read `teachers.is_active` as authoritative (RT-6;
  `dtos.py:13,28`; domain comment `teacher.py:52–53`). Anchor `is_active` is retired from reporting.
- **Profile ownership:** `first_name/last_name/phone/email` now live as additive columns on
  `teachers` (owned by Teacher BC); mirrored into anchor only at creation. `email` immutable via API.
- **RBAC:** gates `teachers.view`/`teachers.create`/`teachers.update` (`teachers.py:293,442,459,485`);
  no delete gate.
- **Tenant isolation:** repository `_scoped` appends `tenant_id` to every read
  (`teacher_repository.py:44–47,51–63,76,108–109`); unscoped repos raise `ValueError`
  (119–120,127–128); handler re-checks tenant match; router `_probe_teacher_owned` returns 403.
- **Residual anchor-retirement risk (verification/cleanup hygiene, NOT new demand):**
  1. **Stale ORM model `app/models/teacher.py`** lacks the additive columns; `tests/api/business/test_teacher_anchor.py:402`,
     `test_business_authorization.py:490`, and `scripts/t004_pg_smoke.py:170` still import/instantiate
     the ORM `Teacher`. Production uses Core `teacher_tables`, so runtime is correct, but these
     test/script artifacts would construct a schema-incompatible object. Highest-concrete residual risk.
  2. **Stale `scripts/t004_pg_smoke.py:186–198`** still asserts `DELETE /teachers/{id}` → 200 +
     anchor removal; under the committed router this is 405 and the anchor is retained. Pre-BCMP-015
     script; would fail today.
  - No open production requirement for true anchor *row* deletion is evidenced; ADR-041 §14 marks
    scheduling/Universal Person/teaching-advisor as non-goals (zero production evidence).
- **Is residual Teacher work justified?** No. All evidenced items are by-design retirement already
  documented, or stale verification artifacts. The two concrete defects above are hygiene (fix the
  stale ORM model + smoke script for test/CI correctness), **not** new Teacher domain demand.
  This read-only act makes no changes to them.

---

## 6. Frozen-reader state

The 7 `app/repositories/` modules are live frozen readers (ADR-021/025 shared-kernel allowance):

| Module | Live importers (production code) |
|--------|----------------------------------|
| `base_repository.py` | imported only by the other 6 readers (internal base) |
| `enrollment_repository.py` | `app/application/admission/handlers.py:38`, `app/api/v1/finance.py:128`, `app/api/v1/attendance.py:67`, `app/api/v1/admission.py:79`, `app/application/finance/handlers.py:53`, `app/application/attendance/handlers.py:32` |
| `group_repository.py` | `app/api/v1/groups.py:59`, `app/api/v1/attendance.py:68`, `app/application/assessment/handlers.py:42`, `app/application/group/handlers.py:27` |
| `level_repository.py` | `app/api/v1/levels.py:53`, `app/api/v1/groups.py:59`, `app/api/v1/admission.py:80`, `app/application/assessment/handlers.py:43`, `app/application/group/handlers.py:28` |
| `program_repository.py` | `app/api/v1/levels.py:53`, `app/api/v1/groups.py:60`, `app/api/v1/admission.py:81`, `app/application/assessment/handlers.py:44`, `app/application/program/handlers.py:30`, `app/application/group/handlers.py:29` |
| `student_repository.py` | `app/api/v1/admission.py:82`, `app/application/admission/handlers.py:41`, `app/application/assessment/handlers.py:45` |
| `subject_repository.py` | `app/api/v1/groups.py:61`, `app/application/group/handlers.py:29` |

These are read-only anchor/validator paths for certified BCs; they are explicitly NOT classified
as dead merely because they are legacy repositories.

---

## 7. Dormant islands

- **`app/domains/workflow/`** — DORMANT ISLAND. 49 `.py` files (entities, events, exceptions,
  policies, repositories as ABCs only, services `workflow_engine`/`workflow_domain_service`,
  value_objects). Imports only within its own package; no `app/application/workflow/`, no
  `app/infrastructure/.../workflow/`, no router, not included in `main.py`
  (grep `workflow` in `app/api`,`app/application`,`app/main.py` = none). `APPROVAL="approval"`
  token in `value_objects/step_type.py:8` is a vocabulary stub only. Deferred by ADR-028; never approved.
  (`POST_RELEASE_ROADMAP_DISCOVERY.md:79` — "Workflow island (1,647 LOC, 0 consumers, no tables —
  dormant skeleton)").
- **`app/domains/scheduling/`** — DORMANT ISLAND + UNAUTHORIZED (BCMP-013). Entities
  (`schedule`/`holiday`/`session`/`room_replacement`), policies, `ScheduleRepository`,
  `scheduling_domain_service`. Imports only within its own package; no API router
  (`app/api/v1` has no scheduling router). 0 producers/consumers, 0 tables.
- **Universal Person / teaching-advisor** — no code entities; referenced only to **deny** them
  (`app/domains/teachers/__init__.py:23,24`; `entities/teacher.py:57,58`). See §9,§11,§12.

---

## 8. Business capability inventory

Candidates audited (full evidence in §9–§13): Scheduling/BCMP-013, GroupPriceSet/ADR-030 R-7,
Finance v1.2 residuals, C8 price snapshot, teaching-advisor/TECH-002, Workflow island,
Universal Person. No candidate outside this set has documented demand. The only capability that
had documented demand and was flagged as the prior next milestone — **Teacher BC** — is now
implemented and certified (§3, §5). No new capability is evidenced.

---

## 9. Scheduling evidence

- **Demand:** NONE. "dormant island (839 LOC, 0 consumers, 0 tables, 0 dedicated tests … no
  timetable/session/room artifacts in PG; no demand artifact anywhere"
  (`verification/POST_BCMP014_ROADMAP_DISCOVERY.md:94,126`).
- **Governance:** BCMP-013 is a deliberately **unassigned reserved number** — a standing
  reservation, never opened. Named a context in `ADR-026:25` but deferred as domain-only in
  `ADR-028:86,162`. Any start requires Constitution §12: fresh Decision Matrix + ADR + ARB approval.
- **Implementation surface:** `backend/app/domains/scheduling/` present but unwired — no
  `application/`, no `infrastructure/`/persistence, no `api/`, no tables.
- **Architecture readiness:** LOW (greenfield in effect; island code "suspect, pre-anchoring era,
  must not be fast-forwarded" — `POST_TECH005_ROADMAP_DISCOVERY.md:204`).
- **Missing policy:** full re-anchor to live tables mandatory.
- **Risk:** HIGH if green-lit without re-anchor (repeats BCMP-001…005 island pattern).
- **Phase-0 justified?** NO — "evidence does NOT support a fresh Discovery now"
  (`POST_BCMP014_ROADMAP_DISCOVERY.md:126`).
- **Status:** **NOT AUTHORIZED** — `PROJECT_STATUS.yaml:210` ("BCMP-013 Scheduling: NOT AUTHORIZED
  - MUST NOT start (unchanged)"); `HANDOFF.md:7,10,12,14,18,20,26`; `ADR_INDEX.md:170`;
  `verification/ADR_041_BOARD_RATIFICATION.md:119`.

---

## 10. Finance residual evidence

- **Scope:** Finance v1.0 = Accounts Receivable (ADR-035, CERTIFIED); v1.1 = refunds (ADR-040,
  CERTIFIED via BCMP-014). v1.2 items are ratified deferrals only.
- **Demand:** only deferred/ratified deferrals, no new demand.
- **Governance:** ADR-040 FROZEN — §17 ledger/double-entry/cash-management/payment-gateway
  **REJECTED** ("any future accounting capability requires a separate ADR"); §18 actor column =
  **BOARD DECISION, default DEFERRED**; RT-1 partial/deduction policies **deferred**; D3 controlled
  reason taxonomy **deferred**; RT-4 money movement → **separate ADR**.
- **Implementation surface:** refunds implemented (BCMP-014); every v1.2 face (partial-refund
  engine, actor column, payment-level refunds, money movement) has **zero** implementation.
- **Missing policy:** partial/deduction policy, reason taxonomy, money-movement authorization —
  all UNKNOWN/BOARD DECISION (`FINANCE_V1_1_DISCOVERY_REPORT.md:224`).
- **Risk:** LOW–MEDIUM; "none reopens ADR-040" (`POST_BCMP014_ROADMAP_DISCOVERY.md:130`).
- **Phase-0 justified?** NO as a BCMP cycle — "any new Finance capability requires a fresh decision
  + ADR — NOT authorized here" (`POST_BCMP014_ROADMAP_DISCOVERY.md:133,193`).
- **Status:** **DEFERRED / NOT AUTHORIZED** (per ADR-040 §17/18).

---

## 11. GroupPriceSet evidence

- **Demand:** NONE live. "zero pricing surface live (groups table: no price/fee/amount columns —
  probed)" (`POST_BCMP014_ROADMAP_DISCOVERY.md:48,90`).
- **Governance:** recorded as deferred. `ADR-030-group-domain-modernization.md:33` (R-7) —
  "Adjacent islands … finance `GroupPriceSet` no-producer … Recorded; excluded from BCMP-003;
  revisit in BCMP-004/005." `docs/governance/BCMP_PROGRAM_CHECKPOINT_002.md:141,215,229` —
  "DEFERRED — 0 references live." `verification/FINANCE_V1_1_DISCOVERY_REPORT.md:228` — "NO".
- **Implementation surface:** absent. It is a "no-producer" event; the `governance/DOMAIN_EVENT_CATALOG.md:181`
  "✓ Implemented" entry is a stale catalog/local-copy artifact, contradicted by ADR-030/035 (no producer).
- **Missing policy:** pricing/billing derivation, discounting, invoice application — entirely missing
  (HIGH STOP risk if attempted, `POST_BCMP014_ROADMAP_DISCOVERY.md:168,181`).
- **Phase-0 justified?** NOT recommended now (would hit "business policy missing" STOP).
- **Status:** **DEFERRED / NOT AUTHORIZED**.

---

## 12. Teaching-advisor evidence

- **Demand:** teaching-advisor = non-BC future-work note, no demand artifact
  (`POST_BCMP014_ROADMAP_DISCOVERY.md:50,122`). TECH-002 (legacy authentication cleanup) is a
  **completed** governance action, not a capability.
- **Governance:** TECH-002 = CERTIFIED/DONE (`HANDOFF.md:228`; `verification/TECH-002_CLEANUP_REPORT.md:29`;
  ADR-027:5). teaching-advisor is a separate recorded note: `ARCHITECTURE_HISTORY.md:369`;
  `ADR-041-teacher-domain-modernization.md:311` excludes it; `POST_BCMP014_ROADMAP_DISCOVERY.md:50`
  — "DEFERRED (non-BC future work)".
- **Implementation surface:** TECH-002 fully implemented (19 legacy files removed); teaching-advisor
  = prose note only (no code).
- **Phase-0 justified?** NO — "recorded but not candidates" (`POST_BCMP014_ROADMAP_DISCOVERY.md:122`).
- **Status:** **DEFERRED (non-BC note) / NOT AUTHORIZED** as a capability.

---

## 13. Platform/hardening evidence

Extracted from registers and `verification/` ASR/reviews:

- **Deployment gaps / CI limitations / lint-tooling / observability / rate-limiting / seed / docs /
  release-pipeline:** all documented as **OPTIONAL or INFO** (0 BLOCKING/REQUIRED).
  - `RELEASE_HARDENING` executed — 18/18 PASS, 3 INFO (`HANDOFF.md:16`).
  - `ASR-001_ARCHITECTURE_REVIEW.md` — Identity BC baseline; 9 reviews PASS, 10 findings all INFO
    (REPO/AGG/EVT/APP/PER/SEC-001), 0 Critical/High/Medium; predates BCMP-014/015, scope never
    covered deployment/observability/rate-limiting.
  - `POST_BCMP014_ROADMAP_DISCOVERY.md:25,73,194` — OPTIONAL ×3 ("no milestone").
  - `POST_TECH005_ROADMAP_DISCOVERY.md:126,165,202` and `RELEASE_HARDENING_PHASE1_AUDIT.md:163` —
    OPTIONAL hygiene (observability, login rate-limiting advisory, tooling pin drift).
- **Conclusion:** no platform/hardening item remains a real blocker at HEAD. These are touchpoint-timed
  OPTIONAL hardening, not milestones. They MUST NOT be promoted to milestones without evidence they are
  now blocking.
- **Concrete residual code hygiene (flagged, NOT acted upon — read-only):** stale ORM model
  `app/models/teacher.py` (desynced from additive columns) and stale `scripts/t004_pg_smoke.py`
  (asserts pre-BCMP-015 DELETE semantics). These degrade test/CI correctness surface only; they are
  not business-capability demand and are out of scope for this read-only act.

---

## 14. Governance / register cross-check

Read `PROJECT_STATUS.yaml`, `HANDOFF.md`, `CHANGELOG.md`, `ADR_INDEX.md`, `ARCHITECTURE_HISTORY.md`,
and `verification/` listing against HEAD `fbc6dde`.

- **Stale next pointers:** none live. One historical append-only "Next" (`HANDOFF.md:629`) is already
  satisfied. `PROJECT_STATUS.yaml:210` `next:` records only "BCMP-013 Scheduling: NOT AUTHORIZED -
  MUST NOT start (unchanged)".
- **Stale / invented BCMP numbering:** none. Grep for `BCMP-016`/`BCMP-017` = 0 hits. This report
  assigns no BCMP number.
- **Deferred capabilities:** GroupPriceSet, C8 price snapshot, teaching-advisor, Finance v1.2 residuals
  — all deferred with no repository evidence to proceed.
- **Reservations:** BCMP-013 Scheduling reservation intact and NOT AUTHORIZED.
- **Historical inconsistencies:** `ARCHITECTURE_HISTORY.md` is the only stale prose (recognized INFO;
  registers are authoritative). Nothing claims BCMP-015 is undone. `PROJECT_STATUS.yaml:146–147`
  bare `BCMP-003/BCMP-004` list lines are redundant abbreviated duplicates of full certified entries
  (cosmetic nit, not inaccurate).
- **Register nit (cosmetic, not changed — read-only):** `ADR_INDEX.md` summary Registered-ADRs table
  shows the Status *cell* for ADR-040 (`:31`) and ADR-041 (`:32`) as just "APPROZED" (APPROVED),
  whereas ADR-035/038/039 in that same column correctly read "APPROVED → FROZEN". The FROZEN status is
  stated correctly in the notes/detail sections; this is a summary-table inconsistency, not a
  governance error.
- **ADR-040 / ADR-041 FROZEN + baseline:** both confirmed FROZEN in note/detail sections; all registers
  reference correct HEAD `fbc6dde` / v10.70.0 / 2026-08-11.

---

## 15. Candidate decision matrix

| Candidate | Evidence of demand | Governance prerequisite | Tech readiness | Risk | Blocking issue | Classification | Authorization state |
|-----------|--------------------|------------------------|----------------|------|----------------|----------------|----------------------|
| Scheduling / BCMP-013 | None | Fresh Decision Matrix + ADR + ARB (Constitution §12) | LOW (greenfield, suspect island) | HIGH if un-anchored | Not authorized; reservation intact | **NOT AUTHORIZED** | MUST NOT start |
| GroupPriceSet / ADR-030 R-7 | None (no pricing cols) | Own Discovery + ADR (ADR-030 R-7) | Not ready (no price surface) | MED-HIGH STOP (policy missing) | Business policy missing | **DEFERRED** | Not authorized |
| Finance v1.2 residuals | Ratified deferrals only | ADR-040 §17/18; Board decision | Additive-ready, policy absent | LOW–MED | Partial/deduction/actor policy UNKNOWN | **DEFERRED** | Not authorized |
| C8 price snapshot | None | ADR-022 C8/N8 (DEFERRED v1.1) | N/A (depends on pricing) | LOW | Pricing policy missing | **DEFERRED** | Not authorized |
| teaching-advisor / TECH-002 | None (note only; TECH-002 done) | Non-BC note only | N/A | None | — | **DEFERRED (non-BC)** | Not authorized |
| Workflow dormant island | None | Fresh Discovery + ADR if resurrected | Not ready (no layers/tables) | HIGH if un-anchored | Never approved; no owner | **NOT AUTHORIZED** | Not authorized |
| Universal Person | None (rejected) | — (rejected BCMP-006/ADR-026) | N/A | None | Forbidden vocabulary | **REJECTED** | Not authorized |
| Teacher BC residual cleanup | Hygiene only (stale ORM model / t004 smoke) | None (not a capability) | N/A | LOW (test/CI correctness) | None (read-only; not acted) | **OPTIONAL** | Out of scope (read-only) |
| Platform/hardening hygiene | OPTIONAL only | None | N/A | LOW | None blocking | **OPTIONAL** | Not a milestone |

---

## 16. Risk summary

- **HIGH (if ignored):** Scheduling/BCMP-013 or Workflow island green-lit without fresh Discovery +
  re-anchor → repeats dormant-island failure pattern. Mitigated by explicit NOT AUTHORIZED.
- **MEDIUM-HIGH (STOP):** GroupPriceSet / C8 attempted without pricing policy → business-policy STOP.
  Mitigated by DEFERRED status.
- **MEDIUM:** Stale `app/models/teacher.py` ORM model + `scripts/t004_pg_smoke.py` degrade test/CI
  correctness surface; no runtime impact (production uses Core table). Out of scope for this read-only act.
- **LOW:** Cosmetic `ADR_INDEX.md` summary-table "APPROVED" vs "APPROVED → FROZEN" cell inconsistency;
  redundant bare `PROJECT_STATUS.yaml` list lines. Neither affects governance truth.
- **Numbering risk:** BCMP-013 name reuse confusion already resolved (014=Finance v1.1, 015=Teacher).
  No new number assigned here.

---

## 17. Recommended next milestone

**HOLD.** No business capability is evidenced to justify the next milestone. The only capability that
had documented demand (Teacher BC) is implemented and certified. All remaining candidates are
NOT AUTHORIZED / DEFERRED / REJECTED and explicitly lack Phase-0 Discovery justification. The only
legitimate forward work is OPTIONAL platform/hardening hygiene (observability, login rate-limiting
advisory, tooling pin drift, and the stale Teacher ORM-model/smoke-script cleanup) — these are
touchpoint-timed hardening, not milestones, and must not be promoted to milestones without evidence
they are now blocking.

---

## 18. Governance vehicle

**None authorized by this report.** This is a read-only discovery act; it grants no implementation
authorization. Should a future capability become evidenced (e.g., re-evaluation of Scheduling,
GroupPriceSet, Finance v1.2 actor column, or a genuinely new demand), the required vehicle is a fresh
BCMP Constitution §12 Decision Matrix + dedicated ADR + ARB approval, followed by the standard
Discovery → Implementation → Certification → Stage-7 release chain. BCMP-013 Scheduling remains a
reserved, unassigned number and MUST NOT be opened without that governance path.

---

## 19. Explicit non-authorizations

- **BCMP-013 Scheduling — NOT AUTHORIZED.** Reserved number; MUST NOT start (`PROJECT_STATUS.yaml:210`;
  repeated across `HANDOFF.md`, `CHANGELOG.md`, `ADR_INDEX.md`, ADR-040/041).
- **Universal Person — REJECTED** (BCMP-006; ADR-026 boundary). Do not re-litigate without new evidence.
- **Workflow dormant island — NOT AUTHORIZED.** Never approved; retained inert; MUST NOT be reused
  without fresh Discovery.
- **GroupPriceSet / C8 price snapshot / Finance v1.2 residuals / teaching-advisor — DEFERRED.** Each
  requires its own Discovery + ADR before any work; none is authorized now.
- **No BCMP number assigned.** BCMP-016 (or any identifier) is NOT created by this report. Numbering is
  resolved only by the subsequent governance decision.
- **No implementation authorization implied.** Code/tests/schema/migrations/API/seed/CI/registers/ADRs/
  Constitution are unchanged.

---

## 20. FINAL OUTPUT

✓ **POST-BCMP-015 ROADMAP DISCOVERY COMPLETE**

- HEAD unchanged: `fbc6dde`
- Tracked modifications: 0 · Commits: 0 · Schema/API/register/ADR/Constitution changes: 0
- Only newly created artifact: `verification/POST_BCMP015_ROADMAP_DISCOVERY.md`
- Determined next legitimate milestone: **HOLD** (no evidenced business capability)
- All seven candidate capabilities: NOT AUTHORIZED / DEFERRED / REJECTED
- Explicit non-authorizations recorded (BCMP-013, Universal Person, Workflow, GroupPriceSet, C8,
  Finance v1.2, teaching-advisor); no BCMP number assigned.
