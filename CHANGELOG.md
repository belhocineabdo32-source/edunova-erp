# Changelog — EduNova ERP

---

## [Unreleased] — 2026-12-06

### FINANCE OPERATIONS HARDENING — OUTBOX WORKER (S6 STAYS CLOSED) + HOST-INDEPENDENT BACKUP/RESTORE

Record: `verification/FINANCE-OPERATIONS-HARDENING-2026-12-06.md`.
Operational guide: `docs/operations/BACKUP_RESTORE_AND_OUTBOX.md`.

- **Owner instruction 2026-12-06:** «نفّذ» in response to the offered
  completion list. Scope executed: item 1 (operational debts) only. Item 2
  (new financial reports) is outside the signed scope baseline and was not
  started; production deployment and `S6` are untouched.
- **Outbox worker `OutboxWorker` + CLI** (`python -m scripts.outbox_worker
  --once|--interval`): drains PENDING facts per tenant and marks them
  PUBLISHED, so FAILED/PENDING become meaningful. **No cross-BC router is
  registered.** `DEFERRED_EVENT_TYPES = {PaymentRecorded,
  AttendanceRecorded}` stay PENDING by owner decision (S6 / I-003); the
  backlog is preserved for a future authorized backfill and is covered by a
  dedicated test. Repository filter is SQL-level (`NOT IN`) so deferred
  backlog never starves other events.
- **Monitoring with exit codes:** `outbox_status.py` now separates *expected
  deferred* backlog (exit 0) from *actionable* PENDING/FAILED (exit 1); fixed
  a tenant-filter query that produced invalid SQL.
- **Backup/restore without host client tools:** `backup_db.py` auto-selects
  native `pg_dump` or `docker exec` (binary-safe), writes a
  `sha256sum`-compatible sidecar, verifies the archive with `pg_restore
  --list`, and supports label-based retention. `restore_db.py` checks the
  SHA-256 before writing, restores via native or `docker exec -i`, and
  supports `--target-db` / `--no-clean`. `backups/`, `*.dump`,
  `*.dump.sha256` are git-ignored.
- **Pilot compose:** opt-in `outbox-worker` service under `profiles:
  ["worker"]`; default `docker compose up` is unchanged.
- **Docs:** new `BACKUP_RESTORE_AND_OUTBOX.md`; `DEPLOYMENT_RUNBOOK.md`
  corrected (it said the repository had no backup tooling).
- **Verification (measured):** full backend **4,997 passed · 4 skipped · 0
  failed** (43m47s); outbox suite **188 passed** (incl. 6 new worker tests);
  Finance paths **249 passed**; ruff clean. Scratch DBs: worker pass
  `published=1 deferred_pending=2 errors=0`; backup 405,043 bytes / SHA-256
  `f464af10…78bc` / 569 TOC entries; restore into a separate DB matched all
  counts and `alembic_version = e9f5a3c2b1d7`; probe exit codes 1→0 verified.
  `edunova_test` connectivity confirmed (was recorded as broken).
- **Not changed:** no schema/migration, no permission, no financial report,
  no consumer/resolver, no production deployment; dev `edunova` was not
  written during verification (`outbox_entries` still 0).

---

## [Unreleased] — 2026-12-05

### FINANCE V1 — COMPLETE & OPERATIONAL — READY-FOR-USE VERIFIED (owner delegation decision; S6 stays deferred)

Records: `verification/FINANCE-GO-LIVE-READINESS-2026-12-05.md`,
`governance/FINANCE-READINESS-OWNER-DECISION-2026-12-05.md`. Operational tool:
`backend/scripts/outbox_status.py`.

- **Owner instruction 2026-12-05** (recorded as Architecture Board — PROJECT
  OWNER per the `GC-1` precedent, no third-party signature claimed):
  «لديك الصلاحيات للتنفيذ في حدود الحوكمة… لا تتوقف حتى تكمل Finance ويصبح
  جاهزاً للاستخدام». Decisions `D-1…D-4`: `Finance V1` complete; `S6` stays
  deferred (Option C); production gate ready-but-not-executed; outbox monitor
  added.
- **Live verification (measured, not assumed):** backend `:8000` health `200`,
  frontend `:5173`, OpenAPI 183 paths, dev DB `e9f5a3c2b1d7` / 87 tables (5
  contracts, 5 invoices, 4 payments, 1 refund). Authenticated login + Finance
  GET smoke: contracts/invoices/student-accounts `200` with real rows.
- **Deploy-from-zero `PASS`:** a brand-new database built via `alembic upgrade
  head` → `e9f5a3c2b1d7`, 87 tables, finance tables present; dropped afterwards
  (dev DB untouched).
- **Backup/restore `PASS` (E3):** `pg_dump -Fc` (SHA-256 `cdf40a0e…a9c84`) →
  `pg_restore` into a separate DB → all row counts match (contracts 5, invoices
  5, payments 4, refunds 1, students 25, groups 8, enrollments 27, users 9);
  restore DB dropped. (`pg_dump`/`pg_restore` run via `docker exec` — not on host.)
- **Tests:** Finance suite 274 passed (on `HEAD`).
- **`S6` stays `CLOSED — DEFERRED BY OWNER (OPTION C)`** — no consumer
  activated, no real resolver, no worker; rationale: no entitlement API/UI, no
  real session-count source (`groups` has none; resolver is a literal-8 stub),
  and `ND-1/3/9/14/15` + `ND-25…ND-35` remain open. Wiring the stub would grant
  a blanket 8 lessons — forbidden by `F-DP-06 = A`.
- **`backend/scripts/outbox_status.py`** (read-only): surfaces `PENDING/FAILED`
  outbox rows so the deferred-worker state is visible, and explicitly does not
  run a publisher that would activate the deferred path.
- No production deployment; no production environment defined; no schema/
  migration change; dev database untouched; `R1.6`/ADRs/signed records unchanged.

### FINANCE COMPLETION — SLICES `S2+S3`, `S4`, `S5`, `S7` + UI (implemented, tested, migration applied to the dev database, pushed)

Records: `verification/FINANCE-S2-S3-BILLING-ACCOUNTS-2026-12-05.md`,
`verification/FINANCE-S4-S5-S7-AND-UI-2026-12-05.md`. Authorization:
`governance/FINANCE-COMPLETION-AUTHORIZATION-2026-12-05.md`. Decisions:
`ADR-049` (family billing accounts, `F-DP-01 = D`), `ADR-050` (payment
allocation, `F-DP-02 = C`).

- **S2 + S3 — billing accounts and payment allocation.** Account balance is
  derived, never stored; a payment does not move an invoice; allocation is a
  separate confirmed act (FIFO is a read-only suggestion); reversals are new
  audited rows. Migration `d8e4f2a6c1b9`.
- **S4 — package price onto the contract.** Price lives on the package
  **version** (`book_packages.price_amount` + `currency`, nullable); the group
  carries `book_package_id` → `book_packages.entity_id` (application-validated,
  no DB FK); contracting copies `book_fee` + `book_package_version_id` and puts
  the `BOOKS` line on the **first** invoice only. The **current** effective
  version is the price source: an unpriced current version means no fee, never
  a stale price. No `GroupPriceSet`, no package-price override by discount.
- **S5 — book sales.** One financial obligation on the existing enrollment
  contract; quantity `>= 1` with the unit price captured from the request; no
  inventory; product must be active at the group's level (else 422); no active
  contract → 409; sale total `<= 0` rejected (400); invoice number
  `INV-{contract8}-B{token12}` with `BOOKS` lines only. New permission codes
  `finance.book_sale_create` / `finance.book_sale_view` (codes only — **no new
  financial role**).
- **S7 — refund detail.** `refunds.created_by` from API identity (nullable),
  `reason_code` (`DUPLICATE`, `WITHDRAWAL`, `OVERPAYMENT`, `ERROR`, `GOODWILL`,
  `OTHER`) with the free-text `reason` mandatory, `payment_id` enforced (same
  invoice, cumulative ≤ payment amount − prior refunds, and `RT-1` cap). No
  approval workflow, no delete/update. `BR-FIN-029` withdrawn (`GC-4`: no
  `CashSession`); receipts on demand (`GC-7`); no cashier role (`GC-11`).
- **Migration `e9f5a3c2b1d7`** (down `d8e4f2a6c1b9`) — additive, no backfill;
  applied to the dev database `edunova` (87 tables) after a verified JSON
  backup; SQLite **and** PostgreSQL 17.10 scratch roundtrips pass (full chain
  built → downgrade −1 → upgrade → dropped); dev database untouched by the
  scratch run.
- **Verification.** Backend full suite **4,989 passed · 4 skipped · 0 failed**;
  targeted re-runs after the final hardenings 10 + 118 + 93 passed (Finance
  subset 159 passed); frontend **982 passed · 1 pre-existing failure**
  (`Schedule.act08`, untouched file) of 983; `tsc --noEmit` clean. Permission
  seed on the dev database: **206** codes (100 / 100 / 6), **+16 / −0** vs the
  backup, Teacher still holds no financial code.
- **Out of scope (unchanged).** `S6` entitlement and `PaymentRecordedConsumer`
  (stays inactive), `TD-07-A G2` / `GroupPriceSet` / `LedgerEntry` /
  `CashSession` / `PaymentRequest`, and the production gate (no production
  environment defined).

### FINANCE REMAINING GAPS — GOVERNANCE CLOSURE (documentation only; no code, schema, API, data, or deployment)

Records: `governance/FINANCE-REMAINING-GAPS-CLOSURE-DOSSIER-2026-12-05.md`,
`governance/PRODUCTION-DEPLOYMENT-GATE-DEFINITION-2026-12-05.md`,
`governance/FINANCE-S6-ENTITLEMENT-ACTIVATION-BRIEF-2026-12-05.md`,
`governance/TD-07-A-G1-TECHNICAL-DESIGN-REVIEW-2026-12-05.md`.

- **Four of the seven items were never implementation gaps** and are now
  formally closed against their existing decisions: `GroupPriceSet`
  (`CLOSED — SUPERSEDED`: `ADR-030 R-7`, replaced by the implemented `S4`
  package-version pricing) · `LedgerEntry` (`CLOSED — REJECTED`: `ADR-035
  §3/§4/§11`, `ADR-049 D-5`, `ADR-050 A-9`) · `CashSession` (`CLOSED —
  WITHDRAWN`: `GC-4`/`P3-D1`, `BR-FIN-012/025–029`, `ADR-049 D-10`) ·
  `PaymentRequest` (`CLOSED — REJECTED`: `ADR-035 §4/§11`, `ADR-050 §9`).
  Evidence probe on the dev database (`e9f5a3c2b1d7`): none of
  `payment_requests`, `ledger_entries`, `cash_sessions`, `credit_transfers`
  exists (`to_regclass` is null).
- **Production gate is now defined and executable** (entry criteria,
  preflight, verified backup, `alembic upgrade head` only, post-checks,
  read-only smoke, evidence package, forward-fix policy) but **NOT EXECUTED**:
  no production environment, executor, or verifier is defined.
- **`S6` is decision-ready**: `F-DP-06=A` is owner-signed but Board
  ratification is pending, the router has no production startup call site,
  no outbox worker runs, and `GroupSessionCountResolver` still returns the
  literal 8 — activating now would implement the rejected 8-lesson rule.
  `ADR-047 §7.1` keeps `ND-1/3/9/14/15` open (partial payment, refunds,
  minimum payment, billing-account and allocation interaction).
- **`TD-07-A G1` review prepared, `G2` still `NOT APPROVED`**: the ratified
  baseline hash still matches (`8b0346e2…98fc`), `PO-08` provenance is closed
  by owner attestation, the `D-07-01…D-07-09` open decisions carry concrete
  engineering recommendations, and three owner decisions (`D-07-04/07/08`)
  are required before `G2`. Recommendation: keep `G2` closed until a real
  long-running-operation consumer exists — there is none after
  `GroupPriceSet` was withdrawn.
- **Unchanged:** `R1.6`, `ADR-035`, `ADR-049`, `ADR-050`,
  `DOMAIN_EVENT_CATALOG`, and all historical records; no code, schema, API,
  permission, data, or deployment change.

### FINANCE REMAINING GAPS — OWNER SIGN-OFF OF THE RECOMMENDED CLOSURE (documentation only)

Record: `governance/FINANCE-REMAINING-GAPS-OWNER-SIGNOFF-2026-12-05.md`.

- The owner answered the presented recommendations with **«موافق اكمل»**
  (2026-12-05). Recorded with a narrow reading: agree with the recommended
  path and finalize the closure records as-is. It is **not** Board
  ratification of `F-DP-06=A`, **not** a decision to open `S6`, **not** a
  `TD-07-A G2` approval, and **not** an implementation authorization.
- Status effect: the four items stay `CLOSED` by their existing decisions;
  the production gate stays `DEFINED—NOT EXECUTED`; `S6` moves from
  `PREPARED` to **`CLOSED — DEFERRED BY OWNER (OPTION C)`** (stays inactive);
  `TD-07-A G2` is **`CLOSED FOR NOW BY OWNER`** with the gate itself still
  `NOT APPROVED`.
- Recorded as still open (not changed by this sign-off): Board ratification of
  `F-DP-06=A`; `F-01 / AB-01` (`NOT RATIFIED`); `GOC-Q1` (operational-period
  identity, `OPEN`); `G1…G5` for `GroupSessionPlan`; and `D-07-04/07/08`.
- One owner instruction can reverse the `S6`/`G2` status lines; the four
  items closed by existing decisions cannot be reopened without a Board
  decision plus an ADR.
- No code, schema, migration, API, permission, data, or deployment change.

### RATIFICATION INSTRUMENTS PREPARED — `AB-01` AND `F-DP-06` (unsigned; no status change yet)

Records: `governance/AB-01-GROUP-FINANCE-BOUNDARY-RATIFICATION-2026-12-05.md`,
`governance/F-DP-06-ENTITLEMENT-SLICE-RATIFICATION-2026-12-05.md`.

- **`AB-01` (Group→Finance boundary).** Unsigned instrument recommending
  option **B constrained** by `C-1…C-7`: read-only, port in the application
  layer implemented in infrastructure, narrow scope (S4 price resolution
  only), current version only, historical capture on the contract, no
  `GroupPriceSet`, and any other shape (A/C/D, events, integration contract)
  needs a new decision. If signed, `AB-01` becomes `RATIFIED` and the shipped
  S4 read (Finance reads `enrollments → groups → book_packages`, read-only)
  becomes a ratified boundary instead of an unregistered practice.
- **`F-DP-06` (entitlement slice).** Unsigned instrument ratifying the owner's
  decision **A** through `D-1…D-6`: no 8-lesson rule, count from the Group
  session configuration, `1750 DA = 8` illustrative only, no amount→sessions
  formula, Finance/Enrollment/Group boundary preserved, `ADR-047` unchanged.
  If signed, `F-DP-06` becomes `RATIFIED` and action #2 of the 2026-12-04
  instrument closes; `S6` stays `CLOSED — DEFERRED BY OWNER (C)` and
  `P2…P8` remain open.
- **Both are `PREPARED — UNSIGNED`.** No register status changed, no gate
  opened, no code/schema/API/permission/data/deployment change.

### RATIFICATION — `AB-01` AND `F-DP-06` SIGNED (Architecture Board, owner as project representative) — documentation only

Records: the two signed instruments (updated in place) and
`governance/GOVERNANCE-REGISTER-STATUS-ENTRY-2026-12-05.md`.

- The owner ratified the two prepared instruments with
  **«أعتمد AB-01 = B مقيَّداً وF-DP-06 = A»** (2026-12-05), recorded under the
  same precedent as `GC-1` (`Architecture Board — PROJECT OWNER`,
  `FINANCE-GC-1-BOARD-RATIFICATION-2026-12-04.md`). Both were prepared
  unsigned (`7eab5f1`) and signed the same day; **no third-party signature is
  claimed**.
- **`AB-01` → `RATIFIED — OPTION B (CONSTRAINED BY C-1…C-7)`.** The shipped S4
  read (Finance reads `enrollments → groups → book_packages`, read-only,
  through an application-layer port) is now a ratified boundary. Anything
  outside the constraints — option `A`, `C`, `D`, events, or an integration
  contract — still needs a new Board decision.
- **`F-DP-06` → `RATIFIED — A (D-1…D-6)`.** Action #2 of the 2026-12-04
  instrument closes and `S6` condition `P1` is satisfied. **`S6` stays
  `CLOSED — DEFERRED BY OWNER (OPTION C)`**; `P2…P8` remain open; no consumer
  is activated.
- The dated register entry records both statuses **without rewriting**
  `R1.6` or `OWNER-DECISION-INSTRUMENT-2026-12-04`, which remain as published;
  any future `R1.6` revision must carry the statuses forward. Addenda were
  appended to the gaps dossier, the sign-off instrument, and the `S6` brief.
- No code, schema, migration, API, permission, data, or deployment change.

### `S6` ACTIVATION DECISION PACK PREPARED (decision framing only; no activation)

Records: `governance/S6-ACTIVATION-DECISION-PACK-2026-12-05.md`; a dated
correction addendum in the Group-offer brief.

- `P1` is satisfied by the `F-DP-06` ratification; `P2…P8` remain open and
  **`S6` stays `CLOSED — DEFERRED BY OWNER (C)`**.
- **Scope (`P3`)**: `A` (invoice-only) recommended; `B` depends on `ND-14/15`,
  which `ADR-047` keeps deferred; `C` is the current state.
- **Business decisions (`P2`)** framed with recommendations: `ND-1` = full
  settlement through the already-published `InvoiceSettled` (the current
  consumer implicitly does "first payment", the behaviour `ADR-047` forbids
  without a decision); `ND-3` = no automatic effect in `V1` (recorded as a
  known gap); `ND-9` not needed with full settlement; `ND-14/15` stay
  deferred; `ND-22/23` recorded as known gaps.
- **`GroupSessionPlan` requirements** for the resolver: read contract
  (`{session_count, period_key, plan_version_id} | None` — no default, no 8),
  required Group data, snapshot-on-creation, and `GOC-Q1` options with the
  billing period recommended (the only ratified cadence).
- **Boundary flag**: `AB-01` covers Finance→Group only; Enrollment→Group needs
  a separate Board item (`AB-02` candidate).
- **Gate-name collision flagged**: the Group-offer path uses `G1…G5` names
  shared with `TD-07-A`, whose `G2` is closed; the pack recommends a separate
  design path with the same names, no `TD-07-A` reopening, and asks for
  written confirmation before `G1`.
- **Correction recorded**: `GC-1=B` is ratified since 2026-12-04; the
  Group-offer brief's "pending" references are stale (append-only addendum).
- No code, schema, API, permission, data, migration, or deployment change;
  `S6` status unchanged.


## [Unreleased] — 2026-12-04

### FINANCE `GC-1` — OWNER DIRECTS MONTHLY BILLING (business decision only; Board ratification pending; no code/schema/API change)

Record: `governance/FINANCE-GC-1-BILLING-CADENCE-DECISION-2026-12-04.md`.

- The owner chose **B — monthly recurring billing as documented** (`BR-FIN-001`
  per active enrollment, `BR-FIN-003/006` 30-day period / 15-day due /
  pro-ration). The shipped one-shot invoice becomes transitional; the
  documented rules are **not** retired.
- Ten sub-questions are recorded as **open** with evidence status, options and
  a proposed default each. `Q7` is flagged as the highest risk: whether
  `base_amount` means the monthly fee or the contract total.
- **Answers signed in session (same date):** `Q1` calendar month · `Q2`
  calendar days · `Q3` issue + 15 · `Q4` pause stops future invoices, no
  retroactive credit · `Q5` manual command first · `Q6` derived overdue, no
  enum change · `Q7` **explicit `monthly_amount`; `base_amount` unchanged** ·
  `Q8` no retroactive billing · `Q9` registration fee once, discount per
  period · `Q10` two decimals, half-up.
- Technical design proposal (not ratified): 
  `governance/FINANCE-GC-1-MONTHLY-BILLING-TECHNICAL-PROPOSAL-2026-12-04.md`
  — additive `monthly_amount` + `period_start/period_end`, a partial unique
  index for idempotency, `IssuePeriodInvoices`, calendar-day pro-ration, and
  seven Board questions.
- No implementation is authorized. The next gates are Board ratification of
  `GC-1=B`, then a separate implementation authorization.
- Board ratification pack prepared:
  `governance/BOARD-RATIFICATION-PACK-FINANCE-GC-1-2026-12-04.md` — one
  decision package (`R-1…R-12`), seven Board questions with recommendations,
  risk/rollback, and a signature block.

### FINANCE EXPANSION — DISCOVERY & DECISION DOSSIER (documentation only; no code, schema, API, or permission change)

Record: `governance/FINANCE-EXPANSION-DISCOVERY-DOSSIER-2026-12-04.md`.

- Resolves the `V1.1`/`v1.2` name collision in writing: **v1.1 = refunds
  (implemented, BCMP-014)**; **v1.2 = refund residuals (deferred)**;
  **Business Model Expansion (BTR) = the open scope**, named `FIN-EXP` here.
- Inventories the live Finance surface from the tree at `7448e93`: 4
  aggregates, 13 paths / 15 operations, 9 permission codes, no line items,
  no payer, no allocation, no pricing, no book bridge.
- Records 13 gaps (`FIN-EXP-01…13`) with file:line evidence, the deciding
  authority, and the dependency order. States plainly that **no substantive
  Finance code remains that does not require a business decision**.
- Corrects one stale audit claim: guardian is now an entity
  (`guardians` + `student_guardians.relationship`), not two text columns —
  but it still carries **no financial field** per `ADR-037 §18.7` / `OD-8`.

No implementation authorization is granted or implied.

### FINANCE V1 ACCEPTANCE — P2-5 RECEIPT LIST STATE SEPARATION (P2-4 verified; no schema, migration, API, or permission change)

The owner selected **Finance V1 now** in session. Record:
`verification/FINANCE-V1-ACCEPTANCE-2026-12-04.md`.

- **P2-4 verified closed** — the contract and student-account reads return every
  row (no pagination), and both screens resolve names through paged
  `/enrollments` + `/students` walks. The page-two regression test passes.
- **P2-5 corrected** — the earlier delta marked it closed, but a failed
  `GET /receipts` still left the screen on “Loading receipts…” forever. The list
  read now has its own error state, and error / loading / empty are distinct.
  A regression test pins the `404` path.

Verification: **958 frontend tests / 62 files**, `tsc -b --noEmit` exit 0;
**183** backend Finance V1 tests. Finance v1.1, Finance v1.2,
`PaymentRecordedConsumer`, `GroupPriceSet`, and book sales remain
unauthorized.

### UI DECISIONS — X-DP-06 ITEMS 1/2 (guardian header + entry-point labels; engineering decision under owner delegation, no schema/API/permission change)

The owner delegated the technical decisions in session on 2026-12-04. Under
that delegation — not as a substitute for any business or board act — the safe
remainder of `X-DP-06` was implemented and recorded in
`governance/DECISION-MEMORANDUM-2026-12-04.md`:

- **Item 1 (guardian header)** — `StudentDetail` shows **“Not registered”**
  instead of an em dash when `guardian_name` / `guardian_phone` is absent; no
  guardian is ranked or called “primary”.
- **Item 2 (entry-point labels)** — every affordance that already targets
  `/admissions/new` now says **“New Admission”** (shell nav, quick actions,
  dashboard, reception). `+ Enroll` becomes **“+ Enroll Student”** in the
  student header and the empty-enrollment hint. No destination changed and no
  entry point was removed.

Verification: **957 frontend tests / 62 files**, `tsc -b --noEmit` exit 0;
**182** tests across the seven affected files. No backend, schema, migration,
API, or permission change. `X-DP-06` items 5/6 remain recorded decisions, not
code; `X-DP-08`, `BCMP-013`, `PaymentRecordedConsumer`, Finance v1.2 and book
sales remain unauthorized.

### IMPLEMENTATION — SLICE A (X-DP-02 future guard + X-DP-06 items 3/4; no schema, migration, API shape, or permission change)

Implements the owner-authorized slice A, recorded in
`governance/IMPLEMENTATION-AUTHORIZATION-SLICE-A-2026-12-04.md`:

- **`X-DP-02` future sessions** — `_AttendanceRecordValidator` gains invariant 6:
  attendance is refused for a session whose calendar day is after today
  (`INVALID_STATE` → 422). The rule is day-based, so a session later today
  stays recordable. Applies to both the single-record and bulk routes. The
  screen (`AttendanceWorkspace`) disables status controls and Save and shows a
  warning before any request. `ABSENT` behaviour is untouched and `SD-017`
  remains open.
- **`X-DP-06` item 3** — an authenticated unknown path renders a `Not Found`
  surface inside the shell (`frontend/src/screens/NotFound.tsx`); an
  unauthenticated visitor still goes to `/login`.
- **`X-DP-06` item 4** — `Operational Forms` is now a navigation entry gated on
  the existing `operational_form.view` permission.

Verification: **956 frontend tests / 62 files** and `tsc -b --noEmit` exit 0;
**63** focused backend attendance tests (API, bulk, actor RBAC) pass. The full
backend suite was not re-run. `X-DP-06` items 1/2/5/6, `X-DP-08`,
`BCMP-013`, `PaymentRecordedConsumer`, Finance v1.2 and book sales remain
unauthorized. Commits are local pending push approval.

### OWNER DECISION INSTRUMENT — 2026-12-04 (business decisions signed; implementation NOT authorized)

Adds `governance/OWNER-DECISION-INSTRUMENT-2026-12-04.md`, recording the
Project Owner's explicit session instruction of 2026-12-04:

| Decision | Owner's choice |
|---|---|
| `I004-PQ-1` | **A — `FULL-BASIS-SATISFIED`** |
| `F-DP-06` | **A — no 8-lesson rule** |
| `F-DP-03` | **approve the three-layer direction** (price on `BookPackage`; `Group` assigns; level transition carries the next package and book fee) |
| `X-DP-01` | **A — keep `OD-3`, no guardian ranking** |
| `X-DP-02` | **block future-session attendance; defer `ABSENT`** |
| `X-DP-06` | **the six recommendations** |
| `X-DP-08` | **B — Phase-0 Discovery only** |

The instrument is business decisions only. `F-DP-03`'s eight sub-questions,
`PQ-2`/`PQ-3`/`PQ-9`, `UVR`, and `F-DP-01/02/04/05` remain open. Board
ratification for `F-DP-03` and `F-DP-06`, and the Board exception for
`X-DP-08`, remain pending. No code, schema, migration, API, permission, data,
`PaymentRecordedConsumer`, Finance v1.2, book sales, TD-07-A G2, or BCMP-013 is
authorized.

### OWNER DECISION RECORD — ADDENDUM 1 (recommendations only; NOT RATIFIED; no implementation authorization)

Adds `governance/OWNER-DECISION-RECORD-2026-12-04-ADDENDUM-1.md`, covering
`X-DP-02`, `X-DP-06` and `X-DP-08`:

- `X-DP-02` future sessions — **recommends blocking attendance on a future
  session**, allowing today and past corrections; says nothing about the
  100-row bound.
- `X-DP-02` `ABSENT` — **recommends deferring `SD-017`** and keeping the current
  non-consuming behaviour as a temporary, unratified implementation fact.
- `X-DP-06` — recommends keeping all seven student-creation entry points and
  unifying labels; a `Not Found` surface for authenticated users; an
  `operational_form.view` nav entry; removing the administrative wizard's
  manual Finance step in favour of the Finance handoff; and list-first
  archive/deactivate (never bulk delete) for test debris.
- `X-DP-08` — recommends **B: Phase-0 Discovery only**, with a hard scope limit
  and an explicit `I004-PQ-1` / `F-DP-06` dependency; `BCMP-013` remains
  unauthorized.

No recommendation is signed or ratified. No code, schema, migration, API,
permission, data, `PaymentRecordedConsumer`, Finance v1.2, book sales,
TD-07-A G2, or BCMP-013 is authorized.

### OWNER DECISION RECORD — 2026-12-04 (business decisions only; NOT RATIFIED; no implementation authorization)

Adds `governance/OWNER-DECISION-RECORD-2026-12-04.md`, capturing four
session inputs without ratifying any of them:

- `DR-2026-12-04-01` (`I004-PQ-1`) — **recommends A, `FULL-BASIS-SATISFIED`**;
  B is excluded as currently defined (violates ratified `SD-026-D-2`) and C is
  not decision-ready. Awaits the owner's signature.
- `DR-2026-12-04-02` (`F-DP-06`) — **owner selected A: no 8-lesson rule**;
  `ADR-047` unchanged and `PaymentRecordedConsumer` stays inactive.
- `DR-2026-12-04-03` (`F-DP-03`) — **owner direction**: book price lives on
  `BookPackage`; `Group` assigns the package; level transition carries the
  next-level package and the next book fee. The record separates this target
  rule from current code (no package price, no group–package link, promotion
  only transitions status) and lists eight open sub-questions. `PD-3`/`R1.6`
  remain unchanged.
- `DR-2026-12-04-04` (`X-DP-01`) — **recommends A, keep `OD-3`**: no guardian
  ranking. B reopens a frozen decision; C would give the guardian relationship
  financial meaning, which `ADR-037 §18.7` forbids. Awaits signature.

No record is signed. No code, schema, migration, API, permission, data,
`PaymentRecordedConsumer`, Finance v1.2, book sales, TD-07-A G2, or BCMP-013 is
authorized.

### P1-3 TOKEN REFRESH — 2026-12-04 (Category A repair; no schema, migration, API, or permission change)

Commit `e472c14`. The API client now recovers an expired session instead of
letting it die:

- On a `401`, `ApiClient` exchanges the in-memory refresh token at
  `POST /api/v1/auth/refresh` and replays the original request **once**.
- The exchange is **single-flight**: refresh tokens rotate with replay
  protection, so concurrent 401s await one in-flight exchange rather than each
  spending the same token.
- A refused refresh (401/403 or a malformed body) clears the tokens and calls
  the auth-failure handler; `AuthContext` registers it to drop the cached user,
  so the guard redirects instead of rendering a session that no longer exists.
- A 5xx or network fault during refresh leaves the session intact for a later
  retry. A failed login never attempts a refresh.
- The replay applies to `request()`, `postBinary()` and `getBinary()`; the
  refresh call itself uses bare `fetch`, so it cannot recurse.

Verification: 4 new client tests (replay, single-flight, refusal, login) and 1
new auth-context test; **full frontend suite 946 passed in 61 files**, `tsc -b
--noEmit` exit 0. `verification/PA-01-ACCEPTANCE-DELTA-2026-12-04.md` §12 records
the currency change; its §2 counts remain the measurement at `cd9a89b`.

### OWNER DECISION PACK — 2026-12-04 (decision support only; no decision, technical design, or implementation authorization)

Adds `governance/OWNER-DECISION-PACK-2026-12-04.md`: one navigator over the
decisions that block completion, with six finance/books decision sheets
(`F-DP-01…06`), the entitlement registers (`I004-PQ-1…11`, `I004-UVR-1…11`),
and eight cross-cutting sheets (`X-DP-01…08`) covering guardian ranking,
future-session attendance, roles, principal→teacher, scope/workspace, pilot IA,
data hygiene, and scheduling demand.

The pack records **no decision**. It namespaces the colliding `D-1…D-8` sets
(`CPR-D-*`, `P0C-D-*`) and separates business decisions from technical design
and implementation. Every sheet ends with a signed-record slot; marking an
option in the document has no effect. TD-07-A G1, book sales, Finance v1.1,
`PaymentRecordedConsumer`, ADR-045 T6/T7, payroll, and BCMP-013 remain outside
the pack and unauthorized.

### RECORD CORRECTION AND PA-01 DELTA — 2026-12-04 (documentation only; no code, schema, migration, API, permission, or database change)

Append-only correction of three control-record statements, plus a read-only
re-measurement of `EDUNOVA_PA_01_PRODUCT_ACCEPTANCE_AUDIT.md`. The original
records are preserved verbatim; this entry records currency, not history.

- **I-004.** `PROJECT_STATUS.yaml`, the reconciliation `§9 item 7`, and the
  previous handoff line saying "choose Path A or Path B" are superseded in
  currency: `backend/governance/I-004_DECISION_0.md` records **Path B selected
  2026-09-20** under the Project Owner as Operative Architecture Authority, with
  **implementation authorization NOT granted**. What remains open is `PQ-1`
  (sufficiency predicate), `PQ-2…PQ-11`, and the UVR semantic definition. This
  entry does not decide whether the queue's later date displaces Decision 0; it
  asks the owner to confirm that Path B stands and PQ-1 remains open.
- **Finance naming.** Three scopes share `V1.1`/`v1.2`: **AR-Refunds**
  (ADR-040, ratified/frozen), **Business Model Expansion** (BTR V1.1, deferred),
  and **Refund Residuals** (ADR-043's "v1.2", not authorized). "Finance v1.2"
  is not a defined scope.
- **PA-01 delta.** `verification/PA-01-ACCEPTANCE-DELTA-2026-12-04.md`
  re-measures every §19 finding against HEAD `cd9a89b`. CLOSED: P0-1, P0-2,
  P0-3, P1-1, P1-2 (act R-2.2), P1-4, P1-5, P1-6, P2-3, P2-4, P2-5. PARTIAL:
  P0-4, P1-7, P2-2, P2-7, P2-9. OPEN: P1-3, P2-1, P2-6, P2-8. The delta is
  code-level only; it is **not** a product-acceptance verdict.
- **Decision-ID collision recorded.** `CURRENT-PILOT-REASSESSMENT.md` uses
  `D-1…D-5` and `P0-CORE-COMPLETION-AUDIT.md` uses `D-1…D-8` for different
  sets; a decision pack must namespace them.
- **TD-07-A.** `TD-07-A-FINALIZATION.md` is unchanged; SHA-256 re-verified as
  `8B0346E2…98FC`. Group-pricing register Revision 1.6 closes PD-8 only (and C6
  in limited scope); G1 remains NOT COMPLETE, G2–G7 NOT APPROVED, readiness
  **C — NOT READY**.
- **Acceptance worklist after the delta:** the only remaining Category-A repair
  is P1-3 (exchange the stored refresh token). The centre of gravity is now
  owner/board decisions, not implementation.

Files: `verification/PA-01-ACCEPTANCE-DELTA-2026-12-04.md` (new),
`verification/PROJECT-STATE-RECONCILIATION-2026-12-04.md` (§12 appended),
`CHANGELOG.md`, `HANDOFF.md`, `PROJECT_STATUS.yaml`. No governance approval,
ratification, acceptance, or implementation authorization is implied.

### BACKUP PUSH — 2026-12-04 (owner-approved)

The owner approved the backup push. `release/pilot-sprint1-task2-metadata-fix`
was pushed to `origin` (`github.com/belhocineabdo32-source/edunova-erp`) as a
new remote branch, upstream tracking set, remote head `0016c6d`. No history
rewrite, no force, no tag, no release, no PR. The "nothing pushed" line in the
completion entry below records the state *before* this act.

### FINANCE / SCHEDULE COMPLETION AND THE FIRST FULL BACKEND GATE — 2026-12-04 (follow-up; no schema, migration, API, or permission change)

Closes the first verified full backend run and the remaining finance/schedule
defects that were both reproducible and free of governance decisions.

**Demo seed (new commit `82525a2`).** The demo seed constructs command handlers
directly. Five constructors had since gained a `DomainEventDispatcher` — and
`RecordPaymentHandler` the contract repository used to resolve the enrollment
correlation — while the seed still called the old signatures. Nothing
type-checks those calls, so the whole demo suite failed at run time
(**17 failed**: 8 learning-window, 9 seed). The five seed sites and five stale
sites in `scripts/smoke_finance_refunds_pg.py` are corrected.
`tests/scripts/demo/test_demo_handler_wiring.py` now binds every
`*Handler(...)` call in `scripts/demo` and `scripts/` against the live class
signature, so the next constructor change fails at test time, naming the file,
line, and missing argument. It lives under `tests/` because
`test_the_demo_has_exactly_one_entry_point` forbids runnable modules inside
`scripts.demo`.

**Paged joins (`fe3fbfd`, `64f4884`).** List reads default to 20 rows and cap
at 100, so a single unpaged call returns a prefix and every join past it
renders a plausible fallback for a row that exists. `src/api/pagination.ts`
now exposes the offset walk and a page-number walk (the teachers list returns
`{items, page, pages}`). Used by the contracts list, the contract form's
enrollment/student pickers, student accounts' groups, the weekly schedule's
lessons and groups, and the schedule's teacher filter. PA-01 P2-4 ("finance
screens do not resolve student names") is closed by this: the unresolved
contracts were rows outside the first enrollment page. Four tests pin rows
that only exist on page two.

**Curriculum gate (`3ee2950`).** PA-01 P0-3. `AdmissionEnroll` gated the
curriculum read on `curricula.view`, a phrase with no grant behind it:
`/api/v1/curricula` enforces `curriculum.view`, and `seed_identity_roles.py`
grants only that. The gate never opened, the fetch short-circuited to
`noop()`, and the curriculum stayed hidden from every principal. The screen
and its fixtures now use the enforced code; a test holds exactly the backend's
academic family and asserts the request and label. No permission was created,
renamed, or reassigned.

**Verification.** Full backend suite on the isolated `edunova_test`
(`localhost:5433`): **4878 passed, 4 skipped, 0 failed**, exit 0, 20m 02s.
Alembic on the disposable `edunova_alembic_check` (`localhost:55432`):
`upgrade head` (81 tables, I-002/I-003 present) → `downgrade v5e6f7a8b9c0`
(removed) → `upgrade head` (restored) → database dropped; no credentials
printed. Frontend: **61 files / 941 tests passed**, `tsc -b --noEmit` clean.
Ruff clean on the touched backend files. The TD-07-A baseline SHA-256 still
verifies. Branch `release/pilot-sprint1-task2-metadata-fix`, HEAD `3ee2950`,
no upstream, nothing pushed.

### FRONTEND GATE REMEDIATION — 2026-12-04 (follow-up; no backend change)

Commit `4b57560` closes the 10 frontend failures recorded by the preservation act. The admission test fixture now seeds `subject_id` on the Program row (the authoritative shape the screen uses to narrow Programs after a Subject is chosen); without it the Program selector emptied and the submit guard rejected every create. `GroupsList` now offers the whole Level catalogue with Program-qualified labels and narrows once a Program is chosen, matching R-2.1 and the PA-01 finding; the program-gated disabled Level filter is removed. Verification: **58 files / 936 tests passed, 0 failed**; `tsc -b --noEmit` clean. No backend, schema, migration, or permission change.

### REPOSITORY PRESERVATION — 2026-12-04 (follow-up to the reconciliation; zero application changes in this entry)

The 251-entry working tree recorded in the reconciliation section below is preserved in Git: `8dc4f57` (DSN removal + `env.py` hardening), `d269eaa` (`node_modules/` ignored), `2aee337` (control-record reconciliation), `ab9f2d3` (expired password removed from tracked scripts and the historical review), `ebe3c94` (95 governance/certification/verification files, including the ratified TD-07-A baseline), `fce032a` (146 backend files), `e5030d3` (68 frontend files), `6ba6beb` (`tsconfig.tsbuildinfo` untracked), `7ce2383` (ADR-046/047 indexed). HEAD after the preservation commits is `7ce2383`; the working tree was clean before this control-record update; the branch has no upstream and nothing was pushed. The TD-07-A baseline SHA-256 still verifies as `8B0346E2…98FC`. The exposed database password no longer authenticates on the local instance; the current password exists only in the ignored `backend/.env`; no tracked file contains either value. Verification: backend targeted **258 passed, 2 warnings**; frontend typecheck **PASS**; frontend suite **926 passed, 10 failed** in `AdmissionGuardianReference.test.tsx` (9) and `GroupsWorkspace.act30.test.tsx` (1), failures open; full backend suite and Alembic tests **NOT RUN**. This entry does not certify any feature, approve any gate, or authorize a push.

### PROJECT STATE RECONCILIATION — 2026-12-04 (documentation-only; zero code/schema/API/migration/permission changes)

Synchronizes the project-control record with the state verified by a context-recovery audit. This is not a release, not a feature act, and not an implementation authorization. Report: `verification/PROJECT-STATE-RECONCILIATION-2026-12-04.md`.

**Repository.** Branch `release/pilot-sprint1-task2-metadata-fix`, HEAD `1438348cca896d1c5cd60113451739e882ad1a75` at audit start (2026-11-21, one commit ahead of `feat/frontend-ux-01` `dd509a6`; `main` at initial history `8cd7379`; no upstream configured); HEAD is now `d269eaa` after two follow-up commits. Working tree: **251 entries at audit start — 167 modified, 84 untracked, 0 staged** (255 after this reconciliation's own edits; **252 after the follow-up commits and immediately before this documentation commit**); tracked diff **+8,418 / −983 lines** at audit start; `node_modules/` is now ignored by `d269eaa`. Security commit `8dc4f57` removes the DSN from the current tree; the credential remains in history pending rotation.

**Sprint 1.** Task 2 is committed (`1438348` registers `lesson_entitlements` / `attendance_consequences`). Task 3 migration validation on an isolated PostgreSQL 17.10 copy is recorded as PASS in session evidence. Task 4 identified that Alembic tests could target the original `edunova` database because `env.py` ignored a programmatic URL. Task 4B verified that **`HEAD:backend/alembic.ini` line 89 contains a plaintext DSN with an embedded password**. Task 4C hardens `backend/alembic/env.py` (reject file-level `sqlalchemy.url`, honor programmatic URL, reject conflicts); the removal and hardening remain **uncommitted and not test-verified**. The full backend/frontend suites and the Alembic tests were not re-run for this reconciliation.

**Governance.** TD-07-A G0 is closed (2026-11-18; baseline SHA-256 `8B0346E2…98FC` verified). G1 was executed on 2026-11-20 but is **NOT COMPLETE** (15 findings F-07-01…15, 9 open decisions D-07-01…09, 7 blocking issues B-01…07). G2–G7 are **NOT APPROVED / NOT RATIFIED / NOT AUTHORIZED**; R1.6 is **UNCHANGED**; overall readiness is **C — NOT READY**. I-004 remains blocked on the Board's Path A/Path B choice and the sufficiency predicate; the `PaymentRecordedConsumer` is a stub with a hardcoded `total_lessons = 8` fallback and must not run. UVR conversation approvals are **NOT RATIFIED**; the semantic definition remains **OPEN**. ADR-045 T0–T5 are implemented; T6/T7/payroll remain **NOT AUTHORIZED**.

**Documentation status.** `HANDOFF.md`, `CHANGELOG.md`, and `PROJECT_STATUS.yaml` were stale (last entries 2026-09-03 / `updated: 2026-08-14`). This entry and the corresponding HANDOFF/PROJECT_STATUS entries record the gap without rewriting historical rows. The TD-07-A baseline and ADR-046/047 governance documents are **untracked** in Git; the 8.4k-line working tree is the primary delivery risk.

---

## [Unreleased] — 2026-09-03

### ACT-16 — REALISTIC DEMO DATA (seed data; execution order item 42) — CLOSED / PASS

Closes the **last item in the execution order** and, with it, the ready set. Consumes Product Truth V3 §27/§30 safe-list **item 11** — the only safe-list item that carried a **precondition** rather than a caution, and the precondition was satisfied before the first row was written. Class READY; the gate was ACT-16's own DB-write authorization, **granted by the owner on 2026-09-03 and thereby discharged**. Report: `verification/EDUNOVA_V3_ACT_16_VERIFICATION_REPORT.md`. Audited by the owner's reviewer on 2026-09-03: **PASS / CLOSED**.

**The authorization is an ENGINEERING authorization** — explicitly *"NOT a product ruling"* and *"DEMO DATA ONLY… DATA SEEDING, not application feature development"*. It **has no file under `governance/`**: it was delivered in-session, so the report transcribes its load-bearing clauses §2–§9 clause by clause and deliberately does **not** mint a pre-act authorization document after closure, which would backdate a governance instrument. Filing one is the owner's call and would be its own act.

**Zero application change.** **Nothing under `backend/app/` or `frontend/` was written.** No migration, no schema change, no permission code, no endpoint, no frontend file — fields 7/9/10 each say "None" and each held. Everything the act added lives under `backend/scripts/demo/` and `backend/tests/scripts/demo/`.

**What now works:** the demo tenant holds data created by the **shipped commands**, so an acceptance gate can be walked honestly for the first time — a demonstration no longer requires a human to type a plausible history in by hand, and nothing in it was fabricated by a script that bypasses the domain.

1. **One entry point, proved structurally rather than promised.** `python -m scripts.seed_demo_data` is the only way in. The scenario lives in `backend/scripts/demo/` across 12 modules with **no `__main__.py`**, **no module that contains its own `__main__` block**, and exactly two callers of `seed_all(` anywhere under `backend/scripts/` — `scripts/demo/runner.py` and `scripts/seed_demo_data.py`. §5's *"do NOT create a parallel database initialization architecture"* is therefore honoured by construction: there is no second door to close.
2. **Certified application handlers wherever one exists**, with **one** unavoidable exception — the legacy `users` anchor row, which no certified handler owns. It is written directly and **documented at its site** in `scripts/demo/staff.py`, which is what §5's closing sentence asks for rather than a silent shortcut.
3. **§2 tenant proof executed before any write.** The seed resolves the tenant, proves it is the dedicated demo tenant, and raises `DemoTenantNotProven` otherwise. Three distinct refusal paths — no school, wrong name, wrong contact email — are pinned by test, each asserting the message names **ACT-16 §2** and, more importantly, that **no row was written** on refusal.
4. **§7 idempotency, measured on the live dev database.** Two consecutive runs reported **identical** results: **§6 tenancy verification PASS · 67 tenanted tables scanned · 2031 demo-tenant rows across 61 tables · 51 returned ids confirmed in the demo tenant · 18 immutable tables digest-checked**.
5. **§4's prohibitions held by digest, not by inspection.** All **18** forbidden tables are byte-identical before and after, hold **zero** demo-tenant rows, and are each asserted to still **exist** — so a forbidden surface cannot pass the check by quietly disappearing from the schema. **OD-G7 was not changed and not reinterpreted**: occupancy remains ACTIVE enrollment plus `current_group_id`, capacity remains a declaration, nothing is enforced, and no occupancy figure is computed anywhere in the act.
6. **§8 kept bounded and internally consistent.** The virgin-schema in-test census is **118 demo-tenant rows across 44 tables**, against *"do NOT create thousands of rows"*. Every `admission_request_status_history` edge is walked through the **shipped** A1 §19.4 transition matrix, so no impossible state combination can be seeded even by a later well-meaning edit.

**Tests: `backend/tests/scripts/demo/test_seed_demo_data.py` — 12 functions / 14 cases, passing under both fixed and random ordering.** Field 11 asked for three tests; **twelve facts** are tested, because §9's enumeration of the facts **was truncated in delivery by a stream interruption**. Facts (1) and (2) are the only two known verbatim; the remaining ten were derived from the authorization's own clauses. The report discloses that derivation rather than presenting it as quotation.

**The tests re-read the database instead of trusting the seed's own report**, and migrate their own scratch database (`edunova_test_act16`) through Alembic rather than using `Base.metadata`. That is not a preference: `Base.metadata` registers only **57 of the 77 live tables**, so a metadata-derived fingerprint would silently skip 20 of them — several forbidden — and the check would pass by not looking.

**THE SECOND-TENANT EVIDENCE COMES FROM THE TEST DATABASE, NOT FROM THE LIVE ENVIRONMENT.** The dev database holds **one** school. A live run there can prove the seed wrote nothing *outside* the demo tenant; it **cannot** prove that a second tenant was *protected*, because there is no second tenant to protect. The test fixture provisions a **second school**, gives it rows of its own, and asserts they are byte-identical afterwards with every id still resolvable. The seed's live report states this limitation in its own words rather than overclaiming.

**Gates.** Backend **`4457 passed, 4 skipped`, exit 0**. Ruff **clean** on `backend/scripts/demo/` and `backend/tests/scripts/` — the 4 findings in `scripts/seed_demo_data.py` (I001 ×3, B009) are **pre-existing and were left untouched**, since fixing them is not in scope. Single Alembic head **`b8c9d0e1f2a3`** unchanged. OpenAPI **167 paths / 226 methods** unchanged. **91** canonical permission codes across **23** families unchanged, plus the authorized-but-unassigned `admission.decide`. Frontend **43 files / 442 tests** untouched — **delta 0**, the load-bearing figure for an act that claims no frontend change.

**Three findings. One was fixed inside the act; two are registered OPEN. Neither of the two is an ACT-16 defect, and ACT-16 does not fix either.**

- **F-16-1 — CLOSED (fixed inside the act).** `certificate_configs` and `receipt_configs` were rewritten on every run, because `ConfigureReceiptHandler` and its certificate counterpart call `apply_update` unconditionally. Fixed **in the seed**, by probing `get_by_tenant` before configuring — deliberately **not** in the handler, since changing a certified handler is application work this authorization does not grant. This is the defect the idempotency test caught, and the reason the two live runs are identical.
- **F-16-2 — OPEN / FOLLOW-UP · `LEGACY-ISSUE: Student model tenant_id mapping mismatch`.** `students.tenant_id` is `NOT NULL DEFAULT ''` (`backend/alembic/versions/e4f8a1b2c9d6_bcmp010_student_modernization.py:47–59`, whose backfill from `school_id` runs **once** at upgrade time while the `''` default stays in force for **every later insert**), yet `backend/app/models/student.py` maps `school_id` only and does **not** map or use `tenant_id`. Direct creation through that legacy model **alone** can therefore produce `tenant_id = ''` — a row associated with **no tenant**, which can **evade tenant fingerprints**. The certified enrollment path sets the tenant information correctly today (`SqlAlchemyStudentRepository` filters and writes by `tenant_id` and refuses `add()` without one), and ACT-16's fixture sets the column explicitly, which is exactly what makes its isolation evidence valid. This is **architectural / legacy-model hygiene and must be handled independently. NOT FIXED** — no model, migration, schema or test was modified for it.
- **F-16-3 — PENDING OWNER DECISION · `DEV-DB: Interrupted ACT-16 seed debris pending owner-approved cleanup`.** A run interrupted at approximately **10:26 on 2026-09-03** left `admission_requests` **`3fba1ed6-a1fa-4590-9e05-6a9e308fffd6`** (CONFIRMED, *Amina Benali*, pointing at **STU-DEMO3** / student uuid beginning `7644bdc3-…`; children: **3** status-history rows, **2** contact attempts, **1** placement test, **0** management decisions — every FK to `admission_requests` is `ON DELETE CASCADE`) and `student_guardians` **`2934d980-e84f-4b05-b694-714376f33298`** (**MOTHER**, *Farida Benali*, STU-DEMO3). The orphan is **inert**: the current seed probes do not adopt it, it does not affect the two-run idempotency result, and the subsequent run created the intended fresh request, which reached **ENROLLED**. **The rows have NOT been deleted.** Deletion is destructive and ACT-16 authorized seeding only, **not** destructive cleanup — the cleanup SQL was **offered, never executed**. **Explicitly NOT debris, and not to be reclassified as such:** the **2026-08-15 CANCELLED** admission request; the **2026-08-28 CONFIRMED** admission request; the guardian row beginning **`9f3a970e-…`** (the seed **adopts** it as Guardian B); and the **four PENDING / PAUSED / WAITING_PLACEMENT enrollments on STU-DEMO1/2/3 dated 2026-08-15..17**. One consequence is worth recording so a later reader does not mistake it for a contradiction: the dev database holds **more** admission requests than the seed creates — the seed's own set is **7** — and the reproducible proof of the seed's shape is the **test module**, not that database.

**Deliberate omissions, each documented in the package** so that no absence can later be read as an oversight: `teacher_subject_capability` (withheld by GOV-11 §3); payroll and `salary`; lesson cancel / postpone / reschedule and recurrence; nonzero `discount_amount`; `CancelContract`; ABSENT attendance; certificate revoke / reissue and template retire; `excel_schema` on T2 definitions; and `document_type`, which is never passed to a generate command. **No refund row was seeded** — §3 permits one *"ONLY if the existing verified finance surface supports a safe demo record"*, the single conditional row in the whole act, so asserting it in the coverage test would convert a permission into an obligation.

**Execution order item 42 is the only line whose status changes.** Items **20–26** remain blocked on withheld owner decisions OD-4…OD-8; **ACT-20** (item 30) on a demand-threshold specification that §8.2 G-2 records as absent from every source; **ACT-29/30/31** (items 38–40) on GOV-04/GOV-05/GOV-10; **Phase 11** entirely on GOV-06 and GOV-07. **No owner decision was taken and no business rule was invented.**

**Files:** `backend/scripts/seed_demo_data.py` · `backend/scripts/demo/` (12 modules) · `backend/tests/scripts/demo/test_seed_demo_data.py` · `backend/tests/scripts/demo/conftest.py`.

**Documentation synchronized by appended dated block, nothing rewritten in place** (ACT-15's method, under §27/§30 safe-list item 10): `verification/EDUNOVA_V3_ACT_16_VERIFICATION_REPORT.md` (new) · `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` (Corrections 6–8) · `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` · `HANDOFF.md` · `PROJECT_STATUS.yaml` · `CHANGELOG.md` (this entry). **The 2026-08-28 block below records ACT-16 (item 42) as blocked on its own DB-write authorization; that sentence is left exactly as written, because it was correct on its own date — the authorization did not exist until 2026-09-03.** This entry supersedes its currency, not its record. **The governance registration itself made zero database mutations.**

---

## [Unreleased] — 2026-08-28

### ACT-13 — SURFACE THE REPAIRED ADMISSION RECORD (frontend; execution order item 7)

Closes the **minimum viable vertical slice** Product Truth V3 scopes — ACT-04, ACT-05, ACT-06, then ACT-13 — at its fourth and last act. Consumes §30 safe-list items 3, 4, 6, 7 and 8; honours §23 **P-06**, **P-07** and **P-11**; class READY, no owner decision required, gate (ACT-04 + ACT-05 + ACT-06) discharged since Phase 2. Report: `verification/EDUNOVA_V3_ACT_13_VERIFICATION_REPORT.md`.

**Why it was still open:** it was **skipped, not blocked.** A code-marker audit across order items 1–16 found every other act carrying 1–25 marked files and `ACT-13` carrying **zero**, while its three prerequisites had been on the wire since Phase 2 (`backend/app/schemas/admission.py:33–34`, `:63–64`, `:74`, `:117`; `backend/app/api/v1/admission.py:878–899`). The backend contract was complete; the entire gap was in the presentation layer, where the Arabic pair **could not be captured at all**, the note read endpoint had **no client function**, and the enrollment cell linked to the whole list rather than to the enrollment.

**What now works:** an applicant recorded in Arabic at the counter keeps their Arabic name, is traceable forward to the enrollment they produced, and carries a readable note history.

1. **Arabic name pair, captured and displayed.** `AdmissionForm.tsx` gains two inputs following the four existing Student surfaces exactly — `dir="rtl" lang="ar"`, `maxLength={100}`, Arabic labels. `AdmissionDetail.tsx` shows the Arabic name as a marked-Arabic secondary line under the Latin primary, and shows **nothing** for a Latin-only request.
2. **P-07 honoured by construction, not by review.** Two independent pieces of state; **no** effect watching the Latin fields; **no** "fill from Latin" control anywhere in the file; a blank input sends `null` rather than a generated string. The `?studentId=` prefill carries the student's **own recorded** Arabic name, like every other prefilled field — nothing is generated from the Latin pair, so it is not derivation.
3. **Forward link that lands where it claims.** Where `enrollment_id` is set, `AdmissionDetail` links to that one enrollment and labels it with the enrollment **number**; where the reference is absent it shows `—` rather than a dead link; where `enrollments.view` is missing it says so honestly rather than falling back to the uuid (**P-06**). Because the app has no enrollment detail route, `EnrollmentsList.tsx` gained `?enrollment_id=` narrowing over the already-existing, already-permission-gated `GET /api/v1/enrollments/{id}` — the same endpoint `ContractDetail.tsx:36` uses. This is narrowing, not a new detail route, and no backend change was needed for it.
4. **Add-only note history, read-only.** The history renders in the server's `created_at ASC` order and is never re-sorted client-side; appending re-reads rather than pushing onto local state, so ordering stays the server's. Per **OD-1 / BR-108** there is no edit and no delete affordance at any layer. `notes === null` (the read failed) and `notes.length === 0` (nothing recorded) render **differently** — collapsing them would let a failed read masquerade as an empty append-only history. Without `admission.view` the history is withheld rather than shown empty.

**Zero backend change.** **Nothing under `backend/` was written.** No migration, no permission code, no endpoint, no schema change — field 7/9/10 each say "None" and each held. The act added **no `POST` call and no mutating handler of any kind**: its additions are one `GET` (`listAdmissionNotes`), two display bindings and one `<Link>`.

**Field 14's six non-goals, asserted absent by test rather than promised** — field 15 names this screen as where the blocked workflow is most tempting to approximate, *"in the one layer nobody thinks of as the domain"*: every `<select>` is enumerated and none offers **any** of the nine lifecycle statuses (ACT-21's decision control legitimately exists, and its six ratified values are a vocabulary disjoint from the statuses); the only `input[type="date"]` is **exactly** ACT-24's `Scheduled date (optional)`, named rather than tolerated by luck; no contact-attempt or follow-up label appears; and no `/recommend/i` label appears outside ACT-24's placement region — a *recommended level* being a placement fact ACT-24 shipped, not the ACT-20 demand recommendation that **remains blocked**.

**Gates.** Backend `4270 passed, 4 skipped` — **delta 0**, the load-bearing figure. `npx tsc --noEmit` clean. Frontend `43 files, 442 tests passed` — **+14**, all new tests in `frontend/src/screens/Admission.test.tsx` (46 → 60); no file added, none deleted, none skipped, none weakened, and exactly one existing assertion **strengthened** (the enrollment link now asserts the number and asserts the uuid is absent). Single Alembic head **`b8c9d0e1f2a3`** unchanged.

**Files:** `frontend/src/api/client.ts` · `frontend/src/screens/AdmissionForm.tsx` · `frontend/src/screens/AdmissionDetail.tsx` · `frontend/src/screens/EnrollmentsList.tsx` · `frontend/src/screens/Admission.test.tsx`.

**The ready set is now exhausted.** Order items 1–14, 16 and 27–37 have all landed. Items **20–26** remain blocked on withheld owner decisions OD-4…OD-8; **ACT-20** (item 30) on a demand-threshold specification; **ACT-29/30/31** (items 38–40) on GOV-04/GOV-05/GOV-10; **ACT-16** (item 42) on its own DB-write authorization; **Phase 11** entirely on GOV-06 and GOV-07. **No owner decision was taken and no business rule was invented.**

**Documentation synchronized by appended dated block, nothing rewritten in place** (ACT-15's method, under §27/§30 safe-list item 10): `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` (Corrections 4–5) · `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` · `HANDOFF.md` · `PROJECT_STATUS.yaml` · `CHANGELOG.md` (this entry). The 2026-08-27 ACT-15 block below is left exactly as written, including its `43 files / 428 tests` figure, which was correct on its own date.

---

## [Unreleased] — 2026-08-27

### ACT-15 — DOCUMENTATION SYNCHRONIZATION (docs-only; authorized by GOV-12)

Discharges Product Truth V3 §25 **PT-C5** (documentation currency) and the bibliographic half of **PT-C6**, under §27/§30 safe-list item 10 and `governance/EDUNOVA_GOV_12_DOCUMENTATION_SYNCHRONIZATION_AUTHORIZATION_ACT.md` §5–§6.

**Method (the acceptance criterion, not a style preference):** every correction is an **appended dated block**. No stale sentence was rewritten, deleted, renumbered or reflowed anywhere in the sweep. A correction that could not be made by appending was out of scope by construction.

**Zero application changes.** No backend, frontend, migration, permission, schema, test or dependency change. Single Alembic head **`b8c9d0e1f2a3`** unchanged; OpenAPI **167 paths / 226 methods** unchanged; backend **4270 passed + 4 skipped** unchanged; frontend **43 files / 428 tests passed** unchanged (all four verified at the close of ACT-27, same date).

**The five stale load-bearing claims, corrected with evidence:**

1. **"56 permissions" → 91.** `OPERATIONAL_CANONICAL_CODES` (`backend/scripts/seed_identity_roles.py:54–179`) holds **91** unique canonical codes across **23** families, plus exactly one authorized-but-deliberately-**unassigned** code — `admission.decide`, in the separate `AUTHORIZED_UNASSIGNED_CODES` constant, held by no baseline role pending GD-5. **No `guardians.*` family exists**: ACT-26 and ACT-27 added zero codes, as ADR-037 §18.9 required.
2. **"no books" → book CONFIGURATION shipped.** `backend/app/api/v1/books.py`; migrations `c3d4e5f6a7b8_add_book_source_resource_type_cefr.py` and `l6a1b2c3d8e9_adr044_phase2_books_configuration.py`; screens `BookProductsList`, `BookProductForm`, `BookProductVersionsList`, `BookPackagesList`, `BookPackageForm`, `BookPackageVersionsList`, plus `SourceBooksList` / `SourceBookForm` and `AcademicCatalog`. **Book sale, price, purchase history, materials and activities remain ABSENT, remain NOT AUTHORIZED, and remain on the do-not-build list. Q-B1 / Q-B4 / Q-B8 remain OPEN.**
3. **"no wizard" → `frontend/src/screens/RegistrationWizard.tsx`** with `RegistrationConfirm.tsx` and `RegistrationWizard.test.tsx`. An addition — the Admissions list/form/detail screens still exist. The intake steps recorded as backend-missing (inquiry, placement test, level decision, the Prospect workspace) are **unaffected and remain OPEN**.
4. **"no schedule UI" → `frontend/src/screens/Schedule.tsx`** with `Schedule.test.tsx`, `Schedule.act08.test.tsx` and `Schedule.act09.test.tsx`. **Group-level schedule and teacher configuration is still absent** — the Group aggregate carries no schedule or teacher field, lessons still carry the teacher — so blueprint gap **U6 remains OPEN** and Board-scoped.
5. **"no student finance hub" → `frontend/src/screens/StudentAccounts.tsx`** with `StudentAccounts.test.tsx` and `StudentAccounts.act11.test.tsx`, over `backend/app/infrastructure/persistence/finance/student_account_read_model.py`. Blueprint gap **U5 is partially discharged on its finance leg only**; its lessons, attendance and assessment legs stay P2/UX_ONLY and **U5 stays open**.

**PT-C6 — the four named authorities, resolved (per GOV-12 §3):** `EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md` **declared absent — superseded** by the Admission V2 reconciliation report; `chat[1].html` **located** as `edunova-erp/chat.html` (30,747,102 bytes — the `[1]` was a browser duplicate-download suffix); **KB-005 declared absent by design** (GOV-06's undelivered deliverable, order item 25); **`ADR-023` was never absent** — `ADR_INDEX.md:14` and §125 point to `governance/GOV-003-REPOSITORY-FIRST-DEVELOPMENT.md`, because `docs/architecture/adr/` begins at ADR-025 and ADR-001…024 live as index entries with their substance in `governance/`. A search for an `ADR-0NN` filename below 025 returns nothing **by convention, not by omission**. **PT-C2 (Operations Center / Work Queue) remains a live OPEN conflict** — locating ADR-023 settles the bibliography, not the product decision, and the owner's withholding of authorization (OD-5) is undisturbed.

**A fifth stale absence claim, inside the PT-C6 row that describes the failure mode:** `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md` **exists** — 33,911 bytes, 2026-08-16, six days after the mandate that could not find it. Corrected by appending; the row is not rewritten.

**Files corrected by appended dated block:** `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md` (new §12) · `governance/EDUNOVA_OPERATIONAL_UX_BLUEPRINT.md` (new §16) · `verification/FULL_OPERATIONAL_UX_AUDIT_REPORT.md` · `HANDOFF.md` · `ADR_INDEX.md` · `CHANGELOG.md` (this entry) · `PROJECT_STATUS.yaml` · `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` · `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md`. Documents that **already** flag the staleness needed no correction, only cross-reference: `verification/EDUNOVA_V3_PRODUCT_REBASELINE_AUDIT.md:340`, `verification/EDUNOVA_V3_PRODUCT_TRUTH_RECONCILIATION.md:171` (CR-8), `verification/EDUNOVA_V3_UX_RECONSTRUCTION.md:71,258` (DC-1).

**Deliberately not corrected:** authorization-scope statements of the form "this act does NOT authorize a registration wizard" (`governance/EDUNOVA_IDENTIFIER_SYSTEM_IMPLEMENTATION_AUTHORIZATION_ACT.md:87`, `governance/EDUNOVA_REGISTRATION_UX_01_D1_SUBJECT_RATIFICATION.md:130`). Those record what an act authorized, not what exists; they were accurate then, remain accurate now, and "correcting" them would falsify the authorization record.

**Changes no product position, resolves no conflict beyond PT-C5 and PT-C6's bibliography, ratifies no capability, closes no gap other than as stated, and writes no code.** **ACT-16 (realistic demo data, order item 42) remains BLOCKED** — it needs its own DB-write authorization, which GOV-12 explicitly does not grant. Order items 38–40 remain blocked on GOV-04/GOV-05/GOV-10; ACT-20 remains blocked on a threshold specification.

---

## [10.79.0] — 2026-08-14

### ADR-044 PHASE 2 BOOKS — TECHNICAL DESIGN RATIFIED (governance only)

Technical Design ratified **exactly as recorded** (append-only annex; zero application changes): 4 aggregates (BookSourceBook/BookProduct/BookPackage/BookPackageItem) + 4 additive tenant-scoped tables; `level_id` ownership columns (no link tables); versioned effective dating (user-set `effective_from`, prepare-ahead, deterministic ≤-today resolution, backdating rejected, explicit retirement with deterministic fallback); historical preservation via version immutability + pinned `product_version_id` + version-id references; API/frontend contracts (as-of reads, version timelines, composition editor); validation matrix; ONE additive downgrade-capable migration strategy (NOT created); test strategy incl. mandatory historical-preservation test; threat model. **Binding interpretation constraints:** membership-only BookPackageItem = technical choice, does NOT close Q-B4; retirement fallback = deterministic resolution, NOT automatic replacement. Q-B1/Q-B4/Q-B8 remain OPEN; ISBN excluded; BookSale OUT OF SCOPE; Finance unchanged; tenant isolation mandatory. **Implementation NOT AUTHORIZED — requires separate implementation authorization act (must also decide the Q-B8 matrix).** Annex: `governance/EDUNOVA_ADR_044_PHASE2_BOOKS_CONFIGURATION_TECHNICAL_DESIGN_RATIFICATION.md`; report: `verification/EDUNOVA_ADR_044_PHASE2_BOOKS_CONFIGURATION_TECHNICAL_DESIGN_RATIFICATION_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF, ADR_INDEX.

### ADR-044 PHASE 2 BOOKS CONFIGURATION — RATIFIED (governance only)

Proposal ratified **exactly as recorded** (append-only annex; zero application changes): six catalog concepts only (Publisher Source Books · Operational Book Products · Book Packages · Book Package Items · Level↔Product/Package assignment); Q4–Q7/Q11/Q12 preserved NOT reopened; Q-B1–Q-B9 classifications ratified as proposed — **ISBN excluded from Phase 2**, **Q-B4 quantity/cardinality remains OPEN**, **Q-B8 permission matrix remains OPEN (no codes/roles created)**, **BookSale ownership OUT OF SCOPE / NOT RATIFIED**; exclusions stand (Book Sales, payment linkage, pricing surfaces, GroupPriceSet, inventory, lost/replacement, refunds, book receipts, sales reports, Assessment Configuration); tenant isolation mandatory; BR-FIN-035 preserved — Finance UNCHANGED; historical conflicts append-only (ADR-044 = later ratified direction). **RATIFIED ≠ IMPLEMENTED: Technical Design NOT STARTED; implementation requires Technical Design act then separate authorization act.** Annex: `governance/EDUNOVA_ADR_044_PHASE2_BOOKS_CONFIGURATION_RATIFICATION.md`; report: `verification/EDUNOVA_ADR_044_PHASE2_BOOKS_CONFIGURATION_RATIFICATION_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF, ADR_INDEX.

### ADR-044 PHASE 2 BOOKS CONFIGURATION — PROPOSED (governance only; NOT RATIFIED)

Catalog-only scope (Publisher Source Books · Operational Book Products · Book Packages · Book Package Items · Level↔Product/Package assignment); Q4–Q7/Q11/Q12 restated NOT reopened; new questions Q-B1–Q-B9 PROPOSED-or-OPEN (ISBN proposed-excluded; RBAC matrix OPEN — no codes/roles created; BookSale ownership NOT RATIFIED); explicit exclusions: Book Sales, payment linkage, pricing surfaces, GroupPriceSet, inventory, lost/replacement, refunds, book receipts, sales reports, Assessment Configuration; historical conflicts preserved append-only (ADR-002 vs Q4; stale AssignBookPackageCommand register entry; DOMAIN_EVENT_CATALOG planned event; ARCHITECTURE_HISTORY narrative) — ADR-044 is the later ratified direction; ADR-031 freeze honored. Zero application changes; nothing installed; no migrations/APIs/permissions. Implementation requires Board ratification → Technical Design → separate implementation act. Proposal: `governance/EDUNOVA_ADR_044_PHASE2_BOOKS_CONFIGURATION_PROPOSAL.md`; verification: `verification/EDUNOVA_ADR_044_PHASE2_BOOKS_CONFIGURATION_PROPOSAL_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF, ADR_INDEX.

### ADR-045 PHASE T4 IMPLEMENTED — CERTIFICATES + ATTESTATIONS (T4 only)

Dedicated Certificate domain (CertificateConfig + CompletionPolicy + Certificate + CertificateAuditEvent; NO certificate_id on Level — Q7 preserved via polymorphic achievement contexts LEVEL/COURSE/WORKSHOP/TRAINING_COMPLETION); school-configurable Completion Policy (Q5 — schema-driven criteria enrollment_status/level_eligible/administrative_approval, unknown types rejected; documented gap: non-level contexts rely on administrative approval) + level eligibility configuration (Q6); deterministic eligibility evaluator (authoritative data via ORM models + level repository; no raw SQL; no enrollment/attendance/Finance mutation); issuance: eligibility gate → duplicate-identity guard → optional controlled per-tenant numbering (Q9 — never reused) → T1 render → T3 historical snapshot (template version + full definition + policy content + eligible levels + rendering metadata) → immutable T0 artifact → T3 OfficialDocument (type certificate) → audit (certificate.created/issued/revoked/reissued — metadata only); lifecycle DRAFT→ISSUED→REVOKED with reissue = NEW identity (original preserved byte-identical; double reissue 409); RBAC +5 certificate.view/issue/revoke/reissue/download (matrix 84→89) — Issuer INDEPENDENT from Template Manager (Q4, tested); /certificates API (config/policies/eligibility/issue/lifecycle/list/get/download; tenant-scoped, anti-enumeration); frontend Certificates list/config/eligibility/detail with Evaluate/Issue/Revoke/Reissue DISTINCT actions (no QR/Attendance/Payroll/Receipt UI changes). Migration k5f0a2c3e7b9 additive (4 tables; no attendance/payment/receipt/QR/payroll tables). Tests: backend 2,861→2,895 (+4 skipped Windows PDF; incl. V1→A/V2→B reproducibility with DB reload + IDOR/tenant isolation + template-manager-cannot-issue); frontend 136→142 (T4Certificates 6). ruff clean (6 T4-test lint findings fixed). SQLite chain roundtrip + PG throwaway roundtrip + API smoke PASSED (throwaway DB dropped; _t4_pgval.py isolation fixed — throwaway alembic ini, PG-FK-correct seed). T5 UNCHANGED (BR-FIN-035 preserved). T6/T7/PAYROLL NOT AUTHORIZED. Report: `verification/EDUNOVA_ADR_045_T4_IMPLEMENTATION_COMPLETION_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-045 PHASE T5 IMPLEMENTED — PAYMENT RECEIPTS (T5 only)

finance.receipt_data read-only typed source (existing Finance chain); per-tenant receipt config with OPTIONAL controlled numbering (Q9); idempotent generation (T0 foundation; FAILED→retry; request marked FAILED on failure — T3 handler fix too); immutable T3 OfficialDocument receipts (type payment_receipt) with historical snapshots + audit; BR-FIN-035 — Finance never mutated (zero Finance diff; render failure no rollback tested); +3 receipt.* permissions (matrix 84); /receipts API; frontend list/config/detail with manual print + InvoiceDetail per-payment action. Migration j4e9f1b2d6a8 additive. Tests: backend 2,837→2,861 (+4 skipped Windows PDF; Docker Linux 87/87); frontend 133→136. PG roundtrip + API smoke PASSED. T4/T6/T7/PAYROLL NOT AUTHORIZED. Report: `verification/EDUNOVA_ADR_045_T5_IMPLEMENTATION_COMPLETION_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-045 PHASE T3 IMPLEMENTED — OFFICIAL DOCUMENT FOUNDATION (T3 only)

Business-neutral immutable official documents (GENERATED→FINAL) with structured historical snapshots (template version + full definition + locale + asset hashes + parameters — ADR-044 Q12; Template Version ≠ Snapshot ≠ Rendered Document), immutable artifacts via T0 storage, persistent tenant-scoped document audit, idempotent generation (T0 foundation), controlled integrity-checked download, retention metadata, +3 document.* permissions (matrix 78→81), /documents API + generic management UI. Migration i3d8f0a1c5e7 additive. Mandatory historical-reproducibility test passed (V1→A / V2→B + DB reload). Tests: backend 2,808→2,837 (+4 skipped Windows PDF; Docker Linux 76/76); frontend 130→133. PG roundtrip + API smoke PASSED. T4–T7 NOT AUTHORIZED. Report: `verification/EDUNOVA_ADR_045_T3_IMPLEMENTATION_COMPLETION_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-045 PHASE T2 IMPLEMENTED — REPORTS + OPERATIONAL FORMS + STRUCTURED EXCEL (T2 only)

Five built-in typed read-only tenant-scoped data sources (incl. read-only finance.payment_list — BR-FIN-035 preserved — and attendance.roster_sheet as OPERATIONAL_FORM paper input, no attendance writes); report_definitions with distinct REPORT/OPERATIONAL_FORM categories referencing published template versions; typed parameter validation; run pipeline HTML/PDF/XLSX; structured Excel exporter (openpyxl, MIT) with controlled formulas (TQ16); +9 permission codes (report.* + operational_form.*; matrix 69→78); /reports + /operational-forms APIs (preview/pdf/excel); frontend distinct surfaces (list/form/runner). Migration h1c6e7f9b2d4 additive. Tests: backend 2,764→2,808 (+4 skipped Windows PDF; Docker Linux 67/67); frontend 123→130. PG roundtrip + API smoke PASSED. T3–T7 NOT AUTHORIZED. Report: `verification/EDUNOVA_ADR_045_T2_IMPLEMENTATION_COMPLETION_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-045 PHASE T1 IMPLEMENTED — TEMPLATE + RENDERING ENGINE (T1 only)

Template domain (versions DRAFT→PUBLISHED→RETIRED; published immutable; schema-driven definitions) · Jinja2 sandbox + WeasyPrint PDF (TQ10) · typed bindings via T0 validation (TQ2) · preview-never-issues + manual browser print · localization variants (TQ14) · tenant asset resolver (TQ15) · +5 template.* permissions (69 codes; no other families) · /templates API + generic Template Management/Preview UI · deps pinned (Jinja2 3.1.6, WeasyPrint 69.0; Linux pango/cairo documented; Windows GTK note) · PDF validated in Linux Docker 25/25 · PG roundtrip + API smoke PASSED · perf baseline recorded. Tests: backend 2,709→2,764 (+4 skipped Windows PDF) · frontend 115→123. T2–T7 NOT AUTHORIZED. Report: `verification/EDUNOVA_ADR_045_T1_IMPLEMENTATION_COMPLETION_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-045 PHASE T0 IMPLEMENTED — GENERIC DOCUMENT ENGINE FOUNDATIONS (T0 only; backend-only)

Storage abstraction (filesystem adapter, immutable no-overwrite, SHA-256/MIME/size, tenant-scoped keys) · document metadata foundation · typed data source catalog (no SQL surface by design) + registry · typed binding validator (no renderer deps) · idempotency foundation (PENDING/COMPLETED/FAILED, duplicate detection, safe retry). Migration f8a3c4d2e9b1 (3 additive tables); zero new dependencies; zero frontend; zero new business permissions. Tests: 62 new T0 tests + 14 auto-parametrized cases of the pre-existing framework-independence test (one per new domain module; existing test unmodified) — backend 2,633→2,709 (increase 76 reconciled); frontend 115 unchanged; ruff clean; PG roundtrip + smoke on throwaway DB PASSED. T1–T7 NOT AUTHORIZED. Report: `verification/EDUNOVA_ADR_045_T0_IMPLEMENTATION_COMPLETION_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-045 IMPLEMENTATION AUTHORIZATION PROPOSAL (pre-implementation planning only; zero application changes)

Repository-grounded proposal: validated phases T0–T7 (foundations; template+rendering; reports+forms; official documents; certificates; receipts; attendance sheets; QR), per-phase models/migrations/APIs/permissions/frontend/tests, dependency plan (Jinja2 + WeasyPrint-class + openpyxl — not installed), storage/background/RBAC/DB/migration plans, rollback + acceptance criteria, explicit exclusions; T6 parallel-with-T3 and T5-requires-T3 clarifications; implementation-level open items marked. Deliverables: `governance/EDUNOVA_ADR_045_IMPLEMENTATION_AUTHORIZATION_PROPOSAL.md`, `verification/EDUNOVA_ADR_045_IMPLEMENTATION_PROPOSAL_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-045 TECHNICAL DESIGN RATIFIED (governance/documentation only; zero application changes)

TQ1–TQ18 ratified as technical direction exactly as recorded (consistency PASS 18/18); TQ10/TQ11 technology direction ratified (HTML/CSS + Jinja2-class + WeasyPrint-class; structured Excel exporter) — dependencies NOT installed; TQ18 design-only (permissions not created); ADR-044 Q12 + BR-FIN-035 + domain ownership + tenant isolation safeguards preserved; implementation-level details open by design. Annex: `governance/EDUNOVA_ADR_045_TECHNICAL_DESIGN_RATIFICATION.md`; report: `verification/EDUNOVA_ADR_045_TECHNICAL_DESIGN_RATIFICATION_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF, ADR_INDEX. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-045 TQ1–TQ18 CONSISTENCY VERIFICATION (verification/documentation only; zero application changes)

Recorded the 18 technical-review decisions (TQ1 schema-driven TemplateDefinition … TQ18 fine-grained capability permissions — not created) and verified 18/18 PASS against ADR-045 Q1–Q17, ADR-044 Q10–Q12, BR-FIN-035, tenant isolation, RBAC, repository architecture, and the existing Technical Design; no conflicts; delta 4 covered/7 clarified/7 newly constrained; impl-level items open by design (TQ6/TQ7/TQ8/TQ17). Deliverables: `verification/EDUNOVA_ADR_045_TQ1_TQ18_CONSISTENCY_REPORT.md`, `governance/EDUNOVA_ADR_045_TQ1_TQ18_DECISION_REGISTER.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-045 TECHNICAL DESIGN — GENERIC DOCUMENT & REPORT ENGINE (technical design only; zero application changes)

Complete A–AP technical design: recommended stack (HTML/CSS templates + WeasyPrint-class PDF + browser print + openpyxl-class Excel + storage abstraction with tenant-keyed immutable objects + sync-first + optional token verification); template versioning vs historical snapshot vs rendered immutable document distinguished; typed tenant-scoped data sources; certificate architecture with achievement contexts (no Level FK); completion policy/eligibility/lifecycle designs; receipt idempotency without payment rollback (BR-FIN-035); document categories distinct; RBAC candidate families (not created); threat model + licensing (FastReport/JasperReports rejected); proposed phases T0–T5. TECHNOLOGY SELECTION RECOMMENDED — NOT RATIFIED; 22 open technical questions. Deliverables: `governance/EDUNOVA_ADR_045_TECHNICAL_DESIGN.md`, `verification/EDUNOVA_ADR_045_TECHNICAL_DESIGN_REPORT.md`, `docs/architecture/EDUNOVA_DOCUMENT_REPORT_ENGINE_TECHNICAL_DESIGN.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-045 PHASE 0 — Q1–Q17 DECIDED & RATIFIED (documentation/governance-only; zero application changes)

ADR-045 PROPOSED → RATIFIED (architecture direction only). Q1–Q17 decided by the School/Board representative: shared engine (Report/Form/Document distinct); tenant templates; independent RBAC for template mgmt + certificate issuance; school completion policy + certificate eligibility; course/workshop certificates independent of level; Draft→Issued→Revoked/Reissued; optional numbering/QR; full historical snapshot; receipt auto-generated + manual print (BR-FIN-035); paper-first attendance configurable; immutable official-document storage; typed tenant-scoped data sources; Preview/Print/PDF/Excel; **technology DEFERRED to Technical Design**. DECIDED ≠ IMPLEMENTED — all engine capabilities NOT IMPLEMENTED; Technical Design Act then implementation authorization required. Report: `verification/EDUNOVA_ADR_045_PHASE0_GOVERNANCE_DECISIONS_RATIFICATION_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF, ADR_INDEX, Master Matrix §12, Master Scenarios §11, UX Blueprint §15, governance doc §30. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### GENERIC DOCUMENT & REPORT ENGINE — GOVERNANCE ANALYSIS (governance/architecture only; zero application changes)

Verified Reports/Documents NOT_IMPLEMENTED at HEAD (0 endpoints, 0 deps). Defined Report / Operational Form / Official Document categories sharing one PROPOSED generic engine (Template + Data Source + Parameters + Rendering + Output); engine consumes authorized domain data only (BR-FIN-035 preserved; Attendance authoritative — paper sheet is an input form; certificates support Level AND Course/Workshop contexts); data access tenant-safe by construction; historical preservation per ADR-044 Q12 (mechanism OPEN); Payroll deferred; technology NOT selected (FastReport not ratified by mention — comparison only). ADR-045 PROPOSED — PENDING RATIFICATION; 17 governance questions Q1–Q17 pending. Deliverables: governance/EDUNOVA_GENERIC_DOCUMENT_REPORT_ENGINE_GOVERNANCE.md, verification/EDUNOVA_GENERIC_DOCUMENT_REPORT_ENGINE_GOVERNANCE_REPORT.md, docs/architecture/adr/ADR-045-generic-document-report-engine.md. Registers: PROJECT_STATUS 10.79.0, HANDOFF, ADR_INDEX. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ACADEMIC CONFIGURATION UX COMPLETION — SUBJECT & PROGRAM MANAGEMENT (frontend-only)

Subject management UX (SubjectsList/SubjectForm; nav "Subjects"; create/edit/activate-deactivate; NO delete — ADR-036 R-1) and Program management UX (ProgramsList actions + ProgramForm; create/edit/activate-deactivate/delete via the existing 409 backend guard surfaced without bypass; Curricula drill-down preserved). Curriculum/Level/Scope Phase-1 UX preserved. Subject↔Program relationship intentionally NOT added (contextual model unchanged; GOVERNANCE_REQUIRED if a pairing rule is ever desired). Permissions/backend/database/migrations unchanged. Tests: frontend 105→115 passed (16 files); typecheck/build PASS. Report: `verification/EDUNOVA_ACADEMIC_CONFIGURATION_UX_COMPLETION_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### SUBJECT ↔ PROGRAM ↔ CURRICULUM POST-PHASE-1 AUDIT (audit-only; zero application changes)

Repository-grounded audit: Subject = first-class domain with NO Program relationship and NO admin UI (UX_ONLY); Program = full backend CRUD + permissions but list-only UI (UX_ONLY — PUT + programs.update exist, no ProgramForm route); Curriculum/Level/Scope = Q1–Q3 verified (levels.program_id removed, curriculum_id NOT NULL, unit_number untouched); Subject↔Program pairing is CONTEXTUAL via enrollments/groups (no FK/M2M/validation — any combination permitted); Subject NOT replaced by Program (UI semantic ambiguity documented). Recommended: separate authorization for Subject admin UI + ProgramForm; GOVERNANCE_REQUIRED subject↔program pairing rule if desired. Report: `verification/EDUNOVA_SUBJECT_PROGRAM_CURRICULUM_AUDIT_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-044 PHASE 1 — ACADEMIC CONFIGURATION FOUNDATION IMPLEMENTED (Q1–Q3 only)

Q1: Curriculum domain + `/curricula` API + `uq_curriculum_code_per_program` + delete guard + `curriculum.*` permissions. Q2: Level is Curriculum-scoped — `levels.curriculum_id` NOT NULL (`uq_level_code_per_curriculum`), `program_id` removed, events carry `curriculum_id`; data-preserving migration `e7a4b2c1d5f6` (DEFAULT curriculum per program; no orphans/cross-tenant/id changes; PG roundtrip validated on throwaway DB); Admission/Assessment/Group validators resolve Level → Curriculum → Program. Q3: Scope domain + `/scopes` API + `uq_scope_code_per_level` + `scopes.*` permissions (lesson unit_number unchanged). Seed matrix 56→64 (Teacher 6; no new roles). Frontend: Programs→Curricula→Levels→Scopes drill-down + forms; selector cascades reconciled in 5 business forms. Tests: backend 2,563→2,633; frontend 97→105; typecheck/build/ruff clean. Q4–Q17 NOT implemented; ADR-031/034 preserved; lifecycle/finance/tenant/JWT unchanged. Report: `verification/EDUNOVA_ADR_044_PHASE1_ACADEMIC_CONFIGURATION_FOUNDATION_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF, ADR-044 §12, Register Part B, Master Matrix §11, ADR_INDEX. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-044 PHASE 0 — GOVERNANCE DECISIONS Q1–Q17 DECIDED & SYNCHRONIZED (documentation/governance-only; zero application changes)

Explicit business decisions resolving the 17 open questions (Q1–Q17) recorded in ADR-044 §11, ADR_INDEX, Master Matrix §11, Master Scenarios §10, UX Blueprint §14, Curriculum-Assessment model doc §Y/§BB, Phase-0 Register Part B (statuses OPEN→DECIDED). Highlights: Program→0..N Curriculum; Curriculum→0..N Levels (Level Curriculum-scoped); Level→0..N Scopes/Units; Level→0..N Book Products (exactly-one Level each); Level→0..N Book Packages (commercial grouping; never replaces products); Book pricing allowed — GROUP owns / Finance consumes (BR-FIN-035); school-owned Assessment Type + Skill catalogs (no universal enums; lifecycle preserved); plan versioning + user-set Effective From; historical preservation principle (L2 purchase never overwrites L1); CEFR optional metadata; Q14 RATIFIED-EXISTING; Support School DEFAULT profile grade/school-year-based (Algerian structure = school configuration, never universal); Employee/Worker ≠ User Account (HR/Payroll NOT authorized); School Owner delegates via School Admin/Custom Roles. DECIDED ≠ IMPLEMENTED: zero application changes; no permissions/APIs/migrations/UI; ADR-031/034 preserved; Phase 1 requires a separate implementation authorization Act. Report: `verification/EDUNOVA_ADR_044_PHASE0_GOVERNANCE_DECISIONS_RATIFICATION_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-044 PHASE 0 — GOVERNANCE PREREQUISITES & DECISION REGISTER (governance analysis + decision preparation; zero application changes)

Decision register for the exact 17 open questions (Q1–Q17 per ADR-044 §9): classifications (P0: Q1–Q3; P1: Q4–Q12; P2: Q16–Q17; P3: Q13/Q15; Q14 ratified-existing), dependency graph, decision options, MAS + alternative-school validation, backend-gap connections, implementation gate = NO until Q1–Q3 ratified. Open questions NOT resolved. v2.0.0 unchanged. Register: `verification/EDUNOVA_ADR_044_PHASE0_GOVERNANCE_DECISION_REGISTER.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-044 POST-RATIFICATION BACKEND CAPABILITY & GAP ANALYSIS (audit-only; zero application changes)

Evidence-based audit: Program/Level/Assessment IMPLEMENTED; Curriculum/Scope/Book/Book-Product/Book-Package/Book-Price/Book-Sale/History/Assessment-Plan-Type-Skill ALL BACKEND_MISSING (ratified direction only); capability + domain-gap matrices; dependency graph; proposed phasing (Phase 0 governance prerequisites first); do-not-build-yet list; 17 open questions remain OPEN. v2.0.0 unchanged. Report: `verification/EDUNOVA_ADR_044_POST_RATIFICATION_BACKEND_GAP_ANALYSIS.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-044 RATIFIED — CONFIGURATION-DRIVEN ACADEMIC MODEL (governance ratification; zero application changes; ADR-031/034 preserved)

ADR-044: PROPOSED → RATIFIED (architecture direction only; implementation NOT authorized). Synchronized ADR_INDEX + Master Matrix + Scenarios + UX Blueprint + Curriculum Model doc (RATIFIED DIRECTION vs IMPLEMENTED preserved; no capability claimed implemented). MAS profiles ratified as school-specific configuration only. 17 open questions remain OPEN. v2.0.0 unchanged. Report: `verification/EDUNOVA_ADR_044_RATIFICATION_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-044 FINAL PRE-RATIFICATION REVIEW (governance review; zero application changes; ADR-031/034 preserved)

Verdict: **READY FOR RATIFICATION** — internal/source consistency verified; 2 documentary corrections applied to ADR-044 (reference + wording); ADR-031 PRESERVED + proposed partial supersession; ADR-034 PRESERVED + proposed configuration-surface partial supersession; 17 open questions remain OPEN; ADR-044 stays PROPOSED/PENDING RATIFICATION. v2.0.0 unchanged. Review: `verification/EDUNOVA_ADR_044_FINAL_PRE_RATIFICATION_REVIEW.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADR-044 CLARIFICATION — MAS BOOK PRODUCT SPLIT CORRECTION (governance documentation; zero application changes; ADR-031/034 preserved)

Corrected MAS book semantics in ADR-044 + governance report + curriculum model doc: withdrawn “one publisher book → two MAS levels”; corrected to ONE publisher source book → TWO DISTINCT MAS book products (one per Level; Units 1–7 / 8–15 scopes; independent sale/history); mandatory MAS Book Product matrix + level-transition scenario added (conceptual, not implemented). ADR-044 remains PROPOSED/PENDING RATIFICATION. v2.0.0 unchanged. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### EDUNOVA CONFIGURATION-DRIVEN ACADEMIC MODEL — GOVERNANCE ANALYSIS (zero application changes; ADR-031/034 preserved)

PROPOSED ADR-044 (PENDING RATIFICATION) + governance report: ADR-031/034 freeze reconciliation (what stays frozen vs what may reopen), Level configurability confirmed, pricing ownership preserved (BR-FIN-035), MAS = school profile PENDING RATIFICATION, 17 open questions classified, decision matrix. No ratification by this act (ARB/Board separate). v2.0.0 unchanged. ADR: `docs/architecture/adr/ADR-044-configuration-driven-academic-model.md`; report: `verification/EDUNOVA_CONFIG_DRIVEN_ACADEMIC_MODEL_GOVERNANCE_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### EDUNOVA CONFIGURABLE CURRICULUM & ASSESSMENT MODEL (documentation + governance + business-model analysis; zero application changes)

Generic configurable model documented (Program/Level configurable; Curriculum/Books/Assessment-Plans frozen per ADR-031/034 — new ADR required to reintroduce); MAS methodology (Family&Friends/Beehive/Édito + MAS 1–12) preserved verbatim and classified PROPOSED/PENDING RATIFICATION (USER-PROVIDED); 17 governance questions OPEN; no gaps implemented. v2.0.0 unchanged. Model: `governance/EDUNOVA_CONFIGURABLE_CURRICULUM_ASSESSMENT_MODEL.md`; report: `verification/EDUNOVA_CONFIGURABLE_CURRICULUM_ASSESSMENT_MODEL_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### EDUNOVA OPERATIONAL UX BLUEPRINT (documentation + UX analysis + gap prioritization; zero application changes)

UX blueprint + report created (12 journeys, 10 workspaces, IA, audits, 16 prioritized findings U1–U16 — P0 none, P1 ×4/P2 ×8/P3 ×4; top-10; do-not-build; governance-required). No findings implemented. v2.0.0 unchanged. Blueprint: `governance/EDUNOVA_OPERATIONAL_UX_BLUEPRINT.md`; report: `verification/EDUNOVA_OPERATIONAL_UX_BLUEPRINT_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### EDUNOVA MASTER SCHOOL OPERATIONAL SCENARIOS (documentation + business-flow analysis; zero application changes)

44-scenario operational map + 14 cross-domain scenarios + 30 school-business questions + special sections (book/level, pricing, non-language programs OPEN, attendance actor). Gap classification UX_ONLY/BACKEND_MISSING/CONFIGURATION_MISSING/POLICY_UNDEFINED/GOVERNANCE_REQUIRED/DEFERRED/OPEN. No gaps implemented. v2.0.0 unchanged. Scenarios: `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md`; report: `verification/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### EDUNOVA PRODUCT CONFIGURATION MASTER MATRIX (documentation-only governance act; zero application changes)

Authoritative matrix + report created (19 confirmed decisions; A–N sections; classification vocabulary; contradictions documented — attendance actor Reception/Admission supersedes BD-023/ADR-021, payment 6-method supersedes BD-025, ADR-034 assessment freeze; BR-061 one-or-more Levels; Group owns pricing/Finance consumes; payroll NOT implemented; workflow not wired; Reports/Analytics/Notifications absent). No gaps implemented. v2.0.0 unchanged. Matrix: `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md`; report: `verification/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ATTENDANCE ACTOR & RBAC — RECEPTION-RECORDED ATTENDANCE (bounded RBAC + governance + frontend UX)

Teacher canonical de-scope (attendance.record + teaching.record_attendance removed; Teacher 8→6); School Admin/super_admin unchanged; Reception staffing via existing Identity/RBAC mechanism (custom role via POST /api/v1/roles — no new seed role); contradiction ADR-003 vs ADR-021 documented + decision recorded (historical texts preserved). Backend 2,563 passed (2,556 + 7 new); frontend 97 passed (94 + 3 new); tsc/build/ruff/mypy clean; live 403/201/201 verified; seed idempotent; no migration/schema; v2.0.0 unchanged. Reports: `verification/ATTENDANCE_ACTOR_RBAC_RECEPTION_REPORT.md` + `verification/ATTENDANCE_ACTOR_GOVERNANCE_DECISION.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### FULL OPERATIONAL UX AUDIT (audit-only; zero application changes)

Verdict: **OPERATIONAL UX = READY WITH P1/P2 FINDINGS** (32 screens/12 modules; browser E2E + responsive + role audit; P0 none; P1 ×2 — misleading search inputs, opaque activate-without-group; P2 ×6; Reports/Analytics/Notifications = new capability/Board). Temporary audit script removed before finalization. v2.0.0 unchanged. Report: `verification/FULL_OPERATIONAL_UX_AUDIT_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### REPORTS FRONTEND EXPOSURE — BLOCKED (no existing backend capability; audit-only; zero application changes)

Exhaustive audit: zero report/statistics/export endpoints/DTOs/permissions exist; no frontend implementation authorized (Act rules); any future Reports = new capability/BCMP → Board authorization. Baselines unchanged (frontend 94 / backend 2,556). v2.0.0 unchanged. Report: `verification/REPORTS_FRONTEND_EXPOSURE_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### FINANCE FRONTEND EXPOSURE (frontend-only; zero backend changes; no Finance expansion)

Contracts/Invoices/Payments/Refunds fully exposed (certified DTOs; backend-issued invoices; payment balance rules; refund recording with idempotency). Frontend 94 passed (14 files; 9 new); backend 2,556 unchanged; tsc + build clean. Browser gate A–R ALL PASS (contract→invoice→payment→PAID→refund→RECORDED→reload persistence; 0 page errors). No migration/schema; v2.0.0 unchanged. Report: `verification/FINANCE_FRONTEND_EXPOSURE_REPORT.md`; evidence `PILOT_BROWSER_EVALUATION/finance-result.json` + screenshots 130–136. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ASSESSMENT FRONTEND EXPOSURE (frontend-only; zero backend changes)

Assessment BC fully exposed (list/create/roster/detail/lifecycle matrix/result recording/notes). Frontend 85 passed (13 files; 7 new); backend 2,556 unchanged; tsc + build clean. Browser gate A–N ALL PASS (create→start→grade→complete→publish→reload persistence; 0 page errors). No migration/schema; v2.0.0 unchanged. Report: `verification/ASSESSMENT_FRONTEND_EXPOSURE_REPORT.md`; evidence `PILOT_BROWSER_EVALUATION/assessment-result.json` + screenshots 120–127. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### ADMISSION FRONTEND EXPOSURE (frontend-only; zero backend changes)

Admission BC fully exposed (list/create/detail/cancel/enroll/notes; student pre-fill; certified no-body cancel; enroll via existing enrollment). Frontend 78 passed (12 files; 9 new); backend 2,556 unchanged; tsc + build clean. Browser gate A–N ALL PASS (enroll→ENROLLED, cancel→CANCELLED, reload persistence, teacher 403; 0 page errors). No migration/schema; v2.0.0 unchanged. Report: `verification/ADMISSION_FRONTEND_EXPOSURE_REPORT.md`; evidence `PILOT_BROWSER_EVALUATION/admission-result.json` + screenshots 110–117. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### OPERATIONAL PHASE 1 — LIFECYCLE COMPLETION & REFERENCE DATA (frontend-only; zero backend changes)

Enrollment lifecycle bar (certified matrix; resume-vs-activate nuance live-verified), Group transitions (DELETE unexposed — separate authorization), Lesson cancel/postpone/reschedule/teacher/note, Academic Years + Classes screens (canonical no-trailing-slash routes), nav + 6 routes + client methods + proxies. Frontend 69 passed (11 files; 10 new); backend 2,556 unchanged; tsc + build clean. Browser gate A–T ALL PASS (all lifecycles + references persisted after reloads; 0 page errors). No migration/schema; v2.0.0 unchanged. Report: `verification/PHASE1_LIFECYCLE_COMPLETION_REPORT.md`; evidence `PILOT_BROWSER_EVALUATION/phase1-result.json` + screenshots 91–102. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### TEACHERS FRONTEND CRUD & LIFECYCLE (frontend-only; zero backend changes)

Teachers management exposed: list (wrapped pagination), create (TeacherCreate), edit (TeacherUpdate — no email/password), detail + Deactivate/Reactivate via is_active (confirmation; no DELETE UI), Teachers nav, 4 routes, client methods (canonical /teachers/), LessonForm selector labels + empty-teacher Create-Teacher link. Frontend 59 passed (10 files; 12 new); backend 2,556 unchanged; tsc + build clean. Browser gate A–R ALL PASS (incl. lifecycle + lesson integration + reload persistence; 0 page errors). No migration/schema; v2.0.0 unchanged. Report: `verification/TEACHERS_CRUD_COMPLETION_REPORT.md`; evidence `PILOT_BROWSER_EVALUATION/teachers-result.json` + screenshots 80–90. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### FRONTEND OPERATIONAL CAPABILITY EXPOSURE — COMPLETE (frontend-only)

Dependency chain operational: EnrollmentForm (enroll student into group + Activate), LessonForm (+Schedule Lesson), SessionForm (+New Session), GroupForm status-omission fix, routes, DTOs, /teachers proxy. Frontend 47 passed (9 files; 12 new); backend 2,556 passed unchanged (backend diff ZERO); tsc + build clean. Browser gate A–P ALL PASS (enroll/lesson/session create + attendance record, all persisted after reload; teacher gating permission-consistent; 0 page errors). No migration/schema/domain/API/BCMP change; v2.0.0 unchanged. Remaining unexposed capabilities documented. Report: `verification/FRONTEND_OPERATIONAL_EXPOSURE_REPORT.md`; evidence `PILOT_BROWSER_EVALUATION/opsui-result.json` + screenshots 70–78. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### SUPER_ADMIN — FULL EXISTING PERMISSION ENUMERATION (governed enumeration-only act)

super_admin canonical enumeration now equals the complete operational matrix (56 = School Admin, shared `OPERATIONAL_CANONICAL_CODES` constant; 24 existing codes added; no new/renamed/deleted PermissionCode). Canonical matrix 96→120 (56/56/8). Tests: 7 new act-required; full backend 2,556 passed / 0 failed; frontend 35 unchanged. Dev PG: seed run 2 zero changes (idempotent); 56/56/8, 0 dups. Live /users/me = 56; browser fresh-login shows Groups Add/Edit, Lessons Start, Attendance record (0 page errors). No frontend/domain/schema/migration/API/authorization change; no Delete UI; v2.0.0 unchanged. Report: `verification/SUPER_ADMIN_FULL_ENUMERATION_REPORT.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### OPERATIONAL CRUD PHASE 1 · SPRINT 2 — Groups frontend CRUD (frontend-only)

GroupForm create/edit (+ list Add/Edit affordances + detail Edit button + routes + DTO + dev proxy for reference lists). Permission-gated (groups.create/update; refs gated on subjects/programs/levels.view). Contract-correct payloads (status name-tokens; min≤max; no tenant_id). Frontend 35 passed (6 files; 7 new); backend 2,549 passed unchanged; tsc + build clean. Browser gate A–K PASS (School Admin create/edit/reload-persist; Teacher gated/403). No delete UI (reported decision). Zero domain/schema/migration/permission/BCMP change. v2.0.0 unchanged. Report: `verification/CRUD_PHASE1_SPRINT2_GROUPS_REPORT.md`; evidence `PILOT_BROWSER_EVALUATION/crud2-result.json` + screenshots 50–57. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### OPERATIONAL CRUD PHASE 1 · SPRINT 1 — Students frontend CRUD (frontend-only)

StudentForm create/edit (+ list Add/Edit affordances + detail Edit button + routes + DTO); permission-gated (students.create/update); contract-correct payloads (no status/tenant_id; enrollment_date create-only). Frontend 28 passed (5 files; 7 new); backend 2,549 passed unchanged; tsc + build clean. Browser gate A–I PASS (create→appears→detail→edit→save→reload+re-login→persisted; 0 page errors). Zero domain/schema/migration/permission/BCMP change; no DELETE UI (ADR-037 R-1 lifecycle). v2.0.0 unchanged. Report: `verification/CRUD_PHASE1_SPRINT1_STUDENTS_REPORT.md`; evidence `PILOT_BROWSER_EVALUATION/crud1-result.json` + screenshots 40–46. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### L-2 REMEDIATED — super_admin permission enumeration (bounded implementation per Board OPTION A/PASS; C1–C5)

Added exactly `groups.view`, `teaching.view`, `attendance.view`, `enrollments.view` (4 existing codes) to the super_admin canonical enumeration in `scripts/seed_identity_roles.py` (enumeration-only; BR-AUTHZ-07 bypass unchanged; canonical matrix 92→96, super_admin 28→32). Targeted tests: 7 new (`tests/api/identity/test_seed_super_admin_enumeration.py`) + existing convergence constants updated to the authorized set (strength preserved). **Full backend suite 2,549 passed / 0 failed.** Live `/users/me`: super_admin = 32 permissions incl. all 4 + students.view + teaching.record_attendance. Idempotency live-verified (run 2 zero changes; 32/56/8). Browser: all 5 nav items visible; J1–J4 routes render; J3/J4 actions remain gated by teaching.update/attendance.record (not in C2 — permission-consistent; verified end-to-end in H-4 as School Admin). No frontend/domain/schema/migration change; v2.0.0 unchanged (`f0793947`); no release/tag. Reports: `verification/L2_REMEDIATION_IMPLEMENTATION_REPORT.md` + `verification/PILOT_BROWSER_EVALUATION/l2-result.json`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### BOARD DECISION L-2 — OPTION A / PASS (governance/decision act; zero implementation/code/database changes)

Bounded L-2 remediation authorized (15/15 matrix): add exactly `groups.view`, `teaching.view`, `attendance.view`, `enrollments.view` (4 existing codes) to super_admin's canonical permission enumeration in `scripts/seed_identity_roles.py`; effectuate via convergent seed reconcile (data rows only); conditions C1–C5 incl. STOP-if-unexpected-requirement (migration/schema/domain/new-permission/API-contract/capability/BCMP → return to Board). No new permission code/role/capability/BCMP; no frontend/domain/tenant/JWT/authorization change; super_admin bypass intact; v2.0.0 unchanged (`f0793947`); no release/tag. **Implementation NOT performed this act.** Next act (separate): "Bounded L-2 implementation + tests" (C4 gate: targeted seed tests + full backend suite + live /users/me + browser nav). Artifact: `verification/BOARD_DECISION_L2_SUPER_ADMIN_PERMISSION_ENUMERATION.md`. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### FRONTEND PILOT MVP — FORMALLY SIGNED OFF (governance sign-off act; zero application/domain/database changes)

**FRONTEND PILOT MVP = SIGNED OFF** (PILOT PASS WITH FINDINGS). J1–J4 browser PASS; authentication/tenant-isolation/permission PASS; frontend 21 + backend 2,542 tests; tsc + build clean; no secrets; no migration; no domain change; no new capability/BCMP; Teaching v2/TEACH-002/ADR-042 unchanged; v2.0.0 unchanged (`f0793947`); no release, no tag. **L-2 = KNOWN FINDING / NON-BLOCKING:** super_admin's canonical permission enumeration does not include `groups.view`, `teaching.view`, `attendance.view`, `enrollments.view` (nav shows Dashboard + Students only for super_admin; backend bypass + School Admin cover the pilot). L-2 NOT fixed — separate Board authorization required for any remediation. Artifact: `verification/FRONTEND_PILOT_MVP_SIGN_OFF.md`. ADR-043 remains ARB-RATIFIED. STOP after sign-off. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### H-4 LOGIN FIX + FULL BROWSER PILOT RE-EVALUATION — PILOT PASS WITH FINDINGS

H-4 bounded act (no release/tag/version change; v2.0.0 untouched; dev DB untouched). AuthContext.tsx login payload `{username}`→`{email}` (certified LoginRequest; one field) + test assertion. Frontend 21 passed (4 files); backend 2,542 passed (unchanged); tsc + build clean. FULL BROWSER PASS via Playwright/chrome: J1 login→students→detail PASS; J2 G-A1 PLANNING + student context PASS; J3 SCHEDULED→IN_PROGRESS→COMPLETED PASS; J4 ACTIVE-enrollment record + persisted “Present” PASS; roles (School Admin all-5 nav; Teacher 4-nav, /groups 403 rejected, manual fallback); tenant isolation (tenant-B teacher sees no tenant-A data); 0 page errors. L-2 (P1): super_admin permission enumeration gap (backend identity seed stale; nav shows only Dashboard+Students) — **STOP — OUTSIDE H-4 AUTHORIZATION — NOT fixed; next-act Board authorization**. Evidence: verification/PILOT_BROWSER_EVALUATION/ (result.json + 16 screenshots). Report: verification/H4_LOGIN_FIX_AND_BROWSER_RE_EVALUATION_REPORT.md. Registers: PROJECT_STATUS 10.79.0, HANDOFF. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### FRONTEND PILOT HARDENING H-1/H-2/H-3 — IMPLEMENTED; BROWSER RE-EVALUATION BLOCKED BY L-1

Bounded hardening act (ADR-043 scope; no release/tag/version change; v2.0.0 untouched; dev DB untouched). H-1: central `resolvePath()` (identity `/api/v1` vs root-mounted business routers per app/main.py) + vite dev proxy (business prefixes + HTML-navigation bypass; verified live). H-2: lowercase attendance statuses (`present/late/absent/excused`; app/models/attendance.py legacy boundary, ADR-032 §10) + separate display labels. H-3: Attendance ACTIVE-enrollment UX (selector + ACTIVE badge + rule hint + disabled Record for non-ACTIVE + enrollments.view fallback). Tests: frontend 21 passed (4 files; none weakened); backend 2,542 passed (unchanged); tsc clean; build clean. Browser re-eval via Playwright (`npm run pilot:eval`; evidence verification/PILOT_BROWSER_EVALUATION/): route guard verified in-browser; J1–J4 BLOCKED by L-1 (login sends {username}; backend requires {email} → 422). **L-1: STOP — outside named H-1/H-2/H-3 — AUTHORIZATION REQUIRED — NOT implemented.** Verdict: PILOT BLOCKED. Next act: authorize L-1 (frontend-only, one field, inside ADR-043 J1) → implement → re-run browser eval. Registers: PROJECT_STATUS 10.79.0, HANDOFF; report verification/FRONTEND_PILOT_MVP_HARDENING_AND_RE_EVALUATION_REPORT.md. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT.

### FRONTEND PILOT MVP — IMPLEMENTED (ADR-043 scope; the first usable EduNova frontend)

React + TypeScript + Vite SPA in `frontend/` (10 screens; journeys J1–J4; permission-aware navigation; in-memory JWT; server-resolved tenant; original EduNova design system; MAJOR screenshots = UX inspiration only). Backend readiness (3 additive): CORS allow-list (`CORS_ORIGINS` env; default localhost:5173; no wildcard-with-credentials); `GET /api/v1/users/me` (existing ICurrentUser claims; no new identity model; 401 unauth; forged client-tenant test); pilot-scoped pagination (limit/offset on students/groups/lessons/sessions lists only). Tests: frontend 13 passed (3 files); backend 8 new pilot tests; **full backend suite 2,542 passed / 0 failed** (2,534 baseline + 8, zero regression); tsc typecheck + vite build clean. No migration/schema/domain change; no Teaching v2/TEACH-002/ADR-042 change; no Reports/Scheduling/Workflow/Finance expansion/Assessment wiring/BCMP-016; v2.0.0 tag intact; no secrets committed. NEXT ACT: pilot evaluation. Product release = v2.0.0; project scale = 10.79.0. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT. Registers: PROJECT_STATUS 10.79.0, HANDOFF.

### ADR-043 — ARB-RATIFIED — Frontend Pilot MVP (ARB review/ratification act; read-only; zero implementation)

The Architecture Board ratified ADR-043 (`verification/ADR_043_ARB_RATIFICATION.md` — 15/15 criteria PASS; no contradictions; no scope expansion). Implementation authorized ONLY within ADR-043 scope: React+TS+Vite SPA (J1–J4; 10 screens; Dashboard = nav shell only); backend readiness = CORS allow-list + `GET /users/me` + pilot-scoped pagination (additive only; no migration/schema/domain); JWT/server-side tenant/roles/permissions server-authoritative; frontend never supplies/controls tenant_id/permissions; testing = frontend component/API/auth/permission/tenant/E2E + backend CORS/users-me/pagination + full suite (2,534 baseline). Prohibited: Reports, Scheduling/BCMP-013, Workflow, Finance expansion, Assessment wiring, GroupPriceSet/C8/Finance v1.2/teaching-advisor, Universal Person, BCMP-016, new BCMP/capability/domain, DB changes/migrations, unrelated API redesign, Teaching v2/TEACH-002/ADR-042, release/tag. Release NOT authorized; v2.0.0 unchanged; Teaching v2 frozen. NEXT ACT: implementation within ADR-043 scope. Product release = v2.0.0; project scale = 10.79.0. Registers: ADR_INDEX (ADR-043 ARB-RATIFIED), PROJECT_STATUS, HANDOFF.

### ADR-043 — Frontend Pilot MVP (React/TypeScript/Vite + Minimal Backend Readiness) — PROPOSED (ADR creation act; zero implementation)

ADR-043 (`docs/architecture/adr/ADR-043-frontend-pilot-mvp.md`) records Board OPTION A: React+TS+Vite SPA (J1–J4 journeys; 10 screens; Dashboard = nav shell only); UI layer over existing certified backend capabilities (not a new business capability/BCMP). Backend readiness (3 additive): CORS allow-list, `GET /users/me`, pilot-scoped pagination. No migration/schema (STOP → separate Board decision if discovered). Security: JWT/server-side tenant/roles preserved; frontend never authoritative; CORS allow-list only. Testing: frontend component/API/auth/permission/tenant/E2E + backend CORS/users-me/pagination + full suite (2,534 baseline). Prohibited: Reports, Scheduling/BCMP-013, Workflow, Finance expansion, Assessment wiring, GroupPriceSet/C8/Finance v1.2/teaching-advisor, Universal Person, BCMP-016, new BCMP/capability/domain, DB changes/migrations, unrelated API redesign, Teaching v2/TEACH-002/ADR-042, v2.0.0 release/tag. Governance: Decision Matrix (PASS) → ADR-043 → **ARB (required next gate, NOT performed)** → implementation. **Implementation NOT authorized by this ADR.** Product release = v2.0.0; project scale = 10.79.0. Registers: ADR_INDEX (19 PROPOSED/APPROVED 020–043), PROJECT_STATUS, HANDOFF.

### BOARD DECISION OPTION A — FRONTEND PILOT MVP AUTHORIZED (governance recording act; zero implementation)

Per `verification/POST_V2_0_0_BOARD_FRONTEND_PILOT_MVP_AUTHORIZATION.md`: React+TypeScript+Vite for the bounded first Pilot MVP (journeys J1–J4; 10 screens); backend readiness = CORS middleware, `GET /users/me`, pilot-scoped pagination; testing = frontend component/API/auth/permission/tenant/E2E + backend CORS/users-me/pagination + full suite. Security preserved (JWT, server-side tenant isolation, roles/permissions, no client tenant_id; frontend not an authority). NOT authorized: Reports, Scheduling/BCMP-013, Workflow, Finance expansion, Assessment wiring, GroupPriceSet/C8/Finance v1.2/teaching-advisor, Universal Person, BCMP-016, new BCMP/capability/domain, DB changes/migrations, Teaching v2/TEACH-002/ADR-042, release/tag. Governance gate: Decision Matrix → ADR → ARB (Constitution §12) required before implementation. Implementation NOT yet performed. Product release = v2.0.0; project scale = 10.79.0. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT. Registers: PROJECT_STATUS 10.79.0, HANDOFF.

### GROUP STATUS PG ENUM DEFECT — FIXED (Board OPTION A critical bug fix; implemented + verified)

Per `verification/POST_V2_0_0_BOARD_DECISION_GROUP_STATUS_ENUM_DEFECT.md`: (1) `group_table.py` `groups.status` → existing PostgreSQL `groupstatus` enum (`PgEnum(..., create_type=False)`, academic_year precedent) — **no migration** (enum pre-exists); (2) additive PG-backed smoke `scripts/smoke_group_pg.py` — **GROUP PG SMOKE PASS** on fresh throwaway PG (G-SMOKE via certified handler, status PLANNING round-trip, no DatatypeMismatch; idempotent re-run); (3) A1 Group demo seed re-enabled (G-A1, deterministic/idempotent/tenant-scoped). Verification: full suite **2,534/0** (baseline identical); ruff/mypy clean; focused Group tests 75 passed; no migration; no API/domain/schema change; Teaching v2 byte-identical; v2.0.0 tag intact; throwaway DBs dropped; dev DB untouched. Product release = v2.0.0; project scale = 10.79.0. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT. NEXT ACT: NEXT ACT C (frontend Phase-0 Discovery) or further pilot readiness. Registers: PROJECT_STATUS 10.79.0, HANDOFF.

### GROUP STATUS PG ENUM DEFECT — BOARD DECISION OPTION A (governance-only; zero implementation)

The Board classified the pre-existing `groups.status` mismatch (`group_table.py` String(20) vs live PG `groupstatus` enum; Group creation fails on real PG; predates v2.0.0, originated BCMP-003) as a **CRITICAL PRODUCTION BUG FIX** under ADR-021's allowed-change clause (`verification/POST_V2_0_0_BOARD_DECISION_GROUP_STATUS_ENUM_DEFECT.md`). Authorized scope (limited): group_table.py status → PgEnum(groupstatus, create_type=False); additive PG-backed Group smoke test; re-enable A1 Group seed after verification; full suite + no-migration/no-API/no-domain verification; Teaching v2 untouched; state docs. No migration expected (enum exists). Prohibited: migrations, domain/API/schema changes, ADR/RFC/BCMP, Teaching v2/TEACH-002/ADR-042, Docker/backup/frontend, v2.0.0 release/tags, Scheduling/Workflow, BCMP-016. Product release = v2.0.0; project scale = 10.79.0. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT. NEXT ACT: implementation of the limited fix scope. Registers: PROJECT_STATUS 10.79.0, HANDOFF.

### TECH Pilot Readiness Act A — IMPLEMENTED (Board Decision A; A1 demo data + A2 Docker + A3 backup/recovery; readiness/platform only)

**A1:** `backend/scripts/seed_demo_data.py` — deterministic/idempotent demo dataset via certified handlers (subject/program/level/academic-year/2 students), validated on throwaway PG (3 runs, stable counts). **⚠ Pre-existing defect exposed:** certified `group_table.py` declares `groups.status` as `String(20)` vs live PG `groupstatus` enum — group inserts fail on real PG (never caught: SQLite-only group tests, no PG group smoke); fixing = certified-BC change outside A1 → governance decision required; group seed disabled with documented error. **A2:** `Dockerfile` + `docker-compose.yml` + `.dockerignore` — minimal pilot packaging (postgres:17 + app; secrets via env only; migration/seed explicit separate steps). Build validated (image c22a806f); compose valid with env. **A3:** `backend/scripts/backup_db.py` + `restore_db.py` — pg_dump/pg_restore local backup/restore (runbook §7 parity); validated backup→restore→integrity on throwaway PG; no DR claim. **Validation:** full suite 2,534/0; ruff/mypy clean; 106 focused tests; throwaway DBs dropped; dev DB untouched; Teaching v2 frozen. Product release = v2.0.0; project scale = 10.79.0. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT. Next: group-defect governance decision; then NEXT ACT C (frontend Phase-0 Discovery). Registers: PROJECT_STATUS 10.79.0, HANDOFF.

### POST-V2.0.0 — BOARD PILOT READINESS + FRONTEND DISCOVERY DECISION (governance recording act; zero code/implementation changes)

The Board recorded two scoped exceptions from ROADMAP HOLD (`verification/POST_V2_0_0_BOARD_PILOT_READINESS_FRONTEND_DISCOVERY_DECISION.md`): **Decision A** — TECH-only pilot readiness AUTHORIZED (A1 demo/seed data, A2 Docker/deployment packaging, A3 backup/recovery tooling; readiness/platform only; not a BCMP/business capability; A-discovery of new business capability → STOP → BOARD DECISION REQUIRED); **Decision C** — Frontend/UI fresh Phase-0 Discovery AUTHORIZED (discovery only; no implementation/ADR/ARB). Unchanged: Scheduling/Workflow NOT AUTHORIZED; Universal Person REJECTED; GroupPriceSet/C8/Finance v1.2/teaching-advisor DEFERRED; Reports NOT AUTHORIZED; Assessment wiring NOT AUTHORIZED; Finance expansion NOT AUTHORIZED; BCMP-016 PROHIBITED. Teaching v2 frozen. Product release = v2.0.0; project scale = 10.79.0. F-01…F-04/R-01/C-1/C-2 open; P/D-1…P/D-5 USER-PROVIDED GOVERNANCE CONTEXT. Append-only history preserved. NEXT ACT A: TECH PILOT READINESS IMPLEMENTATION; NEXT ACT C: FRONTEND/UI PHASE-0 DISCOVERY — neither executed. Registers: PROJECT_STATUS 10.79.0, HANDOFF.

### POST-V2.0.0 — BOARD ROADMAP HOLD RATIFICATION (Decision A — CONTINUE ROADMAP HOLD; governance recording act; zero code/release changes)

Following the 2026-08-12 HOLD precedent (`verification/POST_BCMP015_BOARD_HOLD_DECISION.md`), the Board ratified Decision A — CONTINUE ROADMAP HOLD (`verification/POST_V2_0_0_BOARD_ROADMAP_HOLD_RATIFICATION.md`). Basis: v2.0.0 released/verified; no new business-demand/policy/governance/regulatory/operational evidence since 2026-08-12; no capability meets the Phase-0 Discovery evidence bar. Preserved: BCMP-013 NOT AUTHORIZED; Workflow NOT AUTHORIZED; Universal Person REJECTED; GroupPriceSet / C8 / Finance v1.2 residuals / teaching-advisor DEFERRED; BCMP-016 PROHIBITED. Consequences: HOLD continues; no business capability, Phase-0 Discovery, or implementation authorized. F-01…F-04 / R-01 / C-1 / C-2 remain open; P/D-1…P/D-5 remain USER-PROVIDED GOVERNANCE CONTEXT. Product release = v2.0.0; project scale = 10.79.0. No BCMP/ADR created; append-only history preserved. Registers: PROJECT_STATUS 10.79.0, HANDOFF.

### EDUNOVA ERP v2.0.0 — RELEASED (MAJOR — Teaching Event Contract v2)

The authorized v2.0.0 MAJOR release was executed and verified: signed annotated tag `v2.0.0` (GPG via Windows-native GnuPG 2.5.21; key `55FC9D1C1691FB77C865E803B9D714B591BD1D03`, identity `EduNova Release`; `git tag -v` Good signature; target commit `f0793947`); pushed to origin; **GitHub Release created** (https://github.com/belhocineabdo32-source/edunova-erp/releases/tag/v2.0.0); release notes `release/CORE_DOMAIN_v2.0.0_RELEASE_NOTES.md`; full suite 2,534/0 passed before tagging. Release content: Teaching Event Contract v2 (tenant_id on the 3 integration events; event v1→2; aggregate tenant-free; 6 internal events v1). Certification CERTIFIED WITH FINDINGS (F-01…F-04 open); R-01 historical, not retroactive; C-1/C-2 open. Product release = v2.0.0; project scale = 10.79.0. P/D-1…P/D-5 remain USER-PROVIDED GOVERNANCE CONTEXT. BCMP-013 NOT AUTHORIZED; Workflow HOLD; no BCMP-016. Registers: PROJECT_STATUS 10.79.0, HANDOFF.

---

## [10.78.0] — 2026-08-14

### Release Signing Key — VERIFIED & ATTESTED (verification/attestation act; no release execution)

The ARB-supplied public release-signing key was verified cryptographically via fresh-keyring GPG import (twice): fingerprint `55FC9D1C1691FB77C865E803B9D714B591BD1D03` exact match; identity `EduNova Release <belhocineabdo32@gmail.com>`; RSA 4096 [SC]; created 2026-08-14; expires 2028-08-13. Attestation added: `docs/security/EduNova-Release-Public-Key.asc` (public only) + `docs/git/RELEASE_PROCESS.md` attestation section (identity/fingerprint/type/dates/third-party verification procedure). Zero private-key blocks; private key EXTERNAL; no secrets/passphrases introduced. v2.0.0 tag NOT CREATED; signing NOT EXECUTED; GitHub Release NOT CREATED; product SemVer unchanged (v1.0.1 current; 10.78.0 = project scale). Certification CERTIFIED WITH FINDINGS (F-01…F-04 open); R-01 historical, not retroactive; C-1/C-2 open. Remaining prerequisites: release notes, signed tag. P/D-1…P/D-5 remain USER-PROVIDED GOVERNANCE CONTEXT. BCMP-013 NOT AUTHORIZED; Workflow HOLD; no BCMP-016. Registers: PROJECT_STATUS 10.78.0, HANDOFF.

---

## [10.77.0] — 2026-08-12

### Release Execution Prerequisites — IMPLEMENTED (D-1…D-5; no release execution)

Board-ratified prerequisites implemented: **(1) GPG signing runbook** in `docs/git/RELEASE_PROCESS.md` — D-1 GPG/OpenPGP (`git tag -s`); D-2 dedicated release key (ARB-designated authority; private key provisioned outside repo, never committed); D-3 dedicated EduNova release identity; D-4 repository-controlled public-key attestation + `git tag -v` verification procedure; **PUBLIC KEY ATTESTATION PENDING ARB KEY PROVISIONING** (no fabricated key/fingerprint/email). **(2) release.yml aligned with D-5** — Tests step runs the full repository-standard suite `pytest tests/ -q --tb=short` (ci.yml-aligned) before Publish Release; YAML valid; ordering verified (Tests before Publish); no workflow redesign, no ci.yml change. Zero secrets/private keys introduced. No application code/test/event/schema/API/migration changes. **Release execution NOT performed** — no tag, no signing, no GitHub Release, no publication; product SemVer unchanged (v1.0.1 current; 10.77.0 = project scale). Certification CERTIFIED WITH FINDINGS (F-01…F-04 open); R-01 historical, not retroactive; C-1/C-2 open. Remaining prerequisites: ARB key provisioning (external), attestation material, release notes, signed tag. P/D-1…P/D-5 remain USER-PROVIDED GOVERNANCE CONTEXT. BCMP-013 NOT AUTHORIZED; Workflow HOLD; no BCMP-016. Registers: PROJECT_STATUS 10.77.0, HANDOFF.

---

## [10.76.0] — 2026-08-12

### Release Signing & Pipeline Decision — RECORDED (governance recording act; zero code/CI/release changes)

The Architecture Board ratified D-1…D-5 per `verification/RELEASE_2_0_0_SIGNING_PIPELINE_DECISION.md`: **D-1** GPG/OpenPGP; **D-2** dedicated release-signing key (ARB-designated authority; private key never in repo); **D-3** dedicated EduNova release identity; **D-4** repository-controlled public-key attestation with documented verification; **D-5** release.yml must run the full repository-standard suite before v2.0.0 publication (aligned with ci.yml — CI change = separate authorized act, NOT performed). v2.0.0 remains the authorized MAJOR target. Certification CERTIFIED WITH FINDINGS (F-01…F-04 open); R-01 historical, not retroactive; C-1/C-2 open. **No release execution** — no key/tag/signing/publication; product SemVer unchanged (v1.0.1 current; 10.76.0 = project scale). Execution prerequisites pending: GPG runbook, key provisioning, identity binding, attestation, release.yml alignment, release notes, signed tag. P/D-1…P/D-5 remain USER-PROVIDED GOVERNANCE CONTEXT. BCMP-013 NOT AUTHORIZED; Workflow HOLD; no BCMP-016. Registers: PROJECT_STATUS 10.76.0, HANDOFF.

---

## [10.75.0] — 2026-08-12

### Release v2.0.0 — BOARD-AUTHORIZED (governance recording act; zero code/schema/API/test changes; no release execution)

The Architecture Board authorized **EduNova ERP v2.0.0** (MAJOR; integration-event contract change) per `verification/RELEASE_2_0_0_BOARD_AUTHORIZATION.md`. Authority: ARB. Certified basis: RFC-001 → Architecture Review (APPROVED WITH CONDITIONS) → ADR-042 (ARB-RATIFIED) → TEACH-002 v2 → **CERTIFIED WITH FINDINGS** (F-01/F-02/F-03 informational, F-04 non-blocking — acknowledged, open). R-01 acknowledged (not closed, no retroactive authorization); C-1/C-2 remain OPEN. Board decisions: tag MUST be cryptographically signed; signing technology/key/verification to be documented before execution; release notes = v1.0.1 structure + v2.0.0 governance/certification info. **Release execution NOT performed** — no tag, no signing, no publication; product SemVer unchanged (v1.0.1 current; 10.75.0 = project tracking scale). Execution prerequisites: signing mechanism documented/verified, release notes, signed tag, state sync. P/D-1…P/D-5 remain USER-PROVIDED GOVERNANCE CONTEXT. BCMP-013 NOT AUTHORIZED; Workflow HOLD; no BCMP-016. Registers: PROJECT_STATUS 10.75.0, HANDOFF.

---

## [10.74.0] — 2026-08-12

### ADR-042 — ARB-RATIFIED — Teaching Event Contract v2 (recording act; governance only — zero code/schema/API/test/event changes)

The Architecture Board ratified ADR-042 with existing conditions C-1 and C-2 (`verification/ADR_042_BOARD_RATIFICATION.md` — Decision: RATIFIED; `verification/ADR_042_RATIFICATION_REVIEW.md` — RT-1…RT-7 CONFIRMED, RT-8 decided RATIFY). ADR-042 APPROVED → **ARB-RATIFIED**: `tenant_id` on `UnitCompleted`/`LevelMidpoint`/`LevelCompleted`; `event_version` 1 → 2 (TEACH-002 added-field rule); application-layer enrichment; Lesson aggregate tenant-free; six internal events v1 tenant-free; zero consumers. Conditions C-1/C-2 remain OPEN future conditions; R-01 governance-sequence non-conformance preserved (no retroactive authorization). Release NOT AUTHORIZED; Release Certification NOT SATISFIED; next act = RELEASE CERTIFICATION PLANNING (separate act). P/D-1…P/D-5 remain USER-PROVIDED GOVERNANCE CONTEXT. BCMP-013 NOT AUTHORIZED; Workflow HOLD; no BCMP-016; no release tag. Registers: ADR_INDEX (ADR-042 ARB-RATIFIED), PROJECT_STATUS 10.74.0 (project scale), HANDOFF.

---

## [10.73.0] — 2026-08-12

### ADR-042 — Teaching Event Contract v2 (tenant_id on Integration Events) — APPROVED (governance-only; zero code/schema/API/test changes)

ADR-042 (`docs/architecture/adr/ADR-042-teaching-event-contract-v2.md`) ratifies the Teaching Event Contract v2 change as a Core Domain integration-event contract change: `tenant_id` on `UnitCompleted`/`LevelMidpoint`/`LevelCompleted`; `event_version` 1 → 2 (TEACH-002 added-field rule, non-breaking minor event bump); tenant = authenticated `ICurrentUser.tenant_id` → `get_current_tenant` → application-layer enrichment (`_enrich_tenant`, post-commit/pre-publish); Lesson aggregate tenant-free (zero HTTP/JWT in domain); six internal events stay v1 tenant-free; no schema/migration/API change. **Chain:** RFC-001 → Architecture Review (ARCHITECTURALLY APPROVED WITH CONDITIONS; Q1–Q10 PASS/CONDITIONAL; 0 blockers; C-1/C-2) → ADR-042. **Governance-sequence fact:** implementation pre-existed the formal RFC → AR → ADR chain (R-01 gap, process non-conformance); ADR-042 claims no retroactive authorization. **Release boundary:** event versioning independent from release SemVer; future release containing this change = MAJOR-classified; release NOT authorized; Release Certification NOT SATISFIED; ARB ratification PENDING (Constitution §12). P/D-1…P/D-5 remain USER-PROVIDED GOVERNANCE CONTEXT. BCMP-013 NOT AUTHORIZED; Workflow HOLD; no BCMP-016; no release tag. Registers: ADR_INDEX 18 APPROVED (020–042), PROJECT_STATUS 10.73.0 (project scale), HANDOFF.

---

## [10.72.0] — 2026-08-12

### TEACH-002 Re-frozen at v2 — Teaching Event Contract v2 documented (documentation/governance act; zero code/schema/API/test changes)

The Teaching Event Catalog (`edunova-blueprint/governance/TEACHING_EVENT_CATALOG.md`, TEACH-002) re-frozen at **v2** documenting the verified contract: `UnitCompleted`, `LevelMidpoint`, `LevelCompleted` at event version 2 with `tenant_id` (authenticated tenant context `ICurrentUser.tenant_id`, application-layer enrichment pre-publication, aggregate tenant-free); six internal events unchanged at v1 tenant-free. Catalog records the v1 → v2 contract-evolution entry (non-breaking minor bump per the established TEACH-002 rule), tenant semantics, and **versioning independence** (event v2 ≠ product release v2; release SemVer unchanged — `docs/git/VERSIONING_POLICY.md` governs release SemVer separately; `verification/EDUNOVA_V1_EVENT_VERSIONING_GOVERNANCE_RESOLUTION.md`). Freeze metadata: original 2026-07-28 (v1) · re-freeze 2026-08-12 (v2). Preceded by the independent read-only review of the v2 implementation — **PASS — READY FOR TEACH-002 RE-FREEZE** (3 PASS / 2 MINOR / 0 MAJOR / 0 BLOCKER; `tenant_id: str = ""` default ACCEPTABLE/repository-supported — Enrollment precedent). P/D-1…P/D-5 remain USER-PROVIDED GOVERNANCE CONTEXT (no repository ratification artifact). BCMP-013 Scheduling NOT AUTHORIZED; Workflow HOLD; no BCMP-016; no ADR. State: `PROJECT_STATUS.yaml` 10.72.0 (project tracking scale), `HANDOFF.md`. Previous history preserved in full.

---

## [10.71.0] — 2026-08-12

### Teaching Event Contract v2 — tenant_id on integration events (authorized implementation act; NOT a BCMP / NOT a release / NO ADR)

Authorized scope executed exactly: the **three Teaching integration events** (`UnitCompleted`, `LevelMidpoint`, `LevelCompleted`) gained `tenant_id` and evolved `event_version` **1 → 2** per TEACH-002 (added payload field = non-breaking minor bump; `verification/EDUNOVA_V1_EVENT_VERSIONING_GOVERNANCE_RESOLUTION.md` — event versioning and release SemVer are independent dimensions). Existing fields, names, ordering, and business semantics preserved; the six internal events stay v1 tenant-free; `Lesson` aggregate, commands, DTOs, API contract, persistence, and shared `DomainEvent` base untouched. Tenant sourced exclusively from the authenticated context (`ICurrentUser.tenant_id` → `get_current_tenant`) and attached by **application-layer enrichment** in `CompleteLessonHandler` (`_enrich_tenant`, `dataclasses.replace` post-pull/pre-publish). Gates re-executed: pytest **2,534 passed / 0 failed** (2,528 + 6 new v2-contract tests); Teaching-scoped 163 passed; ruff app/ clean; mypy app/ 627 files; compileall + configure_mappers OK; **zero migration / schema / API / seed change**; EduNova release SemVer unchanged. `PROJECT_STATUS.yaml` registers at **10.71.0** (project tracking scale). P/D-1…P/D-5 remain USER-PROVIDED GOVERNANCE CONTEXT (no repository ratification artifact). BCMP-013 Scheduling NOT AUTHORIZED; Workflow HOLD; BCMP-016 not created. Report: `verification/EDUNOVA_V1_TEACHING_EVENT_CONTRACT_V2_IMPLEMENTATION_REPORT.md`.

---

## [10.70.0] — 2026-08-11

### BCMP-015 — Teacher Domain Modernization — IMPLEMENTED, CERTIFIED, STAGE-7 COMPLETE

Implementation + independent certification + two-commit stage-7 release (`feat(bcmp-015)` `c2bfa93` → this docs commit). **Option A (ADR-041 FROZEN, RT-1..RT-9 CONFIRMED by Board)** executed exactly: additive `teachers.tenant_id` (backfill from `users.school_id` via anchor join) + `version` + `is_active` + profile carriers (`first_name`/`last_name`/`email`/`phone`) on the live `teachers` table — single head migration `c2a3b4c5d6e7` (down `b14c2d3e4f5a`), zero DDL on existing tables; Teacher aggregate (`tenant_id`/`version`/`is_active` boolean-only, email immutable) + application handlers + tenant-scoped version-guarded repo + zero-translation mapper; 4 endpoints (`GET /teachers/`, `POST /teachers/`, `GET /teachers/{id}`, `PUT /teachers/{id}`) — **no DELETE, no version exposure**, DELETE retired → **405**; deactivation = soft-terminal via `PUT is_active=false` coordinating the EXISTING `DeactivateUserCommand` (Identity SUSPENDED + credentials deactivated + auth blocked, RT-2); reactivation = SAME-RECORD via existing `User.reactivate()` (ACTIVE + credentials restored, no re-provisioning, no forced reset, RT-5); role/membership preserved inert while SUSPENDED (RT-3); `Teacher.is_active` authoritative reporting source (RT-6); `teachers.delete` removed from seed → canonical RBAC **92** (28/56/8; Teacher unchanged); Identity integration via existing machinery only (`ReactivateUserCommand`/`ReactivateUserHandler` added as minimal application wiring, zero new Identity domain logic). Gates (independent re-execution): pytest **2,528 passed / 0 failed** (2,478 + 50 net; 50 new tests); ruff app/scripts clean (tests/ 21 pre-existing baseline, 0 new); mypy **627 files**; compileall + configure_mappers OK; OpenAPI **89 paths / 117 ops** (118 → 117, DELETE retired only); alembic single head `c2a3b4c5d6e7` current==head; fresh-PG roundtrip PASS; live PG smoke PASS; runtime smoke PASS; dev DB untouched (`a98ef970128f`, teachers absent additive cols, 0 rows). **BCMP-015R certification: 30/30 PASS — 0 FAIL — 0 BLOCKING** (`verification/BCMP-015R_CERTIFICATION_REVIEW.md`); zero corrective chain. **BCMP-013 Scheduling remains NOT AUTHORIZED.** Next: POST-BCMP-015 roadmap decision per Constitution §12.

---

## [10.69.0] — 2026-08-11

### ADR-041 — Teacher Domain Modernization Strategy — APPROVED WITH RATIFICATION ITEMS

Governance-only ADR (zero code/schema/migrations/tests/API/seed/commits). Ratifies **Option A — In-place Teacher Modernization** per the POST-BCMP-014 roadmap decision and the Teacher BC Phase-0 Discovery GO (`verification/TEACHER_BCMP_PHASE0_DISCOVERY.md`, 20 sections; Decision Matrix A 41 / B 34 / C 32 / D 30 — D rejected: additive discipline ADR-028 §12 + TECH-004 contract preservation + zero redesign evidence). Verified context: `teachers` is the **last tenant-less legacy table** (9 cols; no tenant_id/version/is_active; byte-original since `ff5db1e83255` — the ADR-028 mirror applied to every other legacy table in BCMP-009…012 was never applied); tenant join-derived via `users.school_id` (certified behavior, legacy placement); Identity authoritative for auth/credentials/status/roles/membership (sentinel hash never consulted); **R-01 defect**: DELETE removes teacher + legacy anchor but the Identity principal stays ACTIVE with live Teacher permissions (TECH-004 R-02/INFO-03, t004 smoke verified); 0 FK consumers (lessons snapshot strings by design). Ratified boundary: Teacher owns business/profile representation + lifecycle per Board policy; Identity owns auth/credentials/status/roles/membership/claims; legacy `users` row = **IDENTITY/LEGACY ANCHOR retained** until implementation proves a safe retirement path. Tenant target: additive `teachers.tenant_id` (backfill from school_id-derived tenant) + `version` + tenant index — 5× precedent; single Teacher aggregate; no state machine; API contract 2 paths / 5 methods preserved (no tenant_id/version exposure); additive migration, single Alembic head, no destructive drops, roundtrip-verified at implementation; events = BOARD DECISION REQUIRED while lifecycle policy unresolved. **RT-1…RT-9**: RT-1 DELETE vs deactivation · RT-2 post-delete authentication · RT-3 role survival · RT-4 profile ownership · RT-5 reactivation · RT-6 is_active reporting source · RT-7 permission deltas · RT-8 modernization scope — all UNKNOWN / BOARD DECISION REQUIRED; RT-9 additive migration guard CONFIRMED (architecture discipline). **Implementation NOT AUTHORIZED** (RT-1…RT-9 ratification + separate authorization). ADR-040 FROZEN untouched. **BCMP-013 Scheduling remains NOT AUTHORIZED.** ADRs 16 → 17 APPROVED (025–041).

---

## [10.68.0] — 2026-08-11

### BCMP-014 — Finance v1.1 Refunds AR Extension — IMPLEMENTED, CERTIFIED, STAGE-7 COMPLETE

Implementation + independent certification + two-commit stage-7 release (`feat(finance-v1.1)` `317a4fd` → this docs commit). **Option A (ADR-040 FROZEN)** executed exactly: refunds as separate immutable AR facts; `refundable = SUM(payments) − SUM(prior refunds)` per invoice (RT-1); single `RECORDED` status token, no enum/status machine (RT-2); required free-text reason (RT-3); recording-only, zero money execution (RT-4); invoice status unchanged (RT-5); refund→cancel two commands with the certified 409 conditionalized, never removed (RT-6); idempotency-key replay → 200 with DB unique `(tenant_id, idempotency_key)`; tenant exclusively from `ICurrentUser` (403 path-probe / 404 body parity); 4 new endpoints (`POST /finance/refunds` 201/200-replay, `GET /finance/refunds/{id}`, `GET /finance/invoices/{id}/refunds`, `GET /finance/contracts/{id}/refunds`), no DELETE; 2 new codes `finance.refund_view`/`finance.refund_create` on super_admin + School Admin → canonical seed **94** (29/57/8 — the ADR-040 §14 "92" figure is an arithmetic slip; the ratified per-role grants sum to 94, ADR governs); one additive migration `b14c2d3e4f5a` (13-col `refunds` table + tenant index + idempotency unique; zero DDL on the 3 certified tables; downgrade drops index+table only). Gates: pytest **2,478 passed / 0 failed** (2,416 + 62 net; 59 new tests); Finance/BCMP-008/Identity regression 159 passed; ruff app/scripts clean; mypy 607 files; compileall + configure_mappers OK; OpenAPI **89 paths / 118 ops** (85/114 + exactly the 4 ratified endpoints); alembic single head `b14c2d3e4f5a` current==head; throwaway-PG roundtrip PASS; live PG smoke PASS; runtime smoke PASS; dev DB untouched (`a98ef970128f`, 93 rows policy-check). **BCMP-014R certification: 27/27 PASS — 0 FAIL — 6 INFO** (`verification/BCMP-014R_CERTIFICATION_REVIEW.md`); zero corrective chain. **BCMP-013 Scheduling remains NOT AUTHORIZED.** Next: POST-BCMP-014 roadmap decision per Constitution §12.

---

## [10.67.0] — 2026-08-10

### ADR-040 fully ratified — Finance v1.1 Refunds AR Extension FROZEN (governance-only)

**RT-1…RT-6 ALL CONFIRMED** by the ARB ratification review (`verification/ADR_040_RATIFICATION_REVIEW.md` — evidence re-inspected independently per item; nothing fabricated). Full refund ≤ refundable per invoice (RT-1; partial/deduction policies deferred); single-step authorization, no approver, `finance.refund_view`/`finance.refund_create` design-ratified (RT-2; seed adds at implementation only, canonical 90 → 92); required free-text reason ratified as audit-integrity under A-9 (RT-3); REFUND RECORDING ONLY — no money execution (RT-4); invoice status unchanged — refund is a separate fact (RT-5); refund→cancel two commands, 409 conditionalized never removed, no distributed transactions (RT-6). Cross-decision consistency verified — **no contradiction**. **ADR-040 APPROVED → FROZEN** (ADRs 15 → 16 APPROVED 025–040). Implementation **ELIGIBLE for a separate authorization decision — NOT AUTHORIZED** (BCMP-cycle numbering governance note: BCMP-013 name conflicts with the Scheduling reservation; Scheduling remains NOT AUTHORIZED). Zero code/schema/migration/commits — governance-only.

---
## [10.66.0] — 2026-08-10

### ADR-040 approved — Finance v1.1 Refunds AR Extension (governance-only)

**APPROVED WITH RATIFICATION ITEMS** (ADRs 15 → 16 APPROVED, 025–040). Governance-only ADR — zero code, zero schema, zero migrations, zero commits. Ratifies the Phase-0 Discovery GO + **Option A — Minimal AR Refund Extension** (`docs/architecture/adr/ADR-040-finance-v1-1-refunds.md`): refunds stay inside the certified Accounts Receivable BC (ADR-035/BCMP-008); R-02 closure = additive refund fact + cancel-guard conditionalization (409 preserved unless refunds cover all payments); invariants A-1…A-10; **ledger/double-entry/cash-management explicitly OUT** (§17 — future accounting capability requires a separate ADR); 1 event (`RefundRecorded`); 2 codes (`finance.refund_view`/`finance.refund_create`, canonical 90 → 92 at implementation); tenant from `ICurrentUser` only. Six Board decisions ratified at v1.1 defaults with **ratification items RT-1…RT-6** (full refund ≤ refundable per invoice; single-step authorization; free-text reason; recording-only returns; invoice status unchanged; refund-then-cancel ordering) — business components marked UNKNOWN / BOARD DECISION REQUIRED. **Implementation NOT AUTHORIZED** until RT-1…RT-6 confirmation + separate implementation authorization. Lifts ADR-022-N4 + C9 (refunds) deferral. BCMP-013 Scheduling remains NOT AUTHORIZED.

---
## [10.65.0] — 2026-08-10

### Release Hardening Stage-7 complete — Deployment Closure

Two-commit release of the certified deployment-closure sprint (charter: `verification/RELEASE_HARDENING_PHASE1_AUDIT.md` -> `verification/RELEASE_HARDENING_PHASE2_IMPLEMENTATION.md` -> independent `verification/RELEASE_HARDENING_CERTIFICATION_REVIEW.md` — **18/18 PASS, 0 FAIL, 3 non-blocking INFO**). `feat(release)` **95c1a63** (implementation-only): **RBAC seed convergence/pruning** — `backend/scripts/seed_identity_roles.py` made convergent (`main(db)` + per-baseline-role `_reconcile_permissions`, composite PK already live → no migration; canonical matrix = super_admin 27 / School Admin 55 / Teacher 8 = **90 codes**, `teachers.delete` preserved, obsolete `students.delete` x2 + `subjects.delete` x1 pruned on re-run; re-runs byte-identical on throwaway PG); **deployment runbook** `docs/operations/DEPLOYMENT_RUNBOOK.md` (real sequence, no invented infra); **environment documentation** `docs/operations/ENVIRONMENT.md` + `backend/.env.example` (safe placeholders only); **CI full-suite gate** - `.github/workflows/ci.yml` runs the authoritative `pytest tests/ -q --tb=short` on a PostgreSQL 17 service with throwaway env (DATABASE_URL/TEST_DATABASE_URL/SECRET_KEY), **no continue-on-error**; pre-existing lint/ format gate redness baselined in `backend/lint-baseline.md` (out of scope, not remediated); `graphify-out/` added to `.gitignore`. Gates re-run on the committed tree: pytest full **2,416/0** (2,408 + 8 new seed-convergence tests), ruff app/scripts clean, mypy **603 files**, compileall + configure_mappers OK, OpenAPI **85 paths / 114 methods** measured live, alembic single head `a98ef970128f` current==head - **zero migrations**, runtime smoke green (`/health` 200, `/students` unauth 401). Zero architecture/ authorization/tenant-schema change; dev DB untouched (93 rows). Next: **POST-RELEASE ROADMAP DECISION** (Constitution section-12 - fresh Decision Matrix + ADR + ARB approval; **BCMP-013 Scheduling NOT authorized and must not start; Finance v1.1 NOT auto-started**).

---
## [10.64.0] — 2026-08-08

### TECH-005 Stage-7 complete — Legacy Orphan Retirement Sweep

Two-commit release of the certified TECH-005 dead-code retirement sprint (charter: `verification/TECH-005_PHASE1_AUDIT.md` GO on 6 orphan candidates -> `verification/TECH-005_IMPLEMENTATION_REPORT.md` -> independent `verification/TECH-005R_CERTIFICATION_REVIEW.md` — 24/24 checks, 0 FAIL, 7 non-blocking INFO). `feat(tech-005)` **7c15095** (implementation-only): **6 artifacts retired** with 0 production/test/fixture/script importers (repo-wide re-grep at implementation and certification): `app/services/attendance_service.py`, `base_service.py`, `group_service.py`, `level_service.py`, `program_service.py` + `app/repositories/attendance_repository.py` (-539 LOC total). Frozen compatibility readers (`base/enrollment/group/level/program/student/subject_repository.py`) retained byte-for-byte — outside this scope; each imports `base_repository` only, so no edge into retired modules. Untouched: schemas & migrations (single alembic head `a98ef970128f`, current==head, 14 migrations unchanged), API surface measured live **85 paths / 114 methods**, Identity, tenant isolation, certified BCs, frozen readers. **Certification (independently re-executed): pytest full 2,408/0; certified verticals 576/0; ruff app/scripts clean (tests/ 21 pre-existing baseline); mypy 603 files; compileall + configure_mappers; OpenAPI live 85/114; alembic head/current == `a98ef970128f`; runtime smoke green.** Stage-7 records hash in all three registers; working tree clean (graphify-out/ untracked only). Next: **post-TECH-005 roadmap / next-cycle decision** — fresh decision process required (Constitution §12); **BCMP-013 Scheduling remains NOT AUTHORIZED** and must not start.

---
## [10.63.0] — 2026-08-08

### TECH-004 Stage-7 complete - Teachers Legacy Runtime Retirement

Two-commit release of the certified TECH-004 platform retirement (charter: `verification/TECH-004_PHASE1_AUDIT.md` verdict GO -> implementation -> independent `verification/TECH-004R_CERTIFICATION_REVIEW.md` - 57/57 checks, 0 failures, 3 non-blocking INFO): `feat(tech-004)` `0779311` (implementation only - the last live legacy service runtime retired: teachers router re-pointed in place onto the existing ORM anchors via a file-scoped `_TeacherAnchor` (duplicate gates, `users.school_id` tenant scope - cross-tenant 403, DTO mapping, R-02 delete semantics); Identity keeps owning provisioning (Create -&gt; Activate -&gt; AssignRole 'Teacher' w/ claim tenant; exactly ONE identity principal + ONE legacy anchor + ONE teacher per POST - count-verified, no second Identity principal); `LEGACY_AUTH_DISABLED_HASH` relocated to `app/models/user.py`, `create_admin` re-pointed; 3 files retired with 0 production importers (`teacher_service.py`, `teacher_repository.py`, `tests/factories/user_factory.py`); API contract verbatim (routes/methods/permissions/DTOs/status codes, OpenAPI 85 paths / 114 methods unchanged), tenant isolation verified both directions (403 GET/PUT/DELETE across tenants), duplicate gates 409, R-02 DELETE = business + anchor rows removed while the Identity principal intentionally survives (documented INFO); zero schema/migration/ADR/API changes - alembic single head `a98ef970128f`, no migration; gates re-run: pytest 2,408/0 (2,403 + 5 new anchor-contract tests), ruff app/scripts clean (tests/ 21 pre-existing baseline - INFO), mypy 609 files clean, compileall + configure_mappers OK, runtime smoke PASS, independent live-PG smoke 37/37 on throwaway `edunova_t004r` (alembic head + seed + real API; dropped), certified-vertical regression green (identity + authorization + students/academic-years/classes/attendance/enrollments/subjects reference suites) then this docs commit records the hash in the registers. Certification: 0 failures, 3 INFO (none introduced by TECH-004).

---

## [10.62.1] — 2026-08-07

### Roadmap Reset (governance-only)

BCMP Option-D surface = EXHAUSTED (BCMP-009/010/011/012 CERTIFIED); First Modernization Wave = COMPLETE; TECH-003 Identity Capability Integration = COMPLETE (certified 0 findings / 3 INFO; stage-7 complete: feat(tech-003) 8eec58b, docs(tech-003) 3333aa5). Stale BCMP-013 next-references retired. **Next milestone: TECH-004 — Teachers Legacy Runtime Retirement** (retire the last live legacy runtime — app/api/v1/teachers.py → app/services/teacher_service.py legacy dual-path; modern identity provisioning stays per ID-008). BCMP-013 Scheduling is NOT authorized at this time; a new roadmap / BC discovery decision follows TECH-004 per Constitution §12. No implementation claimed, no ADR-040, zero code/schema/migration/ADR/Constitution changes, zero commits.

## [10.62.0] — 2026-08-07

### TECH-003 Stage-7 complete

Two-commit release of the certified TECH-003 Identity Capability Integration: `feat(tech-003)` `8eec58b` (implementation only — PermissionSnapshot/PermissionSnapshotService/ClaimAuthorizationService, ICurrentUser tenant integration, router tenant migration audit, school_repository retirement, 21 new tests, PG smoke tooling, implementation + certification reports; 22 files, +1,489/−58) then this docs commit recording the hash in the registers. Certification state: 0 findings, 3 INFO; pytest 2,403/0; ruff app/scripts clean; mypy app/ 611 files; compileall + configure_mappers OK; alembic single head a98ef970128f (no migration introduced); runtime + live-PG smoke PASS; zero BC redesign, zero ADR/Constitution changes.

## [10.61.0] — 2026-08-07

### TECH-003 — Identity Capability Integration CERTIFIED (0 findings, 3 INFO)

Platform sprint (NOT a BCMP cycle; zero BC redesign, zero ADR/Constitution changes, zero commits until certification). **Permission + Tenant Snapshot in issued tokens (ADR-027 §9.1/§9.2 implemented):** login, refresh and tenant switch now generate a per-(user, active tenant) snapshot — tenant_id (default active tenant, deterministic sole/primary membership), role NAMES (claims), effective permission codes, and a content-addressed snapshot_version — carried in the JWTs (TokenPayload.snapshot_version; additive). Fresh login no longer issues tenant_id=None; response DTOs unchanged (roles stay role ids for parity; LoginResponse/RefreshResponse gain tenant_id + snapshot_version, additive). **Claim/snapshot-backed authorization (unified permission resolution):** new `ClaimAuthorizationService` evaluates every `require_*` policy purely from principal claims — zero Identity membership queries on the request path (ADR-027 §10); the per-request repository resolver is retired from the request path (repo-backed engine retained only for explicit CheckPermission/GetUserPermissions queries). **Router migration / ownership audit:** all 10 business routers source tenant exclusively from `ICurrentUser.tenant_id`; zero client-supplied tenant surfaces; no ownership drift; teacher provisioning untouched. **Legacy retirement (0 importers verified):** `app/repositories/school_repository.py` deleted; `users`/`schools` ORM retained as the ratified Teacher FK anchor + dev provisioning (deletion would be a Teacher-BC redesign — out of scope). **Gates (re-run): pytest 2,403/0 (2,382 + 21: 11 permission-snapshot + 7 authentication-snapshot + 3 authorization-decorator); ruff app/scripts clean; mypy app/ 611 files; compileall + configure_mappers OK; OpenAPI 85 paths; alembic single head — no migration this sprint (34 tables/11 enums untouched); runtime smoke green (openapi/docs 200, unauthed 401, DELETE 405); live-PG smoke (`scripts/t003_pg_smoke.py`, scratch `edunova_t003` rebuilt head + seeded + dropped) — PG SMOKE PASS: fresh login → JWT tenant+roles(names)+permissions+version, /classes 200 from claims, /students 403 from claims, unauthenticated 401; unit fallback preserves legacy behavior when no resolver stack is wired. Reports: `verification/TECH-003_IMPLEMENTATION_REPORT.md` + `verification/TECH-003_CERTIFICATION_REPORT.md`. **Verdict: ✓ TECH-003 COMPLETE** (0 findings, 3 INFO: tests/ ruff baseline untouched; claim roles now NAMES — re-login after upgrade; refresh falls back to default tenant when a carried membership is revoked).
## [10.60.0] — 2026-08-07

### Changed

- **Stage-7 two-commit chain landed (BCMP-011 + BCMP-012)** — `feat(bcmp-011)` `762c272` (Academic Years modernization per ADR-038), `feat(bcmp-012)` `3935e33` (Classes modernization per ADR-039), `docs(bcmp-012)` hash-record (this commit). Registers (PROJECT_STATUS/HANDOFF/CHANGELOG/ADR_INDEX) committed in the BCMP-012 chain as the cumulative uncommitted register state spanned both certified cycles; ADR_INDEX correction note for ADR-038 §11 batch-mode caption appended (native op.add_column; shared sqlite chain test parity verified — BCMP-011R NFC-1 stage-7 item); implementation-report INFO-4 duplicate removed per BCMP-012R INFO-01.
## [10.59.0] — 2026-08-07

### BCMP-012R — Classes Certification PASS WITH NOTES (0 findings, 5 INFO)

Independent certification review (READ ONLY, zero code/schema/migration/report edits; ADR-039 §14, 12-item checklist). Every gate re-executed — implementation claims never trusted. **pytest 2,382/0** (2,296 + 86 exact: 14 domain + 17 application + 14 infra + 26 API + 4 read_repository contract row + 11 framework-independence walk); ruff app/scripts clean (new classes tests clean — tests/ 12 pre-existing baseline errors in HEAD legacy files only); mypy app/ **611 files** (596 + 20 new − 5 deleted); compileall + configure_mappers OK; **OpenAPI 85 paths / 114 methods — the ADR-039 §9 estimate matched EXACTLY** (no reconciliation note): DELETE absent from the spec, ClassResponse 10 props verbatim legacy (no version/tenant_id/created_at/updated_at), extra=forbid wired (`additionalProperties: false`); alembic **single head `a98ef970128f`** current==head; **migration roundtrip re-executed** on throwaway `edunova_012r` (created → pre-upgrade 14-col legacy row + `uq_class_code_per_school` + 3 FKs intact → upgrade backfill `tenant_id=school_id`/`version=1`/`ix_classes_tenant_id` → downgrade 14 cols row intact index dropped → re-upgrade re-backfill index recreated → DB dropped); **live PG smoke re-run** via real app classes (`scripts.smoke_classes_pg` — SMOKE PASS: create/parity-404×2/dup-409/update/re-point-404/get-list/deactivate+reactivate/inactive→inactive-400/delete-guard-0/stale-ConflictError/tenant-isolation); runtime smoke re-verified (openapi.json 200, docs 200, unauthed 401×3, **DELETE /classes/{id} → 405**, PUT unauthed 401); regression: certified vertical re-runs (academic_year + student + subject) **231 passed**, shared sqlite migration chain green, frozen F3 auth rows for classes content-identical to HEAD (`/classes/` + `classes.view`), read_repository class contract row live (97 collected / 24 contracts); dev PG: current==head, classes 0 rows before+after, exactly 3 classes permission codes, no `classes.delete`; certified BCs zero-diff (program_repository untouched; class_model diff = +tenant_id/+version only); 5 legacy files deleted with 0 importers (189/11/47/21/12 LOC identified live). **5 INFO (no findings)**: INFO-01 implementation report duplicates the INFO-4 graphify-lock block (stage-7 docs dedupe); INFO-02 ADR-039 §6 prose value-object names vs identity-only string anchors (§9/§13 + Constitution cross-BC boundary — no divergence); INFO-03 ADR-039 untracked file (ADR-036/037/038 precedent) — content-verified frozen; INFO-04 tests/ 12 pre-existing ruff baseline errors, none in 012 files; INFO-05 dev-DB permission hygiene (stale classes.delete + academic_years.delete rows) — INFO-1 closure, exactly 3 codes live. Certification report: `verification/BCMP-012R_CERTIFICATION_REVIEW.md`. **Verdict: ✓ BCMP-012R PASS WITH NOTES — 0 findings, 5 INFO; stage-7 pending** (`feat(bcmp-012)` + `docs(bcmp-012)` incl. ADR-039 file registration + INFO-01 dedupe).

## [10.58.0] — 2026-08-07

### BCMP-012 — Classes Domain Modernization IMPLEMENTED

Per ADR-039 (frozen 2026-08-06) — full ratified vertical, no redesign. **Legacy runtime retired**: `class_service.py` deleted (189 LOC, 0 importers) + `class_repository.py` (11) + legacy `academic_year_repository.py` (47) + `exceptions/classes.py` (21) + `exceptions/academic_years.py` (12) — all 0 importers (ADR-038 R-4 planned retirement realized); `program_repository.py` untouched frozen; `class_model.py` +tenant_id/+version additive ONLY (Academic Year close-guard ORM anchor). **Additive migration `a98ef970128f`** (single head ← `f6b1a2c3d4e5`): `tenant_id` (backfill=school_id) + `version` (server_default 1) + `ix_classes_tenant_id`; NO unique added (`uq_class_code_per_school` pre-exists — R-01); no tables/enums/FKs/drops; throwaway-PG roundtrip PASS (upgrade → 14-col legacy row → backfill assert → downgrade intact → re-upgrade re-backfill; DB dropped); dev PG current==head, classes 0 rows. **Class aggregate**: `is_active` boolean ONLY (R-7 — no status machine; R-8 enum N/A); soft-terminal deactivation replaces delete (R-1 — structural guard, registry empty E-2/E-10 → 0; future consumer requires ratified ADR); reactivate unguarded; inactive→inactive 400; program/year identity anchors (R-9) with same-tenant parity probes 404 (R-02/R-03 + re-point re-probe R-08); 4 v1 events post-commit (ClassCreated/Updated/Deactivated/Activated — tenant_id mandatory, catalog-only). **API**: 4 endpoints `/classes` — NO DELETE → 405; ownership probes 403/404; duplicate code 409 dual-enforced; `extra="forbid"` 422; school_id mirror; no version; F3 trailing-slash rows unchanged. **Seed**: exactly `classes.view/create/update` (delete removed; dev seed re-run + stale dev rows cleaned — INFO-1 resolved). **Gates**: pytest **2,382/0** (2,296 + 86 exact: 14 domain + 17 application + 14 infra + 26 API + 4 read_repository contract + 11 framework-independence walk); ruff app/scripts clean; mypy app/ **611 files** (596 + 20 − 5); compileall/configure_mappers OK; **OpenAPI 85 paths / 114 methods — ADR-039 §9 estimate matched EXACTLY** (no reconciliation note); alembic single head `a98ef970128f`; live PG smoke SMOKE PASS; runtime smoke green (openapi/docs 200, unauthed 401, DELETE 405). Report: `verification/BCMP-012_IMPLEMENTATION_REPORT.md`. **Next: BCMP-012R — independent certification review (ADR-039 §14, 12 items, READ ONLY).**

### Changed

- `backend/alembic/versions/a98ef970128f_bcmp012_classes_modernization.py` — NEW (additive migration)
- `backend/app/domains/classes/` — NEW (11 files: aggregate/identifiers/4 events/repository ABC)
- `backend/app/application/classes/` — NEW (5 files: commands/queries/dtos/handlers)
- `backend/app/infrastructure/persistence/classes/` — NEW (4 files: tables/mapper/repository)
- `backend/app/api/v1/classes.py` — REPLACED in place (4 endpoints, no DELETE → 405)
- `backend/app/schemas/class_schema.py` — REPLACED in place (extra="forbid")
- `backend/app/models/class_model.py` — +tenant_id/+version additive only
- `backend/app/exceptions/__init__.py` — scrubbed (classes/academic_years re-exports removed)
- `backend/scripts/seed_identity_roles.py` — classes.delete removed (3-code family)
- `backend/scripts/smoke_classes_pg.py` — NEW (live PG smoke runbook)
- Deleted: `backend/app/services/class_service.py`, `backend/app/repositories/class_repository.py`, `backend/app/repositories/academic_year_repository.py`, `backend/app/exceptions/classes.py`, `backend/app/exceptions/academic_years.py`
- Tests — NEW: domains/classes (14), application/classes (17), infrastructure/classes (14), api/business/test_classes_api.py (26), read_repository contract row (+4), framework-independence walk (+11)
- `verification/BCMP-012_IMPLEMENTATION_REPORT.md` — NEW
- `PROJECT_STATUS.yaml` (10.58.0; BCMP-012 IMPLEMENTED row; next → BCMP-012R)
- `HANDOFF.md` (implementation block atop Current State)
- `CHANGELOG.md` ([10.58.0])


## [10.57.0] — 2026-08-06

### ADR-039 — Classes Domain Modernization Strategy APPROVED → FROZEN

Governance-only ADR per BCMP-012 Discovery under the BCMP Constitution v1.0 (Phase 1; **zero code/schema/migrations/tests/commits**). Ratifies the last option-D surface — **Classes BC** — on the live `classes` table verbatim (14 cols / 0 rows; `uq_class_code_per_school` pre-exists; FK anchors school/program/academic_year NOT NULL; no tenant/version/status-enum). R-1 **DELETE rejected → 405 unrouted + soft deactivate** (is_active=false the ONLY terminal; classes.delete removed; structural guard — 0 consumers today); R-2 **cascade policy** — zero cascades on the class model, parent-model cascades untouched/unreachable, DB FK NO ACTION (ADR-038 R-2 precedent); R-3 **single Class aggregate 1:1** (no Group merge — D-1 C rejected); R-4 **legacy retirement** — class_service (189 LOC)/class_repository/exceptions.classes deleted + frozen academic_year_repository & plural exceptions RETIRED (ADR-038 R-4 realization), program_repository stays frozen (certified Admission/Group read-probes — evidence correction to boundary §6), class_model retained additively (+tenant_id/+version) as the Academic Year close-guard ORM anchor (zero certified-code changes); R-5 additive migration tenant_id (backfill=school_id) + version DEFAULT 1 + ix_classes_tenant_id, NO unique to add, single head onto `f6b1a2c3d4e5`, roundtrip; R-6 **3 codes** classes.view/create/update; R-7 lifecycle ACTIVE↔INACTIVE boolean only (no status machine); R-8 PG-enum N/A; R-9 boundary = classes only (Program/AcademicYear identity anchors; Groups/Enrollment/Learning Sessions/Teachers unaffected; year close-guard kept read-only); R-10 standard gates + BCMP-012R §14 checklist; 4 v1 events (Created/Updated/Deactivated/Activated — tenant_id mandatory, post-commit, catalog-only); D1 NO ACL (zero-translation mapper); OQ-1…OQ-10 resolved in §1. Baseline **2,296 − 0 + N**; OpenAPI **85/115 → 85/114 estimate**; ADRs 14 → **15 APPROVED (025–039)**; doc `docs/architecture/adr/ADR-039-classes-domain-modernization.md`. **Classes UNBLOCKED — next: BCMP-012 implementation per ADR-039.**

### Changed (ADR-039 governance)

- `docs/architecture/adr/ADR-039-classes-domain-modernization.md` — NEW (14 sections + Decision Matrix R-1…R-10 × 8 criteria + BCMP-012R checklist + baseline)
- `ADR_INDEX.md` (Updated: 2026-08-06 (ADR-039); ADR-039 row after ADR-038)
- `PROJECT_STATUS.yaml` (10.57.0; ADR-039 row; next → BCMP-012 implementation per ADR-039)
- `HANDOFF.md` (ADR-039 approval block atop Current State)

## [10.56.0] — 2026-08-06

### BCMP-012 Phase 0 — Classes Discovery COMPLETE (READ ONLY)

Per BCMP Constitution v1.0 (FROZEN). Five deliverables in `verification/`:
`CLASSES_BUSINESS_DISCOVERY.md` (business meaning/lifecycle/ownership/actors/terminology/processes/rules/policies), `BOUNDARY_DISCOVERY.md` (Classes owns its row + vocabulary; identity-only anchors school/program/academic_year; **pure leaf** — 0 FK children, 0 `class_id` columns schema-wide, modern BCs verified class-free; only modern touch = ADR-038 R-3 close-guard COUNT (read-only); **last untouched R-1 divergence: legacy hard-delete + `classes.delete` still live**; frozen readers program_repository + academic_year_repository live only for class_service and retire on modernization), `DISCOVERY_TRACEABILITY.md` (E-1..E-12 all live: 14 cols/0 rows, `uq_class_code_per_school` pre-exists, no tenant/version/status, only migration = initial `ff5db1e83255`, class files zero-diff since `c5cf391`, zero dedicated tests), `DISCOVERY_DECISION_MATRIX.md` (D-1 **Option A one-BC** vs B frozen-legacy vs C merge-into-Groups; D-2 delete rejected → guarded is_active soft-terminal/405/no seed code; FK anchors identity-only; NONE unique to add; capacity = nominal bound no invented enforcement), `DISCOVERY_OPEN_QUESTIONS.md` (OQ-1..OQ-10 for ADR phase: future consumers, Class-vs-Group semantics, missing level, capacity meaning, operator roles, year-end vs close-guard, display_order, rooms/shifts scope, why 0 rows). Zero code/schema/migrations/tests/commits.

### Changed

- `verification/CLASSES_BUSINESS_DISCOVERY.md` — NEW (BCMP-012 Phase 0)
- `verification/BOUNDARY_DISCOVERY.md` — NEW
- `verification/DISCOVERY_TRACEABILITY.md` — NEW
- `verification/DISCOVERY_DECISION_MATRIX.md` — NEW
- `verification/DISCOVERY_OPEN_QUESTIONS.md` — NEW
- `PROJECT_STATUS.yaml` (10.56.0; BCMP-012 Discovery row; next → ADR-039)
- `HANDOFF.md` (Discovery block atop Current State)
- `CHANGELOG.md` ([10.56.0])

## [10.55.0] — 2026-08-06


### ARCHITECTURE HISTORY — OFFICIAL v1.0 (ARB, append-only)

`docs/architecture/ARCHITECTURE_HISTORY.md` — the official historical record of the platform's architecture evolution (complements per-decision ADRs). Six phases, evidence-backed from repo records: **Phase 0 Foundation (2026-07-26)** — DDD/Clean Architecture/Modular Monolith chosen; Program = Golden Reference (47 tests). **Phase 1 Core Domain (07-26…29)** — Shared Kernel; CORE-001A → Core Domain CERTIFIED v1.0.1; ADR-021 freeze; ADR-023 repository-first; ADR-024 StronglyTypedId. **Phase 2 Finance (07-29 → 08-04/05)** — legacy Finance CERTIFIED v1.0 (FIN-007, 12 audits) with island surface (BillingAccount/PaymentRequest/Ledger/CashSession/Discount/Refund/CreditTransfer); ADR-035/BCMP-008 re-anchored Finance = Accounts Receivable on the 3 live tables (financial_contracts/invoices/payments); ledger/cash-session/refund machinery REJECTED (C9 + ADR-022-N4 refunds DEFERRED v1.1); Finance CERTIFIED 2026-08-05. **Phase 3 Identity Platform (07-31→08-01)** — ADR-025 Shared Kernel v1.1 freeze; ADR-026 Identity BC; universal Person (person_id), Guardian model, RBAC + Authorization Engine, ADR-027 Tenant = School. **Phase 4 BCMP (08-02…06)** — ADR-028 strategy; Exec Standard; PC-001/PC-002; BCMP-001…011 → 12 certified contexts; BCMP-009/010/011 consecutive zero-finding certifications; BCMP Constitution v1.0 FROZEN. **Phase 5 Platform Stabilization — RESERVED.** Chronological milestones; engineering evolution (ADR → decision matrix → repository-first → independent certification → corrective/focused chains → stage-7 two-commit → constitution); statistics (14 APPROVED ADRs 025–038; shared kernel v1.1; BCMP v1.0; 2,296/0 tests; mypy 596; OpenAPI 85 paths/115 methods; alembic single head f6b1a2c3d4e5; PG 34 tables/11 enums; CORE_FROZEN); lessons learned (5 append-only); future milestones reserved (BCMP-012 Classes, seed closure, ADR_INDEX note, v1.1 deferred). Append-only; corrections appended, never edited.

### Changed

- `docs/architecture/ARCHITECTURE_HISTORY.md` — NEW (v1.0 OFFICIAL, append-only)
- `PROJECT_STATUS.yaml` (10.55.0; ARCHITECTURE HISTORY row; next → BCMP-012 per Constitution)
- `HANDOFF.md` (Architecture History block atop Current State)
- `CHANGELOG.md` ([10.55.0])

## [10.54.0] — 2026-08-06


### BCMP Constitution v1.0 — PROCESS FROZEN (ARB)

Governance-only freeze of the modernization process itself, validated by three consecutive certified cycles with zero findings (BCMP-009/010/011). `docs/governance/BCMP_CONSTITUTION.md` is the official reference for HOW modernization is performed (no individual BC): 12 chapters — Purpose; Scope + exemptions (non-boundary bugfixes/read-only additions/data ops/seed practice) + one-BC-per-cycle boundary rule; 7-phase lifecycle (Discovery READ ONLY → ADR frozen → Implementation → Independent Certification READ ONLY → Stage-7 two-commit → Freeze); mandatory gates with entry/exit/evidence per phase; architecture rules (no ownership drift, no cross-BC imports, no redesign, no ADR modification, reuse certified patterns, commit-free repo, rules in Domain, storage is contract); migration rules (additive-first, backfill, rollback, single head, throwaway-PG roundtrip, live PG smoke, server defaults, sqlite chain protected, no unique without evidence); testing rules (8 layers, recorded counts, quarantine gates mypy/ruff/compileall/configure_mappers); certification rules (READ ONLY, no fixes, PASS/FAIL only, evidence IDs); governance rules (APPEND never replace, zero commits until stage-7, verification reports); templates (7 official models cited); success metrics (zero drift/zero regressions/single head/backward compat/compliance); change policy (frozen; Decision Matrix + ADR + ARB approval; next-cycle only). Supersedes BCMP_EXECUTION_STANDARD.md on conflict.

**VERDICT: ✓ BCMP PROCESS v1.0 FROZEN.**

### Changed

- `docs/governance/BCMP_CONSTITUTION.md` — NEW (v1.0 FROZEN)
- `PROJECT_STATUS.yaml` (10.54.0; PROCESS FROZEN row; next → BCMP-012 under Constitution)
- `HANDOFF.md` (Constitution block atop Current State)
- `CHANGELOG.md` ([10.54.0])

## [10.53.0] — 2026-08-06


### BCMP-011 CERTIFIED (BCMP-011R — PASS, 0 findings, 3 INFO)

Independent certification review (READ ONLY — HEAD stayed 03d2c2f; zero code/commits). All gates re-run on the live repo + dev PG + throwaway `edunova_011r` (created, exercised, dropped): pytest 2,296/0 (2,187 + 109 exact: 18+25+21+30+4+11); ruff app/scripts clean; mypy app/ 596 files; compileall + configure_mappers OK; OpenAPI 85 paths / 115 methods — ADR-038 §9 estimate matched EXACTLY (enum tokens PG-verbatim; no version; school_id mirror; no DELETE → 405 unauthenticated-confirmed); alembic single head f6b1a2c3d4e5 current==head; migration roundtrip re-executed (upgrade → 9-col legacy row → downgrade intact → re-upgrade backfill tenant_id=sch-leg/version 1/index+unique recreated; DB dropped); live PG smoke SMOKE PASS (create/dup-409/overlap-409/update/get/list/close/reactivate/guard-409 row-stays-ACTIVE/switch-auto-close/stale-ConflictError/isolation/cleanup); runtime smoke green; dev DB untouched (0 rows before+after; 34 tables/11 enums; enrollments identity-only). Certified BCs + frozen reader + plural exceptions zero-diff; model diff = R-2 cascade only; F3 auth unchanged (28 passed). INFO-1 (ADR-038 §11 batch-mode caption vs native add_column — functional parity, chain test 1/1, ADR_INDEX note at stage-7 — 010R INFO-4 precedent) / INFO-2 (reviewer-seeded rows tenant_id='' until backfill — unreachable) / INFO-3 (dev-DB seed lag — deploy re-run). Report: `verification/BCMP-011R_CERTIFICATION_REVIEW.md`. **Next: BCMP-012 Phase 0 (Classes BC).**

### Changed

- `verification/BCMP-011R_CERTIFICATION_REVIEW.md` — NEW (independent review, 34 checks / 0 failed / 3 INFO)
- `PROJECT_STATUS.yaml` (10.53.0; BCMP-011 CERTIFIED row; next → BCMP-012 Discovery)
- `HANDOFF.md` (CERTIFIED block atop Current State)
- `CHANGELOG.md` ([10.53.0])

## [10.52.0] — 2026-08-06


### BCMP-011 — Academic Years Domain Modernization IMPLEMENTED (per ADR-038)

Six phases exactly to the ratified catalog (ADR-037 reference pattern), zero commits (deferred to certification). Legacy runtime retired (`academic_year_service.py` deleted — 205 LOC, 0 importers; singular `exceptions/academic.py` deleted — 0 importers; router + schemas replaced in place; frozen reader + plural exceptions retained for `class_service`; model R-2 cascade removed). Additive migration `f6b1a2c3d4e5` (single head ← `e4f8a1b2c9d6`; `tenant_id` backfill=school_id + `version` server_default 1 + `ix_academic_years_tenant_id`; no unique added — pre-exists; roundtrip on throwaway `edunova_011` PASS, DB dropped; dev PG at head). AcademicYear aggregate (PG-verbatim PLANNED/ACTIVE/CLOSED/ARCHIVED; ACTIVE↔INACTIVE lifecycle only; dual-flag single rule R-7; 4 events v1); close-guard 409 over any tenant-scoped Class row (R-3); tenant-scoped/version-guarded/commit-free repo + zero-translation mapper; 2 commands + 2 queries; 4-endpoint API (no DELETE → 405; ownership probes 403; 409 dup name/overlap; 400 invalid dates/inactive→inactive); seed 3-code family. **Gates: pytest 2,296/0 (2,187 + 109 exact: 18+25+21+30+4+11); ruff clean; mypy app/ 596 files; compileall + configure_mappers OK; OpenAPI 85 paths / 115 methods — ADR-038 estimate matched EXACTLY; alembic single head `f6b1a2c3d4e5` current==head; PG roundtrip + live PG smoke SMOKE PASS + runtime smoke (200/200/401/405) green.** Report: `verification/BCMP-011_IMPLEMENTATION_REPORT.md`. **Next: BCMP-011R independent certification review (ADR-038 §14, 12-item checklist).**

### Changed

- `verification/BCMP-011_IMPLEMENTATION_REPORT.md` — NEW (16 sections)
- `backend/alembic/versions/f6b1a2c3d4e5_bcmp011_academic_year_modernization.py` — NEW (additive migration)
- `backend/app/domains/academic_year/` — NEW (11 files: aggregate, identifiers, 4 events, repository ABC)
- `backend/app/application/academic_year/` — NEW (5 files: commands/queries/dtos/handlers)
- `backend/app/infrastructure/persistence/academic_year/` — NEW (4 files: tables/mapper/repository)
- `backend/app/api/v1/academic_years.py` — REPLACED in place (4 endpoints, no DELETE)
- `backend/app/schemas/academic_year.py` — REPLACED in place (extra=forbid, PG-verbatim enums, pagination retired)
- `backend/app/models/academic_year.py` — R-2 cascade removed (frozen otherwise)
- `backend/app/services/academic_year_service.py` — DELETED (205 LOC)
- `backend/app/exceptions/academic.py` — DELETED (0 importers)
- `backend/scripts/seed_identity_roles.py` — `academic_years.delete` removed (3-code family)
- `backend/scripts/smoke_academic_years_pg.py` — NEW (live PG smoke runbook)
- `backend/tests/` — +109 (domain 18 / application 25 / infra 21 / API 30 / contract 4 / framework walk 11); F3 auth + shared chain fixtures additive columns
- `PROJECT_STATUS.yaml` (10.52.0; BCMP-011 IMPLEMENTED row; next → BCMP-011R)

## [10.51.0] — 2026-08-06

### ADR-038 — Academic Years Domain Modernization APPROVED → FROZEN

Governance-only ADR per BCMP-011 Discovery (STOP GATE HIT / GO GATE MET — Academic Years BC; ADR-028 Option D approval gate; ADR-037 = reference pattern). Ratified catalog: live `academic_years` verbatim (9 cols / 0 rows; `uq_school_academic_year` unique ALREADY present). R-1 delete rejected → guarded deactivation/close (409 while any class references; no route → 405); R-2 `AcademicYear.classes` cascade removed; R-3 single aggregate (is_current legacy-parity; no status machine); R-4 frozen legacy reader retained for legacy `class_service` (zero certified-code changes — Enrollment BC identity-only); R-5 additive `tenant_id` (backfill=school_id) + `version` + tenant index (single head; no unique to add); R-6 3 codes `academic_years.view/create/update`; R-7 dual-flag → single domain rule (is_current=True ⇒ ACTIVE; switch auto-closes previous); R-8 enums PG-verbatim; R-9 boundary = academic_years only; R-10 explicit BCMP-011R checklist (12 items). Baseline 2,187 + N; OpenAPI 85/116 → 85/115 estimate. ADRs 13 → 14 APPROVED (025–038). Doc: `docs/architecture/adr/ADR-038-academic-years-domain-modernization.md`. **No code/schema/migrations/commits.**

### Changed (ADR-038 governance)

- `docs/architecture/adr/ADR-038-academic-years-domain-modernization.md` — NEW (14 sections + Decision Matrix A/B/C × 8 criteria)
- `verification/BCMP-011_DISCOVERY_REPORT.md` — NEW Discovery (STOP GATE HIT / GO GATE MET — Academic Years)
- `ADR_INDEX.md` (Updated: 2026-08-06 (ADR-038); ADR-038 row after ADR-037)
- `PROJECT_STATUS.yaml` (10.51.0; ADR-038 row; next → BCMP-011 implementation per ADR-038)
- `HANDOFF.md` (ADR-038 approval block atop Current State)

---

## [10.50.0] — 2026-08-06

### BCMP-010 — Students Domain Modernization CERTIFIED (BCMP-010R PASS — 0 findings, 4 INFO)

Independent certification review re-ran every gate: **2,187/0** (2,097 + 90 exact), ruff app/scripts clean, mypy app/ 578 files, OpenAPI 85 paths / 116 methods (no students DELETE — 405 routing-level confirmed), alembic single head `e4f8a1b2c9d6` current==head, migration roundtrip re-executed on throwaway `edunova_010r` (legacy row intact, backfill tenant_id=school_id, unique/index recreated, DB dropped), live PG smoke re-run through real app classes (**SMOKE PASS**: create/duplicate-409/update/get/list/deactivate/reactivate/3× guard 409 row-stays-ACTIVE/terminal-enrollment-allowed/stale-ConflictError/tenant-isolation/cleanup), runtime smoke green (200/200/401/405), dev DB untouched. **Stage-7 commit `dcc02e3`** (feat). Review: `verification/BCMP-010R_CERTIFICATION_REVIEW.md`. **Next: BCMP-011 Phase 0 Discovery (Academic Years BC).**

### Changed (Stage-7 certification)

- `verification/BCMP-010R_CERTIFICATION_REVIEW.md` — NEW independent certification review (PASS, 0 findings, 4 INFO)
- `PROJECT_STATUS.yaml` (10.50.0; BCMP-010 CERTIFIED row; next → BCMP-011 Discovery)
- `HANDOFF.md` (BCMP-010 CERTIFIED block atop Current State)

---

## [10.49.0] — 2026-08-05

### BCMP-010 — Students Domain Modernization IMPLEMENTED (ready for BCMP-010R)

ADR-037 implemented exactly. Legacy Students runtime retired (`app/services/student_service.py` deleted — 113 LOC, 0 importers; router + schemas replaced in place; frozen `StudentRepository` + `app/models/student.py` retained read-only for the certified admission/assessment validators — zero certified-code changes). **Additive migration `e4f8a1b2c9d6`** (single head): `tenant_id` (backfill = school_id) + `version` + `ix_students_tenant_id` + **`uq_students_school_id_student_code`** (R-2 dual enforcement; batch-mode for the shared sqlite chain test); no tables/enums/FKs/drops; PG roundtrip verified on throwaway DB (upgrade → legacy row → downgrade intact → re-upgrade); dev PG upgraded, students 0 rows. **Student aggregate** (16 ratified cols 1:1; ACTIVE ↔ INACTIVE lifecycle only — no status machine; R-8 PG-verbatim enums; guarded deactivation replaces delete — R-1; 4 v1 events, tenant mandatory, post-commit, catalog-only). **Repo** (tenant-scoped / commit-free / version-guarded ConflictError / deactivate-guard 409 over non-terminal enrollments + ANY admission request + ANY assessment roster row — all 3 verified live / zero-translation mapper). **API** — 4 endpoints, **no DELETE (405)**; `students.view/create/update` (delete removed from seed); ownership probes 403; duplicate code 409; inactive→inactive 400; extra fields 422. **Gates: pytest 2,187/0** (2,097 + 90 exact), ruff clean, **mypy app/ 578 files**, OpenAPI **85 paths / 116 methods** (ADR-037 §14 estimate 87/121 reconciled — report §10; ADR frozen, ADR_INDEX note appended), alembic single head `e4f8a1b2c9d6` current==head, throwaway PG roundtrip + live PG smoke + runtime smoke green. Report: `verification/BCMP-010_IMPLEMENTATION_REPORT.md`. No commits (deferred until certification).

### Changed (BCMP-010 implementation)

- `backend/app/services/student_service.py` — DELETED (legacy runtime; 0 importers)
- `backend/app/api/v1/students.py` — replaced: ratified 4-endpoint router (no DELETE)
- `backend/app/schemas/student.py` — replaced: ratified schemas (extra=forbid; PG-verbatim enums)
- `backend/alembic/versions/e4f8a1b2c9d6_bcmp010_student_modernization.py` — NEW additive migration (R-5/R-2)
- `backend/app/domains/student/`, `backend/app/application/student/`, `backend/app/infrastructure/persistence/student/` — NEW ratified Students catalog
- `backend/scripts/seed_identity_roles.py` — `students.delete` removed (R-6; 3-code family)
- `backend/scripts/smoke_students_pg.py` — NEW live PG smoke runbook (SMOKE PASS)
- Tests: `tests/domains/student/` (14) · `tests/application/student/` (33) · `tests/infrastructure/student/` (18) · `tests/api/business/test_students_api.py` (23) · contract row in `tests/domains/shared/test_read_repository.py` (+4) · `tests/api/business/test_business_authorization.py` (legacy /students/ → ratified surface)
- `verification/BCMP-010_IMPLEMENTATION_REPORT.md` — NEW implementation report
- `PROJECT_STATUS.yaml` (10.49.0; BCMP-010 IMPLEMENTED row; next → BCMP-010R), `HANDOFF.md` (implementation block), `ADR_INDEX.md` (OpenAPI reconciliation note)

---

## [10.48.0] — 2026-08-05

### ADR-037 — Students Domain Modernization APPROVED → FROZEN

Governance-only ADR (zero code/schema/migrations/commits) ratifying the BCMP-010 Discovery verdict (**STOP GATE HIT / GO GATE MET — next BC = Students**, per ADR-028 Option D approval gate). Canonical catalog = the live `students` table verbatim (15 cols / 0 rows; enums `gender` MALE/FEMALE + `studentstatus` ACTIVE/SUSPENDED/GRADUATED/TRANSFERRED; FK→schools; no version/tenant_id/DB-unique). Resolves R-1…R-10: **delete rejected (R-1)** → guarded deactivation (PUT status change to soft-terminal state; **409 guard** vs non-terminal enrollments/admission requests/assessment roster rows — 3 certified FK children BCMP-002/006/007); **R-2 dual enforcement** UNIQUE(school_id, student_code) DB + application 409 (service-only today → race 500); R-3 deactivate-guard ConflictError 409; R-4 **frozen `StudentRepository` retained** (Admission + Assessment validators — zero certified-code changes; reference-only anchor); R-5 additive `tenant_id` (backfill = school_id) + `version` + tenant index (single head); R-6 **3 permission codes** (`students.view/create/update` — delete removed; Teacher keeps view/update); R-7 identity-only reference contracts; R-8 enums ratified PG-verbatim (aggregate names = PG labels); R-9 guardian fields legacy-parity; R-10 `classes`/`academic_years`/`teachers` out of scope; **4 v1 events** (StudentCreated/Updated/Deactivated/Activated — tenant_id mandatory, post-commit, catalog-only); certified repo standards + zero-translation mapper + **D1 — NO ACL**; retirement (router/service/schemas; frozen reader kept); baseline **2,097 − 0 + N + 1**; OpenAPI **85 → 87 paths / 117 → 121 methods** (estimate — empirical at implementation); **ADRs 12 → 13 APPROVED (ADR-025…037)**. Doc: `docs/architecture/adr/ADR-037-students-domain-modernization.md`. **Students UNBLOCKED — next: BCMP-010 implementation per ADR-037.**

### Changed (ADR-037)

- `docs/architecture/adr/ADR-037-students-domain-modernization.md` — NEW (ADR-037 APPROVED → FROZEN)
- `ADR_INDEX.md` — ADR-037 row (13 APPROVED)
- `PROJECT_STATUS.yaml` — ADR-037 row; version 10.48.0; next → BCMP-010 implementation
- `HANDOFF.md` — ADR-037 approval block; next → BCMP-010 implementation
- `CHANGELOG.md` — this ADR entry

---

## [10.47.0] — 2026-08-05

### BCMP Program Checkpoint 002 (BCMP-PC-002) — APPROVED

Governance state capture after BCMP-001…BCMP-009 — NOT an ADR / sprint / implementation (zero code, no schema/migration changes, no commits). **READ-ONLY checkpoint**; every statement verified from live evidence (git history, live repo, approved ADRs, certified reports, live PostgreSQL, OpenAPI, Alembic, runtime, BCMP-PC-001). Baseline: **9 certified BCMP BCs** (Teaching, Enrollment, Group, Program, Attendance, Admission, Assessment, **Finance, Subjects**) + Identity = **10 certified contexts**; **ADR-025…036 = 12 APPROVED** (9 BCMP-governing, 028…036; ADR-035/036 FROZEN); Execution Standard validated on all 9 sprints (OGR-001 exercised at 002AR/004AR/005AR/006AR/007BR/008AR; clean PASS chains 003R/009R); Stage-7 chain live-verified (007 `9f1da97`+`862daf0` → 008 `2f55015`+`85cc9cb` → 009 `f682095`+`d80d560`; HEAD `d80d560`); **no new architectural pattern outside approved ADRs** — 13/13 certified patterns re-executed by BCMP-008/009 (tenant-by-construction, version tokens, optimistic locking, delete/guards 409, reference-only anchors, same-tenant probes, zero-translation D1 NO ACL, commit-free repos, post-commit events, vocabulary freeze, single writer, additive migrations); cross-BC contracts re-verified by live grep (finance = Enrollment anchor; subjects = Enrollment+Group anchors via frozen legacy `SubjectRepository`; GroupPriceSet/refunds deferred); migration standards live-verified (single head `d7a1b2c3e4f5` current == head; additive `c9d4e5f6a7b8`+`d7a1b2c3e4f5`; **PG 34 tables/11 enums unchanged since PC-001**; version + tenant_id columns; roundtrip on throwaway PG at 009R); vocabulary freeze live-probed (billing/refund/payment_request/cash_session, course/curriculum/subject-category/discipline/module/subject-type, skill machinery — all absent; `unit_number` = ratified Teaching column); **live metrics: pytest 2,097/0 (293 warnings), ruff app clean (tests = frozen 11-site baseline), mypy 559 files, compileall + configure_mappers OK, OpenAPI 85 paths/117 methods (0 `/billing`), alembic single head `d7a1b2c3e4f5`**; deferred: refunds v1.1 (ADR-035 C9), GroupPriceSet (ADR-030 R-7), TECH-002 current-user stack, Option-D surfaces, INFO-1 seed closure (deployment). Doc: `docs/governance/BCMP_PROGRAM_CHECKPOINT_002.md`. **Program ready for BCMP-010 Phase 0 Discovery.**

### Changed (BCMP-PC-002)

- `docs/governance/BCMP_PROGRAM_CHECKPOINT_002.md` — NEW (checkpoint 002 — APPROVED)
- `PROJECT_STATUS.yaml` — BCMP-PC-002 APPROVED row; version 10.47.0; phase comment 10 certified contexts
- `HANDOFF.md` — current state = BCMP-PC-002 APPROVED; next → BCMP-010 Discovery
- `CHANGELOG.md` — this checkpoint entry

---

## [10.46.0] — 2026-08-05

### BCMP-009 — Subjects Domain Modernization (IMPLEMENTATION COMPLETE — READY FOR BCMP-009R)

Implemented exactly per ADR-036 (FROZEN). **No rejected vocabulary survived** — verified by probes (`course`, `curriculum`, `subject-category`, `discipline`, `module`, `subject-type`, `subjects.delete`, `DELETE /subjects/{id}` all absent in the new surface; DELETE returns 405 — not routed).

- **Legacy retirement:** unmounted `app/api/v1/subjects.py` replaced by the ratified router (now mounted in `app/main.py` after finance); `app/services/subject_service.py` **deleted** (0 importers verified by grep); legacy `app/schemas/subject.py` replaced (`extra="forbid"` — unratified fields 422). **Frozen readers retained** (ADR-036 R-4): `app/repositories/subject_repository.py` (live Group-BC ADR-030 invariant-3 reader — `groups.py` + `group/handlers.py`) and `app/exceptions/subjects.py` (`group_service.py` importer). `app/models/subject.py` kept as catalog on `Base.metadata` with additive columns and **`cascade="all, delete-orphan"` removed** (R-2).
- **Additive migration** `d7a1b2c3e4f5` (`bcmp009_subject_modernization`, down `c9d4e5f6a7b8`, single head): `subjects.version` (server_default 1, ConcurrencyToken ADR-028 P4) + `subjects.tenant_id` (backfilled from `school_id` — ADR-027 mirror) + `ix_subjects_tenant_id`. **No new tables/enums/FKs/drops/unique changes.** Dev PG upgraded; `subjects` = 0 rows; constraints (2 uniques + school FK) verified intact.
- **Domain:** `Subject` aggregate 1:1 with the live table — lifecycle = `is_active` boolean ONLY (created true; deactivate = soft-terminal delete replacement; activate restores); no status machine, no domain exceptions; **4-event frozen catalog** (SubjectCreated/Updated/Deactivated/Activated — tenant_id mandatory, post-commit, catalog-only, zero subscribers verified); 11 framework-independent files.
- **Infrastructure:** `SqlAlchemySubjectRepository` — tenant-scoped (unscoped writes refuse), version-guarded UPDATE → ConflictError → 409 (stale update tested), commit-free, single-writer zero-translation mapper (school_id == tenant_id verified on live PG), **deactivate-guard** `count_references` (raw COUNT over non-terminal enrollments + any group — terminal enrollments do NOT block; cross-tenant references do not count).
- **Application:** 2 commands + 2 queries + 4 handlers — code/name uniqueness → 409 (legacy `SubjectAlreadyExistsException` parity, dual-enforced by live PG uniques); deactivate-guard → 409; reactivate unrestrained; cross-tenant → 404; combined edit+deactivate event order [SubjectUpdated, SubjectDeactivated]; noop emits no events.
- **API:** 4 endpoints `GET/POST /subjects` + `GET/PUT /subjects/{subject_id}` — **NO DELETE (405 tested)**; ownership probes → cross-tenant **403** (ID-008A); gated `subjects.view/create/update` (**no delete code**); school_id mirror; version never exposed. **OpenAPI 83 → 85 paths / 113 → 117 methods** — empirical reconciliation: `/subjects` + `/subjects/{id}` = +2 unique paths (ADR-036 §14 estimated 84; frozen ADR untouched, ADR_INDEX carries the appended note, report §10).
- **Seed:** `scripts/seed_identity_roles.py` — `subjects.view/create/update` on super_admin + School Admin; `subjects.delete` removed (R-1). Dev DB seed run deferred → INFO (BCMP-008 precedent).
- **Tests:** **2,097 passed / 0 failed** (= 2,020 + 77 exact: 8 domain + 17 application + 14 infrastructure + 23 API + 4 read_repository contract rows + 11 framework-independence walk). Ruff app clean (tests = frozen 11-site baseline); mypy 559 files; compileall + configure_mappers OK; alembic single head `d7a1b2c3e4f5` current==head; PG roundtrip (insert → version-guarded deactivate → cleanup, 0 residue) + live smoke (openapi/docs 200, subjects 401) green.

Report: `verification/BCMP-009_IMPLEMENTATION_REPORT.md`. **Next: BCMP-009R independent certification review.**

### Changed (BCMP-009)

- `backend/alembic/versions/d7a1b2c3e4f5_bcmp009_subject_modernization.py` — NEW (additive; down `c9d4e5f6a7b8`)
- `backend/app/domains/subject/` — NEW (11 files: aggregate + 4 events + ABC)
- `backend/app/application/subject/` — NEW (commands/queries/handlers/dtos)
- `backend/app/infrastructure/persistence/subject/` — NEW (core table + mapper + repository)
- `backend/app/api/v1/subjects.py` — REPLACED (ratified 4-endpoint surface)
- `backend/app/schemas/subject.py` — REPLACED (extra="forbid")
- `backend/app/models/subject.py` — additive tenant_id/version; cascades removed (R-2)
- `backend/app/main.py` — subjects router mounted
- `backend/app/services/subject_service.py` — DELETED (0 importers)
- `backend/scripts/seed_identity_roles.py` — subjects family 3 codes; delete removed
- `backend/tests/domains/subject/` `tests/application/subject/` `tests/infrastructure/subject/` `tests/api/business/test_subjects_api.py` — NEW (62 tests)
- `backend/tests/domains/shared/test_read_repository.py` — subject contract row (+4)
- `verification/BCMP-009_IMPLEMENTATION_REPORT.md` — NEW
- `ADR_INDEX.md` — ADR-036 row correction note (84 → 85 paths empirical; ADR frozen)
- `PROJECT_STATUS.yaml` / `HANDOFF.md` — BCMP-009 IMPLEMENTED row; next → BCMP-009R

### BCMP-009 CERTIFIED (BCMP-009R — PASS)

Independent certification review complete — **BCMP-009R PASS (0 findings; 4 INFO)**: INFO-1 dev-DB permission seed lag (School Admin still carries `subjects.delete` until the idempotent seed re-run at deployment); INFO-2 ADR-036 §14 OpenAPI estimate 84 vs runtime 85 (reconciliation in implementation report §10; ADR frozen, ADR_INDEX note appended); INFO-3 contract-row “+1” → realized +4 parametrized cases (BCMP-007 precedent); INFO-4 audit columns NULL (Group precedent). All 8 gates independently re-run at review: pytest **2,097/0** (= 2,020 + 77 exact), ruff app clean (tests = frozen 11-site baseline), mypy **559 files**, compileall + configure_mappers OK, OpenAPI **85 paths / 117 methods**, alembic single head `d7a1b2c3e4f5` current == head. Migration roundtrip (upgrade → backfill tenant_id == school_id → downgrade → re-upgrade) verified on throwaway PG; live PG smoke through the real app classes green (create/read/update/deactivate/reactivate/guard-CONFLICT 409/stale-ConflictError/tenant-isolation/cleanup); runtime smoke (openapi 200 / docs 200 / subjects 401); dev DB untouched. Reports: `verification/BCMP-009_DISCOVERY_REPORT.md` + `BCMP-009_IMPLEMENTATION_REPORT.md` + `verification/BCMP-009R_CERTIFICATION_REVIEW.md`. **BCMP-009 → CERTIFIED (stage-7 commit `f682095`).** Next: **BCMP-010 Phase 0 Discovery**.

### Changed (Stage-7)

- `verification/BCMP-009R_CERTIFICATION_REVIEW.md` — NEW (independent certification review — PASS)
- `PROJECT_STATUS.yaml` — BCMP-009 CERTIFIED row (commit `f682095`); next → BCMP-010 Discovery + INFO-1 seed closure
- `HANDOFF.md` — current state BCMP-009 CERTIFIED (stage-7 commit `f682095`); next → BCMP-010 Discovery
- `CHANGELOG.md` — this certification entry

---

## [10.45.0] — 2026-08-05

### ADR-036 — Subjects Domain Modernization APPROVED → FROZEN

Governance-only ADR (zero code/schema/migrations/commits) ratifying the BCMP-009 Discovery verdict (**STOP GATE HIT / GO GATE MET**): **next Business Context = Subjects** — single evidence-backed context on the live `subjects` table (13 columns, 0 rows; UNIQUE(school_id, code)+UNIQUE(school_id, name); FK→schools; no version/tenant_id/enum). Resolves R-1…R-9: **delete rejected** (no DELETE endpoint, no `subjects.delete` permission — replacement = guarded deactivation, soft-terminal 409); R-2 ORM `cascade="all, delete-orphan"` removed (certified Enrollment/Group rows can never be cascade-deleted); R-3 deactivate-guard ConflictError 409 (referenced by any non-terminal Enrollment or any Group); R-4 **reference-only anchor contract** — Enrollment (BCMP-002) + Group (BCMP-003) remain consumers; frozen legacy `SubjectRepository` retained read-only for Group's ADR-030 invariant-3 validator (zero certified-code changes; Finance frozen-reader precedent); R-5 additive `tenant_id` (backfill = school_id mirror, ADR-027) + `version` + index — single alembic head preserved, no new tables/enums/drops; R-6 `is_active` stored legacy-parity attribute (no invented status machine); R-7 permission family extended to super_admin + School Admin; R-8 (dormant Enrollment `AcademicYear` entity) + R-9 (identity legacy tables) recorded out of scope. Catalog: **Subject 1:1 `subjects`** — single-writer, no invented entities, no duplicated ownership; **4 v1 events** (SubjectCreated/Updated/Deactivated/Activated — tenant_id mandatory, post-commit only, catalog-only); certified repo standards (scoped/commit-free/ConflictError/delete-guard/single-writer) + zero-translation mapper; authorization **`subjects.view/create/update`** (delete removed); **D1 — NO ACL** (zero-translation; is_active/uniqueness carry no semantic divergence); retirement plan (unmounted router + service + schemas ≈434 LOC retired; frozen readers + `models/subject.py` catalog retained with additive columns); baseline recorded: tests **2,020/0** → **2,020 − 0 + N + 1** (exact N measured at implementation), OpenAPI **83 → 84 paths**, ADRs 11 → **12 APPROVED** (025–036). Doc: `docs/architecture/adr/ADR-036-subject-domain-modernization.md`. **Subjects UNBLOCKED — next: BCMP-009 implementation per ADR-036.**

### Changed (ADR-036)

- `docs/architecture/adr/ADR-036-subject-domain-modernization.md` — NEW (governance-only ratification)
- `ADR_INDEX.md` — ADR-036 row + summary (11 → 12 APPROVED)
- `PROJECT_STATUS.yaml` — BCMP-009 Discovery row + ADR-036 row; next → BCMP-009 implementation
- `HANDOFF.md` — current state + next
- `CHANGELOG.md` — this entry

---

## [10.44.0] — 2026-08-04

### BCMP-007 — Assessment Domain Modernization (IMPLEMENTATION COMPLETE — READY FOR BCMP-007R)

Implemented exactly per ADR-034 (FROZEN). **No rejected island concept survived** — verified by probes (`assessment_type`, `unit_number`, `skill_results`, `assessment.delete`, `ListAssessmentsByTypeQuery`, note `category`/`author` all absent in the new surface).

- **Island retirement:** 82 files (`app/domains|application|infrastructure/persistence/assessment`) + **130 island tests** (86/27/17) + 73 framework-independence rows + `read_repository` contract row (realized **−4** parametrized cases — the ADR's “−1” is the fixture-row semantic, re-derived empirically at G5 per ADR-034 §15) + the 32-symbol `app/application/__init__.py` export block (`__all__` = 63, zero dead tokens, import + `import *` verified).
- **Greenfield migration** `b5f9d3e7c1a2` (`bcmp007_assessment_greenfield`, down `a4e8c2f9b1d6`, single head): `assessments` (tenant_id NOT NULL; program_id/level_id FK identity NOT NULL; group_id optional; `assessmentstatus` enum SCHEDULED/IN_PROGRESS/COMPLETED/PUBLISHED; scheduled_date DATE; version) + `assessment_results` (student_id FK NOT NULL; overall_score/overall_grade/pass_fail/teacher_comments/recorded_by/recorded_at; **UNIQUE (assessment_id, student_id)**) + `assessment_notes` (≤2000, ambient created_by) + 6 FKs + 6 indexes. **NOT created:** `skill_results`, `assessment_type`/`unit_number` columns, `teacher_recommendation`, note `category`/`author`. SQLite + **live-PG roundtrips on throwaway DBs** (enum + tables + FKs + unique + indexes verified live); dev DB `edunova` at head `b5f9d3e7c1a2` (3 tables, 0 rows — reconciled in BCMP-007A F-3).
- **Domain:** `Assessment` aggregate (roster ≥ 1 unique student persisted as per-student results; 4-state lifecycle ratified verbatim — reschedule IN_PROGRESS→SCHEDULED re-emits AssessmentScheduled with the updated date; reopen COMPLETED→IN_PROGRESS re-emits AssessmentStarted; PUBLISHED terminal) + `AssessmentResult` + `AssessmentNote`; **6 events v1** (AssessmentScheduled/Started/Completed/Published + StudentPassed/StudentFailed) — every event carries tenant_id + assessment_id + student_id + group_id (+ program_id/level_id).
- **Infrastructure:** `SqlAlchemyAssessmentRepository` — tenant-scoped (`_scoped`, unscoped writes refuse), version-guarded UPDATE (`WHERE version = base` → ConflictError → 409), delete guards (raw COUNT over results/notes → 409), children re-synced in the version-guarded UPDATE, commit-free, zero-translation mappers.
- **Application:** 8 commands (Create/Start/RecordResult/Complete/Publish/Reschedule/Reopen/AddNote) + 5 queries (List/GetById/ByStatus/ByGroup/ByStudent — **no ByType**) + 13 handlers; `_AssessmentReferenceValidator` — same-tenant program/level/group/student probes (404) + level↔program pairing parity (422).
- **API:** 10 endpoints (`app/api/v1/assessment.py`): GET (list + mutually-exclusive status/group/student filters, 422 on combination) + POST `/assessments`, GET `/{id}` (ID-008A ownership probe → 403), POST `/{id}/start|complete|publish|reschedule|reopen|results|notes`; permission-gated **`assessment.view/create/update/grade/result`** (seeded; `assessment.delete` NOT seeded — no delete command exists); error map 404/409/422/400; `school_id` = tenant mirror; version never exposed. **OpenAPI 66 → 75 paths** (10 endpoints; GET+POST share `/assessments` — the ADR's “76” counts endpoints, reconciled empirically at G5).
- **Tests:** 107 new (29 domain + 29 application + 17 infrastructure + 32 API); baseline arithmetic **exact: 2,200 = 2,279 − 130 − 73 − 4 + 21 + 107**. Gates: pytest **2,200/0**; ruff app clean (tests = frozen 11-site baseline); mypy **591 files** (641−82+32); compileall + configure_mappers; alembic single head `b5f9d3e7c1a2`; **live-PG runtime smoke green** (aggregate add/get, FK/UNIQUE/version/delete guards, tenant isolation).
- Report: `verification/BCMP-007_IMPLEMENTATION_REPORT.md`. **Next: BCMP-007R independent certification review.**

### BCMP-007A — Corrective Sprint (findings closure per BCMP-007R)

Resolved exactly the BCMP-007R findings — no redesign, no features, no schema/migration changes, no DB operations:

- **F-1 (LOW) — lifecycle → 409.** ADR-034 §5.5 item 5 / §16 are authoritative: `InvalidAssessmentStateError` now maps to `Failure(code="CONFLICT")` → HTTP **409** (was 400 via the inherited admission mapping). Validation errors (roster ≥ 1, unknown student, note ≤ 2000, PASS|FAIL tokens) remain 400. Tests updated: `test_complete_from_scheduled_is_conflict`, `test_published_is_terminal_409`, `test_complete_from_scheduled_409`, `test_result_blocked_after_publish_409`. Count-neutral.
- **F-2 (MEDIUM) — read_repository contract restored.** `("assessment", AssessmentRepository, Assessment, AssessmentId)` re-added to `REPOSITORY_CONTRACTS` in `tests/domains/shared/test_read_repository.py` per ADR-034 §14 (BCMP-003/004/005/006 precedent) → **+4 parametrized cases**.
- **F-3 (MEDIUM) — dev-DB documentation reconciled.** Live `edunova` alembic_version = `b5f9d3e7c1a2` with the 3 assessment tables (0 rows). All "real dev DB untouched (7b1e5d9c2a83)" statements corrected in PROJECT_STATUS/HANDOFF/CHANGELOG/implementation report; no destructive DB operations executed.
- **INFO — OpenAPI 76 → 75.** ADR-034 §16 roadmap + exit criteria updated to the realized 75 paths (10 endpoints over 9 unique paths — GET+POST share `/assessments`), implementation evidence cited.
- **Final gates: 2,204 passed / 0 failed** (= 2,279 − 130 − 73 − 4 + 4 + 21 + 107; F-2 re-add realized +4); ruff: app clean, tests = frozen 11-site baseline; mypy 591 files; compileall + configure_mappers OK; OpenAPI 75 paths; alembic single head `b5f9d3e7c1a2`. Report: `verification/BCMP-007A_CORRECTIVE_REPORT.md`. **Next: BCMP-007AR.**

### Changed (BCMP-007A)

- `backend/app/application/assessment/handlers.py` — `InvalidAssessmentStateError` → `Failure(code="CONFLICT")` (F-1)
- `backend/app/api/v1/assessment.py` — error-map docstring (lifecycle → 409)
- `backend/tests/application/assessment/test_assessment_application.py` — lifecycle guards assert CONFLICT; test rename (F-1)
- `backend/tests/api/business/test_assessment_api.py` — 3 lifecycle tests assert 409; renames + docstring (F-1)
- `backend/tests/domains/shared/test_read_repository.py` — assessment contract row re-added (F-2)
- `docs/architecture/adr/ADR-034-assessment-domain-modernization.md` — OpenAPI 76 → 75 (INFO)
- `PROJECT_STATUS.yaml`, `HANDOFF.md`, `CHANGELOG.md`, `verification/BCMP-007_IMPLEMENTATION_REPORT.md` — dev-DB state reconciled (F-3)

### BCMP-007B — Documentation Corrective (BCMP-007AR F-4 closure)

Docs-only resolution of the sole BCMP-007AR finding — no code, no tests, no migrations, no API, no runtime changes:

- **ADR_INDEX corrected.** ADR-034 summary row (`ADR_INDEX.md` §ADR-034): “OpenAPI grows 66 → 76 (10 new endpoints)” → **66 → 75 (10 new endpoints over 9 unique paths — GET+POST share `/assessments`; realized spec, corrected from the approval-time estimate at BCMP-007A)**. Matches ADR-034 §16 and the live OpenAPI spec (75 paths).
- **History preserved.** The three dated ADR-034 approval records retain their approval-time “66 → 76” statement with a short correction note appended (PROJECT_STATUS log row, HANDOFF approval block, CHANGELOG [10.43.0] entry — this entry) — no rewriting of historical records (mission instruction).
- **State docs synchronized.** PROJECT_STATUS: BCMP-007AR + BCMP-007B rows added, `next:` → BCMP-007BR; HANDOFF: BCMP-007B current-state block, next-tasks rows (007AR DONE / 007B DONE / 007BR NEXT), footer line appended (007A footer record retained).
- **Consistency verified:** ADR-034 = 75, ADR_INDEX = 75, live OpenAPI = 75 (runtime untouched — verified by `app.openapi()`).

### Changed (BCMP-007B)

- `ADR_INDEX.md` — ADR-034 summary row corrected: OpenAPI 66 → 75 (10 endpoints / 9 unique paths; F-4 closure)
- `PROJECT_STATUS.yaml` — BCMP-007AR + BCMP-007B rows; approval record note appended; next → BCMP-007BR
- `HANDOFF.md` — BCMP-007B current-state block; next-tasks rows; approval-record note appended; footer line appended (007A record retained)
- `CHANGELOG.md` — this entry ([10.43.0] approval-record note appended)
- `verification/BCMP-007B_CORRECTIVE_REPORT.md` — NEW (corrective report)

### BCMP-007 CERTIFIED (BCMP-007BR — PASS)

Focused independent review of the BCMP-007B documentation corrective — **PASS, zero findings**. Full certification chain re-verified: BCMP-007R (PASS WITH FINDINGS: F-1 LOW lifecycle 400-vs-409, F-2 MED read_repository re-add, F-3 MED dev-DB docs, INFO OpenAPI 76 estimate) → **BCMP-007A** corrective (F-1 lifecycle → CONFLICT 409 per ADR-034 §5.5; F-2 `("assessment", AssessmentRepository, Assessment, AssessmentId)` contract row re-added per §14, +4 cases; F-3 dev-DB documentation reconciled — live `edunova` at `b5f9d3e7c1a2`, 3 tables/0 rows) → **BCMP-007AR** (PASS WITH FINDINGS: F-4 NEW LOW — ADR_INDEX:82 stale “66 → 76”; INFO-3 dated approval records) → **BCMP-007B** docs-only corrective (ADR_INDEX → 66 → 75 with reconciliation note; short notes appended to the 3 dated approval records — history preserved; zero runtime changes) → **BCMP-007BR PASS**. Gates identical across 007A → 007AR → 007B → 007BR: pytest **2,204/0** (= 2,279−130−73−4+4+21+107), ruff app clean (tests = frozen 11-site baseline), mypy 591 files, compileall + configure_mappers OK, OpenAPI **75 paths** (10 endpoints / 9 unique paths), alembic single head `b5f9d3e7c1a2` current==head. Documentation internally consistent: **ADR-034 = ADR_INDEX = state records = live OpenAPI = 75**. Reports: `verification/BCMP-007_IMPLEMENTATION_REPORT.md` + `BCMP-007R/007A/007AR/007B/007BR`. **BCMP-007 → CERTIFIED.** Next: **BCMP-008 Phase 0 Discovery** (Finance BC, ADR-028 roadmap).

### ADR-035 — Finance Domain Modernization Strategy (APPROVED → FROZEN)

Governance-only ADR (zero code/schema/migrations/commits) ratifying the BCMP-008 Discovery verdict (**STOP GATE HIT / GO GATE MET**): **Finance = Accounts Receivable — single evidence-backed Business Context** (contract → invoice → payment) on the 3 live tables `financial_contracts`/`invoices`/`payments` (0 rows; 6 FKs; enums `contractstatus` ×4, `invoicestatus` ×4, `paymentmethod` ×6 — catalog and lifecycle **verbatim from live PostgreSQL**). Resolves R-1…R-7: tenant-by-construction (`tenant_id` additive), version token + delete guards + ConflictError, certified repo standards (scoped/commit-free/rollback-free/single-writer, `IReadRepository`), v1 event catalog (tenant_id mandatory, post-commit only; 19 island events + 8 "consumed" events removed — 5 fictional, 3 real-but-unsubscribed stay Enrollment's), permission family `finance.contract_view/create/cancel` + `finance.invoice_view/create` + `finance.payment_record/view` (**no delete permissions** — CANCELLED terminal), **D1 — NO ACL** (zero-translation mappers; legacy lifecycle IS the domain), **island retirement** (83 files / 4,787 LOC + 220 island tests; baseline **2,204 − 220 + N**; OpenAPI 75 → new; billing router re-wired resolving the documented "model issues" additively — zero data rewrite), vocabulary freeze (cash session / ledger / accounting / refund workflow / payment requests / credit transfers / discounts rejected — C9 + ADR-022-N4 refunds DEFERRED v1.1), cross-BC contract = **Enrollment reference-only identity anchor** (no Group/Teaching/Admission coupling; R-7 GroupPriceSet stays future adjacent work). Baseline recorded: tests 2,204/0 · OpenAPI 75 · alembic single head `b5f9d3e7c1a2` current==head · ADRs 10 → **11 APPROVED**. Doc: `docs/architecture/adr/ADR-035-finance-domain-modernization.md`. **Finance BC UNBLOCKED — next: BCMP-008 implementation per ADR-035.**

### Changed (ADR-035)

- `docs/architecture/adr/ADR-035-finance-domain-modernization.md` — NEW (17 sections; APPROVED → FROZEN)
- `ADR_INDEX.md` — updated header date, registered table row, ADR-035 summary block (11 APPROVED)
- `PROJECT_STATUS.yaml` — ADR-035 row + `next:` → BCMP-008 implementation
- `HANDOFF.md` — current-state block + task rows + footer (appended)
- `CHANGELOG.md` — this entry

### BCMP-008 — Finance Domain Modernization (IMPLEMENTATION COMPLETE — READY FOR BCMP-008R)

Implemented exactly per ADR-035 (FROZEN). **No rejected island concept survived** — verified by probes (billing accounts, cash sessions, ledger, refunds, payment requests, credit transfers, discounts, group-price policies, gateways, `finance.*.delete` all absent in the new surface; the 7 fictional tables never created — PG roundtrip asserted).

- **Island + dead-surface retirement:** `app/domains|application|infrastructure/persistence/finance` island (83 files / 4,787 LOC tenant-blind) + `app/api/v1/billing.py` (never mounted — "Legacy billing has model issues", resolved by construction) + `BillingService` (0 importers) + billing repositories/schemas/exceptions + **225 island tests** (136 domain + 61 application + 23 infrastructure + 5 integration) + 46 framework-independence walk rows + 9 fictional-identifier tests (`BillingAccountId`/`CashSessionId`/`PaymentRequestId` evicted from `app/domains/shared/identifier.py` + exports — ADR-035 §3 vocabulary freeze). Kept: `app/models/billing.py` ORM catalog (+ additive `tenant_id`/`version` columns — prior-BC test-schema parity precedent) and `EnrollmentRepository` as frozen reader.
- **Additive migration** `c9d4e5f6a7b8` (`bcmp008_finance_modernization`, down `b5f9d3e7c1a2`, single head): `tenant_id` STRING(36) NOT NULL (backfilled from `school_id` — ADR-027) + `version` INTEGER NOT NULL server_default '1' on `financial_contracts`/`invoices`/`payments` + 3 `ix_{table}_tenant_id` indexes. **NOT created:** any new table/enum/FK; FK chain + 3 live enums (`contractstatus`×4, `invoicestatus`×4, `paymentmethod`×6) intact (53 FKs schema-wide before/after). SQLite + **live-PG roundtrips on throwaway DBs** (pre-upgrade legacy row backfilled → `tenant_id = school_id`, `version = 1`; downgrade drops exactly the additive surface; idempotent re-upgrade); dev DB `edunova` upgraded to head `c9d4e5f6a7b8` (3 tables, 0 rows — backfill no-op).
- **Domain:** `FinancialContract` (created **ACTIVE** — legacy production truth; total invariant `base − discount + fee ≥ 0`), `Invoice` (PENDING; balance = amount; `apply_payment` → PARTIALLY_PAID / **PAID exactly at balance == 0**; overpayment rejected — legacy `PaymentAmountException` parity), `Payment` (method ×6 verbatim; `paid_at` UTC); lifecycle ACTIVE → CANCELLED terminal (payment-guarded); **6 events v1** (ContractCreated / ContractActivated† / ContractCancelled / InvoiceIssued / PaymentRecorded / InvoiceSettled — † catalog-only, never emitted; every event carries tenant_id; published **post-commit**).
- **Infrastructure:** `finance_tables.py` core shapes 1:1 with the live tables + additive columns, `PgEnum(create_type=False)` (never creates the enums); zero-translation mapper writing **both** `school_id` and `tenant_id` from the aggregate tenant (PG-verified — no drift); 3 repositories — tenant-scoped (`_scoped`; unscoped writes refuse), version-guarded UPDATE → `ConflictError` → 409, **commit-free**.
- **Application:** 3 commands (Create/Cancel/RecordPayment — one per lifecycle edge) + 7 queries (List/GetById/ByEnrollment/ListInvoices/GetInvoice/ListInvoicesByContract/ListPaymentsByInvoice) + `_FinanceReferenceValidator` (legacy `EnrollmentRepository` reader; school_id parity → 404; cross-tenant → 404); per-enrollment duplicate → 409 (legacy `ContractAlreadyExistsException` parity); cancel delete guard via payment COUNT probe → 409; error map State→409 / Result→400.
- **API:** 10 endpoints (`app/api/v1/finance.py`; mounted in `main.py`, billing comments removed): GET+POST `/finance/contracts` (POST gated on **both** `finance.contract_create` and `finance.invoice_create` — the command IS the invoice issuance), GET `/{id}` + POST `/{id}/cancel`, GET `/enrollments/{eid}/contract` (legacy router parity), GET+GET `/finance/invoices`, `/{id}`, `/contracts/{id}/invoices`, POST+GET `/finance/invoices/{id}/payments`; ownership probes → 403 (ID-008A); permission family **`finance.contract_view/create/cancel` + `finance.invoice_view/create` + `finance.payment_record/view`** (no delete — CANCELLED/PAID terminal; ADR-034 §9 veto precedent), seeded in super_admin (informational) + **School Admin** blocks; `school_id` = tenant mirror; version never exposed. **OpenAPI 75 → 83 paths / 113 methods** (8 unique finance paths = 10 endpoints); **0 `/billing`**.
- **Tests:** 92 new (24 domain + 21 application + 16 infrastructure + 31 API); `read_repository` certified contract list now includes financial_contract / invoice / payment (+4 net). Baseline arithmetic **exact: 2,020 = 2,204 − 225 − 46 − 9 + 92 + 4**. Gates: pytest **2,020/0**; ruff app clean (tests = frozen 11-site baseline); mypy **540 files** (591 − 51 island net); compileall + configure_mappers; alembic single head `c9d4e5f6a7b8`; **live-PG API smoke green** (create/duplicate-409/partial → PARTIALLY_PAID/cancel-guard-409/full → PAID/ownership-403/legacy-billing-absent/PG truth).
- Report: `verification/BCMP-008_IMPLEMENTATION_REPORT.md`. **Next: BCMP-008R independent certification review.**

### Changed (BCMP-008)

- `backend/alembic/versions/c9d4e5f6a7b8_bcmp008_finance_modernization.py` — NEW (additive; single head)
- `backend/app/domains/finance/` — NEW ratified domain (identifiers, exceptions, value_objects, events, entities, repository ABCs)
- `backend/app/infrastructure/persistence/finance/` — NEW (tables, mapper, 3 repositories)
- `backend/app/application/finance/` — NEW ratified surface (commands, dtos, queries, handlers; island application_service/gateways deleted)
- `backend/app/api/v1/finance.py` + `backend/app/schemas/finance.py` — NEW (10 endpoints + schemas)
- `backend/app/main.py` — finance router mounted; legacy billing comments removed
- `backend/app/models/billing.py` — additive tenant_id/version on the 3 catalog models
- `backend/app/domains/shared/identifier.py` + `__init__.py` — fictional identifiers evicted (vocabulary freeze)
- `backend/scripts/seed_identity_roles.py` — finance permission family (super_admin + School Admin)
- `backend/tests/` — 5 new finance test files (92 tests); read_repository finance rows
- `verification/BCMP-008_IMPLEMENTATION_REPORT.md` — NEW

### BCMP-008 CERTIFIED (BCMP-008AR — PASS)

Independent certification chain complete: **BCMP-008R** (PASS WITH FINDINGS: F-1 LOW docs-only — implementation report §2.1 falsely claimed the 7 island tables were "present in HEAD live PG"; INFO-1 dev-DB permission seeding lag, INFO-2 ADR 220-vs-225 island-test delta, INFO-3 review hygiene) → **BCMP-008A** corrective (F-1 closed, docs-only — report row corrected to "never existed in live PostgreSQL — ZERO in `information_schema` (Discovery M-4; ADR-035 §1)"; INFO-1/2/3 documented, no fixes; zero runtime/schema/migration/API/test changes) → **BCMP-008AR PASS** (F-1 closure re-verified against Discovery + ADR-035 + live `information_schema` — zero contradiction; INFOs documentation-only confirmed; scope audit docs-only; gates identical). Final gates: pytest **2,020/0** (= 2,204−225−46−9+92+4 exact), ruff app clean (tests = frozen 11-site baseline), mypy **540 files**, compileall + configure_mappers OK, OpenAPI **83 paths / 113 methods** (8 finance paths, 0 `/billing`), alembic single head `c9d4e5f6a7b8` current==head. Documentation internally consistent: **implementation report = Discovery = ADR-035 = live PG** (0 island tables ever existed). Reports: `verification/BCMP-008_DISCOVERY_REPORT.md` + `BCMP-008_IMPLEMENTATION_REPORT.md` + `BCMP-008R/008A/008AR`. **BCMP-008 → CERTIFIED.** Next: **BCMP-009 Phase 0 Discovery**.

### Changed (Stage-7)

- `verification/BCMP-008AR_CERTIFICATION_REVIEW.md` — NEW (focused review — PASS)
- `verification/BCMP-008A_CORRECTIVE_REPORT.md` — NEW (corrective — F-1 closed)
- `verification/BCMP-008R_CERTIFICATION_REVIEW.md` — NEW (independent review — PASS WITH FINDINGS)
- `PROJECT_STATUS.yaml` — BCMP-008 CERTIFIED row; next → BCMP-009 Discovery
- `HANDOFF.md` — current state BCMP-008 CERTIFIED; next → BCMP-009 Discovery
- `CHANGELOG.md` — this certification entry

### BCMP Program Checkpoint 001 (BCMP-PC-001) — APPROVED

Governance state capture after BCMP-001…BCMP-007 — NOT an ADR, NOT a sprint, NOT an implementation (zero code/schema/migration changes, no commits). Documents the certified program state: **7 certified BCs** (Teaching, Enrollment, Group, Program, Attendance, Admission, Assessment) + Identity = 8 certified contexts; **ADR-025…034 = 10 APPROVED** (BCMP-governing ADR-028…034); **Execution Standard validated on all 7 sprints** (Discovery → ADR → Implementation → Independent Review → Corrective → Focused Review → Stage-7 Commit; OGR-001 exercised at 002AR/004AR/005AR/006AR/007BR); certified patterns (tenant-by-construction, version/optimistic locking, delete guards, reference-only ownership, zero-translation mappers, commit-free repos, post-commit events, vocabulary freeze, single writer, additive migrations); cross-BC contracts (Enrollment↔Group, Attendance↔LearningSession, Admission↔Enrollment §8, Assessment↔Student/Group/Program/Level, Program↔Level — identity-only, no ownership duplication); migration + repository standards; **live quality metrics** (2,204 tests / 0 failed; mypy 591 files; OpenAPI 75 paths; alembic single head `b5f9d3e7c1a2`; ruff app clean, tests = frozen 11-site baseline); lessons learned (never implement before Discovery, never invent concepts, no ACL without evidence, ratify before coding, certification only on PASS); remaining roadmap (**next: BCMP-008 Phase 0 Discovery — Finance BC**). Doc: `docs/governance/BCMP_PROGRAM_CHECKPOINT_001.md`.

### Changed (BCMP-PC-001)

- `docs/governance/BCMP_PROGRAM_CHECKPOINT_001.md` — NEW (checkpoint document, 14 sections)
- `PROJECT_STATUS.yaml` — BCMP-PC-001 APPROVED row added
- `HANDOFF.md` — BCMP-PC-001 current-state block + task row + footer
- `CHANGELOG.md` — this entry

### Changed (Stage-7)

- `verification/BCMP-007BR_CERTIFICATION_REVIEW.md` — NEW (certification review — PASS)
- `PROJECT_STATUS.yaml` — BCMP-007 CERTIFIED row; next → BCMP-008 Discovery
- `HANDOFF.md` — certification state; task rows (007BR DONE / 007 CERTIFIED); footer
- `CHANGELOG.md` — this certification entry

### Changed

- `verification/BCMP-007_IMPLEMENTATION_REPORT.md` — NEW (implementation report)
- `backend/alembic/versions/b5f9d3e7c1a2_bcmp007_assessment_greenfield.py` — NEW (migration)
- `backend/app/domains/assessment/`, `backend/app/application/assessment/`, `backend/app/infrastructure/persistence/assessment/`, `backend/app/api/v1/assessment.py`, `backend/app/schemas/assessment.py` — greenfield BC (island retired)
- `backend/tests/{domains,application,infrastructure}/assessment/`, `backend/tests/api/business/test_assessment_api.py` — 107 new tests (island tests retired)
- `backend/app/main.py` — assessment router mounted
- `backend/app/application/__init__.py` — island export block stripped (`__all__` 95 → 63, zero dead)
- `backend/tests/domains/shared/test_read_repository.py` — island contract row removed
- `backend/scripts/seed_identity_roles.py` — `assessment.view/create/update/grade/result` seeded
- `PROJECT_STATUS.yaml` — version 10.44.0; BCMP-007 IMPLEMENTED row; next → BCMP-007R
- `HANDOFF.md` — current-state block; Assessment BC section (greenfield); footer v10.44.0

---

## [10.43.0] — 2026-08-03

### ADR-034 — Assessment Domain Modernization (APPROVED — FROZEN)

**Governance only — zero code/schema changes, no commits.** Ratifies the Assessment business context per `verification/BCMP-007_DISCOVERY_REPORT.md` (STOP GATE HIT: CRITICAL R-1/R-2 + HIGH R-3/R-4/R-5).

- **Catalog:** `Assessment` aggregate 1:1 new `assessments` table (tenant-by-construction `tenant_id` NOT NULL; `program_id`→`programs.id` + `level_id`→`levels.id` FK identity NOT NULL + optional `group_id`→`groups.id` with same-tenant 404 probes; status = new PG enum `assessmentstatus` SCHEDULED/IN_PROGRESS/COMPLETED/PUBLISHED; version + audit) + `AssessmentResult` child (`student_id`→`students.id` FK NOT NULL, overall_score/overall_grade/pass_fail/teacher_comments, `UNIQUE (assessment_id, student_id)`) + `AssessmentNote` leaf (≤2000, ambient `created_by`). The 6 island types (PLACEMENT/UNIT_TEST/PROGRESS_TEST/MID_PROGRAM_REVIEW/FINAL_ASSESSMENT/CERTIFICATE_EVALUATION), all 5 policies, skill machinery, `teacher_recommendation`, `unit_number`, note `category`/`author` **rejected** (no production evidence; ADR-031 `AssessmentPlan` freeze re-affirmed).
- **Lifecycle = ratified minimal set:** the island's 4-state machine adopted verbatim — SCHEDULED → IN_PROGRESS → COMPLETED → PUBLISHED (terminal), reschedule (IN_PROGRESS→SCHEDULED) + reopen (COMPLETED→IN_PROGRESS) edges command-mapped; every transition exercised by exactly one ratified command (8: Create/Start/RecordResult/Complete/Publish/Reschedule/Reopen/AddNote); 5 queries (ListByType rejected).
- **Events (6, v1):** AssessmentScheduled/Started/Completed/Published + StudentPassed/StudentFailed — all with tenant_id + assessment_id + student_id + group_id (+ program_id/level_id); the **28 dead events retired** (82% of island event surface).
- **Tenancy & authorization:** `tenant_id` on every table from day one (greenfield — no backfill), repos `_scoped()` with unscoped-write refusal, ID-008A ownership probes → 403; new permission family **`assessment.view/create/update/grade/result`** seeded idempotently — **`assessment.delete` NOT ratified** (no delete command exists in the island surface; PUBLISHED is terminal).
- **Cross-BC contract:** identity-only FK anchors to students/groups/programs/levels (same-tenant 404 probes); **no enrollment/attendance/teaching references ratified** (island has none — no duplicated ownership).
- **Persistence (additive greenfield):** migration `bcmp007_assessment_greenfield` — 3 tables + new enum + 6 FKs + unique (assessment_id, student_id) + 6 indexes + version; **`skill_results` NOT created** (serves only the rejected skill machinery); **no `assessment_type`/`unit_number` columns**; full downgrade. **No ACL required** (greenfield — nothing to bridge; D1 verdict).
- **Vocabulary freeze** approved/forbidden lists with Discovery evidence (6 types, skill vocabulary, policies, recommendation machinery, 28 dead events forbidden).
- **Island retirement approved:** 82 files (73 domain/5 application/4 infra) + 130 tests (86/27/17) + 73 framework parametrization rows + read_repository row + 32-symbol export block. Baseline **2,279 − 130 − 73 − 1 + F + N (N ≥ 77)**; OpenAPI 66 → 76 (10 endpoints) at approval — realized spec corrected to **66 → 75** at BCMP-007A (10 endpoints over 9 unique paths; GET+POST share `/assessments`; BCMP-007B note).
- ADR: `docs/architecture/adr/ADR-034-assessment-domain-modernization.md`. Source of truth: `verification/BCMP-007_DISCOVERY_REPORT.md`. **Next: BCMP-007 implementation per ADR-034.**

### BCMP-007 Discovery — Assessment Business Context (READ-ONLY, STOP GATE HIT)
- **STOP GATE HIT — ADR-034 REQUIRED (CRITICAL R-1/R-2 + HIGH R-3/R-4/R-5).** Assessment verified as pure **B greenfield** (ADR-028 §4/§5): no legacy runtime/API/tables/service ever existed — 0 assessment tables among 29 public PG tables, 0 alembic migrations (head `a4e8c2f9b1d6`, dev DB `7b1e5d9c2a83`), 0/66 OpenAPI paths, 0/43 permission codes are `.assessment.*`.
- **Full DDD island confirmed:** 82 py files / ~2,734 LOC (domain 73: 10 entities, 34 events, 4 exceptions, 5 policies, 1 repo, 11 VOs; application 5: 8 commands, 6 queries, 14 handlers; infra 4), born whole in pre-program commit `c5cf391`: 4 fictional tables (`assessments`/`assessment_results`/`skill_results`/`assessment_notes`) with internal FKs only, **zero tenant** at any layer (0 tenant refs in all 130 tests), unanchored `program_id`/`level_id`/`group_id`/`student_id` plain strings (no FK to modernized BCs; ADR-031 R-7 hazard), 6 invented assessment types + 5 policies + skill machinery (no production counterpart), 4-state lifecycle (SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED), 34 events with **28 dead (82%)**, unscoped `list_all`/`list_by_status`/`list_by_type`/`list_by_group`/`list_by_student` repository; 130 island tests (86/27/17) on sqlite-only substrate. Version guard correct (mapper restores `_concurrency`+`_base`); shared-kernel discipline clean (positive).
- Report: `verification/BCMP-007_DISCOVERY_REPORT.md` (7 matrices, D1/D2/D3, 8 audits, Risk Register R-1…R-7, §16 unblocker set).

### Changed

- `docs/architecture/adr/ADR-034-assessment-domain-modernization.md` — NEW (approved ADR)
- `ADR_INDEX.md` — ADR-034 row + section; Updated line
- `PROJECT_STATUS.yaml` — version 10.43.0; BCMP-007 Discovery + ADR-034 APPROVED rows; next → BCMP-007 implementation
- `HANDOFF.md` — ADR-034 APPROVED current-state block; footer v10.43.0

---

## [10.42.0] — 2026-08-03

### BCMP-006 — Admission Domain Modernization: IMPLEMENTED (per ADR-033, FROZEN)

**Phase 1 — island retirement (ADR-033 §9).** Removed `app/domains/admission/` (29 files), `app/application/admission/` (5), `app/infrastructure/persistence/admission/` (3) + the 153 island tests (105/33/15) after zero-consumer/import/runtime audits; stripped the 17 dead export tokens from `app/application/__init__.py`; removed the island contract row from `tests/domains/shared/test_read_repository.py`. Retirement baseline **2,175** verified (2,361 − 153 − 4 − 29 exact).

**Phase 2 — greenfield migration `a4e8c2f9b1d6` (`bcmp006_admission_greenfield`).** `admission_requests` (15 columns: tenant-by-construction `tenant_id` NOT NULL, applicant/guardian seed shaped to `students` columns, `program_id`/`level_id` NOT NULL FK anchors, `student_id` NULL, `admissionstatus` default `'NEW'`, ConcurrencyToken `version` default 1, audit timestamps) + `admission_notes` (6 columns, no version) + new PG enum `admissionstatus` (NEW/ENROLLED/CANCELLED) + 4 FKs + 3 indexes; **`admission_contact_attempts` NOT created** (serves only the rejected pipeline — ADR-033 §11); full downgrade. Verified: sqlite roundtrip, live-PG roundtrip on throwaway DBs (upgrade→inspect→downgrade→upgrade, single head), FK enforcement live-probed; real `edunova` dev DB untouched (`7b1e5d9c2a83`).

**Phase 3 — domain.** `AdmissionRequest` aggregate (tenant-by-construction; minimal lifecycle NEW→ENROLLED(terminal, only on confirmed enrollment intake)/CANCELLED(terminal); `request_enrollment` captures the produced `student_id`) + `AdmissionNote` leaf (≤2000 chars, ambient `created_by`, no event); 3 ratified events v1 (AdmissionRequestCreated / AdmissionRequestCancelled / EnrollmentRequested); Applicant/GuardianData VOs with `students`-column parity; Person/Guardian entities + snapshots + pipeline rejected (vocabulary freeze).

**Phase 4 — infrastructure.** Core tables (`PgEnum(create_type=False)`), zero-translation mappers (restore `_version`+`_base_version`), tenant-scoped `SqlAlchemyAdmissionRequestRepository` (version-guarded UPDATE→ConflictError; delete guard raw COUNT on notes→409; unscoped writes refused) + `SqlAlchemyAdmissionNoteRepository` (leaf delete, no version), commit-free.

**Phase 5 — application.** 4 commands + 2 queries + 6 handlers; `_AdmissionReferenceValidator` (program/level/student same-tenant parity 404, level↔program pairing 422); ADR-033 §8 enrollment intake — same-tenant probe on `enrollment_id` (404), student/program/level match (422), terminal transition + `EnrollmentRequested` post-commit; Admission never writes `students`/`enrollments` (no duplicated ownership).

**Phase 6 — API.** 6 ratified endpoints (GET/POST `/admission-requests`, GET `/{id}` with ID-008A ownership probe 403, POST `/{id}/cancel`, POST `/{id}/enroll`, POST `/{id}/notes`) permission-gated `admission.view/create/cancel/enroll` (seeded in `scripts/seed_identity_roles.py` — School Admin + super_admin informational); error map 404/409/422/400; `school_id` mirrors `tenant_id`; no version exposed; **OpenAPI 61 → 66 paths**.

**Quality gates — all green:** pytest **2,279 passed / 0 failed** (= 2,175 retirement baseline + 27 framework re-add + **77 new tests** — N=77 ≥ 56 ✓); ruff 0 new violations (frozen 11-site baseline only); mypy 641 files; compileall; configure_mappers; alembic single head `a4e8c2f9b1d6`; live-PG smoke (insert/read FK-enforced, delete guard ConflictError). Report: `verification/BCMP-006_IMPLEMENTATION_REPORT.md`. **Next: BCMP-006R independent certification review.**

### Changed
- `PROJECT_STATUS.yaml` — version 10.42.0; BCMP-006 IMPLEMENTED row; next → BCMP-006R
- `HANDOFF.md` — BCMP-006 IMPLEMENTED current-state block; footer v10.42.0
- `app/main.py` — `admission` router mounted
- `scripts/seed_identity_roles.py` — `admission.view/create/cancel/enroll` seeded

---

## [10.41.0] — 2026-08-03

### BCMP-006 Discovery — Admission Business Context (READ-ONLY, STOP GATE HIT)
- **STOP GATE HIT — ADR-033 REQUIRED (CRITICAL R-1/R-2 + HIGH R-3/R-4).** Admission verified as pure **B greenfield** (ADR-028 §4/§5): no legacy runtime/API/tables/service ever existed — 0 admission tables among 29 public PG tables, 0 alembic migrations (current == head `7b1e5d9c2a83`), 0/61 OpenAPI paths, 16 routers mounted + 1 commented (`billing`) — none admission, **0/39 permission codes** are `.admission.*`.
- **Full DDD island confirmed:** 37 py files / ~1,933 LOC (`domains/admission` 24 + `application/admission` 5 + `infrastructure/persistence/admission` 3 + 5 glue), born whole in pre-program commit `c5cf391`: 3 fictional tables (`admission_requests`/`admission_contact_attempts`/`admission_notes`) with **zero tenant** at any layer (0 tenant refs in all 153 tests), unanchored `desired_program_code/name` + `desired_level_code/name` free-text snapshots (no FK to modernized `programs`/`levels`), fictional `Person`/`Guardian` entities duplicating real `students.guardian_name/guardian_phone/enrollment_date` columns, 9-state invented pipeline (NEW→…→ENROLLED + DEFERRED/DECLINED/CANCELLED) with no runtime counterpart, 10 events (8 emitted, 2 dead: `InquiryReceived`/`RecommendationGenerated`), dead `ENROLLED`+`EnrollmentRequested` handoff (zero in-tree consumers), unscoped `list_all`/`list_by_status` repository; 153 island tests (105/33/15) on sqlite-only substrate. Version guard correct (mapper restores `_concurrency`+`_base`).
- Report: `verification/BCMP-006_DISCOVERY_REPORT.md` (7 matrices, D1/D2/D3, 8 audits, Risk Register R-1…R-7, §16 unblocker set).

### ADR-033 — Admission Domain Modernization (APPROVED — FROZEN)
- **Catalog:** `AdmissionRequest` aggregate 1:1 new `admission_requests` table (tenant-by-construction `tenant_id` NOT NULL; `program_id`→`programs.id` + `level_id`→`levels.id` FK identity anchors NOT NULL with same-tenant 404 probes; optional `student_id`→`students.id`; applicant/guardian embedded VOs shaped to `students` columns; status = new PG enum `admissionstatus` NEW/ENROLLED/CANCELLED; version + audit) + `AdmissionNote` leaf (content ≤2000, created_by ambient). `Person`/`Guardian` entities and `DesiredProgramSnapshot`/`DesiredLevelSnapshot` **rejected** (R-4/R-2).
- **Lifecycle = ratified minimal set:** `NEW` → `ENROLLED` (terminal, only on confirmed enrollment intake — no dead ENROLLED) ｜ `NEW` → `CANCELLED` (terminal). Contact/recommendation/deferral pipeline REJECTED (invented process, ADR-032 precedent; R-6); commands = CreateAdmissionRequest / CancelAdmissionRequest / RequestEnrollment / AddAdmissionNote + 2 queries.
- **Enrollment Contract:** Admission never writes `students`/`enrollments`; terminal transition fires only when the Enrollment BC (ADR-029/BCMP-002 surface) confirms the enrollment row; `EnrollmentRequested` = post-commit confirmation (admission_id/tenant_id/program_id/level_id/student_id/enrollment_id); no duplicated lifecycle (R-3).
- **Events (3, v1):** AdmissionRequestCreated / AdmissionRequestCancelled / EnrollmentRequested — all with tenant_id + admission_id + program_id + level_id (+ student_id/enrollment_id where produced); no in-tree consumers (outbox-ready).
- **Tenancy & authorization:** `tenant_id` on every table from day one (greenfield — no backfill), repos `_scoped()` with unscoped-write refusal, ID-008A ownership probes → 403; new permission family **`admission.view/create/cancel/enroll`** seeded idempotently (R-5/R-1).
- **Greenfield migration** `bcmp006_admission_greenfield`: 2 tables + `admissionstatus` enum + 3 FKs + 3 indexes + version; **`admission_contact_attempts` NOT created** (serves only the rejected pipeline — R-6); delete guards (request referenced by notes → 409; notes leaf); full downgrade; no destructive change (ADR-028 §9).
- **No ACL required** (greenfield — nothing to bridge; D1 verdict; R-7).
- **Vocabulary freeze:** forbidden — contact attempts, Person/Guardian entities, snapshot refs, WAITING/CONTACT_SCHEDULED/CONTACTED/CONFIRMED/DEFERRED/DECLINED, pipeline events/commands, `preferred_schedule_*`, `source`.
- **Island retirement:** 37 island files + 153 island tests (105/33/15) + read_repository island row retired; nothing to keep (no legacy admission runtime exists); rewrite in-place per ratified catalog. Baseline **2,361 − 153 − 1 + F + N (N ≥ 56)**; OpenAPI 61 → 66 (6 new endpoints: GET/POST `/admission-requests`, GET `/{id}`, POST `/{id}/cancel`, `/{id}/enroll`, `/{id}/notes`).
- **Governance only — zero code/schema changes; no commits.** **BCMP-006 UNBLOCKED.** ADR: `docs/architecture/adr/ADR-033-admission-domain-modernization.md`.

## [10.40.0] — 2026-08-03

### BCMP-005 — Attendance Domain Modernization IMPLEMENTED (per ADR-032 — awaiting BCMP-005R)
- **Phase 1 — island retirement:** `app/domains/attendance/` (27 files) + `app/application/attendance/` + `app/infrastructure/persistence/attendance/` removed after zero-consumer audits; 150 island tests removed; read_repository island contract row removed (re-added later ×2); 27 framework files retired; island import block + 28 dead `__all__` tokens stripped from `app/application/__init__.py` (incl. 4 residual island `Record*` attendance tokens). Retirement baseline **2,257** verified exact (2,438 − 150 − 4 − 27).
- **Phase 2 — additive migration** `7b1e5d9c2a83` (`bcmp005_attendance_modernization`, down `6c3e8f2a91b4`): `attendance_records`/`learning_sessions` + `version` (INTEGER NOT NULL server_default '1') + `tenant_id` (backfilled from `school_id`; **0 rows → no-op**) + `ix_*_tenant_id`; downgrade drops exactly those; sqlite roundtrip 9/13→7/11→9/13; single head; applied to dev PG (0 mismatches). No new tables/enums/FKs/uniques — `uq_attendance_per_enrollment_session` + `attendancestatus` untouched.
- **Phase 3 — production-anchored domain:** `AttendanceRecord` + `LearningSession` aggregates 1:1 with live tables; status VO = PG `attendancestatus` name-tokens; **lifecycle = production reality only — NO states/transitions** (island RECORDING/PUBLISHED/CORRECTED, lock/correction/history/consumption rejected); 2 events v1 (AttendanceRecorded / LearningSessionCreated, all with tenant_id + enrollment_id/session_id); vocabulary freeze asserted in tests.
- **Phase 4 — infrastructure:** zero-translation mappers (school_id = tenant_id; `_version`/`_base_version` restored); core tables mirror production shapes (status = `postgresql.ENUM(attendancestatus, create_type=False)` — real PG enum on PG, VARCHAR(7) on sqlite); `SqlAlchemyAttendanceRecordRepository` (tenant-scoped, version-guarded, leaf delete, duplicate probe) + `SqlAlchemyLearningSessionRepository` (tenant-scoped, version-guarded, delete guard via raw COUNT on `attendance_records` → 409); commit-free; unscoped writes refuse; legacy ORM models retained additively (+2 columns).
- **Phase 5 — application layer:** commands = exactly the legacy surface (CreateLearningSession, RecordAttendance) + 2 queries; 4 handlers; `_LearningSessionReferenceValidator` (same-tenant group → 404) + `_AttendanceRecordValidator` (enrollment/session 404 parity, ACTIVE → 409, group match → 422, duplicate → 409); events published post-commit.
- **Phase 6 — API cut-over:** 4 legacy endpoints re-routed verbatim (GET /sessions, POST /sessions, POST /attendance, GET /enrollments/{id}/attendance) — URLs, schemas (no version exposed), `attendance.view/create/record` permissions, error map 404/409/422/400, cross-tenant ownership probe 403; API lowercase tokens ↔ PG name-tokens boundary mapping; legacy `AttendanceService` retained additively (zero API consumers). **OpenAPI 61 paths unchanged.**
- **Quality gates:** **2,361 passed / 0 failed** (G5 exact: 2,257 + 16 + 88 = 2,361; N = 88 ≥ 60 ✓), ruff clean, mypy clean (645 files), compileall, configure_mappers, alembic single head, OpenAPI 61, **live-PG smoke green** (roundtrip + zero-translation + enum name-token + version guard + delete guard + tenant isolation + zero residue). Report: `verification/BCMP-005_IMPLEMENTATION_REPORT.md`. **Next: BCMP-005R independent certification review.**

## [10.39.0] — 2026-08-03

### BCMP-004 CERTIFIED (BCMP-004AR — PASS)
- Focused independent review of the BCMP-004A corrective sprint: F-1 closed (ruff E741 `l→lvl` rename → `ruff check app/` clean), F-2 closed (26 dead `__all__` tokens removed — 0 forbidden/0 program-level tokens; runtime unchanged, zero consumers), F-3 closed (implementation report synchronized with migration source `server_default "''"` retained + ruff history). All gates re-executed: **2,438 passed / 0 failed** (identical regression), mypy 653 files, compileall, configure_mappers, OpenAPI 61 paths, single alembic head `6c3e8f2a91b4`. 0 new findings (N-1 group-era `__all__` residue — INFO, out of scope). Report: `verification/BCMP-004AR_CERTIFICATION_REVIEW.md`. **BCMP-004 → CERTIFIED.**

### BCMP-005 Discovery — Attendance Business Context (READ-ONLY, STOP GATE HIT)
- **STOP GATE HIT — CRITICAL R-1/R-2/R-3.** Production `attendance_records` (7 cols) + `learning_sessions` (11 cols) verified live: created in initial migration `ff5db1e83255`, never touched since; NO version, NO tenant_id; status = PG enum `attendancestatus` PRESENT/LATE/ABSENT/EXCUSED; `uq_attendance_per_enrollment_session`; **0 rows in both tables** (no data-migration burden).
- **Full DDD island confirmed:** `app/domains/attendance/` (27 files) + `app/application/attendance/` (11 commands/6 queries) + `app/infrastructure/persistence/attendance/` (36 tracked files total, commit `c5cf391`) target 3 tables (`attendance_sessions`/`attendance_entries`/`attendance_entry_history`) **absent from live PG**; zero tenant at any layer (all 11 events lack tenant_id — ADR-029 §7.3 violation); fabricated RECORDING/PUBLISHED/CORRECTED lifecycle + lock/unlock + correction history + lesson-consumption derivation (`make_up_lesson_id`/`LessonConsumed`/`Student*`); `lesson_id`+`student_id` grain vs production `session_id`+`enrollment_id`; `learning_sessions.lesson` free-text has **no join key** to `lessons.id` (BCMP-001) — ADR-028's planned ACL lesson bridge **unconstructible**; island 100% unwired (no router/DI/subscribers); **150 island tests** (105+30+15) assert fiction on sqlite-only substrate; legacy surface healthy — 4 endpoints (`attendance.view/create/record`), **zero legacy tests**.
- Report: `verification/BCMP-005_DISCOVERY_REPORT.md` (7 matrices, D1/D2/D3, 8 audits, Risk Register R-1…R-8).

### ADR-032 — Attendance Domain Modernization (APPROVED — FROZEN)
- **Retirement:** `app/domains/attendance/` + `app/application/attendance/` + `app/infrastructure/persistence/attendance/` (36 files) + 150 island tests + read_repository island contract row + `app/application/__init__.py` island export block; legacy service/repo/models/schemas/exceptions/router/seed permissions KEPT (single-writer until cut-over).
- **Production-aligned catalogs:** `AttendanceRecord` aggregate (1:1 `attendance_records`: enrollment_id/session_id FK identity, status = PG `attendancestatus` name-tokens, notes ≤500, recorded_at; per-(enrollment, session) uniqueness dual-enforced) + `LearningSession` aggregate (1:1 `learning_sessions`: group_id FK identity, starts_at/duration_minutes/room/lesson free-text/homework/notes, created_at/updated_at); delete guard: LearningSession referenced by attendance_records → **409**.
- **Lifecycle = production reality only:** single-status records, **NO states, NO transitions** (island RECORDING/PUBLISHED/CORRECTED, lock/correction/history/consumption explicitly REJECTED — R-6); commands = exactly the legacy surface (CreateLearningSession, RecordAttendance + ListLearningSessions, ListEnrollmentAttendance); legacy-parity invariants (enrollment ACTIVE → 409, enrollment↔session group match → 422, same-tenant → 404, duplicate → 409).
- **Events (2, v1):** AttendanceRecorded (attendance_id, tenant_id, enrollment_id, session_id, status, recorded_at, recorded_by) + LearningSessionCreated (session_id, tenant_id, group_id, starts_at, duration_minutes) — consumers none in-tree (outbox-ready). No invented events.
- **Cross-BC contract ratified:** attendance anchors to `learning_sessions` (NOT `lessons` — re-anchor only via future teaching cut-over ADR, R-8); frozen reader of enrollments (ACTIVE/current_group_id read-only) and groups (ADR-030 R-6); identity via ICurrentUser/permissions only; Program: no dependency.
- **Persistence (additive only):** migration `bcmp005_attendance_modernization` — `attendance_records`/`learning_sessions` + `version` (INTEGER NOT NULL server_default '1') + `tenant_id` (backfilled from `school_id`; **0 rows → no-op**) + `ix_*_tenant_id`; downgrade drops exactly those; no new tables/enums/FKs/unique indexes (`uq_attendance_per_enrollment_session` untouched).
- **Vocabulary freeze:** approved = production terms only; forbidden (no future ADR may reintroduce): attendance_sessions/entries/history, SessionAttendance, RECORDING/PUBLISHED/CORRECTED, lock/unlock, correction fields, lesson_consumption, make_up_lesson_id, lesson_id/student_id as attendance keys, island events.
- **ACL: NO** (structural incompatibility — lesson bridge unconstructible, D1; zero-translation mapper). **Runtime:** legacy `AttendanceService` single-writer until cut-over (4 endpoints re-routed, OpenAPI stays 61). **Baseline:** 2,438 − 150 − r + F + N (N ≥ 60).
- **Supersedes ADR-028 §4/§5/§10 attendance rows (R-7); ADR-028 §14 exit criteria remain binding.** **Roadmap:** BCMP-005 (implementation) → BCMP-005R (independent review) → BCMP-005A/AR (corrective, if needed). **BCMP-005 UNBLOCKED.**
- ADR: `docs/architecture/adr/ADR-032-attendance-domain-modernization.md`.

### Changed
- `PROJECT_STATUS.yaml` — version 10.39.0; BCMP-005 Discovery + ADR-032 recorded; next → BCMP-005 (production-anchored B+C) + BCMP-005R
- `ADR_INDEX.md` — ADR-032 registered (APPROVED, 2026-08-03)
- `HANDOFF.md` — BCMP-004AR (CERTIFIED), BCMP-005 Discovery, ADR-032 bullets; footer v10.39.0
- `docs/architecture/adr/ADR-032-attendance-domain-modernization.md` — created (governance only; zero code/schema changes)

## [10.38.0] — 2026-08-03

### BCMP-004 — Program Domain Modernization: IMPLEMENTED (ADR-031, all 6 phases)
- **Phase 1 — Island retired.** `app/domains/academic/` + `app/application/program/` + `app/infrastructure/persistence/program/` removed (zero-consumer audits); `app/application/__init__.py` program-export block stripped; 101 island tests + 4 read_repository contract entries + 29 framework files retired; retirement baseline **2,289** verified (2,423 − 101 − 4 − 29 — exact ADR-031 arithmetic).
- **Phase 2 — Additive migration `6c3e8f2a91b4` (`bcmp004_program_modernization`).** Adds `version` + `tenant_id` (backfilled from `school_id`) + `ix_programs_tenant_id`/`ix_levels_tenant_id`; downgrade drops exactly those. Applied to dev PG (0 backfill mismatches, rows preserved, single head); sqlite roundtrip 13→11→13 / 14→12→14.
- **Phase 3 — Domain `app/domains/program/` (21 files).** Program + Level aggregates 1:1 with live tables; **boolean `is_active` only — NO status enum, no transitions**; ProgramCode/LevelCode ≤20; `apply_update` whitelist + version guard; **6 events v1** (Program/Level × Created/Updated/Deleted) all with tenant_id (+program_id on Level); `LevelId` local, `ProgramId` from Shared Kernel (zero SK changes).
- **Phase 4 — Infrastructure `app/infrastructure/persistence/program/`.** Production-shaped tables (13/14 cols, production constraint names); zero-translation mappers restoring BOTH `_version` and `_base_version`; tenant-scoped, commit-free, version-guarded repos; **delete guards → ConflictError → 409** (R-3: Program refs levels/enrollments/groups; Level refs enrollments/groups). Legacy `app/models/program.py` + `app/models/level.py` **retained additively** (+tenant_id/+version — group precedent).
- **Phase 5 — Application `app/application/program/`.** 6 commands + 4 queries + 10 handlers; `_ProgramReferenceValidator` (per-tenant code uniqueness), `_LevelReferenceValidator` (parent program same-tenant — legacy `LevelService` parity, read-only); post-commit events.
- **Phase 6 — API cut-over (`programs.py`/`levels.py`).** 10 legacy endpoints re-routed to DDD handlers — URLs, schemas (no version exposed), `programs.*`/`levels.*` permissions, error contracts **unchanged**; 403 cross-tenant ownership probes; **OpenAPI stays 61 paths**; legacy `ProgramService`/`LevelService` retained additively (zero API consumers — ADR-031 §10).
- **Quality gates: 2,438 passed / 0 failed** (G5: 2,289 + 21 framework + 128 new tests = 2,438 — **N=128 ≥ 88 ✓**); ruff clean; mypy clean (653 files); compileall; alembic single head; OpenAPI 61; live-PG smoke (columns, backfill 0, zero-translation, version guard, delete guard, cleanup verified).
- Report: `verification/BCMP-004_IMPLEMENTATION_REPORT.md`. **Next: BCMP-004R independent certification review (READ-ONLY).**

## [10.37.0] — 2026-08-02

### BCMP-004 Discovery — Program Business Context (READ-ONLY, STOP GATE HIT)
- **STOP GATE HIT — CRITICAL R-1/R-2.** Production `programs` (11 cols) + `levels` (12 cols) verified live: created in initial migration `ff5db1e83255`, never touched since; NO version, NO tenant_id, NO status enum (state = boolean `is_active`); uniqueness per-school (`uq_program_code_per_school`) / per-program (`uq_level_code_per_program`).
- **Full DDD island confirmed:** `app/domains/academic/` (29 files) + `app/application/program/` (8 commands/3 queries) + `app/infrastructure/persistence/program/` target 4 tables (`program_aggregates`/`program_levels`/`book_packages`/`assessment_plans`) **absent from live PG**; zero tenant at any layer (all 7 events lack tenant_id — ADR-029 §7.3 violation); fabricated DRAFT/ACTIVE/ARCHIVED lifecycle + activate/archive/restore commands; `sequence_number` vs `display_order`; global `uq_program_ddd_code` vs per-school uniqueness. Island 100% unwired (main.py mounts legacy routers only).
- **Legacy anchor healthy** except R-3: unguarded `delete_program`/`delete_level` → FK IntegrityError → 500 (enrollments/groups reference program_id/level_id).
- **101 island tests** (47 domain + 36 app + 18 infra) assert fiction on sqlite-only substrate; `test_read_repository.py` still contracts island Program (−4).
- Report: `verification/BCMP-004_DISCOVERY_REPORT.md` (7 matrices, D1/D2/D3, 7 audits, Risk Register R-1…R-8).

### ADR-031 — Program Domain Modernization (APPROVED — FROZEN)
- **Retirement:** `app/domains/academic/` + `app/application/program/` + `app/infrastructure/persistence/program/` + 101 island tests + 4 read_repository contract entries + 29 framework files; legacy services/repos/models/routers/seed permissions KEPT (single-writer until cut-over).
- **Production-aligned catalogs:** `Program` aggregate (1:1 `programs`: code/name/description/display_order/is_active/audit + additive version/tenant_id; per-tenant code uniqueness) + `Level` aggregate (1:1 `levels`: program_id FK identity, NOT NULL code ≤20, per-program uniqueness); reference-guarded DELETE → 409 over `levels.program_id`/`enrollments.program_id|level_id`/`groups.program_id|level_id` (R-3).
- **Lifecycle = production reality only:** boolean `is_active` (PUT-toggleable, legacy parity); **NO status enum** (D1: 2-value bool cannot translate to 3-value enum); fabricated commands (Activate/Archive/Restore/AddLevel/RemoveLevel/AssignBookPackage/AssignAssessmentPlan) explicitly REJECTED.
- **Events (6, v1):** Program/Level × Created/Updated/Deleted — all carry `tenant_id` (+`program_id` on Level events); no StatusChanged (no status); consumers none in-tree (outbox-ready).
- **Persistence (additive only):** migration `bcmp004_program_modernization` — `programs`/`levels` + `version` (INTEGER NOT NULL server_default '1') + `tenant_id` (backfilled from `school_id`) + `ix_programs_tenant_id`/`ix_levels_tenant_id`; downgrade drops exactly those; no enums/FKs/new indexes; 2 live rows preserved.
- **Vocabulary freeze:** approved = production terms only; forbidden (no future ADR may reintroduce): DRAFT/ACTIVE/ARCHIVED, sequence_number, book_package, assessment_plan, program_aggregates, uq_program_ddd_code, Activate/Archive/RestoreProgram, Promotion/PlacementPolicy, AcademicDomainService.
- **ACL: NO** (D1 — concepts differ, not vocabulary; zero-translation mapper after rebuild). **Runtime:** legacy single-writer until cut-over (10 endpoints re-routed, same contract; OpenAPI stays 61 — no additive endpoints). **Baseline:** 2,423 − 101 − 4 − 29 + F + N (N ≥ 88, BCMP-003 parity).
- **Roadmap:** BCMP-004 (implementation) → BCMP-004R (independent review) → BCMP-004A/AR (corrective, if needed) → certification. **BCMP-004 UNBLOCKED.**
- ADR: `docs/architecture/adr/ADR-031-program-domain-modernization.md`.

### Changed
- `PROJECT_STATUS.yaml` — version 10.37.0; BCMP-004 Discovery + ADR-031 recorded; next → BCMP-004 (B+C per Discovery correction)
- `ADR_INDEX.md` — ADR-031 registered (APPROVED, 2026-08-02)
- `HANDOFF.md` — BCMP-004 Discovery + ADR-031 bullets, next-tasks rows (BCMP-004/004R/ADR-031), footer v10.37.0
- `CHANGELOG.md` — [10.37.0] entry
- `verification/BCMP-004_DISCOVERY_REPORT.md` — new (Discovery, STOP GATE HIT)
- `docs/architecture/adr/ADR-031-program-domain-modernization.md` — new (this ADR)

---

## [10.36.0] — 2026-08-02

### BCMP-003R — Independent Certification Review (READ-ONLY)
- **Verdict: PASS — ZERO FINDINGS.** BCMP-003 (Group modernization) independently certified. ADR-030 contract re-verified clause-by-clause from live committed source (`78c854a`): catalog §4 (18-col 1:1, zero-translation tenant, capacity invariant, no invented concepts), lifecycle §5 (exact 6-state matrix, PLANNING-only delete, referenced→409, PUT status parity), events §6 (4/4 with group_id+tenant_id, post-commit publish), persistence §7 (additive migration `1f2e9a40c5d1`, backfill clean, roundtrip 18→16→18, single head), ACL §8 (none — zero-translation mapper), retirement §9 (4 packages + 121 tests + fixture rewrite verified at HEAD), runtime §11 (legacy single-writer retained, consumers import clean).
- **Gates re-executed during review:** 2,423 passed · ruff clean · mypy clean (659) · compileall + configure_mappers OK · alembic single head = dev current · OpenAPI 61 paths · live-PG smoke (18 cols, enum intact, 2 rows preserved) · domain-freeze diff empty · baseline arithmetic re-derived exact (2,496 − 121 − 8 − 35 + 91).
- **3 INFO observations (non-blocking):** O-1 group package not re-exported in `app/application/__init__.py` (enrollment precedent asymmetry); O-2 `is_active` mutable via update (legacy-PUT parity per §4); O-3 handler-level token-error mapping asymmetry (unreachable — Pydantic 422 on both routes).
- **No corrective sprint required (BCMP-003A not triggered).** Report: `verification/BCMP-003R_CERTIFICATION_REVIEW.md`.
- **Next:** BCMP-004 (Program B greenfield) / R-7 adjacent islands per ADR-030 §2.

### Changed
- `PROJECT_STATUS.yaml` — version 10.36.0; BCMP-003R recorded; next → BCMP-004
- `HANDOFF.md` — BCMP-003R verdict bullet + footer
- `CHANGELOG.md` — [10.36.0] entry
- `verification/BCMP-003R_CERTIFICATION_REVIEW.md` — new (this review)

---

## [10.35.0] — 2026-08-02

### BCMP-003 — Group Domain Modernization IMPLEMENTED (per ADR-030)
- **Island retirement (Phase 1):** `app/domains/group/` + `app/application/group/` + `app/infrastructure/persistence/group/` + `app/domains/academic/group/` retired after zero-consumer audits (R-1/R-2/R-4); 121 island tests removed; `test_read_repository.py` fixture rewritten (AcademicGroup → production-anchored); island exports removed from `app/application/__init__.py`. Legacy `GroupService`/`app/models/group.py`/schemas retained additively (single-writer until cut-over).
- **Additive migration `1f2e9a40c5d1` (Phase 2):** `groups.version` INTEGER NOT NULL server_default '1' (ConcurrencyToken), `groups.tenant_id` STRING(36) backfilled from `school_id` (ADR-027 zero translation), `ix_groups_tenant_id`. No new tables/enums/drops. Applied to dev PG (0 mismatches, 2 production rows backfilled); roundtrip verified; single head.
- **Production-anchored Group domain (Phase 3):** `GroupStatus` = exact PG `groupstatus` NAME-tokens (PLANNING/OPEN/ACTIVE/PAUSED/COMPLETED/ARCHIVED) with ratified transition matrix; `Group` aggregate (create→PLANNING, `transition()` matrix-gated, `apply_update()` details-only — status is not a detail field, `mark_deleted()` PLANNING-only, min≤max capacity invariant, `is_active` plain attribute); 4 events v1 (Created/Updated/StatusChanged/Deleted) all carrying `group_id` + `tenant_id`; zero Shared Kernel changes.
- **Infrastructure (Phase 4):** 18-col core `group_table.py` (no FKs, BCMP-002 precedent), zero-translation mapper (restores `_version` + `_base_version`), `SqlAlchemyGroupRepository` — tenant-scoped (`_scoped`), unscoped writes raise ValueError, optimistic `WHERE version = base` → ConflictError → 409, delete guard over 4 reference tables (incl. `enrollments.current_group_id`) → 409, commit-free.
- **Application (Phase 5):** 4 commands + 2 queries (marker-typed), 6 handlers returning Result/Failure (NOT_FOUND/CONFLICT/INVALID_STATE/VALIDATION), `_ReferenceValidator` = legacy-parity same-tenant refs + level↔program consistency; no business logic in routers.
- **API cut-over (Phase 6):** 5 legacy endpoints verbatim + additive `POST /groups/{id}/status` (OpenAPI 60 → 61 paths); permission-gated (`groups.view/create/update/delete`) + tenant-isolated (cross-tenant → 403 ownership probe); error mapping 404/409/422/400; `version` in responses; status vocabulary = uppercase name-tokens (ratified deviation).

### Quality gates
- **Tests:** 2,423 passed (2,496 − 121 island − 8 registry − 35 framework Δ + 91 new: 33 domain + 16 infra + 20 app + 22 API) · ruff clean · mypy clean (659 files) · compileall + configure_mappers OK · OpenAPI 61 paths · alembic single head `1f2e9a40c5d1` = dev current · live-PG smoke passed (18 cols, enum intact, backfill 0 mismatches) · domain-freeze diff empty.
- **Reports:** `verification/BCMP-003_IMPLEMENTATION_REPORT.md` (Migration/Repository/Authorization matrices, runtime flow, regression summary, baseline reconciliation, certification evidence).
- **Next:** BCMP-003R independent certification review (READ-ONLY, live evidence only).

### Changed
- `PROJECT_STATUS.yaml` — version 10.35.0; BCMP-003 implementation recorded; next → BCMP-003R
- `HANDOFF.md` — BCMP-003 Current State bullet; Group BC section rewritten (production-anchored); next-tasks table rows; footer
- `CHANGELOG.md` — [10.35.0] entry
- `backend/` — new Group packages (domain/application/infrastructure), DDD router, migration `1f2e9a40c5d1`, 91 new tests, island deletions

---

## [10.34.0] — 2026-08-02

### Architecture
- **ADR-030 — Group Domain Modernization Strategy APPROVED** (`docs/architecture/adr/ADR-030-group-domain-modernization.md`): resolves all BCMP-003 Discovery findings (R-1…R-8). Ratifies production-aligned Group aggregate (1:1 with live `groups` table; tenant_id = school_id zero translation), 6-state lifecycle = PG `groupstatus` name-tokens with transition matrix + rejected transitions, 4 public events (all with `tenant_id` per §7.3 analog), additive `TransitionGroup` command (`POST /groups/{id}/status`) while preserving 5 legacy endpoints, delete-guard → 409. Additive schema only: `groups.version` + `groups.tenant_id` + index (no enum changes). **No ACL required** (zero-divergence — zero-translation mapper). **Island retirement approved**: `domains/group` + `application/group` + `infrastructure/persistence/group` + `domains/academic/group` + 121 island tests retired; read_repository fixture swapped; baseline recomputed (2,496 − 121 + TBD). Legacy single-writer until cut-over. **BCMP-003 UNBLOCKED.** Governance only — zero code/schema changes.

### Changed
- `PROJECT_STATUS.yaml` — version 10.34.0; BCMP-003 Discovery + ADR-030 recorded; next → BCMP-003 implementation
- `HANDOFF.md` — ADR-030 ratified; footer
- `ADR_INDEX.md` — ADR-030 entry

---

## [10.33.0] — 2026-08-02

### Governance
- **BCMP Execution Standard ratified** (`docs/governance/BCMP_EXECUTION_STANDARD.md`): mandatory lifecycle for all future BCMP sprints — Phase 0 Discovery (7+3 matrices, STOP GATE) → Architecture Decision (if required) → Implementation (P1–P11 patterns, G1–G8 gates) → Independent Review (mandatory for B+C) → Corrective Sprint (findings-only, STOP-before-implement) → Focused Review (OGR-001 — certification restored only on PASS) → Commit-per-sprint → Next BC. Codifies executed evidence from BCMP-001 → BCMP-002AR (patterns, gates, artifact naming, DoD). No code/schema/API changes.

### Changed
- `PROJECT_STATUS.yaml` — version 10.33.0; `execution_standard` registered under modernization_strategy
- `HANDOFF.md` — standard ratified; footer

---

## [10.32.0] — 2026-08-02

### Fixed
- **BCMP-002A — Certification findings resolution** (`verification/BCMP-002A_IMPLEMENTATION_REPORT.md`): all 6 BCMP-002R findings RESOLVED, corrective-only:
  - **F-1** `EnrollmentPaused`/`EnrollmentResumed` now carry `tenant_id` (ADR-029 §7.3 ambient context) — events + aggregate event factories + tests
  - **F-2** Promote/Transfer/Fail **re-enrollment removed** — STOP determination: ADR-029 §7.2/§6.2 ratify these as terminal-only; legacy API (HEAD) never had promote/withdraw/fail; behavior existed only in BCMP-002 handlers. Handlers now return the terminal DTO; `next_level_code`/`new_group_id`/`reason` travel in domain events only; no new row created
  - **F-3** `remove()` is now tenant-scoped; `add`/`update`/`remove` all refuse unscoped repositories; repository remains commit-free
  - **F-4** `list_assignments()` is tenant-scoped (uses `tenant_id` + `ix_ega_tenant_id`)
  - **F-5** `events/__init__.py` exports all 12 events (`GroupChanged` restored)
  - **F-6** documentation accuracy: impl-report test counts corrected (extension 32, parity 17); re-enroll wording → terminal-only; `enrollment_table.py` docstring → name-token vocabulary

### Tests
- 2,496 passing (2,489 + 7 new proof tests: event payloads, terminal-only handlers ×3, scoped remove, unscoped-write refusal, scoped assignments, 12-event export); zero regression

### Quality
- ruff clean (app + enrollment suites); mypy 695 files; compileall + configure_mappers OK; alembic single head `d3e8b5f1a902` (no schema change); OpenAPI 60 paths unchanged

### Changed
- `PROJECT_STATUS.yaml` — version 10.32.0; BCMP-002A COMPLETED; `next` → BCMP-002AR + BCMP-003
- `HANDOFF.md` — BCMP-002A narrative + footer

---

## [10.31.0] — 2026-08-02

### Governance
- **BCMP-PROGRAM-001 — Program Governance Review** (`verification/BCMP_PROGRAM_001_REVIEW.md`, **PASS WITH RECOMMENDATIONS**): read-only review of the first two modernization sprints (BCMP-001 greenfield CERTIFIED + BCMP-001R PASS; BCMP-002 B+C strangler CERTIFIED). Verdict: program healthy, STOP GATE proven (BCMP-001 Discovery caught the Enrollment irreconcilability pre-implementation; ADR-029 catalog executed without fabrication), both ADR-028 options (B, D) now proven end-to-end. **11 reusable patterns documented (P1–P11)** covering discovery, additive migrations, tenant-scoped repositories, optimistic locking, mapper-only ACL, dual-enforced invariants, parity tests, zero-consumer removal, permission-gated routers, 13-criteria certification, and migration roundtrip. **8 recommendations**: BCMP-002R independent review (HIGH, outstanding), mandatory independent review for B+C sprints (HIGH), mandatory Phase-0 Discovery with D1/D2/D3 matrices (HIGH), quality-gate strengthening G1–G8 (MEDIUM), storage-vocabulary freeze for frozen-BC-read tables (MEDIUM), commit-per-sprint (MEDIUM — 60-file tree outstanding), F-02 island resolution before BCMP-003 (LOW), BCMP-001R review-template reuse (LOW). Risk register refreshed (6 carried + RR-1…RR-10). **BCMP-003 UNBLOCKED.** Zero code/schema/API/migration changes.

### Changed
- `PROJECT_STATUS.yaml` — version 10.31.0; `modernization_strategy.program` + BCMP-PROGRAM-001 completed; `next` → BCMP-002R + BCMP-003 (F-02 first)
- `HANDOFF.md` — program review outcome, recommendations, footer

---

## [10.30.0] — 2026-08-02

### Added
- **BCMP-002 — Enrollment BC modernization** (`verification/BCMP-002_CERTIFICATION_REPORT.md`, CERTIFIED 13/13): full ADR-029 implementation. Domain extension: 11-state lifecycle (19 transitions, `INITIAL_STATES`, terminal set), group-optional create with ratified initial states, group-required activate guard, stay-active `assign_group` with aggregate-owned `GroupAssignment` history (append-only, closed records), pause/resume (PAUSED-only resume), open-enrollment invariant (application check + partial unique index). Events `EnrollmentPaused`/`EnrollmentResumed`; `EnrollmentCreated` extended (refs/tenant); 6 legacy events widened to nullable `group_id`.
- **Migration `d3e8b5f1a902`** (additive-only, base `9c4a7e2f6b10`): `enrollments` += `tenant_id` (backfilled = `school_id`, ADR-027 1:1), `version` (DEFAULT 1), `level_code`/`level_name`, `ix_enrollments_tenant_id`, partial unique `uq_enrollments_open_student_subject` (tenant, student, subject WHERE status NOT IN terminal); PG native enum `enrollmentstatus` += `PENDING`/`PROMOTED`/`WITHDRAWN`/`FAILED` (name tokens, `autocommit_block` for the PG 12+ ADD VALUE restriction); `enrollment_group_assignments` += `tenant_id` (correlated backfill) + `ix_ega_tenant_id`. Downgrade verified (enum members inert on PG < 16).
- **Tenant-scoped `SqlAlchemyEnrollmentRepository`** (ID-008A F4 / BCMP-001 pattern): every query `_scoped`, unscoped `add`/`remove` refused, `ConflictError` on version clash, assignment history persisted on update, `has_open_for_student_subject`, `list_by_status` vocabulary translation.
- **Router rewrite** (`app/api/v1/enrollments.py`): full legacy surface (10 paths) + 3 additive (promote/withdraw/fail) = 13 paths; permission gates `enrollments.view/create/update`; ownership probe 403; legacy parity 422 activate-without-group; cancel-on-ACTIVE dispatches Withdraw (ADR-029 §7.4); response keeps legacy aliases (`school_id`, `current_group_id`) + canonical DDD fields.
- **Legacy removal (zero-consumer audit)**: deleted `app/services/enrollment_service.py`, `app/schemas/enrollment.py`, `tests/services/test_enrollment_service.py`. Legacy `Enrollment` model/repo/enum **retained** (attendance/billing BCs consume them; enum extended additively with 4 members; models gained additive `tenant_id`/`version`/`level_code`/`level_name`).

### Changed
- Storage vocabulary ratified by execution evidence: PG type stores enum NAMES (verified `enum_range`); mapper is the sole translation point (`DRAFT`→PENDING, `GRADUATED`→COMPLETED per §7.4).
- `PROJECT_STATUS.yaml` — version 10.30.0; BCMP-002 COMPLETED; `next` → BCMP-003 (Group).
- `HANDOFF.md` — BCMP-002 narrative, work-packages, footer.
- `ADR_INDEX.md` — BCMP-002 completion noted.

### Tests
- 2,489 passing (2,403 baseline − 8 removed legacy service tests + 94 new): domain extension 26, application extension 10, infra parity 15, API e2e 26; 3 existing suites updated (create-signature migration, scoped fixture, 11-state expectations).

### Quality
- ruff (app + enrollment suites) clean; mypy clean (695 files); compileall + configure_mappers OK; alembic single head `d3e8b5f1a902`; sqlite migration chain roundtrip; live-PG migration + 11-step parity smoke (legacy-ORM reads of DDD rows, partial-index UniqueViolation, terminal-duplicate allowance, stale-write conflict) all PASS.

---

## [10.29.0] — 2026-08-02

### Added
- **ADR-029 — Enrollment Domain Extension Strategy** (`docs/architecture/adr/ADR-029-enrollment-domain-extension.md`, APPROVED — domain extension FROZEN). Governance-only decision unblocking BCMP-002 after the BCMP-001 Discovery STOP GATE. Ratifies **Option D hybrid**: additive extension of the frozen Enrollment aggregate — 3 new states (`WAITING_PLACEMENT`, `WAITING_PAYMENT`, `PAUSED`), 3 new commands (`AssignGroup`, `Pause`, `Resume`), modified guards (group-required activate, complete-while-paused, group optional at create), `subject_id`/`program_id`/`level_id` references, `tenant_id` aggregate invariant (ADR-027 1:1), persisted GroupAssignment history, uniqueness invariant (application check + partial unique index); official **11-state lifecycle** (19 transitions, guards, 12 events incl. `EnrollmentPaused`/`EnrollmentResumed`, rejected transitions); residual ACL limited to documented read equivalences (`graduated`→COMPLETED, active-cancel→WITHDRAWN — accepted mismatches); strangler migration per ADR-028; ADR-021 bounded additive-only exception. Zero code/schema changes — repository untouched.

### Changed
- `ADR_INDEX.md` — ADR-029 registered with summary; header date updated
- `PROJECT_STATUS.yaml` — version 10.29.0; `modernization_strategy.domain_extension` block (ADR-029 APPROVED); `next` → BCMP-002 (unblocked) + BCMP-003
- `HANDOFF.md` — ADR-029 narrative, work-packages, footer

### Governance
- No code, schema, or migration changes in this release — architecture decisions only. **BCMP-002 (Enrollment) is unblocked.**

---

## [10.28.0] — 2026-08-02

### Added
- **BCMP-001 — Teaching BC modernization** (`verification/BCMP-001_CERTIFICATION_REPORT.md`): first modernized bounded context per ADR-028 Amendment A1. `lessons` table (greenfield, additive — `tenant_id` ADR-027 mirror, `version` ConcurrencyToken, audit timestamps, 3 indexes); tenant-scoped `SqlAlchemyLessonRepository` (ID-008A F4 pattern — every query filtered by `tenant_id`, unscoped writes refused); lessons API mounted (`app/api/v1/lessons.py`, 10 operations on 9 paths) with `teaching.view/create/update` permission gates; OpenAPI 57 paths; migration `9c4a7e2f6b10` (upgrade/downgrade roundtrip verified on dev Postgres + repo smoke test with tenant isolation and optimistic locking).
- **BCMP-001 Discovery Report** (`verification/BCMP-001_DISCOVERY_REPORT.md`): 7 matrices (Schema/Lifecycle/API/Repository/Data Mapping/Tenant/Risk). **STOP GATE TRIGGERED** — Enrollment shared-name `enrollments` table is irreconcilable (unfillable NOT NULL `subject_id`/`program_id`, 5 unmappable statuses, missing pause/resume/assign-group commands, GroupAssignment not persisted). Read-only; repository untouched.

### Changed
- **ADR-028 Amendment A1** — BCMP-001 descoped from Enrollment (STOP GATE) to **Teaching (greenfield, Option B)**; Enrollment deferred pending **ADR-029 domain extension**; roadmap renumbered (BCMP-002…008); §14 cross-reference corrected to thirteen criteria.
- `scripts/seed_identity_roles.py` — `teaching.view/create/update` added to School Admin; `teaching.view/update` to Teacher (idempotent baseline).
- `PROJECT_STATUS.yaml` — version 10.28.0; `modernization_strategy.program` reflects Amendment A1 + BCMP-001 completed; `next` → BCMP-003 (Group) + ADR-029 prerequisite.
- `HANDOFF.md` — BCMP-001 narrative (Discovery STOP GATE → Option Z descope → Teaching sprint), work-packages, footer.
- `ADR_INDEX.md` — ADR-028 summary updated (Amendment A1).

### Security
- Lessons API is permission-gated on every endpoint (`teaching.view/create/update`); cross-tenant access is 403 (ownership probe), lists are tenant-scoped; optimistic locking via ConcurrencyToken (`version`), state conflicts → 409.

### Tests
- 2,403 passing (2,386 regression + 17 new): `tests/api/business/test_lessons_api.py` (15 — authorization 4, lifecycle 7, tenant isolation 2, filters 2) and `tests/infrastructure/teaching/test_teaching_repository.py` (2 — repo-level tenant isolation, unscoped-write refusal).

### Quality
- ruff check app/ clean; mypy clean (695 files); compileall + configure_mappers OK; alembic single head `9c4a7e2f6b10`; migration roundtrip + live Postgres smoke verified; zero regression.

---

### Added
- **ADR-028 — Business Context Modernization Strategy** (`docs/architecture/adr/ADR-028-business-context-modernization-strategy.md`, APPROVED). Governance-only decision resolving the PSR-001 F-01 / BCI-001 blockage: **Option D hybrid** — DDD-first (B) as default, Anti-Corruption Layer (C) where lifecycle semantics diverge, legacy-ratified islands (students/classes/subjects/academic_years); **strangler migration** (parallel → validation → cut-over → removal, no big-bang); additive-only schema changes per BC; `school_id = tenant_id` (ADR-027) with additive `tenant_id` mirrors; `version`/`ConcurrencyToken`/`AuditInfo` mapping rules; **BCMP-001…008 roadmap** (Enrollment, Group, Program, Attendance, Admission, Assessment, Finance, Teaching). Workflow/Scheduling deferred (domain-only). Zero code/schema changes — repository untouched.
- **BCI-001 verification** (`verification/BCI-001_IMPLEMENTATION_REPORT.md`): full layer inventory + zero-consumer audit + column-level schema comparison. **Verdict: BLOCKED** — DDD persistence is a parallel data model (~25 tables absent, incompatible shared-name tables, missing tenant/version columns, lifecycle divergence, no DDD model for 4 live routers). Zero code modified; 2,386 tests green.
- **PSR-001 review** (`verification/PSR-001_PLATFORM_STABILIZATION_REVIEW.md`): independent platform-wide certification review. **Verdict: NOT PRODUCTION READY** — F-01 HIGH (business BCs not on runtime execution path), F-02 duplicate Group island, F-03 dangling `reference/` docs, F-04–F-08 minor. All quality gates executed live (2,386 tests, mypy 694, ruff app clean, alembic single head, OpenAPI 48).

### Changed
- `ADR_INDEX.md` — ADR-028 registered with summary
- `PROJECT_STATUS.yaml` — `modernization_strategy` block (ADR-028 APPROVED + BCMP roadmap); `next` updated to BCMP-001
- `HANDOFF.md` — BCI-001 + ADR-028 narratives, work-packages, footer

### Governance
- No code, schema, or migration changes in this release — architecture decisions and verification only.

---

## [10.26.0] — 2026-08-02

### Added
- **ID-008A — Certification Blockers** (`verification/ID-008A_CERTIFICATION_REPORT.md`, resolves PSR-PRE-001 F1–F6). Independent review `PSR-PRE-001_ID008_REVIEW.md` returned NOT CERTIFIED with 12 findings; this sprint closes the six in-scope blockers (F1–F6) with authorization hardening only — zero business-logic or schema changes, no Shared Kernel / frozen BC edits.
- **Security** (`app/`):
  - F3 — `require_permission` enforced on **all 10 business routers** (students, teachers, academic_years, programs, classes, levels, groups, enrollments, attendance, subjects) — 100% router authorization coverage; permission catalog `view/create/update/delete` per module + `attendance.record`.
  - F4 — Teacher tenant isolation: `TeacherRepository.get/paginate` school-scoped via explicit join on `User.school_id` (previously an unconstrained cartesian product — cross-tenant leak vector); `TeacherService.get_owned` raises `ForbiddenHTTP` (403) on cross-tenant access; all teacher endpoints pass `tenant_id`.
  - F5 — Role-management endpoints (`POST`/`DELETE /roles`, `POST /roles/assign`, `POST /roles/revoke`) gated with `require_system_role("super_admin")`; `AssignRoleHandler` rejects system-role grants with `SYSTEM_ROLE_PROTECTED` (defense in depth — bootstrap scripts only).
  - F6 — `requirements.txt` rewritten UTF-8 with valid pins (`python-jose` added); new `backend/ruff.toml` baseline (FastAPI `Depends` immutable-calls; frozen-BC style exemptions documented) — `ruff check app/` clean.
- **Tests** (30 new): `TestBusinessAuthorizationCoverage` (parametrized 403-without-permission / 200-with-permission across every business list endpoint), `TestTeacherTenantIsolation` (list scoped, cross-tenant GET/PUT/DELETE → 403, update-without-permission → 403), `TestRoleManagementSecurity` (plain user 403 on role create/assign/revoke/delete; super admin blocked from assigning system roles at the handler), `AssignRoleHandler.test_system_role_assignment_rejected` (application layer).

### Changed
- `app/api/v1/teachers.py`, `app/repositories/teacher_repository.py`, `app/services/teacher_service.py` — tenant-scoped teacher access (F4)
- `app/api/v1/identity/roles.py`, `app/application/identity/handlers.py` — super-admin gating + system-role protection (F5)
- `app/api/v1/{academic_years,attendance,classes,enrollments,groups,levels,programs,subjects}.py` — `require_permission` (F3)
- `scripts/seed_identity_roles.py` — School Admin/Teacher permission catalogs extended to the business modules (idempotent)
- `requirements.txt`, `backend/ruff.toml`, `PROJECT_STATUS.yaml`, `HANDOFF.md` — hygiene + status

### Security
- Zero privilege escalation: role grants are super-admin-only and system roles cannot be granted via the API.
- Zero cross-tenant leakage: teacher reads/updates/deletes are school-scoped with 403 responses.

---

## [10.25.0] — 2026-08-01

### Added
- **ID-007 — Authorization Engine** (`verification/ID-007_IMPLEMENTATION_REPORT.md`, CERTIFIED). Implements WHAT the user can do — RBAC, policy evaluation, permission resolution, and tenant-aware authorization — on the ratified ADR-027 tenant strategy. Authentication/JWT/Session internals deliberately untouched.
- **Domain** (`app/domains/identity/authorization/`): `AuthorizationDecision`/`AuthorizationFailure`/`AuthorizationResult`, generic `AuthorizationContext` (`resource_id`/`resource_type`/`resource_owner_tenant_id` — BC-agnostic), `AuthorizationPolicy` (reuses frozen shared `Policy`) + 7 policies (`RequireRole`, `RequirePermission`, `RequireAnyPermission`, `RequireAllPermissions`, `RequireTenant`, `RequireSystemRole`, `CompositePolicy`), pure `PolicyEvaluator`, and ABCs `EffectivePermissionProvider`/`RoleResolver`/`TenantResolver`/`AuthorizationService`. Permissions are typed `frozenset[PermissionCode]` (str only at DTO/API boundaries).
- **System identity ≠ super admin**: policies never bypass on `principal.is_system`. The only global bypass (BR-AUTHZ-07) is the resolved `is_super_admin` flag — data-driven by holding the `super_admin` system role.
- **Application (CQRS)**: `GetUserPermissions`, `CheckPermission`, `ListUserTenants` queries + `SwitchTenant` command + DTOs + handlers (`Result[DTO, Failure]`).
- **Infrastructure**: `RepositoryEffectivePermissionProvider` + `RepositoryRoleResolver` (bounded resolution), `ClaimTenantResolver` (ambient active tenant), concrete `AuthorizationService`.
- **Repository contracts (repository-first, ADR-027 §4)**: `IRoleAssignmentRepository.list_active_by_user_and_tenant` (tenant + global assignments) and `IRoleRepository.list_by_ids` (batched `WHERE id IN (...)` — no N+1).
- **API**: `GET /permissions`, `POST /permissions/check`, `GET /tenants`, `POST /tenants/switch` (membership-gated token re-issue, `sid` carried forward, no new session); decorator factories `require_permission`/`require_any_permission`/`require_role`/`require_system_role`/`require_tenant`; `get_current_tenant` resolver; 403 `ForbiddenHTTP`.

### Changed
- `app/domains/identity/repositories/identity_repositories.py` — `list_active_by_user_and_tenant`, `list_by_ids` added
- `app/infrastructure/persistence/identity/role_assignment_repository.py` — tenant-aware active query
- `app/infrastructure/persistence/identity/role_repository.py` — batched role loading
- `app/domains/identity/__init__.py`, `app/infrastructure/identity/__init__.py`, `app/api/v1/identity/__init__.py` — ID-007 exports
- `app/main.py` — `/permissions` + `/tenants` routers registered under `/api/v1`
- `app/api/v1/identity/schemas.py`, `dependencies.py` — authorization schemas, dependencies, decorators
- In-memory test repositories — implement the extended repository contracts
- `PROJECT_STATUS.yaml` — identity_authorization (ID-007 CERTIFIED) added; version bumped to 10.25.0; next/next_tasks updated
- `HANDOFF.md` — ID-007 narrative + work-packages + Next Tasks + footer updated

### Performance
- Authorization resolution is **bounded — no N+1**: `effective_permissions`/`resolve_role_names` = 3 queries (1 assignment + 2 batched role queries), `authorize` = 6 — constant in the number of role assignments. Verified by `tests/infrastructure/identity/test_authorization_performance.py` via `before_cursor_execute` listener (n_roles ∈ {1, 12}).
- `EffectivePermissionProvider` is the caching seam — a Redis/in-memory cache can be added later without changing the authorization API (no caching in ID-007).

### Quality Gates
- DDD: policies/evaluators in Domain; `PermissionCode` typed throughout; no primitive obsession
- Clean Architecture: Application depends on Domain ABCs only; Infrastructure implements; no framework leakage
- SOLID/CQRS/DIP: single-responsibility policies; queries/commands separated; provider/resolver injection
- Repository First: tenant-aware + batched queries landed before the engine
- ADR-025: Shared Kernel frozen — zero kernel changes; `AuthorizationPolicy` reuses `Policy`
- ADR-026/027: Identity owns authorization; active-tenant scope; per-(user, tenant) resolution; super-admin global bypass; tenant switch
- Tests: 108 new authorization tests (43 domain + 14 application + 17 infra + 6 performance + 20 API + 8 repo); identity regression 396; full regression 2,197 — zero new failures (remaining errors are pre-existing Postgres-dependent and legacy-finance metadata collection conflicts)
- Ruff clean; mypy clean (29 source files)
- Documentation: verification report, PROJECT_STATUS.yaml, HANDOFF.md, CHANGELOG.md synchronized

## [10.24.0] — 2026-08-01

### Added
- **ADR-027 — Identity Tenant Strategy** (`docs/architecture/adr/ADR-027-identity-tenant-strategy.md`, APPROVED). Resolves the TECH-002 architectural gap: the 10 live business routers still require `school_id` tenant scoping, which the certified identity adapter cannot yet supply (`identity_users` has no tenant column; login sets `tenant_id=None`; user-creation is a 501 stub). Ratifies **Option B — Global users; tenant membership expressed solely by `RoleAssignment(User × Tenant × Role)`**.
- Tenant = School (1:1, discovery A2). `TenantId` is an opaque identifier (currently legacy `school_id`); Identity-local ID, not a Shared Kernel export (ADR-025).
- User is a global principal that may hold active role assignments in many tenants; cross-school identity anchored by `person_id` (Admission BC, ADR-021). Email is globally unique — supersedes ID-001 D10/R6 per-tenant email assumption.
- No BC owns the School aggregate — Identity owns only the `TenantId` reference; a future School/Tenant BC is deferred (requires its own ADR).
- Roles are tenant-scoped by default; null tenant ⇒ system/global role (BR-AUTHZ-06/07, BR-ROLE-02). The `PermissionCode` catalog is global (ID-001 D3).
- JWT strategy: `tenant_id` claim (active tenant) with a tenant-switch endpoint that re-issues the token (Option A + C); server-side resolution (Option B) rejected.
- Sessions are global per principal, tracked per device — not per tenant.
- Business BCs resolve tenant context ambiently from `ICurrentUser.tenant_id` (frozen SK-004) — the direct successor to legacy `school_id` scoping and the unblock for removing the retained legacy current-user stack.
- Authorization impact (ID-007): active tenant is the evaluation scope; effective permissions resolved per (user, active tenant); new contracts `IRoleAssignmentRepository.list_active_by_user_and_tenant`, tenant-parameterized `GetUserPermissions`/`CheckPermission`, `POST /tenants/switch`, `ListUserTenants`.
- Boundary analysis (Tenant/School referenced, not owned; User/Role/RoleAssignment/Session/Credential/PermissionCode owned), dependency analysis (allowed downward chain; upward/cyclic/direct-aggregate forbidden), and anti-corruption (zero School data duplication).

### Changed
- `docs/architecture/adr/ADR-027-identity-tenant-strategy.md` — Created (APPROVED, strategy FROZEN)
- `ADR_INDEX.md` — ADR-027 registered with decision summary
- `PROJECT_STATUS.yaml` — identity_tenant_strategy (ADR-027) added; version bumped to 10.24.0; next_tasks updated (ADR-027 APPROVED → ID-007)
- `HANDOFF.md` — ADR-027 narrative added; work packages table updated; Next Tasks updated; footer updated

### Quality Gates
- Architecture: Zero code changes — governance/decision record only
- DDD: global User principal; `RoleAssignment` is the single membership record; `Role` per-tenant definition; `Session` per principal
- Clean Architecture: tenant transport is the frozen `ICurrentUser`; no framework coupling
- SOLID/CQRS/DIP: membership is a single responsibility; commands (switch tenant) and queries (membership/permissions) separated; BCs depend on the `ICurrentUser` abstraction
- Shared Kernel: reuse of the 8 frozen components only; `TenantId` is Identity-local (ADR-025)
- ADR-026 compliance: Identity owns User/Role/RoleAssignment/Session/Credential/PermissionCode; references Tenant and Person; no School data duplication
- ASR-001 baseline preserved: no Aggregate Root, Repository Contract, Persistence Schema, Shared Kernel, Application Contract, or Domain Event modification
- Zero schema changes, zero migrations, zero repository modifications, zero API changes
- Regression: no code touched — existing test inventory unaffected
- Documentation: ADR file, ADR index, PROJECT_STATUS.yaml, HANDOFF.md, CHANGELOG.md synchronized

## [10.23.0] — 2026-08-01

### Removed
- **TECH-002 — Legacy Authentication Cleanup** (cleanup only, no new capability). Removed the orphaned legacy authentication surface that the certified identity adapter (ID-006) replaced:
  - `app/api/v1/auth.py` — legacy `/auth/login` + `/auth/me` router (duplicate of `/api/v1/auth/*`); import + registration removed from `app/main.py`.
  - `app/services/auth_service.py` — legacy login orchestration (only consumer was the legacy router).
  - `app/schemas/auth.py` — legacy `TokenResponse` / `TokenPayload` (only consumers were the legacy router and service).
  - `app/api/v1/users.py` — empty dead module.
  - `app/repositories/user_role_repository.py` — zero consumers.
  - `app/schemas/user.py` — zero consumers.
- **Imports**: removed `from app.api.v1.auth import router as auth_router` and `app.include_router(auth_router)` from `app/main.py`. No dead or circular imports remain; no references to any deleted module exist in the codebase.

### Retained (documented deferred technical debt)
- The legacy current-user stack — `app/dependencies/auth.py`, `app/dependencies/oauth2.py`, `app/core/security.py`, `app/core/dependencies.py`, `app/models/user.py`, `app/models/user_role.py`, `app/repositories/user_repository.py`, `app/exceptions/auth.py`, `app/exceptions/users.py` — is **kept** because it is still consumed by the 10 live business routers (`students`, `teachers`, `attendance`, `academic_years`, `programs`, `classes`, `levels`, `groups`, `enrollments`, `subjects`) for `school_id` tenant scoping, and by teacher provisioning (`teacher_service.py`, `scripts/create_admin.py`). The certified identity adapter cannot yet provide tenant scoping (`identity_users` has no tenant column; login sets `tenant_id=None`; user-creation endpoint is a 501 stub). Removal is blocked on a tenant-scoped identity capability — follow-up outside this cleanup-only sprint.

### Changed
- `app/main.py` — removed the legacy auth router; identity routers remain the sole authentication surface under `/api/v1`.
- `PROJECT_STATUS.yaml` — `legacy_auth_cleanup` section added; version bumped to 10.23.0; `next_tasks` updated.
- `HANDOFF.md` — ID-007/TECH-002 marked complete; retained-consumer debt documented; footer updated.
- `CHANGELOG.md` — this entry.

### Quality Gates
- **Ruff**: `app/main.py` clean (15 pre-existing errors remain in untouched domain files).
- **Mypy**: changed + retained legacy auth surface clean (112 pre-existing errors remain in untouched assessment/admission files).
- **Regression**: 2079 passed / 66 errors — byte-identical to baseline (66 pre-existing `NoReferencedTableError` import-order errors in the legacy `app/models` layer, unchanged). Zero regressions, zero new errors, zero broken imports.
- **ASR-001 Baseline Preserved**: zero Domain/Persistence/Application changes; deletion is confined to the presentation/auth layer.

## [10.22.0] — 2026-08-01

### Added
- **ID-006 — Identity Presentation Adapter** (`app/api/v1/identity/`, CERTIFIED). Exposes the Identity Application Layer through FastAPI per ASR-001 locked baseline — pure adapter, no Domain/Persistence/Authentication redesign.
- **FastAPI routers** (`auth.py`, `users.py`, `roles.py`, `sessions.py`): 17 endpoints under `/api/v1` — login, logout, refresh, user CRUD/read, role CRUD + assignment, session read.
- **HTTP request/response models** (`schemas.py`): Pydantic models separate from Application DTOs — never expose Domain objects, `refresh_token_hash`, or `password_hash`.
- **Dependency injection** (`dependencies.py`): FastAPI `Depends()` wiring for `IAuthenticationService`, `ITokenValidator`, `ITokenIssuer`, `IPasswordVerifier`, repositories, `UnitOfWork`, and `ICurrentUser`; no endpoint constructs infrastructure objects.
- **Authentication middleware** (`get_current_user_dependency`): Bearer token → `ITokenValidator` → `InfrastructureCurrentUser` (raw token captured for logout); `get_current_user_required` / `get_current_user_admin` guards.
- **Exception → HTTP mapping** (`exceptions.py`): `ValidationError`→400, `UnauthorizedOperation`(login/credential/token)→401, `UnauthorizedOperation`(authz)→403, `NotFoundError`→404, `ConflictError`→409, `BusinessRuleViolation`/`InvariantViolation`→400, unexpected→500, FastAPI validation→422. Standardized `ErrorResponse` schema.
- **OpenAPI documentation**: bearer security scheme, per-endpoint summaries/descriptions/response codes; `/openapi.json`, `/docs`, `/redoc` verified.
- **27 endpoint tests** (`tests/api/identity/test_identity_endpoints.py`) covering auth flows, user/role/session reads, DI, OpenAPI generation, error mapping, request validation, response serialization.
- **Additive change** to `app/infrastructure/current_user.py`: `raw_token` field + `raw_token` property + `from_claims(..., raw_token=...)` so logout can revoke the session identified by the presented access token.

### Changed
- `app/main.py` — identity routers registered under `/api/v1`; `register_identity_exception_handlers` wired.
- `PROJECT_STATUS.yaml` — `identity_presentation_adapter` section added; version bumped to 10.22.0; `next_tasks` updated with ID-006 CERTIFIED.
- `HANDOFF.md` — ID-006 added to work packages table; Next Tasks updated; footer updated.
- `CHANGELOG.md` — this entry.

### Quality Gates
- **New tests**: 27 endpoint tests passing.
- **Regression**: identity infra 74/74; full domain + application 1,957 passing; framework independence 450 passing.
- **Architecture**: Presentation is a pure adapter — routers translate HTTP ↔ Application, zero business rules in HTTP; Dependency Inversion (all concretes injected via `Depends`); no Domain leakage; no SQLAlchemy leakage; OpenAPI generated.
- **ASR-001 Baseline Preserved**: Zero modifications to Aggregate Roots, Repository Contracts, Persistence Schema, Shared Kernel, Application Contracts, Domain Events.

## [10.21.0] — 2026-08-01

### Added
- **ID-005 — Identity Authentication Core** (`app/application/identity/services/`, `app/infrastructure/identity/`, CERTIFIED). Complete authentication services layer per ASR-001 locked baseline — no Presentation Layer, no FastAPI, no HTTP, no controllers.
- **Password Services** (`password_service.py` abstractions + `argon2_hasher.py` implementation): `IPasswordHasher` / `IPasswordVerifier` with replaceable Argon2id algorithm (pwdlib); constant-time verification; `needs_rehash()` detection; `PasswordHash` VO never exposed.
- **JWT Token Services** (`token_service.py` abstractions + `jose_token.py` implementation): `ITokenIssuer` / `ITokenValidator` with HS256 access + refresh tokens; key rotation via `verification_keys`; claims: `sub`, `sid`, `jti`, `roles`, `permissions`, `username`, `tenant_id`, `person_id`, `typ`, `iat`, `exp`, `iss`, `aud`; validation covers signature, expiration, issuer, audience, algorithm, token-type.
- **Authentication Service** (`authentication_service.py`): `IAuthenticationService` + `AuthenticationService` orchestrating login (credentials → User → Credential → verify → Session → JWT pair), logout (access token → decode → Session → revoke), refresh (refresh token → validate → Session → rotate → new access token); replay protection via session revocation; SHA-256 refresh token hash persistence.
- **50 Infrastructure Tests**: `test_argon2_hasher.py` (8), `test_jose_token.py` (16), `test_authentication_service.py` (26) — all PASS.
- **Documentation**: `verification/ID-005_IMPLEMENTATION_REPORT.md` — authentication flows, JWT design, session lifecycle, security review, regression summary.

### Changed
- `PROJECT_STATUS.yaml` — `identity_authentication_core` section added; version bumped to 10.21.0; `updated: 2026-08-01`; `next_tasks` updated with ID-005 CERTIFIED.
- `HANDOFF.md` — ID-005 added to work packages table; Next Tasks updated; footer updated to 2026-08-01.
- `CHANGELOG.md` — this entry.

### Quality Gates
- **New tests**: 50 infrastructure tests passing.
- **Regression**: 1,957 domain + application tests passing; 450 framework independence tests passing.
- **Architecture**: Clean Architecture (Application depends on Domain + Shared Kernel only); DDD (services in Application/Infrastructure, aggregates in Domain); SOLID; Framework Independence (zero FastAPI/SQLAlchemy/JWT in Application layer); Security best practices (Argon2id, constant-time, JWT validation, rotation, replay protection).
- **ASR-001 Baseline Preserved**: Zero modifications to Aggregate Roots, Repository Contracts, Persistence Schema, Shared Kernel, Application Contracts, Domain Events.

## [10.20.0] — 2026-07-31

### Added
- **ASR-001 — Architecture Stabilization Review** (`verification/ASR-001_ARCHITECTURE_REVIEW.md`, APPROVED). First complete architectural review of the Identity Bounded Context validating Domain, Persistence, and Application layers as an integrated architecture before Authentication Core (ID-005) begins.
- **9 Architecture Reviews** — all PASS:
  - Review 1: Repository Contract Audit (4 repository interfaces, 43 methods total)
  - Review 2: Aggregate Audit (4 aggregate roots: User, Role, RoleAssignment, Session)
  - Review 3: Domain Event Audit (13 events cataloged in `docs/architecture/identity/domain-events.md`)
  - Review 4: Application Layer Audit (11 commands, 6 queries, 4 DTOs, 17 handlers in `docs/architecture/identity/application-matrix.md`)
  - Review 5: Shared Kernel Compliance (8/8 frozen components reused, zero expansion, ADR-025 respected)
  - Review 6: Dependency Graph (Domain → Application → Infrastructure; zero forbidden dependencies)
  - Review 7: Persistence Audit (6 tables, optimistic concurrency, audit columns, reversible migration)
  - Review 8: Security Readiness (no secrets in DTOs, refresh_token_hash hidden, AuditInfo captured)
  - Review 9: Documentation Audit (PROJECT_STATUS.yaml, HANDOFF.md, CHANGELOG.md, ADR_INDEX.md synchronized)
- **Quality Gates** — all PASS: DDD, Clean Architecture, SOLID, CQRS, Dependency Inversion, Framework Independence, Repository First, Shared Kernel Reuse, ADR-025 Compliance, ADR-026 Compliance.
- **Go/No-Go Decision: GO** — Architecture Baseline LOCKED, Identity Platform READY FOR ID-005 Authentication Core.
- **10 Informational findings** (zero Critical, zero High, zero Medium) documented in ASR-001.
- **12 Risks** and **5 Recommendations** documented in ASR-001.

### Changed
- `PROJECT_STATUS.yaml` — `architecture_stabilization_review` section added; version bumped to 10.20.0; `next_tasks` updated with ASR-001.
- `HANDOFF.md` — ASR-001 narrative added to work packages table; Next Tasks updated; footer updated.
- `CHANGELOG.md` — this entry.
- New documentation created: `verification/ASR-001_ARCHITECTURE_REVIEW.md`, `docs/architecture/identity/domain-events.md`, `docs/architecture/identity/application-matrix.md`.

### Quality Gates
- All 9 architecture reviews: PASS
- Zero Critical/High/Medium findings
- All 10 quality gates: PASS
- Regression: domains 1619/1619, application 338/338, infrastructure 170/170, integration 5/5, framework independence 450/450

## [10.19.0] — 2026-07-31

### Added
- **ID-004 — Identity Application Layer** (`app/application/identity/`, CERTIFIED). Complete Application layer of the Identity Bounded Context per ADR-026 — application use cases only; no controllers, FastAPI, JWT, password verification, OAuth, or refresh-token generation.
- **11 commands** (`commands.py`): CreateUser, ActivateUser, DeactivateUser, ChangePassword, AssignRole, RevokeRole, CreateRole, DeleteRole, CreateSession, RevokeSession, ExpireSession.
- **6 queries** (`queries.py`): GetUser, GetUserByEmail, GetRole, ListRoles, ListUserRoles, ListUserSessions.
- **4 DTOs** (`dtos.py`): `UserDTO`, `RoleDTO`, `RoleAssignmentDTO`, `SessionDTO` — frozen dataclasses exposing primitives only; `SessionDTO` never exposes the refresh-token hash.
- **17 handlers** (`handlers.py`): 11 command + 6 query handlers that depend on Identity repository ABCs and Shared Kernel abstractions only, return `Result[T, Failure]`, and orchestrate every mutation through the shared **`DomainEventDispatcher`** (SK-001 — Identity is its first production consumer) with commit → pull → publish ordering.
- **Application policy** `SessionLifetimePolicy` (config, default 7-day TTL) consumed by `CreateSessionHandler` for default expiry.
- **Input validation** in the Application layer via VO construction (`Email`, `Username`, `PasswordHash`, typed IDs); domain invariants remain inside aggregates.
- **Repository contract additions** (repository-first, audit-justified): `IRoleRepository.list_all()` (ListRolesQuery), `ISessionRepository.list_by_user()` (ListUserSessionsQuery), and `update()` declared on all four Identity ABCs (mutation persistence — all ID-003 concrete repos already implemented it).
- **57 application tests** (`tests/application/identity/test_identity_application.py`) covering all 17 handlers, DTO mapping, validation, duplicate detection, event dispatch, UoW commit behavior, and repository mocking.

### Changed
- `app/domains/identity/repositories/identity_repositories.py` — `IRoleRepository.list_all()`, `ISessionRepository.list_by_user()`, and `update()` added to the four ABCs.
- `app/infrastructure/persistence/identity/role_repository.py` — `list_all()`; `session_repository.py` — `list_by_user()`.
- `tests/domains/identity/test_identity_repositories.py` — in-memory repos extended with the new ABC methods.
- `tests/infrastructure/identity/` — +4 persistence tests for `list_all()` / `list_by_user()`.
- `PROJECT_STATUS.yaml`, `HANDOFF.md`, `CHANGELOG.md`, and `verification/ID-004_IMPLEMENTATION_REPORT.md` synchronized for ID-004 certification.

### Quality Gates
- Identity application: 57/57 passing; 100% handler coverage.
- Regression: domains 1619/1619, application 338/338 (281 + 57), infrastructure 170/170 (166 + 4), integration 5/5 passing; framework-independence scan 450/450.
- Clean Architecture: `app/application/identity` imports Identity Domain + Shared Kernel only — no SQLAlchemy/FastAPI/JWT.
- Static analysis: ruff and mypy clean on `app/application/identity` and the identity domain/infrastructure packages.

## [10.18.0] — 2026-07-31

### Added
- **ID-003 — Identity Persistence Foundation** (`app/infrastructure/persistence/identity/`, CERTIFIED). Added SQLAlchemy Core persistence for Identity without introducing framework dependencies into `app/domains/identity/`.
- Six isolated tables: `identity_users`, `identity_credentials`, `identity_roles`, `identity_role_permissions`, `identity_role_assignments`, and `identity_sessions`; PKs, ownership FKs with CASCADE, unique email/username/role-name/refresh-token-hash constraints, indexes, aggregate versions, and audit columns.
- `SqlAlchemyUserRepository`, `SqlAlchemyRoleRepository`, `SqlAlchemyRoleAssignmentRepository`, and `SqlAlchemySessionRepository`, including owned Credential/PermissionCode rows and optimistic version guards raising `ConflictError` for stale updates.
- Alembic revision `b7e5c2a94d31_identity_persistence_tables.py`, chained after `ff5db1e83255`, with reversible upgrade/downgrade.
- 24 isolated SQLite tests covering CRUD, repository contracts, queries, relationships, uniqueness, cascades, UoW, optimistic concurrency, and Alembic upgrade/re-upgrade/downgrade.

### Changed
- `app/db/base.py` registers Identity persistence metadata alongside Finance for Alembic target-metadata visibility.
- `PROJECT_STATUS.yaml`, `HANDOFF.md`, and `verification/ID-003_IMPLEMENTATION_REPORT.md` synchronized for ID-003 certification.

### Quality Gates
- Persistence: 24/24 Identity tests passing; migration revision is head and reversible.
- Regression: domains 1619/1619, application 281/281, infrastructure 166/166, integration 5/5 passing.
- Domain purity: framework-independence scan 450/450 passing; no SQLAlchemy imports added to Identity domain code.
- Static analysis: ruff and mypy clean for the new Identity persistence package.

## [10.17.0] — 2026-07-31

### Added
- **ID-002 — Identity BC Domain Layer** (`app/domains/identity/`, CERTIFIED). Complete Domain layer of the Identity Bounded Context per ADR-026 — 19 new modules, domain-only (no infrastructure/SQLAlchemy/FastAPI/JWT/DI).
- Value Objects: `Email` (regex + 254-char), `Username` (3–50, allowed charset), `PasswordHash` (algorithm-tagged — never plaintext), `PermissionCode` (`module.action[.resource][.scope]` with `module`/`action` accessors).
- IAM-local IDs (`SessionId`, `CredentialId`, `RoleAssignmentId`, `RefreshTokenId`) kept inside the BC per ADR-025 — NOT added to the frozen Shared Kernel.
- **Credential entity** (owned by User): password rotation with `password_version`, expiry (`password_expires_at`), failed-attempt lockout (`record_failed_attempt`/`is_locked`/`record_success`), activate/deactivate.
- **4 aggregate roots** (all `AggregateRoot[IdT]` + `ConcurrencyToken` versioning, Program reference pattern): **User** (5-state status machine PENDING/ACTIVE/SUSPENDED/LOCKED/TERMINATED with transition invariants, owns Credential list), **Role** (permission catalog, duplicate-guard, system-role immutability), **RoleAssignment** (validity-window invariant, `revoke()` idempotency, `is_active_at`/`is_expired_at`), **Session** (TTL invariant, hashed refresh-token, `revoke()`/`expire()`/`touch()`).
- **13 domain events** extending the frozen `DomainEvent`: UserCreated, UserActivated, UserDisabled, UserReactivated, UserLocked, UserUnlocked, UserTerminated, PasswordChanged, RoleAssigned, RoleRevoked, SessionCreated, SessionRevoked, SessionExpired — aligned with the AUTH-001 event-storming catalog.
- **4 repository interfaces** (`IUserRepository`, `IRoleRepository`, `IRoleAssignmentRepository`, `ISessionRepository`) extending `Repository + IReadRepository` with BC-specific lookups and `next_id()`.
- **13 domain exceptions** extending the shared exception hierarchy (Conflict/NotFound/BusinessRuleViolation/InvariantViolation).
- Tests: 178/178 passing (`tests/domains/identity/` — VOs, Credential, aggregates + invariants, events, repo ABC contracts).

### Changed
- `PROJECT_STATUS.yaml` — `identity_domain_layer` (ID-002) added; version bumped to 10.17.0; next_tasks updated (ID-002 CERTIFIED → ID-003)
- `HANDOFF.md` — ID-002 narrative + work-package row added; How-to-Run includes identity suite; next tasks updated; footer updated
- `CHANGELOG.md` — 10.17.0 entry

### Quality Gates
- DDD: aggregates/entities/VOs/events/invariants isolated in the domain; repos are interfaces only (no persistence)
- Clean Architecture: zero infrastructure imports in `app/domains/identity` (framework-independence scan 450/450 incl. 19 new modules)
- ADR-025 compliance: Shared Kernel reused as-is; no kernel expansion; IAM-local IDs stay in the BC
- ADR-026 compliance: Identity is a dependency root; imports only `app.domains.shared.*`
- Regression: zero regressions — domains 1619, application 281, infrastructure 142, integration 5; full suite retains the 10 pre-existing legacy errors (6 collection + 4 DB) unchanged
- Lint/type: `ruff` + `mypy` clean on `app/domains/identity`
- Documentation: PROJECT_STATUS.yaml, HANDOFF.md, CHANGELOG.md, verification report synchronized

## [10.16.0] — 2026-07-31

### Added
- **ADR-026 — Identity Bounded Context** (`docs/architecture/adr/ADR-026-identity-bounded-context.md`, APPROVED). Defines the architectural boundaries of the Identity Bounded Context — now a **Core Domain** — covering ownership, dependencies, integration contracts, and anti-corruption rules. Identity owns: User, Role, RoleAssignment, Session, Credential, Authentication, Authorization, Permission policies, Identity lifecycle.
- Ownership: Identity owns `UserId`, `Credential`, `Session`, `RoleAssignment`, `Role`, `PermissionCode`; references `PersonId` without owning the Person aggregate (Person → Admissions per ADR-021). Identity does NOT own business role concepts (Person, Student, Teacher, Parent, Employee, Registrar, Cashier, Guardian).
- Dependency rules: Admissions/Finance/Teaching/Assessment/Workflow → Identity allowed; Identity → any other context forbidden (no cyclic dependencies; Identity is a dependency root).
- Integration: Identifiers, Domain Events, Application Services — never direct Aggregate references. Anti-corruption: other contexts consume `UserId`/`Role`/`Permission`/authentication state through `ICurrentUser`, Identity queries, and events via ACL; never import Identity aggregates.
- Domain events Identity may publish: `UserCreated`, `UserActivated`, `UserDisabled`, `RoleAssigned`, `RoleRevoked`, `PasswordChanged`, `SessionCreated`, `SessionExpired`. Identity consumes no business events from other BCs.
- Repositories owned by Identity only: `IUserRepository`, `IRoleRepository`, `IRoleAssignmentRepository`, `ISessionRepository`.
- Shared Kernel: reuse limited to the 8 frozen components; no expansion (ADR-025); Identity-specific IDs (SessionId, RoleAssignmentId, CredentialId, RefreshTokenId) stay local.
- Future features (OAuth2, OIDC, MFA, Device Trust, External Login Providers) remain inside Identity. Non-goals: Identity never becomes CRM, HR, Student Information, Personnel Management, or Admissions.

### Changed
- `docs/architecture/adr/ADR-026-identity-bounded-context.md` — Created (APPROVED, context FROZEN)
- `ADR_INDEX.md` — ADR-026 registered with decision summary
- `PROJECT_STATUS.yaml` — identity_context_boundary (ADR-026) added; version bumped to 10.16.0; next_tasks updated (ADR-026 APPROVED → ID-002)
- `HANDOFF.md` — ADR-026 narrative added; work packages table updated; date updated

### Quality Gates
- Architecture: Zero code changes — governance/decision record only
- Ownership: single owner for identity concepts; business role concepts owned by their contexts (ADR-021 preserved)
- Dependencies: Identity is a dependency root; no cyclic dependencies possible
- Integration: contracts limited to identifiers, events, and application services
- Anti-corruption: ACL + `ICurrentUser` consumption path; no direct aggregate imports
- Shared Kernel: reuse of the 8 frozen components only; no kernel expansion (ADR-025)
- Regression: no code touched — existing test inventory unaffected
- Documentation: ADR file, ADR index, PROJECT_STATUS.yaml, HANDOFF.md, CHANGELOG.md synchronized

## [10.15.0] — 2026-07-31

### Added
- **ID-001 — IAM Architecture Blueprint** (`ID-001_IAM_BLUEPRINT.md`, BLUEPRINT READY FOR REVIEW). Architecture sprint only — zero code changes. Launches the Identity & Access Management (IAM) Program as a Platform Domain per ADR-025.
- Full repository audit: legacy auth stack (`app/models/user.py`/`role.py`/`permission.py`/`user_role.py`/`role_permission.py`, `app/core/security.py` pwdlib + JWT HS256, `app/core/config.py` JWT settings, duplicate `get_current_user` in `app/core/dependencies.py` + `app/dependencies/auth.py`, `app/repositories/user_repository.py`, `app/api/v1/auth.py`/`users.py`) + modern reuse surface (Shared Kernel identity types, `ICurrentUser`, `AuditInfo`, `InfrastructureCurrentUser.from_claims`, `CompositionRoot` DI, unused `UnauthorizedOperation`).
- Aggregate determination: **User** (AR, owns Credential entities), **Role** (AR), **RoleAssignment** (AR), **Session** (AR, hashed refresh-token revocation/rotation), **Permission** = Value Object (`PermissionCode`), **Person** = external reference to Admission BC (ADR-021).
- 12 architectural decisions (D1–D12) resolving all AUTH-001 open questions: Person stays with Admission; IAM-local ID VOs (`SessionId`, `RoleAssignmentId`, `CredentialId`, `RefreshTokenId`) inside `app/domains/identity/` — NOT added to the frozen Shared Kernel (ADR-025); JWT HS256 + pwdlib Argon2id retained; school-scoped roles; append-only audit table; duplicate auth dependencies collapse into `provide_current_user(claims)`.
- Authentication v1.0: email+password, stateless JWT access (30 min) + hashed refresh sessions (7-day rotation), CLI/system accounts. v1.1: SSO, OAuth2/OIDC, MFA, passwordless.
- Authorization v1.0: hybrid RBAC + permission-based + policy-based (AND logic) + resource/scope, ABAC-ready.
- Four repository ABCs (`IUserRepository`, `IRoleRepository`, `IRoleAssignmentRepository`, `ISessionRepository`) extending `Repository` + `IReadRepository` per SK-008; `IPermissionRepository`/`IPersonRepository` deliberately omitted (VO catalog / external Person ownership).
- Lifecycle diagrams (User, Session, Role, Credential, Permission), context + layered architecture diagrams, 12 risks (R1–R12), rejected alternatives, migration strategy (ID-002 → ID-006, zero-downtime).
- Shared Kernel reuse matrix: all 8 frozen components reused with zero kernel modifications (ADR-025 compliant).

### Changed
- `ID-001_IAM_BLUEPRINT.md` — Created (BLUEPRINT READY FOR REVIEW)
- `PROJECT_STATUS.yaml` — identity_blueprint (ID-001) added; version bumped to 10.15.0; next_tasks updated (ID-001 READY FOR REVIEW → ADR-026 → ID-002)
- `HANDOFF.md` — ID-001 narrative added; work packages table updated; date updated

### Quality Gates
- DDD: explicit aggregate/entity/VO/domain-service classification for every candidate (incl. Person → external reference, Permission → VO)
- Clean Architecture: authentication mechanisms live outside the domain; `app/domains/identity/` framework-independent (test-enforced pattern)
- SOLID/ISP/DIP: minimal repository ABCs; IAM depends on Shared Kernel abstractions; DI supplies concretes
- CQRS: commands/queries separated in the application layer design
- Shared Kernel reuse: all 8 frozen components reused; no kernel edits; IAM-local IDs respect ADR-025
- Backward compatibility: phased migration, legacy auth operational until certified replacement; finance `authorized_by` non-empty semantics preserved
- Tests: zero code changes — no test inventory impact (this was an architecture sprint)

## [10.14.0] — 2026-07-31

### Added
- **ADR-025 — Shared Kernel API Freeze**: The Shared Kernel public API is formally frozen effective immediately after Shared Kernel v1.1 certification. Registered as `docs/architecture/adr/ADR-025-shared-kernel-api-freeze.md` (first entry in the new `docs/architecture/adr/` ADR home). Registered in `ADR_INDEX.md`.

### Changed
- **Shared Kernel: API FROZEN.** Covered components: Identifiers/StronglyTypedId (SK-003), AuditInfo (SK-006), ConcurrencyToken (SK-005), ICurrentUser (SK-004), IReadRepository (SK-008), IIdGenerator (SK-007), Guard (SK-002), DomainEventDispatcher (SK-001).
- Stable contracts: public classes/interfaces/abstract base classes, public methods/properties/exports, type parameters, method signatures, inheritance contracts, behavioral contracts.
- Allowed: bug fixes, performance/documentation improvements, internal refactoring, additional tests, internal/infrastructure optimization, dependency upgrades.
- Prohibited: add/remove/rename public methods, signature/generic parameter changes, inheritance-contract changes, export changes, breaking behavior, framework dependencies, interface expansion, semantic behavior changes.
- New Shared Kernel components require ALL five conditions: Repository Audit, Architecture Blueprint approved, ADR approved, Architectural Review approved, Business justification documented. Otherwise rejected.
- Modification process (mandatory order): Repository Audit → Architecture Proposal → ADR → Architecture Review → Implementation → Regression → Documentation → Certification.
- Backward compatibility mandatory; breaking changes require a new major architecture version or an ADR-approved migration plan.
- Non-Goals (not frozen): Infrastructure, Application layer, BC implementations, repository implementations, persistence optimizations, internal algorithms, private helpers, test code, documentation.
- **Shared Kernel Program: COMPLETE.** Future architecture focus: Identity & Access Management. No additional Shared Kernel work unless approved by ADR.
- `PROJECT_STATUS.yaml` — shared_kernel_freeze (ADR-025) added; version bumped to 10.14.0; next_tasks updated (IAM Program next; stale SK-003 line removed)
- `HANDOFF.md` — ADR-025 narrative added; work packages table updated; date updated
- `ADR_INDEX.md` — ADR-025 registered with decision summary

### Quality Gates
- Architecture: Zero code changes — freeze is a governance/decision record; no source files modified
- Backward Compatibility: Preserved by definition — public API frozen; allowed changes are non-breaking
- Framework Independence: Preserved — frozen components already certified framework-independent (test-enforced)
- Regression: No code touched — existing test inventory (1401 pre-existing + 467 SK-004B) unaffected
- Documentation: ADR file, ADR index, PROJECT_STATUS.yaml, HANDOFF.md, CHANGELOG.md synchronized

## [10.13.0] — 2026-07-31

### Added
- **SK-004B — ICurrentUser Application/Infrastructure Integration**: Completes SK-004. The shared kernel's `ICurrentUser` abstraction (SK-004A) is now consumed by the Application and Infrastructure layers through dependency injection.
- `app/infrastructure/current_user.py` — `InfrastructureCurrentUser` (frozen dataclass implementing `ICurrentUser`): maps framework identity (JWT/CLI claims) to typed domain identifiers (`UserId`, `PersonId`, `RoleId`) exclusively at the infrastructure boundary. Factories: `anonymous()` → `AnonymousIdentity`, `system()` → `SystemIdentity`, `from_claims(claims)` → authenticated identity or anonymous when no subject.
- `app/infrastructure/di/__init__.py` — `CompositionRoot` (register/resolve with `ICurrentUser` pre-bound to anonymous) + `provide_current_user(claims)` DI entry point.
- `app/application/finance/handlers.py` — 7 finance command handlers now accept `current_user: ICurrentUser = _ANONYMOUS_USER` constructor injection: `RecordPaymentHandler`, `ApplyDiscountHandler`, `IssueRefundHandler`, `TransferCreditHandler`, `RecordCashMovementHandler`, `AuditCashSessionHandler`, `ReconcileCashSessionHandler`. New `_actor()` helper resolves audit fields (`received_by`, `recorded_by`, `authorized_by`, `audited_by`, `reconciled_by`): explicit command value wins; otherwise derived from the injected identity; anonymous falls back to `""` (prior behavior preserved).
- Tests — **+467**: `tests/infrastructure/test_current_user.py` (23), `tests/application/finance/test_finance_current_user.py` (13), `tests/domains/shared/test_framework_independence.py` (431 framework-independence scans — one per `app/domains/` module).

### Changed
- `app/application/finance/handlers.py`: `_ANONYMOUS_USER` module singleton; `_actor()` helper; constructor injection on the 7 handlers (backward-compatible default keeps existing positional signatures valid).
- `PROJECT_STATUS.yaml` — current_user_rollout (SK-004B) added; version bumped to 10.13.0
- `HANDOFF.md` — SK-004B narrative added; work packages table updated; date updated
- `verification/SK-004B_IMPLEMENTATION_REPORT.md` — Created

### Quality Gates
- DDD: Domain untouched — actors remain explicit command fields resolved in the application layer
- Dependency Inversion: Application depends only on `ICurrentUser`; DI supplies the concrete `InfrastructureCurrentUser`; no application-layer import of the concrete class
- Framework Independence: `app/domains/` never imports fastapi/jose/starlette/contextvars/sqlalchemy/flask (test-enforced, 431 module scans)
- Backward Compatibility: Zero breaking changes — default `_ANONYMOUS_USER` preserves existing handler construction; anonymous behavior identical (empty actor strings)
- Tests: 467 new passing; shared kernel + application 986/986 passing
- Full regression: 1401 pre-existing tests intact (+467 new, 1845 total passing); remaining errors are pre-existing legacy `app/models` import-order + DB fixture pollution, unrelated to this task

## [10.12.0] — 2026-07-31

### Added
- **SK-008C — IReadRepository Full Rollout**: All 12 remaining repository ABCs (all except Enrollment, migrated in SK-008B) now extend `IReadRepository[Aggregate, str]` in addition to `Repository["Aggregate"]`, with abstract `exists_by_id(id: str) -> bool`. 8 SQLAlchemy implementations and 10 in-memory test repositories gained concrete `exists_by_id`. Completes SK-008.
- Migrated ABCs (12): `ProgramRepository`, `GroupRepository` (academic), `AdmissionRepository`, `AssessmentRepository`, `AttendanceRepository`, `BillingAccountRepository`, `CashSessionRepository`, `GroupRepository` (group), `LessonRepository`, `WorkflowRepository`, `WorkflowExecutionRepository`, `ScheduleRepository`
- Concrete `exists_by_id` (8): SqlAlchemy repositories for program, group, admission, assessment, attendance, billing_account, cash_session, lesson — optimized `select(<table>.c.id)` queries
- `tests/domains/shared/test_read_repository.py` — **+52 tests**: `TestDomainRepositoryContracts` verifies all 13 repositories implement `IReadRepository` with correct aggregate/ID parameterization and abstract `get_by_id`/`exists_by_id`
- Infra suites — **+8 tests**: `exists_by_id` persistence verification for all 8 SQLAlchemy repositories

### Changed
- 12 repository ABCs: base list extended with `IReadRepository[X, str]`; abstract `exists_by_id` declared after `get_by_id`
- 8 SQLAlchemy repositories + 10 in-memory test repositories: `exists_by_id(id: str) -> bool` implemented
- `PROJECT_STATUS.yaml` — read_repository full_rollout added; version bumped to 10.12.0
- `HANDOFF.md` — SK-008C narrative added; work packages table updated; date updated
- `verification/SK-008C_IMPLEMENTATION_REPORT.md` — Created

### Quality Gates
- DDD: Read-side contract (IReadRepository) adopted by every repository; domain logic untouched
- Clean Architecture: Shared Kernel interface unchanged; no aggregate, command, event, DTO, or handler modified
- ISP: Minimal two-method read interface — every repo already had `get_by_id`; `exists_by_id` is additive
- Backward Compatibility: Zero breaking changes — `get_by_id` signatures preserved; no schema change
- Tests: 73/73 IReadRepository + contracts; 991 domain + 268 application + 142 infrastructure passing
- Full regression: 1401 passed (+59 new), zero regressions (remaining 10 errors are pre-existing legacy `app/models` import-order issues, unrelated to this task)

## [10.11.0] — 2026-07-31

### Added
- **SK-005D — Workflow Concurrency Gap Closure**: `WorkflowDefinition` (Workflow BC), the last versioned Aggregate Root, aligned with `ConcurrencyToken`. Completes SK-005.
- `WorkflowDefinition` now overrides:
  - `version` property → delegates to `_concurrency_token.version` (public API preserved)
  - `_increment_version()` → increments only `_concurrency_token` via `ConcurrencyToken.increment()` (blueprint Section 4.2 form)
- `tests/domains/workflow/test_workflow_domain.py` — 24 tests (version increments, workflow behavior, repository ABC contract)

### Changed
- `app/domains/workflow/entities/workflow_definition.py`:
  - Replaced inherited legacy `_version`/`_base_version` ints with `_concurrency_token`/`_base_token` `ConcurrencyToken` Value Objects
  - `add_version()`, `publish()`, `archive()` now call `_increment_version()` — closes blueprint inconsistency C1 (mutations were previously unprotected against concurrent overwrites)
- `PROJECT_STATUS.yaml` — workflow_concurrency_gap_closure added; version bumped to 10.11.0
- `HANDOFF.md` — SK-005D narrative added; work packages table updated; date updated
- `verification/SK-005D_IMPLEMENTATION_REPORT.md` — Created

### Quality Gates
- DDD: version increment driven by domain mutations; `_base_token` preserves load-time baseline
- Clean Architecture: only the WorkflowDefinition aggregate touched; no other BC, application service, command, event, or DTO modified
- Backward Compatibility: public `version` API preserved; no schema change; no repository interface change (WorkflowRepository ABC untouched)
- Zero Schema Changes: Workflow BC has no persistence layer — nothing schema-related exists to change
- Tests: 24 new workflow domain tests passing; full regression 1342 passed (+24), zero regressions (remaining 10 errors are pre-existing legacy `app/models` import-order issues, unrelated to this task)

## [10.10.0] — 2026-07-31

### Added
- **SK-005C — ConcurrencyToken Full Rollout (8 Aggregate Roots)**: All remaining versioned Aggregate Roots migrated from primitive `_version`/`_base_version` ints to `_concurrency_token`/`_base_token` `ConcurrencyToken` Value Objects. Completes the SK-005 architecture across the Core Domain.
- Migrated aggregates (8): `Program` (academic), `AdmissionRequest` (admission), `Assessment` (assessment), `SessionAttendance` (attendance), `BillingAccount` + `CashSession` (finance), `Group` (group), `Lesson` (teaching)
- Each aggregate now overrides:
  - `version` property → delegates to `_concurrency_token.version` (public API preserved)
  - `_increment_version()` → increments only `_concurrency_token` via `ConcurrencyToken.increment()` (blueprint Section 4.2 form)

### Changed
- 8 mappers (`program`, `admission`, `assessment`, `attendance`, `finance/billing_account`, `finance/cash_session`, `group`, `teaching/lesson`): `_set_version()` hydrates `ConcurrencyToken(version=row["version"])` for `_concurrency_token` and `_base_token` via `object.__setattr__`
- 8 repositories: optimistic-lock WHERE clause now reads `aggregate._base_token.version` instead of `aggregate._base_version`
- `app/domains/enrollment/entities/enrollment.py` — SK-005B pilot corrected: `_increment_version()` no longer reassigns `_base_token` (fixes optimistic-lock baseline corruption when an aggregate is mutated multiple times before a single `update()`); matches blueprint Section 4.2
- 3 test files (`tests/domains/teaching/test_teaching_domain.py`, `tests/domains/finance/test_finance_domain.py`, `tests/integration/test_finance_integration.py`): private `_version` assertions replaced with public `version`
- `PROJECT_STATUS.yaml` — concurrency_token_full_rollout added; version bumped to 10.10.0
- `HANDOFF.md` — SK-005C narrative added; work packages table updated; date updated
- `verification/SK-005C_IMPLEMENTATION_REPORT.md` — Created

### Quality Gates
- DDD: `_base_token` set exclusively by mapper hydration (load-time baseline); increments only advance `_concurrency_token`
- Clean Architecture: Shared Kernel, `AggregateRoot`, aggregate behavior, events, commands, DTOs, and application services untouched
- Backward Compatibility: Public `version` API preserved; no schema change (version column unchanged); no DTO change
- Optimistic Concurrency: Conflict tests green across all 8 repositories + Enrollment
- Tests: 915 domain + 268 application + 135 infrastructure + 5 integration passing (zero regressions in migration-relevant suites)
- Full regression: 1318 passed (remaining 10 errors are pre-existing legacy `app/models` import-order issues, unrelated to this task)

## [10.9.0] — 2026-07-30

### Added
- **SK-008B — IReadRepository Pilot Migration (Enrollment BC)**: First production deployment of `IReadRepository` interface. `EnrollmentRepository ABC` extends `IReadRepository[Enrollment, EnrollmentId]` in addition to `Repository["Enrollment"]`. Validates the IReadRepository architecture end-to-end on Enrollment BC.
- `app/domains/enrollment/repositories/enrollment_repository.py` — `EnrollmentRepository` now extends `IReadRepository[Enrollment, EnrollmentId]`; added abstract `exists_by_id(id: EnrollmentId) -> bool`
- `app/infrastructure/persistence/enrollment/enrollment_repository.py` — Added concrete `exists_by_id(id: EnrollmentId) -> bool` with optimized SQL (selects only `id` column)
- `tests/application/enrollment/test_enrollment_application.py` — `InMemoryEnrollmentRepository` implements `exists_by_id(id: EnrollmentId) -> bool`

### Changed
- `PROJECT_STATUS.yaml` — read_repository updated with SK-008B pilot migration details; version bumped to 10.9.0
- `HANDOFF.md` — SK-008B narrative added; work packages table updated; date updated
- `CHANGELOG.md` — Updated for 10.9.0
- `verification/SK-008B_IMPLEMENTATION_REPORT.md` — Created

### Quality Gates
- DDD: EnrollmentRepository implements read-side interface from Shared Kernel; existing methods unchanged
- Clean Architecture: Only Enrollment BC modified; Shared Kernel, AggregateRoot, and all other BCs untouched
- ISP: Minimal two-method interface — EnrollmentRepository already had `get_by_id`; only `exists_by_id` added
- Backward Compatibility: Zero breaking changes — existing repository contract unchanged; `get_by_id` signature preserved
- Framework Independence: `exists_by_id` uses `select(enrollment_table.c.id)` instead of `select(*)` — no new dependencies
- No Other BC Modified: Only Enrollment BC touched
- Tests: 957/957 passing (Enrollment 94 + IReadRepository 21 + all domains)

## [10.8.0] — 2026-07-30

### Added
- **SK-008A — IReadRepository Foundation (Shared Kernel)**: Minimal, framework-independent read-only repository interface with `get_by_id` and `exists_by_id` methods. Provides a stable abstraction for query operations decoupled from write-side `Repository[T]`. Follows SK-008 Blueprint (Option A) approved after full audit of all 13 existing repositories.
- `app/domains/shared/read_repository.py` — `IReadRepository(ABC, Generic[T, TId])` with:
  - `get_by_id(id: TId) -> T | None` — returns aggregate by identity or None
  - `exists_by_id(id: TId) -> bool` — checks aggregate existence by identity
- Framework independent: zero imports from SQLAlchemy, FastAPI, or any external framework
- Synchronous methods (matching existing `Repository[T]` base class convention)
- `tests/domains/shared/test_read_repository.py` — 21 unit tests covering interface definition, generic typing, ABC enforcement, concrete implementations, return types, framework independence, import/export

### Changed
- `app/domains/shared/__init__.py` — `IReadRepository` imported and exported in `__all__`
- `PROJECT_STATUS.yaml` — read_repository: CERTIFIED; version bumped to 10.8.0
- `HANDOFF.md` — SK-008A narrative added; work packages table updated
- `CHANGELOG.md` — Updated for 10.8.0
- `verification/SK-008A_IMPLEMENTATION_REPORT.md` — Created

### Quality Gates
- DDD: Clean read-side abstraction in Shared Kernel; no write-side coupling
- Clean Architecture: Domain-only, framework-independent, zero BC modified
- SOLID: ISP (2 methods, minimal interface), SRP (read concerns isolated), DIP (domain depends on abstraction)
- Backward Compatibility: Zero breaking changes — no BC, aggregate, repository, or infrastructure modified
- No Test Changes: All existing tests continue to pass
- Tests: 21 new tests; 915/915 domain tests passing (zero regressions)

## [10.7.0] — 2026-07-30

### Added
- **SK-005B — ConcurrencyToken Pilot Migration (Enrollment BC)**: First production deployment of `ConcurrencyToken` Value Object — Enrollment BC migrated from inherited `_version`/`_base_version` to `_concurrency_token`/`_base_token`. Validates the ConcurrencyToken architecture end-to-end.

### Changed
- `app/domains/enrollment/entities/enrollment.py` — Added `_concurrency_token: ConcurrencyToken` and `_base_token: ConcurrencyToken` fields; overrode `version` property (delegates to `_concurrency_token.version`) and `_increment_version()` (uses `ConcurrencyToken.increment()`)
- `app/infrastructure/persistence/enrollment/enrollment_mapper.py` — `_set_version()` now hydrates `ConcurrencyToken` instances from DB version column instead of setting raw `_version`/`_base_version` ints
- `app/infrastructure/persistence/enrollment/enrollment_repository.py` — Optimistic lock reads `_base_token.version` instead of `_base_version`
- `PROJECT_STATUS.yaml` — concurrency_token_pilot_migration: COMPLETED; version bumped to 10.7.0
- `HANDOFF.md` — SK-005B narrative added; work packages table updated
- `CHANGELOG.md` — Updated for 10.7.0

### Quality Gates
- DDD: Enrollment aggregate uses Value Object (ConcurrencyToken) for versioning, not inherited primitive fields
- Clean Architecture: Only Enrollment BC modified; Shared Kernel (ConcurrencyToken), AggregateRoot, and all other BCs untouched
- SOLID: SRP (ConcurrencyToken owns version logic), OCP (other aggregates can opt in), DIP (depends on Shared Kernel VO)
- Immutable: ConcurrencyToken is frozen; enrollment state transitions produce new token instances
- Backward Compatibility: Zero schema change; zero API breaking changes; `enrollment.version` property preserved
- No Test Changes: All existing `.version` assertions continue to pass via overridden property
- Tests: 936/936 passing (Enrollment 94 + Shared Kernel 48 + all domains); full domain regression clean

## [10.6.0] — 2026-07-30

### Added
- **SK-005A — ConcurrencyToken Foundation (Shared Kernel)**: Frozen `ConcurrencyToken` Value Object providing a reusable aggregate versioning abstraction for all Bounded Contexts. Framework-independent, composition-based (not inheritance) — follows the same pattern as `AuditInfo`.
- `app/domains/shared/concurrency_token.py` — `ConcurrencyToken` frozen dataclass with:
  - `version: int` — property with validation (`>= 1`, enforced via `Guard.against`)
  - `initial()` — static factory returning `ConcurrencyToken(version=1)`
  - `increment()` — returns new `ConcurrencyToken(version + 1)` (never mutates original)
  - `is_compatible_with(other)` — returns `True` when `self.version == other.version`
- Value semantics: equality, hashability, use in sets/dict keys
- Framework independent: zero imports from SQLAlchemy, FastAPI, PostgreSQL
- `tests/domains/shared/test_concurrency_token.py` — 48 unit tests

### Changed
- `app/domains/shared/__init__.py` — `ConcurrencyToken` imported and exported in `__all__`
- `PROJECT_STATUS.yaml` — concurrency_token: CERTIFIED; version bumped to 10.6.0
- `HANDOFF.md` — SK-005A narrative added; work packages table updated
- `CHANGELOG.md` — Updated for 10.6.0

### Quality Gates
- DDD: Value Object in Shared Kernel; composition over inheritance
- Clean Architecture: Domain-only, framework-independent
- SOLID: SRP (version concern isolated), OCP (extensible)
- Immutable: Frozen dataclass; thread-safe by design
- Backward Compatibility: Zero breaking changes — no BC, aggregate, repository, or infrastructure modified
- Tests: 48 new tests; 1162/1162 passing (domain + application; zero regressions)

## [10.5.0] — 2026-07-30

### Added
- **SK-006C — AuditInfo Full Rollout**: AuditInfo deployed to all remaining eligible domain entities. SK-006 (AuditableEntity Blueprint) is now **CERTIFIED**.

### Changed
- `app/domains/workflow/entities/workflow_definition.py` — `created_at`/`updated_at` → `audit_info: AuditInfo | None`; `_touch()` uses `AuditInfo.touch()`
- `app/domains/assessment/entities/assessment_note.py` — `created_at` (with `__post_init__` auto-fill) → `audit_info: AuditInfo | None`
- `app/domains/assessment/entities/assessment_recommendation.py` — `created_at` default factory → `audit_info: AuditInfo | None`
- `app/domains/assessment/services/assessment_domain_service.py` — passes `AuditInfo(created_at=...)` to `AssessmentRecommendation` constructors
- `app/infrastructure/persistence/assessment/assessment_mapper.py` — `note_to_row()`/`row_to_note()` map `audit_info` ↔ DB column
- `app/shared/database/base.py` — **Retired** `TimestampMixin` and `AuditMixin` (both unused); simplified `BaseModel` to `UUIDMixin` + `Base`
- `PROJECT_STATUS.yaml` — `audit_info_rollout: COMPLETED`; pending_components cleared
- `HANDOFF.md` — SK-006B/SK-006C narrative; work packages updated; date updated
- `CHANGELOG.md` — Updated for 10.5.0
- `verification/SK-006C_IMPLEMENTATION_REPORT.md` — Created

### Quality Gates
- DDD: All eligible entities migrated to composition-based auditing
- Clean Architecture: Framework-independent AuditInfo in Shared Kernel; no infrastructure changes
- SOLID: SRP, OCP, ISP, DIP all satisfied
- Backward Compatibility: Zero schema changes; mappers handle None audit_info gracefully
- Legacy Cleanup: Two unused mixins (TimestampMixin, AuditMixin) retired
- Tests: 1115/1115 passing (domain + application; infrastructure DB-dependent unchanged)

## [10.4.0] — 2026-07-30

### Added
- **SK-006B — AuditInfo Pilot Migration (AdmissionNote)**: First production deployment of AuditInfo Value Object. AdmissionNote entity migrated from raw `created_by: str` / `created_at` fields to `audit_info: AuditInfo | None`. Validates the SK-006 5-phase strategy end-to-end.

### Changed
- `app/domains/admission/entities/admission_note.py` — Replaced `created_by: str`, `created_at: datetime | None` with `audit_info: AuditInfo | None`
- `app/domains/admission/entities/admission_request.py` — `add_note()` signature: `created_by: str` → `created_at: datetime, created_by: UserId | None`
- `app/application/admission/handlers.py` — `AddAdmissionNoteHandler` passes `datetime.now(timezone.utc)` and `UserId(command.created_by)` to `add_note()`; DTO `created_by` populated from `audit_info`
- `app/application/admission/dtos.py` — `AdmissionNoteDTO.created_by: str` → `str | None`
- `app/infrastructure/persistence/admission/admission_mapper.py` — `note_to_row()`/`row_to_note()` map `AuditInfo` ↔ database columns (no schema change)
- `tests/domains/admission/test_admission_domain.py` — Updated `TestAdmissionNote` + `TestAddNote` + `TestVersion` to use `AuditInfo`/`UserId`
- `tests/application/admission/test_admission_application.py` — Unchanged (handler internally converts)
- `tests/infrastructure/admission/test_repository.py` — Updated `add_note()` calls and assertions for `AuditInfo`
- `PROJECT_STATUS.yaml` — audit_info_pilot_migration: COMPLETED; pending_components updated
- `CHANGELOG.md` — Updated for 10.4.0

### Quality Gates
- DDD: AdmissionNote depends only on AuditInfo; never manipulates timestamps or UserId strings
- Clean Architecture: Time generation moved from domain (add_note) to application layer (handler)
- SOLID: SRP (audit concerns delegated), OCP (new AuditInfo fields require no entity changes), DIP (entity depends on Shared Kernel VO)
- Immutable: AuditInfo is frozen; AdmissionNote remains mutable entity
- Backward Compatibility: Zero schema change — database columns unchanged
- Tests: 1115/1115 passing (domain + application; infrastructure DB-dependent tests unchanged)

## [10.3.0] — 2026-07-30

### Added
- **SK-006A — AuditInfo Foundation (Shared Kernel)**: Frozen `AuditInfo` Value Object providing a reusable auditing model for all Bounded Contexts. Composition-based (not inheritance) — entities opt in via `audit_info: AuditInfo`.
- `app/domains/shared/audit_info.py` — `AuditInfo` frozen dataclass with 6 fields:
  - `created_at: datetime` (required)
  - `updated_at: datetime | None`, `created_by: UserId | None`, `updated_by: UserId | None`
  - `deleted_at: datetime | None`, `deleted_by: UserId | None` (soft delete ready)
  - `touch(updated_at, by)` — returns new instance with updated timestamp
  - `mark_deleted(deleted_at, by)` — returns new instance with deletion metadata
- Framework independent: no time generation, no SQLAlchemy, no FastAPI, no JWT
- `tests/domains/shared/test_audit_info.py` — 34 tests: creation, equality, immutability, value semantics, UserId integration, touch, mark_deleted, optional fields, no-time-generation verification

### Changed
- `app/domains/shared/__init__.py` — `AuditInfo` exported
- `PROJECT_STATUS.yaml` — audit_info: CERTIFIED added; pending_components updated
- `HANDOFF.md` — SK-006A completed; work packages updated; updated date
- `CHANGELOG.md` — Updated for 10.3.0
- `verification/SK-006A_IMPLEMENTATION_REPORT.md` — Created

### Quality Gates
- DDD: Value Object in Shared Kernel; composition over inheritance
- Clean Architecture: Domain-only, framework-independent
- SOLID: SRP (audit concerns isolated), OCP (new fields don't change entities), ISP (opt-in per entity)
- Immutable: Frozen dataclass; thread-safe by design
- No time generation: All time values supplied externally; AuditInfo is pure state
- Backward Compatibility: Zero breaking changes — no BC, aggregate, or infrastructure modified
- Tests: 1115/1115 passing (domain + application)

## [10.2.0] — 2026-07-30

### Added
- **SK-004A — ICurrentUser Foundation (Shared Kernel)**: Abstract `ICurrentUser` interface and two frozen-dataclass implementations (`AnonymousIdentity`, `SystemIdentity`). Domain user-context abstraction with no framework dependency.
- `app/domains/shared/current_user.py` — `ICurrentUser(ABC)` with 9 properties (`user_id`, `person_id`, `username`, `roles`, `permissions`, `tenant_id`, `is_authenticated`, `is_system`) and 2 methods (`has_permission`, `has_role`)
- `AnonymousIdentity` — default identity for unauthenticated access; `is_authenticated=False`, all permission/role checks return False
- `SystemIdentity` — identity for background/system execution; `is_system=True`, all permission/role checks return True
- `tests/domains/shared/test_current_user.py` — 24 tests: anonymous and system behavior, auth state, role/permission evaluation, equality, immutability, polymorphic dispatch

### Changed
- `app/domains/shared/__init__.py` — `ICurrentUser`, `AnonymousIdentity`, `SystemIdentity` exported
- `PROJECT_STATUS.yaml` — current_user: CERTIFIED added; pending_components updated
- `HANDOFF.md` — SK-004A completed; work packages updated; updated date
- `CHANGELOG.md` — Updated for 10.2.0

### Quality Gates
- DDD/Clean Architecture: Interface in Shared Kernel; zero BC modified
- Framework Independence: No FastAPI, JWT, authentication, or external deps
- SOLID: ISP (lean interface), DIP (domain depends on abstraction)
- Immutable: Frozen dataclasses; thread-safe by design
- Async-safe: No ContextVar, thread-local, or global singleton
- Backward Compatibility: Zero breaking changes
- Tests: 1081/1081 passing (domain + application)

## [10.1.0] — 2026-07-30

### Added
- **SK-007 — IIdGenerator Foundation (Shared Kernel)**: Abstract `IIdGenerator` interface and `UuidIdGenerator` implementation. Domain now depends on an abstraction for identifier generation — UUID generation no longer belongs in domain code.
- `app/domains/shared/id_generator.py` — `IIdGenerator(ABC)` with `new_id(identifier_type: type[I]) -> I` and `UuidIdGenerator` (UUID4-based, validates type, thread-safe, stateless)
- `tests/domains/shared/test_id_generator.py` — 24 tests: type correctness, UUID format, uniqueness, all 17 subtypes, invalid type rejection, concurrent generation (multi-threaded)

### Changed
- `app/domains/shared/__init__.py` — `IIdGenerator` and `UuidIdGenerator` exported
- `PROJECT_STATUS.yaml` — id_generator: FOUNDATION added
- `HANDOFF.md` — SK-007 completed; work packages updated; updated date
- `CHANGELOG.md` — Updated for 10.1.0

### Quality Gates
- DDD: Clean Architecture — domain depends on abstraction; `IIdGenerator` owned by Shared Kernel
- SOLID: Single responsibility (generation), Open/closed (extensible via new implementations), Liskov substitution
- Framework Independence: No external dependencies beyond Python stdlib
- Backward Compatibility: Zero breaking changes — existing code untouched
- No BC Modified: Only Shared Kernel changed

## [10.0.0] — 2026-07-30

### Added
- **SK-003B — StronglyTypedId Pilot Migration (Enrollment BC)**: First production validation of Identifier[T] framework. Enrollment BC fully migrated from `AggregateRoot[str]` to `AggregateRoot[EnrollmentId]`. All 94 tests passing. Zero regressions across all 8 other BCs.
- Validation that Identifier[T] works end-to-end: domain → events → repository → mapper → SQLAlchemy → application layer.
- `EnrollmentId` conversion in mapper boundary — `enrollment_to_row` converts `EnrollmentId` → `str`, `row_to_enrollment` converts `str` → `EnrollmentId`.

### Changed
- **All Enrollment domain events (10 files)**: `enrollment_id: str` → `EnrollmentId`
- **Enrollment aggregate**: `AggregateRoot[str]` → `AggregateRoot[EnrollmentId]`. Factory creates `EnrollmentId(str(uuid4()))`. Event `aggregate_id` converted to `str(self.id)` for DomainEvent contract.
- **GroupAssignment**: `enrollment_id: str` → `EnrollmentId`
- **EnrollmentDomainService**: All `enrollment_id` params → `EnrollmentId`
- **EnrollmentPolicy, TransferPolicy**: All `enrollment_id` params → `EnrollmentId`
- **EnrollmentRepository interface**: `get_by_id(enrollment_id: EnrollmentId)`, `next_id() -> EnrollmentId`
- **SqlAlchemyEnrollmentRepository**: ID params → `EnrollmentId`. Database columns remain `String(36)` — no schema change.
- **Enrollment mapper**: `id` field converts between `EnrollmentId` ↔ `str` at boundary
- **Enrollment commands (8)**: `enrollment_id` → `EnrollmentId`
- **Enrollment queries**: `GetEnrollmentByIdQuery.enrollment_id` → `EnrollmentId`
- **Enrollment handlers**: DTO `id` converted with `str(enrollment.id)` for API serialization
- **All Enrollment tests (94)**: Updated to use `EnrollmentId` instead of raw `str`
- `PROJECT_STATUS.yaml` — Enrollment BC updated to `Enrollment[EnrollmentId]`, SK-003B task added
- `HANDOFF.md` — SK-003B completed; work packages updated; updated date
- `CHANGELOG.md` — Updated for 10.0.0

### Quality Gates
- DDD: Clean Architecture preserved — `EnrollmentId` owned by Shared Kernel, used by Enrollment domain
- Backward Compatibility: All 1033 tests pass (985 existing + 48 identifier tests)
- No DB Migration: Schema unchanged — columns remain `String(36)`
- No API Breaking Changes: DTOs serialize `id` as `str`
- No Cross-BC Changes: Only Enrollment BC modified

## [9.3.0] — 2026-07-30

### Added
- **SK-003A — StronglyTypedId Foundation (Shared Kernel)**: Generic `Identifier[T]` base class with equality, hashing, str, repr. 17 concrete ID types (PersonId, UserId, RoleId, PermissionId, ProgramId, AdmissionRequestId, EnrollmentId, GroupId, AssessmentId, LessonId, AttendanceId, BillingAccountId, CashSessionId, PaymentRequestId, ScheduleId, WorkflowDefinitionId, WorkflowExecutionId). Each validates with `Guard.against_empty`. Type-isolated hashing prevents PersonId("x") == UserId("x"). CERTIFIED.
- **ADR-024 — Strongly Typed Identifier Strategy**: ACCEPTED. Option A (generic Identifier[T] base class) chosen over 3 alternatives. Registered in ADR_INDEX.md.
- `app/domains/shared/identifier.py` — Core implementation (Identifier[T] + 17 concrete types)
- `tests/domains/shared/test_identifier.py` — 48 unit tests covering equality, hash, type isolation, dict-key, set, validation (empty/whitespace/None)

### Changed
- `app/domains/shared/__init__.py` — All 17 Identifier types + Identifier base exported
- `PROJECT_STATUS.yaml` — identifier_foundation: CERTIFIED; pending_components reduced (ICurrentUser only)
- `HANDOFF.md` — SK-003A completed; work packages updated; updated date
- `CHANGELOG.md` — Updated for 9.3.0

## [9.2.0] — 2026-07-30

### Added
- **SK-002 — Guard Clauses (Shared Kernel)**: Static `Guard` class with 7 methods (`against_null`, `against_empty`, `against_negative`, `against_zero_or_negative`, `against_null_or_empty`, `against`, `against_invariant`). Raises `ValidationError` (input validation) or `InvariantViolation` (domain invariant). Integrates with existing exception hierarchy. CERTIFIED.
- `app/domains/shared/guard.py` — Core implementation (7 static methods, 39 lines)
- `tests/domains/shared/test_guard.py` — 24 unit tests covering all methods, edge cases, exception types

### Changed
- `app/domains/shared/__init__.py` — Guard exported
- `PROJECT_STATUS.yaml` — guard_clauses: CERTIFIED; pending_components reduced (StronglyTypedId, ICurrentUser)
- `HANDOFF.md` — SK-002 completed; work packages updated
- `CHANGELOG.md` — Updated for 9.2.0

## [9.1.0] — 2026-07-30

### Added
- **SK-001 — DomainEventDispatcher (Shared Kernel)**: Concrete stateless service in Application layer that orchestrates UnitOfWork commit → event pull → event publish. Replaces duplicated pattern across 8 BCs, 50+ handlers. CERTIFIED.
- `app/application/domain_event_dispatcher.py` — Core implementation (25 lines)
- `tests/application/test_domain_event_dispatcher.py` — 7 unit tests (success, commit failure, multi-aggregate, event clearing, ordering, empty, no-events)
- **GOV-003 / ADR-023 — Repository First Development Policy**: ACCEPTED. Every task must begin with a Repository Audit. 9-phase workflow mandatory. Policy saved at `governance/GOV-003-REPOSITORY-FIRST-DEVELOPMENT.md`.

### Changed
- `app/application/__init__.py` — DomainEventDispatcher exported
- `ADR_INDEX.md` — ADR-023 registered (GOV-003 Repository First Development)
- `PROJECT_STATUS.yaml` — shared_kernel section added; DomainEventDispatcher status: CERTIFIED; pending components documented; next_tasks updated for SK-002/003/004; governance_policies section added
- `HANDOFF.md` — SK-001, GOV-003 added; work packages updated; updated date

## [9.0.0] — 2026-07-29

### Added
- **CORE-001A — Core Domain Release Hardening**: All 8 certification notes resolved. Core Domain upgraded to **CERTIFIED v1.0.1**.
- `verification/CORE-001A_NOTE_CLOSURE_REPORT.md` — Analysis and resolution of all 8 notes
- `verification/CORE-001A_RELEASE_AUDIT.md` — Final release audit
- `release/CORE_DOMAIN_v1.0.1_RELEASE_NOTES.md` — Release notes for v1.0.1
- `governance/DOMAIN_EVENT_CATALOG.md` — 87 events with complete payloads and consumers
- `governance/PROGRAM_BOUNDARY_REVIEW.md` — Boundary review for Program BC
- `governance/GROUP_BOUNDARY_REVIEW.md` — Boundary review for Group BC
- `governance/ENROLLMENT_BOUNDARY_REVIEW.md` — Boundary review for Enrollment BC
- `TRACEABILITY_INDEX.md` — Unified cross-BC traceability index
- `ADR_INDEX.md` — Architecture Decision Record index
- **ADR-021 — Core Domain Freeze Policy**: ACCEPTED. Core Domain frozen at v1.0.1. Development occurs around, not inside, the 8 certified BCs.

### Changed
- `PROJECT_STATUS.yaml` — core_domain status: CERTIFIED v1.0.1; known_notes: empty; phase: 3 (CORE_FROZEN); freeze_policy: ADR-021; next_tasks updated
- `HANDOFF.md` — CORE-001A completed; ADR-021 freeze policy documented
- `ADR_INDEX.md` — ADR-021 (Freeze Policy) added; CORE-001A notes renumbered to ADR-022
- **GIT-001 — Git Repository Hardening & GitHub Governance**: 15 files created (docs/git/*, .github/CODEOWNERS, issue/PR templates, CI/release/docs workflows, ADR-021-Core-Domain-Freeze-Policy.md, verification/GIT_HARDENING_REPORT.md). 4 files updated (README.md, PROJECT_STATUS.yaml, HANDOFF.md, CHANGELOG.md). No application code modified.
- `CHANGELOG.md` — Updated for 9.0.0 (ADR-021, GIT-001)

## [8.0.0] — 2026-07-29

### Added
- **FIN-007 — Finance BC Certification Audit**: All 12 certification audits PASSED. Finance BC **CERTIFIED v1.0**.
- `verification/FIN-007_AUDIT_REPORT.md` — Full audit evidence across all 12 audits
- `certification/FINANCE_CERTIFICATION_REPORT_FINAL.md` — Final certification report
- `verification/FINANCE_RELEASE_CHECKLIST.md` — Release checklist v1.0
- **CORE-001 — EduNova Core Domain Certification**: System-level audit of all 8 Bounded Contexts. All 10 audits PASSED. **CERTIFIED WITH NOTES v1.0**.
- `verification/CORE-001_AUDIT_REPORT.md` — Full audit evidence across all 10 audits
- `verification/CORE_CONTEXT_MATRIX.md` — Cross-BC context matrix with layer counts
- `verification/CROSS_CONTEXT_DEPENDENCY_REPORT.md` — Dependency analysis (zero cross-BC imports)
- `certification/CORE_DOMAIN_CERTIFICATION_REPORT.md` — Final certification report

### Changed
- `PROJECT_STATUS.yaml` — Finance BC status: CERTIFIED; certification verdict: CERTIFIED v1.0; added core_domain section with CERTIFIED_WITH_NOTES status; next_tasks updated
- `HANDOFF.md` — FIN-007 completed; CORE-001 completed; current state updated
- `CHANGELOG.md` — Updated for 8.0.0

---

## [7.0.0] — 2026-07-29

### Added
- Invariant Enforcement Review (IG-002) — Full classification of all 47 Finance BC invariants
- `edunova-blueprint/governance/INVARIANT_ENFORCEMENT_REPORT.md` — Enforcement report with classification summaries
- `tasks/IG-002.md` — Task record
- **Finance BC Application Layer** (`app/application/finance/`):
  - 17 Commands (CreateBillingAccount, CreatePaymentRequest, SendPaymentRequest, RecordPayment, AllocatePayment, ApplyDiscount, IssueRefund, TransferCredit, MarkPaymentRequestOverdue, CancelPaymentRequest, DeactivateBillingAccount, ReactivateBillingAccount, CloseBillingAccount, OpenCashSession, RecordCashMovement, CloseCashSession, AuditCashSession, ReconcileCashSession)
  - 17 Command Handlers — all following Teaching BC pattern
  - 5 Query Handlers (GetBillingAccountById, GetBillingAccountByStudent, GetCashSessionById, GetActiveCashSessionByCashier, GetPaymentRequest)
  - 12 DTOs (BillingAccountDTO, PaymentRequestDTO, LineItemDTO, FinancialDiscountDTO, PaymentAllocationDTO, PaymentDTO, RefundDTO, CreditTransferDTO, LedgerEntryDTO, CashSessionDTO, CashMovementDTO, PaymentResultDTO)
  - 2 Gateway ABCs (GroupPriceGateway, EnrollmentGateway)
  - 1 Application Service (FinanceApplicationService with handle_enrollment_activated)
  - Cross-aggregate RecordPaymentHandler (records Payment on BillingAccount + CashMovement on CashSession)
  - INV-FIN-019 enforcement: OpenCashSessionHandler checks get_active_by_cashier()
- **Finance BC Infrastructure Layer** (`app/infrastructure/persistence/finance/`):
  - 7 SQLAlchemy Core tables (billing_accounts, payment_requests, payments, refunds, credit_transfers, ledger_entries, cash_sessions)
  - 2 Mappers (billing_account_mapper, cash_session_mapper) with JSON-serialized child collections
  - 2 Repository implementations (SqlAlchemyBillingAccountRepository, SqlAlchemyCashSessionRepository) with optimistic locking
  - Append-only ledger_entries (no update/delete paths)
- Updated `edunova-blueprint/docs/finance/FINANCE_INVARIANT_MATRIX.md` — full IG-002 classification matrix
- `tasks/FIN-004.md` — Task record
- **FIN-004A — Gap Closure**: `ApplyDiscountHandler` now calls `DiscountPolicy.validate_discount()` before invoking aggregate. INV-FIN-047 (discount percentage range) enforced. Validation failure returns `Failure(code="DISCOUNT_POLICY_VIOLATION")` and aborts before aggregate mutation. No domain, API, or database changes. (2026-07-29)
- **IG-003 — Event Consistency Review**: 12 reviews on all 31 events. Verdict: PASS WITH NOTES (8 minor findings). Event model consistent, deterministic, idempotent, cycle-free, duplicate-free, traceable. (2026-07-29)
- **FIN-005 — Verification & Certification**: 12 certification reviews performed. All layers structurally complete (81 files, ruff 0, mypy 0). All 38 BRs, 46 active invariants, 5 state machines, 5 policies implemented and traceable. **Verdict: NOT CERTIFIED** — zero test coverage across all layers. ~160+ tests required before certification. (2026-07-29)
- **FIN-005A — Gap Closure (INV-FIN-026)**: `CashSession.close()` now accepts `variance_threshold` param and emits `CashVarianceExceeded` domain event when `abs(variance) > threshold`. `CloseCashSessionHandler` injects `CashSessionPolicy` and passes threshold. New event registered in `FINANCE_EVENT_CATALOG.md`. All remaining FIN-005 known gaps closed. (2026-07-29)
- **FIN-006A — Production Defect Fix**: Added missing `get()` delegation to `SqlAlchemyBillingAccountRepository` and `SqlAlchemyCashSessionRepository` to satisfy `Repository[T]` ABC contract. Discovered during FIN-006 test suite execution. (2026-07-29)
- **FIN-006 — Comprehensive Test Suite**: 207 tests across all layers — 133 domain, 48 application, 21 infrastructure, 5 integration. Covers all 47 invariants, all 18 command handlers, all 5 query handlers, both repository implementations, 5 end-to-end flows. Mypy clean (87 source files). (2026-07-29)
- **FIN-006B — Derived Balance Production Defect Fix**: `get_derived_balance()` crashed on negative balance (credit > debit). Introduced `Balance` Value Object (signed net position) - Money remains strictly non-negative. `get_derived_balance()` returns `Balance`, `LedgerEntryRecorded.balance_after` typed as `Balance`. 4 regression tests added (zero, positive, negative, large). All 47 invariants covered. Zero known production defects. (2026-07-29)
- `verification/FIN-006_TEST_COVERAGE_REPORT.md` — Full coverage report by layer and feature
- `verification/TEST_TRACEABILITY_MATRIX.md` — Full INV-FIN → Implementation → Test mapping
- `verification/FIN-006B_DEFECT_REPORT.md` — Defect report with root cause, decision, files changed, regression analysis

### Changed
- `app/db/base.py` — Registered finance tables in SQLAlchemy metadata
- `app/domains/finance/value_objects/balance.py` — **New** Balance Value Object
- `app/domains/finance/aggregates/billing_account.py` — `get_derived_balance()` returns `Balance`
- `app/domains/finance/events/ledger_entry_recorded.py` — `balance_after` type to `Balance | None`
- `app/application/finance/handlers.py` — `_d2f()` handles `Balance`
- `PROJECT_STATUS.yaml` — FIN-006B completed; certification status to READY_FOR_CERTIFICATION; known defects = 0; next_tasks updated
- `HANDOFF.md` — FIN-006B added to work packages; current state updated; next tasks updated
- `CHANGELOG.md` — Updated for 7.0.0

---

## [6.0.0] — 2026-07-29

### Added
- Finance BC Domain Layer Implementation (FIN-003) — Full domain layer replacing legacy FIN-000 aggregates
- **12 Value Objects**: Money (DZD, Decimal arithmetic), PaymentRequestStatus (7-state), FeeType, DiscountType, PaymentMethod, BillingAccountStatus (3-state), SessionStatus (6-state), OutstandingStatus (5-state), CreditStatus (4-state), RefundType, CashMovementType, LedgerEntryType
- **7 Domain Exceptions**: InvalidStateTransitionError, InvalidPaymentAllocationError, RefundLimitExceededError, LedgerInvariantViolationError, CashSessionClosedError, OutstandingNegativeError, CreditTransferMismatchError
- **31 Domain Events**: 16 internal (PaymentRequestCreated, PaymentRequestSent, CashSessionOpened, etc.) + 7 integration (LineItemCalculated, OverdueAccountDetected, PaymentRecorded, etc.) + 8 consumed (EnrollmentActivated, StudyContractRequested, LessonConsumed, etc.)
- **2 Aggregates**: BillingAccount (8 child entities: BillingContact, PaymentRequestLineItem, FinancialDiscount, PaymentAllocation, Payment, Refund, CreditTransfer, LedgerEntry) and CashSession (1 child entity: CashMovement)
- **1 Domain Service**: FinanceDomainService (orchestrates cross-entity billing workflows: generate_monthly_billing, handle_enrollment_activated, calculate_pro_rated_amount)
- **5 Active Policies**: BillingPolicy, DiscountPolicy, RefundPolicy, CashSessionPolicy, AuditPolicy (2 deferred: DelinquencyPolicy, CreditPolicy)
- **2 Repository Interfaces**: BillingAccountRepository, CashSessionRepository (ABCs)
- All 47 invariants (INV-FIN-001 through INV-FIN-047) enforced in aggregate methods
- All state machines enforced via `can_transition` guards: PaymentRequest (7 states), CashSession (6 states), BillingAccount (3 states), Outstanding (5 states), Credit (4 states)
- Ledger SSoT pattern: balances derived from immutable LedgerEntry records, never stored
- Main `__init__.py` exports all public symbols

### Changed
- `backend/app/domains/finance/` — Complete rewrite: removed legacy Invoice/StudyContract aggregates, replaced with BillingAccount + CashSession
- `PROJECT_STATUS.yaml` — Finance BC status to FULLY_IMPLEMENTED, FIN-003 completed, next_tasks updated to FIN-004
- `HANDOFF.md` — Finance BC section updated with domain layer completion, FIN-003 added to work packages, next tasks updated
- `CHANGELOG.md` — Updated for 6.0.0

### Compliance
- 47/47 invariants enforced (100% coverage)
- All 5 state machines implemented with transition guards
- Ruff clean (0 errors)
- Mypy clean (68 source files, 0 errors)
- Zero business rules in value objects or exceptions (all in aggregates)
- Zero framework dependencies (pure Python domain model)
- Events follow DomainEvent base class (event_id, occurred_at, aggregate_id)
- 2 policies deferred per blueprint: DelinquencyPolicy, CreditPolicy

### Added
- Teaching BC Domain Layer Implementation (TEACH-003) — 92 domain tests covering Lesson aggregate, LessonStatus/LessonNumber VOs, 9 events, 5-state lifecycle, milestone detection
- Teaching BC Application & Infrastructure (TEACH-004) — 8 commands, 6 queries, 1 DTO (LessonDTO), 14 handlers, 1 SQLAlchemy table, mapper, SqlAlchemyLessonRepository with optimistic locking, 29 application + 19 infrastructure tests
- Teaching BC Verification & Certification (TEACH-005) — Certified 9.85/10, 0 defects found
- `edunova-blueprint/verification/TEACH-005.md` — Full verification report: BR verification, architecture audit, application layer purity check, infrastructure audit, test results
- `edunova-blueprint/governance/TEACHING_SCORECARD.md` — Weighted scoring across 6 dimensions (9.85/10)
- `edunova-blueprint/governance/TEACHING_CERTIFICATION.md` — Final certification with 6 audits

### Changed
- `PROJECT_STATUS.yaml` — Teaching BC status to CERTIFIED, TEACH-003/TEACH-004/TEACH-005 completed, next_tasks updated
- `HANDOFF.md` — Teaching BC section updated to CERTIFIED, work packages table updated, next tasks updated
- `CHANGELOG.md` — Updated for 4.0.0
- `edunova-blueprint/governance/TEACHING_TRACEABILITY_MATRIX.md` — Verification approach updated with TEACH-005 results

### Compliance
- 15/15 BRs verified (100% traceability)
- 140/140 tests passing (92 domain + 29 application + 19 infrastructure)
- Mypy clean (31 source files, 0 errors)
- Ruff clean (0 errors)
- 0 defects found; zero residual defects

## [5.1.0] — 2026-07-28

### Added
- Finance BC Business Discovery (FIN-000) — Complete business discovery
- `edunova-blueprint/docs/finance/FINANCE_BUSINESS_DISCOVERY.md` — 38 BRs, 12 processes, 5 lifecycles, 7 policies, 32 language terms, 10 OQs
- `edunova-blueprint/governance/FINANCE_BOUNDARY_REVIEW.md` — Boundary review, ownership validation, 0 violations
- `edunova-blueprint/governance/FINANCE_PIPELINE.md` — Billing, Cash Session, Outstanding, Study Contract, Credit pipelines
- `edunova-erp/tasks/FIN-000.md` — Task record

### Changed
- `PROJECT_STATUS.yaml` — Finance BC added (DISCOVERY_COMPLETED), FIN-001 in next_tasks
- `HANDOFF.md` — Finance BC discovery noted, next tasks updated
- `edunova-blueprint/CHANGELOG.md` — FIN-000 added
- `CHANGELOG.md` — Updated for 5.1.0

### Compliance
- Zero architecture decisions — business discovery only
- Zero contradictions with any certified Blueprint
- All 38 BRs documented with sources and triggers
- Ownership boundaries clean (0 violations across 5 BCs)

## [5.0.0] — 2026-07-28

### Added
- Attendance BC Verification & Certification (ATT-005) — Certified 100/100
- `edunova-blueprint/verification/ATT-005.md` — Full verification report: 10-dimension verification, 3 defects found and fixed
- `edunova-blueprint/governance/ATTENDANCE_SCORECARD.md` — 20-dimension scoring (100/100)
- `edunova-blueprint/governance/ATTENDANCE_CERTIFICATION.md` — Final certification with 6 audits

### Fixed
- ATT-EVT-02 (AttendanceRecorded): missing `recorded_at` field — added
- ATT-EVT-04 (AttendanceCorrected): missing `corrected_at` field — added
- ATT-EVT-06 (LessonConsumed): missing `consumed_at` field — added
- `edunova-blueprint/governance/ATTENDANCE_TRACEABILITY_MATRIX.md` — BR numbering aligned with ATT-002 frozen spec, StudentPresent event added, event count corrected to 11

### Changed
- `PROJECT_STATUS.yaml` — Attendance BC status to CERTIFIED, ATT-005 completed, next_tasks updated
- `HANDOFF.md` — Attendance BC certified, work packages table updated, next tasks cleaned
- `CHANGELOG.md` — Updated for 5.0.0

### Compliance
- 20/20 BRs verified (100% traceability)
- 149/149 tests passing (105 domain + 30 application + 14 infrastructure)
- Mypy clean (36 source files, 0 errors)
- Ruff clean (0 errors)
- 3 defects found and fixed; zero residual defects

## [4.2.0] — 2026-07-28

### Added
- Attendance BC Application & Infrastructure (ATT-004) — 11 commands, 6 queries, 3 DTOs, 17 handlers, 3 SQLAlchemy tables, mapper, SqlAlchemyAttendanceRepository with optimistic locking, 30 application + 14 infrastructure tests

### Changed
- `PROJECT_STATUS.yaml` — Attendance BC status updated, ATT-004 completed, next_tasks updated to ATT-005
- `HANDOFF.md` — ATT-004 added, work packages updated
- `CHANGELOG.md` — Updated for 4.2.0

## [4.1.0] — 2026-07-28

### Added
- Attendance BC Business Discovery (ATT-000) — Supporting Domain discovery complete
- `edunova-blueprint/docs/attendance/ATTENDANCE_BUSINESS_DISCOVERY.md` — Full business discovery: SessionAttendance aggregate, 1 entity (AttendanceEntry), 4 VOs (AttendanceStatus, AttendanceEntryStatus, LateMinutes, AbsenceReason), 18 BRs (BR-ATT-01 through BR-ATT-18), 9 domain events (5 integration), 5 policies, 3-state lifecycle, cross-domain interaction map
- `edunova-blueprint/governance/ATTENDANCE_BOUNDARY_REVIEW.md` — Boundary analysis: ownership validation, aggregate decision (SessionAttendance vs per-student), entity vs VO decisions, cross-domain contracts, 15 previous open questions resolved
- `edunova-blueprint/governance/ATTENDANCE_PIPELINE.md` — Pipeline specification: 3 states, 3 allowed transitions, 4 forbidden, 3 actors, 7 state invariants, deadline enforcement
- `tasks/ATT-000.md` — Task record with discovery summary

### Changed
- `PROJECT_STATUS.yaml` — Attendance BC updated with expanded discovery data (18 BRs, 9 events, 5 policies, 4 VOs), ATT-000 completed, next_tasks updated with ATT-001
- `HANDOFF.md` — Attendance BC section expanded with full discovery results, work packages table updated, next tasks updated
- `CHANGELOG.md` — Updated for 4.1.0

### Key Decisions
- Aggregate root: SessionAttendance (not per-student attendance)
- Attendance recording actor: Teacher (primary), per ADR-021
- Exception handling: Admission BC, per ADR-021
- Lifecycle: 3 states with no terminal state (PUBLISHED can always enter CORRECTED)
- 15 previous open questions from knowledge base resolved

## [3.5.0] — 2026-07-28

### Added
- Teaching BC Blueprint Stabilization (TEACH-002) — Blueprint FROZEN, implementation-ready
- `edunova-blueprint/docs/teaching/TEACHING_DOMAIN_SPEC.md` — Complete domain specification: 13 sections (domain definition, responsibilities, ubiquitous language (12 terms), aggregate, entities, VOs, 15 BRs, 9 events, 5-state lifecycle, cross-domain, 3 policies, 15 edge cases, 12 architecture decisions)
- `edunova-blueprint/governance/TEACHING_EVENT_CATALOG.md` — 9 events with full metadata: version, type (internal/integration), payload, ordering, idempotency keys, consumer actions
- `edunova-blueprint/governance/TEACHING_POLICY_CATALOG.md` — 3 policies documented with parameters, defaults, validation ranges, cross-domain impact, change impact, effective dating assessment
- `edunova-blueprint/governance/TEACHING_STATE_MACHINE.md` — Certified state machine: state diagram, 6 allowed transitions, 5 forbidden, 7 state invariants, 2 terminal states, 3 actor permissions, transition matrix, milestone detection flow
- `edunova-blueprint/governance/TEACHING_KPI_SPECIFICATION.md` — 12 operational KPIs with formula, unit, target, frequency, drill-down dimensions, alert thresholds, dashboard structure
- `edunova-blueprint/governance/TEACHING_LEGACY_MIGRATION_PLAN.md` — Full migration: architecture comparison, component disposition (reusable/removable/new), 4-phase strategy (Scaffold → Wire Domain → Remove Legacy → Integration), file-by-file migration, risk assessment
- `edunova-erp/tasks/TEACH-002.md` — Task record with blueprint freeze summary

### Changed
- `PROJECT_STATUS.yaml` — Teaching status to BLUEPRINT_FROZEN, blueprint deliverables documented, TEACH-002 completed, next_tasks updated to TEACH-003
- `HANDOFF.md` — Teaching BC section updated to Blueprint Frozen, work packages table updated, next tasks updated, governance docs listed
- `CHANGELOG.md` — Updated for 3.5.0

### Blueprint Freeze
- Business Rules: FROZEN (15 rules)
- Aggregate: FROZEN (Lesson, flat standalone)
- Entities: FROZEN (none — TeacherNote = scalar field)
- Value Objects: FROZEN (LessonStatus, LessonNumber)
- Domain Events: FROZEN (9 events, 3 integration)
- Policies: FROZEN (3 config parameters)
- Lifecycle: FROZEN (5 states, 6 transitions, 5 forbidden)
- Cross-domain: FROZEN (reads Group BC; emits to Assessment BC)
- KPIs: SPECIFIED (12 operational KPIs)

### Migration Strategy (Legacy → Blueprint)
- TeachingProgress → Lesson (aggregate refactor)
- Level/Unit/LessonProgress entities → removed (completion is query-derived)
- CurriculumProgress, Homework, LearningOutcome → removed (out of scope)
- TeachingDomainService → removed (operations on Lesson aggregate)
- 12 legacy events → 9 blueprint events
- 4 legacy VOs → 2 blueprint VOs
- 2 legacy policies → 3 blueprint policies

## [3.4.0] — 2026-07-28

### Added
- Teaching BC Architectural Review (TEACH-001) — Architecture CERTIFIED across all 9 reviews
- `edunova-blueprint/docs/teaching/TEACHING_ARCHITECTURE_REVIEW.md` — 9-review architecture audit: Ubiquitous Language (12 terms), Aggregate Boundary (Lesson sole AR), Lifecycle (5 states, 6 transitions), Value Objects (2), Domain Events (9), Policies (3), Ownership, Cross-Domain Integration, Existing Code Refactoring Plan
- `edunova-blueprint/governance/TEACHING_TRACEABILITY_MATRIX.md` — 100% traceability: 15 BRs → 3 policies → 1 aggregate → 2 VOs → 9 events
- `edunova-erp/tasks/TEACH-001.md` — Task record with architecture certification summary

### Changed
- `PROJECT_STATUS.yaml` — Teaching status to ARCHITECTURE_REVIEW_COMPLETED, existing code refactoring plan documented, next_tasks updated to TEACH-002
- `HANDOFF.md` — TEACH-001 architecture review noted, work packages table updated, next tasks updated
- `CHANGELOG.md` — Updated for 3.4.0

### Architecture Decisions
- Single aggregate: Lesson (flat, no child entities) — simplest design that enforces all 15 BRs
- Level/unit completion is query-derived — Teaching does not track hierarchy
- Per-student progress is out of scope — CurriculumProgress, Homework, LearningOutcome removed from Teaching BC
- Existing code refactored in TEACH-002 — frozen blueprint defines target; implementation task executes migration
- 12 architecture decisions documented and frozen

### Compliance
- Zero implementation — architecture review only
- 100% consistent with Foundation patterns (single aggregate, state machine, event-driven cross-domain)
- Zero Foundation contradictions found
- All 15 BRs traceable to architecture components
- 4 existing code entities removed from scope (LevelProgress, UnitProgress, CurriculumProgress, Homework, LearningOutcome, TeachingDomainService)

## [3.3.0] — 2026-07-28

### Added
- Teaching & Attendance Business Discovery (TEACH-000) — Two Bounded Contexts recommended
- `edunova-blueprint/docs/teaching/TEACHING_BUSINESS_DISCOVERY.md` — Full business discovery: Teaching BC (Core, 1 aggregate: Lesson, 5-state lifecycle, 15 BRs, 9 events, 3 policies) + Attendance BC (Supporting, 1 aggregate: SessionAttendance, 1 entity: AttendanceEntry, 3-state lifecycle, 11 BRs, 7 events, 3 policies)
- `edunova-blueprint/governance/TEACHING_BOUNDARY_REVIEW.md` — Boundary analysis: two BCs vs monolithic Operations BC (rejected)
- `edunova-blueprint/governance/TEACHING_PIPELINE.md` — Pipeline definitions for Teaching BC (TEACH-001→004) and Attendance BC (TEACH-005→008), event flow, integration points
- `edunova-erp/tasks/TEACH-000.md` — Task record with discovery summary

### Changed
- `PROJECT_STATUS.yaml` — Added teaching and attendance domain sections (DISCOVERY_COMPLETED), next_tasks updated
- `HANDOFF.md` — Teaching & Attendance sections added, work packages table updated, next tasks updated
- `CHANGELOG.md` — Updated for 3.3.0

### Decision
- **Teaching BC and Attendance BC are two separate Bounded Contexts** based on different lifecycle, aggregate, invariants, transaction boundaries, cross-domain consumers, and change frequency
- **Event choreography** (not orchestration) between Teaching and Attendance
- Teaching BC (Core Domain) built first; Attendance BC depends on Lesson reference

## [3.2.0] — 2026-07-28

### Added
- Assessment BC Verification & Certification (ASM-005) — CERTIFIED (9.70/10)
- `edunova-blueprint/verification/ASM-005.md` — Full verification report
- `ASSESSMENT_SCORECARD.md` — Weighted scoring across 7 dimensions (9.70/10)
- `ASSESSMENT_CERTIFICATION.md` — Final certification with 6 audits
- `ASSESSMENT_TRACEABILITY_MATRIX.md` — End-to-end BR→implementation→test mapping

### Fixed
- `Assessment.start()` now checks source state is SCHEDULED (previously allowed from COMPLETED)
- `Assessment.reopen()` now checks source state is COMPLETED (previously allowed from SCHEDULED)
- `assessment_note_table` missing `created_at` column — added with `DateTime(timezone=True)`
- `note_to_row()` / `row_to_note()` mapper missing `created_at` field — fixed

### Changed
- `PROJECT_STATUS.yaml` — Assessment BC status to CERTIFIED, ASM-004/ASM-005 completed, project updated
- `HANDOFF.md` — Assessment BC certified, work packages table updated, next tasks cleaned
- `CHANGELOG.md` — Updated for 3.2.0

### Compliance
- 26/26 BRs verified (100% traceability)
- 129/129 tests passing (86 domain + 27 application + 16 infrastructure)
- Mypy clean (75 core source files, 0 errors)
- Ruff clean (5 pre-existing convention warnings only — DTZ005, TRY004)
- 4 defects found and fixed; zero residual defects

## [3.1.0] — 2026-07-27

### Added
- Assessment BC Application Layer — 8 commands, 6 queries, 3 DTOs, 14 handlers
- Assessment BC Infrastructure Layer — 4 SQLAlchemy Core tables (assessments, assessment_results, skill_results, assessment_notes), mapper, SqlAlchemyAssessmentRepository with optimistic locking
- `app/application/assessment/` — CQRS commands/queries/DTOs/handlers following Enrollment/Group patterns
- `app/infrastructure/persistence/assessment/` — SQLAlchemy Core tables, mapper, repository with child entity persistence (results, skill results, notes)
- `tests/application/assessment/test_assessment_application.py` — 20 application tests (InMemory repo pattern)
- `tests/infrastructure/assessment/conftest.py` — SQLite in-memory fixtures
- `tests/infrastructure/assessment/test_repository.py` — 18 infrastructure tests

### Changed
- `app/application/__init__.py` — Added Assessment BC imports and exports
- `PROJECT_STATUS.yaml` — Assessment status to DOMAIN_LAYER_COMPLETED, ASM-003 completed, next_tasks updated to ASM-004
- `HANDOFF.md` — Assessment BC section updated to Domain Layer Completed, work packages table added ASM-003, next tasks updated, architecture diagram extended
- `CHANGELOG.md` — Updated for 3.1.0

### Compliance
- Application layer contains zero business logic (pure orchestration)
- Infrastructure follows Data Mapper pattern with SQLAlchemy 2.0+ Core tables
- All handlers return `Result[T, Failure]` — no exceptions leak
- Events published after `UnitOfWork.commit()` only
- Ruff clean, mypy clean, all tests passing

## [3.0.0] — 2026-07-27

### Added
- Assessment BC Blueprint Stabilization (ASM-002) — Blueprint FROZEN, implementation-ready
- `docs/assessment/ASSESSMENT_DOMAIN_SPEC.md` — Complete domain specification: 26 business rules, aggregate boundary, 3 entities, 6 VOs, lifecycle, 10 events, 3 owned + 2 consumed policies, 14 cross-domain interactions, 12 edge cases, future evolution roadmap
- `governance/ASSESSMENT_EVENT_CATALOG.md` — Full event metadata for all 10 events: version, type (internal/integration), idempotency keys, ordering requirements, payload definitions, consumer mapping
- `governance/ASSESSMENT_POLICY_CATALOG.md` — 5 policies documented with parameters, defaults, validation ranges, cross-domain impact, effective dating assessment
- `governance/ASSESSMENT_STATE_MACHINE.md` — Certified state machine: state diagram, 6 allowed transitions, 5 forbidden, 5 state invariants, 3 actor permissions, transition matrix, assessment-type-specific lifecycle flows
- `governance/ASSESSMENT_KPI_SPECIFICATION.md` — 12 operational KPIs with formula, target, frequency, drill-down dimensions, alert thresholds, dashboard structure (student/group/program views)
- `tasks/ASM-002.md` — Task record with blueprint freeze summary

### Changed
- `PROJECT_STATUS.yaml` — Assessment BC status to BLUEPRINT_FROZEN, next_tasks updated to ASM-003
- `HANDOFF.md` — Assessment BC section updated to Blueprint Frozen, work packages table added ASM-002, next tasks updated
- `CHANGELOG.md` — Updated for 3.0.0

### Blueprint Freeze
- Business Rules: FROZEN (26 rules)
- Architecture: FROZEN (1 aggregate, 3 entities, 6 VOs)
- Events: FROZEN (10 events, 6 cross-domain)
- Policies: FROZEN (3 owned config + 2 consumed ABCs)
- Lifecycle: FROZEN (4 states, 6 transitions)
- Cross-domain interactions: FROZEN (14 interactions)
- Ubiquitous Language: FROZEN (17 terms)
- KPIs: SPECIFIED (12 operational KPIs)

## [2.9.0] — 2026-07-27

### Added
- Assessment BC Architectural Review (ASM-001) — Architecture CERTIFIED across all 9 reviews
- `docs/assessment/ASSESSMENT_ARCHITECTURE_REVIEW.md` — 9-review architecture audit: Ubiquitous Language (17 terms), Aggregate Boundary, Lifecycle (6 transitions), Value Objects (6), Domain Events (10), Policies (3 owned + 2 consumed), Ownership, Cross-Domain Integration, Aggregate Design for 6 Assessment Types
- `governance/ASSESSMENT_TRACEABILITY_MATRIX.md` — 100% traceability: 26 BRs → 5 policies → 1 aggregate → 3 entities → 6 VOs → 10 events → 14 cross-domain interactions
- `tasks/ASM-001.md` — Task record with 12 architecture decisions documented

### Changed
- `PROJECT_STATUS.yaml` — Assessment BC status to ARCHITECTURE_REVIEW_COMPLETED, ASM-001 completed, next_tasks updated to ASM-002
- `HANDOFF.md` — Assessment BC section updated to reflect architecture certification, work packages table added ASM-001, next tasks updated
- `CHANGELOG.md` — Updated for 2.9.0

### Architecture Decisions
- Single aggregate (Assessment) for all 6 assessment types with policy-driven variation
- AssessmentResult is Entity (identity for targeted pre-publication updates)
- SkillResult is Entity (per-skill identity for independent recording)
- Score is Decimal (precision for grade boundary calculations)
- Grade includes `is_passing()` method (self-encapsulated pass/fail mapping)
- No Domain Service required (promotion/placement is single-aggregate scope)
- Owned policies are config parameters (simpler than ABCs)
- `PromotionApproved`/`GraduationApproved`/`PlacementDetermined` are events-as-commands
- Post-publication action is application-layer concern (aggregate publishes; handler decides)

### Compliance
- Zero implementation — architecture review only
- 100% consistent with Foundation patterns (single aggregate, state machine, event-driven cross-domain)
- Zero Foundation contradictions found
- All 26 BRs traceable to architecture components
- No ownership conflicts with existing Program, Admission, Group, or Enrollment BCs

## [2.8.0] — 2026-07-27

### Added
- Assessment BC Business Discovery (ASM-000) — Core Domain discovery complete
- `docs/assessment/ASSESSMENT_BUSINESS_DISCOVERY.md` — Full business discovery with aggregate, entities, value objects, 26 business rules, 13 business decisions, 6 assessment types, grading/scoring model
- `governance/ASSESSMENT_BOUNDARY_REVIEW.md` — Boundary analysis, domain classification (Core Domain), entity vs VO decisions, responsibility split, cross-domain interaction map
- `governance/ASSESSMENT_PIPELINE.md` — 4-state pipeline (SCHEDULED → IN_PROGRESS → COMPLETED → PUBLISHED), transition tables, per-assessment-type flow diagrams, policies
- `tasks/ASM-000.md` — Task record with discovery summary and successor task plan

### Changed
- `PROJECT_STATUS.yaml` — Assessment BC added (BUSINESS_DISCOVERY_COMPLETED), ASM-000 in completed tasks, ASM-001 in next_tasks
- `HANDOFF.md` — Assessment BC section added, work packages table updated, "What Exists" section expanded, next tasks updated

### Compliance
- Zero implementation — business discovery only
- Consistent with Foundation patterns (single aggregate, 4-state lifecycle, event-driven cross-domain)
- No overlap with existing Program, Admission, Group, or Enrollment BCs
- Assessment consumes Program BC policies (PromotionPolicy, PlacementPolicy) without duplication

## [2.7.0] — 2026-07-27

### Added
- Enrollment BC Full Implementation (ENR-001) — Domain, Application, and Infrastructure layers
- `app/domains/enrollment/value_objects/` — EnrollmentStatus (8-state state machine: PENDING, ACTIVE, PROMOTED, TRANSFERRED, WITHDRAWN, FAILED, CANCELLED, COMPLETED; 6 terminal states)
- `app/domains/enrollment/entities/enrollment.py` — Enrollment aggregate root with `.create()` factory, lifecycle (activate, promote, transfer, withdraw, fail, cancel, complete), StudyContractRequested event on activation, promote/transfer/fail emit terminal events
- `app/domains/enrollment/events/` — 9 Domain Events: EnrollmentCreated, EnrollmentActivated, EnrollmentWithdrawn, EnrollmentTransferred, EnrollmentPromoted, EnrollmentFailed, EnrollmentCancelled, EnrollmentCompleted, StudyContractRequested
- `app/domains/enrollment/exceptions/` — InvalidEnrollmentStateError
- `app/domains/enrollment/repositories/` — EnrollmentRepository ABC with 7 methods
- `app/application/enrollment/` — 8 commands, 4 queries, 1 DTO, 12 handlers
- `app/infrastructure/persistence/enrollment/` — 1 SQLAlchemy Core table, mapper, SqlAlchemyEnrollmentRepository with optimistic locking
- `tests/domains/enrollment/test_enrollment_domain.py` — Domain tests
- `tests/application/enrollment/test_enrollment_application.py` — Application tests (InMemory repo)
- `tests/infrastructure/enrollment/conftest.py` — SQLite in-memory fixtures
- `tests/infrastructure/enrollment/test_repository.py` — Infrastructure tests

### Changed
- `app/application/__init__.py` — Added Enrollment BC imports and exports
- `PROJECT_STATUS.yaml` — Enrollment BC added (FULLY_IMPLEMENTED), next_tasks updated
- `HANDOFF.md` — Enrollment BC section added, architecture diagram expanded, How to Run updated
- `CHANGELOG.md` — Updated for 2.7.0

### Compliance
- BR-1 through BR-11 implemented as domain rules in Enrollment aggregate
- All mutations validate invariants via state machine, record events, increment version
- Zero business rules in application layer
- Ruff clean, mypy clean, all tests passing

## [2.6.0] — 2026-07-27

### Added
- Group BC Full Implementation (GROUP-002) — Domain, Application, and Infrastructure layers
- `app/domains/group/value_objects/` — GroupStatus (5-state state machine: PLANNED, ACTIVE, INACTIVE, CLOSED, CANCELLED)
- `app/domains/group/entities/` — 4 entities: TeacherAssignment (from_lesson-based), ScheduleAssignment, TuitionHistoryEntry, CapacityHistoryEntry
- `app/domains/group/entities/group.py` — Group aggregate root with `.create()` factory, lifecycle methods (activate, deactivate, close, cancel), name editing, teacher/schedule assignment, tuition/capacity adjustment, merge recommendation
- `app/domains/group/events/` — 9 Domain Events: GroupCreated, GroupActivated, GroupClosed, GroupNameEdited, TeacherAssigned, ScheduleAssigned, TuitionAdjusted, CapacityAdjusted, MergeRecommended
- `app/domains/group/exceptions/` — InvalidGroupStateError
- `app/domains/group/repositories/` — GroupRepository ABC with 7 query methods
- `app/application/group/` — 11 commands, 3 queries, 5 DTOs, 14 handlers
- `app/infrastructure/persistence/group/` — 5 SQLAlchemy Core tables, mapper, SqlAlchemyGroupRepository with optimistic locking
- `tests/domains/group/test_group_domain.py` — 70 exhaustive domain tests
- `tests/application/group/test_group_application.py` — 33 application tests (InMemory repo)
- `tests/infrastructure/group/conftest.py` — SQLite in-memory fixtures
- `tests/infrastructure/group/test_repository.py` — 17 infrastructure tests
- Version tracking fix: `_base_version` added to `AggregateRoot` for correct multi-mutation optimistic locking

### Changed
- `app/application/__init__.py` — Added Group BC imports and exports
- `PROJECT_STATUS.yaml` — Group BC added (FULLY_IMPLEMENTED), Admission status updated, next_tasks updated
- `HANDOFF.md` — Group BC section added, architecture diagram expanded, How to Run updated
- `CHANGELOG.md` — Updated for 2.6.0

### Compliance
- BR-1 through BR-14 implemented as domain rules in Group aggregate
- All mutations validate invariants, record events, increment version
- Zero business rules in application layer
- Ruff clean, mypy clean, 120/120 tests passing

## [2.5.0] — 2026-07-27

### Added
- Admission BC Application & Infrastructure Implementation (ADM-004)
- `app/application/admission/` — 12 commands, 3 queries, 5 DTOs, 15 handlers following Application Kernel patterns
- `app/infrastructure/persistence/admission/` — 3 SQLAlchemy tables, mapper, SqlAlchemyAdmissionRepository, UnitOfWork integration
- `tests/application/admission/test_admission_application.py` — 33 application tests (InMemory repo pattern)
- `tests/infrastructure/admission/conftest.py` — SQLite fixtures (overrides root PostgreSQL conftest)
- `tests/infrastructure/admission/test_repository.py` — 14 infrastructure tests

### Changed
- `app/application/__init__.py` — Updated to export Admission application types
- `app/domains/admission/repositories/` — `AdmissionRepository` ABC extended with `list_all()`
- `PROJECT_STATUS.yaml` — Admission status to FULLY_IMPLEMENTED, ADM-004 completed
- `HANDOFF.md` — ADM-004 added, architecture expanded
- `CHANGELOG.md` — Updated for 2.5.0

### Fixed
- Version tracking: `_base_version` added to `AggregateRoot` to correctly handle multiple in-memory mutations between load and update (applied to both Admission and Program repositories)
- Admission infra test `test_update_with_notes` now correctly passes with multi-mutation optimistic locking

### Compliance
- Application layer contains zero business logic (pure orchestration)
- Infrastructure follows Data Mapper pattern with SQLAlchemy 2.0+ Core tables
- Ruff clean, mypy clean, 152/152 Admission tests passing

## [2.4.0] — 2026-07-27

### Added
- Admission BC Domain Implementation (ADM-003) — Complete domain layer
- `app/domains/admission/value_objects/` — 6 Value Objects: PhoneNumber (self-cleaning), GuardianInformation, DesiredProgram, DesiredLevel, PreferredSchedule, AdmissionStatus (9-state state machine, 16 allowed + 27 forbidden transitions)
- `app/domains/admission/entities/` — 4 Entities: Person, Guardian, ContactAttempt, AdmissionNote
- `app/domains/admission/entities/admission_request.py` — AdmissionRequest aggregate root with `.create()` factory, 10 lifecycle methods (queue, schedule_contact, record_contact, confirm, defer, decline, cancel, requeue, reschedule, request_enrollment), guards, invariant checks, version increment, event recording
- `app/domains/admission/events/` — 10 Domain Events following DomainEvent base class: InquiryReceived, PreliminaryRegistrationCreated, AdmissionPipelineEntered, RecommendationGenerated, ParentContactScheduled, ParentContacted, RegistrationConfirmed, RegistrationDeferred, RegistrationCancelled, EnrollmentRequested
- `app/domains/admission/exceptions/` — InvalidAdmissionStateError extending InvariantViolation
- `app/domains/admission/repositories/` — AdmissionRepository ABC with 6 query methods
- `app/domains/admission/__init__.py` — Public API exports
- `tests/domains/admission/test_admission_domain.py` — 105 exhaustive domain tests covering all VOs, entities, aggregate lifecycle, all 16 state transitions, all 10 events, version increments, and invalid transition guards

### Changed
- `PROJECT_STATUS.yaml` — Admission status to DOMAIN_IMPLEMENTED, ADM-003 completed, tests 105/105
- `HANDOFF.md` — ADM-003 added, What Exists updated, Next Tasks updated for infrastructure/application
- `CHANGELOG.md` — Updated for 2.4.0

### Compliance
- Blueprint compliance: 100% — all states, transitions, events from ADM-002 blueprint implemented
- All 16 allowed transitions enforced by AdmissionStatus.can_transition_to()
- All 10 domain events extend DomainEvent with aggregate_id, event_id, occurred_at
- Every mutation records events, increments version, guards invariants
- Ruff clean, mypy clean, 105/105 tests passing

## [2.3.0] — 2026-07-26

### Added
- Admission BC Blueprint Stabilization (ADM-002) — Blueprint frozen, ready for implementation
- `docs/admission/ADMISSION_DOMAIN_SPEC.md` — 18-section formal domain specification (purpose, responsibilities, ubiquitous language, aggregate, entities, VOs, policies, events, lifecycle, state machine, cross-domain, recommendation model, BRs, invariants, examples, edge cases, future evolution)
- `governance/ADMISSION_EVENT_CATALOG.md` — 10 events with complete metadata (version 1, idempotency keys, ordering requirements)
- `governance/ADMISSION_POLICY_CATALOG.md` — 5 policies formalized with defaults, min, max, scope, restart requirements, effective dating assessment
- `governance/ADMISSION_STATE_MACHINE.md` — 16 allowed + 27 forbidden transitions, state invariants, actor permissions
- `governance/ADMISSION_KPI_SPECIFICATION.md` — 10 KPIs with formula, unit, frequency, target, drill-down dimensions
- `tasks/ADM-002.md` — Task record

### Changed
- `PROJECT_STATUS.yaml` — Admission status to BLUEPRINT_STABILIZED
- `HANDOFF.md` — ADM-002 added, next tasks updated
- `CHANGELOG.md` — Updated for 2.3.0

### Compliance
- BR-101 through BR-109 formalized (purpose, trigger, invariant, failure case, policy, event, tests)
- 9 INV invariants defined
- State machine: 16 allowed transitions, 27 explicitly forbidden
- Traceability: 100% BR→Policy→Aggregate→Event→Tests
- Zero open questions

## [2.2.0] — 2026-07-26

### Added
- Admission BC Architectural Review (ADM-001) — All 9 reviews CERTIFIED
- `docs/admission/ADMISSION_ARCHITECTURE_REVIEW.md` — 9-review architecture certification (language, aggregate, lifecycle, VOs, events, policies, ownership, recommendations, traceability)
- `docs/admission/ADMISSION_LANGUAGE_DICTIONARY.md` — 12 certified ubiquitous language terms with definitions and language rules
- `governance/ADMISSION_EVENT_MATRIX.md` — 10 domain events with producer, consumer, payload, business meaning
- `governance/ADMISSION_POLICY_REVIEW.md` — 5 policies classified, parameterized, with implementation strategy

### Changed
- `PROJECT_STATUS.yaml` — Admission status to ARCHITECTURE_REVIEW_COMPLETE
- `HANDOFF.md` — ADM-001 added, next tasks updated
- `CHANGELOG.md` — Updated for 2.2.0

### Decisions
- Person is Entity (not VO) — has identity independent of AdmissionRequest
- RecommendationService is a Domain Service (cross-aggregate analysis)
- All 5 policies are configuration parameters (not polymorphic ABCs)
- No Effective Dating required for any Admission policy
- `EnrollmentRequested` is event-as-command for clean BC handoff

## [2.1.0] — 2026-07-26

### Added
- Admission BC Business Discovery (ADM-000) — Complete admission journey modeled
- `docs/admission/ADMISSION_BUSINESS_DISCOVERY.md` — Full business discovery with 8-stage journey, aggregate, entities, VOs, events, policies, BRs
- `governance/ADMISSION_BOUNDARY_REVIEW.md` — Boundary analysis, entity/VO decisions, cross-domain interactions, consistency with Reference Domain
- `governance/ADMISSION_PIPELINE.md` — Formal pipeline definition with 9 states, transition rules, policies, demand recommendations, audit trail
- `tasks/ADM-000.md` — Task record

### Changed
- `PROJECT_STATUS.yaml` — New admission domain section, next tasks updated
- `HANDOFF.md` — Admission BC discovery noted
- `CHANGELOG.md` — Updated for 2.1.0

### Compliance
- Aggregate identified: AdmissionRequest
- Pipeline states: 9 states with full transition rules
- Zero open questions
- Following Reference Domain (Program BC) patterns

## [2.0.0] — 2026-07-26

### Added
- Final Certification (DWP-PROGRAM-007) — Program BC certified as **EduNova Reference Domain v1.0**
- `governance/PROGRAM_CERTIFICATION.md` — 6-audit certification with scorecard (9.85/10)
- `governance/REFERENCE_DOMAIN_GUIDE.md` — Complete implementation patterns guide for future domains
- `reference/program/README.md` — Reference domain overview and quick links
- `reference/program/ARCHITECTURE.md` — Layer architecture diagrams and data flow
- `reference/program/IMPLEMENTATION_CHECKLIST.md` — Step-by-step implementation checklist for new domains

### Changed
- `PROJECT_STATUS.yaml` — First reference domain certified
- `HANDOFF.md` — Updated for Reference Domain status
- `CHANGELOG.md` — Updated for 2.0.0 release

### Compliance
- Audits 1–6: All PASS
- Scorecard: 9.85/10 (≥ 9.8 threshold met)
- Blueprint compliance: 100%
- Zero critical findings, zero major findings
- Ready for Group BC reuse

## [1.3.0] — 2026-07-26

### Added
- Verification & Engineering Audit (DWP-PROGRAM-006) — Certified 9.85/10
- `verification/DWP-PROGRAM-006.md` — Full verification report with layer audits, business rules coverage, ownership validation
- `governance/PROGRAM_SCORECARD.md` — Weighted scoring across 7 dimensions (99.0/100)
- `governance/PROGRAM_TRACEABILITY_MATRIX.md` — End-to-end mapping: concept → BR → VO → entity → event → repository → handler → test
- 17 infrastructure repository tests

### Changed
- 7 defects fixed across domain (3), application (3), and infrastructure (1) layers
- Status guards on `remove_level`, `assign_book_package_to_level`, `assign_assessment_plan_to_level` changed from `!= ACTIVE` to `== ARCHIVED`
- `activate()` now requires at least one Level
- Application handlers use `repo.next_id()` instead of `uuid4()`
- `CreateProgramHandler` checks `exists_by_code()` to prevent duplicate Program codes
- `SqlAlchemyProgramRepository.exists(**filters)` properly implemented (was stub returning `False`)
- All test files updated for new lifecycle preconditions
- `PROJECT_STATUS.yaml`, `HANDOFF.md`, `CHANGELOG.md` updated

### Compliance
- Blueprint compliance: 100% (all BRs covered)
- Scorecard: 9.85/10 — certification threshold met
- All 100 tests passing (47 domain + 36 application + 17 infrastructure)
- Ruff clean, mypy clean

## [1.2.0] — 2026-07-26

### Added
- Infrastructure Architecture Review (DWP-PROGRAM-005A)
- `governance/PROGRAM_INFRASTRUCTURE_ARCHITECTURE.md` — Full infrastructure architecture with SQLAlchemy mapping, transaction strategy, optimistic locking, event flow
- `governance/PERSISTENCE_GUIDELINES.md` — Reference persistence standards for all future domains
- Data Mapper pattern chosen over Active Record
- Eager aggregate loading strategy defined
- Version increment noted as required domain change for DWP-PROGRAM-005

## [1.1.0] — 2026-07-26

### Added
- Application Layer for Program BC: 8 commands, 4 queries, 2 DTOs
- 12 handlers (8 command + 4 query) following Application Kernel patterns
- `CreateProgramHandler`, `ActivateProgramHandler`, `ArchiveProgramHandler`, `RestoreProgramHandler`
- `AddLevelHandler`, `RemoveLevelHandler`, `AssignBookPackageHandler`, `AssignAssessmentPlanHandler`
- `GetProgramByIdHandler`, `ListProgramsHandler`, `ListActiveProgramsHandler`, `GetProgramLevelsHandler`
- 36 application tests covering success paths, not-found, validation errors, domain errors, and event publishing
- `governance/PROGRAM_APPLICATION_REVIEW.md` — Application layer certification

### Changed
- `app/application/__init__.py` updated to export all Program application classes
- `PROJECT_STATUS.yaml`, `HANDOFF.md`, `CHANGELOG.md` updated

### Compliance
- Zero business rules in application layer (all delegated to domain)
- All handlers return `Result[T, Failure]` — no exceptions leak
- Events published after `UnitOfWork.commit()` only
- Application Kernel certified for use

## [1.0.0] — 2026-07-26

### Added
- Program aggregate root with full lifecycle (DRAFT, ACTIVE, ARCHIVED)
- Level entity managed by Program aggregate
- BookPackage and AssessmentPlan entities
- Value Objects: ProgramCode, LevelCode, BookPrice, ProgramStatus
- 7 domain events: ProgramCreated, ProgramArchived, ProgramRestored, LevelCreated, LevelRemoved, BookPackageAssigned, AssessmentPlanAssigned
- ProgramRepository ABC with 7 query methods
- PromotionPolicy and PlacementPolicy ABCs
- 47 domain tests covering all invariants, events, and lifecycle transitions

### Changed
- Aggregate Integrity Review completed — Program certified as Golden Reference
- Established GOLDEN_AGGREGATE_GUIDELINES.md for future domain implementations

### Fixed
- `Program.activate()` is now no-op when already ACTIVE (not an error)
- `Program.add_level()` now allows DRAFT status (configure-before-activate workflow)
- All `Level`/`BookPackage`/`AssessmentPlan` constructors pass `id` parameter for Entity[UUID] compliance

### Governance
- `governance/PROGRAM_AGGREGATE_INTEGRITY_REVIEW.md` — Formal integrity review report
- `governance/GOLDEN_AGGREGATE_GUIDELINES.md` — Reference implementation standards
- `tasks/DWP-PROGRAM-003A.md` — Task record

### Notes
- Root conftest.py has autouse DB fixture; domain tests require `--noconftest`
- Program is the first implemented domain and the Golden Reference for all future aggregates

