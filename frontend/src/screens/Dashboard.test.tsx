import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import Dashboard from './Dashboard'
import type { AdmissionRequest, Enrollment, FinanceContract, Lesson } from '../api/client'

// FRONTEND V2 §24 PHASE 3 — the operational dashboard.
//
// This screen had no test of its own before the redesign (App.routing.test.tsx
// mocks it away), so these assertions are the §5 guard: a KPI may only show a
// number an existing endpoint returned, and a claim the principal does not hold
// must produce neither a card nor a request.
const now = new Date()
const todayISO = now.toISOString()
const yesterday = new Date(now.getTime() - 86400000).toISOString()

const ADMISSIONS: AdmissionRequest[] = [
  { id: 'ad-1', first_name: 'Lina', last_name: 'Zidane', program_id: 'p1', level_id: 'l1', status: 'NEW', created_at: todayISO },
  { id: 'ad-2', first_name: 'Omar', last_name: 'Said', program_id: 'p1', level_id: 'l1', status: 'CONTACTED', created_at: yesterday },
]

const ENROLLMENTS: Enrollment[] = [
  { id: 'en-1', student_id: 'stu-1', subject_id: 's1', program_id: 'p1', level_id: 'l1', level_code: 'A1', status: 'PENDING' },
  { id: 'en-2', student_id: 'stu-2', subject_id: 's1', program_id: 'p1', level_id: 'l1', level_code: 'B1', status: 'WAITING_PAYMENT' },
  { id: 'en-3', student_id: 'stu-3', subject_id: 's1', program_id: 'p1', level_id: 'l1', level_code: 'B1', status: 'ACTIVE' },
]

const CONTRACTS: FinanceContract[] = [
  {
    id: 'ct-1', enrollment_id: 'en-1', currency: 'DZD', base_amount: 10000, discount_amount: 0, registration_fee: 0, status: 'ACTIVE',
    invoices: [{ id: 'inv-1', contract_id: 'ct-1', number: 'INV-1', due_date: todayISO, amount: 10000, balance: 5000, status: 'PARTIALLY_PAID', payments: [{ id: 'pay-1', invoice_id: 'inv-1', amount: 5000, method: 'CASH', paid_at: todayISO }] }],
  },
  {
    id: 'ct-2', enrollment_id: 'en-2', currency: 'DZD', base_amount: 8000, discount_amount: 0, registration_fee: 0, status: 'ACTIVE',
    invoices: [{ id: 'inv-2', contract_id: 'ct-2', number: 'INV-2', due_date: todayISO, amount: 8000, balance: 0, status: 'PAID', payments: [{ id: 'pay-2', invoice_id: 'inv-2', amount: 8000, method: 'CASH', paid_at: yesterday }] }],
  },
]

const LESSONS: Lesson[] = [
  { id: 'ls-1', group_id: 'group-aaaaaaaa', lesson_number: 1, start_time: todayISO, teacher_name: 'Ms A', status: 'SCHEDULED', date: todayISO },
  { id: 'ls-2', group_id: 'group-bbbbbbbb', lesson_number: 2, start_time: yesterday, teacher_name: 'Mr B', status: 'SCHEDULED', date: yesterday },
]

interface SeedOptions {
  permissions: string[]
  /** Every section answers with an empty list — the honest-empty path. */
  empty?: boolean
  failLessons?: boolean
}

interface SeedResult {
  calls: Array<{ url: string; method: string }>
}

function seedBackend(opts: SeedOptions): SeedResult {
  const calls: SeedResult['calls'] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    calls.push({ url: u, method: (init?.method ?? 'GET').toUpperCase() })
    const ok = (data: unknown) => ({ ok: true, status: 200, json: async () => data }) as Response
    const fail = (message: string) =>
      ({ ok: false, status: 500, json: async () => ({ detail: { code: 'ERROR', message } }) }) as Response

    if (u.endsWith('/auth/login')) return ok({ access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) {
      return ok({ user_id: 'u1', username: 'admin', roles: ['School Admin'], permissions: opts.permissions, tenant_id: 't1' })
    }
    if (u.startsWith('/admission-requests')) return ok(opts.empty ? [] : ADMISSIONS)
    if (u.startsWith('/enrollments')) return ok(opts.empty ? [] : ENROLLMENTS)
    if (u.startsWith('/finance/contracts')) return ok(opts.empty ? [] : CONTRACTS)
    if (u.startsWith('/lessons')) return opts.failLessons ? fail('Lessons backend failed') : ok(opts.empty ? [] : LESSONS)
    return ok({})
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return { calls }
}

function Harness({ children }: { children: React.ReactNode }) {
  const { login, isAuthenticated } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('admin', 'pw')}>login</button>
      {isAuthenticated ? <div data-testid="authed" /> : null}
      {children}
    </div>
  )
}

async function renderDashboard(opts: SeedOptions) {
  const result = seedBackend(opts)
  render(
    <MemoryRouter>
      <AuthProvider>
        <Harness>
          <Dashboard />
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
  await waitFor(() => expect(screen.getByTestId('authed')).toBeTruthy())
  return result
}

const FULL = ['admission.view', 'enrollments.view', 'finance.contract_view', 'finance.invoice_view', 'teaching.view']

/** The number a named KPI card is actually showing — §5's unit of assertion. */
function kpiValue(label: string): string {
  const card = screen.getByText(label).closest('.kpi-card')
  if (!card) throw new Error(`no .kpi-card around KPI label "${label}"`)
  return card.querySelector('.kpi-value')?.textContent ?? ''
}

const kpiLabels = (): string[] =>
  Array.from(document.querySelectorAll('.kpi-card .kpi-label')).map((el) => el.textContent ?? '')

const callsTo = (calls: SeedResult['calls'], prefix: string) => calls.filter((c) => c.url.startsWith(prefix))

describe('Dashboard', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders the header and every KPI the principal is entitled to', async () => {
    await renderDashboard({ permissions: FULL })
    await waitFor(() => expect(screen.getByRole('heading', { level: 1, name: 'Dashboard' })).toBeTruthy())
    expect(screen.getByText(/^Today ·/)).toBeTruthy()
    expect(kpiLabels()).toEqual(['New admissions', 'Pending enrollments', 'Outstanding invoices', 'Classes today'])
  })

  it('shows only counts the loaded endpoints support', async () => {
    await renderDashboard({ permissions: FULL })
    await waitFor(() => expect(kpiValue('New admissions')).toBe('1'))
    // 1 NEW of 2 requests; PENDING + WAITING_PAYMENT of 3 enrollments;
    // 1 of 2 contracts carries a non-zero invoice balance; 1 of 2 lessons is today.
    expect(kpiValue('Pending enrollments')).toBe('2')
    expect(kpiValue('Outstanding invoices')).toBe('1')
    expect(kpiValue('Classes today')).toBe('1')
    expect(screen.getByText('5000 DZD outstanding')).toBeTruthy()
    expect(screen.getByText('1 received today')).toBeTruthy()
  })

  it('calls each existing endpoint exactly once, with the bounded lesson query', async () => {
    const { calls } = await renderDashboard({ permissions: FULL })
    await waitFor(() => expect(callsTo(calls, '/lessons').length).toBe(1))
    expect(callsTo(calls, '/admission-requests').length).toBe(1)
    expect(callsTo(calls, '/enrollments').length).toBe(1)
    expect(callsTo(calls, '/finance/contracts').length).toBe(1)
    // §21: the lesson read stays capped and server-filtered; only the date
    // narrowing is client-side.
    const lessons = callsTo(calls, '/lessons')[0].url
    expect(lessons).toContain('status=SCHEDULED')
    expect(lessons).toContain('limit=100')
    expect(calls.every((c) => c.method === 'GET' || c.url.endsWith('/auth/login'))).toBe(true)
  })

  it("lists only today's lessons in the classes table", async () => {
    await renderDashboard({ permissions: FULL })
    await waitFor(() => expect(document.querySelectorAll('tbody tr').length).toBe(1))
    const row = document.querySelector('tbody tr')!
    expect(row.textContent).toContain('group group-aa')
    expect(row.textContent).toContain('Lesson 1')
    expect(row.textContent).toContain('Ms A')
    expect(row.querySelector('a')?.getAttribute('href')).toBe('/lessons/ls-1')
    // Yesterday's SCHEDULED lesson came back in the same page and must not show.
    expect(screen.queryByText('Mr B')).toBeNull()
  })

  it('shows new registrations and today-only payments as activity rows', async () => {
    await renderDashboard({ permissions: FULL })
    await waitFor(() => expect(screen.getByText('Lina Zidane')).toBeTruthy())
    expect(screen.getByText('Lina Zidane').closest('a')?.getAttribute('href')).toBe('/admissions/ad-1')
    expect(screen.getByText('1 registration(s) today')).toBeTruthy()
    // CONTACTED is not a new registration.
    expect(screen.queryByText('Omar Said')).toBeNull()

    expect(screen.getByText('CASH · 5000')).toBeTruthy()
    expect(screen.getByText('Invoice inv-1')).toBeTruthy()
    expect(screen.getByText('1 contract(s) with outstanding balance')).toBeTruthy()
    // The 8000 payment settled yesterday — it is not today's activity.
    expect(screen.queryByText('CASH · 8000')).toBeNull()
  })

  it('states honest empties rather than zero-filled widgets', async () => {
    await renderDashboard({ permissions: FULL, empty: true })
    await waitFor(() => expect(screen.getByText('No classes scheduled today')).toBeTruthy())
    expect(screen.getByText('No new admissions.')).toBeTruthy()
    expect(screen.getByText('No payments recorded today.')).toBeTruthy()
    expect(kpiValue('New admissions')).toBe('0')
  })

  it('renders neither the card nor the request for a claim the user lacks', async () => {
    const { calls } = await renderDashboard({ permissions: ['teaching.view'] })
    await waitFor(() => expect(kpiLabels()).toEqual(['Classes today']))
    expect(screen.queryByText('New admissions')).toBeNull()
    expect(screen.queryByText('Pending enrollments')).toBeNull()
    expect(screen.queryByText('Outstanding invoices')).toBeNull()
    // Card headings only — the quick-action row is static navigation, not a card.
    expect(screen.queryByRole('heading', { name: 'New registrations' })).toBeNull()
    expect(screen.queryByRole('heading', { name: 'Payments' })).toBeNull()
    // §22: the gate is not only visual — the unauthorised reads never leave.
    expect(callsTo(calls, '/admission-requests').length).toBe(0)
    expect(callsTo(calls, '/enrollments').length).toBe(0)
    expect(callsTo(calls, '/finance/contracts').length).toBe(0)
  })

  it('needs both finance claims for the outstanding KPI but one for the payments card', async () => {
    const { calls } = await renderDashboard({ permissions: ['finance.contract_view'] })
    // Heading, not text: "Payments" is also a static quick-action link.
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Payments' })).toBeTruthy())
    expect(kpiLabels()).toEqual([])
    expect(callsTo(calls, '/finance/contracts').length).toBe(1)
  })

  it('says so plainly when the principal holds no operational claim', async () => {
    const { calls } = await renderDashboard({ permissions: [] })
    await waitFor(() => expect(screen.getByText('No operational permissions assigned.')).toBeTruthy())
    expect(document.querySelectorAll('.kpi-card').length).toBe(0)
    const business = calls.filter((c) => !c.url.includes('/auth/login') && !c.url.includes('/users/me'))
    expect(business).toEqual([])
  })

  it('reports a failed section without taking the page down', async () => {
    await renderDashboard({ permissions: FULL, failLessons: true })
    await waitFor(() => expect(screen.getByText(/Lessons backend failed/)).toBeTruthy())
    // The KPI must not read 0 when the number was never returned.
    expect(kpiValue('Classes today')).toBe('—')
    expect(kpiValue('New admissions')).toBe('1')
  })

  it('displays no metric that no endpoint answers (§5)', async () => {
    await renderDashboard({ permissions: FULL })
    await waitFor(() => expect(screen.getByRole('heading', { level: 1, name: 'Dashboard' })).toBeTruthy())
    const body = document.body.textContent ?? ''
    expect(body).not.toMatch(/vs (last|previous)/i)
    expect(body).not.toMatch(/attendance rate/i)
    expect(body).not.toMatch(/revenue/i)
    expect(body).not.toMatch(/completion rate/i)
    expect(document.querySelectorAll('.kpi-card .kpi-delta, .kpi-card .kpi-trend').length).toBe(0)
  })
})




