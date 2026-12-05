import type { FinanceContract, FinanceInvoice } from './client'

// Finance formatting + status helpers (Operational Finance UX).
// Currency is Algerian Dinar (DZD) per the product contract; displayed as
// human-readable "60,000 DA" (no raw decimals like 60000.0).

/** Format a number/string amount as `60,000 DA`. Falls back to `0 DA`. */
export function fmtDA(v: number | string | null | undefined): string {
  const n = Number(v)
  if (!Number.isFinite(n)) return '0 DA'
  const rounded = Math.round(n)
  // Explicit comma grouping (locale-independent) so output is always "60,000 DA".
  const grouped = String(rounded).replace(/\B(?=(\d{3})+(?!\d))/g, ',')
  return `${grouped} DA`
}

/** Contract total. A legacy contract is `base − discount + fee + captured
 * book-package fee`, plus any standalone book-sale invoice (S5 — those are
 * separate BOOKS-only invoices on the same contract, recognized by their
 * `INV-XXXXXXXX-B<token>` number). A monthly contract (ADR-048) has no single
 * total, so it is what was invoiced. */
export function contractTotal(c: FinanceContract): number {
  if (c.monthly_amount !== null && c.monthly_amount !== undefined) {
    return (c.invoices ?? []).reduce((sum, inv) => sum + Number(inv.amount ?? 0), 0)
  }
  const bookSales = (c.invoices ?? [])
    .filter((inv) => /-B[A-Z0-9]{1,32}$/.test(inv.number ?? ''))
    .reduce((sum, inv) => sum + Number(inv.amount ?? 0), 0)
  return (
    Number(c.base_amount ?? 0) -
    Number(c.discount_amount ?? 0) +
    Number(c.registration_fee ?? 0) +
    Number(c.book_fee ?? 0) +
    bookSales
  )
}

/** Sum of invoice balances = the outstanding/remaining amount. */
export function contractRemaining(c: FinanceContract): number {
  return (c.invoices ?? []).reduce((sum, inv) => sum + Number(inv.balance ?? 0), 0)
}

/** Sum of payments actually recorded across invoices. */
export function contractPaid(c: FinanceContract): number {
  return (c.invoices ?? []).reduce((sum, inv) => {
    const invPaid = Number(inv.amount ?? 0) - Number(inv.balance ?? 0)
    return sum + Math.max(0, invPaid)
  }, 0)
}

/**
 * Financial status — DERIVED for display from the paid and remaining
 * figures (the backend exposes no status field, and ACT-11 deliberately
 * kept it that way: the server-side aggregate returns money, not a status
 * this frozen context would then own). Documented derivation:
 *   paid > 0 & remaining === 0        -> PAID
 *   paid > 0 & remaining > 0          -> PARTIALLY_PAID
 *   otherwise                         -> UNPAID
 * A contract with no invoices counts as UNPAID.
 *
 * There is no OVERPAID member, and none may be added: F-4 makes
 * overpayment impossible by the ``amount <= balance`` invariant, so
 * ``remaining < 0`` is unreachable and a label for it would assert a
 * capability the system does not have (ACT-11).
 */
export type FinStatus = 'UNPAID' | 'PARTIALLY_PAID' | 'PAID'

/** Derivation over already-summed figures — the server-side aggregate. */
export function financeStatusFrom(paid: number, remaining: number): FinStatus {
  if (paid > 0 && remaining === 0) return 'PAID'
  if (paid > 0 && remaining > 0) return 'PARTIALLY_PAID'
  return 'UNPAID'
}

export function financeStatus(c: FinanceContract): FinStatus {
  return financeStatusFrom(contractPaid(c), contractRemaining(c))
}

/** Human-readable financial status label (not the raw enum). */
export function financeStatusLabel(s: FinStatus): string {
  switch (s) {
    case 'PAID': return 'Paid'
    case 'PARTIALLY_PAID': return 'Partially paid'
    default: return 'Unpaid'
  }
}

/** Backend contract status enum -> human label (never show raw enum). */
export function contractStatusLabel(s: string): string {
  const map: Record<string, string> = { ACTIVE: 'Active', CANCELLED: 'Cancelled' }
  return map[s] ?? s
}

/** Backend invoice status enum -> human label (never show raw enum). */
export function invoiceStatusLabel(s: string): string {
  const map: Record<string, string> = { PENDING: 'Pending', PARTIALLY_PAID: 'Partially paid', PAID: 'Paid' }
  return map[s] ?? s
}

/** Method code -> human label. */
export const METHOD_LABEL: Record<string, string> = {
  CASH: 'Cash',
  CHEQUE: 'Cheque',
  CARD: 'Card',
  BANK_TRANSFER: 'Bank transfer',
  ONLINE: 'Online',
  WALLET: 'Wallet',
}

/**
 * Overdue is DERIVED for display only (ADR-048 Q6): an unpaid invoice whose
 * due date is before today. No `OVERDUE` status exists in the backend, and
 * none may be invented here.
 */
export function isInvoiceOverdue(
  inv: Pick<FinanceInvoice, 'status' | 'due_date' | 'balance'>,
  today: Date = new Date(),
): boolean {
  if (inv.status !== 'PENDING' && inv.status !== 'PARTIALLY_PAID') return false
  if (Number(inv.balance ?? 0) <= 0) return false
  if (!inv.due_date) return false
  const due = new Date(`${inv.due_date}T00:00:00`)
  if (Number.isNaN(due.getTime())) return false
  const startOfToday = new Date(today.getFullYear(), today.getMonth(), today.getDate())
  return due.getTime() < startOfToday.getTime()
}