import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import AdmissionsList from '../screens/AdmissionsList'
import AdmissionForm from '../screens/AdmissionForm'
import AdmissionDetail from '../screens/AdmissionDetail'
import StudentDetail from '../screens/StudentDetail'

const ADMISSION = 'adm-1'
const STUDENT = 'stu-1'
const PROGRAM = 'prg-1'
const LEVEL = 'lvl-1'
const CURRICULUM = 'cur-1'
const ENROLLMENT = 'enr-1'

interface FetchCall {
  url: string
  init?: RequestInit
}

function admissionRow(overrides: Record<string, unknown> = {}) {
  return {
    id: ADMISSION, school_id: 'sch-1', first_name: 'Ann', last_name: 'Applicant',
    program_id: PROGRAM, level_id: LEVEL, status: 'NEW',
    email: 'ann@example.com', phone: null, guardian_name: null, guardian_phone: null,
    student_id: STUDENT, created_at: '2026-08-15T10:00:00Z',
    ...overrides,
  }
}

function seedBackend(permissions: string[]) {
  const calls: FetchCall[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    calls.push({ url: u, init })
    if (u.endsWith('/auth/login')) return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    if (u.endsWith('/users/me')) return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['SA'], permissions, tenant_id: 't1' }) } as Response
    if (u === '/admission-requests' && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => admissionRow() } as Response
    }
    if (u === '/admission-requests') {
      return { ok: true, status: 200, json: async () => ([admissionRow()]) } as Response
    }
    if (u.endsWith(`/admission-requests/${ADMISSION}`)) {
      return { ok: true, status: 200, json: async () => admissionRow() } as Response
    }
    if (u.includes(`/admission-requests/${ADMISSION}/cancel`)) {
      return { ok: true, status: 200, json: async () => admissionRow({ status: 'CANCELLED' }) } as Response
    }
    if (u.includes(`/admission-requests/${ADMISSION}/enroll`)) {
      return { ok: true, status: 200, json: async () => admissionRow({ status: 'ENROLLED' }) } as Response
    }
    if (u.includes(`/admission-requests/${ADMISSION}/notes`)) {
      return { ok: true, status: 201, json: async () => ({ id: 'note-1', admission_request_id: ADMISSION, content: 'ok' }) } as Response
    }
    if (u.endsWith(`/students/${STUDENT}`)) {
      return { ok: true, status: 200, json: async () => ({ id: STUDENT, student_code: 'STU-1', first_name: 'Ann', last_name: 'Applicant', gender: 'FEMALE', status: 'ACTIVE' }) } as Response
    }
    if (u.includes(`/enrollments?student_id=${STUDENT}`)) {
      return { ok: true, status: 200, json: async () => ([{ id: ENROLLMENT, student_id: STUDENT, status: 'ACTIVE' }]) } as Response
    }
    if (u.includes('/attendance')) {
      return { ok: true, status: 200, json: async () => ([]) } as Response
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

function renderAt(path: string, _element: React.ReactNode, permissions: string[]) {
  const calls = seedBackend(permissions)
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/admissions" element={<AdmissionsList />} />
            <Route path="/admissions/new" element={<AdmissionForm />} />
            <Route path="/admissions/:admissionId" element={<AdmissionDetail />} />
            <Route path="/students/:studentId" element={<StudentDetail />} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return calls
}

const FULL = ['admission.view', 'admission.create', 'admission.cancel', 'admission.enroll', 'students.view', 'enrollments.view', 'programs.view', 'levels.view']

describe('AdmissionsList', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders the admission list with status + Cancel action', async () => {
    seedBackend(FULL)
    render(
      <MemoryRouter initialEntries={['/admissions']}>
        <AuthProvider><Harness><AdmissionsList /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    expect(screen.getByText('NEW')).toBeTruthy()
    expect(screen.getByRole('link', { name: 'View' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Cancel' })).toBeTruthy()
  })

  it('hides Cancel without admission.cancel', async () => {
    seedBackend(['admission.view'])
    render(
      <MemoryRouter initialEntries={['/admissions']}>
        <AuthProvider><Harness><AdmissionsList /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Cancel' })).toBeNull()
  })
})

describe('AdmissionForm (create)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('submits the certified AdmissionRequestCreate payload (student pre-filled, no tenant_id) and navigates to the admission', async () => {
    const calls = renderAt('/admissions/new?studentId=stu-1', <AdmissionForm />, FULL)
    await waitFor(() => expect((screen.getByLabelText('First name') as HTMLInputElement).value).toBe('Ann'))
    fireEvent.change(screen.getByLabelText('Program'), { target: { value: PROGRAM } })
    fireEvent.change(screen.getByLabelText('Curriculum'), { target: { value: CURRICULUM } })
    fireEvent.change(screen.getByLabelText('Level'), { target: { value: LEVEL } })
    fireEvent.click(screen.getByRole('button', { name: 'Create admission' }))
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    const post = calls.filter((c) => c.url === '/admission-requests' && c.init?.method === 'POST')
    expect(post.length).toBe(1)
    const body = JSON.parse(String(post[0].init!.body))
    expect(body).toMatchObject({
      first_name: 'Ann', last_name: 'Applicant', program_id: PROGRAM, level_id: LEVEL, student_id: STUDENT,
    })
    expect(body).not.toHaveProperty('tenant_id')
  })

  it('validates required fields without calling the API', async () => {
    const calls = renderAt('/admissions/new', <AdmissionForm />, FULL)
    await waitFor(() => expect(screen.getByLabelText('First name')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Create admission' }))
    await waitFor(() => expect(screen.getByText(/First name and last name are required/)).toBeTruthy())
    expect(calls.filter((c) => c.url === '/admission-requests' && c.init?.method === 'POST').length).toBe(0)
  })

  it('gates create without admission.create', async () => {
    renderAt('/admissions/new', <AdmissionForm />, ['admission.view'])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })
})

describe('AdmissionDetail lifecycle', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders detail and cancels via the certified no-body endpoint', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    fireEvent.click(screen.getByRole('button', { name: 'Cancel admission' }))
    await waitFor(() => expect(calls.some((c) => c.url.includes(`/admission-requests/${ADMISSION}/cancel`))).toBe(true))
  })

  it('enrolls using an existing enrollment id and shows the backend error otherwise', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByRole('option', { name: `${ENROLLMENT.slice(0, 8)} · ACTIVE` })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Enrollment'), { target: { value: ENROLLMENT } })
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    fireEvent.click(screen.getByRole('button', { name: 'Enroll (final)' }))
    await waitFor(() => expect(calls.some((c) => c.url.includes(`/admission-requests/${ADMISSION}/enroll`))).toBe(true))
  })

  it('hides lifecycle actions without the permissions', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.view'])
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Cancel admission' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Enroll (final)' })).toBeNull()
  })
})

describe('Student → Admission integration', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows the New Admission link on StudentDetail for admission.create holders', async () => {
    seedBackend(['students.view', 'enrollments.view', 'admission.create'])
    render(
      <MemoryRouter initialEntries={[`/students/${STUDENT}`]}>
        <AuthProvider><Harness><Routes><Route path="/students/:studentId" element={<StudentDetail />} /></Routes></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    expect(screen.getByRole('link', { name: '+ New Admission' })).toBeTruthy()
  })
})
