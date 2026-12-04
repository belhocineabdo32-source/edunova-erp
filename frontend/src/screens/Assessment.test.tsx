import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import AssessmentsList from '../screens/AssessmentsList'
import AssessmentForm from '../screens/AssessmentForm'
import AssessmentDetail from '../screens/AssessmentDetail'

const ASSESSMENT = 'as-1'
const PROGRAM = 'prg-1'
const LEVEL = 'lvl-1'
const CURRICULUM = 'cur-1'
const STUDENT = 'stu-1'

interface FetchCall {
  url: string
  init?: RequestInit
}

function assessmentRow(overrides: Record<string, unknown> = {}) {
  return {
    id: ASSESSMENT, school_id: 'sch-1', program_id: PROGRAM, level_id: LEVEL,
    status: 'SCHEDULED', group_id: null, scheduled_date: '2026-09-10',
    results: [], notes: [],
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
    if (u === '/assessments' && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => assessmentRow() } as Response
    }
    if (u === '/assessments') {
      return { ok: true, status: 200, json: async () => ([assessmentRow()]) } as Response
    }
    if (u.endsWith(`/assessments/${ASSESSMENT}`)) {
      return { ok: true, status: 200, json: async () => assessmentRow() } as Response
    }
    if (u.includes(`/assessments/${ASSESSMENT}/start`)) {
      return { ok: true, status: 200, json: async () => assessmentRow({ status: 'IN_PROGRESS' }) } as Response
    }
    if (u.includes(`/assessments/${ASSESSMENT}/complete`)) {
      return { ok: true, status: 200, json: async () => assessmentRow({ status: 'COMPLETED' }) } as Response
    }
    if (u.includes(`/assessments/${ASSESSMENT}/publish`)) {
      return { ok: true, status: 200, json: async () => assessmentRow({ status: 'PUBLISHED' }) } as Response
    }
    if (u.includes(`/assessments/${ASSESSMENT}/results`)) {
      return { ok: true, status: 200, json: async () => assessmentRow({ results: [{ id: 'res-1', assessment_id: ASSESSMENT, student_id: STUDENT, overall_score: '85.50', pass_fail: 'PASS' }] }) } as Response
    }
    if (u.includes(`/assessments/${ASSESSMENT}/notes`)) {
      return { ok: true, status: 201, json: async () => assessmentRow({ notes: [{ id: 'n-1', assessment_id: ASSESSMENT, content: 'ok' }] }) } as Response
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
    if (u.endsWith('/students')) {
      return { ok: true, status: 200, json: async () => ([{ id: STUDENT, student_code: 'STU-1', first_name: 'Ada', last_name: 'Lovelace', status: 'ACTIVE' }]) } as Response
    }
    if (u.endsWith('/groups')) {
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
            <Route path="/assessments" element={<AssessmentsList />} />
            <Route path="/assessments/new" element={<AssessmentForm />} />
            <Route path="/assessments/:assessmentId" element={<AssessmentDetail />} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return calls
}

const FULL = ['assessment.view', 'assessment.create', 'assessment.update', 'assessment.grade', 'assessment.result', 'programs.view', 'curriculum.view', 'levels.view', 'students.view', 'groups.view']

describe('AssessmentsList', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders the list with status + results count', async () => {
    seedBackend(['assessment.view'])
    render(
      <MemoryRouter initialEntries={['/assessments']}>
        <AuthProvider><Harness><AssessmentsList /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getAllByText('Scheduled').length).toBeGreaterThan(0))
    expect(screen.getByRole('link', { name: 'View' })).toBeTruthy()
  })
})

describe('AssessmentForm (create)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('submits the certified AssessmentCreate payload (roster, no tenant_id) and navigates', async () => {
    const calls = renderAt('/assessments/new', <AssessmentForm />, FULL)
    await waitFor(() => expect(screen.getByText(/Student roster/)).toBeTruthy())
    // D2: wait for program options to load before selecting.
    await waitFor(() => expect(screen.getByRole('option', { name: 'PRG-B1 · B1 (no subject recorded)' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Program'), { target: { value: PROGRAM } })
    fireEvent.change(screen.getByLabelText('Curriculum'), { target: { value: CURRICULUM } })
    fireEvent.change(screen.getByLabelText('Level'), { target: { value: LEVEL } })
    fireEvent.click(screen.getByRole('checkbox'))
    fireEvent.click(screen.getByRole('button', { name: 'Create assessment' }))
    await waitFor(() => expect(screen.getAllByText('Scheduled').length).toBeGreaterThan(0))
    const post = calls.filter((c) => c.url === '/assessments' && c.init?.method === 'POST')
    expect(post.length).toBe(1)
    const body = JSON.parse(String(post[0].init!.body))
    expect(body).toMatchObject({ program_id: PROGRAM, level_id: LEVEL, student_ids: [STUDENT] })
    expect(body).not.toHaveProperty('tenant_id')
  })

  it('validates the roster without calling the API', async () => {
    const calls = renderAt('/assessments/new', <AssessmentForm />, FULL)
    await waitFor(() => expect(screen.getByText(/Student roster/)).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Program'), { target: { value: PROGRAM } })
    fireEvent.change(screen.getByLabelText('Curriculum'), { target: { value: CURRICULUM } })
    fireEvent.change(screen.getByLabelText('Level'), { target: { value: LEVEL } })
    fireEvent.click(screen.getByRole('button', { name: 'Create assessment' }))
    await waitFor(() => expect(screen.getByText(/Select at least one student/)).toBeTruthy())
    expect(calls.filter((c) => c.url === '/assessments' && c.init?.method === 'POST').length).toBe(0)
  })

  it('gates create without assessment.create', async () => {
    renderAt('/assessments/new', <AssessmentForm />, ['assessment.view'])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })
})

describe('AssessmentDetail lifecycle', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows Start for SCHEDULED and executes it', async () => {
    const calls = renderAt(`/assessments/${ASSESSMENT}`, <AssessmentDetail />, FULL)
    await waitFor(() => expect(screen.getByRole('button', { name: 'Start' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Start' }))
    await waitFor(() => expect(calls.some((c) => c.url.includes(`/assessments/${ASSESSMENT}/start`))).toBe(true))
  })

  it('records a result with the certified payload', async () => {
    seedBackend(FULL)
    // make the detail return IN_PROGRESS so the record form is visible
    vi.stubGlobal('fetch', vi.fn(async (url: RequestInfo) => {
      const u = String(url)
      if (u.endsWith('/auth/login')) return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
      if (u.endsWith('/users/me')) return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['SA'], permissions: FULL, tenant_id: 't1' }) } as Response
      if (u.endsWith(`/assessments/${ASSESSMENT}`)) return { ok: true, status: 200, json: async () => assessmentRow({ status: 'IN_PROGRESS' }) } as Response
      if (u.endsWith('/students')) return { ok: true, status: 200, json: async () => ([{ id: STUDENT, student_code: 'STU-1', first_name: 'Ada', last_name: 'Lovelace', status: 'ACTIVE' }]) } as Response
      if (u.includes(`/assessments/${ASSESSMENT}/results`)) return { ok: true, status: 200, json: async () => assessmentRow({ status: 'IN_PROGRESS', results: [{ id: 'res-1', assessment_id: ASSESSMENT, student_id: STUDENT, overall_score: '85.50', pass_fail: 'PASS' }] }) } as Response
      return { ok: true, status: 200, json: async () => ({}) } as Response
    }) as unknown as typeof fetch)
    render(
      <MemoryRouter initialEntries={[`/assessments/${ASSESSMENT}`]}>
        <AuthProvider><Harness><Routes><Route path="/assessments/:assessmentId" element={<AssessmentDetail />} /></Routes></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByRole('option', { name: 'STU-1 · Ada Lovelace' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Student'), { target: { value: STUDENT } })
    fireEvent.change(screen.getByLabelText('Score (0–9999.99)'), { target: { value: '85.5' } })
    fireEvent.change(screen.getByLabelText('Grade (max 2 chars)'), { target: { value: 'B+' } })
    fireEvent.change(screen.getByLabelText('Pass/Fail'), { target: { value: 'PASS' } })
    fireEvent.click(screen.getByRole('button', { name: 'Record result' }))
    await waitFor(() => expect(screen.getByText('Result recorded')).toBeTruthy())
    const m = (globalThis.fetch as unknown as { mock?: { calls: Array<[unknown, unknown]> } })
    const post = m.mock!.calls.map(([u, i]) => ({ url: String(u), init: i as RequestInit | undefined }))
      .find((c) => c.url.includes(`/assessments/${ASSESSMENT}/results`) && c.init?.method === 'POST')
    expect(post).toBeTruthy()
    const body = JSON.parse(String(post!.init!.body))
    expect(body).toMatchObject({ student_id: STUDENT, overall_score: 85.5, overall_grade: 'B+', pass_fail: 'PASS' })
    expect(body).not.toHaveProperty('tenant_id')
  })

  it('hides lifecycle actions without permissions', async () => {
    renderAt(`/assessments/${ASSESSMENT}`, <AssessmentDetail />, ['assessment.view'])
    await waitFor(() => expect(screen.getAllByText('Scheduled').length).toBeGreaterThan(0))
    expect(screen.queryByRole('button', { name: 'Start' })).toBeNull()
  })
})

describe('AssessmentDetail labels (ACT-02 / P-06 — no raw UUID as a primary label)', () => {
  beforeEach(() => { vi.restoreAllMocks() })

  it('grader without students.view sees honest placeholders, never a UUID fragment (AS-6)', async () => {
    const foreignStudent = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
    const withResults = assessmentRow({ results: [{ id: 'res-1', assessment_id: ASSESSMENT, student_id: foreignStudent, overall_score: '85.50', pass_fail: 'PASS' }] })
    vi.stubGlobal('fetch', vi.fn(async (url: RequestInfo) => {
      const u = String(url)
      if (u.endsWith('/auth/login')) return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
      if (u.endsWith('/users/me')) return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['SA'], permissions: ['assessment.view', 'assessment.grade'], tenant_id: 't1' }) } as Response
      if (u.endsWith(`/assessments/${ASSESSMENT}`)) return { ok: true, status: 200, json: async () => withResults } as Response
      // The grader lacks students.view — the roster call is refused.
      if (u.endsWith('/students')) return { ok: false, status: 403, json: async () => ({ detail: 'forbidden' }) } as Response
      return { ok: true, status: 200, json: async () => ([]) } as Response
    }) as unknown as typeof fetch)
    render(
      <MemoryRouter initialEntries={[`/assessments/${ASSESSMENT}`]}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/assessments/:assessmentId" element={<AssessmentDetail />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    // REPAIR-03: every placeholder names what is hidden and why, in words. The
    // UUID is still withheld, and so now is the permission code.
    await waitFor(() => expect(screen.getByText('— name hidden without permission to view students')).toBeTruthy())
    expect(screen.getByText('— name hidden without permission to view programs')).toBeTruthy()
    expect(screen.getByText('— name hidden without permission to view levels')).toBeTruthy()
    expect(document.body.textContent).not.toMatch(/students\.view|programs\.view|levels\.view/)
    expect(screen.queryByText(/aaaaaaaa/)).toBeNull()
  })
})
