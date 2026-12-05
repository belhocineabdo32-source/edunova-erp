import { describe, expect, it } from 'vitest'
import type { FinanceContract } from './client'
import { contractTotal, isInvoiceOverdue } from './financeFormat'

function contract(overrides: Partial<FinanceContract> = {}): FinanceContract {
  return {
    id: 'con-1',
    enrollment_id: 'enr-1',
    currency: 'DZD',
    base_amount: '1000.00',
    discount_amount: '100.00',
    registration_fee: '50.00',
    status: 'ACTIVE',
    invoices: [],
    ...overrides,
  }
}

describe('contractTotal', () => {
  it('keeps the legacy formula when there is no monthly amount', () => {
    expect(contractTotal(contract())).toBe(950)
  })

  it('sums the issued invoices for a monthly contract', () => {
    const monthly = contract({
      monthly_amount: '3000.00',
      invoices: [
        { id: 'i1', contract_id: 'con-1', number: 'A', due_date: '2026-12-16', amount: '2669.35', balance: '2669.35', status: 'PENDING', payments: [] },
        { id: 'i2', contract_id: 'con-1', number: 'B', due_date: '2027-01-16', amount: '2900.00', balance: '2900.00', status: 'PENDING', payments: [] },
      ],
    })
    expect(contractTotal(monthly)).toBeCloseTo(5569.35, 2)
  })

  it('adds the captured book-package fee (S4)', () => {
    expect(contractTotal(contract({ book_fee: '1500.00' }))).toBe(2450)
  })

  it('adds standalone book-sale invoices exactly once (S5)', () => {
    const withSale = contract({
      book_fee: '1500.00',
      invoices: [
        { id: 'i1', contract_id: 'con-1', number: 'INV-CON1-0001', due_date: '2026-09-01', amount: '2450.00', balance: '2450.00', status: 'PENDING', payments: [] },
        { id: 'i2', contract_id: 'con-1', number: 'INV-CON1-B0A1B2', due_date: '2026-10-01', amount: '800.00', balance: '800.00', status: 'PENDING', payments: [] },
      ],
    })
    expect(contractTotal(withSale)).toBe(3250)
  })
})

describe('isInvoiceOverdue', () => {
  const today = new Date(2026, 11, 4) // 2026-12-04, local time

  it('is true for an unpaid invoice whose due date has passed', () => {
    expect(isInvoiceOverdue({ status: 'PENDING', due_date: '2026-12-03', balance: '100.00' }, today)).toBe(true)
    expect(isInvoiceOverdue({ status: 'PARTIALLY_PAID', due_date: '2026-12-03', balance: '10.00' }, today)).toBe(true)
  })

  it('is false when the invoice is paid, has no balance, or is not yet due', () => {
    expect(isInvoiceOverdue({ status: 'PAID', due_date: '2026-12-03', balance: '0.00' }, today)).toBe(false)
    expect(isInvoiceOverdue({ status: 'PENDING', due_date: '2026-12-03', balance: '0.00' }, today)).toBe(false)
    expect(isInvoiceOverdue({ status: 'PENDING', due_date: '2026-12-04', balance: '100.00' }, today)).toBe(false)
    expect(isInvoiceOverdue({ status: 'PENDING', due_date: '2026-12-05', balance: '100.00' }, today)).toBe(false)
  })
})
