# ADR-048 — Finance Monthly Billing Cadence (`GC-1 = B`)

| | |
|---|---|
| **Status** | **RATIFIED — ARCHITECTURE BOARD (PROJECT OWNER) — 2026-12-04** |
| **Date** | 2026-12-04 |
| **Governing** | ADR-035 (Finance = Accounts Receivable single BC); ADR-040 (refunds); ADR-046/ADR-047 (Finance owns monetary truth; payment amount does not derive lessons — SD-026-C); ADR-027 (tenancy); ADR-028 §9/§12 (tenant-scoped repos, additive-only schema) |
| **Decision record** | `governance/FINANCE-GC-1-BILLING-CADENCE-DECISION-2026-12-04.md` (owner business decision + `Q1…Q10`) |
| **Board pack** | `governance/BOARD-RATIFICATION-PACK-FINANCE-GC-1-2026-12-04.md` (`R-1…R-12`, `BQ-1…BQ-7`) |
| **Ratification instrument** | `governance/FINANCE-GC-1-BOARD-RATIFICATION-2026-12-04.md` |
| **Design** | `governance/FINANCE-GC-1-MONTHLY-BILLING-TECHNICAL-PROPOSAL-2026-12-04.md` |
| **Type** | Domain Extension (additive: 3 nullable columns + 1 partial unique index; zero changes to enums, zero rewrites) |
| **Implementation** | **S1 AUTHORIZED** — bounded by §7; everything else explicitly out |

**ملخّص عربي.** يعتمد هذا القرار الفوترة **الشهرية المتكرّرة** لكل تسجيل نشط كما هو موثّق في `BR-FIN-001/003/006/013–015`، بعد أن كان المنفَّذ فاتورة واحدة عند التعاقد. يحسم المالك قرار الأعمال `GC-1 = B` ويوقّع الأسئلة الفرعية العشرة. التنفيذ مقتصر على الشريحة `S1` (حقل شهري صريح + دورة على الفاتورة + أمر إصدار يدوي idempotent + migration إضافية + اختبارات)، وكل ما هو أبعد من ذلك (بنود الفاتورة، المتأخرات الفعلية، التذكيرات، الترحيل، المجدول، الدافع، التخصيص، التسعير، الكتب) يبقى خارج النطاق.

---

## 1. Context

Finance is the certified Accounts Receivable BC (ADR-035): `financial_contracts → invoices → payments`, four live aggregates with refunds (ADR-040), 13 paths / 15 operations, nine permission codes. The shipped behaviour is **one invoice per contract, issued at contract creation** (`CreateContractHandler`), with `amount = base − discount + registration_fee` and `balance = amount`.

The documented, never-retired rule is **monthly recurring billing**: every active enrollment produces an invoice per billing period, with `billing_period_days = 30`, `payment_due_days = 15`, and pro-ration on mid-period activation (`BR-FIN-001/003/006`; `BillingPolicy` in `EDUNOVA_PRODUCT_TRUTH_V3` §15.4/§16.2). `BR-FIN-013` describes `OVERDUE → reminders → DelinquencyPolicy`. `GC-1` in the deep audit records this as the largest silent divergence; `GD-1`/`GOV-04` left the cadence undecided. `OD-6` explicitly abstained.

On 2026-12-04 the owner decided `GC-1 = B` — **monthly recurring billing as documented** — and signed ten sub-questions. The Architecture Board (Project Owner acting as the Board representative, as instructed in session) ratified the decision package and authorized implementation of Slice **S1**.

## 2. Problem

The one-shot invoice is the **contract total**, so there is no recurring obligation and therefore no basis for arrears, reminders, ageing, partial periods, or a monthly account view. Implementing any of those on top of a one-shot invoice would invent a financial fact the domain does not hold.

## 3. Decision

Ratify **monthly recurring billing** as documented. The one-shot invoice becomes **transitional**, not the model. The documented rules `BR-FIN-001/003/006/013–015` remain in force.

The ten sub-decisions `Q1…Q10` are ratified as follows:

| # | Decision | Ratified value |
|---|---|---|
| `Q1` | Period anchor | **Calendar month** (1 → last day) |
| `Q2` | Pro-ration basis | **Calendar days**; never attendance |
| `Q3` | Due date | **Issue date + 15 days** |
| `Q4` | Pause / resume | Pause stops future invoices; **no retroactive credit**; resume from the next period |
| `Q5` | Issuer | **Manual command first**; design must be schedulable later without behaviour change |
| `Q6` | Overdue | **Derived in presentation**; no `OVERDUE` enum member |
| `Q7` | Amount semantics | **Explicit `monthly_amount`**; `base_amount` semantics unchanged |
| `Q8` | Existing contracts | **No retroactive billing**; only contracts with `monthly_amount` are billed |
| `Q9` | Repetition | Registration fee **once**; discount **per period** |
| `Q10` | Currency | Two decimals; **half-up** rounding at the line boundary |

Board questions `BQ-1…BQ-7` are ratified with their recommendations (§4).

## 4. Board decisions (`BQ-1…BQ-7`)

| # | Question | Decision |
|---|---|---|
| `BQ-1` | Is `monthly_amount` mandatory for new contracts? | **Optional in S1**; mandatory later after operational verification |
| `BQ-2` | Discount in a partial period | **Pro-rate the net** (`monthly − discount`) |
| `BQ-3` | Source of pause state | **Read `enrollment.status`** (reference-only; Finance never writes enrollments) |
| `BQ-4` | Invoice numbering | **`INV-{contract8}-{YYYYMM}`** |
| `BQ-5` | Batch transaction | **One commit** for the issuance batch |
| `BQ-6` | `dry_run` in the API | **Yes — read-only preview** |
| `BQ-7` | Changing `monthly_amount` later | **Takes effect from the next period**; no retroactive restatement |

## 5. Data model (additive only)

- `financial_contracts.monthly_amount NUMERIC(12,2) NULL` — the explicit monthly fee.
- `invoices.period_start DATE NULL`, `invoices.period_end DATE NULL` — the billing period.
- Partial unique index `uq_invoice_period_per_contract (contract_id, period_start) WHERE period_start IS NOT NULL` — idempotency without touching legacy rows (which keep `period_start = NULL`).
- **No** change to `invoices.amount/balance/status`, `payments`, `refunds`, any enum, or any other table.

A contract with `monthly_amount = NULL` is never billed monthly — this is how existing contracts are grandfathered with zero retroactive effect (`Q8`).

## 6. Issuance

`IssuePeriodInvoices(tenant, period[, dry_run])`:

1. Validate `period` as `YYYY-MM`.
2. Load `ACTIVE` contracts of the tenant with `monthly_amount IS NOT NULL`.
3. For each contract:
   - Skip if the contract did not exist in the period (`created_at > period_end`).
   - Skip if the enrollment is not `ACTIVE` at issuance (counts as skipped).
   - Skip if an invoice already exists for `(contract_id, period_start)` (idempotency).
   - `net = monthly_amount − discount_amount`; `amount = round_half_up(net × billable_days / days_in_month, 2)`; `billable_days` starts at `max(period_start, activation_date)`.
   - Add `registration_fee` **only when the contract has no prior invoice**.
   - Clamp negative results to `0.00`.
   - `due_date = issue_date + 15`; `number = INV-{contract8}-{YYYYMM}`.
4. Persist all invoices in **one commit**; publish `InvoiceIssued` post-commit.
5. `dry_run` returns the same summary without writing.

The **first** invoice of a contract created with `monthly_amount` is issued by `CreateContractHandler` as the pro-rated current period plus the registration fee, so the creation month is never double-billed. A contract created **without** `monthly_amount` keeps the exact legacy one-shot behaviour.

## 7. Authorized scope (S1) and explicit exclusions

**In scope:** the three nullable columns, the partial unique index, `IssuePeriodInvoices`, `POST /finance/billing-periods/{period}/invoices` gated by the existing `finance.invoice_create`, one additive migration, and tests.

**Out of scope, and NOT authorized by this ADR:** invoice line items (`FIN-EXP-02`), real arrears/ageing/reminders/carry-forward/year-closing, a scheduler/worker, any enum change, payer/family accounts, allocation, pricing, books, entitlement, rewriting existing invoices or contracts, `PaymentRecordedConsumer`, `GroupPriceSet`, `TD-07-A G2`.

## 8. Consequences

- `BR-FIN-001/003/006/013–015` become implementable; overdue stays derived until a separate decision adds reminders.
- The account view (`GET /finance/student-accounts`) keeps its current arithmetic; for monthly contracts `total_amount` remains `base − discount + fee` and may differ from the sum of issued invoices. The UI impact is documented, not implemented, in S1.
- Existing tests and contracts are untouched because the new path requires `monthly_amount` and the legacy path is preserved byte-for-byte.
- Reversal is operational: stop calling the command, or downgrade the additive migration; no data is rewritten.

## 9. Compliance notes

- **ADR-046/ADR-047:** Finance remains the monetary-truth owner; Enrollment owns entitlement; the monthly amount does not derive lesson counts (`SD-026-C`). No entitlement or attendance is read.
- **ADR-027:** tenant from `ICurrentUser`; repositories stay tenant-scoped.
- **ADR-028 §12:** additive-only schema; no rewrite.
- **ADR-040:** refunds unchanged; invoice status remains untouched by refunds.

---

**End. `RATIFIED — S1 AUTHORIZED — SCOPE BOUNDED BY §7`.**
