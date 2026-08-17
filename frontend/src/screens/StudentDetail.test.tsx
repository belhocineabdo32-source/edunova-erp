import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import StudentDetail from './StudentDetail'
import type {
  Assessment,
  AttendanceRecord,
  CertificateItem,
  Enrollment,
  FinanceContract,
  Group,
  LearningSession,
  Program,
  Student,
  Subject,
} from '../api/client'

// ---------------------------------------------------------------------------
// Fixtures (shapes mirror the certified API DTOs)
// ---------------------------------------------------------------------------

const STUDENT: Student = {
  id: 'stu-1', student_code: 'STU-001', first_name: 'Ali', last_name: 'Benali',
  email: 'ali@example.com', phone: '0550123456', guardian_name: 'Karim Benali',
  guardian_phone: '0661111111', status: 'ACTIVE',
}

const GROUPS: Group[] = [
  { id: 'g-1', code: 'G-A1', name: 'Beginner A1', status: 'ACTIVE' },
  { id: 'g-2', code: 'G-B1', name: 'Pre-Intermediate B1', status: 'OPEN' },
]
const SUBJECTS: Subject[] = [{ id: 'sub-1', school_id: 't1', code: 'ENG', name: 'English', description: null, display_order: 1, color: null, icon: null, is_active: true, created_at: null, updated_at: null }]
const PROGRAMS: Program[] = [{ id: 'prg-1', school_id: 't1', code: 'PRG-B1', name: 'English Program', description: null, display_order: 1, is_active: true, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z' }]

const ENROLLMENT_ACTIVE: Enrollment = {
  id: 'enr-1', student_id: 'stu-1', subject_id: 'sub-1', program_id: 'prg-1', level_id: 'lv-1',
  group_id: 'g-1', current_group_id: 'g-1', level_code: 'L1', level_name: 'Beginner 1', status: 'ACTIVE',
}
const ENROLLMENT_UNGROUPED: Enrollment = {
  id: 'enr-2', student_id: 'stu-1', subject_id: 'sub-1', program_id: 'prg-1', level_id: 'lv-1',
  group_id: null, current_group_id: null, level_code: 'L2', level_name: 'Elementary 2', status: 'PENDING',
}

const SESSIONS: LearningSession[] = [{ id: 'ses-1', group_id: 'g-1', starts_at: '2026-09-01T09:00:00Z', duration_minutes: 90 }]

const ATTENDANCE: Record<string, AttendanceRecord[]> = {
  'enr-1': [
    { id: 'att-1', enrollment_id: 'enr-1', session_id: 'ses-1', status: 'present' },
    { id: 'att-2', enrollment_id: 'enr-1', session_id: 'ses-1', status: 'late' },
  ],
}

const CONTRACT: FinanceContract = {
  id: 'ct-1', enrollment_id: 'enr-1', currency: 'DZD', base_amount: 10000, discount_amount: 0,
  registration_fee: 500, status: 'ACTIVE',
  invoices: [
    { id: 'inv-1', contract_id: 'ct-1', number: 'INV-1', due_date: '2026-09-01', amount: 10500, balance: 5000, status: 'PARTIALLY_PAID', payments: [] },
  ],
}

const ASSESSMENTS: Assessment[] = [{
  id: 'as-1', program_id: 'prg-1', level_id: 'lv-1', status: 'COMPLETED', scheduled_date: '2026-09-10',
  results: [{ id: 'res-1', assessment_id: 'as-1', student_id: 'stu-1', pass_fail: 'PASS', overall_score: '85.00', overall_grade: 'B' }],
  notes: [],
}]

const CERTIFICATES: CertificateItem[] = [
  { id: 'cert-1', school_id: 't1', achievement_context_type: 'LEVEL', context_ref: 'lv-1', student_id: 'stu-1', policy_id: null, certificate_number: 'CERT-0001', lifecycle: 'ISSUED', official_document_id: null, snapshot_id: null, reissued_from_id: null, reissued_to_id: null, issued_at: null, issued_by: null, revoked_at: null, revoked_by: null, created_at: null, updated_at: null },
  { id: 'cert-2', school_id: 't1', achievement_context_type: 'LEVEL', context_ref: 'lv-9', student_id: 'stu-9', policy_id: null, certificate_number: null, lifecycle: 'DRAFT', official_document_id: null, snapshot_id: null, reissued_from_id: null, reissued_to_id: null, issued_at: null, issued_by: null, revoked_at: null, revoked_by: null, created_at: null, updated_at: null },
]

const FULL_PERMISSIONS = [
  'students.view', 'students.update',
  'enrollments.view', 'enrollments.update', 'enrollments.create',
  'groups.view', 'subjects.view', 'programs.view',
  'attendance.view', 'finance.contract_view',
  'assessment.view', 'assessment.create', 'certificate.view', 'admission.create',
]

interface SeedOptions {
  permissions: string[]
  enrollments?: Enrollment[]
  attendance?: Record<string, AttendanceRecord[]>
  contracts?: Record<string, FinanceContract>
  assessments?: Assessment[]
  certificates?: CertificateItem[]
  failStudent?: boolean
  failAssign?: boolean
  deferredStudent?: boolean
}

interface SeedResult {
  calls: Array<{ url: string; method: string; body?: unknown }>
  resolveStudent?: (value: unknown) => void
}

// ---------------------------------------------------------------------------
// Route-based fetch mock (business routers are root-mounted; /api/v1 is the
// identity prefix only — mirrored from the app's resolvePath behaviour)
// ---------------------------------------------------------------------------
function seedBackend(opts: SeedOptions): SeedResult {
  const calls: SeedResult['calls'] = []
  const enrollments = opts.enrollments ?? [ENROLLMENT_ACTIVE, ENROLLMENT_UNGROUPED]
  const attendance = opts.attendance ?? ATTENDANCE
  const contracts = opts.contracts ?? { 'enr-1': CONTRACT }
  const assessments = opts.assessments ?? ASSESSMENTS
  const certificates = opts.certificates ?? CERTIFICATES
  let studentResponder!: (v: unknown) => void
  const studentPromise = new Promise((res) => { studentResponder = res })

  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    const method = (init?.method ?? 'GET').toUpperCase()
    calls.push({ url: u, method, body: init?.body ? JSON.parse(String(init.body)) : undefined })

    const ok = (status: number, data: unknown) => ({ ok: status < 400, status, json: async () => data }) as Response
    const fail = (status: number, message: string) => ({
      ok: false, status,
      json: async () => ({ detail: { code: 'ERROR', message } }),
    }) as Response

    if (u.endsWith('/auth/login')) {
      return ok(200, { access_token: 'tok', refresh_token: 'rt' })
    }
    if (u.endsWith('/users/me')) {
      return ok(200, { user_id: 'u1', username: 'admin', roles: ['School Admin'], permissions: opts.permissions, tenant_id: 't1' })
    }
    if (u.startsWith('/students/')) {
      if (opts.failStudent) return fail(404, 'Student not found')
      if (opts.deferredStudent) return studentPromise
      return ok(200, STUDENT)
    }
    if (u.startsWith('/enrollments?student_id=') && method === 'GET') {
      return ok(200, enrollments)
    }
    if (u.endsWith('/assign-group') && method === 'POST') {
      if (opts.failAssign) return fail(409, 'Group assignment conflict')
      return ok(200, { ...ENROLLMENT_UNGROUPED, group_id: 'g-1', current_group_id: 'g-1', status: 'PENDING' })
    }
    if (u.endsWith('/transfer-group') && method === 'POST') {
      if (opts.failAssign) return fail(409, 'Group transfer conflict')
      return ok(200, { ...ENROLLMENT_ACTIVE, group_id: 'g-2', current_group_id: 'g-2' })
    }
    if (u.startsWith('/enrollments/') && u.endsWith('/attendance') && method === 'GET') {
      const id = u.split('/')[2]
      return ok(200, attendance[id] ?? [])
    }
    if (u.startsWith('/groups')) return ok(200, GROUPS)
    if (u.startsWith('/subjects')) return ok(200, SUBJECTS)
    if (u.startsWith('/programs')) return ok(200, PROGRAMS)
    if (u.startsWith('/sessions')) return ok(200, SESSIONS)
    if (u.startsWith('/assessments')) return ok(200, assessments)
    if (u.startsWith('/certificates')) return ok(200, certificates)
    if (u.startsWith('/finance/enrollments/') && u.endsWith('/contract')) {
      const id = u.split('/')[3]
      const contract = contracts[id]
      if (contract) return ok(200, contract)
      return fail(404, 'Contract not found')
    }
    return ok(200, {})
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return { calls, resolveStudent: opts.deferredStudent ? studentResponder : undefined }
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

async function render360(opts: SeedOptions) {
  const result = seedBackend(opts)
  render(
    <MemoryRouter initialEntries={['/students/stu-1']}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/students/:studentId" element={<StudentDetail />} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
  await waitFor(() => expect(screen.getByTestId('authed')).toBeTruthy())
  return result
}

async function selectOption(label: string, value: string) {
  const el = screen.getByLabelText(label)
  const options = Array.from(el.querySelectorAll('option')).map((o) => (o as HTMLOptionElement).value)
  expect(options).toContain(value)
  fireEvent.change(el, { target: { value } })
}

describe('Student 360 — identity + context rendering', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders identity, enrollments with name resolution, and summary', async () => {
    await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(screen.getByText('STU-001')).toBeTruthy()
    expect(screen.getByText('Karim Benali')).toBeTruthy()
    // Level + subject + program context (names, not raw ids).
    // Both enrollments share subject/program, so the sub-line repeats.
    expect(screen.getByText('L1 · Beginner 1')).toBeTruthy()
    expect(screen.getAllByText('ENG · English · PRG-B1 · English Program').length).toBeGreaterThan(0)
    // Group name resolution
    expect(screen.getByText('G-A1 · Beginner A1')).toBeTruthy()
    // Finance summary with outstanding balance
    expect(screen.getByText(/ACTIVE · 5000 outstanding/)).toBeTruthy()
  })

  it('shows the loading state while the student fetch is pending', async () => {
    const result = seedBackend({ permissions: FULL_PERMISSIONS, deferredStudent: true })
    render(
      <MemoryRouter initialEntries={['/students/stu-1']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/students/:studentId" element={<StudentDetail />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('Loading student…')).toBeTruthy())
    // Resolve with a Response-shaped value (the ApiClient calls .ok/.json()).
    result.resolveStudent!({ ok: true, status: 200, json: async () => STUDENT } as Response)
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
  })

  it('surfaces a student API error as an error state', async () => {
    const res = await render360({ permissions: FULL_PERMISSIONS, failStudent: true })
    void res
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Student not found'))
  })

  it('renders honest empty states for missing enrollments and no contract', async () => {
    await render360({ permissions: FULL_PERMISSIONS, enrollments: [], contracts: {} })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(screen.getByText('No enrollments')).toBeTruthy()
    // Contract area is not rendered because there are no enrollments to tie it to.
    expect(screen.queryByText('No contract')).toBeNull()
  })

  it('shows "No assessments" and "No certificates" when the student has none', async () => {
    await render360({
      permissions: FULL_PERMISSIONS,
      contracts: {},
      assessments: [],
      certificates: [CERTIFICATES[1]], // cert-2 belongs to another student
    })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    await waitFor(() => expect(screen.getByText('No assessments for this student')).toBeTruthy())
    await waitFor(() => expect(screen.getByText('No certificates for this student')).toBeTruthy())
    expect(screen.queryByText('CERT-0001')).toBeNull()
  })

  it('never sends unsupported search parameters', async () => {
    const res = await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    const searchCalls = res.calls.filter((c) => c.url.includes('search='))
    expect(searchCalls).toHaveLength(0)
  })

  it('renders the attendance summary with name-resolved session context', async () => {
    await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    await waitFor(() => expect(screen.getByText(/2 sessions — 1 present · 1 late/)).toBeTruthy())
    expect(screen.getByText('present')).toBeTruthy()
    expect(screen.getByText('late')).toBeTruthy()
  })

  it('renders the assessments section with this student result only', async () => {
    await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    await waitFor(() => expect(screen.getByText('COMPLETED')).toBeTruthy())
    expect(screen.getByText(/PASS · 85/)).toBeTruthy()
  })
})

describe('Student 360 — permission gating', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('hides the whole screen without students.view', async () => {
    await render360({ permissions: ['attendance.view'] })
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })

  it('hides assign/transfer and lifecycle actions without enrollments.update', async () => {
    await render360({ permissions: ['students.view', 'enrollments.view'] })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Transfer group' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Assign group' })).toBeNull()
  })

  it('hides attendance/finance/assessment/certificate sections without their view permissions', async () => {
    await render360({ permissions: ['students.view', 'enrollments.view', 'enrollments.update'] })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(screen.queryByText('Attendance', { selector: 'h2' })).toBeNull()
    expect(screen.queryByText('Assessments', { selector: 'h2' })).toBeNull()
    expect(screen.queryByText('Certificates', { selector: 'h2' })).toBeNull()
    // Finance column exists but must not leak any financial data without the permission.
    expect(screen.queryByText(/outstanding/)).toBeNull()
    expect(screen.queryByText('No contract')).toBeNull()
  })
})

describe('Student 360 — assign group flow', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('assigns an ungrouped enrollment to a group with confirmation', async () => {
    const res = await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    await waitFor(() => expect(screen.getAllByRole('button', { name: 'Assign group' }).length).toBeGreaterThan(0))
    fireEvent.click(screen.getAllByRole('button', { name: 'Assign group' })[0])
    await selectOption('Assign to group', 'g-1')
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true)
    fireEvent.click(screen.getByRole('button', { name: 'Assign' }))
    const assignCall = res.calls.find((c) => c.url.endsWith('/assign-group') && c.method === 'POST')
    expect(assignCall).toBeTruthy()
    expect(assignCall!.body).toEqual({ group_id: 'g-1' })
    expect(confirmSpy).toHaveBeenCalled()
    await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent(/Assigned to/))
  })

  it('shows the picker error when the backend rejects the assignment', async () => {
    const res = await render360({ permissions: FULL_PERMISSIONS, failAssign: true })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    await waitFor(() => expect(screen.getAllByRole('button', { name: 'Assign group' }).length).toBeGreaterThan(0))
    fireEvent.click(screen.getAllByRole('button', { name: 'Assign group' })[0])
    await selectOption('Assign to group', 'g-1')
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    fireEvent.click(screen.getByRole('button', { name: 'Assign' }))
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Group assignment conflict'))
    expect(res.calls.some((c) => c.url.endsWith('/assign-group') && c.method === 'POST')).toBe(true)
  })
})

describe('Student 360 — transfer group flow', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows the current group and transfers with confirmation', async () => {
    const res = await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    const transferButtons = await screen.findAllByRole('button', { name: 'Transfer group' })
    expect(transferButtons.length).toBeGreaterThan(0)
    fireEvent.click(transferButtons[0])
    // Current group must be shown before transfer.
    expect(screen.getByText(/Current group: G-A1 · Beginner A1/)).toBeTruthy()
    await selectOption('Transfer to group', 'g-2')
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true)
    fireEvent.click(screen.getByRole('button', { name: 'Transfer' }))
    const transferCall = res.calls.find((c) => c.url.endsWith('/transfer-group') && c.method === 'POST')
    expect(transferCall).toBeTruthy()
    expect(transferCall!.body).toEqual({ group_id: 'g-2' })
    expect(confirmSpy).toHaveBeenCalled()
    await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent(/Transferred to/))
  })

  it('does not call the API when the confirmation is declined', async () => {
    const res = await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    const buttons = await screen.findAllByRole('button', { name: 'Transfer group' })
    fireEvent.click(buttons[0])
    await selectOption('Transfer to group', 'g-2')
    vi.spyOn(window, 'confirm').mockReturnValue(false)
    fireEvent.click(screen.getByRole('button', { name: 'Transfer' }))
    const transferCall = res.calls.find((c) => c.url.endsWith('/transfer-group') && c.method === 'POST')
    expect(transferCall).toBeUndefined()
  })
})