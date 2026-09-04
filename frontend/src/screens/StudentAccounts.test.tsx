import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import StudentAccounts from './StudentAccounts'

// Focused Student Account (Finance) tests — human-readable, DA money, no UUID,
// status derivation, multi-contract, payment preview + failure, Arabic name.
//
// ACT-11: the screen reads GET /finance/student-accounts, where the money is
// already summed. The mock therefore serves figures, not nested invoices — a
// screen that went back to totalling contract.invoices client-side would find
// nothing to add up and fail here.

const CONTRACT_A = 'con-a'
const CONTRACT_B = 'con-b'
const INVOICE_A = 'inv-a'
const INVOICE_B = 'inv-b'
const ENR_A = 'enr-a'
const ENR_B = 'enr-b'
const STUDENT_A = 'stu-a'
const STUDENT_B = 'stu-b'

function account(
  contractId: string,
  enr: string,
  total: string,
  paid: string,
  remaining: string,
  invoiceId: string,
  invoiceBalance: string,
) {
  return {
    contract_id: contractId,
    school_id: 'sch',
    enrollment_id: enr,
    currency: 'DZD',
    contract_status: 'ACTIVE',
    total_amount: total,
    paid_amount: paid,
    remaining_amount: remaining,
    invoice_id: invoiceId,
    invoice_balance: invoiceBalance,
  }
}

function seedFetch(permissions: string[]) {
  const calls: { url: string; init?: RequestInit }[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    calls.push({ url: u, init })
    if (u.endsWith('/auth/login')) return { ok: true, status: 200, json: async () => ({ access_token: 't', refresh_token: 'r' }) } as Response
    if (u.endsWith('/users/me')) return { ok: true, status: 200, json: async () => ({ user_id: 'u', roles: ['SA'], permissions, tenant_id: 't' }) } as Response
    if (u === '/finance/student-accounts') return { ok: true, status: 200, json: async () => ([
      account(CONTRACT_A, ENR_A, '60000', '35000', '25000', INVOICE_A, '25000'),
      account(CONTRACT_B, ENR_B, '30000', '30000', '0', INVOICE_B, '0'),
    ]) } as Response
    if (u.includes('/payments') && init?.method === 'POST') return { ok: true, status: 201, json: async () => ({ id: 'pay-1', invoice_id: INVOICE_A, amount: '10000', method: 'CASH' }) } as Response
    if (u.includes('/enrollments')) return { ok: true, status: 200, json: async () => ([
      { id: ENR_A, student_id: STUDENT_A, subject_id: 'sx', program_id: 'pg', level_id: 'lv', level_code: 'L3', level_name: 'Level 3', group_id: 'gp' },
      { id: ENR_B, student_id: STUDENT_B, subject_id: 'sx', program_id: 'pg', level_id: 'lv', level_code: 'A1', level_name: 'A1', group_id: 'gp' },
    ]) } as Response
    if (u.includes('/students')) return { ok: true, status: 200, json: async () => ([
      { id: STUDENT_A, first_name: 'Ahmed', last_name: 'Ben Ali', first_name_ar: 'أحمد', last_name_ar: 'بن علي', student_code: 'STU-A' },
      { id: STUDENT_B, first_name: 'Fatima', last_name: 'Belkacem', student_code: 'STU-B' },
    ]) } as Response
    if (u.includes('/subjects')) return { ok: true, status: 200, json: async () => ([{ id: 'sx', name: 'English' }]) } as Response
    if (u.includes('/programs')) return { ok: true, status: 200, json: async () => ([{ id: 'pg', name: 'Family & Friends' }]) } as Response
    if (u.includes('/levels')) return { ok: true, status: 200, json: async () => ([{ id: 'lv', code: 'L3', name: 'Level 3', curriculum_id: 'c1' }]) } as Response
    if (u.includes('/groups')) return { ok: true, status: 200, json: async () => ([{ id: 'gp', code: 'ENG-L3-A', name: 'Group A' }]) } as Response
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

function renderAccounts(permissions: string[]) {
  seedFetch(permissions)
  render(
    <MemoryRouter>
      <AuthProvider>
        <Harness>
          <StudentAccounts />
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
}

const FULL = ['finance.contract_view', 'finance.payment_record', 'enrollments.view', 'students.view']

describe('Student Accounts (Finance UX)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders human-readable student names, academic context and DA money (no UUID)', async () => {
    renderAccounts(FULL)
    await waitFor(() => expect(screen.getByText('Ahmed Ben Ali')).toBeTruthy())
    expect(screen.getByText('Fatima Belkacem')).toBeTruthy()
    expect(screen.getByText('60,000 DA')).toBeTruthy()
    expect(screen.getByText('25,000 DA')).toBeTruthy()
    // No UUID slices visible
    expect(screen.queryByText(/con-a/)).toBeNull()
    expect(screen.queryByText(/enr-a/)).toBeNull()
    expect(screen.queryByText(/stu-a/)).toBeNull()
  })

  it('shows Arabic identity when present', async () => {
    renderAccounts(FULL)
    await waitFor(() => expect(screen.getByText('Ahmed Ben Ali')).toBeTruthy())
    expect(screen.getByText('أحمد بن علي')).toBeTruthy()
  })

  it('derives and labels financial status (partial paid vs paid)', async () => {
    renderAccounts(FULL)
    await waitFor(() => expect(screen.getByText('Ahmed Ben Ali')).toBeTruthy())
    // Ahmed: 35000 of 60000 paid -> partially paid; Fatima: 0 balance -> paid.
    // The labels also appear as filter options / summary rows, so assert on
    // the badge elements specifically.
    const badges = Array.from(document.querySelectorAll('.badge')).map((b) => b.textContent)
    expect(badges).toContain('Partially paid')
    expect(badges).toContain('Paid')
    expect(screen.queryByText('PARTIALLY_PAID')).toBeNull()
  })

  it('renders each contract as a separate card (multi-enrollment not merged)', async () => {
    renderAccounts(FULL)
    await waitFor(() => expect(screen.getByText('Ahmed Ben Ali')).toBeTruthy())
    // Two student cards for the two contracts, each with its own Remaining.
    expect(screen.getByText('25,000 DA')).toBeTruthy()
    expect(screen.getAllByText('0 DA').length).toBeGreaterThanOrEqual(1)
  })

  it('shows payment preview and confirms through the existing endpoint', async () => {
    const calls = seedFetch(FULL)
    render(
      <MemoryRouter><AuthProvider><Harness><StudentAccounts /></Harness></AuthProvider></MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('Ahmed Ben Ali')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: '+ Add Payment' }))
    await waitFor(() => expect(screen.getByText(/Current remaining:/)).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Amount (DA)'), { target: { value: '10000' } })
    fireEvent.click(screen.getByRole('button', { name: 'Confirm Payment' }))
    await waitFor(() => expect(calls.some((c) => c.url.includes('/payments') && c.init?.method === 'POST')).toBe(true))
  })

  it('rejects over-balance payment client-side without calling the API', async () => {
    const calls = seedFetch(FULL)
    render(
      <MemoryRouter><AuthProvider><Harness><StudentAccounts /></Harness></AuthProvider></MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('Ahmed Ben Ali')).toBeTruthy())
    fireEvent.click(screen.getAllByRole('button', { name: '+ Add Payment' })[0])
    await waitFor(() => expect(screen.getByText(/Current remaining:/)).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Amount (DA)'), { target: { value: '999999' } })
    fireEvent.click(screen.getByRole('button', { name: 'Confirm Payment' }))
    await waitFor(() => expect(screen.getByText(/exceeds the remaining balance/)).toBeTruthy())
    expect(calls.some((c) => c.url.includes('/payments') && c.init?.method === 'POST')).toBe(false)
  })

  it('gates access without finance.contract_view', async () => {
    renderAccounts([])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })
})