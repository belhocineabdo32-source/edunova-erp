import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import StudentForm from '../screens/StudentForm'
import StudentsList from '../screens/StudentsList'

interface FetchCall {
  url: string
  init?: RequestInit
}

function seedBackend(permissions: string[], overrides?: { emptyList?: boolean }) {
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

// Accessor so tests can inspect the stubbed fetch calls after re-renders.
function fetchMockCalls(): FetchCall[] {
  // The stubbed fetch mock instance is the last stub — expose via global.
  const m = globalThis.fetch as unknown as { mock?: { calls: Array<[unknown, unknown]> } }
  if (!m.mock) return []
  return m.mock.calls.map(([url, init]) => ({ url: String(url), init: init as RequestInit | undefined }))
}
