# BCMP-008 — Finance Domain Modernization: Discovery Report

| | |
|---|---|
| **Sprint** | BCMP-008 — Phase -1 (Baseline Validation) + Phase 0 (Discovery) |
| **Business Context** | Finance (billing / accounts receivable) |
| **Status** | **STOP GATE HIT → ADR-035 REQUIRED (GO GATE MET — boundary evidence-backed)** |
| **Disposition** | STRICTLY READ-ONLY — zero code, schema, migration, runtime, or commit changes |
| **Repository** | `~/OneDrive/Desktop/EduNova/edunova-erp` branch `chore/tech-003-repository-hygiene` |
| **Baseline** | BCMP Program Checkpoint 001 (BCMP-PC-001, APPROVED 2026-08-04) |
| **Date** | 2026-08-04 |
| **Head** | `862daf0` (stage-7 records for BCMP-007; tree clean, `?? graphify-out/` untracked tool output) |

All statements below are **live-verified** ([E] = evidence, [I] = inference,
[REC] = recommendation). Nothing is inherited from prior reports; every
number was re-measured in this sprint.

---

## 1. Executive Summary

**Finance is a B (greenfield) modernization** — the same class as
Admission (BCMP-006) and Assessment (BCMP-007) — with one crucial
difference from those two sprints: a complete **legacy finance runtime
exists** (models + service + repositories + API router + 3 tables) but is
**dead at runtime**: the `/billing` router is **not mounted** in
`app/main.py` ("Legacy billing has model issues"), and no component
imports `BillingService`. The 3 production tables `financial_contracts`,
`invoices`, `payments` (0 rows, empty dev data) form a single anchored
vertical **contract → invoice → payment** with 6 foreign keys
(schools, enrollments, contract, invoice).

In parallel, a **pre-program DDD island** of **83 files / 4,787 LOC**
(`app/domains/finance` + `app/application/finance` +
`app/infrastructure/persistence/finance`) models a **fictional parallel
world**: 2 aggregates, 9 entities, ~19 events + 8 "consumed" events, 13
value objects, 5 policies, 2 gateway abstractions, and **7 persistence
tables (`billing_accounts`, `payment_requests`, `payments` ⚠ divergence,
`refunds`, `credit_transfers`, `ledger_entries`, `cash_sessions`) of
which ZERO exist in live PostgreSQL**. The island has **zero
tenant-awareness** (0 occurrences of `tenant_id` **and** 0 of
`school_id` across all 83 files), **zero production consumers** (no
external imports; PSR-001 F-01; BCI-001 BLOCKED verdict), and
**fictional cross-BC event vocabulary** (5 of 8 "consumed" events have
zero references anywhere in the app).

**STOP GATE: HIT** — 7 listed conditions evidenced (fictional schema,
fictional concepts, unwired island, missing tenant, incompatible
runtime, invented lifecycle, unsupported vocabulary; contradictory
ownership absent, ACL not needed). **GO GATE: MET** — the anchored
boundary (finance_contracts → invoices → payments) is evidence-backed,
so ratification of ADR-035 (B greenfield, per ADR-028 roadmap + PSR-001
F-01 + BCI-001) is safe and the program's documented next step.

**Decision: proceed to ADR-035** — greenfield ratification per the
BCMP-006/007 precedent: retire the island, build production-anchored
Finance BC on the exact 3-table legacy persistence with version +
`tenant_id` additive upgrade, single-writer (Finance owns
contracts/invoices/payments; Enrollment owns enrollments — reference-only
anchor), vocabulary freeze rejecting all fiction.

---

## 2. Program Baseline Validation (Phase -1)

Baseline re-verified **live** in this sprint (not inherited):

| Baseline element (BCMP-PC-001) | Live verification this sprint | OK |
|---|---|---|
| Alembic single head | `alembic heads` → `b5f9d3e7c1a2 (head)`; `alembic current` → `b5f9d3e7c1a2 (head)` — dev DB current == head | ✅ |
| Zero finance migrations | `ls backend/alembic/versions/` — no finance/billing/contract/invoice/payment migration files | ✅ |
| Certified BC count 7 (+Identity) | PROJECT_STATUS phase: "development occurs around, not inside, 8 certified BCs" | ✅ |
| Test suite | `pytest --collect-only` finance packages: 220 tests (part of live 2,204/0 suite) | ✅ |
| OpenAPI | live `app.openapi()` → **75 paths, ZERO finance/billing/invoice/payment/contract paths** | ✅ |
| Certified patterns | tenant-by-construction / version token / repos / delete guards hold in all 7 certified BCs — **Finance island deviates: zero tenant + zero version refs** | ⚠ deviation |
| 10 ADRs APPROVED | ADR_INDEX rows verified in prior sprints; no ADR changes since BCMP-PC-001 | ✅ |

**Phase -1 verdict:** the program begins from the certified baseline.
Finance-specific deviation identified (tenant-blind island) — this is
Finance-local evidence, not a baseline defect.

---

## 3. Discovery Questions (1–18)

| # | Question | Evidence answer |
|---|---|---|
| 1 | Legacy or Greenfield? | **B greenfield** — full legacy stack present but runtime-dead (router unmounted); 3 empty tables are the only production anchor (BCMP-006/007 class) |
| 2 | Live PostgreSQL truth | 3 tables, 0 rows each; 9/10/8 columns; 3 enums (`contractstatus` ×4, `invoicestatus` ×4, `paymentmethod` ×6); 6 FKs; 10 indexes incl. `uq_invoice_number_per_contract`; **no version, no `tenant_id`** |
| 3 | Routers | `app/api/v1/billing.py` (3 endpoints) — **NOT mounted** (`app/main.py:14` comment, `:73` commented include) |
| 4 | API surface | Live OpenAPI 75 paths; **0 finance paths**; no finance test API files |
| 5 | DDD islands | `domains/finance`, `application/finance`, `infrastructure/persistence/finance` = **83 files / 4,787 LOC**, zero external importers |
| 6 | Migrations | zero finance migrations in alembic history; head `b5f9d3e7c1a2` single, current==head |
| 7 | Runtime wiring | billing router commented out; `BillingService` imported by nothing (0 non-test refs) — legacy finance never executes |
| 8 | Permission model | `seed_identity_roles.py`: **0** matches for finance/billing/invoice/payment/contract — no finance permission codes exist |
| 9 | Tenant model | Legacy tables: `school_id` NOT NULL (+ FK → schools.id) — legacy convention; island: **0 tenant refs at all** (no `tenant_id`, no `school_id`) |
| 10 | Reference ownership | `financial_contracts.enrollment_id → enrollments.id` (NOT NULL); `school_id → schools.id`; contracts own invoices; invoices own payments (FK chain) |
| 11 | Cross-BC dependencies | Legacy: Enrollment anchor only. Island: 2 abstract gateways (`GroupPriceGateway` tuition/book prices — **no price tables in PG**; `EnrollmentGateway`) never implemented; 8 "consumed" events — 5 fictional (0 refs anywhere), 3 real ADR-029 enrollment events but **never subscribed** (0 wiring) |
| 12 | Invented concepts | BillingAccount, CashSession, PaymentRequest, Refund, CreditTransfer, LedgerEntry, FinancialDiscount, BillingContact, CashMovement, PaymentAllocation, Receipt, Balance/Money VO, 13 VO machine — none in PG/API/schemas/permissions |
| 13 | Dead code | Legacy: `billing.py` router, `BillingService`, `billing_repository.py`, `app/models/billing.py` — all reachable-only-via-unmounted-router. Island: entire 83-file stack |
| 14 | Dead events | 19 island event definitions + 8 consumed — no dispatcher/subscription anywhere (island `events/consumed/` imported by nothing) |
| 15 | Consumers | **None live.** Zero API consumers; zero service consumers; zero event consumers |
| 16 | Writers | Legacy `BillingService` (create_contract → Contract+Invoice pair; record_payment) — sole writer, but unmounted → **zero live writers**; island application layer writes to fictional tables only |
| 17 | Read models | None — no finance read models in shared kernel; legacy `get_contract` is the only reader |
| 18 | Bounded Context boundary | One anchored vertical: contract→invoice→payment (accounts receivable). Cash/session machinery = unanchored second candidate with zero evidence → not a ratifiable boundary |

---

## 4. Single BC or Multiple Subdomains?

[E] Production persistence supports exactly **one** finance vertical:
`financial_contracts` → `invoices` → `payments` (FK chain; single
lifecycle contract status → invoice status → payment method).

[E] The island implements **two** aggregates (`BillingAccount`,
`CashSession`) and two repositories (`billing_account_repository.py`,
`cash_session_repository.py`) — i.e., the island itself suggests a
two-subdomain split (billing vs cash management).

[E] The cash-management half has **zero production anchor**: no
`cash_sessions`/`ledger_entries`/`refunds`/`credit_transfers`/
`payment_requests` tables in PG, no API, no schema, no permission code,
no service, no consumer.

[I] Evidence therefore supports **one Business Context (Accounts
Receivable / Billing)**. The cash-management split is unbacked by any
production artifact; ratifying it as a second subdomain would violate
the Vocabulary Freeze (invented concepts class, R-2/R-3 precedent).

[REC] ADR-035 must ratify **Finance = single BC** mapped to the exact
legacy persistence (contracts/invoices/payments) and explicitly reject
the cash-session/ledger/refund/credit/document machinery unless a
production artifact appears.

---

## 5. Mandatory Matrices

### M-1 Schema Matrix

| Table (PG, live) | Columns (type, null, default) | Rows | Version col | tenant col | FK anchors | Enum |
|---|---|---|---|---|---|---|
| `financial_contracts` | id varchar NN · school_id varchar NN · enrollment_id varchar NN · currency varchar NN · base_amount numeric NN · discount_amount numeric NN · registration_fee numeric NN · status user-defined NN · created_at ts NN | 0 | ❌ none | ❌ (`school_id` only) | `school_id→schools.id`, `enrollment_id→enrollments.id` | `contractstatus` DRAFT/ACTIVE/COMPLETED/CANCELLED |
| `invoices` | id · school_id NN · contract_id NN · number varchar(50)? NN · due_date date NN · amount numeric NN · balance numeric NN · status nn · created_at ts NN | 0 | ❌ | ❌ | `school_id→schools.id`, `contract_id→financial_contracts.id` (+ `uq_invoice_number_per_contract` on contract_id+number) | `invoicestatus` PENDING/PARTIALLY_PAID/PAID/CANCELLED |
| `payments` | id · school_id NN · invoice_id NN · amount numeric NN · method rd NN · reference varchar NULL · paid_at ts NN | 0 | ❌ | ❌ | `school_id→schools.id`, `invoice_id→invoices.id` | `paymentmethod` CASH/CHEQUE/CARD/BANK_TRANSFER/ONLINE/WALLET |

Island `tables.py` invents 7 tables — `billing_accounts`, `payment_requests`,
`payments` (**name collision with the real `payments`, divergent schema**:
`amount Float`, `method String(20) default "CASH"`, `received_by`,
`cash_session_id`, `receipt_number`, `version Integer` — BCI-001's
"divergent even where names are shared" verdict re-confirmed),
`refunds`, `credit_transfers`, `ledger_entries`, `cash_sessions` — none
exist in `information_schema`.

### M-2 Lifecycle Matrix

| Artifact | Legacy (PG/legacy code) | Island (fictional) |
|---|---|---|
| Contract | `contractstatus` DRAFT→ACTIVE→COMPLETED/CANCELLED; `BillingService.create_contract` always persists ACTIVE + pairs an invoice | `BillingAccount` aggregate + `billing_account_status` VO (unanchored states) |
| Invoice | `invoicestatus` PENDING→PARTIALLY_PAID→PAID/CANCELLED; `number = INV-{contract.id[:8]}` | payment_request machinery (`payment_request_status` VO: created/sent/overdue/paid) |
| Payment | `paymentmethod` 6 values; `paid_at`; reference nullable | `payment_table` divergent (Float money, receipt_number unique) |
| Cash session | **does not exist** | `cash_session_status` VO, 5 audit events, `cash_session_policy.py` — invented lifecycle |

[I] Island lifecycles are invented vocabulary (STOP-GATE class); the
legacy lifecycle is the production truth to ratify (precedent: ADR-034
lifecycle = production states).

### M-3 API Matrix

| Layer | Live evidence |
|---|---|
| Routers | `app/api/v1/billing.py`: POST `/billing/contracts`, GET `/billing/enrollments/{enrollment_id}/contract`, POST `/billing/invoices/{invoice_id}/payments` (defined; **unmounted**) |
| OpenAPI | live 75 paths — 0 finance paths |
| Schemas | `app/schemas/billing.py`: ContractCreate (enrollment_id, currency=DZD, base_amount, discount_amount=0, registration_fee=0, due_date), ContractResponse (id, school_id, enrollment_id, currency, base_amount, …), PaymentCreate/Response |
| Tests | no finance API tests exist (router unmounted) |
| Permissions | **0** finance/billing permission codes in seed — no require_permission coverage possible |

### M-4 Repository Matrix

| Repo | Backing | Tenant scoping | Version guard | Commit-free | Status |
|---|---|---|---|---|---|
| Legacy `billing_repository.py` (Contract/Invoice/PaymentRepository, `BaseRepository[Model]`) | real tables | `school_id` filters in service | none | legacy UoW-less | dead (unmounted) |
| Island `billing_account_repository.py` | fictional `billing_accounts` | **none** | `version` col in fictional table | N/A | dead |
| Island `cash_session_repository.py` | fictional `cash_sessions` | **none** | none | N/A | dead |

[E] Island repos do not implement the shared `IReadRepository` contract
path used by certified BCs and are 0-ref'd externally.

### M-5 Data Mapping Matrix

| Concept | Legacy model (`app/models/billing.py`) | PG | Island mapper |
|---|---|---|---|
| Contract | FinancialContract (`Mapped` + `SqlEnum(ContractStatus)`, `Numeric(12,2)`, `created_at` client default `datetime.now(UTC)`, rel to legacy Enrollment) | numeric (no precision), enum `contractstatus`, no server_default | `billing_account_mapper.py` → fictional table |
| Invoice | Invoice (UniqueConstraint contract_id+number ✓ matches PG; client-side created_at; rels) | ✓ constraint matches | — |
| Payment | Payment (method `SqlEnum(PaymentMethod)`, reference nullable ✓) | ✓ | `payment_table` divergent (Float/String method) |
| Currency | default "DZD" (schema + model) | varchar NN, no default | — |

[I] The "model issues" that blocked billing mounting (main.py comment,
PSR-001:88) are documented as out-of-ID-008A scope; observable
mismatches include client-side-only `created_at` (no `server_default`)
and `Numeric(12,2)` vs unqualified `numeric`. None are defects in the
3-table production data itself — mapping to modernized tables is
straightforward (D1).

### M-6 Tenant Matrix

| Layer | Evidence |
|---|---|
| Legacy tables | `school_id` NOT NULL + FK on all 3 (legacy convention; `tenant_id` not present — additive upgrade per ADR-029/030-034 pattern) |
| Legacy service | `create_contract(school_id, …)` — school_id threaded, but router unmounted |
| Island | **0 occurrences of `tenant_id` and 0 of `school_id` across 83 files/4,787 LOC** — entire island is tenant-blind (CRITICAL R-1 class, present in every prior island) |
| Shared kernel | certified repos use `_scoped()` tenant filter — finance island bypasses entirely |

### M-7 Risk Matrix

| ID | Severity | Risk (evidence) | Mitigation (REC) |
|---|---|---|---|
| R-1 | CRITICAL | Tenant-blind island (0 tenant/school refs) — cannot be wired without tenancy | ADR-035 greenfield: retire island; build with tenant-by-construction |
| R-2 | CRITICAL | Fictional persistence (7 tables, 0 in PG; `payments` name-collision divergence) | Ratify only the 3 legacy tables; BCI-001 precedent |
| R-3 | HIGH | Unwired island / zero runtime integration (PSR-001 F-01) | ADR-035 implementation wires the real router + service stack (BCMP-006/007 pattern) |
| R-4 | HIGH | Invented event vocabulary (5/8 consumed events fictional; 3 real but never subscribed) | Vocabulary freeze; reject lesson_consumed/group_price_set/… unless production evidence |
| R-5 | MED | No finance permissions (0 codes) | Ratify permission catalog in ADR-035 (e.g., billing.view/create/…, per ADR-032/033/034 precedent) |
| R-6 | MED | No version columns / optimistic locking on legacy tables | Additive migration adds `version` + `tenant_id` (pattern: d3e8b5f1a902…b5f9d3e7c1a2) |
| R-7 | LOW | Empty dev data (0 rows) — no migration backfill risk | n/a (0-row no-op backfills, prior precedent) |

### M-8 D1-ACL Feasibility Matrix

| Criterion | Evidence | Verdict |
|---|---|---|
| Semantic divergence legacy vs domain | Legacy lifecycle IS the domain (contract→invoice→payment; statuses/enums match PG) — no translation layer needed | **D1 feasible** |
| Catalog divergence | Island catalog divergent from PG (fictional) — but island is retired, not adapted | retired → no ACL needed |
| Precedent | All 7 certified BCs are D1 with zero ACL | ✅ |
| Conclusion | **ACL NOT REQUIRED** — direct mapping onto ratified legacy persistence (ADR-028 Option D: DDD-first + ACL only where semantics diverge; no divergence here) | **D1** |

### M-9 D2 Writers / Consumers Matrix

| Artifact | Role | Live status |
|---|---|---|
| `BillingService.create_contract` | writer: financial_contracts + invoices (pair) | dead (router unmounted) |
| `BillingService.record_payment` | writer: payments (+ balance update) | dead |
| `BillingService.get_contract` | reader | dead |
| Island application layer (commands/handlers) | writer: fictional tables | dead |
| Enrollment BC | reference-only owner of `enrollments.id` (anchor) | certified — Finance must not write enrollments |
| Consumers | **none** (0 API, 0 service, 0 event consumers) | n/a |

[REC] Single-writer per ADR-033 §8 precedent: Finance owns
contracts/invoices/payments; Enrollment owns enrollments (identity-only
anchor, same-tenant probe → 404 on ratification).

### M-10 D3 Test Parity Matrix

| Layer | Tests (live) | Parity target (REC) |
|---|---|---|
| Island domains/application/infrastructure | **220 collected** (`test_finance_domain.py`, `test_finance_current_user.py`, `test_finance_repository.py`) — sqlite, fictional schema, tenant-blind | retire with island; replace with production-anchored tests |
| Legacy service/models | 0 direct tests | covered via new API/application tests |
| API | 0 (router unmounted) | + API tests for ratified router (BCMP-006/007 precedent: +21/+107) |
| Certified program suite | 2,204 passed / 0 failed — includes the 220 island tests | post-ADR-035 suite must equal 2,204 − 220 (island) + new BCMP-008 tests, re-gated |

### M-11 Boundary Matrix (supplemental)

| Candidate boundary | Production evidence | Ratifiable? |
|---|---|---|
| Accounts Receivable (contract→invoice→payment) | 3 tables, 6 FKs, 3 enums, legacy service + schemas, unique invoice-number per contract | **YES — single BC** |
| Cash Management (sessions, ledger, refunds, transfers…) | 0 tables / 0 API / 0 permissions / 0 consumers | **NO — vocabulary-freeze rejection** |

### M-12 Vocabulary / Events Matrix (supplemental)

| Island event | External non-test refs (live) | Reality |
|---|---|---|
| lesson_consumed | 0 | fictional (no Teaching consumption concept) |
| lesson_not_consumed | 0 | fictional |
| group_price_set | 0 | not yet built (ADR-030 §2 lists it as future adjacent island; group pricing does not exist) |
| book_package_assigned | 0 | fictional |
| supplementary_required | 0 | fictional |
| study_contract_requested | 2 (enrollment DDD) | real ADR-029 event — but finance never subscribes |
| enrollment_cancelled | 2 (enrollment DDD) | real ADR-029 event — never subscribed |
| enrollment_transferred | 2 (enrollment DDD) | real ADR-029 event — never subscribed |

---

## 6. Risk Register (consolidated)

| # | Class | Severity | Status |
|---|---|---|---|
| R-1 | Missing tenant (island) | CRITICAL | open (island to retire) |
| R-2 | Fictional schema (island) | CRITICAL | open (island to retire) |
| R-3 | Unwired island (PSR-001 F-01 / BCI-001) | HIGH | open (ADR-035 builds real wiring) |
| R-4 | Invented lifecycle / events | HIGH | open (vocabulary freeze) |
| R-5 | Zero permission coverage | MED | open (ADR-035 ratifies) |
| R-6 | No version/tenant on legacy tables | MED | open (additive migration) |
| R-7 | Empty data | LOW | closed by design (0-row backfill) |

No new risks to the certified baseline: Finance touches only its own 3
tables (single-writer), and no certified BC imports finance any code.

---

## 7. Decision Matrix

| Option | Description | Evidence weight | Verdict |
|---|---|---|---|
| **A — B greenfield (ratify 3-table AR vertical)** | Retire island; build Finance BC on exact legacy persistence + additive version/tenant/guards; wire router (BCMP-006/007 precedent) | Roadmap ("BCMP-008 Finance (B greenfield)", PROJECT_STATUS), PSR-001 F-01, BCI-001 BLOCKED, 0-row tables, full schema/enum evidence | ✅ **RECOMMENDED → ADR-035** |
| B — C (legacy = platform, DDD = reference) | Keep legacy billing runtime as-is (dead router) | Runtime is dead (0 consumers); contradicts roadmap + F-01 | ❌ rejected |
| C — B+C hybrid (extend legacy in place) | Route through legacy service w/o greenfield | No semantic divergence to shield; island unwanted; precedent 006/007 greenfield | ❌ rejected |
| D — Abandon / defer | No ADR | Roadmap + checkpoint list Finance next; 3-table anchor is approachable | ❌ rejected |

---

## 8. STOP / GO

### STOP GATE — **HIT** (no implementation without ADR-035)

| Condition | Evidence | Met? |
|---|---|---|
| fictional schema | 7 island tables vs 0 in PG; `payments` name-collision divergence | ✅ YES |
| fictional concepts | BillingAccount/CashSession/Refund/CreditTransfer/Ledger/PaymentRequest/Receipt/Discount VOs, 5 policies, gateways | ✅ YES |
| unwired island | 83 files, 0 external importers, 0 API, 0 consumers (PSR-001 F-01, BCI-001) | ✅ YES |
| missing tenant | 0 `tenant_id` + 0 `school_id` in 4,787 island LOC | ✅ YES |
| incompatible runtime | billing router unmounted ("model issues"); BillingService 0 importers | ✅ YES |
| invented lifecycle | cash-session/payment-request/status machines absent from production | ✅ YES |
| unsupported vocabulary | 5/8 consumed events fictional (0 refs anywhere) | ✅ YES |
| contradictory ownership | none observed (legacy single writer; enrollment anchor explicit) | ❌ NO |
| impossible ACL | n/a — D1 feasible, island retired | ❌ NO |

→ Per Execution Standard, Discovery STOP = "do not implement; ratify an ADR
first" (precedent: BCMP-003/004/005/006/007 all STOPPED and proceeded to
ADR-030…034, then certified).

### GO GATE — **MET**

| Criterion | Evidence |
|---|---|
| Business Context boundary evidence-backed | One anchored vertical (3 tables, 6 FKs, 3 enums, unique invoice numbering, service/schemas) |
| Legacy persistence approachable | 0 rows; full column/enum/constraint truth captured above; D1 mapping trivial |
| Program state ready | ADR-028 roadmap row "BCMP-008 Finance (B greenfield)" + blocking evidence BCI-001 + PSR-001 F-01; checkpoint `next: BCMP-008 Discovery` |

---

## 9. Recommendations

1. **[REC] Ratify ADR-035 — Finance Domain Modernization (B greenfield)**,
   production-anchored to the exact 3-table AR vertical; single BC
   (contract → invoice → payment); retire the 83-file island
   (domains/application/infrastructure finance) in the ADR as vocabulary
   rejection (no code in a READ-ONLY sprint — retirement happens in
   BCMP-008 implementation).
2. **[REC] ADR-035 must ratify:** (a) catalog = FinancialContract /
   Invoice / Payment (+ value objects for statuses/money) mapped D1;
   (b) lifecycle = production states incl. ALL enum labels
   (contractstatus ×4, invoicestatus ×4, paymentmethod ×6) —
   CANCELLED/COMPLETED semantics ratified; (c) vocabulary freeze —
   reject billing_account/cash_session/payment_request/refund/
   credit_transfer/ledger_entry/discount/contact/cash_movement/
   allocation/receipt and 5 fictional consumed events;
   (d) permissions (e.g., billing.view/create/grade-equivalents —
   zero exist today); (e) additive migrations on the 3 tables
   (`version` + `tenant_id` mirror + `_scoped` + delete guards +
   ConflictError + UoW), single head preserved;
   (f) events: only real anchored events (enrollment-anchored
   confirmation semantics, ADR-033 §8 style) with post-commit
   publication; (g) single-writer: Finance owns its 3 tables,
   Enrollment owns enrollments (identity-only, same-tenant 404).
3. **[REC] BCMP-008 implementation scope:** wire the ratified router
   (replacing the unmounted billing router; resolve the documented
   "model issues" by construction), migrate island tests (retire 220)
   and add production-anchored domain/application/API tests; program
   suite re-gated to a new count with arithmetic identity.
4. **[REC] Keep INFO observations** (no findings against the certified
   baseline): island origin tracked at `c5cf391` (ID-008A era,
   pre-BCMP); legacy billing stack origin `58076bc` (v1.0);
   BCMP-PC-001's R-7 mention of "finance GroupPriceSet" refers to the
   same fictional island concept and remains out of scope unless a
   production price artifact appears.

---

## STOP / GO (± final status)

**STOP GATE HIT.** **GO GATE MET (boundary evidence-backed).**

**Verdict: Finance BC boundary = ONE context (Accounts Receivable —
contract → invoice → payment). Proceed to ADR-035 ratification.**
Implementation may only begin after ADR-035 is APPROVED (Execution
Standard, OGR-001 discipline). Repository, schema, runtime, and tests
are **unchanged** by this sprint.

---

## Appendix A — Evidence Inventory (live-verified this sprint)

| Artifact | What was verified |
|---|---|
| `backend/app/main.py` (L14, L73) | billing router commented out — "Legacy billing has model issues" |
| `backend/app/api/v1/billing.py` | 3 endpoints, `/billing` prefix, imports `BillingService` |
| `backend/app/services/billing_service.py` | create_contract (Contract+Invoice pair, status ACTIVE, `INV-{id[:8]}`), get_contract, record_payment; exceptions ContractAlreadyExists/PaymentAmount |
| `backend/app/repositories/billing_repository.py` | Contract/Invoice/PaymentRepository (legacy `BaseRepository`) |
| `backend/app/models/billing.py` | FinancialContract/Invoice/Payment, 3 str-Enum classes, UniqueConstraint (contract_id, number) matching PG, client-side created_at |
| `backend/app/schemas/billing.py` | ContractCreate/Response, PaymentCreate/Response (DZD default) |
| `backend/app/domains/finance` (83 files / 4,787 LOC total across 3 dirs) | aggregates (2), entities (9), events (19 + 8 consumed), value_objects (13), policies (5), repositories (2), services (1), exceptions (1), gateways (2) |
| `backend/app/infrastructure/persistence/finance/tables.py` | 7 fictional tables incl. divergent `payments`; Float money, String enums |
| `backend/app/infrastructure/persistence/finance/billing_account_repository.py`, `cash_session_repository.py`, mappers | fictional-table repos; 0 tenant refs |
| `backend/app/application/finance/{commands,handlers,queries,dtos,gateways,application_service}.py` | fictional command/handler machine; float conversions (`_d2f`) |
| Live PostgreSQL (`edunova` @ localhost:5433) | 34 tables/357 columns; 3 finance tables full column DDL; 6 FKs; 10 indexes; 3 enums (13 labels); row counts (schools=1, finance=0) |
| Live `app.openapi()` | 75 paths, 0 finance |
| Live `alembic heads` / `alembic current` | single head `b5f9d3e7c1a2`, current==head |
| `backend/scripts/seed_identity_roles.py` | 0 finance permission codes |
| `tests/domains|application|infrastructure/finance` | 220 collected tests (island) |
| git history | island tracked from `c5cf391` (ID-008A era); legacy billing from `58076bc` (v1.0); `2ac7157…862daf0` BCMP stage-7 commits |
| `verification/PSR-001_PLATFORM_STABILIZATION_REVIEW.md` (F-01; L23, L54, L88) | BC stacks inert; Finance SK 19 files; billing unmounted documented |
| `verification/BCI-001_IMPLEMENTATION_REPORT.md` | BLOCKED — island infra built against parallel divergent model |
| `PROJECT_STATUS.yaml` | roadmap row "BCMP-008 Finance (B greenfield)" + blocked_evidence BCI-001 + finding_source PSR-001 (F-01); `next:` BCMP-008 Discovery |

*No files were modified in this sprint.*