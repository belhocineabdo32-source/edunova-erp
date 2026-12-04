import { describe, expect, it, vi, beforeEach } from 'vitest'
import { cleanup, render, screen, waitFor, fireEvent, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import StudentDetail from './StudentDetail'
import type {
  AdmissionRequest,
  Assessment,
  AttendanceRecord,
  CertificateItem,
  Enrollment,
  Group,
  LearningSession,
  Program,
  Student,
  StudentAccount,
  StudentGuardian,
  Subject,
} from '../api/client'

// ACT-14 extended this suite for the tabbed workspace. The screen used to render
// every section at once, so the pre-refactor tests asserted on a flat page. The
// assertions are preserved — they now select or deep-link to the tab that owns
// the content — and the act's own requirements are added on top: a deep-link
// test per tab, a test that only the active tab fetches, permission degradation
// per tab, and the P-06 guarantee that no id is ever shown as a primary label.

// ---------------------------------------------------------------------------
// Fixtures (shapes mirror the certified API DTOs)
// ---------------------------------------------------------------------------

const STUDENT: Student = {
  id: 'stu-1', student_code: 'STU-001', first_name: 'Ali', last_name: 'Benali',
  email: 'ali@example.com', phone: '0550123456', guardian_name: 'Karim Benali',
  guardian_phone: '0661111111', status: 'ACTIVE',
}

// ACT-30 — the groups now carry their academic coordinates, because the assign
// picker narrows on them server-side. `g-9` sits on a DIFFERENT subject,
// program and level: it must never be offered as an assignment for an
// enrollment on sub-1/prg-1/lv-1, and it must still be offered for a transfer
// (ADR-029 §7.2 — moving across the academic chain is what a terminal transfer
// is for).
const GROUPS: Group[] = [
  { id: 'g-1', code: 'G-A1', name: 'Beginner A1', status: 'ACTIVE', subject_id: 'sub-1', program_id: 'prg-1', level_id: 'lv-1' },
  { id: 'g-2', code: 'G-B1', name: 'Pre-Intermediate B1', status: 'OPEN', subject_id: 'sub-1', program_id: 'prg-1', level_id: 'lv-1' },
  { id: 'g-9', code: 'G-Z9', name: 'Another Path Z9', status: 'OPEN', subject_id: 'sub-9', program_id: 'prg-9', level_id: 'lv-9' },
]
const SUBJECTS: Subject[] = [{ id: 'sub-1', school_id: 't1', code: 'ENG', name: 'English', description: null, display_order: 1, color: null, icon: null, is_active: true, created_at: null, updated_at: null }]
const PROGRAMS: Program[] = [{ id: 'prg-1', school_id: 't1', code: 'PRG-B1', name: 'English Program', description: null, display_order: 1, is_active: true, requires_placement_test: false, subject_id: 'sub-1', created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z' }]

const ENROLLMENT_ACTIVE: Enrollment = {
  id: 'enr-1', student_id: 'stu-1', subject_id: 'sub-1', program_id: 'prg-1', level_id: 'lv-1',
  group_id: 'g-1', current_group_id: 'g-1', level_code: 'L1', level_name: 'Beginner 1', status: 'ACTIVE',
  enrollment_number: 'ENR-2026-0001',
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

// GET /finance/student-accounts (ACT-11) — the aggregate the Finance tab reads
// instead of one contract request per enrollment row.
const STUDENT_ACCOUNTS: StudentAccount[] = [
  {
    contract_id: 'ct-1', school_id: 't1', enrollment_id: 'enr-1', currency: 'DZD',
    contract_status: 'ACTIVE', total_amount: 10500, paid_amount: 5500, remaining_amount: 5000,
    invoice_id: 'inv-1', invoice_balance: 5000, created_at: null,
  },
]

const ASSESSMENTS: Assessment[] = [{
  id: 'as-1', program_id: 'prg-1', level_id: 'lv-1', status: 'COMPLETED', scheduled_date: '2026-09-10',
  results: [{ id: 'res-1', assessment_id: 'as-1', student_id: 'stu-1', pass_fail: 'PASS', overall_score: '85.00', overall_grade: 'B' }],
  notes: [],
}]

const CERTIFICATES: CertificateItem[] = [
  { id: 'cert-1', school_id: 't1', achievement_context_type: 'LEVEL', context_ref: 'lv-1', student_id: 'stu-1', policy_id: null, certificate_number: 'CERT-0001', lifecycle: 'ISSUED', official_document_id: null, snapshot_id: null, reissued_from_id: null, reissued_to_id: null, issued_at: null, issued_by: null, revoked_at: null, revoked_by: null, created_at: null, updated_at: null },
  { id: 'cert-2', school_id: 't1', achievement_context_type: 'LEVEL', context_ref: 'lv-9', student_id: 'stu-9', policy_id: null, certificate_number: null, lifecycle: 'DRAFT', official_document_id: null, snapshot_id: null, reissued_from_id: null, reissued_to_id: null, issued_at: null, issued_by: null, revoked_at: null, revoked_by: null, created_at: null, updated_at: null },
]

// ACT-26 (ADR-037 §18, Amendment A1) — GET /students/{id}/guardians composes
// the guardian into each link row, and GET /students/{id}/siblings returns whole
// students derived from the shared-guardian self-join. Neither carries money:
// §18.7 ships the party model with no payer field, and family billing and the
// sibling discount stay NOT_DECIDED (OD-8, GD-12, E-14, GOV-10).
const GUARDIAN = { id: 'grd-1', school_id: 't1', full_name: 'Karim Benali', full_name_ar: 'كريم بن علي', phone: '0661111111' }

const STUDENT_GUARDIANS: StudentGuardian[] = [
  { id: 'sg-1', school_id: 't1', student_id: 'stu-1', guardian_id: 'grd-1', relationship: 'FATHER', guardian: GUARDIAN },
]

const SIBLINGS: Student[] = [
  { id: 'stu-2', student_code: 'STU-002', first_name: 'Nour', last_name: 'Benali', status: 'ACTIVE' },
]

// ACT-29 (Enrollment V2) — the admission history behind this student, read
// through the identity filter this act added to GET /admission-requests. One row
// is still confirmed (enrollable), one already reached ENROLLED and carries the
// §19.5 forward link to `enr-1`.
const ADMISSION_REQUESTS: AdmissionRequest[] = [
  {
    id: 'adm-1', first_name: 'Ali', last_name: 'Benali', first_name_ar: 'علي', last_name_ar: 'بن علي',
    program_id: 'prg-1', level_id: 'lv-1', status: 'CONFIRMED', student_id: 'stu-1',
  },
  {
    id: 'adm-0', first_name: 'Ali', last_name: 'Benali',
    program_id: 'prg-1', level_id: 'lv-1', status: 'ENROLLED', student_id: 'stu-1',
    enrollment_id: 'enr-1',
  },
]

const FULL_PERMISSIONS = [  'students.view', 'students.update',
  'enrollments.view', 'enrollments.update', 'enrollments.create',
  'groups.view', 'subjects.view', 'programs.view',
  'attendance.view', 'finance.contract_view',
  'assessment.view', 'assessment.create', 'certificate.view', 'admission.create',
  // ACT-29 — reading the admission history, and the one act the panel offers.
  'admission.view', 'admission.enroll',
]

/**
 * The tab registry as the operator sees it, with one probe per panel.
 *
 * `permission` is the canonical code the shell gates on — unchanged by
 * REPAIR-03 — and `denial` is the sentence the operator must read when that
 * code is absent. The two are listed side by side on purpose: the code is the
 * input to the gate, the sentence is the whole of what reaches the screen.
 */
const TABS: Array<{ id: string; label: string; permission: string; denial: string; probe: string | RegExp }> = [
  { id: 'enrollments', label: 'Enrollments', permission: 'enrollments.view', denial: "You don't have permission to view enrollments. Contact a School Admin if you need access.", probe: 'L1 · Beginner 1' },
  { id: 'admission', label: 'Admission', permission: 'admission.view', denial: "You don't have permission to view admissions. Contact a School Admin if you need access.", probe: /Every admission request recorded against this student/ },
  { id: 'attendance', label: 'Attendance', permission: 'attendance.view', denial: "You don't have permission to view attendance. Contact a School Admin if you need access.", probe: /2 sessions — 1 present · 1 late/ },
  { id: 'finance', label: 'Finance', permission: 'finance.contract_view', denial: "You don't have permission to view contracts. Contact a School Admin if you need access.", probe: 'Partially paid' },
  { id: 'assessments', label: 'Assessments', permission: 'assessment.view', denial: "You don't have permission to view assessments. Contact a School Admin if you need access.", probe: 'Completed' },
  { id: 'guardians', label: 'Guardians', permission: 'students.view', denial: "You don't have permission to view students. Contact a School Admin if you need access.", probe: /This list is not ordered by importance/ },
  { id: 'certificates', label: 'Certificates', permission: 'certificate.view', denial: "You don't have permission to view certificates. Contact a School Admin if you need access.", probe: 'CERT-0001' },
]

// The Guardians panel is the one tab whose claim is the shell's own claim:
// ADR-037 §18.9 releases ZERO new permission codes, so it rides on
// students.view. It therefore cannot be degraded on its own — withholding its
// permission hides the whole workspace — and the per-tab degradation cases below
// run over the tabs that do have a claim of their own.
const SECTION_TABS = TABS.filter((t) => t.permission !== 'students.view')

interface SeedOptions {
  permissions: string[]
  enrollments?: Enrollment[]
  attendance?: Record<string, AttendanceRecord[]>
  accounts?: StudentAccount[]
  assessments?: Assessment[]
  certificates?: CertificateItem[]
  guardianLinks?: StudentGuardian[]
  siblings?: Student[]
  admissionRequests?: AdmissionRequest[]
  failStudent?: boolean
  failAssign?: boolean
  deferredStudent?: boolean
  studentOverride?: Partial<Student>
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
  const accounts = opts.accounts ?? STUDENT_ACCOUNTS
  const assessments = opts.assessments ?? ASSESSMENTS
  const certificates = opts.certificates ?? CERTIFICATES
  const guardianLinks = opts.guardianLinks ?? STUDENT_GUARDIANS
  const siblings = opts.siblings ?? SIBLINGS
  const admissionRequests = opts.admissionRequests ?? ADMISSION_REQUESTS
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
    // ACT-26 guardian edges come before the identity read: both hang off
    // /students/{id}, and the identity route below matches on prefix alone.
    if (u.startsWith('/students/') && u.endsWith('/siblings') && method === 'GET') {
      return ok(200, siblings)
    }
    if (u.includes('/guardians')) {
      if (method === 'GET' && u.startsWith('/students/')) return ok(200, guardianLinks)
      if (method === 'POST' && u.startsWith('/students/')) {
        return ok(201, { ...STUDENT_GUARDIANS[0], id: 'sg-new' })
      }
      // Unlink drops the association only; the guardian row is retained
      // (§18.10 item 2), so there is no guardian DELETE route to mock.
      if (method === 'DELETE') return ok(204, null)
      if (method === 'POST') return ok(201, GUARDIAN)
      return ok(200, [GUARDIAN])
    }
    // ACT-29 — the admission history, answered only when the identity filter is
    // actually sent: a panel that paged the whole list instead would read `[]`.
    if (u.startsWith('/admission-requests') && method === 'GET') {
      const q = new URL(u, 'http://x').searchParams
      return ok(200, q.get('student_id') === 'stu-1' ? admissionRequests : [])
    }
    if (u.startsWith('/students/')) {
      if (opts.failStudent) return fail(404, 'Student not found')
      if (opts.deferredStudent) return studentPromise
      return ok(200, { ...STUDENT, ...(opts.studentOverride ?? {}) })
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
    // ACT-30 — GET /groups applies subject_id/program_id/level_id in SQL, so the
    // mock applies exactly the same equality. A picker that stopped sending the
    // filters (or filtered in the browser instead) fails here.
    if (u.startsWith('/groups')) {
      const q = new URL(u, 'http://x').searchParams
      return ok(200, GROUPS.filter((g) =>
        (!q.get('subject_id') || g.subject_id === q.get('subject_id'))
        && (!q.get('program_id') || g.program_id === q.get('program_id'))
        && (!q.get('level_id') || g.level_id === q.get('level_id'))))
    }
    if (u.startsWith('/subjects')) return ok(200, SUBJECTS)
    if (u.startsWith('/programs')) return ok(200, PROGRAMS)
    if (u.startsWith('/sessions')) return ok(200, SESSIONS)
    if (u.startsWith('/assessments')) return ok(200, assessments)
    if (u.startsWith('/certificates')) return ok(200, certificates)
    if (u.startsWith('/finance/student-accounts')) return ok(200, accounts)
    return ok(200, {})
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return { calls, resolveStudent: opts.deferredStudent ? studentResponder : undefined }
}

/** Identity traffic every render performs; the section fetches are what matter. */
function businessCalls(calls: SeedResult['calls']) {
  return calls.filter((c) => !c.url.includes('/auth/') && !c.url.includes('/users/me'))
}

function Harness({ children }: { children: React.ReactNode }) {
  const { login, isAuthenticated } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('admin', 'pw')}>login</button>
      {isAuthenticated ? <div data-testid="authed" /> : null}
      <LocationProbe />
      {children}
    </div>
  )
}

/** The active tab is URL state (P-10), so the tests read the URL directly. */
function LocationProbe() {
  const loc = useLocation()
  return <span data-testid="location">{`${loc.pathname}${loc.search}`}</span>
}

function currentUrl(): string {
  return screen.getByTestId('location').textContent ?? ''
}

async function render360(opts: SeedOptions, entry = '/students/stu-1') {
  const result = seedBackend(opts)
  render(
    <MemoryRouter initialEntries={[entry]}>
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

/** Click a tab and wait until its panel has finished loading. */
async function openTab(label: string) {
  fireEvent.click(await screen.findByRole('tab', { name: label }))
  await waitFor(() => expect(screen.getByRole('tab', { name: label })).toHaveAttribute('aria-selected', 'true'))
  await waitFor(() => expect(screen.queryByText(/^Loading /)).toBeNull())
}

describe('Student 360 — shell (identity, summary, default tab)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders identity, the situation summary and the default Enrollments panel', async () => {
    await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(screen.getByText('STU-001')).toBeTruthy()
    expect(screen.getByText('Karim Benali')).toBeTruthy()

    // Enrollments is the default tab, so its panel is the one that mounted.
    expect(screen.getByRole('tab', { name: 'Enrollments' })).toHaveAttribute('aria-selected', 'true')
    // Level + subject + program context (names, not raw ids).
    // Both enrollments share subject/program, so the sub-line repeats.
    expect(await screen.findByText('L1 · Beginner 1')).toBeTruthy()
    expect(screen.getAllByText('ENG · English · PRG-B1 · English Program').length).toBeGreaterThan(0)
    // Group name resolution
    expect(screen.getByText('G-A1 · Beginner A1')).toBeTruthy()
  })

  it('states that no guardian is registered instead of showing an em dash', async () => {
    // X-DP-06 item 1 (2026-12-04): an empty guardian field is a fact, not an
    // unknown. The header says "Not registered" and does not rank a guardian
    // or call one "primary".
    await render360({
      permissions: FULL_PERMISSIONS,
      studentOverride: { guardian_name: null, guardian_phone: '' },
    })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(screen.getAllByText('Not registered')).toHaveLength(2)
    // Both guardian cells are the ones saying it — not some other empty field.
    const guardianLabels = Array.from(document.querySelectorAll('.detail-label')).filter(
      (el) => el.textContent === 'Guardian' || el.textContent === 'Guardian phone',
    )
    expect(guardianLabels).toHaveLength(2)
    for (const label of guardianLabels) {
      expect(label.nextElementSibling?.textContent).toBe('Not registered')
    }
  })

  it('shows the loading state while the student fetch is pending', async () => {
    const result = await render360({ permissions: FULL_PERMISSIONS, deferredStudent: true })
    await waitFor(() => expect(screen.getByText('Loading student…')).toBeTruthy())
    // Resolve with a Response-shaped value (the ApiClient calls .ok/.json()).
    result.resolveStudent!({ ok: true, status: 200, json: async () => STUDENT } as Response)
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
  })

  it('surfaces a student API error as an error state', async () => {
    await render360({ permissions: FULL_PERMISSIONS, failStudent: true })
    // REPAIR-04 §7: a failed read is described as a failed read, and the 404 is
    // separated from the network and permission cases.
    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent(
        'This student could not be found. It may have been removed, or this link may be out of date.',
      ),
    )
  })

  it('renders honest empty states for missing enrollments and no contract', async () => {
    await render360({ permissions: FULL_PERMISSIONS, enrollments: [], accounts: [] })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(await screen.findByText('No enrollments')).toBeTruthy()
    await openTab('Finance')
    expect(await screen.findByText('No contract for this student')).toBeTruthy()
  })

  it('never sends unsupported search parameters', async () => {
    const res = await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(res.calls.filter((c) => c.url.includes('search='))).toHaveLength(0)
  })

  it('lists every permitted section in the tab bar and nothing beyond the registry', async () => {
    await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    const labels = screen.getAllByRole('tab').map((t) => t.textContent)
    expect(labels).toEqual(TABS.map((t) => t.label))
    // No Books tab (S360-5 is MISSING) and no Progress tab (AS-4 NOT_DECIDED)
    // may appear here. Guardians is different: ADR-037 §18 (Amendment A1) rules
    // guardian identity into the Students BC and derives siblings from the link
    // table, so the tab is authorized — but it is a guardian tab, not a family
    // one. There is no family object to name (OD-8, GD-12).
    expect(screen.queryByRole('tab', { name: /Books|Progress/i })).toBeNull()
    expect(screen.queryByRole('tab', { name: /Family|Household|Billing/i })).toBeNull()
    expect(screen.getByRole('tab', { name: 'Guardians' })).toBeTruthy()
  })
})

describe('Student 360 — the tab lives in the URL (S360-2, P-10 "route is state")', () => {
  beforeEach(() => vi.restoreAllMocks())

  it.each(TABS)('deep-links straight to the $id panel', async ({ id, label, probe }) => {
    await render360({ permissions: FULL_PERMISSIONS }, `/students/stu-1?tab=${id}`)
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(await screen.findByText(probe)).toBeTruthy()
    expect(screen.getByRole('tab', { name: label })).toHaveAttribute('aria-selected', 'true')
  })

  it('writes the selected tab into the URL and survives a reload of that URL', async () => {
    await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(currentUrl()).toBe('/students/stu-1')

    await openTab('Finance')
    expect(currentUrl()).toBe('/students/stu-1?tab=finance')

    // Reload: a fresh mount of the same URL opens the same panel.
    cleanup()
    await render360({ permissions: FULL_PERMISSIONS }, '/students/stu-1?tab=finance')
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(await screen.findByText('Partially paid')).toBeTruthy()
    expect(screen.getByRole('tab', { name: 'Finance' })).toHaveAttribute('aria-selected', 'true')
  })

  it('falls back to the default panel for an unknown tab id instead of rendering nothing', async () => {
    await render360({ permissions: FULL_PERMISSIONS }, '/students/stu-1?tab=books')
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(await screen.findByText('L1 · Beginner 1')).toBeTruthy()
    expect(screen.getByRole('tab', { name: 'Enrollments' })).toHaveAttribute('aria-selected', 'true')
  })

  it('keeps other query parameters when the tab changes', async () => {
    await render360({ permissions: FULL_PERMISSIONS }, '/students/stu-1?from=list')
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    await openTab('Certificates')
    expect(currentUrl()).toContain('from=list')
    expect(currentUrl()).toContain('tab=certificates')
  })
})

describe('Student 360 — only the active tab fetches (the S360-2 fan-out)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('loads the shell plus one panel on arrival, not every section', async () => {
    const res = await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(await screen.findByText('L1 · Beginner 1')).toBeTruthy()

    const urls = businessCalls(res.calls).map((c) => c.url)
    // Shell: student + enrollments. Enrollments panel: its three name maps.
    expect(urls.some((u) => u.startsWith('/students/stu-1'))).toBe(true)
    expect(urls.some((u) => u.startsWith('/enrollments?student_id='))).toBe(true)
    // The sections the old monolith fetched unconditionally are untouched.
    expect(urls.some((u) => u.includes('/attendance'))).toBe(false)
    expect(urls.some((u) => u.startsWith('/sessions'))).toBe(false)
    expect(urls.some((u) => u.startsWith('/assessments'))).toBe(false)
    expect(urls.some((u) => u.startsWith('/certificates'))).toBe(false)
    expect(urls.some((u) => u.startsWith('/finance'))).toBe(false)
    // The pre-refactor arrival issued twelve requests for this fixture
    // (student, enrollments, 3 name maps, sessions, 2 attendance, 2 contracts,
    // assessments, certificates). The shell plus one panel must stay well under.
    expect(businessCalls(res.calls).length).toBeLessThanOrEqual(5)
  })

  it('reads the ACT-11 aggregate once when Finance opens, never a contract per row', async () => {
    const res = await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    await openTab('Finance')
    expect(await screen.findByText('Partially paid')).toBeTruthy()

    const financeCalls = res.calls.filter((c) => c.url.startsWith('/finance'))
    expect(financeCalls.map((c) => c.url)).toEqual(['/finance/student-accounts'])
    expect(res.calls.some((c) => c.url.includes('/finance/enrollments/'))).toBe(false)
  })

  it('reads sessions and the per-enrollment register only once Attendance opens', async () => {
    const res = await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(res.calls.some((c) => c.url.startsWith('/sessions'))).toBe(false)

    await openTab('Attendance')
    expect(await screen.findByText(/2 sessions — 1 present · 1 late/)).toBeTruthy()
    expect(res.calls.filter((c) => c.url.startsWith('/sessions'))).toHaveLength(1)
    expect(res.calls.filter((c) => c.url.endsWith('/attendance'))).toHaveLength(2)
  })

  it('does not re-fetch a panel that is already mounted when the tab is re-selected', async () => {
    const res = await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    await openTab('Assessments')
    expect(await screen.findByText('Completed')).toBeTruthy()
    const first = res.calls.filter((c) => c.url.startsWith('/assessments')).length
    await openTab('Assessments')
    expect(res.calls.filter((c) => c.url.startsWith('/assessments')).length).toBe(first)
  })
})

describe('Student 360 — panel content', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders the attendance register with name-resolved session context', async () => {
    await render360({ permissions: FULL_PERMISSIONS }, '/students/stu-1?tab=attendance')
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    await waitFor(() => expect(screen.getByText(/2 sessions — 1 present · 1 late/)).toBeTruthy())
    expect(screen.getByText('present')).toBeTruthy()
    expect(screen.getByText('late')).toBeTruthy()
  })

  it('renders the assessments panel with this student result only', async () => {
    await render360({ permissions: FULL_PERMISSIONS }, '/students/stu-1?tab=assessments')
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(await screen.findByText('Completed')).toBeTruthy()
    expect(screen.getByText(/PASS · 85/)).toBeTruthy()
  })

  it('shows "No assessments" and "No certificates" when the student has none', async () => {
    await render360({
      permissions: FULL_PERMISSIONS,
      assessments: [],
      certificates: [CERTIFICATES[1]], // cert-2 belongs to another student
    }, '/students/stu-1?tab=assessments')
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(await screen.findByText('No assessments for this student')).toBeTruthy()
    await openTab('Certificates')
    expect(await screen.findByText('No certificates for this student')).toBeTruthy()
    expect(screen.queryByText('CERT-0001')).toBeNull()
  })

  it('shows the Finance panel from the certified chain and nothing derived from dates', async () => {
    await render360({ permissions: FULL_PERMISSIONS }, '/students/stu-1?tab=finance')
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(await screen.findByText('Partially paid')).toBeTruthy()
    // Level names the row, the contract's ratified lifecycle is the only status.
    const financePanel = within(screen.getByRole('tabpanel'))
    expect(financePanel.getByText('L1 · Beginner 1')).toBeTruthy()
    expect(financePanel.getByText('Active')).toBeTruthy()
    expect(financePanel.getByText('10,500 DA')).toBeTruthy()
    expect(financePanel.getByText('5,500 DA')).toBeTruthy()
    expect(financePanel.getByText('5,000 DA')).toBeTruthy()

    // GD-1 / GOV-04 / §27 Tier 1: none of these may ever appear on this panel.
    const panel = screen.getByRole('tabpanel').textContent ?? ''
    for (const blocked of [
      'overdue', 'aging', 'ageing', 'outstanding', 'delinquen', 'reminder',
      'pro-rated', 'prorated', 'days late', 'due date', 'arrears', 'payer',
    ]) {
      expect(panel.toLowerCase()).not.toContain(blocked)
    }
  })

  it('keeps one account per contract and never sums them into a student total', async () => {
    await render360({
      permissions: FULL_PERMISSIONS,
      // Deliberately out of enrollment order: the panel sorts, it does not add.
      accounts: [
        { ...STUDENT_ACCOUNTS[0], contract_id: 'ct-2', enrollment_id: 'enr-2', total_amount: 4000, paid_amount: 4000, remaining_amount: 0, invoice_id: 'inv-2' },
        STUDENT_ACCOUNTS[0],
      ],
    }, '/students/stu-1?tab=finance')
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(await screen.findByText('Partially paid')).toBeTruthy()
    // The second contract's own label — the column header is also "Paid".
    expect(within(screen.getByRole('tabpanel')).getByText('Paid', { selector: '.badge' })).toBeTruthy()

    // Rows follow the enrollment order the Enrollments tab shows (L1 then L2).
    const levels = screen.getAllByRole('row').slice(1).map((r) => r.querySelector('td')?.textContent)
    expect(levels).toEqual(['L1 · Beginner 1', 'L2 · Elementary 2'])
    // 10,500 + 4,000: the obligation belongs to the enrollment (F-2), so a
    // per-student total must not exist — it is one step from a family total (OD-8).
    expect(screen.queryByText('14,500 DA')).toBeNull()
    expect(screen.queryByText(/total for this student/i)).toBeNull()
  })

  it('renders the certificates panel narrowed to this student', async () => {
    await render360({ permissions: FULL_PERMISSIONS }, '/students/stu-1?tab=certificates')
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(await screen.findByText('CERT-0001')).toBeTruthy()
    expect(screen.getByText('Issued')).toBeTruthy()
    expect(screen.queryByText('Draft')).toBeNull()
  })
})

describe('Student 360 — permission degradation per tab', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('hides the whole screen without students.view', async () => {
    await render360({ permissions: ['attendance.view'] })
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })

  it('leaves only the claimless Guardians section when no section permission is held', async () => {
    await render360({ permissions: ['students.view'] })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    // ADR-037 §18.9 releases zero new permission codes, so the Guardians panel
    // is reachable by anyone who can open the workspace at all. Every other
    // section still needs its own view claim, so the bar holds exactly one tab.
    expect(screen.getAllByRole('tab').map((t) => t.textContent)).toEqual(['Guardians'])
    expect(screen.queryByText('No sections available')).toBeNull()
    expect(await screen.findByText(/This list is not ordered by importance/)).toBeTruthy()
    // Reading is all it gets: linking needs students.update (§18.9).
    expect(screen.queryByRole('button', { name: 'Link guardian' })).toBeNull()
    expect(screen.getByText("You don't have permission to edit students.")).toBeTruthy()
    expect(document.body.textContent).not.toContain('students.update')
  })

  it('shows only the permitted tabs in the bar', async () => {
    await render360({ permissions: ['students.view', 'enrollments.view', 'certificate.view'] })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(screen.getAllByRole('tab').map((t) => t.textContent)).toEqual(['Enrollments', 'Guardians', 'Certificates'])
  })

  it.each(SECTION_TABS)('says what is unavailable when $id is deep-linked without its permission', async ({ id, label, permission, denial, probe }) => {
    const res = await render360(
      { permissions: FULL_PERMISSIONS.filter((p) => p !== permission) },
      `/students/stu-1?tab=${id}`,
    )
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(await screen.findByText(`${label} is not available`)).toBeTruthy()
    // REPAIR-03: the degraded panel says what cannot be done and where to go,
    // and the code that produced it appears nowhere on the page.
    expect(screen.getByText(denial)).toBeTruthy()
    expect(document.body.textContent).not.toContain(permission)
    expect(screen.queryByRole('tab', { name: label })).toBeNull()
    expect(screen.queryByText(probe)).toBeNull()
    // A panel the principal cannot open must not have fetched anything either.
    expect(res.calls.some((c) => c.url.startsWith('/finance') && id === 'finance')).toBe(false)
  })

  it('hides the Guardians deep link behind the shell claim it shares', async () => {
    // §18.9 gave the panel no code of its own, so there is no state where the
    // workspace opens and the Guardians tab is refused: without students.view
    // the whole screen is refused, and no guardian or sibling read is issued.
    const res = await render360({ permissions: ['enrollments.view'] }, '/students/stu-1?tab=guardians')
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
    expect(screen.queryByText('Guardians is not available')).toBeNull()
    expect(businessCalls(res.calls).some((c) => c.url.includes('/guardians') || c.url.endsWith('/siblings'))).toBe(false)
  })

  it('hides assign/transfer and lifecycle actions without enrollments.update', async () => {
    await render360({ permissions: ['students.view', 'enrollments.view'] })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(await screen.findByText('L1 · Beginner 1')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Transfer group' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Assign group' })).toBeNull()
  })

  it('leaks no financial figure without finance.contract_view', async () => {
    const res = await render360({ permissions: ['students.view', 'enrollments.view', 'enrollments.update'] })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(await screen.findByText('L1 · Beginner 1')).toBeTruthy()
    expect(screen.queryByRole('tab', { name: 'Finance' })).toBeNull()
    expect(screen.queryByText(/ DA$/)).toBeNull()
    expect(res.calls.some((c) => c.url.startsWith('/finance'))).toBe(false)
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
    await waitFor(() => expect(res.calls.some((c) => c.url.endsWith('/assign-group') && c.method === 'POST')).toBe(true))
    const assignCall = res.calls.find((c) => c.url.endsWith('/assign-group') && c.method === 'POST')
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
    // A refused write stays inside the panel: the workspace is still readable.
    expect(screen.getByText('Ali Benali')).toBeTruthy()
    expect(screen.getByRole('tab', { name: 'Enrollments' })).toBeTruthy()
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
    await waitFor(() => expect(res.calls.some((c) => c.url.endsWith('/transfer-group') && c.method === 'POST')).toBe(true))
    const transferCall = res.calls.find((c) => c.url.endsWith('/transfer-group') && c.method === 'POST')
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
    expect(res.calls.find((c) => c.url.endsWith('/transfer-group') && c.method === 'POST')).toBeUndefined()
  })
})

// ---------------------------------------------------------------------------
// ACT-30 — Enrollment → Group handoff.
//
// The enrollment already carries the academic decision (subject, program,
// level). Assigning it to a group must not re-ask for any of that, and must not
// offer a group the backend would refuse: the picker asks the server for the
// groups on the enrollment's own path. That narrowing is a convenience, never
// the rule — ACADEMIC-01 re-validates every assignment against the PERSISTED
// enrollment, so these tests assert the REQUEST, not just the rendered options.
// ---------------------------------------------------------------------------
const groupReads = (calls: SeedResult['calls']) =>
  calls.filter((c) => c.url.startsWith('/groups') && c.method === 'GET')

describe('Student 360 — Enrollment → Group is narrowed by the server (ACT-30)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('asks for the groups on this enrollment’s subject, program and level', async () => {
    const res = await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getAllByRole('button', { name: 'Assign group' }).length).toBeGreaterThan(0))
    fireEvent.click(screen.getAllByRole('button', { name: 'Assign group' })[0])

    await waitFor(() => expect(groupReads(res.calls).some((c) =>
      c.url.includes('subject_id=sub-1')
      && c.url.includes('program_id=prg-1')
      && c.url.includes('level_id=lv-1'))).toBe(true))
    // The desk is told why the list is short, in words.
    expect(await screen.findByText(/Only groups on this enrollment’s subject, program and level are listed/)).toBeTruthy()
    // A group on another academic path is not offered…
    await waitFor(() => {
      const values = Array.from(screen.getByLabelText('Assign to group').querySelectorAll('option'))
        .map((o) => (o as HTMLOptionElement).value)
      expect(values).toContain('g-1')
      expect(values).not.toContain('g-9')
    })
    // …and no identity, guardian or academic field is re-asked for here.
    for (const label of ['First name', 'Guardian name', 'Program', 'Level', 'Subject']) {
      expect(screen.queryByLabelText(label)).toBeNull()
    }
  })

  it('does not narrow a transfer — moving across the chain is what it is for', async () => {
    const res = await render360({ permissions: FULL_PERMISSIONS })
    const transferButtons = await screen.findAllByRole('button', { name: 'Transfer group' })
    fireEvent.click(transferButtons[0])
    await waitFor(() => {
      const values = Array.from(screen.getByLabelText('Transfer to group').querySelectorAll('option'))
        .map((o) => (o as HTMLOptionElement).value)
      // The other-path group IS offered (ADR-029 §7.2), and the current group
      // is not offered as a destination.
      expect(values).toContain('g-9')
      expect(values).not.toContain('g-1')
    })
    expect(groupReads(res.calls).some((c) => c.url.includes('subject_id='))).toBe(false)
    expect(screen.queryByText(/Only groups on this enrollment’s/)).toBeNull()
  })

  it('says no compatible group exists yet, and never offers to create one', async () => {
    await render360({
      permissions: FULL_PERMISSIONS,
      enrollments: [{ ...ENROLLMENT_UNGROUPED, level_id: 'lv-none' }],
    })
    await waitFor(() => expect(screen.getAllByRole('button', { name: 'Assign group' }).length).toBeGreaterThan(0))
    fireEvent.click(screen.getAllByRole('button', { name: 'Assign group' })[0])
    expect(await screen.findByText(/No group exists yet on this enrollment’s subject, program and level/)).toBeTruthy()
    // A group is opened by management, never conjured by this panel.
    expect(screen.queryByRole('button', { name: /Create group/i })).toBeNull()
    expect(screen.queryByRole('link', { name: /New Group/i })).toBeNull()
  })

  it('names the destination group in the confirmation instead of its id', async () => {
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true)
    await render360({ permissions: FULL_PERMISSIONS })
    await waitFor(() => expect(screen.getAllByRole('button', { name: 'Assign group' }).length).toBeGreaterThan(0))
    fireEvent.click(screen.getAllByRole('button', { name: 'Assign group' })[0])
    await selectOption('Assign to group', 'g-2')
    fireEvent.click(screen.getByRole('button', { name: 'Assign' }))
    await waitFor(() => expect(confirmSpy).toHaveBeenCalled())
    const message = String(confirmSpy.mock.calls[0]?.[0] ?? '')
    expect(message).toContain('G-B1 · Pre-Intermediate B1')
    expect(message).not.toContain('g-2')
    await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('G-B1 · Pre-Intermediate B1'))
  })
})

describe('Student 360 — no id as a primary label (ACT-02 / S360-6 / P-06)', () => {
  beforeEach(() => { vi.restoreAllMocks() })

  it('falls back to honest placeholders for a missing level code and an unknown session', async () => {
    await render360({
      permissions: FULL_PERMISSIONS,
      enrollments: [{ ...ENROLLMENT_ACTIVE, level_code: undefined, level_name: undefined }],
      attendance: { 'enr-1': [{ id: 'att-9', enrollment_id: 'enr-1', session_id: 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee', status: 'present' }] },
    }, '/students/stu-1?tab=attendance')
    await waitFor(() => expect(screen.getByText('— session unavailable')).toBeTruthy())
    expect(screen.getAllByText(/— level not set/).length).toBeGreaterThan(0)
    expect(screen.queryByText(/aaaaaaaa/)).toBeNull()
  })

  it('shows no raw identifier on any tab when every name lookup misses', async () => {
    const enrollment: Enrollment = {
      ...ENROLLMENT_ACTIVE,
      id: '11111111-2222-3333-4444-555555555555',
      group_id: '99999999-8888-7777-6666-555555555555',
      current_group_id: '99999999-8888-7777-6666-555555555555',
      subject_id: 'cccccccc-1111-2222-3333-444444444444',
      program_id: 'dddddddd-1111-2222-3333-444444444444',
    }
    await render360({
      permissions: FULL_PERMISSIONS,
      enrollments: [enrollment],
      attendance: { [enrollment.id]: [{ id: 'att-9', enrollment_id: enrollment.id, session_id: 'eeeeeeee-1111-2222-3333-444444444444', status: 'present' }] },
      accounts: [{ ...STUDENT_ACCOUNTS[0], contract_id: 'ffffffff-1111-2222-3333-444444444444', enrollment_id: enrollment.id }],
      certificates: [{ ...CERTIFICATES[0], certificate_number: null }],
    })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())

    const uuid = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i
    for (const tab of TABS) {
      await openTab(tab.label)
      expect(screen.getByRole('tabpanel').textContent ?? '').not.toMatch(uuid)
    }
  })
})

// ---------------------------------------------------------------------------
// ACT-26 — the Guardians panel (ADR-037 §18, Amendment A1)
// ---------------------------------------------------------------------------
describe('Student 360 — Guardians panel (ACT-26)', () => {
  beforeEach(() => vi.restoreAllMocks())

  async function openGuardians(opts: Partial<SeedOptions> = {}) {
    const res = await render360({ permissions: FULL_PERMISSIONS, ...opts }, '/students/stu-1?tab=guardians')
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    await waitFor(() => expect(screen.queryByText('Loading guardians…')).toBeNull())
    return res
  }

  it('reads the guardian links and the derived siblings, and nothing else', async () => {
    const res = await openGuardians()
    const urls = businessCalls(res.calls).map((c) => c.url)
    expect(urls).toContain('/students/stu-1/guardians')
    expect(urls).toContain('/students/stu-1/siblings')
    // Both reads are one request each — the sibling list is derived server-side
    // by the §18.6 self-join, never assembled here from a fan-out over links.
    expect(urls.filter((u) => u === '/students/stu-1/siblings')).toHaveLength(1)
    expect(urls.some((u) => u.startsWith('/finance'))).toBe(false)
    expect(urls.some((u) => u.startsWith('/certificates'))).toBe(false)
  })

  it('names each guardian and its relationship without ranking them', async () => {
    await openGuardians({
      guardianLinks: [
        STUDENT_GUARDIANS[0],
        { id: 'sg-2', school_id: 't1', student_id: 'stu-1', guardian_id: 'grd-2', relationship: 'MOTHER',
          guardian: { id: 'grd-2', school_id: 't1', full_name: 'Amina Benali', full_name_ar: null, phone: '0662222222' } },
      ],
    })
    const panel = within(screen.getByRole('tabpanel'))
    const rows = within(panel.getByRole('table')).getAllByRole('row').slice(1)
    const cells = rows.map((r) => Array.from(r.querySelectorAll('td')).slice(0, 2).map((c) => c.textContent))
    expect(cells).toEqual([
      // ACT-29 — the relationship reads as a word. The token is still what the
      // POST body carries (asserted below), so this is presentation only.
      ['Karim Benali · كريم بن علي · 0661111111', 'Father'],
      ['Amina Benali · 0662222222', 'Mother'],
    ])
    expect(panel.queryByText('FATHER')).toBeNull()
    expect(panel.queryByText('MOTHER')).toBeNull()
    // §18.10 item 4 leaves a primary guardian, an emergency contact and pickup
    // authority NOT_DECIDED, so position may not be dressed up as rank.
    expect(panel.queryByText(/primary|★|first contact/i)).toBeNull()
    expect(panel.queryByText(/emergency|pick.?up|custody/i)).toBeNull()
    expect(panel.getByText(/This list is not ordered by importance/)).toBeTruthy()
  })

  it('offers Unlink, never a guardian delete', async () => {
    await openGuardians()
    const panel = within(screen.getByRole('tabpanel'))
    expect(panel.getByRole('button', { name: 'Unlink' })).toBeTruthy()
    expect(panel.queryByRole('button', { name: /^Delete/ })).toBeNull()
    expect(panel.queryByRole('button', { name: /Remove guardian|Merge/i })).toBeNull()
  })

  it('unlinks the association and says the guardian record is kept', async () => {
    const res = await openGuardians()
    fireEvent.click(screen.getByRole('button', { name: 'Unlink' }))
    await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent(/the guardian record is kept/))
    const del = res.calls.find((c) => c.method === 'DELETE')
    // The association is addressed by the pair; the guardian id is a path part
    // of the student's link, not the target of a guardian DELETE (§18.10 item 2).
    expect(del!.url).toBe('/students/stu-1/guardians/grd-1')
    expect(res.calls.some((c) => c.method === 'DELETE' && c.url === '/guardians/grd-1')).toBe(false)
    // The panel re-reads rather than trusting local state.
    expect(res.calls.filter((c) => c.url === '/students/stu-1/guardians' && c.method === 'GET').length)
      .toBeGreaterThanOrEqual(2)
  })

  it('links a searched guardian with the chosen relationship', async () => {
    const res = await openGuardians()
    fireEvent.change(screen.getByLabelText('Guardian search'), { target: { value: 'Benali' } })
    fireEvent.click(screen.getByRole('button', { name: 'Search guardians' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Use this guardian' }))
    await selectOption('Relationship', 'MOTHER')
    fireEvent.click(screen.getByRole('button', { name: 'Link guardian' }))
    await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent(/linked as mother/))
    const post = res.calls.find((c) => c.method === 'POST' && c.url === '/students/stu-1/guardians')
    expect(post!.body).toEqual({ guardian_id: 'grd-1', relationship: 'MOTHER' })
  })

  it('lists the derived siblings as names that link to their own workspace', async () => {
    await openGuardians()
    const panel = within(screen.getByRole('tabpanel'))
    expect(panel.getByText('Siblings')).toBeTruthy()
    const sibling = panel.getByRole('link', { name: 'Nour Benali' })
    expect(sibling.getAttribute('href')).toBe('/students/stu-2')
    expect(panel.getByText(/Derived on every visit/)).toBeTruthy()
    // No family object exists to name, count or bill (OD-8, GD-12, GOV-10): the
    // section groups nothing and totals nothing, and says so.
    expect(panel.getByText(/nothing is stored, counted or grouped into a family record/)).toBeTruthy()
    expect(panel.queryByRole('heading', { name: /Family|Household/i })).toBeNull()
    expect(panel.queryByText(/\d+ siblings?\b/i)).toBeNull()
  })

  it('says a student with no shared guardian simply has none', async () => {
    await openGuardians({ guardianLinks: [], siblings: [] })
    const panel = within(screen.getByRole('tabpanel'))
    expect(panel.getByText('No guardian linked')).toBeTruthy()
    expect(panel.getByText('No sibling found')).toBeTruthy()
  })

  it('shows no amount, balance or discount anywhere in the panel', async () => {
    await openGuardians()
    const text = screen.getByRole('tabpanel').textContent ?? ''
    for (const forbidden of [/ DA\b/, /balance/i, /discount/i, /invoice/i, /payer/i, /billing/i]) {
      expect(text).not.toMatch(forbidden)
    }
  })
})

// ---------------------------------------------------------------------------
// ACT-29 — the Admission panel (Student → Admission → Enrollment)
// ---------------------------------------------------------------------------
describe('Student 360 — Admission panel (ACT-29)', () => {
  beforeEach(() => vi.restoreAllMocks())

  async function openAdmission(opts: Partial<SeedOptions> = {}) {
    const res = await render360({ permissions: FULL_PERMISSIONS, ...opts }, '/students/stu-1?tab=admission')
    // The identity header, not just any 'Ali Benali': the panel names the
    // applicant too, which is the point of the chain.
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Ali Benali' })).toBeTruthy())
    await waitFor(() => expect(screen.queryByText('Loading admission history…')).toBeNull())
    return res
  }

  it('reads this student’s admission requests through the identity filter, once', async () => {
    const res = await openAdmission()
    const reads = businessCalls(res.calls).filter((c) => c.url.startsWith('/admission-requests'))
    expect(reads).toHaveLength(1)
    expect(reads[0].url).toBe('/admission-requests?student_id=stu-1')
    // No name search, no paging of the whole list, and no placement read: the
    // placement decision belongs to the admission screen, one click away.
    expect(res.calls.some((c) => c.url.includes('search='))).toBe(false)
    expect(res.calls.some((c) => c.url.includes('/placement'))).toBe(false)
  })

  it('names each request and its stage in words, never as a token or an id', async () => {
    await openAdmission()
    const panel = within(screen.getByRole('tabpanel'))
    expect(panel.getAllByRole('link', { name: 'Ali Benali' })[0].getAttribute('href')).toBe('/admissions/adm-1')
    expect(panel.getByText('Confirmed')).toBeTruthy()
    expect(panel.getByText('Enrolled')).toBeTruthy()
    const text = screen.getByRole('tabpanel').textContent ?? ''
    for (const token of ['CONFIRMED', 'ENROLLED', 'adm-1', 'enr-1']) {
      expect(text).not.toContain(token)
    }
  })

  it('preserves the Arabic identity as written', async () => {
    await openAdmission()
    const panel = within(screen.getByRole('tabpanel'))
    const arabic = panel.getByText('علي بن علي')
    expect(arabic.getAttribute('lang')).toBe('ar')
    expect(arabic.getAttribute('dir')).toBe('rtl')
  })

  it('follows the stored forward link to the enrollment by its number', async () => {
    await openAdmission()
    const panel = within(screen.getByRole('tabpanel'))
    // §19.5 stores admission_requests.enrollment_id; the shell already holds the
    // enrollment, so the chain closes with no extra request and no id on screen.
    const forward = panel.getByRole('link', { name: 'ENR-2026-0001' })
    expect(forward.getAttribute('href')).toBe('/students/stu-1?tab=enrollments')
    expect(panel.getByText('Already enrolled')).toBeTruthy()
  })

  it('offers Create Enrollment only for the confirmed request, and enrolls nothing itself', async () => {
    const res = await openAdmission()
    const panel = within(screen.getByRole('tabpanel'))
    const ctas = panel.getAllByRole('link', { name: 'Create Enrollment' })
    expect(ctas).toHaveLength(1)
    expect(ctas[0].getAttribute('href')).toBe('/admissions/adm-1/enroll')
    // The panel is a read: no write of any kind leaves it, and in particular no
    // POST /admission-requests/{id}/enroll. (`/enrollments` is a read and
    // contains the same substring, hence the boundary.)
    expect(res.calls.some((c) => c.method !== 'GET' && !c.url.includes('/auth/'))).toBe(false)
    expect(res.calls.some((c) => /\/enroll(\?|$)/.test(c.url))).toBe(false)
  })

  it('says the confirmed request cannot be enrolled when the claim is missing', async () => {
    await openAdmission({ permissions: FULL_PERMISSIONS.filter((p) => p !== 'admission.enroll') })
    const panel = within(screen.getByRole('tabpanel'))
    expect(panel.queryByRole('link', { name: 'Create Enrollment' })).toBeNull()
    // REPAIR-03: the cell says what cannot be done, not which code is absent.
    expect(panel.getByText("You don't have permission to enroll a student from an admission.")).toBeTruthy()
    expect(document.body.textContent).not.toContain('admission.enroll')
  })

  it('says a student with no admission request simply has none', async () => {
    await openAdmission({ admissionRequests: [] })
    const panel = within(screen.getByRole('tabpanel'))
    expect(panel.getByText('No admission request')).toBeTruthy()
    expect(panel.queryByRole('link', { name: 'Create Enrollment' })).toBeNull()
  })

  it('carries nothing financial and no invented placement score', async () => {
    await openAdmission()
    const text = (screen.getByRole('tabpanel').textContent ?? '').toLowerCase()
    for (const forbidden of ['score', 'discount', 'invoice', 'payment', ' da', 'payer', 'billing']) {
      expect(text).not.toContain(forbidden)
    }
  })
})
