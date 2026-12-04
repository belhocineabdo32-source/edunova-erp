import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import ReceptionToday from './ReceptionToday'
import type { AdmissionRequest, Enrollment, FinanceContract, Lesson } from '../api/client'

const now = new Date()
const todayISO = now.toISOString()
const yesterday = new Date(now.getTime() - 86400000).toISOString()

// ACT-19: the calendar day this cockpit asks the server for, computed from
// LOCAL parts exactly as the screen does. Never toISOString() — that is UTC and
// would name the wrong business day either side of midnight.
const LOCAL_TODAY = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`

// ---------------------------------------------------------------------------
// Fixtures (today/yesterday dates are authoritative — used for honest
// client-side date filtering)
//
// ACT-19: the admission fixture is now the FOLLOW-UP QUEUE — the rows the
// server returns for ``due_on=<today>``. It is not a list of every request the
// screen then filters, so every row here is by definition due today and the
// screen renders all of them. ``next_follow_up_date`` is the stored projection
// of the latest contact attempt (ADR-033 §19.5), read-only on this screen.
// ---------------------------------------------------------------------------
const FOLLOW_UPS: AdmissionRequest[] = [
  { id: 'ad-1', first_name: 'Lina', last_name: 'Zidane', program_id: 'p1', level_id: 'l1', status: 'CONTACT_SCHEDULED', created_at: todayISO, next_follow_up_date: LOCAL_TODAY },
  { id: 'ad-2', first_name: 'Omar', last_name: 'Said', program_id: 'p1', level_id: 'l1', status: 'CONTACTED', created_at: yesterday, next_follow_up_date: LOCAL_TODAY },
  { id: 'ad-3', first_name: 'Yanis', last_name: 'Khelifi', program_id: 'p1', level_id: 'l1', status: 'CONTACT_SCHEDULED', created_at: yesterday, next_follow_up_date: LOCAL_TODAY },
]

const ENROLLMENTS: Enrollment[] = [
  { id: 'en-1', student_id: 'stu-1', subject_id: 's1', program_id: 'p1', level_id: 'l1', level_code: 'A1', status: 'PENDING' },
  { id: 'en-2', student_id: 'stu-2', subject_id: 's1', program_id: 'p1', level_id: 'l1', level_code: 'B1', status: 'ACTIVE' },
]

const CONTRACTS: FinanceContract[] = [
  {
    id: 'ct-1', enrollment_id: 'en-3', currency: 'DZD', base_amount: 10000, discount_amount: 0, registration_fee: 0, status: 'ACTIVE',
    invoices: [{ id: 'inv-1', contract_id: 'ct-1', number: 'INV-1', due_date: todayISO, amount: 10000, balance: 5000, status: 'PARTIALLY_PAID', payments: [] }],
  },
  {
    id: 'ct-2', enrollment_id: 'en-4', currency: 'DZD', base_amount: 8000, discount_amount: 0, registration_fee: 0, status: 'ACTIVE',
    invoices: [{
      id: 'inv-2', contract_id: 'ct-2', number: 'INV-2', due_date: todayISO, amount: 8000, balance: 0, status: 'PAID',
      payments: [{ id: 'pay-1', invoice_id: 'inv-2', amount: 8000, method: 'CASH', paid_at: todayISO }],
    }],
  },
  {
    id: 'ct-3', enrollment_id: 'en-5', currency: 'DZD', base_amount: 5000, discount_amount: 0, registration_fee: 0, status: 'ACTIVE',
    invoices: [{
      id: 'inv-3', contract_id: 'ct-3', number: 'INV-3', due_date: todayISO, amount: 5000, balance: 5000, status: 'PENDING',
      // Yesterday's payment should NOT appear in "today's payments"
      payments: [{ id: 'pay-2', invoice_id: 'inv-3', amount: 0, method: 'CASH', paid_at: yesterday }],
    }],
  },
]

const LESSONS: Lesson[] = [
  { id: 'ls-1', group_id: 'g-1', lesson_number: 1, start_time: todayISO, teacher_name: 'Ms A', status: 'SCHEDULED', date: todayISO },
  { id: 'ls-2', group_id: 'g-2', lesson_number: 2, start_time: yesterday, teacher_name: 'Mr B', status: 'SCHEDULED', date: yesterday },
]

interface SeedOptions {
  permissions: string[]
  failFinance?: boolean
  deferredFinance?: boolean
}

interface SeedResult {
  calls: Array<{ url: string; method: string }>
  resolveFinance?: (v: unknown) => void
}

function seedBackend(opts: SeedOptions): SeedResult {
  const calls: SeedResult['calls'] = []
  let financeResponder!: (v: unknown) => void
  const financePromise = new Promise((res) => { financeResponder = res })

  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    const method = (init?.method ?? 'GET').toUpperCase()
    calls.push({ url: u, method })
    const ok = (data: unknown) => ({ ok: true, status: 200, json: async () => data }) as Response
    const fail = (message: string) => ({ ok: false, status: 500, json: async () => ({ detail: { code: 'ERROR', message } }) }) as Response

    if (u.endsWith('/auth/login')) return ok({ access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) {
      return ok({ user_id: 'u1', username: 'admin', roles: ['School Admin'], permissions: opts.permissions, tenant_id: 't1' })
    }
    // ACT-19: only the follow-up queue is a legitimate admission read here.
    // Any other /admission-requests URL means the screen went back to fetching
    // every request and filtering client-side, so make that fail loudly rather
    // than pass quietly with the same fixture.
    if (u.startsWith('/admission-requests/follow-ups')) return ok(FOLLOW_UPS)
    if (u.startsWith('/admission-requests')) return fail('Reception must query the follow-up queue, not the whole list')
    if (u.startsWith('/enrollments')) return ok(ENROLLMENTS)
    if (u.startsWith('/finance/contracts')) {
      if (opts.failFinance) return fail('Finance backend failed')
      if (opts.deferredFinance) return financePromise
      return ok(CONTRACTS)
    }
    if (u.startsWith('/lessons')) return ok(LESSONS)
    return ok({})
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return { calls, resolveFinance: opts.deferredFinance ? financeResponder : undefined }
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

async function renderReception(opts: SeedOptions) {
  const result = seedBackend(opts)
  render(
    <MemoryRouter>
      <AuthProvider>
        <Harness>
          <ReceptionToday />
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
  await waitFor(() => expect(screen.getByTestId('authed')).toBeTruthy())
  return result
}

const FULL = [
  'students.view', 'admission.view', 'enrollments.view',
  'finance.contract_view', 'finance.invoice_view', 'finance.payment_view', 'teaching.view',
]

describe('Reception Workspace', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders the workspace header and date', async () => {
    await renderReception({ permissions: FULL })
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Reception' })).toBeTruthy())
    expect(screen.getByText(/^Today ·/)).toBeTruthy()
  })

  it('shows an honest no-access state for a user with no operational permission', async () => {
    await renderReception({ permissions: [] })
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })

  it('shows loading state until the section data settles', async () => {
    const result = seedBackend({ permissions: FULL, deferredFinance: true })
    render(
      <MemoryRouter>
        <AuthProvider>
          <Harness>
            <ReceptionToday />
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('Loading Reception…')).toBeTruthy())
    result.resolveFinance!({ ok: true, status: 200, json: async () => CONTRACTS } as Response)
    await waitFor(() => expect(screen.getByText('Needs attention')).toBeTruthy())
  })

  it('lists today\'s follow-ups, pending enrollment and outstanding invoice under Needs attention', async () => {
    await renderReception({ permissions: FULL })
    await waitFor(() => expect(screen.getByText('Needs attention')).toBeTruthy())
    // ACT-19: the card is the follow-up queue the server returned for today —
    // every row is due today, whatever its created_at, and rows without an open
    // follow-up never arrive at all.
    expect(screen.getByText('Follow-ups today')).toBeTruthy()
    expect(screen.getAllByText('Lina Zidane').length).toBeGreaterThan(0)
    expect(screen.getByText('Yanis Khelifi')).toBeTruthy() // created yesterday, due today
    // Pending enrollment
    expect(screen.getByText('A1')).toBeTruthy()
    // Outstanding invoices present (ct-1 and ct-3 both have a 5000 balance)
    expect(screen.getAllByText('DZD 5000 outstanding').length).toBeGreaterThan(0)
  })

  it('asks the server for the follow-ups of the local business day', async () => {
    const res = await renderReception({ permissions: FULL })
    await waitFor(() => expect(screen.getByText('Needs attention')).toBeTruthy())
    const call = res.calls.find((c) => c.url.startsWith('/admission-requests/follow-ups'))
    expect(call).toBeTruthy()
    expect(call!.method).toBe('GET')
    // The day is stated by the caller (ADR-033 §19.5 — the server refuses to
    // guess a business day), and it is the LOCAL day, not the UTC one.
    expect(call!.url).toBe(`/admission-requests/follow-ups?due_on=${LOCAL_TODAY}`)
    // No Operations-Center vocabulary is smuggled into the query, and the
    // screen never falls back to the unfiltered list.
    const qs = call!.url.split('?')[1] ?? ''
    expect(qs).not.toContain('overdue')
    expect(qs).not.toContain('due_before')
    expect(qs).not.toContain('status=')
    expect(res.calls.filter((c) => c.url.startsWith('/admission-requests')).length).toBe(1)
  })

  it('filters today\'s schedule and payments by date', async () => {
    await renderReception({ permissions: FULL })
    await waitFor(() => expect(screen.getByText('Needs attention')).toBeTruthy())
    // Schedule shows only today's lesson (ls-1)
    expect(screen.getByText('Lesson 1')).toBeTruthy()
    expect(screen.queryByText('Lesson 2')).toBeNull()
    // ACT-19 removed the "Registrations today" card — a client-side created_at
    // filter over every admission request. The follow-up queue replaced it.
    expect(screen.queryByText('Registrations today')).toBeNull()
    // Payments today: only pay-1 (today). pay-2 (yesterday) excluded.
    expect(screen.getByText(/CASH · 8000/)).toBeTruthy()
    expect(screen.queryByText(/CASH · 0/)).toBeNull()
  })

  it('renders honest empty states when there is nothing to show', async () => {
    await renderReception({ permissions: FULL })
    await waitFor(() => expect(screen.getByText('Needs attention')).toBeTruthy())
  })

  it('navigates from a task to the existing action screen', async () => {
    await renderReception({ permissions: FULL })
    await waitFor(() => expect(screen.getByText('Needs attention')).toBeTruthy())
    const admissionLink = screen.getAllByRole('link', { name: /Lina Zidane/ })[0]
    expect(admissionLink.getAttribute('href')).toBe('/admissions/ad-1')
    const lessonLink = screen.getByRole('link', { name: 'Open' }).closest('a')
    expect(lessonLink?.getAttribute('href')).toBe('/lessons/ls-1')
  })

  it('reuses TopbarSearch and QuickActions', async () => {
    // ACT-01 — the hot bar's "New Registration" now starts an Admission
    // request; the gate is `admission.create`, not `students.create`.
    await renderReception({ permissions: [...FULL, 'admission.create'] })
    await waitFor(() => expect(screen.getByText('Needs attention')).toBeTruthy())
    // D2 — Reception now owns its hot bar (New Registration / Find Student / Today's Classes / Payments / Attendance).
    // TopbarSearch + QuickActions remain in AppShell's topbar (global), not duplicated inside Reception body.
    // Two occurrences exist (hot bar card + footer note), so assert via getAll* + href where stable.
    const registrationLinks = screen.getAllByRole('link', { name: 'New Registration' })
    expect(registrationLinks.length).toBeGreaterThanOrEqual(1)
    expect(registrationLinks.some((a) => a.getAttribute('href') === '/admissions/new')).toBe(true)
    const studentLinks = screen.getAllByRole('link', { name: 'Find Student' })
    expect(studentLinks.some((a) => a.getAttribute('href') === '/students')).toBe(true)
    const attendanceLinks = screen.getAllByRole('link', { name: 'Attendance' })
    expect(attendanceLinks.some((a) => a.getAttribute('href') === '/attendance/workspace')).toBe(true)
  })

  it('does not fetch sections whose permission is missing', async () => {
    const res = await renderReception({ permissions: ['students.view'] })
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Reception' })).toBeTruthy())
    const urls = res.calls.map((c) => c.url)
    expect(urls.some((u) => u.startsWith('/admission-requests'))).toBe(false)
    expect(urls.some((u) => u.startsWith('/enrollments'))).toBe(false)
    expect(urls.some((u) => u.startsWith('/finance/contracts'))).toBe(false)
    expect(urls.some((u) => u.startsWith('/lessons'))).toBe(false)
    // No dead sections rendered either
    expect(screen.queryByText('Follow-ups today')).toBeNull()
    expect(screen.queryByText('Today\'s schedule')).toBeNull()
  })

  it('does not send unsupported query parameters', async () => {
    const res = await renderReception({ permissions: FULL })
    await waitFor(() => expect(screen.getByText('Needs attention')).toBeTruthy())
    const lessonsCall = res.calls.find((c) => c.url.startsWith('/lessons'))
    expect(lessonsCall).toBeTruthy()
    const qs = lessonsCall!.url.split('?')[1] ?? ''
    expect(qs).toContain('status=SCHEDULED')
    expect(qs).toContain('limit=100')
    expect(qs).not.toContain('search=')
  })

  it('isolates a section failure so other sections still render', async () => {
    await renderReception({ permissions: FULL, failFinance: true })
    await waitFor(() => expect(screen.getAllByText('Finance backend failed').length).toBeGreaterThan(0))
    // Admissions + enrollments + lessons still render despite finance failure
    expect(screen.getAllByText('Lina Zidane').length).toBeGreaterThan(0)
    expect(screen.getByText('A1')).toBeTruthy()
    expect(screen.getByText('Lesson 1')).toBeTruthy()
  })
})

describe('Reception Workspace empty states', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders empty states when fixtures return nothing', async () => {
    // Use a seed that returns empty lists via a custom local mock.
    const calls: string[] = []
    const fetchMock = vi.fn(async (url: RequestInfo) => {
      const u = String(url)
      calls.push(u)
      const ok = (data: unknown) => ({ ok: true, status: 200, json: async () => data }) as Response
      if (u.endsWith('/auth/login')) return ok({ access_token: 'tok', refresh_token: 'rt' })
      if (u.endsWith('/users/me')) {
        return ok({ user_id: 'u1', roles: ['School Admin'], permissions: FULL, tenant_id: 't1' })
      }
      if (u.startsWith('/admission-requests')) return ok([] as AdmissionRequest[])
      if (u.startsWith('/enrollments')) return ok([] as Enrollment[])
      if (u.startsWith('/finance/contracts')) return ok([] as FinanceContract[])
      if (u.startsWith('/lessons')) return ok([] as Lesson[])
      return ok({})
    })
    vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
    render(
      <MemoryRouter>
        <AuthProvider>
          <Harness>
            <ReceptionToday />
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    // ACT-19: an empty queue says so honestly — it does not fall back to
    // showing every request, and there is no "overdue" bucket to spill into.
    await waitFor(() => expect(screen.getByText('No follow-ups today')).toBeTruthy())
    expect(screen.getByText('No enrollments need attention')).toBeTruthy()
    expect(screen.getByText('No outstanding invoices')).toBeTruthy()
    expect(screen.getByText('No scheduled lessons today')).toBeTruthy()
    expect(screen.getByText('No payments recorded today')).toBeTruthy()
    expect(screen.queryByText('No registrations found today')).toBeNull()
    expect(calls.some((u) => u.startsWith(`/admission-requests/follow-ups?due_on=${LOCAL_TODAY}`))).toBe(true)
  })
})