# ADR-035 — Finance Domain Modernization Strategy (Accounts Receivable)

| | |
|---|---|
| **Status** | **APPROVED → FROZEN** |
| **Program** | EduNova ERP — Business Context Modernization |
| **Architecture baseline** | LOCKED |
| **Prerequisites** | BCMP Program Checkpoint 001 (BCMP-PC-001, APPROVED 2026-08-04) · ADR-021 · ADR-025 · ADR-026 · ADR-027 · ADR-028 · ADR-029 · ADR-030 · ADR-031 · ADR-032 · ADR-033 · ADR-034 · BCMP Execution Standard · BCMP-008 Discovery (STOP GATE HIT; GO GATE MET) |
| **Source of truth** | `verification/BCMP-008_DISCOVERY_REPORT.md` (evidence, matrices M-1…M-12, risk register R-1…R-7, STOP/GO verdict). Every decision below references Discovery evidence; nothing is invented. |
| **Scope** | Governance only. No implementation, no schema migration, no code, no commits. |
| **Date** | 2026-08-04 |
| **Effect** | **Unblocks BCMP-008 (Finance implementation)** |

---

## 1. Context

The BCMP-008 Discovery (STOP GATE HIT, GO GATE MET) established that the
Finance BC is **one** evidence-backed Business Context: **Accounts
Receivable — contract → invoice → payment** ([E] live PostgreSQL: 3
tables `financial_contracts`, `invoices`, `payments`, 0 rows each, 6
foreign keys, 3 native enums, unique invoice number per contract; [E]
legacy runtime `BillingService` + `app/models/billing.py` +
`billing_repository.py` + `app/api/v1/billing.py` present but
**runtime-dead** — router unmounted in `app/main.py`, zero importers).

In parallel, a pre-program DDD island of **83 files / 4,787 LOC**
(`domains/finance`, `application/finance`, `infrastructure/persistence/finance`)
models a **fictional parallel world**: 2 aggregates, 9 entities, ~19
events + 8 "consumed" events, 13 value objects, 5 policies, 2
unimplemented gateways, and **7 persistence tables of which ZERO exist
in live PostgreSQL** (`billing_accounts`, `payment_requests`, `payments`
⚠ *name-colliding but schema-divergent*: `amount Float`,
`method String(20)`, `cash_session_id`, `receipt_number`), `refunds`,
`credit_transfers`, `ledger_entries`, `cash_sessions`). The island has
**zero tenant-awareness** (0 occurrences of `tenant_id` and 0 of
`school_id` across all 83 files), **zero production consumers** (PSR-001
F-01; BCI-001 BLOCKED verdict), and **fictional cross-BC event
vocabulary** (5 of 8 "consumed" events have zero references anywhere in
the app; the 3 anchored to ADR-029 enrollment events are never
subscribed).

ADR-035 ratifies the Discovery finding — **Finance = Accounts
Receivable** — and resolves every Discovery finding with governance-only
decisions. Finance is the eighth BCMP modernization under the ratified
Execution Standard (BCMP-PC-001 §2/§5).

---

## 2. Decision Matrix (Discovery findings → decisions)

| Finding (Discovery) | Root Cause | Decision | Affected Layers | Migration Impact | Certification Impact |
|---|---|---|---|---|---|
| R-1 CRITICAL — island tenant-blind (0 `tenant_id`, 0 `school_id`) | island authored pre-program without tenancy | **Tenant-by-construction in ratified BC**: `tenant_id` NOT NULL on all ratified tables from day one; repo `_scoped()` (certified pattern) | domains, application, infrastructure | additive (`tenant_id` mirror + backfill over 0 rows = no-op) | required gate — tenant matrix in BCMP-008R |
| R-2 CRITICAL — fictional persistence (7 island tables, 0 in PG; `payments` name collision + divergence) | island authored against a parallel divergent data model (BCI-001) | **Canonical catalog = the 3 production tables only**; island tables rejected; mappers map D1 (zero translation) | infrastructure (retired island), persistence | no destructive change; island tables never created | schema parity gate — live PG == ratified catalog |
| R-3 HIGH — unwired island / zero runtime integration (PSR-001 F-01) | BC stacks authored as reference-only; runtime kept legacy | **Implement the BC on the legacy persistence + newly wired router** (BCMP-006/007 precedent); island retired, not wired | API, application, infrastructure | router mounting replaces commented `billing_router` | OpenAPI grows 75 → new; API tests added |
| R-4 HIGH — invented lifecycle (cash session / payment-request/status machines absent from production) | island fabricated sub-workflows | **Lifecycle = production states only** (contract/invoice/payment status enums verbatim); island machines rejected | domains | n/a | state-machine tests = production labels |
| R-5 MED — zero finance permission codes (seed: 0 matches) | finance never entered the permission system | **Ratify permission family** `billing.view/create/…` (Section 10) — governance contract only; seeded idempotently in BCMP-008 implementation | authorization | additive seed rows | permission audit in BCMP-008R (ID-008A style 100% router coverage) |
| R-6 MED — no version columns / optimistic locking on the 3 legacy tables | legacy tables predate version-token pattern | **Additive migration** adds `version` (server_default '1') + `tenant_id`; ConflictError on guarded UPDATE (certified pattern) | persistence | additive-only, roundtrip-verified, single head preserved | version guard tests; alembic head==current |
| R-7 LOW — empty dev data (0 rows) | dev DB empty | no special handling — 0-row backfills (prior precedent) | n/a | n/a | n/a |
| M-2/M-12 — event vocabulary: 5 fictional "consumed" events (lesson_consumed, lesson_not_consumed, group_price_set, book_package_assigned, supplementary_required), 3 real-but-unsubscribed | island invented cross-BC coupling | **v1 event catalog = financed-owned, production-anchored events only** (Section 7); dead events removed; external subscription only via ratified contract (Section 6) | domains/events | n/a | event catalog audit |
| dispatch findings | island never wired to a dispatcher | post-commit publication via certified UoW/event publisher only | application | n/a | event-integrity tests |

Evidence trail: each row references `BCMP-008_DISCOVERY_REPORT.md`
matrices M-1…M-12 and risk register R-1…R-7. No decision invents a new
pattern; all ratified patterns are frozen from BCMP-PC-001 §4.

---

## 3. Bounded Context

**Ratified — Finance = Accounts Receivable (single BC).**

[E] Discovery M-11: exactly one production-anchored vertical —
`financial_contracts` → `invoices` → `payments` (FK chain, 3 enums, 6
FKs, unique invoice numbering per contract, legacy service + schemas).
[E] Only one of the island's two candidate subdomains (BillingAccount,
CashSession) has any production artifact; the cash half has none.

**Rejected (no Discovery support):**

- **Cash Management / session accounting** — 0 tables, 0 API, 0
  permissions, 0 consumers; island-only vocabulary.
- **General Ledger** — `ledger_entries` table does not exist anywhere;
  no production concept.
- **Accounting** — unsupported vocabulary; no production artifact.
- **Refund workflow** — no production artifact; additionally ADR-022-N4
  "Finance consumed events (Planned)" and conflict C9 "Enrollment
  cancellation → refund" are **DEFERRED v1.1** — refunds are explicitly
  not ratified now.
- **Payment requests, credit transfers, receipts, discounts, billing
  contacts, cash movements, allocations** — island-only fiction.

Boundary is frozen for the BCMP-008 lifecycle. Any future subdomain
(cash management, refunds) requires its own Discovery + ADR; the
vocabulary does not drift into Finance silently.

---

## 4. Canonical Catalog

Ratified aggregates — **production tables only, ownership explicit**:

| Aggregate | Root table (PG, live) | Key columns (verified M-1) | Owner |
|---|---|---|---|
| **FinancialContract** | `financial_contracts` | id, school_id (legacy tenant), enrollment_id NOT NULL FK→enrollments.id, currency (DZD default), base_amount, discount_amount, registration_fee (numeric), status (enum `contractstatus`), created_at | Finance |
| **Invoice** | `invoices` | id, school_id, contract_id FK→financial_contracts.id, number (UNIQUE per contract: `uq_invoice_number_per_contract`), due_date, amount, balance (numeric), status (enum `invoicestatus`), created_at | Finance |
| **Payment** | `payments` | id, school_id, invoice_id FK→invoices.id, amount (numeric), method (enum `paymentmethod`), reference nullable, paid_at | Finance |

[E] Discovery M-1/M-5: legacy model ↔ PG parity verified column-by-column
(varchar/numeric/enums; created_at is client-side only today — additive
migration may add `server_default` without changing data semantics;
`Numeric(12,2)` vs unqualified `numeric` are representation details of
legacy, not ratified contract — the ratified type is what PG holds).

**Rejected tables (island, fictional):** `billing_accounts`,
`payment_requests`, `refunds`, `credit_transfers`, `ledger_entries`,
`cash_sessions`, and the divergent `payments` island twin (Float money,
String method, `cash_session_id`, `receipt_number`, `received_by`,
`received_at`, version-in-fictional-column).

Ownership remains **single-writer**: Finance owns the 3 tables;
**Enrollment owns `enrollments`** (reference-only anchor at
`financial_contracts.enrollment_id`). No ownership duplication.

---

## 5. Lifecycle

Ratified lifecycle = **production states verbatim** ([E] Discovery M-2,
live enums):

- **Contract:** `contractstatus` — DRAFT → ACTIVE → COMPLETED · CANCELLED
  (terminal CANCELLED/COMPLETED). Legacy `create_contract` persists
  ACTIVE; DRAFT ratified for future drafting; no invented edges.
- **Invoice:** `invoicestatus` — PENDING → PARTIALLY_PAID → PAID ·
  CANCELLED. Balance = amount − Σ payments; PARTIALLY_PAID/PAID
  derived by payment application (single command, no fabricated
  sub-workflow).
- **Payment:** `paymentmethod` — CASH · CHEQUE · CARD · BANK_TRANSFER ·
  ONLINE · WALLET (all 6 labels ratified — they exist in the live enum);
  `paid_at` recorded; `reference` optional.

**Rejected transitions/concepts:** cash-session open/close/reconcile,
payment-request created/sent/overdue/paid, credit transfer status,
refund lifecycle, audit-of-session events — none exist in production
(Discovery M-2/M-12).

Each transition is exercised by exactly one ratified command in BCMP-008
implementation; no invented sub-lifecycles.

---

## 6. Cross-BC Contracts

**Ratified — Enrollment reference only**, where Discovery proves:
`financial_contracts.enrollment_id → enrollments.id` (NOT NULL, FK
verified live). Contract: **reference-only, identity-only** —
Finance reads the enrollment anchor (frozen legacy reader /
same-tenant probe → 404) and **never writes enrollments**; Enrollment
never writes contracts/invoices/payments. Single-writer preserved
(ADR-033 §8 precedent; ADR-029 Enrollment BC certified).

**Not ratified:** any coupling to Teaching (lesson_consumed),
Group (group_price_set — no price artifact exists; BCMP-PC-001 R-7 note
re-affirmed as future adjacent work, **not** a Finance dependency), or
Admission (no finance reference in ADR-033 catalog). The island's
`GroupPriceGateway`/`EnrollmentGateway` abstractions are rejected —
Finance queries only the ratified enrollment reader.

---

## 7. Events

**v1 event catalog (frozen) — financed-owned, production-anchored,
post-commit only, `tenant_id` mandatory** (certified pattern; ADR-034
§10 precedent):

- `ContractCreated` — contract_id, enrollment_id, tenant_id
- `ContractActivated` — contract_id, tenant_id (if command exists)
- `ContractCancelled` — contract_id, tenant_id
- `InvoiceIssued` — invoice_id, contract_id, tenant_id
- `PaymentRecorded` — payment_id, invoice_id, method, tenant_id
- `InvoiceSettled` — invoice_id, tenant_id (PAID reached)

Contract: every event carries `tenant_id`; published only after UoW
commit (post-commit via certified event publisher); no dead events.

**Removed (dead):** the island's 19-odd fabricated events
(cash_movement_recorded, cash_session_*, credit_*, refund_*,
payment_request_*, receipt_issued, ledger_entry_recorded,
financial_discount_applied, payment_allocation_recorded) and the 8
"consumed" events — 5 fictional (lesson_consumed, lesson_not_consumed,
group_price_set, book_package_assigned, supplementary_required) and 3
real-but-never-subscribed (study_contract_requested, enrollment_cancelled,
enrollment_transferred — remain Enrollment's events; Finance has no
subscription contract).

Exact event names/fields are finalized in BCMP-008 implementation
against the ratified catalog; the freeze binds the set, not the file
layout.

---

## 8. Persistence

Applied to the 3 existing tables **additively only** (ADR-028 §9;
single alembic head must be preserved; destructive migration forbidden;
no fictional tables created):

- `tenant_id` (mirror of legacy `school_id`, additive; 0-row backfill
  no-op) — ratified tenant-by-construction;
- `version` INTEGER NOT NULL server_default '1' — version token;
- indexes on tenant/anchors (existing `ix_*_school_id`,
  `ix_financial_contracts_enrollment_id`, `ix_invoices_contract_id`,
  `ix_payments_invoice_id` preserved; composite tenant-lookups per
  certified pattern);
- delete guards: raw COUNT probes before
  cancel/terminal operations → 409 (certified pattern);
- `server_default` for `created_at` may be normalized additively;
  enum values remain owned by PG types (`contractstatus`,
  `invoicestatus`, `paymentmethod` — `PgEnum(create_type=False)`).

No new tables beyond the 3 ratified; no island tables; full downgrade
roundtrip verified in BCMP-008 implementation (sqlite + throwaway PG).

---

## 9. Repository

Ratified repository standards — **identical to the 7 certified BCs**
(BCMP-PC-001 §4/§9; no new pattern):

- **Tenant-scoped** — `_scoped()` on every read; unscoped writes refused;
- **Commit-free** — UoW owns commit; **rollback-free** by construction;
- **ConflictError** on version-guarded UPDATE → HTTP 409;
- **Delete Guard** — 409 on guarded terminal ops;
- **Single Writer** — Finance writes only its 3 tables;
- Read model: `IReadRepository` shared-kernel contract, production-anchored
  `FinancialContractId`/`InvoiceId`/`PaymentId` identifiers (ADR-024).

---

## 10. Authorization

Governance contract only — **no implementation**:

Ratified **finance permission family** (per ADR-032/033/034 precedent,
`require_permission` catalog):

- `finance.contract_view` · `finance.contract_create` ·
  `finance.contract_cancel`
- `finance.invoice_view` · `finance.invoice_create`
- `finance.payment_record` · `finance.payment_view`

`finance.contract_delete` / `finance.invoice_delete` /
`finance.payment_delete` are **NOT ratified** — no delete command exists
(CANCELLED is terminal; ADR-034 `assessment.delete` precedent).
Seeding is idempotent and happens in BCMP-008 implementation; the 3
billing endpoints currently under zero permission coverage (unmounted)
must meet ID-008A 100% authorization coverage at certification.

---

## 11. Vocabulary Freeze

**Approved (production vocabulary, frozen):** contract, invoice, payment,
contract statuses (DRAFT/ACTIVE/COMPLETED/CANCELLED), invoice statuses
(PENDING/PARTIALLY_PAID/PAID/CANCELLED), payment methods
(CASH/CHEQUE/CARD/BANK_TRANSFER/ONLINE/WALLET), enrollment anchor,
tenant/school, version, balance (as derived field), DZD currency
(default), reference.

**Rejected (unless a future Discovery proves them):** cash session,
cash movement, ledger entry, general ledger, accounting, refund
workflow, payment request, credit transfer, receipt, financial
discount, billing contact, payment allocation, billing account,
book/supplementary packages, price-set coupling to Group, 5 fictional
consumed events, and all island status/value-object vocabulary.

[E] Rejection list is identical to Discovery M-11/M-12 vocabulary; no
new words invented in either direction.

---

## 12. ACL Decision

**No ACL — Zero Translation Mapper (D1).**

[E] Discovery M-8: the legacy lifecycle IS the domain
(contract→invoice→payment; statuses/enums match PG 1:1); there is no
semantic divergence to build an Anti-Corruption Layer against. [E] All 7
certified BCs are D1 with zero ACL (BCMP-PC-001 §4). [E] The island's
divergent catalog is **retired**, not adapted — nothing to bridge:
mappers restore `_version`/`_base_version` directly (ADR-028 Option D:
ACL only where semantics diverge; none here).

---

## 13. Island Retirement

**Ratified:**

- **DDD island retirement** — the 83-file / 4,787-LOC finance island
  (`domains/finance`, `application/finance`,
  `infrastructure/persistence/finance`) is retired in BCMP-008
  implementation (per ADR-031/032/033/034 precedent); its **220 island
  tests** (test_finance_domain.py, test_finance_current_user.py,
  test_finance_repository.py) are retired with it (test parity M-10).
- **Legacy writer retention** — until BCMP-008 implementation lands, the
  legacy `BillingService` remains the sole (though unmounted) writer;
  ratification keeps the production data contract intact. Legacy billing
  runtime is replaced by the ratified BC in BCMP-008 implementation
  (router re-wired; "model issues" resolved by construction — additive
  `server_default`/type normalization, no data rewrite).
- **Single Writer rule** — at all times exactly one writer per table;
  island writers never touched live data (fictional tables) and wrote
  nothing to the 3 production tables — no data remediation needed (0 rows).

Baseline arithmetic (Discovery M-10): **2,204 − 220 (island) + N
(BCMP-008 new)** — exact N measured at implementation; OpenAPI 75 →
75 + new endpoints (billing router geometry pinned at implementation).

---

## 14. Baseline (live, 2026-08-04 — measured in this sprint)

| Element | Live value | Source |
|---|---|---|
| Tests | **2,204 passed / 0 failed** (includes 220 finance island tests) | BCMP-PC-001 §10 + Discovery M-10 |
| OpenAPI | **75 paths, 0 finance paths** (billing unmounted) | live `app.openapi()` |
| Alembic | **single head `b5f9d3e7c1a2`**, dev current == head | live `alembic heads` / `alembic current` |
| ADR set | **10 APPROVED** (ADR-025…034; BCMP-governing ADR-028…034) + this ADR-035 → **11** | ADR_INDEX |
| Finance tables | 3 — `financial_contracts` / `invoices` / `payments` (0 rows) | live PG |
| Permissions | 0 finance codes in seed | live grep |
| Git | HEAD `862daf0`; tree clean except `?? graphify-out/` | live git |

No estimation — every value re-measured.

---

## 15. Roadmap

```
BCMP-008  (implementation, per this ADR)     ← UNBLOCKED
   ↓
BCMP-008R (independent certification review)
   ↓  [PASS → CERTIFIED / PASS WITH FINDINGS →]
BCMP-008A (corrective sprint, if required)
   ↓
BCMP-008AR (focused review — OGR-001: certification restored only on PASS)
   ↓
Stage-7 Commit (feat(bcmp-008) + certification records)
```

Governance registration (this ADR) = no commit; the strategy, index, and
state docs are updated in place (below). No ADR revision is allowed while
FROZEN except through the corrective chain.

---

## 16. Quality Compliance

| Standard | Compliance |
|---|---|
| BCMP Execution Standard | Discovery (BCMP-008) → this ADR → implementation → review → corrective → focused → commit — full pipeline now in motion |
| BCMP-PC-001 §4 patterns | reused verbatim: tenant-by-construction, version token, repository, commit-free, delete guard, ConflictError, same-tenant, reference-only, zero-translation, additive, post-commit events, vocabulary freeze, single writer, OGR-001, commit-per-sprint |
| ADR-029 (Enrollment) | enrollment anchor reference-only; no ownership duplication (ADR-029 Group/Enrollment contract pattern) |
| ADR-030 (Group) | no group coupling ratified; R-7 "finance GroupPriceSet" remains future adjacent work, not a Finance dependency |
| ADR-031 (Program) | no program/level references in Finance — none exist in production |
| ADR-032 (Attendance) | permission-family + delete-guard precedent applied |
| ADR-033 (Admission) | single-writer + §8 contract precedent; identity-only FK anchors |
| ADR-034 (Assessment) | island-retirement, vocabulary-freeze, additive-migration, `assessment.delete`-style deletion veto, catalog-verbatim-from-PG precedent |
| ADR-021 freeze | Finance development occurs around, not inside, the frozen core — finance tables are outside the 8 certified BCs and genetically finance-owned |
| ADR-022-N4 / C8 / C9 | deferred refund/price vocabulary not re-opened |

Each gate (`BCMP-008R`) re-executes the full live-evidence suite —
nothing inherited.

---

## 17. Success Criteria

| Criterion | State |
|---|---|
| All Discovery findings resolved (R-1…R-7 + event/dispatch) | ✅ — Section 2 decision matrix |
| Catalog frozen | ✅ — Section 4 (3 production tables only) |
| Vocabulary frozen | ✅ — Section 11 |
| Boundary frozen (Finance = Accounts Receivable) | ✅ — Section 3 |
| Lifecycle frozen (production states) | ✅ — Section 5 |
| Cross-BC contracts frozen (Enrollment reference-only) | ✅ — Section 6 |
| Events v1 frozen (tenant_id, post-commit, dead removed) | ✅ — Section 7 |
| Permissions contracted (no implementation) | ✅ — Section 10 |
| Island retirement ratified | ✅ — Section 13 |
| Baseline recorded (2,204 / 75 / head b5f9d3e7c1a2 / 10→11 ADRs) | ✅ — Section 14 |
| **Finance BC unblocked** | ✅ — ADR-035 APPROVED → FROZEN |

---

## Final Status

**ADR-035 — APPROVED → FROZEN. Finance BC (Accounts Receivable) UNBLOCKED.**
Next: **BCMP-008 implementation** per this ADR (Execution Standard).

---

## Amendment A1 — ADR-049 (2026-12-05) — family billing account

**Status:** ratified 2026-12-05. Full text: `docs/architecture/adr/ADR-049-family-billing-account.md`.
**Scope:** four positions only; "Finance = Accounts Receivable" stands.

| § | Change |
|---|---|
| §3 | `BillingAccount` leaves the rejected list. Finance = AR **+ collection account**. Still rejected: cash management, general ledger, accounting, payment allocation (until `F-DP-02`). |
| §4 | `billing_accounts` and `billing_account_members` join the catalog as Finance-owned tables. Still rejected: `billing_accounts` as a *legacy island twin with a stored balance* — the ratified table carries **no stored balance**. |
| §10 | Three codes added **by separate authorization**: `finance.billing_account_view` · `finance.billing_account_create` · `finance.billing_account_close`. `finance.payment_record` is reused. No new role. |
| §11 | Released: `billing account` · `account payment` · `account credit`. Still rejected: `ledger entry` · `cash session` · `general ledger` · `payment allocation` · `family invoice`. |

**Not changed:** the 3-table AR core (`financial_contracts` → `invoices` → `payments`), the single-writer rule, the lifecycle, the events v1, the zero-translation/no-ACL decision, and the 7 existing permission codes.

**No implementation is authorized by this amendment.** Schema, migration, API, permission seeding and tests require a separate implementation authorization.

---

## Amendment A2 — ADR-050 (2026-12-05) — payment allocation

**Status:** ratified 2026-12-05. Full text: `docs/architecture/adr/ADR-050-payment-allocation.md`.

| § | Change |
|---|---|
| §3 | `PaymentAllocation` leaves the rejected list. Still rejected: `PaymentRequest`, `CreditTransfer`, `LedgerEntry`, `CashSession`, `General Ledger`, `Accounting`. |
| §4 | `payment_allocations` joins the catalog — Finance-owned, **no `payment_id`** (it consumes account credit, not a specific payment). |
| §7 | Two events added to the v1 extension: `PaymentAllocated` and `PaymentAllocationReversed`. The stale `PaymentAllocated` in `governance/DOMAIN_EVENT_CATALOG.md:150` is **not** reused. |
| §10 | Two codes added by separate authorization: `finance.payment_allocate` · `finance.allocation_view`. No new role. |
| §11 | `payment allocation` is released in its narrow sense (account credit → invoice). Still rejected: `payment request`, `credit transfer`, `ledger entry`, `cash session`. |

**Not changed:** the 3-table AR core, the single-writer rule, `invoices.contract_id`, `invoices.amount`, `invoice_lines`, and the "Finance = AR + collection account" boundary from A1.

**No implementation is authorized by this amendment.**