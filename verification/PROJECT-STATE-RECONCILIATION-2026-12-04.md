# Project State Reconciliation — 2026-12-04

**Document type:** Verification / Project-Control Reconciliation
**Status:** READ-ONLY RECONCILIATION — NO GOVERNANCE DECISION — NO IMPLEMENTATION AUTHORIZATION
**Prepared:** 2026-12-04
**Repository:** `C:\Users\abdos\OneDrive\Desktop\EduNova\edunova-erp`
**Branch:** `release/pilot-sprint1-task2-metadata-fix`
**HEAD at audit start:** `1438348cca896d1c5cd60113451739e882ad1a75`
**HEAD after follow-up commits:** `d269eaa`
**Working tree:** 251 entries at audit start — 167 modified, 84 untracked, 0 staged; 255 after this reconciliation's edits; **252 after the two follow-up commits and immediately before this documentation commit** (168 modified, 84 untracked, 0 staged)
**Authority exercised by this document:** None
**Implementation authorization:** NOT GRANTED

> This document records evidence. It does not ratify, approve, authorize, amend,
> reopen, or replace any ADR, governance decision, technical design, gate,
> certification, migration, or implementation. It was created because
> `HANDOFF.md`, `CHANGELOG.md`, and `PROJECT_STATUS.yaml` no longer reflected the
> repository state.

---

## 1. Purpose

The three project-control files were last synchronized around the September 2026
state:

| Control file | Last recorded state | Evidence |
|---|---|---|
| `HANDOFF.md` | Last entry: ACT-16, 2026-09-03 | content; file mtime 2026-09-03 15:22 |
| `CHANGELOG.md` | Last entry: ACT-16, 2026-09-03 | content; file mtime 2026-09-03 15:27 |
| `PROJECT_STATUS.yaml` | `updated: 2026-08-14`, `version: 10.79.0` | content; file mtime 2026-09-03 15:29 |
| `ADR_INDEX.md` | `Updated: 2026-08-24` | content |

Engineering and governance work continued through 2026-11-21 and 2026-12-04.
Most of the evidence for that work exists only in (a) the uncommitted working
tree and (b) Claude/OpenCode session transcripts. This document consolidates the
state so that a future reader does not have to reconstruct it from chat history.

---

## 2. Evidence standard

| Tag | Meaning |
|---|---|
| `[REPO-VERIFIED]` | Re-checked directly against the repository or Git on 2026-12-04. |
| `[SESSION-RECORDED]` | Recorded in a Claude/OpenCode session transcript; not independently re-executed for this document. |
| `[EXTERNAL-DOC]` | Read from a file outside this repository; date/status taken from that file. |
| `[NOT FOUND]` | Searched at the stated location and not found. |
| `[OPEN]` | Not verified, not decided, or not executed. |

No database migration, schema change, application write, or governance
ratification was performed while producing this document.

---

## 3. Repository state (2026-12-04)

### 3.1 Git

| Item | Value | Evidence |
|---|---|---|
| Branch | `release/pilot-sprint1-task2-metadata-fix` | `git rev-parse` |
| HEAD at audit start | `1438348cca896d1c5cd60113451739e882ad1a75` | `git rev-parse HEAD` |
| HEAD subject | `fix(enrollment): register entitlement and attendance metadata` | `git log -1` |
| HEAD date | 2026-11-21 10:43:55 +0100 | `git log -1` |
| Follow-up commit 1 | `8dc4f57` — `security(alembic): remove committed DSN and harden URL resolution` | `git log` |
| Follow-up commit 2 | `d269eaa` — `chore(repo): ignore node_modules directories` | `git log` |
| HEAD after follow-up commits | `d269eaa` | `git rev-parse HEAD` |
| Parent line | one commit ahead of `feat/frontend-ux-01` (`dd509a6`) | `git log` / branch comparison |
| `main` | `8cd7379` — initial repository history only | `git log main` |
| Current branch upstream | none configured | `git rev-parse @{u}` fails |
| Remote | `https://github.com/belhocineabdo32-source/edunova-erp.git` | `git remote -v` |

### 3.2 Working tree

| Metric | Value |
|---|---|
| Total status entries | **251 at audit start**; 255 after this reconciliation's edits; **252 after the two follow-up commits** |
| Modified tracked files | **167 at audit start**; 170 after; **168 after the two follow-up commits** |
| Untracked entries | **84 at audit start**; 85 after; **84 after the two follow-up commits** (directories count as one entry) |
| Staged | **0** |
| Tracked diff | **+8,418 / −983 lines at audit start** (the three control-file edits are additional) |

The tracked diff excludes all untracked files. At audit start `node_modules/`
was one of the untracked entries and was not covered by the root `.gitignore`;
commit `d269eaa` added `node_modules/` to `.gitignore`, and the directory is no
longer reported by `git status`.

These counts describe the tree immediately before the documentation commit that
contains this file. Committing the three control files and this document removes
four entries from `git status`.

### 3.3 Relationship between HEAD and the working tree

`HEAD` contains:

- the I-002/I-003 migration files (`w1a2b3c4d5e6_i002_lesson_entitlements.py`,
  `x1y2z3a4b5c6_i003_attendance_consequences.py`);
- the persistence table modules (`lesson_entitlement_table.py`,
  `attendance_consequence_table.py`);
- the `PaymentRecorded` finance event.

`HEAD` does **not** contain the corresponding domain entities, repositories,
consumers, cross-BC router, outbox processor, API changes, or frontend changes.
Those exist only in the working tree. A clean checkout of `HEAD` is importable
(verified in a detached worktree with a supplied gitignored `.env`), but it does
not implement the I-002/I-003 behavior.

### 3.4 Security finding — plaintext DSN at audit start

At audit start, `HEAD:backend/alembic.ini` line 89 contained a PostgreSQL DSN
with an embedded plaintext password. The value is intentionally not reproduced
here. `[REPO-VERIFIED]`

- The same file has contained this DSN since the `v1.0` commits (`7727b63`,
  `58076bc`) according to `git log -- backend/alembic.ini`.
- The working tree removed the DSN and replaced it with a comment instructing
  use of `DATABASE_URL` / `backend/.env`.
- The working tree also hardened `backend/alembic/env.py` so that a file-level
  `sqlalchemy.url` is rejected, a programmatic URL is honored, and conflicting
  Config/environment URLs fail rather than silently choosing one.
- Commit `8dc4f57` (2026-12-04) removed the DSN from the current tree and
  committed the `env.py` hardening. The exposed password remains in earlier Git
  history, but it no longer authenticates.
- **2026-12-04 rotation verification:** the exposed password failed
  authentication on the local PostgreSQL instance (`localhost:5433`) for
  `edunova`/`edunova`, `edunova`/`edunova_test`, `postgres`/`edunova`, and
  `postgres`/`postgres`. The current `backend/.env` password (43 characters)
  connects successfully; `backend/.env` is ignored and untracked. The exposed
  password was still present in eight tracked files (seven smoke scripts and
  `verification/RELEASE_HARDENING_CERTIFICATION_REVIEW.md`); those occurrences
  were replaced with environment variables or a dated redaction placeholder.
  `[REPO-VERIFIED]`
- The history audit for other secrets remains `[OPEN]`; the old database
  password is invalid on the local instance but must not be reused anywhere.

The 2026-08-10 release-hardening review's "no secrets committed" statement was
scoped to the Phase-2 new/changed files and the seed script; it did not assert
that the pre-existing `alembic.ini` in `HEAD` was credential-free. This document
does not reinterpret that review.

### 3.5 Verification performed for this document

| Check | Result |
|---|---|
| `import app.main` on the working tree | PASS (registered tables include `lesson_entitlements` and `attendance_consequences`) |
| `import app.main` on detached `HEAD` with a supplied gitignored `.env` | PASS |
| Targeted backend tests: `tests/infrastructure/outbox`, `test_lesson_entitlement_domain.py`, `test_payment_recorded_consumer.py`, `test_admission_intake_capture_domain.py` | **258 passed, 2 warnings in 1.83s** |
| Full backend suite | NOT RUN in this reconciliation `[OPEN]` |
| Full frontend suite | NOT RUN in this reconciliation `[OPEN]` |
| Alembic test-safety verification | NOT RE-RUN `[OPEN]` |
| SHA-256 of `governance/TD-07-A-FINALIZATION.md` | `8B0346E226B23E4E75F1E4947D94BBA0DF23938C8F20061231F1F60DB13598FC` — matches the ratified hash |

The 258-test run is a focused regression check, not a release gate. It does not
cover the 167-file tracked diff, the untracked application code, or the
Alembic/migration tests.

### 3.6 Post-reconciliation commits (2026-12-04)

| Commit | Subject | Effect |
|---|---|---|
| `8dc4f57` | `security(alembic): remove committed DSN and harden URL resolution` | Removes the plaintext DSN from the current tree and commits the `env.py` hardening. The credential remains in earlier Git history; rotation is still required. No test run was performed for this commit. |
| `d269eaa` | `chore(repo): ignore node_modules directories` | Adds `node_modules/` to the root `.gitignore`; the root `node_modules/` directory is no longer reported as untracked. |

The two follow-up commits contain only `backend/alembic.ini`,
`backend/alembic/env.py`, and `.gitignore`. The documentation commit that
contains this file adds the three control-file edits and this document; the rest
of the working tree remains uncommitted.

---

## 4. Latest engineering work — Sprint 1 (2026-11-21)

All items below are `[SESSION-RECORDED]` unless marked otherwise.

| Task | Recorded result | Status |
|---|---|---|
| Task 2 | Commit `1438348` registers `lesson_entitlements` and `attendance_consequences` metadata. `[REPO-VERIFIED]` | CLOSED (commit exists) |
| Task 3 | I-002/I-003 migrations validated on an isolated PostgreSQL 17.10 copy: backup `pg_dump` custom format 376,117 bytes, restore to `edunova_task3` on port 55432, chain `v5e6f7a8b9c0 → w1a2b3c4d5e6 → x1y2z3a4b5c6`, original `edunova` untouched. | PASS (session-recorded) |
| Task 4 | Test-environment audit found that Alembic tests could target the original `edunova` database because `env.py` ignored the programmatic `sqlalchemy.url`; the full suite could have migrated the development/production database. | CRITICAL FINDING (session-recorded) |
| Task 4B | `HEAD:backend/alembic.ini` contained a plaintext DSN; the working tree removes it. `[REPO-VERIFIED]` | REMOVED FROM CURRENT TREE by `8dc4f57`; ROTATION OPEN |
| Task 4C | `backend/alembic/env.py` hardened (reject file URL, honor programmatic URL, reject conflicts, close correctly). Static review only. `[REPO-VERIFIED diff]` | COMMITTED `8dc4f57` — TESTS NOT RUN |
| Follow-up | The attempt to inventory/run the Alembic tests on 2026-12-04 was interrupted by API errors and did not complete. | OPEN |

**Consequence:** the Alembic safety fix is present in the working tree but is
not committed and has not been verified by a test run. It must not be described
as certified.

---

## 5. Governance state

### 5.1 Group Pricing — TD-07-A

| Gate / dimension | Status | Evidence |
|---|---|---|
| G0 — source baseline | **CLOSED — SOURCE BASELINE RESOLVED** (2026-11-18) | `governance/TD-07-A-G0-REPLACEMENT-BASELINE-RATIFICATION.md` |
| G1 — technical design review | **EXECUTED — NOT COMPLETE** (review dated 2026-11-20) | `EDUNOVA_GROUP_PRICING_G1_TECHNICAL_DESIGN_REVIEW.md` (outside repo) |
| G2 — technical design approval | **NOT APPROVED** | G0 act; G1 review |
| G3 — schema | **NOT APPROVED** | G0 act |
| G4 — migration | **NOT RATIFIED** | G0 act |
| G5 — implementation authorization | **NOT AUTHORIZED** | G0 act |
| G6 — production | **NOT GRANTED** | G0 act |
| G7 — evidence verification | **NOT COMPLETED** | G0 act |
| R1.6 | **UNCHANGED** | G0 act |
| Overall readiness | **C — NOT READY** | G1 review |

The ratified G0 baseline is `governance/TD-07-A-FINALIZATION.md`, SHA-256
`8B0346E226B23E4E75F1E4947D94BBA0DF23938C8F20061231F1F60DB13598FC`
(recomputed and matched on 2026-12-04). The G1 review records **15 findings**
(F-07-01…F-07-15) and **9 open technical decisions** (D-07-01…D-07-09), with
**seven G1-blocking issues** (B-01…B-07): transaction boundary, atomic fencing,
lease/transfer, automatic recovery conditions, unknown commit outcome,
manifest preconditions, and controlled chunking.

`EDUNOVA_G2_01_TRANSACTION_BOUNDARY_OPTION_PAPER.md` and
`EDUNOVA_G2_02_FENCING_ENFORCEMENT_OPTION_PAPER.md` (both 2026-11-20) are
**PROPOSED — DECISION SUPPORT ONLY**. No option has been selected.

**Repository-control issue:** `governance/TD-07-A-FINALIZATION.md` and
`governance/TD-07-A-G0-REPLACEMENT-BASELINE-RATIFICATION.md` are **untracked**
(`??` in `git status`). The ratified baseline and its ratification act are not
in Git.

### 5.2 I-004 — Finance → Enrollment entitlement / sufficiency

| Item | Status | Evidence |
|---|---|---|
| ADR-046 Lesson Entitlement Ownership | RATIFIED (2026-09-14) | `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` (untracked) |
| ADR-047 Fee → Lesson Entitlement Mapping | RATIFIED (2026-09-14) | `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` (untracked) |
| SD-026-A/B/C | APPROVED | `backend/I-004_SUFFICIENCY_CONDITION_GOVERNANCE_PROPOSAL.md` |
| SD-026-D | APPROVED DEFERMENT | same |
| Exact sufficiency condition | **OPEN — BLOCKING** | same (Revision 2, 2026-09-14) |
| Path A vs Path B | **NOT SELECTED** | same |
| PQ-1…PQ-11 | **OPEN** | `backend/governance/I-004_PROJECT_OWNER_DECISION_QUEUE.md` |
| I-004 technical plan | PLAN — SUFFICIENCY CONDITION BLOCKING | `backend/I-004_TECHNICAL_PLAN.md` |
| Implementation | **NOT AUTHORIZED** | same |

**Consumer risk.** `backend/app/application/enrollment/payment_recorded_consumer.py`
is present in the working tree but is a stub:

- `GroupSessionCountResolver.resolve()` returns a hardcoded `8`;
- the factory `create_enrollment_consumer()` does not inject a resolver at all,
  so the `PaymentRecordedConsumer` fallback `total_lessons = 8` is the value that
  would be used if the consumer ran;
- the resolver is explicitly documented as a deferred Group integration.

The consumer is registered in
`backend/app/infrastructure/messaging/cross_bc_wiring.py`
(`PaymentRecorded → create_enrollment_consumer`), but
`configure_cross_bc_router()` is not called from `backend/app/main.py` and no
`OutboxProcessor` is started by the application. The consumer is therefore
dormant in the running app, but it is not feature-flagged or governance-gated in
code. It must remain inactive until the Board resolves Path A/Path B, the
sufficiency predicate, and implementation authorization.

### 5.3 UVR — Unit Value Revaluation

| Item | Status | Evidence |
|---|---|---|
| Conversation approvals UVR-01…03 | RECORDED — **NOT RATIFIED** | `backend/governance/I-004_UNIT_VALUE_REVALUATION_CONVERSATION_DECISIONS.md` |
| Semantic definition | **OPEN — NO GOVERNING DECISION FOUND** | `backend/governance/UVR-Q1_UNIT_VALUE_REVALUATION_SEMANTIC_CLARIFICATION.md` (Rev 1.3) |
| Lifecycle / Quantity Basis / Balance | **OPEN** | `backend/governance/I-004_GQ_PE6_FINAL_DEPENDENCY_AND_READINESS_AUDIT.md` |

### 5.4 ADR-045 document engine

| Phase | Status | Evidence |
|---|---|---|
| T0–T3 | Implemented | `HANDOFF.md` / `PROJECT_STATUS.yaml` entries; routers in `backend/app/main.py` |
| T4 — certificates | Implemented in `HEAD` (`certificates_router`) | `backend/app/main.py` |
| T5 — receipts | Implemented in `HEAD` (`receipts_router`) | `backend/app/main.py` |
| T6 — attendance sheets | **NOT AUTHORIZED** | T5 completion entry |
| T7 — QR verification | **NOT AUTHORIZED** | T5 completion entry |
| Payroll documents | **NOT AUTHORIZED** | T5 completion entry |

An older T5 handoff block still says "T4/T6/T7/PAYROLL NOT AUTHORIZED"; the T4
entry and the `certificates_router` in `HEAD` supersede that sentence for T4.
T6/T7/payroll remain unauthorized.

---

## 6. Harness and context inventory

### 6.1 Claude Code transcripts

Location: `C:\Users\abdos\.claude\projects\C--Users-abdos-OneDrive-Desktop-EduNova-edunova-erp\`

| Item | Value |
|---|---|
| JSONL session files | **20** |
| Date range | 2026-09-08 → 2026-12-04 |
| Titles present | `Finance UX implementation` (4), `I-004 Technical Plan — BLOCKED BY GOVERNANCE` (12), `Group pricing governance audit` (4) |
| Access | Read-only JSONL parsing; no file modified |

Key sessions:

| Session prefix | Title | Last timestamp | Role |
|---|---|---|---|
| `45c9b68f` | Group pricing governance audit | 2026-12-04 | Most recent governance/context-recovery thread; continued through 2026-12-04 |
| `23b2cb5e` | Group pricing governance audit (fork) | 2026-11-21 | Fork of the same thread |
| `8aca1863` | Group pricing governance audit | 2026-11-21 | Sprint 1 Task 2/3/4 series |
| `a8eaf214`, `e9726650`, `28a89abd`, `0d2b37e5`, `d9acaa14`, `e0fa57c1`, `0b89e14e`, `a6c41bb4`, `4da27499`, `d106f6da`, `4376d279`, `af857ca2` | I-004 Technical Plan — BLOCKED BY GOVERNANCE | 2026-10-03 → 2026-11-17 | I-004/UVR governance preparation |
| `6e0a849f`, `29a6264d`, `3b5dbb6a`, `c79ddb7a` | Finance UX implementation | 2026-09-08 → 2026-09-13 | Finance UX work |

A separate fork/worktree transcript exists at
`C:\Users\abdos\.claude\projects\C--Users-abdos-OneDrive-Desktop-EduNova-edunova-erp--claude-worktrees-nervous-tereshkova-8d1e67\`
(one JSONL file, `8a6835ed`, 2026-12-04).

### 6.2 OpenCode

| Item | Value |
|---|---|
| Database | `C:\Users\abdos\.local\share\opencode\opencode.db` |
| Project session | `ses_e01ccf618ffeun0Kxe6RFYYnYR` — started 2026-11-21 14:02, updated 2026-12-04 09:51 |
| Title | `New session - 2026-11-21T13:02:00.167Z` |
| Content | Context-recovery audit: located the real repo (`edunova-erp/`), verified HEAD/branch/working tree, verified the G0 hash, and inventoried governance sources |
| Access | Read-only SQLite queries |

### 6.3 Other harness artifacts

| Artifact | State | Evidence |
|---|---|---|
| `.claude/settings.local.json` | Permission allow-list only; no state | content |
| `.claude/worktrees/nervous-tereshkova-8d1e67` | Stale worktree at `8cd7379`; clean | `git -C ... status` empty |
| `.mimosa/` | Report dated 2026-08-20; `run_status: inconclusive` (scanner timeout) | `.mimosa/reports/*` |
| `graphify-out/graph.json` | 45.2 MB; last write 2026-09-11 | file metadata |
| `~/.claude/file-history/` | Snapshot directories for 2026-11-13 → 2026-12-04 | directory listing |

### 6.4 External documents (outside the repository)

| Document | Status / date | Evidence |
|---|---|---|
| `EDUNOVA_MASTER_PROJECT_STATUS_AND_COMPLETION_PLAN.md` | DRAFT — 2026-11-20; management aid, implementation NOT GRANTED | file header |
| `EDUNOVA_GROUP_PRICING_G1_TECHNICAL_DESIGN_REVIEW.md` | G1 REVIEW EXECUTED — NOT COMPLETE — 2026-11-20 | file header |
| `EDUNOVA_G2_01_TRANSACTION_BOUNDARY_OPTION_PAPER.md` | PROPOSED — DECISION SUPPORT ONLY — 2026-11-20 | file header |
| `EDUNOVA_G2_02_FENCING_ENFORCEMENT_OPTION_PAPER.md` | PROPOSED — DECISION SUPPORT ONLY — 2026-11-20 (in `Downloads`) | file header |

The master status document itself records that several sources it cites were
**NOT FOUND** at their stated paths on 2026-11-20. Its claims remain
`[UNVERIFIED]` where primary evidence is absent.

---

## 7. Documentation gap (before this reconciliation)

| Gap | Detail |
|---|---|
| Time gap | Control files stopped at 2026-09-03; engineering evidence continues to 2026-11-21 and governance evidence to 2026-12-04. |
| Sprint 1 missing | Task 2/3/4/4B/4C were not recorded in `HANDOFF.md` / `CHANGELOG.md` / `PROJECT_STATUS.yaml`. |
| Governance missing | TD-07-A G0/G1, G2-01/G2-02, ADR-046/047, Study Dues series, I-004/UVR were not reflected in the control files. |
| Git gap | 167 modified + 84 untracked entries at audit start; the ratified TD-07-A baseline and ADR-046/047 are untracked. |
| Control-file integrity | At audit start the DSN removal and `env.py` hardening were uncommitted. Commit `8dc4f57` removed the DSN from the current tree; the exposed value remains in history but is invalid on the local instance. |
| Knowledge graph | `graphify-out/graph.json` predates the November work. |

---

## 8. Risk register

| ID | Risk | Severity | Evidence |
|---|---|---|---|
| R-1 | 8.4k lines of working functionality and governance evidence exist only on this machine, not in Git | **CRITICAL** | 251 working-tree entries at audit start; no upstream |
| R-2 | Exposed database password remains in Git history but is invalid on the local instance; current password only in ignored `backend/.env` | **HIGH** | rotation verification 2026-12-04; history audit still open |
| R-3 | Ratified governance baseline (`TD-07-A`) and ADR-046/047 are untracked | **HIGH** | `git status` `??` |
| R-4 | `PaymentRecordedConsumer` uses a hardcoded 8-lesson fallback; registered but not started | **HIGH** | consumer source; `main.py` |
| R-5 | TD-07-A G1–G7 open; R1.6 readiness C | **HIGH** | G0 act; G1 review |
| R-6 | Alembic safety fix is committed but not test-verified | **HIGH** | `8dc4f57`; no test run |
| R-7 | Control files were stale for ~3 months | **MEDIUM** | this document |
| R-8 | `node_modules/` was untracked and not ignored — **RESOLVED** by `d269eaa` | LOW | `.gitignore`; `git check-ignore` |
| R-9 | `HEAD` lacks the domain/application code for I-002/I-003 | **MEDIUM** | `git ls-tree HEAD` |
| R-10 | `graphify-out` is stale | **LOW** | 2026-09-11 mtime |

---

## 9. Recommended sequence

1. **Rotation verified 2026-12-04** — the exposed password no longer authenticates
   on the local instance, and the current password is only in the ignored
   `backend/.env`. Audit Git history for other secrets; do not rewrite history
   until the repository owner approves the rewrite.
2. **DONE** — `8dc4f57` committed the credential removal and `env.py` hardening.
   The remaining Git-history audit is part of step 1.
3. **DONE** — `d269eaa` added `node_modules/` to the root `.gitignore`. Exclude
   remaining build artifacts and local caches before staging the working tree.
4. **Split the working tree into coherent commits**: outbox/inbox, lesson
   entitlements, attendance consequences, admission intake, frontend UX,
   governance documents, and verification reports.
5. **Run the full backend and frontend gates on an isolated/disposable
   PostgreSQL database**, including the Alembic tests, and record the results.
6. **Commit the governance documents** (`TD-07-A-*`, ADR-046/047, Study Dues,
   I-004/UVR) with hashes and source dates.
7. **Board decision — I-004:** choose Path A or Path B and resolve the
   sufficiency predicate (PQ-1…PQ-11). Until then, keep the
   `PaymentRecordedConsumer` disabled/non-activated.
8. **Board/technical decision — TD-07-A:** schedule the G1 technical design
   review closure for B-01…B-07 and D-07-01…D-07-09 before any G2 approval.
9. **Product decision:** authorize ADR-045 T6 (attendance sheets) or T7 (QR
   verification) only after the above, if product priority demands it.

This sequence is a recommendation. It does not authorize any step.

---

## 10. Source index

| Source | Date / version | Status |
|---|---|---|
| `HANDOFF.md` | last entry 2026-09-03 (ACT-16) | stale before this reconciliation |
| `CHANGELOG.md` | last entry 2026-09-03 (ACT-16) | stale before this reconciliation |
| `PROJECT_STATUS.yaml` | `2026-08-14` before this reconciliation; `version: 10.79.0` unchanged | stale before this reconciliation |
| `ADR_INDEX.md` | `Updated: 2026-08-24` | does not list ADR-046/047 |
| `governance/TD-07-A-FINALIZATION.md` | 2026-11-18, v1.0 | PROPOSED FOR REVIEW; SHA-256 verified; untracked |
| `governance/TD-07-A-G0-REPLACEMENT-BASELINE-RATIFICATION.md` | 2026-11-18 | RATIFIED — G0 ONLY; untracked |
| `backend/I-004_SUFFICIENCY_CONDITION_GOVERNANCE_PROPOSAL.md` | 2026-09-14, Rev 2 | BLOCKED BY SD-026-D |
| `backend/I-004_TECHNICAL_PLAN.md` | Rev 1 | SUFFICIENCY CONDITION BLOCKING |
| `backend/governance/I-004_PROJECT_OWNER_DECISION_QUEUE.md` | 2026-11-13 | PQ-1…PQ-11 open |
| `backend/governance/UVR-Q1_UNIT_VALUE_REVALUATION_SEMANTIC_CLARIFICATION.md` | Rev 1.3 | NO DECISION |
| `backend/governance/I-004_UNIT_VALUE_REVALUATION_CONVERSATION_DECISIONS.md` | 2026-11-13 | NOT RATIFIED |
| `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | 2026-09-14 | RATIFIED; untracked |
| `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | 2026-09-14 | RATIFIED; untracked |
| `verification/RELEASE_HARDENING_CERTIFICATION_REVIEW.md` | 2026-08-10 | scope-limited review |
| Claude transcripts folder | 2026-09-08 → 2026-12-04 | 20 JSONL sessions |
| OpenCode database | 2026-11-21 → 2026-12-04 | context-recovery session |
| `.mimosa/reports/*` | 2026-08-20 | inconclusive |
| `graphify-out/graph.json` | 2026-09-11 | stale |

---

## 11. Non-authority statement

This document is a reconciliation record. It does not:

- approve or ratify any technical design, ADR, contract, or gate;
- authorize schema, migration, implementation, deployment, or production work;
- resolve any I-004/UVR/TD-07-A decision;
- amend `R1.6` or any governance baseline;
- assert that any uncommitted code is certified.

Where the evidence was incomplete, this document says `OPEN`, `NOT FOUND`, or
`[SESSION-RECORDED]` rather than filling the gap.
