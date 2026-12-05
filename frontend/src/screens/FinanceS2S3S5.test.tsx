import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import BookSales from './BookSales'
import BillingAccounts from './BillingAccounts'

// S2/S3/S5 surfaces — Book Sales (F-DP-04) and Billing Accounts (ADR-049/
// ADR-050). Business routes are root-mounted (resolvePath strips /api/v1).

interface FetchCall {
  url: string
  init?: RequestInit
}

const ACCOUNT = {
  id: 'acc-1',
  school_id: 't1',
  currency: 'DZD',
  label: 'Family of Ahmed',
  status: 'OPEN',
  members: ['stu-1'],
  derived_credit: '1500.00',
  created_at: '2026-12-01T10:00:00Z',
  closed_at: null,
}

function seedBackend(permissions: string[]) {
  const calls: FetchCall[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    const path = new URL(u, 'http://localhost').pathname
    calls.push({ url: u, init })
    if (u.endsWith('/auth/login')) {
      return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    }
    if (u.endsWith('/users/me')) {
      return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['SA'], permissions, tenant_id: 't1' }) } as Response
    }
    if (path === '/finance/book-sales' && init?.method === 'POST') {
      return {
        ok: true, status: 201,
        json: async () => ({
          id: 'sale-1', school_id: 't1', student_id: 'stu-1', enrollment_id: 'enr-1',
          contract_id: 'con-1', invoice_id: 'inv-9', currency: 'DZD', total_amount: '800.00',
          sold_at: '2026-12-05T10:00:00Z', sold_by: 'u1', created_at: '2026-12-05T10:00:00Z',
          items: [{ product_entity_id: 'prod-1', product_name: 'Student book', quantity: 2, unit_amount: '400.00', line_amount: '800.00' }],
        }),
      } as Response
    }
    if (path === '/finance/book-sales') {
      return {
        ok: true, status: 200,
        json: async () => ([{
          id: 'sale-0', school_id: 't1', student_id: 'stu-1', enrollment_id: 'enr-1',
          contract_id: 'con-1', invoice_id: 'inv-8', currency: 'DZD', total_amount: '800.00',
          sold_at: '2026-12-04T10:00:00Z', created_at: '2026-12-04T10:00:00Z',
          items: [{ product_entity_id: 'prod-1', product_name: 'Student book', quantity: 2, unit_amount: '400.00', line_amount: '800.00' }],
        }]),
      } as Response
    }
    if (path === '/enrollments') {
      return { ok: true, status: 200, json: async () => ([{ id: 'enr-1', student_id: 'stu-1', current_group_id: 'grp-1', enrollment_number: 'ENR-1' }]) } as Response
    }
    if (path === '/students') {
      return { ok: true, status: 200, json: async () => ([{ id: 'stu-1', student_code: 'STU-1', first_name: 'Ahmed', last_name: 'Benali', is_active: true }]) } as Response
    }
    if (path === '/groups') {
      return { ok: true, status: 200, json: async () => ([{ id: 'grp-1', code: 'GRP-1', name: 'Group One', level_id: 'lvl-1' }]) } as Response
    }
    if (path === '/book-products') {
      return { ok: true, status: 200, json: async () => ([{ id: 'v1', entity_id: 'prod-1', school_id: 't1', level_id: 'lvl-1', source_book_id: 'src-1', name: 'Student book', code: 'PRD-1', display_order: 1, effective_from: '2026-01-01', status: 'ACTIVE', is_current: true, created_at: '', updated_at: '' }]) } as Response
    }
    if (path === '/finance/accounts' && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => ({ ...ACCOUNT, id: 'acc-2', label: 'New account', derived_credit: '0.00' }) } as Response
    }
    if (path === '/finance/accounts') {
      return { ok: true, status: 200, json: async () => ([ACCOUNT]) } as Response
    }
    if (path === `/finance/accounts/${ACCOUNT.id}`) {
      return { ok: true, status: 200, json: async () => ACCOUNT } as Response
    }
    if (path === `/finance/accounts/${ACCOUNT.id}/allocation-proposal`) {
      return {
        ok: true, status: 200,
        json: async () => ({
          billing_account_id: ACCOUNT.id,
          available_credit: '1500.00',
          remaining_credit: '500.00',
          lines: [{ invoice_id: 'inv-1', number: 'INV-1', due_date: '2026-10-01', balance: '1000.00', proposed_amount: '1000.00' }],
        }),
      } as Response
    }
    if (path === `/finance/accounts/${ACCOUNT.id}/allocations` && init?.method === 'POST') {
      return {
        ok: true, status: 201,
        json: async () => ({ id: 'alloc-1', billing_account_id: ACCOUNT.id, invoice_id: 'inv-1', amount: '1000.00', actor_id: 'u1', reason: 'FIFO', created_at: '2026-12-05T10:00:00Z' }),
      } as Response
    }
    if (path === `/finance/accounts/${ACCOUNT.id}/allocations`) {
      return { ok: true, status: 200, json: async () => ([]) } as Response
    }
    if (path === `/finance/accounts/${ACCOUNT.id}/payments` && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => ({ id: 'pay-1', invoice_id: null, billing_account_id: ACCOUNT.id, amount: '500.00', method: 'CASH' }) } as Response
    }
    if (path.startsWith('/finance/accounts/')) {
      return { ok: true, status: 200, json: async () => ({ ...ACCOUNT, id: 'acc-2', label: 'New account', derived_credit: '0.00', members: [] }) } as Response
    }
    return { ok: true, status: 200, json: async () => ({}) } as Response
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return calls
}

function Harness({ children }: { children: React.ReactNode }) {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('a@b.c', 'pw')}>login</button>
      {children}
    </div>
  )
}

function renderScreen(element: React.ReactNode, permissions: string[]) {
  const calls = seedBackend(permissions)
  render(
    <MemoryRouter>
      <AuthProvider>
        <Harness>{element}</Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return calls
}

const FULL = [
  'finance.book_sale_view', 'finance.book_sale_create',
  'finance.billing_account_view', 'finance.billing_account_create',
  'finance.billing_account_close', 'finance.payment_record',
  'finance.payment_allocate', 'finance.allocation_view',
  'enrollments.view', 'students.view', 'groups.view',
]

describe('Book Sales (S5)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('gates access without finance.book_sale_view', async () => {
    renderScreen(<BookSales />, [])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
    expect(screen.getByText(/finance\.book_sale_view|book sales/)).toBeTruthy()
  })

  it('lists recorded sales with the invoice link', async () => {
    renderScreen(<BookSales />, FULL)
    await waitFor(() => expect(screen.getByText('800 DA')).toBeTruthy())
    expect(screen.getByText('View invoice')).toBeTruthy()
    // The operator sees names, never UUIDs.
    expect(screen.getAllByText('Ahmed Benali', { exact: false }).length).toBeGreaterThan(0)
  })

  it('records a sale with the captured unit price (no catalogue price)', async () => {
    const calls = renderScreen(<BookSales />, FULL)
    await waitFor(() => expect(screen.getByText('Ahmed Benali · GRP-1 · ENR-1')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Enrollment'), { target: { value: 'enr-1' } })
    await waitFor(() => expect(screen.getByRole('option', { name: 'PRD-1 · Student book' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Book'), { target: { value: 'prod-1' } })
    fireEvent.change(screen.getByLabelText('Quantity'), { target: { value: '2' } })
    fireEvent.change(screen.getByLabelText('Unit price'), { target: { value: '400' } })
    fireEvent.click(screen.getByRole('button', { name: 'Record book sale' }))
    await waitFor(() => expect(screen.getByText(/Book sale recorded/)).toBeTruthy())
    const post = calls.find((c) => c.url === '/finance/book-sales' && c.init?.method === 'POST')
    expect(post).toBeTruthy()
    expect(JSON.parse(String(post?.init?.body))).toEqual({
      enrollment_id: 'enr-1',
      items: [{ product_entity_id: 'prod-1', quantity: 2, unit_amount: 400 }],
    })
  })

  it('rejects a zero-total sale client-side without posting', async () => {
    const calls = renderScreen(<BookSales />, FULL)
    await waitFor(() => expect(screen.getByText('Ahmed Benali · GRP-1 · ENR-1')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Enrollment'), { target: { value: 'enr-1' } })
    await waitFor(() => expect(screen.getByRole('option', { name: 'PRD-1 · Student book' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Book'), { target: { value: 'prod-1' } })
    fireEvent.change(screen.getByLabelText('Quantity'), { target: { value: '1' } })
    fireEvent.change(screen.getByLabelText('Unit price'), { target: { value: '0' } })
    fireEvent.click(screen.getByRole('button', { name: 'Record book sale' }))
    await waitFor(() => expect(screen.getByText('The sale total must be greater than zero.')).toBeTruthy())
    expect(calls.find((c) => c.url === '/finance/book-sales' && c.init?.method === 'POST')).toBeUndefined()
  })
})

describe('Billing Accounts (S2 + S3)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('gates access without finance.billing_account_view', async () => {
    renderScreen(<BillingAccounts />, [])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })

  it('lists accounts with the derived credit and named members', async () => {
    renderScreen(<BillingAccounts />, FULL)
    await waitFor(() => expect(screen.getByText('Family of Ahmed')).toBeTruthy())
    expect(screen.getByText('1,500 DA')).toBeTruthy()
    expect(screen.getAllByText('Ahmed Benali').length).toBeGreaterThan(0)
  })

  it('opens an account with the certified payload', async () => {
    const calls = renderScreen(<BillingAccounts />, FULL)
    await waitFor(() => expect(screen.getByLabelText('Label')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Label'), { target: { value: 'New account' } })
    fireEvent.click(screen.getByRole('button', { name: 'Open account' }))
    await waitFor(() => expect(screen.getByText(/Account New account opened/)).toBeTruthy())
    const post = calls.find((c) => c.url === '/finance/accounts' && c.init?.method === 'POST')
    expect(JSON.parse(String(post?.init?.body))).toEqual({
      label: 'New account',
      currency: 'DZD',
      members: [],
    })
  })

  it('builds the FIFO proposal and confirms one allocation with a reason', async () => {
    const calls = renderScreen(<BillingAccounts />, FULL)
    await waitFor(() => expect(screen.getByText('Family of Ahmed')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Open' }))
    await waitFor(() => expect(screen.getByText('Build FIFO proposal')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Build FIFO proposal' }))
    await waitFor(() => expect(screen.getByText('INV-1')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Allocation reason'), { target: { value: 'FIFO' } })
    fireEvent.click(screen.getByRole('button', { name: 'Allocate' }))
    await waitFor(() => expect(screen.getByText('Allocation recorded')).toBeTruthy())
    const post = calls.find((c) => c.url === '/finance/accounts/acc-1/allocations' && c.init?.method === 'POST')
    expect(JSON.parse(String(post?.init?.body))).toEqual({
      invoice_id: 'inv-1',
      amount: 1000,
      reason: 'FIFO',
    })
  })
})
