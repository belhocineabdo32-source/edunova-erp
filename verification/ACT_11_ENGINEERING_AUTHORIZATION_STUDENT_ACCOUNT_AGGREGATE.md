# EDUNOVA ERP — ENGINEERING AUTHORIZATION — ACT-11 SERVER-SIDE STUDENT-ACCOUNT AGGREGATE

**Date:** 2026-08-24 · **Class:** ENGINEERING AUTHORIZATION (not a product ruling)
**Gate discharged:** `EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` implementation order item 13 — "engineering authorization"
**Scope:** One additive **read-only** endpoint in a FROZEN context (ADR-035). No business rule, no vocabulary, no permission code, no schema change, no write.

---

## 1. Why an authorization is needed at all

ACT-11 adds a **read surface** to the Accounts Receivable context, which ADR-035 froze and ADR-040 re-affirmed. The master plan records the authorization as advisable for exactly one reason, stated in the act's own risk field: *"An aggregate is the most natural place for an unratified Finance rule to appear."* Every blocked Finance figure — outstanding, aging, overdue, delinquency, reminders, pro-ration, installments, line items — is a number you would compute in precisely this kind of endpoint. The authorization exists to state, on the record, which numbers this endpoint is allowed to compute and which it is forbidden to compute.

It is an engineering authorization, not a product ruling. No NOT_DECIDED item is resolved and no owner involvement is required: the plan classifies ACT-11 as READY with **no owner decision** (spec item 5: "**None** — provided the aggregate computes only what the certified chain already supports").

## 2. What is authorized

A **read-only aggregate endpoint**, `GET /finance/student-accounts`, that computes in SQL the three money figures the Student Accounts screen already displays, and returns one row per **financial contract**.

| Property | Authorized value |
|---|---|
| Method / effect | `GET` only. The handler opens no unit of work, calls no repository `add`/`update`, and publishes no event. **Finance writes nothing.** |
| Grain | **One row per contract** — the contract is the account, because the financial obligation belongs to the enrollment (F-2). No merging across contracts, students, guardians or families. |
| Figures | Exactly three, each already shipped and already visible: `total_amount` = `base_amount − discount_amount + registration_fee`; `remaining_amount` = `SUM(invoice.balance)`; `paid_amount` = `SUM(MAX(0, invoice.amount − invoice.balance))`. |
| Source rows | `financial_contracts` and `invoices` only — both Finance-owned. No cross-context SQL join. |
| Permissions | `finance.contract_view` **and** `finance.invoice_view` — both seeded, both existing. **No new permission code.** |
| Tenancy | Tenant-scoped by construction (ADR-027): the aggregate filters on `tenant_id` and can express no cross-tenant total. |
| Schema | None. No column, no index, no table, no migration. |

**On the permission pair.** The two invoice-derived figures are invoice data, so `finance.invoice_view` is the honest gate for them; `finance.contract_view` gates the contract row. Requiring both is *stricter* than the existing `GET /finance/contracts`, which returns nested invoices under `contract_view` alone — so the aggregate cannot disclose a figure its caller could not already assemble. No seeded role holds `finance.contract_view` without `finance.invoice_view`, so the stricter gate locks nobody out in practice.

## 3. What this act explicitly does NOT introduce

This is the operative half of the authorization.

- **No outstanding, aging, overdue, delinquency, reminder, pro-rated or installment figure.** Every one is blocked by GD-1 (GOV-04) and named individually in Product Truth §27 Tier 1. To make this structurally hard rather than merely intended, **the aggregate query does not select `invoices.due_date` at all.** §15.3 records that column as typed by hand and never acted upon; a single column derived from it would implement one side of GD-1 without a ruling.
- **No new status, state or field.** The `UNPAID` / `PARTIALLY_PAID` / `PAID` derivation stays a **client-side presentation concern**, computed from the two figures the aggregate returns. Moving it server-side would put a status the backend has never owned into a frozen context. The endpoint returns money and identity, never a derived status.
- **No line-item breakdown.** BR-FIN-007 is NOT_DECIDED; one scalar amount per invoice is the shipped truth and stays so.
- **No payer field.** E-14 is not decided; the aggregate names no payer, and `guardian_name` is not read.
- **No aggregation across siblings, guardians or a family.** There is no party model and no rule (GOV-02, GOV-10); OD-8 forbids inferring family billing. The endpoint has no grain above the contract.
- **No new permission code, and no relaxation of an existing gate.**
- **No write of any kind, and no change to who may write.** Finance remains single-writer over its own tables; this act adds no writer and removes none.

## 4. Why this introduces no business rule

The three figures are **arithmetically identical** to what `frontend/src/api/financeFormat.ts` has computed on the client since the Operational Finance UX shipped — same formulas, same clamping, same rounding at the display boundary. The act moves *where* the arithmetic runs, not *what* it means. A principal permitted to call the aggregate can already obtain every input to it, row by row, from `GET /finance/contracts`; the endpoint therefore discloses nothing new.

A sum is not a rule. `SUM(balance)` states what the certified payment chain has already recorded; it asserts nothing about when that balance is due, what should happen if it is not paid, or who owes it. Those are the questions GD-1 leaves open, and none of them is answerable from this endpoint's output.

## 5. The dead `OVERPAID` branch

The same act deletes the client-derived `OVERPAID` status from `financeFormat.ts`, the badge variant in `components/ui.tsx`, and the filter option in `StudentAccounts.tsx`.

This removes a capability claim the system cannot honour. F-4 makes overpayment **impossible** by the `amount ≤ balance` invariant, enforced in `Invoice.apply_payment` and re-affirmed by ADR-040. `remaining < 0` is therefore unreachable, and a filter option, a label and a badge colour for it assert a state the backend can never produce. `components/ui.tsx` already carries a comment saying a label for the unreachable client-derived `OVERPAID` is forbidden, while the badge map below it still defines one; the deletion makes the file consistent with its own stated rule. Removing an unreachable branch narrows no owner choice.

## 6. Residual risk, and how it is contained

| Risk | Containment |
|---|---|
| An unratified Finance figure appears in the aggregate (GD-1) | The query selects no `due_date` and no date arithmetic exists in the read model. Pinned by a test asserting the response carries no overdue/aging/outstanding key. |
| The aggregate discloses a figure the caller could not assemble | Gated by `finance.contract_view` + `finance.invoice_view`. Pinned by a test that a principal lacking `finance.invoice_view` is refused. |
| Totals drift from the client join they replace | Pinned by an aggregation test over known rows asserting the exact figures the previous join produced, including the multi-invoice and zero-invoice cases. |
| A total crosses a tenant boundary | Tenant-scoped query. Pinned by a tenant-isolation test. |
| The read surface becomes a write path | `GET` only; no unit of work, no repository write, no event. Pinned by a test asserting the stored rows are unchanged after the call. |
| `OVERPAID` returns by another name | Pinned by a test that no reachable payment history produces a negative remaining, plus the frontend type no longer admits the member. |

## 7. Authorization

**ACT-11 IS AUTHORIZED TO PROCEED** within the scope of §2 and the prohibitions of §3.

Any deviation — in particular any figure derived from `due_date`, any status field returned by the backend, any grain above the contract, any new permission code, or any write — is **outside this authorization** and requires a fresh one.

```
CLASS                        = ENGINEERING AUTHORIZATION
OWNER DECISION REQUIRED      = NONE
NOT_DECIDED ITEMS RESOLVED   = NONE
BUSINESS RULES INTRODUCED    = NONE
VOCABULARY INTRODUCED        = NONE
PERMISSION CODES INTRODUCED  = NONE
SCHEMA / MIGRATION CHANGE    = NONE
WRITES INTRODUCED            = NONE
SINGLE-WRITER DISCIPLINE     = UNCHANGED
EXISTING ROUTES REMOVED      = NONE
AUTHORIZED                   = YES
```
