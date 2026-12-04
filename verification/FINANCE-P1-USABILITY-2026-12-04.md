# Finance P1 — Usability Completion of Slice `S1` — Verification (2026-12-04)

**Status:** IMPLEMENTED · TESTED · LOCAL COMMIT (not pushed)
**Scope:** P1 only — the five items fixed by the owner in session:
1. `ContractForm` optional `monthly_amount`.
2. Period columns + derived **Overdue** badge (no enum) in invoice list/detail/contract detail.
3. Billing-period issuance screen (`dry_run` preview → issue) + route/nav entry.
4. `student-accounts` arithmetic for monthly contracts.
5. Regression tests.
**Authorization:** `governance/FINANCE-V1-SCOPE-BASELINE-2026-12-04.md` (P0 + P1 only).
**No schema, migration, enum, permission or endpoint was added.** The screen calls the existing `POST /finance/billing-periods/{period}/invoices`, gated by the existing `finance.invoice_create`.

---

## 1. What changed

| Area | Change |
|---|---|
| Contract form | Optional **Monthly amount** field; blank keeps the legacy one-shot contract, a value sends `monthly_amount` (validated `>= 0`) |
| Contracts list | Replaced unchecked “Course price” column with **Base amount** + a **Billing** column (`Monthly · 3,000 DA` / `One-shot`) |
| Invoices list | **Period** column (`period_start → period_end`) and derived **Overdue** badge |
| Invoice detail | **Period** item and derived **Overdue** item |
| Contract detail | **Monthly amount** item when present; period + derived overdue columns; `Total` now uses the monthly-aware total |
| Billing periods | New `/finance/billing-periods` screen: month picker, **Preview** (`dry_run=true`), **Issue invoices** (confirm → `dry_run=false`), issued/skipped/inactive summary |
| Student accounts | Backend read model: monthly contracts report `SUM(issued invoices.amount)` as `total_amount`; legacy contracts keep `base − discount + fee` |
| Shared helper | `contractTotal` is monthly-aware; new `isInvoiceOverdue` (PENDING/PARTIALLY_PAID, positive balance, due date strictly before today) |

**Legacy behaviour preserved:** contracts with `monthly_amount = NULL` still show the contract price before any invoice exists, still issue the one-shot invoice, and their invoice rows show `—` for the period. `isInvoiceOverdue` is presentation-only: no `OVERDUE` status member exists or was added.

## 2. Commits

| Commit | Content |
|---|---|
| `bf91885` | P0 — signed V1 scope baseline + FIN-007 reconciliation note |
| _this commit_ | P1 — UI usability + monthly-aware student-account total + tests |

## 3. Verification (actual results)

| Gate | Result |
|---|---|
| Targeted Finance backend | **190 passed** (`test_finance_api.py`, `test_finance_student_accounts_api.py`, `test_finance_monthly_billing_api.py`, `tests/application/finance`, `tests/domains/finance`, `tests/infrastructure/finance`) |
| New backend regression | monthly contract total equals the sum of issued invoices and differs from the legacy `950.00` formula |
| Frontend suite | **969 passed** (64 files), including 4 new `financeFormat` tests and 4 new `BillingPeriods` tests |
| Frontend typecheck | **PASS** — `tsc -b --noEmit` clean |
| Ruff (changed backend scope) | **PASS** — `All checks passed` |
| Mypy (changed file) | no error in `student_account_read_model.py`; only the 2 pre-existing `enrollment/handlers.py` errors pulled in by imports |
| Full backend suite | **4,916 passed, 4 skipped** (12:25) |

## 4. Explicitly not implemented

P2 (`FIN-EXP-02` invoice lines, `FIN-EXP-05` audited discount), P3 policy closures, `F-DP-01…06`, payer/family accounts, allocation, cash sessions, books, arrears/reminders, scheduler, new permissions, new endpoints, new schema, enum changes, `PaymentRecordedConsumer`, `GroupPriceSet`, `TD-07-A G2`, Finance v1.2 residuals.

## 5. Known limits inside P1

- Overdue is computed in the browser from `due_date`; it is not stored, not queried, not reminded.
- Issuance remains manual; there is still no scheduler.
- A monthly contract’s `total_amount` grows with each issued period — by design, since a monthly contract has no fixed total.
