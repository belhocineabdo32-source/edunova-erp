# BCMP-008 — Finance Domain Modernization: Implementation Report

| | |
|---|---|
| **Sprint** | BCMP-008 (Finance BC — Accounts Receivable) |
| **Governance** | ADR-035 (APPROVED — FROZEN); `verification/BCMP-008_DISCOVERY_REPORT.md` (STOP GATE hit → ADR required; GO GATE met) |
| **Status** | **IMPLEMENTATION COMPLETE — READY FOR BCMP-008R** |
| **Branch** | `chore/tech-003-repository-hygiene` |
| **Baseline** | 2,204 passed / 0 failed (HEAD `862daf0`, includes the 220-finance-island suite) |
| **Final** | **2,020 passed / 0 failed** (post-implementation) |

---

## 1. Executive Summary

BCMP-008 executed the Finance Domain Modernization **exactly per ADR-035**: the
Finance DDD island (`app/domains/finance` aggregates 2 / entities 9+ / events
19+8 consumed / policies 2 / repositories 8 / services / value_objects 13 —
83 files / 4,787 LOC tenant-blind) plus the dead legacy billing surface
(`app/api/v1/billing.py` never mounted — "Legacy billing has model issues",
`BillingService`, `BillingRepository`, `billing` schemas/exceptions) were
retired, and the single sanctioned **Finance BC (Accounts Receivable)** was
built directly on the three live production tables
(`financial_contracts` → `invoices` → `payments`) with an additive-only
migration (`c9d4e5f6a7b8`: `tenant_id` + `version` per table, backfilled from
`school_id`, three tenant indexes; **no new tables, enums, FKs or drops**).

The ratified vertical follows the eight previously certified BC patterns
(BCMP-001..007): tenant-by-construction aggregates (created **ACTIVE** — legacy
production truth), zero-translation mappers writing **both** `school_id` and
`tenant_id` from the aggregate tenant, tenant-scoped commit-free
version-guarded repositories (`ConflictError` on stale UPDATE), 3
ratified commands + 7 ratified queries + 1 reference validator (legacy
`EnrollmentRepository` reader; school_id parity → 404), 10 permission-gated
endpoints replacing the dead `/billing` surface, post-commit event publication
(6-event frozen catalog — ContractCreated / ContractActivated† /
ContractCancelled / InvoiceIssued / PaymentRecorded / InvoiceSettled, †
catalog-only — no DRAFT activation command).

**No rejected island concept survived**: no billing accounts, no cash
sessions, no ledger, no refunds, no payment requests, no credit transfers, no
group-price policies, no gateways (the island's `GroupPriceGateway` is
rejected); the 7 fictional tables are never created; the fictional identifier
classes (`BillingAccountId`, `CashSessionId`, `PaymentRequestId`) were
evicted from the shared identifier module; no `finance.*.delete` permission
exists (CANCELLED/PAID are terminal — ADR-034 §9 veto precedent).

**All gates green**: pytest **2,020/0** (arithmetic exact: 2,204 − 225 − 46 −
9 + 92 + 4), ruff (app clean; tests = frozen 11-site baseline, 0 finance
errors), mypy **540 files** (was 591 — island deleted), compileall,
configure_mappers, OpenAPI **83 paths / 113 methods** (was 75; +8 unique
finance paths = 10 endpoints), alembic **single head** `c9d4e5f6a7b8` with
PG + sqlite roundtrips (backfill, downgrade, idempotent re-upgrade) and
**live-PG runtime smoke** (create/duplicate-409/partial/PAID/cancel-guard-409/
ownership-403/legacy-billing-absent/PG-truth).

---

## 2. Phase 1 — Island + Dead-Surface Retirement (ADR-035 §3/§13)

### 2.1 Zero-consumer / import / runtime audits (executed before deletion)

| Audit | Evidence | Result |
|---|---|---|
| Zero-consumer | `grep -rln` of island imports across `app/` + `scripts/` (`app/services/billing_service.py` had **0 importers**) | Island + legacy billing surface had no runtime consumers |
| Runtime wiring | `app/main.py`: `# from app.api.v1.billing import ...  # Legacy billing has model issues` | billing router never mounted — dead surface |
| Island test collection | `pytest --collect-only` on the 5 island test files (HEAD worktree) | 225 tests (136 domain + 61 application + 23 infrastructure + 5 integration) |
| Fictional tables | The island's 7 fictional tables (`billing_accounts`, `payment_requests`, `payments` ⚠ name-collision with the live production table, `refunds`, `credit_transfers`, `ledger_entries`, `cash_sessions`) **never existed in live PostgreSQL** — ZERO of them present in `information_schema` (Discovery M-4; ADR-035 §1). Confirmed again at BCMP-008A: 34 public tables, 0 island tables, 0 rows in the 3 production tables. | never created, never referenced by production code |

### 2.2 Deletions

- `app/domains/finance/` — island aggregates/entities/events (incl. `consumed/`)/exceptions/policies/repositories/services/value_objects — retired wholesale
- `app/application/finance/` — island `application_service.py` + `gateways.py` retired (ratified `commands.py`/`dtos.py`/`queries.py`/`handlers.py` rewritten in Phase 3/5)
- `app/infrastructure/persistence/finance/` — island `tables.py`/`mappers.py`/`repositories.py` retired (rewritten in Phase 4)
- `app/api/v1/billing.py` — dead router (never mounted; comments in `main.py` removed, router replaced by `/finance`)
- `app/services/billing_service.py`, `app/repositories/billing_repository.py`, `app/schemas/billing.py`, `app/exceptions/billing.py` — legacy billing surface
- Island tests: `tests/domains/finance` (136), `tests/application/finance` (61), `tests/infrastructure/finance` (23), `tests/integration/test_finance_integration.py` (5) — **225 tests retired**
- `tests/domains/shared/test_read_repository.py` — island contract rows `("billing_account", ...)` + `("cash_session", ...)` removed; **3 production-anchored finance rows added** (net +4 collect)
- `app/domains/shared/identifier.py` + `__init__.py` — fictional identifier classes `BillingAccountId` / `CashSessionId` / `PaymentRequestId` evicted (ADR-035 §3 vocabulary freeze); 9 test items removed from `test_identifier.py` / `test_id_generator.py`
- Framework-independence walk: 46 parametrizations over deleted island domain files retired (346 → 300)

### 2.3 Kept (catalog, prior-BC precedent)

- `app/models/billing.py` — legacy ORM catalog (read-model surface registered on `Base.metadata`); **gained the additive `tenant_id` + `version` columns** (BCMP-002/003/004/005 precedent — sqlite API-test schema parity with the migration)
- `app/repositories/enrollment_repository.py` — frozen frozen reader for the reference validator (Enrollment owns `enrollments`; single-writer discipline)

---

## 3. Phase 2 — Additive Migration (ADR-035 §8)

`alembic/versions/c9d4e5f6a7b8_bcmp008_finance_modernization.py`
(`down_revision = b5f9d3e7c1a2` — single head preserved):

| Table | Additive columns | Index |
|---|---|---|
| `financial_contracts` | `tenant_id` STRING(36) NOT NULL (backfilled from `school_id`), `version` INTEGER NOT NULL server_default '1' | `ix_financial_contracts_tenant_id` |
| `invoices` | same | `ix_invoices_tenant_id` |
| `payments` | same | `ix_payments_tenant_id` |

No new tables / enums / FKs (`contractstatus`, `invoicestatus`, `paymentmethod`
were created by the initial schema; FK chain contracts → invoices → payments +
enrollment/school anchors unchanged — verified 53 FKs across the schema before
and after). Downgrade drops exactly the 3 indexes + 3×2 columns. Roundtrip
proved on throwaway PG (legacy row seeded pre-upgrade → backfilled `tenant_id =
school_id`, `version = 1`) and sqlite; dev DB upgraded to head with zero rows
in the 3 tables (backfill is a no-op there).

---

## 4. Phase 3 — Ratified Domain (ADR-035 §4/§5)

- `identifiers.py` — `FinancialContractId` / `InvoiceId` / `PaymentId`
- `exceptions/` — `InvalidFinanceStateError` (state conflicts → 409), `InvalidFinanceResultError` (result invariants → 400)
- `value_objects/` — `ContractStatus` (ACTIVE → CANCELLED ratified edge only; created ACTIVE — legacy truth), `InvoiceStatus` (PENDING → PARTIALLY_PAID → PAID), `PaymentMethod` (6 labels verbatim)
- `events/` — 6-event frozen catalog with `tenant_id` on every event: `ContractCreated`, `ContractActivated` (class retained, **never emitted** — no DRAFT activation command), `ContractCancelled`, `InvoiceIssued`, `PaymentRecorded`, `InvoiceSettled`
- `entities/` — `FinancialContract.create` (ACTIVE; total invariant `base − discount + fee ≥ 0`), `Invoice.create` (PENDING; balance = amount), `Invoice.apply_payment` (balance reduction; **PAID exactly at balance == 0** → `InvoiceSettled`; version increments), `Payment.create` (PaymentRecorded; `paid_at` UTC)
- `repositories/` — 3 ABCs on `IReadRepository` (certified repo standard; financial_contract/invoice/payment rooms added to the certified contract list)

## 5. Phase 4 — Infrastructure (ADR-035 §8/§9)

- `finance_tables.py` — core table shapes 1:1 with the live tables + additive `tenant_id`/`version`, `PgEnum(create_type=False)` for the 3 live PG enums (no enum creation)
- `finance_mapper.py` — zero-translation; **writes both `school_id` and `tenant_id` from the aggregate tenant** (BCMP-004 precedent — validated on PG: no drift), restores `_version`/`_base_version`
- 3 repositories (`SqlAlchemyFinancialContractRepository` / `Invoice` / `Payment`) — tenant-scoped `_scoped()`, unscoped writes refused (`ValueError`), version-guarded UPDATE → `ConflictError`, **commit-free** (UoW-owning controller pattern)

## 6. Phase 5 — Application (ADR-035 §5/§6)

- `commands.py` — `CreateContractCommand` / `CancelContractCommand` / `RecordPaymentCommand` (one command per lifecycle edge — Execution Standard)
- `handlers.py` — `_FinanceReferenceValidator` (legacy `EnrollmentRepository`, school_id parity → 404; cross-tenant enrollment → 404); per-enrollment duplicate → `ConflictError` 409 (legacy `ContractAlreadyExistsException` parity); cancel guards via payment COUNT probe → 409 (delete guard); `_handle_domain_error` (State→409, Result→400); handlers use `SessionUnitOfWork` + `InMemoryEventPublisher` — **events published post-commit only**
- `queries.py` + DTOs — `ListContracts`, `GetContractById`, `GetContractByEnrollment` (legacy router parity), `ListInvoices`, `GetInvoiceById`, `ListInvoicesByContract`, `ListPaymentsByInvoice`; `ContractDTO` (invoices), `InvoiceDTO` (payments), `PaymentDTO`

## 7. Phase 6 — API Cut-Over (ADR-035 §10)

`app/schemas/finance.py` (ContractCreate with DZD default + `extra="forbid"`; PaymentCreate with amount > 0; responses expose `school_id` as the tenant mirror; **no `version` exposed**, ADR-028 P4) + `app/api/v1/finance.py` mounted in `main.py` (billing comments removed).

| Endpoint | Gate(s) | Notes |
|---|---|---|
| `GET /finance/contracts` | `finance.contract_view` | tenant-scoped list |
| `POST /finance/contracts` | `finance.contract_create` **AND** `finance.invoice_create` | 201; ACTIVE contract + PENDING invoice pair (`INV-{id[:8].upper()}`, amount = base − discount + fee); enrollment parity 404; duplicate 409; negative total 400 |
| `GET /finance/contracts/{id}` | `finance.contract_view` | + ownership probe → 403 (ID-008A) |
| `POST /finance/contracts/{id}/cancel` | `finance.contract_cancel` | ACTIVE → CANCELLED terminal; payment guard → 409 |
| `GET /finance/enrollments/{eid}/contract` | `finance.contract_view` | legacy `/billing/enrollments/...` parity |
| `GET /finance/invoices` | `finance.invoice_view` | tenant-scoped list |
| `GET /finance/invoices/{id}` | `finance.invoice_view` | + ownership probe → 403 |
| `GET /finance/contracts/{id}/invoices` | `finance.invoice_view` | + ownership probe → 403 |
| `POST /finance/invoices/{id}/payments` | `finance.payment_record` | 201; overpayment 400; bad method 422 (schema) / 400 (handlers, defense-in-depth); balance → 0 ⇒ PAID |
| `GET /finance/invoices/{id}/payments` | `finance.payment_view` | + ownership probe → 403 |

**No `finance.*.delete` permission** (CANCELLED/PAID terminal; ADR-034 §9
veto precedent). Permission family seeded in both `super_admin` (informational
— BR-AUTHZ-07) and **School Admin** blocks of
`scripts/seed_identity_roles.py`.

## 8. Tests

92 new tests across 5 files: `tests/domains/finance` (24), `tests/application/
finance` (21), `tests/infrastructure/finance` (16 — conftest + repository
round-trip/scoping/version-guard), `tests/api/business/test_finance_api.py`
(31 — authorization, lifecycle, error mapping, tenant isolation, schema
boundary, billing cut-over). `read_repository` certified contract list now
includes financial_contract / invoice / payment.

## 9. Quality Gates (all measured live)

| Gate | Result |
|---|---|
| pytest | **2,020 passed / 0 failed** — arithmetic: 2,204 (HEAD) − 225 (island) − 46 (framework walk) − 9 (fictional identifiers) + 92 (new) + 4 (read_repository net) = 2,020 ✓ |
| ruff | app/**scripts** clean; tests = frozen 11-site baseline; **0 finance errors** |
| mypy | **540 source files**, no issues (was 591 — island retired) |
| compileall / configure_mappers | clean / OK |
| OpenAPI | **83 paths / 113 methods** (was 75); 8 unique finance paths = **10 endpoints**; 0 `/billing` |
| alembic | single head `c9d4e5f6a7b8`; PG + sqlite roundtrips PASS; dev DB at head (3 tables, 0 rows, columns present) |
| Live-PG smoke | create → ACTIVE + invoice pair ✓, duplicate 409 ✓, partial → PARTIALLY_PAID (balance 990.00) ✓, cancel-after-payment 409 ✓, full → PAID balance 0 ✓, ownership 403 ✓, `/billing` absent ✓, PG truth (school_id == tenant_id, version=1) ✓ |

## 10. ADR-035 Deliverable Traceability

| ADR-035 requirement | Delivered |
|---|---|
| Finance = one BC (AR) on the 3 live tables | ✓ §4/§7 |
| Canonical catalog verbatim (core columns) | ✓ Phase 4 |
| Lifecycle = production states only | ✓ §4 (ACTIVE; CANCELLED terminal; PAID at balance 0) |
| v1 events (6, tenant_id, post-commit) | ✓ Phase 3/5 |
| Island + fictional table retirement | ✓ Phase 1/2 |
| Additive migration (tenant_id/version/delete guards/single head) | ✓ Phase 2 |
| Certified repo standards (scoped/commit-free/ConflictError/delete-guard/IReadRepository) | ✓ Phase 4 |
| Permission family `finance.contract_view/create/cancel` + `finance.invoice_view/create` + `finance.payment_record/view`; **no deletes** | ✓ Phase 6/§7 |
| D1 — NO ACL (zero-translation) | ✓ mapper + `school_id` mirror |
| Enrollment reference-only identity anchor (no Group/Teaching/Admission coupling) | ✓ `_FinanceReferenceValidator` |
| Billing router re-wired (resolved additively) | ✓ Phase 6 |
| Refunds deferred v1.1 (C9 / ADR-022-N4) | ✓ untouched (no refund vocabulary) |

---

*Evidence-backed: every figure above was measured from live source, PG,
alembic, OpenAPI, pytest and git in this sprint. No commit made — stage-7
commit pending BCMP-008R certification.*