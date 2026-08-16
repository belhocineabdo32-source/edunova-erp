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

function seedBackend(permissions: string[]) {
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
    if (u.endsWith('/groups')) {
      return { ok: true, status: 200, json: async () => ([{ id: GROUP, code: 'G-A1', name: 'Group A1' }]) } as Response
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
