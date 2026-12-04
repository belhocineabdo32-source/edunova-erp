import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import AttendanceWorkspace from './AttendanceWorkspace'
import ReceptionToday from './ReceptionToday'

const GROUP = 'g1'
const SESSION = 's1'

// A realistic 15-student fixture in the MAS scenario shape (synthetic,
// non-sensitive data — no real personal details are used).
const STUDENTS = Array.from({ length: 15 }, (_, i) => ({
  id: `stu-${String(i + 1).padStart(2, '0')}`,
  student_code: `STU-${String(i + 1).padStart(2, '0')}`,
  first_name: 'Student',
  last_name: String(i + 1).padStart(2, '0'),
  status: 'ACTIVE',
}))

const ENROLLMENTS = Array.from({ length: 15 }, (_, i) => ({
  id: `enr-${String(i + 1).padStart(2, '0')}`,
  student_id: `stu-${String(i + 1).padStart(2, '0')}`,
  group_id: GROUP,
  status: 'ACTIVE',
}))

const GROUPS = [
  { id: GROUP, code: 'En-en2/2', name: 'En-en2/2', subject_id: 'sub-1', program_id: 'prg-1', level_id: 'lvl-1' },
  { id: 'g2', code: 'G-A1', name: 'Group A1', subject_id: 'sub-1', program_id: 'prg-1', level_id: 'lvl-1' },
]

// `learning_sessions.starts_at` is an offset-less wall clock — the shape the
// column actually produces, read by `api/sessionTime.ts` without conversion.
const SESSIONS = [
  { id: SESSION, group_id: GROUP, starts_at: '2026-08-18T10:00:00', duration_minutes: 90, room: 'R2' },
  { id: 's2', group_id: 'g2', starts_at: '2026-08-18T09:00:00', duration_minutes: 90, room: 'R1' },
]

const VIEW_PERMS = ['attendance.view', 'groups.view', 'students.view', 'enrollments.view', 'subjects.view', 'programs.view', 'levels.view']
const RECORD_PERMS = [...VIEW_PERMS, 'attendance.record']

interface FetchCall { url: string; init?: RequestInit }

interface Opts {
  permissions?: string[]
  enrollments?: unknown
  attendance?: (enrollmentId: string) => unknown
  sessions?: unknown
  sessionsStatus?: number
  groupsPending?: boolean
  bulkFailure?: { status: number; message: string }
}

function seedBackend(opts: Opts = {}) {
  const calls: FetchCall[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    calls.push({ url: u, init })
    const ok = (data: unknown): Response => ({ ok: true, status: 200, json: async () => data }) as Response
    const fail = (status: number, message: string): Response => ({
      ok: false, status, json: async () => ({ code: 'HTTP_ERROR', message }),
    }) as Response
    if (u.endsWith('/auth/login')) return ok({ access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) return ok({ user_id: 'u1', roles: ['School Admin'], permissions: opts.permissions ?? RECORD_PERMS, tenant_id: 't1' })
    if (u.includes('/groups?')) {
      if (opts.groupsPending) return new Promise(() => { /* never resolves — loading state */ }) as unknown as Response
      return ok(GROUPS)
    }
    if (u.includes('/sessions?')) {
      if (opts.sessionsStatus === 500) return fail(500, 'boom')
      return ok(opts.sessions ?? SESSIONS)
    }
    if (u.includes('/students')) return ok(STUDENTS)
    if (u.endsWith('/subjects')) return ok([{ id: 'sub-1', code: 'Eng', name: 'ENGLISH' }])
    if (u.endsWith('/programs')) return ok([{ id: 'prg-1', code: 'Beehive', name: 'Beehive' }])
    if (u.endsWith('/levels')) return ok([{ id: 'lvl-1', code: 'L2', name: 'Level 2' }])
    const attMatch = u.match(/\/enrollments\/([^/]+)\/attendance$/)
    if (attMatch) {
      if (opts.sessionsStatus !== undefined) return fail(opts.sessionsStatus, 'boom')
      const byEnrollment = opts.attendance ? opts.attendance(attMatch[1]) : []
      return ok(Array.isArray(byEnrollment) ? byEnrollment : [])
    }
    // ACT-10: the roster is one bounded server query, so the list route is
    // reached WITH `?group_id=`. Matching only a bare `/enrollments` would let
    // a regression back to the unbounded tenant scan pass unnoticed.
    if (/\/enrollments(\?|$)/.test(u)) return ok(opts.enrollments ?? ENROLLMENTS)
    const bulkMatch = u.match(/\/sessions\/([^/]+)\/attendance$/)
    if (bulkMatch) {
      // ACT-12 bulk save. The real route is all-or-nothing, so the mock
      // either returns every entry or refuses the whole roster — it must
      // never return a partial list, or a regression to the per-student
      // loop would pass unnoticed.
      if (opts.bulkFailure) return fail(opts.bulkFailure.status, opts.bulkFailure.message)
      const body = JSON.parse(String(init?.body ?? '{}'))
      const entries = Array.isArray(body.entries) ? body.entries : []
      return ok(entries.map((e: { enrollment_id: string; status: string }) => ({
        id: 'rec-' + e.enrollment_id,
        enrollment_id: e.enrollment_id,
        session_id: bulkMatch[1],
        status: e.status,
      })))
    }
    if (u.endsWith('/attendance')) {
      // Legacy per-record route — still on the backend for compatibility.
      if (opts.sessionsStatus !== undefined) return fail(opts.sessionsStatus, 'boom')
      const body = JSON.parse(String(init?.body ?? '{}'))
      return ok({ id: 'rec-' + body.enrollment_id, enrollment_id: body.enrollment_id, session_id: body.session_id, status: body.status })
    }
    return ok({})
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

function renderWorkspace(path = `/attendance/workspace?group_id=${GROUP}`, opts: Opts = {}) {
  const calls = seedBackend(opts)
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/attendance/workspace" element={<AttendanceWorkspace />} />
            <Route path="/attendance" element={<div data-testid="classic-attendance">classic</div>} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return calls
}

function fetchCalls(): FetchCall[] {
  const m = globalThis.fetch as unknown as { mock?: { calls: Array<[unknown, unknown]> } }
  if (!m.mock) return []
  return m.mock.calls.map(([url, init]) => ({ url: String(url), init: init as RequestInit | undefined }))
}

// ACT-12: every save is one POST to the session's roster route. Reading
// the calls through these helpers keeps the tests honest — a screen that
// went back to looping would show up as a count, not as a passing test.
function bulkSaves(): FetchCall[] {
  return fetchCalls().filter(
    (c) => /\/sessions\/[^/]+\/attendance$/.test(c.url) && c.init?.method === 'POST',
  )
}

function perRecordSaves(): FetchCall[] {
  return fetchCalls().filter(
    (c) => c.url.endsWith('/attendance') && !c.url.includes('/sessions/') && c.init?.method === 'POST',
  )
}

/** The per-row status control is a button group, so a status is CHOSEN by its
 *  own name — never by a value the reader cannot see. */
function chooseStatus(studentLabel: string, status: string) {
  const group = screen.getByRole('group', { name: `Status for ${studentLabel}` })
  fireEvent.click(within(group).getByRole('button', { name: status }))
}

function markAllRemaining(status: string) {
  const bulk = document.querySelector('.register-bulk') as HTMLElement
  expect(bulk).toBeTruthy()
  fireEvent.click(within(bulk).getByRole('button', { name: status }))
}

async function selectSession() {
  await waitFor(() => expect(screen.getByRole('option', { name: /En-en2\/2/ })).toBeTruthy())
  const session = screen.getByLabelText('Learning session') as HTMLSelectElement
  fireEvent.change(session, { target: { value: SESSION } })
  // wait until the roster section settles (the counts line OR the empty state)
  await waitFor(() => {
    const settled = document.querySelector('.register-total')
      ?? screen.queryByText('No students are enrolled in this group')
    expect(settled).toBeTruthy()
  })
}

describe('AttendanceWorkspace (UX-04)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('1/3/9 — renders the workspace with a group+session roster of readable student names', async () => {
    renderWorkspace()
    await selectSession()
    // Roster rows: student names (no UUIDs)
    await waitFor(() => expect(screen.getByText('STU-01 · Student 01')).toBeTruthy())
    expect(screen.getByText('STU-15 · Student 15')).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'Attendance' })).toBeTruthy()
  })

  it('2/20 — renders group/session context and the correct summary counts', async () => {
    renderWorkspace()
    await selectSession()
    await waitFor(() => expect(screen.getByText(/Eng · ENGLISH/)).toBeTruthy())
    expect(screen.getByText(/Beehive · Beehive/)).toBeTruthy()
    expect(screen.getByText(/L2 · Level 2/)).toBeTruthy()
    expect(screen.getByText('15 students')).toBeTruthy()
    expect(screen.getByText('15 Present')).toBeTruthy()
    expect(screen.getByText('0 Absent')).toBeTruthy()
    expect(screen.getByText('0 Late')).toBeTruthy()
    // The session is named by when and where it ran — the room is authoritative
    // on a learning session, so it appears in the label and in its own field.
    expect(screen.getAllByText(/R2/).length).toBeGreaterThan(0)
    expect(screen.getAllByText(/Tue 18 Aug 2026/).length).toBeGreaterThan(0)
  })

  it('4 — UUIDs are never displayed', async () => {
    renderWorkspace()
    await selectSession()
    await waitFor(() => expect(screen.getByText('STU-01 · Student 01')).toBeTruthy())
    expect(document.body.textContent).not.toMatch(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/)
  })

  it('5/14 — existing attendance is loaded and recorded rows are locked (no duplicates)', async () => {
    const attendance = (enrollmentId: string) =>
      enrollmentId === 'enr-01'
        ? [{ id: 'rec-old', enrollment_id: 'enr-01', session_id: SESSION, status: 'present' }]
        : []
    renderWorkspace('/attendance/workspace?group_id=g1', { attendance })
    await selectSession()
    // enr-01 student shows "recorded" and is not editable
    await waitFor(() => expect(screen.getByText('recorded')).toBeTruthy())
    const studentRow = screen.getByText('STU-01 · Student 01').closest('tr')!
    expect(studentRow.textContent ?? '').toContain('recorded')
    expect(studentRow.querySelector('.status-toggle')).toBeNull()
    // Save must NOT re-send the recorded enrollment: re-recording a value
    // is a correction, and corrections are rejected vocabulary (A-3).
    fireEvent.click(screen.getByRole('button', { name: 'Save register' }))
    await waitFor(() => expect(screen.getByText(/Register saved — 14 students recorded/)).toBeTruthy())
    expect(bulkSaves().length).toBe(1)
    const entries = JSON.parse(String(bulkSaves()[0].init?.body)).entries
    expect(entries.length).toBe(14)
    expect(entries.some((e: { enrollment_id: string }) => e.enrollment_id === 'enr-01')).toBe(false)
  })

  it('6 — empty roster shows the empty state', async () => {
    renderWorkspace('/attendance/workspace?group_id=g1', { enrollments: [] })
    await selectSession()
    await waitFor(() => expect(screen.getByText('No students are enrolled in this group')).toBeTruthy())
  })

  it('7 — loading state renders while references load', async () => {
    renderWorkspace('/attendance/workspace?group_id=g1', { groupsPending: true })
    await waitFor(() => expect(screen.getByText('Loading the attendance register…')).toBeTruthy())
  })

  it('8 — error state when the session list fails (no blank screen)', async () => {
    renderWorkspace('/attendance/workspace?group_id=g1', { sessionsStatus: 500 })
    await waitFor(() => expect(screen.getByText(/Could not load the attendance register/)).toBeTruthy())
  })

  it('9 — permission gating: no attendance.view → No access', async () => {
    renderWorkspace('/attendance/workspace?group_id=g1', { permissions: ['groups.view'] })
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
    expect(screen.queryByText('Save register')).toBeNull()
  })

  it('10 — Mark all remaining Present sets every unsaved row to Present', async () => {
    renderWorkspace()
    await selectSession()
    chooseStatus('STU-01 · Student 01', 'Absent')
    await waitFor(() => expect(screen.getByText('14 Present')).toBeTruthy())
    expect(screen.getByText('1 Absent')).toBeTruthy()
    markAllRemaining('Present')
    await waitFor(() => expect(screen.getByText('15 Present')).toBeTruthy())
    expect(screen.getByText('0 Absent')).toBeTruthy()
  })

  it('11 — individual status change updates the summary', async () => {
    renderWorkspace()
    await selectSession()
    chooseStatus('STU-01 · Student 01', 'Late')
    chooseStatus('STU-02 · Student 02', 'Absent')
    await waitFor(() => expect(screen.getByText('13 Present')).toBeTruthy())
    expect(screen.getByText('1 Absent')).toBeTruthy()
    expect(screen.getByText('1 Late')).toBeTruthy()
  })

  it('12 — unsaved rows are named, and the save is all-or-nothing', async () => {
    renderWorkspace()
    await selectSession()
    await waitFor(() =>
      expect(screen.getByText('15 unsaved rows — saved together, or not at all.')).toBeTruthy())
  })

  it('13 — ACT-12: the whole register is saved in ONE atomic call', async () => {
    renderWorkspace()
    await selectSession()
    fireEvent.click(screen.getByRole('button', { name: 'Save register' }))
    await waitFor(() => expect(screen.getByText(/Register saved — 15 students recorded/)).toBeTruthy())
    // One request for fifteen students — not fifteen requests.
    expect(bulkSaves().length).toBe(1)
    expect(perRecordSaves().length).toBe(0)
    const save = bulkSaves()[0]
    // The session is the route path, so a roster cannot span sessions.
    expect(save.url).toContain(`/sessions/${SESSION}/attendance`)
    const body = JSON.parse(String(save.init?.body))
    expect(body.entries.length).toBe(15)
    expect(body.entries[0]).toMatchObject({ status: 'present' })
    expect(body.entries[0].enrollment_id).toEqual(expect.stringMatching(/^enr-/))
    // No per-entry session, and no invented field.
    expect(Object.keys(body.entries[0]).sort()).toEqual(['enrollment_id', 'status'])
  })

  it('15 — ACT-12: a rejected register reports the error and saves nothing', async () => {
    renderWorkspace('/attendance/workspace?group_id=g1', {
      bulkFailure: { status: 409, message: 'server rejected' },
    })
    await selectSession()
    fireEvent.click(screen.getByRole('button', { name: 'Save register' }))

    // The commit is all-or-nothing, so there is no partial outcome left to
    // report. The operator is told plainly that nothing was recorded, so
    // they do not go looking for a half-written register.
    await waitFor(() => expect(screen.getByText(/Attendance was not saved/)).toBeTruthy())
    expect(screen.getByText(/server rejected/)).toBeTruthy()
    expect(screen.getByText(/Nothing was recorded/)).toBeTruthy()
    expect(screen.queryByText(/Register saved/)).toBeNull()

    // Nothing is marked saved: every row is still pending and editable.
    expect(screen.getByText('15 unsaved rows — saved together, or not at all.')).toBeTruthy()
    expect(screen.queryByText('recorded')).toBeNull()
    expect(bulkSaves().length).toBe(1)
  })

  it('16 — only parameters the routes actually accept are sent', async () => {
    renderWorkspace()
    await selectSession()
    // `GET /sessions` accepts no group filter, so narrowing by group stays a
    // client-side refinement rather than an invented query parameter.
    const sessionsCall = fetchCalls().find((c) => c.url.includes('/sessions?'))
    expect(sessionsCall?.url).toContain('limit=100')
    expect(sessionsCall?.url).not.toContain('group_id=')
    // `GET /enrollments?group_id=` is the ACT-10 roster filter the route
    // documents, so the roster is one bounded query, not a tenant-wide scan.
    const enrollmentsCall = fetchCalls().find((c) => /\/enrollments\?/.test(c.url))
    expect(enrollmentsCall).toBeTruthy()
    expect(enrollmentsCall?.url).toContain(`group_id=${GROUP}`)
    const unbounded = fetchCalls().find((c) => c.url.endsWith('/enrollments'))
    expect(unbounded).toBeUndefined()
  })

  it('16b — the Schedule handoff narrows the session list to the handed-off group', async () => {
    // Schedule links with `?group_id=` alone, because a lesson carries no
    // session identity (ADR-032 §9). The group therefore has to narrow the
    // session list, or the operator is offered another group's register.
    renderWorkspace()
    await waitFor(() => expect(screen.getByRole('option', { name: /Tue 18 Aug 2026/ })).toBeTruthy())
    const offered = screen.getAllByRole('option')
      .map((o) => (o as HTMLOptionElement).value)
      .filter((v) => v !== '')
    expect(offered).toContain(SESSION)
    expect(offered).not.toContain('s2')
  })

  it('16c — a link carrying only session_id resolves that session and its own group', async () => {
    // The group is read off the SESSION's own `group_id`. That is reading the
    // session, not bridging lesson to session, so the register a deep link
    // opens is anchored to the session the link actually names.
    renderWorkspace(`/attendance/workspace?session_id=${SESSION}`)
    await waitFor(() => expect(document.querySelector('.register-total')).toBeTruthy())
    // The roster is the handed-off session's group, fetched as one bounded query.
    const enrollmentsCall = fetchCalls().find((c) => /\/enrollments\?/.test(c.url))
    expect(enrollmentsCall?.url).toContain(`group_id=${GROUP}`)
    expect(screen.getByText('15 students')).toBeTruthy()
    // And the save is committed against that same session, not another one.
    fireEvent.click(screen.getByRole('button', { name: 'Save register' }))
    await waitFor(() => expect(screen.getByText(/Register saved — 15 students recorded/)).toBeTruthy())
    expect(bulkSaves().length).toBe(1)
    expect(bulkSaves()[0].url).toContain(`/sessions/${SESSION}/attendance`)
  })

  it('17 — no unnecessary finance/books/assessments/certificates requests', async () => {
    renderWorkspace()
    await selectSession()
    const urls = fetchCalls().map((c) => c.url)
    for (const forbidden of ['/finance', '/books', '/certificates', '/assessments', '/documents', '/receipts']) {
      expect(urls.some((u) => u.includes(forbidden))).toBe(false)
    }
  })

  it('19 — no unhandled promise rejections on unexpected payload shapes', async () => {
    const rejections: unknown[] = []
    const onUnhandled = (e: unknown) => rejections.push(e)
    window.addEventListener('unhandledrejection', onUnhandled)
    try {
      // enrollments returns an unexpected object (not an array) — must not crash
      renderWorkspace('/attendance/workspace?group_id=g1', { enrollments: {} })
      await new Promise((r) => setTimeout(r, 60))
      expect(rejections).toEqual([])
    } finally {
      window.removeEventListener('unhandledrejection', onUnhandled)
    }
  })
})

describe('ReceptionToday → Attendance navigation (UX-04 minimal link)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('18 — offers Take Attendance when attendance.view is present', async () => {
    // Dedicated seed for ReceptionToday (it consumes /admission-requests,
    // /enrollments, /finance/contracts and /lessons — all list-shaped).
    // D2 — Reception hot bar always offers Attendance (and Quick access was refactored to a lean
    // permission-aware bar; the single Take Attendance link is the stable anchor).
    const fetchMock = vi.fn(async (url: RequestInfo) => {
      const u = String(url)
      const ok = (data: unknown): Response => ({ ok: true, status: 200, json: async () => data }) as Response
      if (u.endsWith('/auth/login')) return ok({ access_token: 'tok', refresh_token: 'rt' })
      if (u.endsWith('/users/me')) return ok({ user_id: 'u1', roles: ['Reception'], permissions: ['attendance.view', 'students.view', 'admission.view', 'enrollments.view', 'teaching.view', 'finance.contract_view'], tenant_id: 't1' })
      if (u.startsWith('/admission-requests')) return ok([] as unknown[])
      if (u.startsWith('/enrollments')) return ok([] as unknown[])
      if (u.startsWith('/finance/contracts')) return ok([] as unknown[])
      if (u.startsWith('/lessons')) return ok([] as unknown[])
      if (u.includes('/groups?')) return ok([] as unknown[])
      if (u.endsWith('/students')) return ok([] as unknown[])
      return ok({})
    })
    vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
    render(
      <MemoryRouter initialEntries={['/reception']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/reception" element={<ReceptionToday />} />
              <Route path="/attendance/workspace" element={<div data-testid="workspace-route">workspace</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    const links = await screen.findAllByRole('link', { name: 'Attendance' })
    const attendanceLink = links.find((a) => a.getAttribute('href') === '/attendance/workspace')
    expect(attendanceLink).toBeTruthy()
    expect(attendanceLink?.getAttribute('href')).toBe('/attendance/workspace')
  })
})

describe('F4 — Schedule → Attendance context handoff (PILOT-HARDENING-F4)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('F4-1 — exact match: date + time preselects the single matching session', async () => {
    // The handoff carries group_id + date + time. Exactly one session in the
    // group matches both day and time → workspace preselects it automatically.
    renderWorkspace(`/attendance/workspace?group_id=${GROUP}&date=2026-08-18&time=10:00`)
    // The roster settles with the preselected session loaded — no manual
    // selection required.
    await waitFor(() => expect(document.querySelector('.register-total')).toBeTruthy())
    expect(screen.getByText('15 students')).toBeTruthy()
    // The session dropdown shows the preselected session's label.
    const session = screen.getByLabelText('Learning session') as HTMLSelectElement
    expect(session.value).toBe(SESSION)
  })

  it('F4-2 — zero match: date + time match no session → no preselection', async () => {
    // The handoff carries a date/time that does not match any session in the
    // group → workspace does NOT preselect. The operator must choose manually.
    renderWorkspace(`/attendance/workspace?group_id=${GROUP}&date=2026-08-18&time=11:00`)
    await waitFor(() => expect(screen.getByRole('option', { name: /En-en2\/2/ })).toBeTruthy())
    const session = screen.getByLabelText('Learning session') as HTMLSelectElement
    // No value is preselected — the dropdown shows the empty option.
    expect(session.value).toBe('')
    // The roster area is empty (no session chosen yet).
    expect(document.querySelector('.register-total')).toBeNull()
  })

  it('F4-3 — multiple match: date + time match multiple sessions → no preselection', async () => {
    // Two sessions in the same group share the same day and time → workspace
    // does NOT guess. The operator must choose which session to record.
    const sessions = [
      { id: SESSION, group_id: GROUP, starts_at: '2026-08-18T10:00:00', duration_minutes: 90, room: 'R2' },
      { id: 's-duplicate', group_id: GROUP, starts_at: '2026-08-18T10:00:00', duration_minutes: 60, room: 'R3' },
    ]
    renderWorkspace(`/attendance/workspace?group_id=${GROUP}&date=2026-08-18&time=10:00`, { sessions })
    await waitFor(() => expect(screen.getAllByRole('option', { name: /Tue 18 Aug 2026/ }).length).toBeGreaterThanOrEqual(2))
    const session = screen.getByLabelText('Learning session') as HTMLSelectElement
    // No value is preselected — ambiguity means no guess.
    expect(session.value).toBe('')
  })

  it('F4-4 — missing context: no date/time in URL → no preselection (existing behavior)', async () => {
    // The handoff carries only group_id (no date/time) → workspace behaves as
    // before: no preselection, operator chooses the session manually.
    renderWorkspace(`/attendance/workspace?group_id=${GROUP}`)
    await waitFor(() => expect(screen.getByRole('option', { name: /En-en2\/2/ })).toBeTruthy())
    const session = screen.getByLabelText('Learning session') as HTMLSelectElement
    expect(session.value).toBe('')
  })

  it('F4-5 — manual override: user changing session clears the preselect hint', async () => {
    // After the workspace preselects a session, the operator manually changes
    // the session dropdown → the preselect hint is cleared and the new session
    // is loaded normally.
    renderWorkspace(`/attendance/workspace?group_id=${GROUP}&date=2026-08-18&time=10:00`)
    await waitFor(() => expect(document.querySelector('.register-total')).toBeTruthy())
    const session = screen.getByLabelText('Learning session') as HTMLSelectElement
    expect(session.value).toBe(SESSION)
    // Operator manually changes the session.
    fireEvent.change(session, { target: { value: '' } })
    // The roster area clears — no session is selected.
    await waitFor(() => expect(document.querySelector('.register-total')).toBeNull())
    expect(session.value).toBe('')
  })
})

describe('F3 — Group → Session creation context (PILOT-HARDENING-F3)', () => {
  beforeEach(() => vi.restoreAllMocks())

  const CREATE_PERMS = [...RECORD_PERMS, 'attendance.create']

  it('F3-6 — a session just created is selected outright from its explicit session_id', async () => {
    // This is where SessionForm lands: group_id + session_id, both read from
    // the POST response. The register for the NEW session is already open —
    // the operator does not go looking for the session they just made.
    renderWorkspace(`/attendance/workspace?group_id=${GROUP}&session_id=${SESSION}`)
    await waitFor(() => expect(document.querySelector('.register-total')).toBeTruthy())
    expect((screen.getByLabelText('Learning session') as HTMLSelectElement).value).toBe(SESSION)
    expect(screen.getByText('15 students')).toBeTruthy()
    // And the register commits against that same session.
    fireEvent.click(screen.getByRole('button', { name: 'Save register' }))
    await waitFor(() => expect(screen.getByText(/Register saved — 15 students recorded/)).toBeTruthy())
    expect(bulkSaves().length).toBe(1)
    expect(bulkSaves()[0].url).toContain(`/sessions/${SESSION}/attendance`)
  })

  it('F3-7 — an explicit session_id outranks F4 date/time matching', async () => {
    // Two sessions in the SAME group at different times. The date/time hint
    // points at the 10:00 one; the explicit session_id names the 14:00 one.
    // The explicit id wins — a hint is a fallback for when nobody knows the
    // session, never an override of a caller that does.
    const sessions = [
      { id: SESSION, group_id: GROUP, starts_at: '2026-08-18T10:00:00', duration_minutes: 90, room: 'R2' },
      { id: 's-late', group_id: GROUP, starts_at: '2026-08-18T14:00:00', duration_minutes: 90, room: 'R5' },
    ]
    renderWorkspace(
      `/attendance/workspace?group_id=${GROUP}&session_id=s-late&date=2026-08-18&time=10:00`,
      { sessions },
    )
    await waitFor(() => expect(document.querySelector('.register-total')).toBeTruthy())
    expect((screen.getByLabelText('Learning session') as HTMLSelectElement).value).toBe('s-late')
    // Decisive: the session the register is OPEN ON is the explicitly named
    // 14:00/R5 one, not the 10:00/R2 one the stale hint pointed at. Both remain
    // offered in the selector — outranking a hint is not hiding a session.
    const header = document.querySelector('.schedule-week-range')
    expect(header?.textContent).toContain('14:00')
    expect(header?.textContent).toContain('R5')
    expect(header?.textContent).not.toContain('10:00')
    // The register is committed to the named session, not the hinted one.
    fireEvent.click(screen.getByRole('button', { name: 'Save register' }))
    await waitFor(() => expect(screen.getByText(/Register saved — 15 students recorded/)).toBeTruthy())
    expect(bulkSaves()[0].url).toContain('/sessions/s-late/attendance')
  })

  it('F3-8 — New session carries the group already on screen', async () => {
    // The loop closes: a group chosen here travels to the form, so the form
    // does not ask for it again.
    renderWorkspace(`/attendance/workspace?group_id=${GROUP}`, { permissions: CREATE_PERMS })
    await waitFor(() => expect(screen.getByRole('link', { name: 'New session' })).toBeTruthy())
    expect(screen.getByRole('link', { name: 'New session' }).getAttribute('href'))
      .toBe(`/attendance/sessions/new?group_id=${GROUP}`)
  })

  it('F3-8b — with no group on screen, New session stays global', async () => {
    // No group means no context to carry: inventing one would attach a session
    // to a group nobody chose.
    renderWorkspace('/attendance/workspace', { permissions: CREATE_PERMS })
    await waitFor(() => expect(screen.getByRole('link', { name: 'New session' })).toBeTruthy())
    expect(screen.getByRole('link', { name: 'New session' }).getAttribute('href'))
      .toBe('/attendance/sessions/new')
  })

  it('F3-8c — New session is not offered without attendance.create', async () => {
    // Permission gating unchanged: RECORD_PERMS carries record + view, not create.
    renderWorkspace(`/attendance/workspace?group_id=${GROUP}`)
    await waitFor(() => expect(screen.getByRole('option', { name: /En-en2\/2/ })).toBeTruthy())
    expect(screen.queryByRole('link', { name: 'New session' })).toBeNull()
  })

  it('X-DP-02 — a future session is read-only and cannot be saved', async () => {
    const tomorrow = new Date()
    tomorrow.setDate(tomorrow.getDate() + 1)
    const day = `${tomorrow.getFullYear()}-${String(tomorrow.getMonth() + 1).padStart(2, '0')}-${String(tomorrow.getDate()).padStart(2, '0')}`
    renderWorkspace(`/attendance/workspace?group_id=${GROUP}`, {
      sessions: [
        { id: SESSION, group_id: GROUP, starts_at: `${day}T10:00:00`, duration_minutes: 90, room: 'R2' },
      ],
    })
    await selectSession()
    // The screen states the rule before the operator tries to save.
    await waitFor(() => expect(screen.getByText(/This session is in the future/)).toBeTruthy())
    const saveButton = screen.getByRole('button', { name: 'Save register' }) as HTMLButtonElement
    expect(saveButton.disabled).toBe(true)
    const control = screen.getByRole('group', { name: 'Status for STU-01 · Student 01' })
    for (const button of within(control).getAllByRole('button')) {
      expect((button as HTMLButtonElement).disabled).toBe(true)
    }
    // A disabled save can never reach the backend.
    fireEvent.click(saveButton)
    expect(bulkSaves().length).toBe(0)
  })
})
