import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent, cleanup } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import RegistrationConfirm from './RegistrationConfirm'
import EnrollmentsList from './EnrollmentsList'
import FinanceTab from './student360/FinanceTab'
import type { Enrollment, Student, StudentAccount } from '../api/client'

// PILOT-HARDENING-F5 — ENROLLMENT -> CONTRACT HANDOFF COMPLETION.
//
// ACT-29 is the rule this slice serves: creating or confirming an enrollment
// makes no contract, no invoice and no payment. The operator makes the contract,
// explicitly, on a form that already existed and already read
// `/finance/contracts/new?enrollment_id=`. What was missing was the way to reach
// it: `AdmissionEnroll` offered it and nothing else did, so an operator standing
// on a confirmed registration had a complete enrollment and no path onward.
//
// Every assertion here is about NAVIGATION and about the absence of a write.
// The negative ones carry the weight: this slice must not have taught three
// screens to create contracts, must not have added a read to decide whether to
// show a link, and must not have restored the sentence it removed — "a contract
// is created when the registration is confirmed" — which described an automation
// the product forbids. A test that only checked the new wording would not notice
// any of those coming back.
//
// Destination is asserted as a literal, so a handoff that quietly became a
// second workflow (a new route, a modal, a POST) fails here.

const STUDENT_ID = 'stu-1'
const ENROLLMENT_ID = 'enr-1'
const ENROLLMENT_ID_2 = 'enr-2'
const DESTINATION = '/finance/contracts/new'

/** The three surfaces, plus the claim each one needs to be on screen at all. */
const BASE_PERMS = [
  'students.view', 'enrollments.view', 'groups.view', 'finance.contract_view',
]
const CREATE = 'finance.contract_create'

const STUDENT: Student = {
  id: STUDENT_ID, school_id: 't1', student_code: 'STU-0001',
  first_name: 'Ali', last_name: 'Benali', status: 'ACTIVE',
}

const ENROLLMENT: Enrollment = {
  id: ENROLLMENT_ID, student_id: STUDENT_ID, subject_id: 'sub-1', program_id: 'prg-1',
  level_id: 'lv-1', level_code: 'L1', level_name: 'Beginner 1',
  group_id: 'grp-1', current_group_id: 'grp-1',
  status: 'ACTIVE', enrollment_number: 'ENR-2026-0001',
}

const ENROLLMENT_2: Enrollment = {
  id: ENROLLMENT_ID_2, student_id: STUDENT_ID, subject_id: 'sub-1', program_id: 'prg-1',
  level_id: 'lv-2', level_code: 'L2', level_name: 'Elementary 2',
  group_id: null, current_group_id: null, status: 'PENDING',
}

/** One contract, on the FIRST enrollment only — so the second stays uncovered. */
const ACCOUNT: StudentAccount = {
  contract_id: 'ct-1', school_id: 't1', enrollment_id: ENROLLMENT_ID, currency: 'DZD',
  contract_status: 'ACTIVE', total_amount: 10500, paid_amount: 5500, remaining_amount: 5000,
  invoice_id: 'inv-1', invoice_balance: 5000, created_at: null,
}

interface FetchCall { url: string; method: string; body?: unknown }

interface SeedOptions {
  permissions?: string[]
  enrollments?: Enrollment[]
  accounts?: StudentAccount[]
}

/**
 * The wire, as `client.ts` presents it: business routers are root-mounted, so
 * `/api/v1/...` arrives stripped (`/enrollments`, `/finance/student-accounts`)
 * while the identity prefix survives. Every call is recorded, which is what lets
 * the no-write assertions below be about the whole conversation rather than
 * about one endpoint.
 */
function seedBackend(opts: SeedOptions = {}): FetchCall[] {
  const calls: FetchCall[] = []
  const permissions = opts.permissions ?? BASE_PERMS
  const enrollments = opts.enrollments ?? [ENROLLMENT, ENROLLMENT_2]
  const accounts = opts.accounts ?? [ACCOUNT]

  const ok = (status: number, data: unknown) =>
    ({ ok: status < 400, status, json: async () => data }) as Response

  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    const method = (init?.method ?? 'GET').toUpperCase()
    calls.push({ url: u, method, body: init?.body ? JSON.parse(String(init.body)) : undefined })

    if (u.endsWith('/auth/login')) return ok(200, { access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) {
      return ok(200, { user_id: 'u1', username: 'admin', roles: ['School Admin'], permissions, tenant_id: 't1' })
    }
    // The single enrollment, read by id — the confirmation screen's own read.
    if (u === `/enrollments/${ENROLLMENT_ID}`) return ok(200, ENROLLMENT)
    if (u === `/students/${STUDENT_ID}`) return ok(200, STUDENT)
    if (u.startsWith('/finance/student-accounts')) return ok(200, accounts)
    if (u.startsWith('/enrollments')) return ok(200, enrollments)
    if (u.startsWith('/students')) return ok(200, [STUDENT])
    // The single group, read by id — an object, as the confirmation screen asks
    // for it. Ahead of the list read below, which answers an array.
    if (u === '/groups/grp-1') return ok(200, { id: 'grp-1', code: 'G-1', name: 'Group One' })
    if (u.startsWith('/groups')) return ok(200, [{ id: 'grp-1', code: 'G-1', name: 'Group One' }])
    if (u.endsWith('/subjects')) return ok(200, [{ id: 'sub-1', code: 'ENG', name: 'English', is_active: true }])
    if (u.endsWith('/programs')) return ok(200, [{ id: 'prg-1', code: 'PRG-B1', name: 'General English' }])
    if (u.endsWith('/curricula')) return ok(200, [])
    if (u.endsWith('/levels')) {
      return ok(200, [
        { id: 'lv-1', code: 'L1', name: 'Beginner 1', curriculum_id: null, order_index: 1, is_active: true },
        { id: 'lv-2', code: 'L2', name: 'Elementary 2', curriculum_id: null, order_index: 2, is_active: true },
      ])
    }
    return ok(200, [])
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return calls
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

/**
 * The receiving form, as a stub on its real path.
 *
 * Standing in for `ContractForm` is deliberate: this slice is about the three
 * surfaces that hand off, not about the form that receives. What the stub proves
 * is that following the link ARRIVES at the existing destination and that
 * arriving there wrote nothing — the assertion that separates a handoff from a
 * second creation path.
 */
const DESTINATION_ROUTE = (
  <Route path={DESTINATION} element={<div data-testid="contract-form-stub" />} />
)

async function renderAt(entry: string, routes: React.ReactNode, opts: SeedOptions = {}) {
  const calls = seedBackend(opts)
  render(
    <MemoryRouter initialEntries={[entry]}>
      <AuthProvider>
        <Harness>
          <Routes>
            {routes}
            {DESTINATION_ROUTE}
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  await waitFor(() => expect(screen.getByTestId('authed')).toBeTruthy())
  return calls
}

const renderConfirm = (opts: SeedOptions = {}) =>
  renderAt(
    `/students/${STUDENT_ID}/registrations/${ENROLLMENT_ID}/confirm`,
    <Route
      path="/students/:studentId/registrations/:enrollmentId/confirm"
      element={<RegistrationConfirm />}
    />,
    opts,
  )

const renderList = (opts: SeedOptions = {}) =>
  renderAt('/enrollments', <Route path="/enrollments" element={<EnrollmentsList />} />, opts)

/** FinanceTab is mounted directly, with the props the Student 360 shell passes
 *  it, so the panel is tested as the panel and not through a lazy tab bar. */
function renderFinanceTab(opts: SeedOptions = {}) {
  const enrollments = opts.enrollments ?? [ENROLLMENT, ENROLLMENT_2]
  return renderAt(
    '/finance-handoff-host',
    <Route
      path="/finance-handoff-host"
      element={(
        <FinanceTab
          studentId={STUDENT_ID}
          student={STUDENT}
          enrollments={enrollments}
          onNotice={() => {}}
          onEnrollmentsChanged={() => {}}
        />
      )}
    />,
    opts,
  )
}

/** Everything the operator can read, as one string. */
const pageText = () => document.body.textContent ?? ''

/** The writes that reached the wire. `[]` is the whole guarantee of this slice:
 *  three new links, and not one record created by any of them. */
const writes = (calls: FetchCall[]) =>
  calls.filter((c) => c.method !== 'GET' && !c.url.includes('/auth/'))

/** Every handoff anchor on the page, as the destination it points at. */
const handoffHrefs = () =>
  Array.from(document.querySelectorAll('a'))
    .map((a) => a.getAttribute('href') ?? '')
    .filter((href) => href.startsWith(DESTINATION))

/** Follow the handoff and report where the operator landed. */
async function followHandoff(calls: FetchCall[], link: HTMLElement) {
  fireEvent.click(link)
  await waitFor(() => expect(screen.getByTestId('contract-form-stub')).toBeTruthy())
  return calls
}

// ---------------------------------------------------------------------------
// A — RegistrationConfirm: the screen a registration ends on.
// ---------------------------------------------------------------------------

describe('F5 §A — RegistrationConfirm hands off to the existing contract form', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('offers the handoff to an operator who may create a contract', async () => {
    await renderConfirm({ permissions: [...BASE_PERMS, CREATE] })
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Registration confirmation' })).toBeTruthy())

    const link = screen.getByTestId('finance-handoff')
    expect(link.textContent).toBe('Create contract')
    // The ACTUAL enrollment from the route, on the destination that already
    // exists — not a new route, and not an id fetched or invented here.
    expect(link.getAttribute('href')).toBe(`${DESTINATION}?enrollment_id=${ENROLLMENT_ID}`)
  })

  it('hides the handoff from an operator who may not create a contract', async () => {
    await renderConfirm({ permissions: BASE_PERMS })
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Registration confirmation' })).toBeTruthy())

    expect(screen.queryByTestId('finance-handoff')).toBeNull()
    expect(handoffHrefs()).toEqual([])
    // Nothing is refused either: there is no action here being denied, so the
    // screen does not acquire a permission sentence it has no reason to print.
    expect(pageText()).not.toMatch(/don't have permission/i)
  })

  it('keeps every action and identifier the screen already had', async () => {
    await renderConfirm({ permissions: [...BASE_PERMS, CREATE] })
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Registration confirmation' })).toBeTruthy())

    // The way back to the student, and the group link, are untouched.
    expect(screen.getByRole('link', { name: '← Student' }).getAttribute('href')).toBe(`/students/${STUDENT_ID}`)
    expect(screen.getByRole('link', { name: 'G-1 · Group One' }).getAttribute('href')).toBe('/groups/grp-1')
    // The canonical identifiers are still read-only and still named as such.
    expect(screen.getByText('STU-0001')).toBeTruthy()
    expect(screen.getByText('ENR-2026-0001')).toBeTruthy()
    expect(pageText()).toContain(
      'Canonical identifiers (STU / ENR / group code) are read-only, immutable and server-generated.',
    )
  })

  it('navigates, and writes nothing on the way', async () => {
    const calls = await renderConfirm({ permissions: [...BASE_PERMS, CREATE] })
    await waitFor(() => expect(screen.getByTestId('finance-handoff')).toBeTruthy())
    // Arriving at the screen read the registration; it never touched Finance.
    expect(calls.filter((c) => c.url.includes('/finance'))).toEqual([])

    await followHandoff(calls, screen.getByTestId('finance-handoff'))
    expect(writes(calls)).toEqual([])
    expect(calls.filter((c) => c.url.includes('/finance'))).toEqual([])
  })
})

// ---------------------------------------------------------------------------
// B — EnrollmentsList: one row-level handoff per enrollment.
// ---------------------------------------------------------------------------

describe('F5 §B — EnrollmentsList hands off per enrollment row', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('offers a handoff on each row, carrying that row’s own enrollment id', async () => {
    await renderList({ permissions: [...BASE_PERMS, CREATE] })
    await waitFor(() => expect(document.querySelectorAll('tbody tr').length).toBe(2))

    // Two rows, two distinct ids — the assertion that the link is per-row rather
    // than one button that guessed which enrollment it meant.
    expect(handoffHrefs()).toEqual([
      `${DESTINATION}?enrollment_id=${ENROLLMENT_ID}`,
      `${DESTINATION}?enrollment_id=${ENROLLMENT_ID_2}`,
    ])
    expect(screen.getByTestId(`finance-handoff-${ENROLLMENT_ID}`).textContent).toBe('Contract')
  })

  it('hides the handoff without the claim, and keeps the rows', async () => {
    await renderList({ permissions: BASE_PERMS })
    await waitFor(() => expect(document.querySelectorAll('tbody tr').length).toBe(2))

    expect(handoffHrefs()).toEqual([])
    expect(screen.queryByTestId(`finance-handoff-${ENROLLMENT_ID}`)).toBeNull()
    expect(pageText()).not.toMatch(/don't have permission/i)
  })

  it('leaves the existing row action and the header action intact', async () => {
    await renderList({ permissions: [...BASE_PERMS, CREATE, 'enrollments.create'] })
    await waitFor(() => expect(document.querySelectorAll('tbody tr').length).toBe(2))

    // The pre-existing per-row Student link, on both rows, unchanged.
    expect(screen.getAllByRole('link', { name: 'Student' }).map((a) => a.getAttribute('href')))
      .toEqual([`/students/${STUDENT_ID}`, `/students/${STUDENT_ID}`])
    // And the header's own action, which this slice does not touch.
    expect(screen.getByRole('link', { name: '+ New Enrollment' }).getAttribute('href')).toBe('/students')
    // The roster still resolves names rather than printing ids.
    expect(screen.getAllByText('Ali Benali').length).toBeGreaterThan(0)
  })

  it('navigates, and writes nothing on the way', async () => {
    const calls = await renderList({ permissions: [...BASE_PERMS, CREATE] })
    await waitFor(() => expect(document.querySelectorAll('tbody tr').length).toBe(2))
    expect(calls.filter((c) => c.url.includes('/finance'))).toEqual([])

    await followHandoff(calls, screen.getByTestId(`finance-handoff-${ENROLLMENT_ID_2}`))
    expect(writes(calls)).toEqual([])
    expect(calls.filter((c) => c.url.includes('/finance'))).toEqual([])
  })
})

// ---------------------------------------------------------------------------
// C — FinanceTab: the false statement, removed, and the handoff in its place.
// ---------------------------------------------------------------------------

describe('F5 §C — the Student 360 Finance panel tells the truth about ACT-29', () => {
  beforeEach(() => vi.restoreAllMocks())

  /** The sentence this slice removed, in the shape it was written in. */
  const expectNoAutomationClaim = () => {
    expect(pageText()).not.toMatch(/A contract is created for an enrollment when the registration is confirmed/i)
    expect(pageText()).not.toMatch(/contract is created .*when the registration is confirmed/i)
    expect(pageText()).not.toMatch(/automatically/i)
  }

  it('says a confirmed registration creates no contract, when there is none', async () => {
    await renderFinanceTab({ accounts: [] })
    await waitFor(() => expect(screen.getByText('No contract for this student')).toBeTruthy())

    expectNoAutomationClaim()
    // What actually happens instead, with the one consequence that is ratified:
    // the contract is explicit, and its first invoice arrives with it.
    expect(pageText()).toContain('Confirming a registration does not create a contract.')
    expect(pageText()).toContain('created explicitly for an enrollment')
    expect(pageText()).toContain('its first invoice is issued with it')
    // And no figure, no date-derived claim, nowhere on the panel.
    for (const blocked of ['overdue', 'ageing', 'aging', 'outstanding', 'due date', 'payer', 'delinquen']) {
      expect(pageText().toLowerCase()).not.toContain(blocked)
    }
  })

  it('offers the handoff for the enrollment that has no contract', async () => {
    await renderFinanceTab({ permissions: [...BASE_PERMS, CREATE], accounts: [] })
    await waitFor(() => expect(screen.getByText('No contract for this student')).toBeTruthy())

    // Both enrollments are uncovered, so both are offered — each with its own id.
    expect(handoffHrefs()).toEqual([
      `${DESTINATION}?enrollment_id=${ENROLLMENT_ID}`,
      `${DESTINATION}?enrollment_id=${ENROLLMENT_ID_2}`,
    ])
    expect(screen.getByTestId(`finance-handoff-${ENROLLMENT_ID_2}`).textContent)
      .toBe('Create contract — L2 · Elementary 2')
  })

  it('offers only the uncovered enrollment once one contract exists', async () => {
    await renderFinanceTab({ permissions: [...BASE_PERMS, CREATE] })
    await waitFor(() => expect(screen.getByText('Partially paid')).toBeTruthy())

    // The first enrollment has a contract, so it is not offered a second one;
    // the duplicate rule stays where it already lives, on the receiving form.
    expect(handoffHrefs()).toEqual([`${DESTINATION}?enrollment_id=${ENROLLMENT_ID_2}`])
    expect(screen.queryByTestId(`finance-handoff-${ENROLLMENT_ID}`)).toBeNull()
  })

  it('shows no inaccessible link to an operator who may not create a contract', async () => {
    await renderFinanceTab({ permissions: BASE_PERMS })
    await waitFor(() => expect(screen.getByText('Partially paid')).toBeTruthy())

    expect(handoffHrefs()).toEqual([])
    expect(screen.queryByTestId(`finance-handoff-${ENROLLMENT_ID_2}`)).toBeNull()
    // The existing convention instead: REPAIR-03's sentence, and the canonical
    // code that produced it appears nowhere on the page.
    expect(pageText()).toContain("You don't have permission to create contracts.")
    expect(pageText()).not.toContain(CREATE)
    expectNoAutomationClaim()
  })

  it('offers nothing when every enrollment is already covered', async () => {
    await renderFinanceTab({
      permissions: [...BASE_PERMS, CREATE],
      // The second contract is settled, so the two rows are told apart by their
      // own payment label rather than both reading "Partially paid".
      accounts: [
        ACCOUNT,
        {
          ...ACCOUNT, contract_id: 'ct-2', enrollment_id: ENROLLMENT_ID_2, invoice_id: 'inv-2',
          total_amount: 4000, paid_amount: 4000, remaining_amount: 0, invoice_balance: 0,
        },
      ],
    })
    await waitFor(() => expect(screen.getByText('Partially paid')).toBeTruthy())

    expect(handoffHrefs()).toEqual([])
    expect(pageText()).not.toMatch(/has no contract yet|have no contract yet/)
    expect(document.querySelectorAll('tbody tr').length).toBe(2)
  })

  it('keeps the certified panel exactly as it was — one row per contract, no total', async () => {
    await renderFinanceTab({ permissions: [...BASE_PERMS, CREATE] })
    await waitFor(() => expect(screen.getByText('Partially paid')).toBeTruthy())

    // The seven columns still read the aggregate, and the covered row still
    // opens its own contract and invoice.
    expect(screen.getByText('L1 · Beginner 1')).toBeTruthy()
    expect(screen.getByText('Active')).toBeTruthy()
    expect(screen.getByText('10,500 DA')).toBeTruthy()
    expect(screen.getByText('5,500 DA')).toBeTruthy()
    expect(screen.getByText('5,000 DA')).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Contract' }).getAttribute('href')).toBe('/finance/contracts/ct-1')
    expect(screen.getByRole('link', { name: 'Invoice' }).getAttribute('href')).toBe('/finance/invoices/inv-1')
    // The obligation belongs to the enrollment, so no per-student sum appears —
    // not even now that this panel also names an enrollment without a contract.
    expect(screen.queryByText(/total for this student/i)).toBeNull()
    expect(document.querySelectorAll('tbody tr').length).toBe(1)
    expect(pageText()).toContain(
      'One account per contract — each enrollment carries its own obligation and they are never combined.',
    )
  })

  it('reads the aggregate once, and writes nothing', async () => {
    const calls = await renderFinanceTab({ permissions: [...BASE_PERMS, CREATE], accounts: [] })
    await waitFor(() => expect(screen.getByText('No contract for this student')).toBeTruthy())

    // Deciding whether to offer the handoff cost no request: the panel derives
    // it from rows it already holds, and never asks per enrollment.
    expect(calls.filter((c) => c.url.includes('/finance')).map((c) => c.url))
      .toEqual(['/finance/student-accounts'])
    expect(writes(calls)).toEqual([])

    await followHandoff(calls, screen.getByTestId(`finance-handoff-${ENROLLMENT_ID}`))
    expect(writes(calls)).toEqual([])
    expect(calls.filter((c) => c.url.includes('/finance')).map((c) => c.url))
      .toEqual(['/finance/student-accounts'])
  })
})

// ---------------------------------------------------------------------------
// D — the slice as a whole: navigation only, on every surface.
// ---------------------------------------------------------------------------

describe('F5 §D — no Finance mutation is introduced by any of the three links', () => {
  beforeEach(() => vi.restoreAllMocks())

  const SURFACES: Array<{ name: string; render: () => Promise<FetchCall[]>; find: () => HTMLElement }> = [
    {
      name: 'RegistrationConfirm',
      render: async () => {
        const calls = await renderConfirm({ permissions: [...BASE_PERMS, CREATE] })
        await waitFor(() => expect(screen.getByTestId('finance-handoff')).toBeTruthy())
        return calls
      },
      find: () => screen.getByTestId('finance-handoff'),
    },
    {
      name: 'EnrollmentsList',
      render: async () => {
        const calls = await renderList({ permissions: [...BASE_PERMS, CREATE] })
        await waitFor(() => expect(screen.getByTestId(`finance-handoff-${ENROLLMENT_ID}`)).toBeTruthy())
        return calls
      },
      find: () => screen.getByTestId(`finance-handoff-${ENROLLMENT_ID}`),
    },
    {
      name: 'FinanceTab',
      render: async () => {
        const calls = await renderFinanceTab({ permissions: [...BASE_PERMS, CREATE], accounts: [] })
        await waitFor(() => expect(screen.getByTestId(`finance-handoff-${ENROLLMENT_ID}`)).toBeTruthy())
        return calls
      },
      find: () => screen.getByTestId(`finance-handoff-${ENROLLMENT_ID}`),
    },
  ]

  it.each(SURFACES)('$name — the link is an anchor to the existing form, and posting nothing', async ({ render, find }) => {
    const calls = await render()
    const link = find()

    // An anchor, not a button: nothing on these screens submits.
    expect(link.tagName).toBe('A')
    expect(link.getAttribute('href')).toBe(`${DESTINATION}?enrollment_id=${ENROLLMENT_ID}`)

    await followHandoff(calls, link)
    // No POST /finance/contracts, and no other Finance write of any kind.
    expect(calls.filter((c) => c.url.includes('/finance/contracts'))).toEqual([])
    expect(writes(calls)).toEqual([])

    cleanup()
  })
})
