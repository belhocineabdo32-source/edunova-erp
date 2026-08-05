# BCMP-008R — Independent Certification Review: Finance Domain Modernization

| | |
|---|---|
| **Sprint** | BCMP-008R (Independent Certification Review — READ-ONLY) |
| **Business Context** | Finance (Accounts Receivable) |
| **Governance** | ADR-035 (APPROVED — FROZEN); BCMP-PC-001 (APPROVED); BCMP Execution Standard |
| **Repository** | `~/OneDrive/Desktop/EduNova/edunova-erp` |
| **Branch** | `chore/tech-003-repository-hygiene` (HEAD `862daf0`, working tree uncommitted — stage-7 pending) |
| **Reviewed object** | BCMP-008 working tree (implementation report read as assertion list only) |
| **Evidence boundary** | Live repository + live PostgreSQL (dev `edunova` + throwaway `edunova_review_r`) + live OpenAPI + alembic + git + runtime + tests. Reports never used as proof. |
| **Date** | 2026-08-05 |
| **Verdict** | **PASS WITH FINDINGS** (F-1 LOW, documentation) → **BCMP-008A RECOMMENDED** |

---

## 1. Executive Summary

BCMP-008R re-verified the Finance Domain Modernization **from live
evidence only**. The implementation report was treated as an assertion
list; every claim was re-derived from the live source, the live
PostgreSQL server (dev DB `edunova` at head + a freshly created and
**dropped** throwaway DB `edunova_review_r`), live `app.openapi()`,
alembic, git, two fresh full-suite runs, and a live-PG runtime smoke
executed through the **real application classes** (aggregates,
repositories, handlers) — not fixtures.

**What passed (evidence-backed):** the full runtime trace
(10 endpoints → 7 ratified permissions → ICurrentUser/get_current_tenant
→ validators → handlers → tenant-scoped version-guarded commit-free
repositories → SessionUnitOfWork → aggregates) is ADR-035-conformant end
to end, with zero legacy imports and single-writer discipline (finance
writes only its 3 tables; the only cross-BC touch is the read-only
Enrollment reference probe). The additive migration `c9d4e5f6a7b8`
reproduces ADR-035 §8 exactly on throwaway PG: pre-state verified
(9 columns, 3 live enums, 0 island tables), upgrade (tenant_id +
version + backfill `school_id → tenant_id` + 3 tenant indexes),
downgrade (exact inverse, data preserved), idempotent re-upgrade;
single head preserved; dev DB at head with 0 rows. Lifecycle, 6-event
catalog (tenant_id mandatory, post-commit, ContractActivated
catalog-only), vocabulary freeze, cross-BC reference contract, and
authorization family (no `finance.*.delete`) all confirmed. Gates
re-ran green from live: **pytest 2,020/0**, ruff app clean + **0
finance errors** (tests = frozen 11-site baseline), **mypy 540 files**,
compileall, configure_mappers, **OpenAPI 83 paths / 113 methods** (8
unique finance paths = 10 endpoints, 0 `/billing`), alembic single head
`c9d4e5f6a7b8` current==head. Test arithmetic verified exact:
**2,020 = 2,204 − 225 − 46 − 9 + 92 + 4**. Live-PG smoke through real
code: insert/read/ConflictError/tenant isolation/partial→PAID/
overpayment/version-increment all PASS (16/16; one initial harness
miscount corrected — two payments ⇒ version 3, not 2). Handler-level
smoke on real PG: create, duplicate-409, validator parity 404 (missing +
cross-tenant), negative-total 400, payment-guarded cancel 409, unpaid
cancel → CANCELLED terminal, re-cancel 409, bad method 400 — all PASS.
FK chain and one-contract-per-enrollment unique constraint live-verified
as DB-enforced.

**Findings (1, evidence-backed):**
- **F-1 (LOW, documentation)** — implementation report §2.1 claims
  "HEAD live PG: 7 island tables present … with 0 rows", contradicting
  ADR-035 §1 / Discovery M-4 ("…of which ZERO exist in live
  PostgreSQL") and the verified live PG (0 island tables, and the
  migration performs no drops — the tables could never have existed at
  HEAD). The shipped artifact is correct; the assertion list is wrong.

**INFO (operational, non-blocking):**
- **INFO-1** — dev DB `edunova` has **0 `finance.*` permission rows** in
  `identity_role_permissions` (60 rows / 11 families). The seed script
  contains the family (idempotent; super_admin + School Admin). Note:
  `assessment.*` and `admission.*` (BCMP-006/007) are equally absent —
  the dev DB has not been re-seeded since the BCMP-005 era. Pre-existing
  program pattern, not a BCMP-008 regression; runtime coverage proven by
  the API suite (permission codes provisioned in-test).
- **INFO-2** — ADR-035 §13 ratifies "220 island tests" while the
  implementation retired **225** (136 domain + 61 application + 23
  infrastructure + 5 integration). The ADR's "exact N measured at
  implementation" clause covers the delta; the final arithmetic uses the
  measured 225 and is exact.
- **INFO-3** — the review itself was strictly read-only: the dev DB was
  untouched (verified at start and end: head `c9d4e5f6a7b8`, 0 rows in
  the 3 finance tables); all review artifacts (throwaway DB, temp ini)
  were dropped; no commits, no fixes.

**Verdict: PASS WITH FINDINGS.** BCMP-008 is recommended **NOT
certified until BCMP-008A** resolves F-1 (docs-only), followed by the
focused BCMP-008AR review (OGR-001), then the Stage-7 Commit, then
BCMP-009 Discovery.

---

## 2. ADR-035 Compliance Matrix

| ADR-035 section | Requirement | Verification evidence | Result |
|---|---|---|---|
| §1 Context | Finance = Accounts Receivable (3 live tables); island = 83 files/4,787 LOC tenant-blind, 7 fictional tables **never in PG** | Live PG: 34 tables, `financial_contracts`/`invoices`/`payments` only; 0 island tables; Discovery M-4 re-read | **PASS** (see F-1 for report contradiction) |
| §2 Decision matrix | R-1…R-7 + event/dispatch resolutions implemented | tenant-by-construction (tenant_id NOT NULL on all 3, mapper writes both columns); additive migration; router mounted; production states; permission family; version+ConflictError; no special 0-row handling; dead events removed; post-commit publication | **PASS** |
| §3 Bounded context | AR single BC; cash mgmt / GL / accounting / refund / payment requests / credit transfers rejected | AST/word scan of `app/domains/finance`, `application/finance`, `infrastructure/persistence/finance`, `api/v1/finance.py`, `schemas/finance.py`: rejected vocabulary appears only in docstring prose and negative tests; zero code references | **PASS** |
| §4 Canonical catalog | 3 aggregates ↔ 3 production tables 1:1, ownership explicit | `finance_tables.py` core shapes vs live `information_schema` column-by-column (incl. additive tenant_id/version); `uq_invoice_number_per_contract` live + inline sqlite parity; `financial_contracts.enrollment_id → enrollments.id` FK live | **PASS** |
| §5 Lifecycle | production states verbatim; ACTIVE create; ACTIVE→CANCELLED terminal; PENDING→PARTIALLY_PAID→PAID at balance==0; one command per edge | `ContractStatus`/`InvoiceStatus` transition maps read; entities read; live enum ranges `{DRAFT,ACTIVE,COMPLETED,CANCELLED}`, `{PENDING,PARTIALLY_PAID,PAID,CANCELLED}`, `paymentmethod` ×6 match; 3 commands (Create/Cancel/RecordPayment); smoke: PAID exactly at balance 0; re-cancel → CONFLICT | **PASS** |
| §6 Cross-BC | Enrollment reference-only identity anchor; same-tenant probe → 404; no Group/Teaching/Admission coupling | `_FinanceReferenceValidator` uses frozen `EnrollmentRepository` (read-only); smoke: unknown enrollment → NOT_FOUND, cross-tenant → NOT_FOUND; write-scan: finance touches only its 3 tables | **PASS** |
| §7 Events | 6-event v1 catalog; tenant_id mandatory; post-commit; no dead events | 6 dataclasses read (ContractCreated/Activated/Cancelled, InvoiceIssued, PaymentRecorded, InvoiceSettled — every one carries tenant_id); handlers publish only after `uow.commit()`; ContractActivated retained but **never emitted** (test `test_contract_activated_event_exists_but_unemitted`); island event files deleted (ImportError tests) | **PASS** |
| §8 Persistence | additive-only; single head; no fictional tables; tenant_id+version+indexes; delete guards; PgEnum(create_type=False); full downgrade | Migration source read; throwaway-PG roundtrip re-run (pre-state → upgrade → backfill check → downgrade → re-upgrade); dev DB at head; 53 FKs schema-wide; 3 enums untouched (create_type=False in code) | **PASS** |
| §9 Repository | tenant-scoped `_scoped()`; commit-free; ConflictError; delete guard; single writer; IReadRepository | All 3 repo implementations read; unscoped writes raise ValueError; version-guarded UPDATE → ConflictError (smoke PASS); cancel guard via payment COUNT → CONFLICT (smoke PASS); `REPOSITORY_CONTRACTS` in `test_read_repository.py` now has financial_contract/invoice/payment rows (island rows removed — BCMP-007A F-2 precedent honored) | **PASS** |
| §10 Authorization | family `finance.contract_view/create/cancel` + `invoice_view/create` + `payment_view/record`; **no delete**; ID-008A 100% coverage | Seed script diff: exactly 7 codes in super_admin + School Admin; no `finance.*.delete` anywhere; every one of the 10 endpoints has `Depends(require_permission(...))`; ownership probes → ForbiddenHTTP 403 (tests: foreign contract/invoice/payment routes); 31 finance API tests pass | **PASS** |
| §11 Vocabulary freeze | approved tokens only; rejected tokens absent | AST + grep: rejected terms (billing account, cash session, ledger, refund, payment request, credit transfer, receipt, discount, allocation) absent from runtime code; only docstrings/negative tests mention them; fictional identifiers evicted from shared kernel (git diff verified) | **PASS** |
| §12 ACL | NO ACL — zero-translation D1 | `finance_mapper.py` restores `_version`/`_base_version` directly; `school_id` AND `tenant_id` written from aggregate tenant (PG-verified: `school_id == tenant_id` on every smoke row); no ACL package | **PASS** |
| §13 Island retirement | island + 225 tests + framework rows + fictional identifiers retired; legacy ORM kept; single writer | git status: 61 D files under `app/domains/finance`, billing.py/billing_service/billing_repository/schemas.billing/exceptions.billing deleted; `tests/integration/` empty; 225 island tests gone (collected suite = 2020); `app/models/billing.py` kept with additive columns; `EnrollmentRepository` kept frozen | **PASS** |
| §14 Baseline | 2,204 → 2,020; OpenAPI 75 → 83; head `c9d4e5f6a7b8`; 11 ADRs | All re-measured live this review (see §6/§7/§8) | **PASS** |
| §15 Roadmap | BCMP-008R → A if needed → AR → Stage-7 | this review is the pipeline position | **PASS** |
| §16 Quality compliance | frozen patterns reused verbatim | compared against BCMP-PC-001 §4 (tenant-by-construction, version token, repo pattern, commit-free, delete guard, ConflictError, same-tenant, reference-only, zero-translation, additive, post-commit events, vocabulary freeze, single writer) — all present | **PASS** |
| §17 Success criteria | all Discovery findings resolved | R-1…R-7 verified resolved in live code + live PG (see §2 rows) | **PASS** |

---

## 3. Runtime Matrix (endpoint trace, live source)

Traced every endpoint: **API → permission(s) → ICurrentUser/get_current_tenant → validation → handler → repository → UoW → aggregate → response**.

| Endpoint | Permission gate(s) | Ownership probe | Handler → outcome |
|---|---|---|---|
| GET /finance/contracts | `finance.contract_view` | tenant-scoped list (no probe needed) | ListContractsHandler ✓ |
| POST /finance/contracts | `finance.contract_create` **AND** `finance.invoice_create` | — | CreateContractHandler: enrollment parity 404 → duplicate 409 → negative total 400 → ACTIVE contract + PENDING invoice pair, post-commit ContractCreated+InvoiceIssued → 201 |
| GET /finance/contracts/{id} | `finance.contract_view` | **403 probe** (unscoped read + tenant compare) | GetContractByIdHandler (404 parity) ✓ |
| POST /finance/contracts/{id}/cancel | `finance.contract_cancel` | 404 parity in handler | CancelContractHandler: payment COUNT guard → 409; ACTIVE→CANCELLED terminal; post-commit ContractCancelled |
| GET /finance/enrollments/{eid}/contract | `finance.contract_view` | tenant-scoped | GetContractByEnrollmentHandler (legacy parity) ✓ |
| GET /finance/invoices | `finance.invoice_view` | tenant-scoped | ListInvoicesHandler ✓ |
| GET /finance/invoices/{id} | `finance.invoice_view` | **403 probe** | GetInvoiceByIdHandler ✓ |
| GET /finance/contracts/{id}/invoices | `finance.invoice_view` | **403 probe** (contract) | ListInvoicesByContractHandler ✓ |
| POST /finance/invoices/{id}/payments | `finance.payment_record` | 404 parity in handler | RecordPaymentHandler: overpayment 400, bad method 400 (handler) / 422 (schema), balance→0 ⇒ PAID + InvoiceSettled → 201 |
| GET /finance/invoices/{id}/payments | `finance.payment_view` | **403 probe** | ListPaymentsByInvoiceHandler ✓ |

- **Zero legacy imports**: `billing_service`, `billing_repository`,
  `app.schemas.billing`, `app.exceptions.billing`, `app.api.v1.billing`
  — all deleted; grep over `app/`, `tests/`, `scripts/` for island
  module imports = empty (docstring prose only).
- **Single Writer**: write-surface scan of the finance stack shows
  `insert`/`update` only on `financial_contracts`, `invoices`,
  `payments`; enrollments accessed exclusively through the read-only
  frozen `EnrollmentRepository` (parity probe).
- **Error map (live-tested)**: NOT_FOUND→404 (missing/cross-tenant
  enrollment, missing contract/invoice), CONFLICT→409 (duplicate
  contract per enrollment, state violations, payment-guarded cancel,
  stale version), VALIDATION→400 (negative total, overpayment, unknown
  method), schema→422 (bad method pattern, `extra="forbid"` island
  field), ownership→403 (ForbiddenHTTP, ID-008A).
- **UoW**: `SessionUnitOfWork(db)` per request; handler `.commit()` then
  post-commit `.publish_many(...)`; repositories contain zero
  commit/rollback calls (commit-free by construction).

---

## 4. Repository Matrix

| Property (ADR-035 §9 / BCMP-PC-001 §4) | Evidence (live source) | Result |
|---|---|---|
| Tenant-scoped reads | `_scoped()` on `get_by_id`/`exists_by_id` in all 3 SqlAlchemy repos; list methods filter `tenant_id` | **PASS** |
| Unscoped writes refused | `if self._tenant_id is None: raise ValueError(...)` in every `add`/`update` | **PASS** |
| Commit-free / rollback-free | no `commit()`/`rollback()` in any repo file | **PASS** |
| ConflictError on guarded UPDATE | `UPDATE … WHERE id=… AND version=expected_version`; `rowcount == 0 → ConflictError` (contract + invoice; payments append-only) | **PASS** (smoke: stale base → ConflictError) |
| Delete guard | cancel guard = per-invoice payment COUNT probe at handler → CONFLICT 409 (no DDL) | **PASS** (smoke) |
| Zero-translation mapper | `finance_mapper.py`: `school_id` and `tenant_id` both written from aggregate tenant; `_version`/`_base_version` restored | **PASS** (PG: `school_id == tenant_id` on every row) |
| IReadRepository contract | 3 domain ABCs subclass `IReadRepository[T, TId]`; `REPOSITORY_CONTRACTS` rows `financial_contract`/`invoice`/`payment` added, island rows removed (+4 net) | **PASS** |

---

## 5. Migration Roundtrip (throwaway PG `edunova_review_r`, created + dropped this review)

| Step | Evidence | Result |
|---|---|---|
| Pre-state (upgrade to `b5f9d3e7c1a2`) | `financial_contracts` = 9 columns (no tenant_id/version); 3 enums `contractstatus`/`invoicestatus`/`paymentmethod` present; **0 island tables**; alembic `b5f9d3e7c1a2` | **PASS** |
| Legacy row seeded | `fc-1` (school_id `s-a`, `ACTIVE`::contractstatus, FK chain parents created) | **PASS** |
| Upgrade head | `version` INTEGER NOT NULL default 1; `tenant_id` STRING(36) NOT NULL default ''; backfill `tenant_id = school_id` (`s-a`); 3 indexes `ix_{table}_tenant_id`; alembic `c9d4e5f6a7b8` | **PASS** |
| Downgrade | exactly the 3 indexes + 3×2 columns dropped; data preserved; alembic back to `b5f9d3e7c1a2` | **PASS** |
| Re-upgrade | idempotent; backfill re-applies (`tenant_id = s-a`, `version = 1`); alembic head | **PASS** |
| Single head | `alembic history`: linear `… → b5f9d3e7c1a2 → c9d4e5f6a7b8 (head)`; dev DB `alembic current` = head | **PASS** |
| Dev DB untouched | `edunova` at `c9d4e5f6a7b8`, 0 rows in all 3 tables (start and end of review) | **PASS** |

---

## 6. Live PostgreSQL Smoke (real app classes on throwaway PG)

| Step | Result |
|---|---|
| Insert contract + invoice via repo + UoW commit | **PASS** — ACTIVE/PENDING persisted; PG truth `school_id == tenant_id == s-a`, `version = 1`, balance == amount (950.00) |
| Read back via scoped repo | **PASS** |
| ConflictError on stale UPDATE (base_version forced 0) | **PASS** — ConflictError raised; rowcount guard works |
| Tenant isolation (tenant-b scoped read → None; unscoped read returns row for ownership-probe base) | **PASS** |
| Partial payment → PARTIALLY_PAID (balance 945), not settled | **PASS** |
| Full payment → PAID, settled=True, balance 0 | **PASS** |
| Overpayment on PAID invoice → InvalidFinanceResultError (400 class) | **PASS** |
| Version token increments per payment application | **PASS** — version 3 after 2 payments (each apply_payment bumps; harness initial expectation of 2 corrected — not a code defect) |
| FK chain + unique enforcement | **PASS** — FK violation on missing enrollment; unique violation on duplicate contract per enrollment (DB-enforced, matching handler 409) |
| Handler smoke (real PG): create, duplicate 409, validator 404 (missing + cross-tenant), negative total 400, payment-guarded cancel 409, unpaid cancel → CANCELLED, re-cancel 409, unknown method 400 | **PASS** (10/10) |
| Cleanup | throwaway DB dropped; dev DB verified untouched |

---

## 7. OpenAPI (live `app.openapi()`)

| Metric | Live value | Report claim | Result |
|---|---|---|---|
| Paths | **83** | 83 | ✓ |
| Methods | **113** | 113 | ✓ |
| Unique finance paths | **8** (`/finance/contracts` GET+POST, `/finance/contracts/{contract_id}` GET, `…/cancel` POST, `/finance/enrollments/{enrollment_id}/contract` GET, `/finance/invoices` GET, `/finance/invoices/{invoice_id}` GET, `/finance/contracts/{contract_id}/invoices` GET, `/finance/invoices/{invoice_id}/payments` GET+POST) = **10 endpoints** | 8 paths / 10 endpoints | ✓ |
| `/billing` paths | **0** | 0 | ✓ |

---

## 8. Quality Gates (re-executed live this review)

| Gate | Result |
|---|---|
| pytest (full suite) | **2,020 passed / 0 failed** (291 pre-existing warnings) — matches report exactly |
| Test arithmetic | 2,204 − 225 − 46 − 9 + 92 + 4 = **2,020** ✓; framework walk collect = **300** (346 − 61 deleted domain files + 15 new = 300 ✓); finance new tests collect = **92** (24+21+16+31) ✓ |
| ruff `app scripts` | **All checks passed** |
| ruff finance files + finance tests | **All checks passed** (0 finance errors); full `tests` = frozen 11-site baseline (E741/E402/F811/E711 in pre-existing lessons/levels/programs/concurrency/program-repo files) ✓ |
| mypy `app` | **Success: no issues found in 540 source files** ✓ |
| compileall `app` | OK (exit 0) ✓ |
| configure_mappers | OK ✓ |
| alembic | single head `c9d4e5f6a7b8`, dev current == head ✓ |
| Live PG | 34 tables, 53 FKs, 3 finance enums verbatim, 0 rows, 0 island tables ✓ |

---

## 9. Findings

### F-1 (LOW) — Implementation report §2.1 contradicts Discovery/live PG on island tables

- **Evidence**: `verification/BCMP-008_IMPLEMENTATION_REPORT.md` §2.1
  row "Fictional tables" states: *"HEAD live PG: 7 island tables
  present (`billing_accounts`, `payment_requests`, `payments`, `refunds`,
  `credit_transfers`, `ledger_entries`, `cash_sessions`) with 0 rows"*.
  ADR-035 §1 and Discovery M-4 (source of truth) state the opposite:
  *"7 persistence tables … of which ZERO exist in live PostgreSQL"* /
  *"none exist in `information_schema`"*. Live PG at review time: **0**
  island tables (and 34 total). The migration `c9d4e5f6a7b8` performs no
  drops, so no 7-table state could have existed at HEAD to be observed.
  CHANGELOG/HANDOFF/PROJECT_STATUS consistently say "7 fictional tables
  never created".
- **Impact**: the assertion list is inaccurate on a pre-implementation
  state claim; an auditor relying on the report row would be misled.
  Zero impact on the delivered implementation (which is correct — no
  fictional tables exist anywhere).
- **Severity**: LOW (documentation only).
- **Recommendation**: in BCMP-008A, correct the row to state the
  island's 7 tables never existed in PG (Discovery M-4), keeping the
  "never referenced by production code" conclusion.

---

## 10. INFO Observations (non-blocking)

- **INFO-1 — dev DB permission seeding lags (pre-existing pattern).**
  `edunova.identity_role_permissions` = 60 rows / 11 families; **0**
  `finance.*` codes — but equally 0 `assessment.*` / 0 `admission.*`
  (BCMP-006/007 also not seeded into the dev DB; the dev DB was last
  seeded in the BCMP-005 era). The seed script carries the full
  idempotent family (super_admin + School Admin). Deployment-time
  concern only; runtime coverage is proven by the API suite.
- **INFO-2 — "220 island tests" (ADR-035 §13) vs 225 retired.**
  The ADR ratified 220 (its own count of 3 files); the implementation
  retired 225 (136+61+23+5 across 5 files, measured). The ADR's "exact
  N measured at implementation" clause covers this; final arithmetic
  uses 225 and is exact. Suggest ADR_INDEX/CHANGELOG wording stay as-is
  (ADR frozen) or note the delta in BCMP-008A docs.
- **INFO-3 — Review hygiene.** BCMP-008R executed zero writes to the dev
  DB (verified `alembic current` and row counts at start and end), zero
  commits, zero fixes; the throwaway PG database and temporary alembic
  ini used for the roundtrip/smoke were dropped/deleted.

---

## 11. Documentation Consistency

| Doc | Claim checked | Live evidence | Result |
|---|---|---|---|
| ADR_INDEX | ADR-035 APPROVED row (2026-08-04) | file row present; ADR-035 doc APPROVED → FROZEN | ✓ |
| CHANGELOG | 2,020 = 2,204−225−46−9+92+4; OpenAPI 75→83/113; mypy 540; head `c9d4e5f6a7b8`; dev DB 0 rows | all re-measured exact | ✓ |
| HANDOFF | same figures; 10 endpoints; 7 permission codes; no delete | verified | ✓ |
| PROJECT_STATUS | BCMP-008 IMPLEMENTED row; next BCMP-008R | verified; roadmap row matches | ✓ |
| Implementation report | **F-1 exception** (§2.1 island-tables row) | contradicts Discovery + live PG | ✗ (F-1) |

---

## 12. Verdict

**PASS WITH FINDINGS.**

- The BCMP-008 implementation is ADR-035-conformant on every verified
  dimension (runtime, persistence, repositories, authorization, events,
  API, OpenAPI, migrations, tests, live PG).
- One LOW documentation finding (F-1) exists in the implementation
  report's assertion list.
- Per OGR-001 and the mission rules, certification is withheld until
  the corrective chain completes.

**Recommended next steps:**
1. **BCMP-008A** (corrective sprint) — resolve F-1 (docs-only wording
   correction of implementation report §2.1; optionally note INFO-2
   delta and INFO-1 seeding instructions).
2. **BCMP-008AR** (focused review) — re-verify F-1 closure; certification
   restored only on PASS.
3. **Stage-7 Commit** — `feat(bcmp-008)` + certification records
   (ADR_INDEX/CHANGELOG/HANDOFF/PROJECT_STATUS updates).
4. **BCMP-009 Discovery** — next BC per ADR-028 roadmap.
