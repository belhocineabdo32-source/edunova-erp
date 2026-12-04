import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import StudentForm from '../screens/StudentForm'
import StudentsList from '../screens/StudentsList'

interface FetchCall {
  url: string
  init?: RequestInit
}

// ACT-26 (ADR-037 §18, Amendment A1) — the first-class guardian the picker
// returns. It is a separate record from the free-text guardian_name/
// guardian_phone columns on students, and neither side derives the other.
const GUARDIAN = {
  id: 'grd-1', school_id: 't1', full_name: 'Karim Benali',
  full_name_ar: 'كريم بن علي', phone: '0661111111',
}

function seedBackend(permissions: string[], overrides?: { emptyList?: boolean; failLink?: boolean }) {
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
    // ACT-26 (ADR-037 §18) — the guardian search the picker performs and the
    // link write that follows a successful create. The link is a second,
    // separate write against the new student; the student POST never carries it.
    if (u.includes('/guardians')) {
      if (u.startsWith('/students/')) {
        if (overrides?.failLink) {
          return { ok: false, status: 409, json: async () => ({ detail: { code: 'CONFLICT', message: 'Guardian already linked to this student' } }) } as Response
        }
        return { ok: true, status: 201, json: async () => ({ id: 'sg-1', school_id: 't1', student_id: 'new-1', guardian_id: 'grd-1', relationship: 'FATHER' }) } as Response
      }
      if ((init?.method ?? 'GET').toUpperCase() === 'POST') {
        return { ok: true, status: 201, json: async () => GUARDIAN } as Response
      }
      return { ok: true, status: 200, json: async () => [GUARDIAN] } as Response
    }
    if (u.endsWith('/students/STU-1')) {
      return {
        ok: true, status: 200,
        json: async () => ({ id: 'STU-1', student_code: 'STU-1', first_name: 'Ada', last_name: 'Lovelace', gender: 'FEMALE', status: 'ACTIVE', email: null }),
      } as Response
    }
    if (u.endsWith('/students')) {
      // POST create
      return {
        ok: true, status: 201,
        json: async () => ({ id: 'new-1', student_code: 'STU-9', first_name: 'New', last_name: 'Student', gender: 'MALE', status: 'ACTIVE' }),
      } as Response
    }
    if (u.includes('/students/STU-1')) {
      // PUT edit
      return {
        ok: true, status: 200,
        json: async () => ({ id: 'STU-1', student_code: 'STU-1', first_name: 'Grace', last_name: 'Hopper', gender: 'FEMALE', status: 'ACTIVE' }),
      } as Response
    }
    if (u.startsWith('/students?')) {
      return {
        ok: true, status: 200,
        json: async () => (overrides?.emptyList ? [] : [{ id: 'STU-1', student_code: 'STU-1', first_name: 'Ada', last_name: 'Lovelace', gender: 'FEMALE', status: 'ACTIVE' }]),
      } as Response
    }
    if (u.startsWith('/students')) {
      return { ok: true, status: 200, json: async () => ([]) } as Response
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
      <button data-testid="do-login" onClick={() => void login('admin@edunova.com', 'pw')}>login</button>
      {children}
    </div>
  )
}

/** Where the form navigated, including the ``?tab=`` it may hand off to. */
function LocationProbe() {
  const loc = useLocation()
  return <span data-testid="location">{`${loc.pathname}${loc.search}`}</span>
}

function currentUrl(): string {
  return screen.getByTestId('location').textContent ?? ''
}

function renderAt(path: string, _element: React.ReactNode, permissions: string[]) {
  seedBackend(permissions)
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/students/new" element={<StudentForm />} />
            <Route path="/students/:studentId/edit" element={<StudentForm />} />
            <Route path="/students/:studentId" element={<div data-testid="detail-route">detail</div>} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
}

describe('StudentForm (create mode)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('submits the certified StudentCreate payload and navigates to the new student', async () => {
    renderAt('/students/new', <StudentForm />, ['students.create', 'students.view'])
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Code'), { target: { value: 'STU-9' } })
    fireEvent.change(screen.getByLabelText('First name'), { target: { value: 'New' } })
    fireEvent.change(screen.getByLabelText('Last name'), { target: { value: 'Student' } })
    fireEvent.change(screen.getByLabelText('Gender'), { target: { value: 'MALE' } })
    fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'new@example.com' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create student' }))
    await waitFor(() => expect(screen.getByTestId('detail-route')).toBeTruthy())
    const post = fetchMockCalls()
    const create = post.find((c) => c.url === '/students' && c.init?.method === 'POST')
    expect(create).toBeTruthy()
    const body = JSON.parse(String(create!.init!.body))
    expect(body).toMatchObject({
      student_code: 'STU-9', first_name: 'New', last_name: 'Student', gender: 'MALE', email: 'new@example.com',
    })
    expect(body).not.toHaveProperty('status')
    expect(body).not.toHaveProperty('tenant_id')
  })

  it('shows client-side required validation without calling the API', async () => {
    const calls = seedBackend(['students.create', 'students.view'])
    render(
      <MemoryRouter initialEntries={['/students/new']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/students/new" element={<StudentForm />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Create student' }))
    await waitFor(() => expect(screen.getByText(/Code, first name and last name are required/)).toBeTruthy())
    expect(calls.filter((c) => c.url === '/students').length).toBe(0)
  })

  it('gates the form for roles without students.create', async () => {
    renderAt('/students/new', <StudentForm />, ['students.view'])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
    expect(screen.queryByLabelText('Code')).toBeNull()
  })
})

describe('StudentForm (edit mode)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('prefills from GET and submits the StudentUpdate payload', async () => {
    renderAt('/students/STU-1/edit', <StudentForm />, ['students.update', 'students.view'])
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
    await waitFor(() => expect((screen.getByLabelText('First name') as HTMLInputElement).value).toBe('Ada'))
    fireEvent.change(screen.getByLabelText('First name'), { target: { value: 'Grace' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save student' }))
    await waitFor(() => expect(screen.getByTestId('detail-route')).toBeTruthy())
    const put = fetchMockCalls().find((c) => c.url === '/students/STU-1' && c.init?.method === 'PUT')
    expect(put).toBeTruthy()
    const body = JSON.parse(String(put!.init!.body))
    expect(body.first_name).toBe('Grace')
    expect(body.student_code).toBe('STU-1')
    expect(body).not.toHaveProperty('status')
    expect(body).not.toHaveProperty('tenant_id')
    expect(body).not.toHaveProperty('enrollment_date')
  })

  it('gates the form for roles without students.update', async () => {
    renderAt('/students/STU-1/edit', <StudentForm />, ['students.view'])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })
})

describe('StudentsList CRUD affordances', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows the Add button and Edit links only for granted permissions', async () => {
    const calls = seedBackend(['students.view', 'students.create', 'students.update'])
    render(
      <MemoryRouter initialEntries={['/students']}>
        <AuthProvider>
          <Harness>
            <StudentsList />
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByRole('link', { name: '+ Add Student' })).toBeTruthy())
    expect(screen.getAllByRole('link', { name: 'Edit' }).length).toBeGreaterThan(0)
    expect(calls.some((c) => c.url.startsWith('/students'))).toBe(true)
  })

  it('hides the Add button and Edit links without the permissions', async () => {
    seedBackend(['students.view'], { emptyList: true })
    render(
      <MemoryRouter initialEntries={['/students']}>
        <AuthProvider>
          <Harness>
            <StudentsList />
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText(/No students found/)).toBeTruthy())
    expect(screen.queryByRole('link', { name: '+ Add Student' })).toBeNull()
    expect(screen.queryAllByRole('link', { name: 'Edit' }).length).toBe(0)
  })
})

// ---------------------------------------------------------------------------
// ACT-26 — capturing a guardian at registration (ADR-037 §18, Amendment A1)
// ---------------------------------------------------------------------------
function renderCreate(permissions: string[], overrides?: { failLink?: boolean }) {
  const calls = seedBackend(permissions, overrides)
  render(
    <MemoryRouter initialEntries={['/students/new']}>
      <AuthProvider>
        <Harness>
          <LocationProbe />
          <Routes>
            <Route path="/students/new" element={<StudentForm />} />
            <Route path="/students/:studentId/edit" element={<StudentForm />} />
            <Route path="/students/:studentId" element={<div data-testid="detail-route">detail</div>} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return calls
}

async function fillRequired() {
  await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
  fireEvent.change(screen.getByLabelText('Code'), { target: { value: 'STU-9' } })
  fireEvent.change(screen.getByLabelText('First name'), { target: { value: 'New' } })
  fireEvent.change(screen.getByLabelText('Last name'), { target: { value: 'Student' } })
}

async function pickGuardian() {
  fireEvent.change(screen.getByLabelText('Guardian search'), { target: { value: 'Benali' } })
  fireEvent.click(screen.getByRole('button', { name: 'Search guardians' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Use this guardian' }))
}

function linkCalls(calls: FetchCall[]) {
  return calls.filter((c) => /^\/students\/[^/]+\/guardians$/.test(c.url) && (c.init?.method ?? 'GET') === 'POST')
}

const CREATE_PERMS = ['students.create', 'students.view']

describe('StudentForm — the guardian captured at registration (ACT-26)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('links the selected guardian as a second write after the student exists', async () => {
    const calls = renderCreate(CREATE_PERMS)
    await fillRequired()
    await pickGuardian()
    fireEvent.change(screen.getByLabelText('Relationship to the student'), { target: { value: 'MOTHER' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create student' }))
    await waitFor(() => expect(screen.getByTestId('detail-route')).toBeTruthy())

    const all = fetchMockCalls()
    const create = all.find((c) => c.url === '/students' && c.init?.method === 'POST')
    const link = linkCalls(all)[0]
    expect(create).toBeTruthy()
    expect(link.url).toBe('/students/new-1/guardians')
    expect(JSON.parse(String(link.init!.body))).toEqual({ guardian_id: 'grd-1', relationship: 'MOTHER' })
    // The student create carries no guardian id: §18.5 puts the association in
    // its own table, so it cannot ride along on the student row.
    const createBody = JSON.parse(String(create!.init!.body))
    expect(createBody).not.toHaveProperty('guardian_id')
    expect(createBody).not.toHaveProperty('guardians')
    expect(createBody).not.toHaveProperty('relationship')
    // Order matters: the link addresses a student that already exists.
    expect(all.indexOf(create!)).toBeLessThan(all.indexOf(link))
    expect(calls.length).toBeGreaterThan(0)
  })

  it('creates the student with no guardian at all when none was picked', async () => {
    // A guardian link is optional (§18.5 sets no minimum), so skipping the
    // picker must not block registration or invent an empty link.
    renderCreate(CREATE_PERMS)
    await fillRequired()
    fireEvent.click(screen.getByRole('button', { name: 'Create student' }))
    await waitFor(() => expect(screen.getByTestId('detail-route')).toBeTruthy())
    expect(linkCalls(fetchMockCalls())).toHaveLength(0)
    expect(currentUrl()).toBe('/students/new-1')
  })

  it('keeps the student and sends the operator to the Guardians tab when the link fails', async () => {
    renderCreate(CREATE_PERMS, { failLink: true })
    await fillRequired()
    await pickGuardian()
    fireEvent.click(screen.getByRole('button', { name: 'Create student' }))
    // The two writes are independent: a failed link does not roll back or
    // re-attempt the student, and the message says what to do next.
    await waitFor(() => expect(screen.getByTestId('detail-route')).toBeTruthy())
    expect(currentUrl()).toBe('/students/new-1?tab=guardians')
    expect(fetchMockCalls().filter((c) => c.url === '/students' && c.init?.method === 'POST')).toHaveLength(1)
    expect(linkCalls(fetchMockCalls())).toHaveLength(1)
  })

  it('never derives the guardian record from the free-text columns, or the reverse', async () => {
    // §18.2 keeps students.guardian_name/guardian_phone as the legacy free-text
    // pair. Two representations coexist and neither is copied into the other.
    renderCreate(CREATE_PERMS)
    await fillRequired()
    fireEvent.change(screen.getByLabelText('Guardian name (free text)'), { target: { value: 'Mary Typed' } })
    fireEvent.change(screen.getByLabelText('Guardian phone (free text)'), { target: { value: '0555000000' } })
    await pickGuardian()
    fireEvent.click(screen.getByRole('button', { name: 'Create student' }))
    await waitFor(() => expect(screen.getByTestId('detail-route')).toBeTruthy())

    const all = fetchMockCalls()
    const createBody = JSON.parse(String(all.find((c) => c.url === '/students' && c.init?.method === 'POST')!.init!.body))
    // The typed pair goes to the student columns untouched by the picker.
    expect(createBody.guardian_name).toBe('Mary Typed')
    expect(createBody.guardian_phone).toBe('0555000000')
    // Selecting a guardian registered nothing and renamed nothing.
    expect(all.some((c) => c.url === '/guardians' && c.init?.method === 'POST')).toBe(false)
    const linkBody = JSON.parse(String(linkCalls(all)[0].init!.body))
    expect(linkBody).toEqual({ guardian_id: 'grd-1', relationship: 'FATHER' })
  })

  it('offers the three ratified relationships and ranks none of them', async () => {
    renderCreate(CREATE_PERMS)
    await fillRequired()
    await pickGuardian()
    const select = screen.getByLabelText('Relationship to the student') as HTMLSelectElement
    expect(Array.from(select.options).map((o) => o.value)).toEqual(['FATHER', 'MOTHER', 'OTHER'])
    // §18.10 item 4 leaves a primary guardian NOT_DECIDED, so no option and no
    // adjacent control may present one.
    expect(screen.queryByLabelText(/primary/i)).toBeNull()
    expect(screen.queryByText(/★|main contact|emergency/i)).toBeNull()
  })

  it('keeps guardian linking out of edit mode, where the Guardians tab owns it', async () => {
    // Editing a student edits the student. The association is managed on the
    // Student 360 Guardians panel, which can also unlink — this form cannot.
    renderAt('/students/STU-1/edit', <StudentForm />, ['students.update', 'students.view'])
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
    expect(screen.queryByLabelText('Guardian search')).toBeNull()
    expect(screen.queryByLabelText('Relationship to the student')).toBeNull()
    expect(screen.queryByRole('button', { name: /Unlink|Link guardian/ })).toBeNull()
    // The free-text pair is still editable here, as it always was.
    expect(screen.getByLabelText('Guardian name (free text)')).toBeTruthy()
  })
})

// ---------------------------------------------------------------------------
// ACT-01 — Student management is PRESERVED; only the intake entry moved.
//
// Admission became the single operational way to register a new student, and the
// mandate is explicit that this is not a deletion: *"If /students/new or Add
// Student is required for existing administrative operations, preserve Student
// management."* So the direct form stays where it was, still gated on
// `students.create`, still POSTing to /students — it is simply no longer what
// "New Registration" points at. QuickActions and AppShell route that to
// /admissions/new now, and each says so in its own tests.
//
// What is deliberately NOT asserted here is any change to this form's own gender
// select. ACT-01's no-fabrication rule was scoped to the Admission intake path,
// and widening it into StudentForm would be the unrelated cleanup the mandate
// forbids: its raw `MALE`/`FEMALE` options are pre-existing presentation debt,
// reported rather than silently repaired.
// ---------------------------------------------------------------------------
describe('StudentForm — still the administrative path after ACT-01', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('is reached from the Students list, creates a student, and is not routed through Admission', async () => {
    const calls = seedBackend(['students.view', 'students.create'])
    render(
      <MemoryRouter initialEntries={['/students']}>
        <AuthProvider>
          <Harness>
            <LocationProbe />
            <Routes>
              <Route path="/students" element={<StudentsList />} />
              <Route path="/students/new" element={<StudentForm />} />
              <Route path="/students/:studentId" element={<div data-testid="detail-route">detail</div>} />
              {/* Mounted so a hijack would be visible as an arrival rather than
                  inferred from a form that failed to appear. */}
              <Route path="/admissions/new" element={<div data-testid="admission-route">admission</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))

    const add = await waitFor(() => screen.getByRole('link', { name: '+ Add Student' }))
    expect(add.getAttribute('href')).toBe('/students/new')
    fireEvent.click(add)
    await waitFor(() => expect(currentUrl()).toBe('/students/new'))
    expect(screen.queryByTestId('admission-route')).toBeNull()

    await fillRequired()
    fireEvent.click(screen.getByRole('button', { name: 'Create student' }))
    await waitFor(() => expect(screen.getByTestId('detail-route')).toBeTruthy())

    // The write is still this form's own POST /students: ACT-01 added no second
    // registration implementation and removed none.
    const posts = calls.filter((c) => c.url === '/students' && (c.init?.method ?? 'GET') === 'POST')
    expect(posts.length).toBe(1)
    expect(calls.filter((c) => c.url.startsWith('/admission-requests'))).toEqual([])
  })
})

// Accessor so tests can inspect the stubbed fetch calls after re-renders.
function fetchMockCalls(): FetchCall[] {  // The stubbed fetch mock instance is the last stub — expose via global.
  const m = globalThis.fetch as unknown as { mock?: { calls: Array<[unknown, unknown]> } }
  if (!m.mock) return []
  return m.mock.calls.map(([url, init]) => ({ url: String(url), init: init as RequestInit | undefined }))
}
