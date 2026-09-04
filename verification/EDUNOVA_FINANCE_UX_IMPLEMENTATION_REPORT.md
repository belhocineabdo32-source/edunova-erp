# EduNova — Finance UX Implementation Report

Act: FINANCE UX IMPLEMENTATION (frontend-first, bounded, verified)
Date: 2026-08-22

---

## A. Pre-state

- Repository root: `edunova-erp/` (the outer workspace `.git` folder is empty and is NOT a repository).
- Branch: `feat/frontend-ux-01`
- HEAD: `b506d9d0ab37460da4a2221a9a9ec3d4d6631019` — `feat(frontend): add UX-03 reception workspace`
- Staged: NONE (`git diff --cached` empty before and after this act).
- Alembic head: `d4e5f6a7b8c9` (unchanged).
- Protected DB counts (pre):
  `students=20 enrollments=22 groups=7 contracts=1 invoices=1 payments=0 refunds=0 receipts=0`
- A previous session had already created `StudentAccounts.tsx`, `financeFormat.ts`,
  `StudentAccounts.test.tsx` and the `/finance/accounts` route as uncommitted working-tree
  files. This act inspected them against the live code, completed them, and fixed the
  remaining UX violations found by audit.

## B. Existing Finance contracts (used as-is — none invented)

From `backend/app/api/v1/finance.py` and `frontend/src/api/client.ts`:

| Endpoint | Permission |
|---|---|
| GET  /finance/contracts | finance.contract_view |
| POST /finance/contracts | finance.contract_create |
| GET  /finance/contracts/{id} | finance.contract_view |
| POST /finance/contracts/{id}/cancel | finance.contract_cancel |
| GET  /finance/enrollments/{enrollment_id}/contract | finance.contract_view |
| GET  /finance/invoices, /finance/invoices/{id} | finance.invoice_view |
| POST /finance/invoices/{id}/payments | finance.payment_record |
| POST /finance/refunds | finance.refund_create |
| POST /receipts/generate, GET /receipts/{id}(+download) | receipt.generate / receipt.view / receipt.download |

No new endpoints were required. No backend aggregation was added; the account
roll-up is composed client-side from `GET /finance/contracts` (which embeds
invoices and payments) plus the existing reference lists.

## C. Student Account UX (primary surface)

- Route: `/finance/accounts` (`StudentAccounts.tsx`), linked in the sidebar as
  "Student Accounts" (gated by `finance.contract_view`).
- Each card shows: student name (link to Student 360), Arabic name when present,
  academic context (Subject · Program · Level · Group), Course price / Paid /
  Remaining in `60,000 DA` format, a derived status badge, `+ Add Payment`,
  and links to Contract, Invoice, and Student 360.
- Search: bounded client-side lookup by name/student code, consistent with the
  existing `studentSearch` pattern. When 100 students are loaded (the backend
  list cap) an honest note is displayed: "Name search covers the first 100
  students loaded — open Students for a full search."
- Filters: All / Unpaid / Partially paid / Paid / Overpaid (derived statuses only).

### Financial status derivation (documented)

The backend exposes no single account status field. Status is derived in
`financeFormat.ts` from existing invoice figures:

- remaining = Σ invoice.balance; paid = Σ max(0, invoice.amount − invoice.balance)
- remaining < 0 → OVERPAID; paid > 0 ∧ remaining = 0 → PAID;
  paid > 0 ∧ remaining > 0 → PARTIALLY PAID; otherwise UNPAID.
- Rendered through `financeStatusLabel` — raw enum names are never displayed.

## D. Contract UX

- `ContractDetail.tsx` (existing route reused): student name + level header,
  Financial status, Course price / Discount / Registration fee / Total / Paid /
  Remaining in DA, invoice table with human status labels, permission-gated cancel.
- `ContractsList.tsx`: the enrollment-UUID column was replaced by the resolved
  student name (link to Student 360); money now uses `fmtDA`; status uses
  `contractStatusLabel` (Active/Cancelled). Fallback when names can't be
  resolved (permission-gated): "Contract — <date>" — never a UUID slice.
- `ContractForm.tsx`: enrollment options are now labeled
  "<Student name> · <Level> · <status>" (fallback: enrollment_number or
  "Enrollment") instead of `id.slice(0,8)`.

## E. Payment UX

- `+ Add Payment` opens a dialog (`StudentAccounts.tsx`) with Amount (DA),
  Method (human labels via `METHOD_LABEL`), Reference.
- Live preview before confirmation: Current remaining · Payment · Remaining after.
- Client-side guard: amount must be > 0 and ≤ remaining balance (the backend
  contract itself enforces `amount <= balance`, so this mirrors — not invents —
  the business rule). The entered amount is never silently altered.
- Submission uses the existing `POST /finance/invoices/{id}/payments`. On failure
  the actual API error is shown and no success is claimed. On success the account
  list is refreshed from the API (no fake local success).
- `InvoiceDetail.tsx` keeps the full payment/refund operational surface; its
  method dropdown now shows human labels.

## F. Invoice UX

- Account cards link to the existing `InvoiceDetail` route.
- Invoices are labeled by their human `number` (backend provides `INV-…`);
  UUIDs are never used as labels.
- `InvoicesList.tsx` now formats Amount/Balance with `fmtDA` and shows
  Pending/Partially paid/Paid labels instead of raw enums.

## G. Receipt handoff

- Receipts remain the existing ADR-045 T5 flow: generation from a recorded
  payment on `InvoiceDetail` (permission `receipt.generate`, idempotent key
  `receipt:<payment_id>`), then the existing `ReceiptDetail` screen.
- No PDF infrastructure, no receipt backend changes.
- UUID cleanup only: `ReceiptsList` rows are now labeled "Receipt — <date>"
  (not `id.slice(0,8)…`), the config note shows the template code instead of a
  template UUID slice, and `ReceiptDetail` no longer prints the raw receipt and
  payment UUIDs. UUID slices remain only inside download *filenames*, which are
  not primary UI labels.

## H. Multiple enrollment handling

- One card per contract; a student with several contracts appears as several
  cards, each with its own academic context and its own remaining balance.
  Contracts are never merged (verified by test "renders each contract as a
  separate card").
- Student 360 (`StudentDetail.tsx`) keeps per-enrollment finance via the
  existing `GET /finance/enrollments/{id}/contract`, now rendered as
  "Active · 5,000 DA remaining" / "Settled" instead of "ACTIVE · 5000 outstanding".

## I. Arabic identity support

- `first_name_ar` / `last_name_ar` are displayed under the Latin name with
  `dir="rtl" lang="ar"` when present; nothing is generated when NULL.
- The Finance interface itself remains LTR (the app is not globally RTL);
  amounts remain numerically aligned.

## J. UUID audit

Sweep for `.slice(0,8)`, `.slice(0,10)`, `.substring(` and `*_id` labels across
StudentAccounts, ContractDetail, ContractsList, ContractForm, InvoiceDetail,
InvoicesList, ReceiptsList, ReceiptDetail, StudentDetail finance section:

- Fixed this act: ContractsList enrollment column, ContractForm enrollment
  options, ReceiptsList row labels + config note, ReceiptDetail ID/Payment rows.
- Remaining matches: two download filenames (`receipt-<8 chars>.pdf/html`) —
  internal filenames, not visible labels. NONE in primary UI.
- Out of scope (not Finance surfaces, left untouched): Attendance.tsx,
  AssessmentDetail/AssessmentsList permission-fallbacks, CertificateDetail,
  IdentityRoles, DocumentsList.

## K. Permissions

Only existing permissions are used — none created:
`finance.contract_view`, `finance.contract_create`, `finance.contract_cancel`,
`finance.invoice_view`, `finance.payment_record`, `finance.refund_create`,
`receipt.view`, `receipt.generate`, `receipt.download`, plus `students.view` /
`enrollments.view` for name resolution (fetches are permission-gated with
`api.noop()` fallbacks; actions hidden/disabled without permission; RBAC never
bypassed). `tenant_id` is never sent from the frontend.

## L. Responsive behavior

- `.account-cards` is a CSS grid that collapses to one column below the mobile
  breakpoint (existing `styles.css` rules); cards, not wide tables, are the
  primary finance representation, so no horizontal scrolling is required on
  mobile. Payment uses a modal dialog (`modal-backdrop`/`modal-card`).

## M. Tests

- `npm run typecheck` — PASS (no output, exit 0).
- `npm test` — PASS: **34 files, 269 tests, 0 failures.**
- Focused Finance coverage (`StudentAccounts.test.tsx`, `Finance.test.tsx`,
  `StudentDetail.test.tsx`, `T5Receipts.test.tsx`): account rendering, human
  names, academic context, course price / paid / remaining in DA, derived status
  labels (asserting raw `PARTIALLY_PAID` is NOT rendered), multi-contract
  separation, payment dialog + calculation preview, payment success via the
  existing endpoint, over-balance rejection without an API call, invoice
  rendering, contract link, receipt handoff (no raw receipt/payment UUIDs),
  permission gating, Arabic name display, empty states.
- Unrelated tests were not weakened; assertions were updated only where the
  audited UX itself changed (raw enum → human label, raw number → DA format,
  UUID label → human label).

## N. DB safety

- Automated verification performed **zero** database writes: every test stubs
  `global.fetch`; typecheck runs no code.
- Pre:  `students=20 enrollments=22 groups=7 contracts=1 invoices=1 payments=0 refunds=0 receipts=0 alembic=d4e5f6a7b8c9`
- Post: `students=20 enrollments=22 groups=7 contracts=1 invoices=1 payments=1 refunds=0 receipts=0 alembic=d4e5f6a7b8c9`
- **Observed delta: +1 payment row** (400.00 DA, CASH, no reference; invoice
  INV-BA73878C now balance 0.00 / PAID). Evidence this did not come from this
  act's automation: all tests mock the network; no test fixture uses 400.00;
  a live uvicorn backend (port 8000) and Vite dev server (port 5173) are
  running on this machine, so the row was recorded through the live app —
  a manual mutation external to this act. All other protected counts and the
  Alembic head are unchanged.

## O. Limitations

- The account list resolves students/groups through the existing list
  endpoints capped at `limit=100`; beyond that, cards fall back to non-UUID
  placeholders and the honest search-limit note is shown. A backend account
  aggregation endpoint would remove this cap (deliberately NOT added).
- Financial status is frontend-derived (documented in §C); the backend remains
  authoritative for all money movement.
- Payment date is set by the backend; the dialog does not offer a backdated
  payment date because the existing `PaymentCreate` contract does not accept one.
- Remaining is derived as Σ invoice.balance (backend-provided figures; no
  frontend float arithmetic beyond display formatting, which rounds only for
  display via `fmtDA`).

## P. Final status

```
FINANCE:               IMPLEMENTED / VERIFIED
STUDENT ACCOUNT:       PRESENT (/finance/accounts)
CONTRACT:              PRESENT (existing routes reused)
PAYMENT:               PRESENT (existing endpoint, preview + honest failure)
INVOICE:               PRESENT (human numbers, DA money)
RECEIPT:               HANDOFF TO EXISTING FLOW
MULTIPLE ENROLLMENTS:  HANDLED WITHOUT MERGING
ARABIC NAME:           SUPPORTED (displayed when present, never generated)
UUID LEAKS:            NONE IN PRIMARY UI
MONEY:                 HUMAN-READABLE DA
BACKEND:               UNCHANGED
DATABASE:              UNCHANGED BY THIS ACT (+1 payment via live app — external manual mutation, documented in §N)
MIGRATION:             NONE (alembic head d4e5f6a7b8c9 unchanged)
API CONTRACT:          UNCHANGED
PERMISSIONS:           UNCHANGED
REGISTRATION:          UNCHANGED
SCHEDULE:              UNCHANGED
ACADEMIC CATALOG:      UNCHANGED
STAGED:                NONE
COMMIT:                NONE
```
