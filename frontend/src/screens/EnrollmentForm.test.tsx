import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import EnrollmentForm from '../screens/EnrollmentForm'
import StudentDetail from '../screens/StudentDetail'

const SUBJECT = 'sub-1'
const PROGRAM = 'prg-1'
const LEVEL = 'lvl-1'
const CURRICULUM = 'cur-1'
const GROUP = 'grp-1'
const STUDENT = 'stu-1'

interface FetchCall {
  url: string
  init?: RequestInit
}

function seedBackend(permissions: string[], groups?: unknown[]) {
  const calls: FetchCall[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    calls.push({ url: u, init })
    if (u.endsWith('/auth/login')) {
      return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    }
    if (u.endsWith('/users/me')) {
      return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['School Admin'], permissions, tenant_id: 't1' }) } as Response
    }
    if (u.endsWith('/subjects')) {
      return { ok: true, status: 200, json: async () => ([{ id: SUBJECT, code: 'MATH', name: 'Math' }]) } as Response
    }
    if (u.endsWith('/curricula')) {
      return { ok: true, status: 200, json: async () => ([{ id: CURRICULUM, code: 'CUR', name: 'Default', program_id: PROGRAM }]) } as Response
    }
    if (u.endsWith('/programs')) {
      return { ok: true, status: 200, json: async () => ([{ id: PROGRAM, code: 'PRG-B1', name: 'B1' }]) } as Response
    }
    if (u.endsWith('/levels')) {
      return { ok: true, status: 200, json: async () => ([{ id: LEVEL, code: 'L1', name: 'Level 1', curriculum_id: CURRICULUM }]) } as Response
    }
    // ACT-29 — the groups read is now narrowed by the SERVER on whichever of
    // subject/program/level is chosen, so the mock filters exactly the way
    // `ListGroupsHandler` does. A screen that dropped the filters would be
    // caught by the compatibility test below, which no longer has a client-side
    // filter to fall back on.
    if (u.startsWith('/groups')) {
      const q = new URL(u, 'http://x').searchParams
      const rows = (groups ?? [
        {
          id: GROUP, code: 'G-A1', name: 'Group A1',
          subject_id: SUBJECT, program_id: PROGRAM, level_id: LEVEL,
          min_capacity: 6, max_capacity: 12, status: 'OPEN',
        },
        { id: 'grp-other', code: 'G-OTHER', name: 'Group Other', subject_id: 'sub-x', program_id: 'prg-x', level_id: 'lvl-x' },
      ]) as Array<Record<string, unknown>>
      const filtered = rows.filter((g) =>
        (!q.get('subject_id') || g.subject_id === q.get('subject_id')) &&
        (!q.get('program_id') || g.program_id === q.get('program_id')) &&
        (!q.get('level_id') || g.level_id === q.get('level_id')),
      )
      return { ok: true, status: 200, json: async () => filtered } as Response
    }
    // ADR-037 §18 — the student's own guardian links, with the guardian composed
    // by the server (the read the screen relies on to avoid N extra calls).
    if (u.endsWith(`/students/${STUDENT}/guardians`)) {
      return {
        ok: true, status: 200,
        json: async () => ([{
          id: 'sg-1', student_id: STUDENT, guardian_id: 'gua-1', relationship: 'MOTHER',
          guardian: { id: 'gua-1', full_name: 'Mary Lovelace', phone: '+213555' },
        }]),
      } as Response
    }
    // ACT-29 — the identity filter this screen uses to notice that the better
    // path exists. Answers only when the filter is actually sent.
    if (u.startsWith('/admission-requests')) {
      const q = new URL(u, 'http://x').searchParams
      const rows = q.get('student_id') === STUDENT
        ? [{ id: 'adm-9', student_id: STUDENT, first_name: 'Ada', last_name: 'Lovelace', status: 'CONFIRMED', program_id: PROGRAM, level_id: LEVEL }]
        : []
      return { ok: true, status: 200, json: async () => rows } as Response
    }
    if (u.endsWith(`/students/${STUDENT}`)) {
      return {
        ok: true, status: 200,
        json: async () => ({ id: STUDENT, student_code: 'STU-1', first_name: 'Ada', last_name: 'Lovelace', gender: 'FEMALE', status: 'ACTIVE' }),
      } as Response
    }
    if (u.endsWith(`/enrollments?student_id=${STUDENT}`)) {
      return { ok: true, status: 200, json: async () => ([]) } as Response
    }
    if (u.endsWith('/enrollments')) {
      return {
        ok: true, status: 201,
        json: async () => ({ id: 'enr-1', student_id: STUDENT, subject_id: SUBJECT, program_id: PROGRAM, level_id: LEVEL, level_code: 'L1', level_name: 'Level 1', group_id: GROUP, status: 'PENDING' }),
      } as Response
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

function renderAt(path: string, permissions: string[]) {
  const calls = seedBackend(permissions)
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/students/:studentId/enroll" element={<EnrollmentForm />} />
            <Route path="/students/:studentId" element={<div data-testid="student-detail-route">student detail</div>} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return calls
}

function fetchMockCalls(): FetchCall[] {
  const m = globalThis.fetch as unknown as { mock?: { calls: Array<[unknown, unknown]> } }
  if (!m.mock) return []
  return m.mock.calls.map(([url, init]) => ({ url: String(url), init: init as RequestInit | undefined }))
}

const REF_PERMS = ['enrollments.create', 'enrollments.view', 'subjects.view', 'programs.view', 'levels.view', 'groups.view']

describe('EnrollmentForm', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('submits the certified EnrollmentCreate payload and navigates back to the student', async () => {
    renderAt(`/students/${STUDENT}/enroll`, REF_PERMS)
    await waitFor(() => expect(screen.getByRole('option', { name: 'MATH · Math' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Subject'), { target: { value: SUBJECT } })
    fireEvent.change(screen.getByLabelText('Program'), { target: { value: PROGRAM } })
    fireEvent.change(screen.getByLabelText('Curriculum'), { target: { value: CURRICULUM } })
    fireEvent.change(screen.getByLabelText('Level'), { target: { value: LEVEL } })
    fireEvent.change(screen.getByLabelText('Group (optional)'), { target: { value: GROUP } })
    fireEvent.click(screen.getByRole('button', { name: 'Create enrollment' }))
    await waitFor(() => expect(screen.getByTestId('student-detail-route')).toBeTruthy())
    const post = fetchMockCalls().find((c) => c.url === '/enrollments' && c.init?.method === 'POST')
    expect(post).toBeTruthy()
    const body = JSON.parse(String(post!.init!.body))
    expect(body).toMatchObject({
      student_id: STUDENT,
      subject_id: SUBJECT,
      program_id: PROGRAM,
      level_id: LEVEL,
      level_code: 'L1',
      level_name: 'Level 1',
      group_id: GROUP,
      initial_status: 'PENDING',
    })
    expect(body).not.toHaveProperty('tenant_id')
  })

  it('validates required references client-side without calling the API', async () => {
    const calls = renderAt(`/students/${STUDENT}/enroll`, REF_PERMS)
    await waitFor(() => expect(screen.getByRole('option', { name: 'MATH · Math' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Create enrollment' }))
    await waitFor(() => expect(screen.getByText(/Subject, program, curriculum and level are required/)).toBeTruthy())
    expect(calls.filter((c) => c.url === '/enrollments').length).toBe(0)
  })

  it('gates the form for roles without enrollments.create', async () => {
    renderAt(`/students/${STUDENT}/enroll`, ['enrollments.view'])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })

  // ACADEMIC-01 — dependent selectors: incompatible options are not rendered.
  it('only lists groups compatible with the selected subject/program/level', async () => {
    renderAt(`/students/${STUDENT}/enroll`, REF_PERMS)
    await waitFor(() => expect(screen.getByRole('option', { name: 'MATH · Math' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Subject'), { target: { value: SUBJECT } })
    fireEvent.change(screen.getByLabelText('Program'), { target: { value: PROGRAM } })
    fireEvent.change(screen.getByLabelText('Curriculum'), { target: { value: CURRICULUM } })
    fireEvent.change(screen.getByLabelText('Level'), { target: { value: LEVEL } })
    // Group A1 (matching context) is offered; Group Other (foreign context) is not.
    expect(screen.getByRole('option', { name: 'G-A1 · Group A1' })).toBeTruthy()
    expect(screen.queryByRole('option', { name: 'G-OTHER · Group Other' })).toBeNull()
  })

  // ACADEMIC-01 — downstream selections clear when an upstream selection changes.
  it('clears downstream selections when an upstream selector changes', async () => {
    renderAt(`/students/${STUDENT}/enroll`, REF_PERMS)
    await waitFor(() => expect(screen.getByRole('option', { name: 'MATH · Math' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Subject'), { target: { value: SUBJECT } })
    fireEvent.change(screen.getByLabelText('Program'), { target: { value: PROGRAM } })
    fireEvent.change(screen.getByLabelText('Curriculum'), { target: { value: CURRICULUM } })
    fireEvent.change(screen.getByLabelText('Level'), { target: { value: LEVEL } })
    fireEvent.change(screen.getByLabelText('Group (optional)'), { target: { value: GROUP } })
    expect((screen.getByLabelText('Group (optional)') as HTMLSelectElement).value).toBe(GROUP)

    // Changing the program resets curriculum, level and group.
    fireEvent.change(screen.getByLabelText('Program'), { target: { value: '' } })
    expect((screen.getByLabelText('Curriculum') as HTMLSelectElement).value).toBe('')
    expect((screen.getByLabelText('Level') as HTMLSelectElement).value).toBe('')
    expect((screen.getByLabelText('Group (optional)') as HTMLSelectElement).value).toBe('')

    // Changing the subject clears the group too.
    fireEvent.change(screen.getByLabelText('Program'), { target: { value: PROGRAM } })
    fireEvent.change(screen.getByLabelText('Curriculum'), { target: { value: CURRICULUM } })
    fireEvent.change(screen.getByLabelText('Level'), { target: { value: LEVEL } })
    fireEvent.change(screen.getByLabelText('Group (optional)'), { target: { value: GROUP } })
    fireEvent.change(screen.getByLabelText('Subject'), { target: { value: '' } })
    expect((screen.getByLabelText('Group (optional)') as HTMLSelectElement).value).toBe('')
  })

  // ACADEMIC-01 — explicit empty state when no group matches the chain.
  it('explains when no group matches the selected academic context', async () => {
    // Seed groups that never match the chosen subject (sub-1).
    seedBackend(REF_PERMS, [
      { id: 'grp-a', code: 'G-A', name: 'Group A', subject_id: 'sub-x', program_id: 'prg-x', level_id: 'lvl-x' },
      { id: 'grp-b', code: 'G-B', name: 'Group B', subject_id: 'sub-y', program_id: 'prg-y', level_id: 'lvl-y' },
    ])
    render(
      <MemoryRouter initialEntries={[`/students/${STUDENT}/enroll`]}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/students/:studentId/enroll" element={<EnrollmentForm />} />
              <Route path="/students/:studentId" element={<div data-testid="student-detail-route">student detail</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByRole('option', { name: 'MATH · Math' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Subject'), { target: { value: SUBJECT } })
    fireEvent.change(screen.getByLabelText('Program'), { target: { value: PROGRAM } })
    fireEvent.change(screen.getByLabelText('Curriculum'), { target: { value: CURRICULUM } })
    fireEvent.change(screen.getByLabelText('Level'), { target: { value: LEVEL } })
    await waitFor(() =>
      expect(screen.getByText(/No groups match the selected subject, program and level/)).toBeTruthy(),
    )
  })
  // ACT-29 — P-11: the three initial states are offered in the operator's words.
  // The tokens are what goes on the wire, and the payload assertion above still
  // pins PENDING, so the label can never drift into being the value.
  it('offers the initial status in words, never as the raw enum token', async () => {
    renderAt(`/students/${STUDENT}/enroll`, REF_PERMS)
    await waitFor(() => expect(screen.getByRole('option', { name: 'MATH · Math' })).toBeTruthy())
    const select = screen.getByLabelText('Initial status') as HTMLSelectElement
    expect(Array.from(select.options).map((o) => o.textContent)).toEqual([
      'Pending', 'Waiting for placement', 'Waiting for payment',
    ])
    expect(Array.from(select.options).map((o) => o.value)).toEqual([
      'PENDING', 'WAITING_PLACEMENT', 'WAITING_PAYMENT',
    ])
    for (const token of ['WAITING_PLACEMENT', 'WAITING_PAYMENT']) {
      expect(screen.queryByRole('option', { name: token })).toBeNull()
    }
  })

  // ACT-29 — the compatible groups are narrowed by the server. The assertion is
  // on the request, because that is the part a client-side filter would fake.
  it('asks the server for the compatible groups, and shows what a group declares', async () => {
    const calls = renderAt(`/students/${STUDENT}/enroll`, REF_PERMS)
    await waitFor(() => expect(screen.getByRole('option', { name: 'MATH · Math' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Subject'), { target: { value: SUBJECT } })
    fireEvent.change(screen.getByLabelText('Program'), { target: { value: PROGRAM } })
    fireEvent.change(screen.getByLabelText('Curriculum'), { target: { value: CURRICULUM } })
    fireEvent.change(screen.getByLabelText('Level'), { target: { value: LEVEL } })
    await waitFor(() => expect(screen.getByRole('option', { name: 'G-A1 · Group A1' })).toBeTruthy())
    const filtered = calls.filter((c) => c.url.startsWith('/groups?') && c.url.includes(`subject_id=${SUBJECT}`))
    expect(filtered.length).toBeGreaterThan(0)
    const last = filtered[filtered.length - 1].url
    expect(last).toContain(`program_id=${PROGRAM}`)
    expect(last).toContain(`level_id=${LEVEL}`)

    fireEvent.change(screen.getByLabelText('Group (optional)'), { target: { value: GROUP } })
    // Declared capacity, said as declared — not as free seats, which nothing here
    // can know (G-7) — and the status in words.
    expect(screen.getByText(/declared capacity 6–12/)).toBeTruthy()
    expect(screen.getByText('Open')).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Open the group' }).getAttribute('href')).toBe(`/groups/${GROUP}`)
    // No uuid anywhere on the card.
    expect(screen.queryByText(GROUP)).toBeNull()
  })

  // ADR-037 §18 — guardian context is read, not re-typed, and carries nothing
  // financial. §16.2 blockers 2-4 are undecided, so no payer wording may appear.
  it('shows the guardian as context, with the relationship in words and nothing financial', async () => {
    renderAt(`/students/${STUDENT}/enroll`, [...REF_PERMS, 'students.view'])
    await waitFor(() => expect(screen.getByRole('link', { name: 'Mary Lovelace' })).toBeTruthy())
    expect(screen.getByText('Mother')).toBeTruthy()
    expect(screen.queryByText('MOTHER')).toBeNull()
    expect(screen.getByRole('link', { name: 'Mary Lovelace' }).getAttribute('href')).toBe('/guardians/gua-1')
    expect(screen.getByText(/creates no billing arrangement of any kind/)).toBeTruthy()
    // The denial is stated; the invented rules are absent. §16.2 blockers 2-4
    // (payer model, family billing, sibling discount) are undecided, so the screen
    // says what it does NOT do rather than modelling any of them.
    expect(screen.getByText(/none of them is a payer/i)).toBeTruthy()
    for (const forbidden of [/sibling/i, /family billing/i, /discount/i]) {
      expect(screen.queryByText(forbidden)).toBeNull()
    }
    // The guardian is context: this form still enrols the student, not the family.
    expect(screen.getByLabelText('Subject')).toBeTruthy()
  })

  // ACT-29 — the better path, named. Reading it needs `admission.view`, so a
  // principal without it sees no pointer rather than a broken one.
  it('points at the confirmed admission instead of asking for the same data again', async () => {
    renderAt(`/students/${STUDENT}/enroll`, [...REF_PERMS, 'admission.view', 'admission.enroll'])
    const link = await waitFor(() => screen.getByRole('link', { name: 'Enroll from the confirmed admission' }))
    expect(link.getAttribute('href')).toBe('/admissions/adm-9/enroll')
    expect(screen.getByText(/carries the academic path and the placement decision across/)).toBeTruthy()
  })

  it('shows no admission pointer without admission.view', async () => {
    const calls = renderAt(`/students/${STUDENT}/enroll`, REF_PERMS)
    await waitFor(() => expect(screen.getByRole('option', { name: 'MATH · Math' })).toBeTruthy())
    expect(screen.queryByRole('link', { name: 'Enroll from the confirmed admission' })).toBeNull()
    expect(calls.some((c) => c.url.startsWith('/admission-requests'))).toBe(false)
  })

  // Reading the admission and enrolling from it are two permissions. With only
  // the first, the pointer degrades to the admission itself.
  it('degrades the admission pointer to a read link without admission.enroll', async () => {
    renderAt(`/students/${STUDENT}/enroll`, [...REF_PERMS, 'admission.view'])
    const link = await waitFor(() => screen.getByRole('link', { name: 'Open the admission' }))
    expect(link.getAttribute('href')).toBe('/admissions/adm-9')
    expect(screen.queryByRole('link', { name: 'Enroll from the confirmed admission' })).toBeNull()
  })
})

describe('StudentDetail enrollment affordances', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows the Enroll button only with enrollments.create', async () => {
    seedBackend(['students.view', 'enrollments.view', 'enrollments.create'])
    render(
      <MemoryRouter initialEntries={[`/students/${STUDENT}`]}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/students/:studentId" element={<StudentDetail />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByRole('link', { name: '+ Enroll' })).toBeTruthy())
  })

  it('hides the Enroll button without enrollments.create', async () => {
    seedBackend(['students.view', 'enrollments.view'])
    render(
      <MemoryRouter initialEntries={[`/students/${STUDENT}`]}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/students/:studentId" element={<StudentDetail />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Ada Lovelace')).toBeTruthy())
    expect(screen.queryByRole('link', { name: '+ Enroll' })).toBeNull()
  })
})
