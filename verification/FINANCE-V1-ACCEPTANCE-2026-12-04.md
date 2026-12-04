# Finance V1 — Acceptance Completion — 2026-12-04

**Status:** `IMPLEMENTED — VERIFIED — AWAITING PUSH APPROVAL`
**Scope authorized:** the owner selected **“Finance V1 now”** in session on 2026-12-04:
P2-4 (student names), P2-5 (Receipts error/empty separation), and an end-to-end
Finance V1 verification. No Finance v1.1, no Finance v1.2, no schema, migration,
API shape, permission, `PaymentRecordedConsumer`, `GroupPriceSet`, or book sale.

---

## 1. What the evidence says

| Finding | Prior record | This pass |
|---|---|---|
| **P2-4** — Finance screens do not resolve student names | `PA-01-ACCEPTANCE-DELTA §4` marks it **CLOSED** | **VERIFIED CLOSED.** `GET /finance/contracts` and `GET /finance/student-accounts` return every row (no pagination); `ContractsList` and `StudentAccounts` walk `/enrollments` and `/students` with `fetchAllPages`. `ContractsList.pagination.test.tsx` pins a contract whose enrollment is on page two. |
| **P2-5** — Receipts hang on loading / error reads as empty | `PA-01-ACCEPTANCE-DELTA §4` marks it **CLOSED** | **The list path was not actually closed.** On a failed `GET /receipts`, `receipts` stayed `null`, so the screen showed “Loading receipts…” forever and never an error. **Corrected here.** |

The earlier delta claim is left in place as the record of that date; this section
supersedes its currency for P2-5 only.

## 2. What changed

`frontend/src/screens/ReceiptsList.tsx`:

- a failed list read now sets a dedicated `listError` and leaves the loading
  state;
- the three states are distinct: **error** · **loading** · **empty**;
- `error` for actions (save/download) is kept separate from `listError`, so a
  failed action does not erase a successfully loaded list;
- the duplicate `GET /templates` round-trip is removed (the `Promise.all`
  result is now used).

`frontend/src/screens/T5Receipts.test.tsx`:

- new regression test: a `404` list read surfaces the backend message, does
  **not** show “Loading receipts…”, and does **not** show “No receipts”.

## 3. Verification

| Gate | Result |
|---|---|
| Frontend — full suite | **958 passed / 62 files** |
| Frontend — typecheck (`tsc -b --noEmit`) | **exit 0** |
| Frontend — targeted Finance slice | **37 passed / 6 files** |
| Backend — Finance V1 (`test_finance_api`, `test_finance_student_accounts_api`, `test_refund_api`, `test_t5_receipts_api`, application/domain/infrastructure finance) | **183 passed** |

The Finance API tests build their own temporary SQLite database; no live
`edunova`, no `edunova_test`, no Alembic run, and no migration in this pass.

## 4. What is explicitly not included

- Finance v1.1 (payer/family, allocation, pricing, books bridge, discounts,
  prepaid cycle, monthly billing) — `OPEN` in
  `governance/FINANCE-BUSINESS-TRUTH-RECONCILIATION-V1.1.md` and gated by
  owner/Board decisions.
- Finance v1.2 — still not ratified/authorized.
- `PaymentRecordedConsumer` — remains inactive; `F-DP-06` Board ratification
  still pending.
- `GroupPriceSet` / TD-07-A G2 — `F-DP-03` sub-questions and G1 still pending.
- Book sales/pricing/inventory — `F-DP-04`/`F-DP-05` and Q-B1/Q-B4/Q-B8 open.

No schema, migration, API contract, permission, role, seed, or business rule was
created or changed.

---

**End of record. No business ratification, Board decision, or implementation
authorization is implied beyond the owner-selected Finance V1 scope.**
