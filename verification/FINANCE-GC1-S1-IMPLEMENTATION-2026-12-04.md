# Finance `GC-1` / Slice `S1` — Implementation Verification (2026-12-04)

**Status:** IMPLEMENTED · TESTED · PUSHED
**Scope:** Slice `S1` only, as bounded by ADR-048 §7.
**Authorization:** `governance/FINANCE-GC-1-BOARD-RATIFICATION-2026-12-04.md` (owner acting as the Architecture Board representative, 2026-12-04) + `docs/architecture/adr/ADR-048-finance-monthly-billing-cadence.md` (RATIFIED).
**Decision input:** `governance/FINANCE-GC-1-BILLING-CADENCE-DECISION-2026-12-04.md`, `governance/BOARD-RATIFICATION-PACK-FINANCE-GC-1-2026-12-04.md`, `governance/FINANCE-GC-1-MONTHLY-BILLING-TECHNICAL-PROPOSAL-2026-12-04.md`.

---

## 1. What was implemented

| Area | Change |
|---|---|
| Domain | `FinancialContract.monthly_amount` (nullable); `Invoice.period_start` / `period_end` (nullable); `InvoiceIssued` carries the period |
| Arithmetic | `app/application/finance/billing_period.py` — calendar-month bounds, calendar-day pro-ration, half-up rounding at the cent, zero clamp |
| Application | `IssuePeriodInvoicesHandler` (idempotent, manual, `dry_run`); `CreateContractHandler` monthly branch issuing the pro-rated first period plus the one-time fee |
| Persistence | columns + partial unique index `uq_invoice_period_per_contract (contract_id, period_start) WHERE period_start IS NOT NULL` in ORM, `finance_tables`, mapper and repositories (`find_by_contract_period`) |
| API | `POST /finance/billing-periods/{period}/invoices`, gated by the existing `finance.invoice_create`; `monthly_amount` and period fields on the response schemas |
| Migration | `f1i2n3a4n5c6` (down `x1y2z3a4b5c6`) — additive, downgrade-capable, single head |

**Legacy path preserved:** a contract created without `monthly_amount` issues exactly the prior one-shot invoice (`INV-{contract8}`, `base − discount + fee`, no period). Existing rows keep `monthly_amount = NULL` / `period_start = NULL` and are never billed monthly (`Q8`).

## 2. Commits

| Commit | Content |
|---|---|
| `7302082` | Ratification instrument + ADR-048 + ADR index |
| `b86515d` | S1 implementation + migration |
| `cd3aab0` | Tests + Alembic head pins moved to `f1i2n3a4n5c6` |

Pushed to `origin/release/pilot-sprint1-task2-metadata-fix` (`f7b84dc..cd3aab0`).

## 3. Verification (actual results)

| Gate | Result |
|---|---|
| New targeted tests | **33 passed** — arithmetic (month bounds, leap February, invalid periods, pro-ration, half-up, clamp), API (creation pro-ration, next-month issuance, idempotency, creation-month non-duplication, `dry_run`, legacy skip, pause skip, no retroactive billing, invalid period 422, permission 403, tenant isolation), partial-index enforcement |
| Finance subset | **354 passed** (Finance API, refunds, student accounts, application, infrastructure, outbox) |
| Full backend suite | **4915 passed, 4 skipped** (13:16) |
| SQLite migration roundtrip | **PASS** — upgrade `x1y2z3a4b5c6 → f1i2n3a4n5c6`, downgrade, re-upgrade; columns and index appear/disappear exactly |
| PostgreSQL scratch roundtrip | **PASS** — dedicated throwaway container/database (`postgres:17`), never the live `edunova` DB: pre-state 0 columns/0 index; post-upgrade 3 columns + 1 index; downgrade 0/0; re-upgrade 3/1 |
| PostgreSQL index semantics | **PASS** — index definition is `UNIQUE ... USING btree (contract_id, period_start) WHERE (period_start IS NOT NULL)`; two legacy rows with `period_start = NULL` inserted successfully; a second row for `(contract, 2026-02-01)` rejected with `duplicate key value violates unique constraint "uq_invoice_period_per_contract"` |
| Ruff (changed scope) | **PASS** — `All checks passed` |
| Mypy | 28 pre-existing errors in 14 unrelated files (admission, assessment, document engine, outbox); **none in any file changed by S1** |
| Live database | **Not touched**; scratch container and its env file removed after verification |

## 4. Explicitly not implemented (not authorized by ADR-048)

Invoice line items (`FIN-EXP-02`), real arrears/ageing/reminders/carry-forward/year-closing, scheduler/worker, any enum change, payer/family accounts, allocation, pricing, books, entitlement, rewriting existing invoices or contracts, `PaymentRecordedConsumer`, `GroupPriceSet`, `TD-07-A G2`, Finance v1.2 residuals, `FIN-EXP` scope.

## 5. Documented gaps inside the shipped slice

- Issuance is a manual command (`Q5`); no scheduler exists yet.
- No UI surface for `monthly_amount` or a billing-period issuance screen in S1 (backend slice only).
- Overdue stays derived in presentation (`Q6`); no `OVERDUE` enum member and no reminders.
- `monthly_amount` is optional (`BQ-1`); making it mandatory is a later decision after operational verification.
- `GET /finance/student-accounts` keeps its current arithmetic; for monthly contracts `total_amount` remains `base − discount + fee` and may differ from the sum of issued invoices (documented in ADR-048 §8, not changed here).
