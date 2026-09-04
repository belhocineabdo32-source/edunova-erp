import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import StudentAccounts from './StudentAccounts'

// ACT-11 — the student-account totals are computed server-side.
//
// The mock deliberately serves an aggregate that carries NO invoice array, so
// there is nothing on this side to sum. A screen that reverted to the old
// client join over `contract.invoices` would render 0 DA everywhere and fail.
//
// resolvePath strips the /api/v1 prefix for business routes, so the wire path
// is /finance/student-accounts (H-1 route mapping).

const AGGREGATE_URL = '/finance/student-accounts'
const CONTRACTS_URL = '/finance/contracts'

const ENR_1 = 'enr-1'
const ENR_2 = 'enr-2'
const ENR_3 = 'enr-3'
const INVOICE_1 = 'inv-1'

// Figures no client join could reproduce: the paid amount is spread over
// invoices the response does not contain.
const ROWS = [
  {
    contract_id: 'con-1', school_id: 'sch', enrollment_id: ENR_1,
    currency: 'DZD', contract_status: 'ACTIVE',
    total_amount: '100000', paid_amount: '40000', remaining_amount: '60000',
    invoice_id: INVOICE_1, invoice_balance: '60000',
  },
  {
    contract_id: 'con-2', school_id: 'sch', enrollment_id: ENR_2,
    currency: 'DZD', contract_status: 'ACTIVE',
    total_amount: '45000', paid_amount: '45000', remaining_amount: '0',
    invoice_id: 'inv-2', invoice_balance: '0',
  },
  {
    contract_id: 'con-3', school_id: 'sch', enrollment_id: ENR_3,
    currency: 'DZD', contract_status: 'ACTIVE',
    total_amount: '12000', paid_amount: '0', remaining_amount: '12000',
    invoice_id: 'inv-3', invoice_balance: '12000',
  },
]

const PERMISSIONS = [
  'finance.contract_view', 'finance.invoice_view',
  'finance.payment_record', 'enrollments.view', 'students.view',
]

function seedFetch() {
  const calls: { url: string; init?: RequestInit }[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    calls.push({ url: u, init })
    const ok = (body: unknown) => ({ ok: true, status: 200, json: async () => body }) as Response
    if (u.endsWith('/auth/login')) return ok({ access_token: 't', refresh_token: 'r' })
    if (u.endsWith('/users/me')) return ok({ user_id: 'u', roles: ['SA'], permissions: PERMISSIONS, tenant_id: 't' })
    if (u === AGGREGATE_URL) return ok(ROWS)
    if (u.includes('/payments') && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => ({ id: 'pay-1', invoice_id: INVOICE_1, amount: '1000', method: 'CASH' }) } as Response
    }
    if (u.includes('/enrollments')) return ok([
      { id: ENR_1, student_id: 'stu-1' },
      { id: ENR_2, student_id: 'stu-2' },
      { id: ENR_3, student_id: 'stu-3' },
    ])
    if (u.includes('/students')) return ok([
      { id: 'stu-1', first_name: 'Yacine', last_name: 'Haddad', student_code: 'S-1' },
      { id: 'stu-2', first_name: 'Nadia', last_name: 'Cherif', student_code: 'S-2' },
      { id: 'stu-3', first_name: 'Karim', last_name: 'Saidi', student_code: 'S-3' },
    ])
    return ok([])
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return calls
}

function Harness() {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('a@b.c', 'pw')}>login</button>
      <StudentAccounts />
    </div>
  )
}

function renderAccounts() {
  const calls = seedFetch()
  render(
    <MemoryRouter>
      <AuthProvider><Harness /></AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return calls
}

function badges(): (string | null)[] {
  return Array.from(document.querySelectorAll('.badge')).map((b) => b.textContent)
}

describe('StudentAccounts — ACT-11 server-side aggregate', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('reads the totals from the aggregate and never joins contracts client-side', async () => {
    const calls = renderAccounts()
    await waitFor(() => expect(screen.getByText('Yacine Haddad')).toBeTruthy())

    expect(calls.filter((c) => c.url === AGGREGATE_URL).length).toBe(1)
    expect(calls.some((c) => c.url.startsWith(CONTRACTS_URL))).toBe(false)
  })

  it('renders the server figures verbatim, including ones no client join could produce', async () => {
    renderAccounts()
    await waitFor(() => expect(screen.getByText('Yacine Haddad')).toBeTruthy())

    // The aggregate carries no invoices, so these numbers can only have come
    // from the server.
    expect(screen.getByText('100,000 DA')).toBeTruthy()
    expect(screen.getByText('40,000 DA')).toBeTruthy()
    expect(screen.getByText('60,000 DA')).toBeTruthy()
    // Nothing paid on the third contract, so its price and its remaining are
    // the same figure — reported twice by the server, not computed here.
    expect(screen.getAllByText('12,000 DA').length).toBe(2)
  })

  it('derives the display status from the server figures', async () => {
    renderAccounts()
    await waitFor(() => expect(screen.getByText('Yacine Haddad')).toBeTruthy())

    // paid > 0 with a balance left, fully paid, and nothing paid yet.
    expect(badges()).toEqual(
      expect.arrayContaining(['Partially paid', 'Paid', 'Unpaid']),
    )
    // Raw tokens are never shown.
    expect(screen.queryByText('PARTIALLY_PAID')).toBeNull()
  })

  it('offers no Overpaid filter and can render no Overpaid badge', async () => {
    renderAccounts()
    await waitFor(() => expect(screen.getByText('Yacine Haddad')).toBeTruthy())

    // F-4 makes overpayment impossible (amount <= balance), so the state was
    // unreachable; offering it claimed a capability the system lacks.
    const options = Array.from(
      screen.getByLabelText('Filter by status').querySelectorAll('option'),
    ).map((o) => o.textContent)
    expect(options).toEqual(['All', 'Unpaid', 'Partially paid', 'Paid'])
    expect(screen.queryByText('Overpaid')).toBeNull()
    expect(badges()).not.toContain('Overpaid')
  })

  it('filters on the server-derived figures', async () => {
    renderAccounts()
    await waitFor(() => expect(screen.getByText('Yacine Haddad')).toBeTruthy())

    fireEvent.change(screen.getByLabelText('Filter by status'), { target: { value: 'PAID' } })
    await waitFor(() => expect(screen.queryByText('Yacine Haddad')).toBeNull())
    expect(screen.getByText('Nadia Cherif')).toBeTruthy()
    expect(screen.queryByText('Karim Saidi')).toBeNull()
  })

  it('records a payment against the invoice the aggregate names, then re-reads it', async () => {
    const calls = renderAccounts()
    await waitFor(() => expect(screen.getByText('Yacine Haddad')).toBeTruthy())

    // Only the rows with a balance offer the action; the settled one does not.
    const payButtons = screen.getAllByRole('button', { name: '+ Add Payment' })
    expect(payButtons.length).toBe(2)

    fireEvent.click(payButtons[0])
    await waitFor(() => expect(screen.getByText(/Current remaining:/)).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Amount (DA)'), { target: { value: '1000' } })
    fireEvent.click(screen.getByRole('button', { name: 'Confirm Payment' }))

    await waitFor(() => expect(
      calls.some((c) => c.url === `/finance/invoices/${INVOICE_1}/payments` && c.init?.method === 'POST'),
    ).toBe(true))
    // The refresh goes back to the aggregate, not to the contracts list.
    await waitFor(() => expect(calls.filter((c) => c.url === AGGREGATE_URL).length).toBe(2))
    expect(calls.some((c) => c.url.startsWith(CONTRACTS_URL))).toBe(false)
  })

  it('refuses a payment above the balance the aggregate reports, without calling the API', async () => {
    const calls = renderAccounts()
    await waitFor(() => expect(screen.getByText('Yacine Haddad')).toBeTruthy())

    fireEvent.click(screen.getAllByRole('button', { name: '+ Add Payment' })[0])
    await waitFor(() => expect(screen.getByText(/Current remaining:/)).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Amount (DA)'), { target: { value: '60001' } })
    fireEvent.click(screen.getByRole('button', { name: 'Confirm Payment' }))

    await waitFor(() => expect(screen.getByText(/exceeds the remaining balance/)).toBeTruthy())
    expect(calls.some((c) => c.url.includes('/payments') && c.init?.method === 'POST')).toBe(false)
  })
})
