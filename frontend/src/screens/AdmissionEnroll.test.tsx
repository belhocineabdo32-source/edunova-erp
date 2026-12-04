import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import AdmissionEnroll from './AdmissionEnroll'

// ACT-29 (Enrollment V2) — the mandated acceptance set for the handoff
// CONFIRMED ADMISSION → ENROLLMENT → GROUP → TEACHER/SCHEDULE → FINANCE.
//
// Every test below is numbered against the brief's twenty. Numbers 18 (403 on
// unauthorized actions) and 19 (tenant isolation) are server rules and are
// asserted server-side, in `backend/tests/api/business/`; what belongs here is
// their client half — an action that is not authorized is not offered, and no
// request is sent in its place.
//
// The file's spine is what the screen must NOT do. Enrolling reuses the student
// (E-1: Admission materializes none), carries the guardian as context and no
// more (ADR-037 §18 — no payer, no family billing, no sibling discount), copies
// the academic path rather than re-asking for it (`RequestEnrollmentHandler`
// refuses a divergent one), reads placement without re-running or scoring it
// (§20.6 has no score), creates no group (G-1), assigns no teacher (T-2/T-4/T-5)
// and issues no contract, invoice or payment (ADR-035 §10 — Finance is a link).

const ADMISSION = 'adm-7'
const STUDENT = 'stu-1'
const GUARDIAN = 'gua-1'
const FATHER = 'gua-2'
const SUBJECT = 'sub-1'
const PROGRAM = 'prg-1'
const CURRICULUM = 'cur-1'
const LEVEL = 'lvl-1'
const LEVEL_ALT = 'lvl-2'
const GROUP = 'grp-1'
const ENROLLMENT = 'enr-1'
const PLACEMENT_TEST = 'pt-1'
const PLACEMENT_RESULT = 'pr-1'
const TEACHER = 'tch-1'

const FULL = [
  'admission.view', 'admission.enroll',
  'enrollments.create', 'enrollments.view', 'enrollments.update',
  'students.view', 'subjects.view', 'programs.view', 'curriculum.view', 'levels.view',
  'groups.view', 'teachers.view',
  'finance.contract_view', 'finance.contract_create', 'finance.invoice_create',
]

// The confirmed request, carrying everything reception already captured — the
// Arabic identity included (P-07: recorded, never transliterated).
const CONFIRMED = {
  id: ADMISSION, school_id: 't1',
  first_name: 'Ali', last_name: 'Benali',
  first_name_ar: 'علي', last_name_ar: 'بن علي',
  subject_id: SUBJECT, program_id: PROGRAM, level_id: LEVEL,
  status: 'CONFIRMED', student_id: STUDENT, guardian_id: GUARDIAN,
  guardian_name: 'Sara Benali', guardian_phone: '0555111222',
}

const STUDENT_ROW = {
  id: STUDENT, school_id: 't1', student_code: 'STU-0001',
  first_name: 'Ali', last_name: 'Benali',
  first_name_ar: 'علي', last_name_ar: 'بن علي', status: 'ACTIVE',
}

const SARA = { id: GUARDIAN, school_id: 't1', full_name: 'Sara Benali', full_name_ar: 'سارة بن علي', phone: '0555111222' }
const KARIM = { id: FATHER, school_id: 't1', full_name: 'Karim Benali', full_name_ar: null, phone: '0555333444' }

// §18.2 gives the link no ranking, so the student's own set is a set: two rows,
// neither of them primary.
const STUDENT_GUARDIANS = [
  { id: 'sg-1', school_id: 't1', student_id: STUDENT, guardian_id: GUARDIAN, relationship: 'MOTHER', guardian: SARA },
  { id: 'sg-2', school_id: 't1', student_id: STUDENT, guardian_id: FATHER, relationship: 'FATHER', guardian: KARIM },
]

const GROUP_ROW = {
  id: GROUP, code: 'GRP-A', name: 'Morning A', school_id: 't1',
  subject_id: SUBJECT, program_id: PROGRAM, level_id: LEVEL,
  min_capacity: 6, max_capacity: 12, status: 'OPEN',
}

const ASSIGNMENT = {
  id: 'ga-1', school_id: 't1', group_id: GROUP, teacher_id: TEACHER,
  role: 'PRIMARY', effective_from: '2026-09-01',
}

// The salary rides along on the teacher row (T-8/GD-6) and must never surface.
const TEACHERS = {
  items: [{
    id: TEACHER, user_id: 'u9', employee_code: 'T-01', first_name: 'Nadia', last_name: 'Cherif',
    email: 'n@example.dz', is_active: true, salary: 90000,
  }],
  page: 1, page_size: 100, total: 1, pages: 1,
}

const ENROLLMENT_ROW = {
  id: ENROLLMENT, student_id: STUDENT, subject_id: SUBJECT, program_id: PROGRAM,
  level_id: LEVEL, level_code: 'L1', level_name: 'Beginner 1',
  enrollment_number: 'ENR-2026-0007', status: 'PENDING', group_id: null,
}

const PLACEMENT_TESTS = [{
  id: PLACEMENT_TEST, school_id: 't1', admission_request_id: ADMISSION, program_id: PROGRAM,
  requires_flag_at_scheduling: true, status: 'COMPLETED', scheduled_date: '2026-08-01',
}]

// §20.6 — a recommendation and free-text notes. No score, no band, no grade.
const PLACEMENT_RESULT_ROW = {
  id: PLACEMENT_RESULT, school_id: 't1', placement_test_id: PLACEMENT_TEST,
  recommended_level_id: LEVEL, raw_outcome: 'Reads simple sentences aloud with help',
  recorded_by: 'usr-33', recorded_at: '2026-08-02T09:00:00Z',
}

const OVERRIDE = {
  id: 'po-1', school_id: 't1', placement_result_id: PLACEMENT_RESULT,
  overridden_to_level_id: LEVEL_ALT, decided_at: '2026-08-03T09:00:00Z',
  reason: 'Interviewed with the coordinator', decided_by: 'usr-44',
}

interface FetchCall { url: string; method: string; body?: Record<string, unknown> }

interface SeedOptions {
  permissions?: string[]
  admission?: Record<string, unknown>
  /** How many students the guardian has — read, never assumed (§18.1: 1..N). */
  guardianStudents?: number
  overrides?: Array<Record<string, unknown>>
  groupTeachers?: Array<Record<string, unknown>>
  groups?: Array<Record<string, unknown>>
  contract?: Record<string, unknown> | null
  enrollForbidden?: boolean
}

function seedBackend(opts: SeedOptions = {}) {
  const calls: FetchCall[] = []
  const permissions = opts.permissions ?? FULL
  const admission = opts.admission ?? CONFIRMED
  const ok = (status: number, data: unknown) =>
    ({ ok: status < 400, status, json: async () => data }) as Response
  const denied = (code: string) =>
    ok(403, { detail: { code: 'FORBIDDEN', message: `Missing permission: ${code}` } })

  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    const method = (init?.method ?? 'GET').toUpperCase()
    const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : undefined
    calls.push({ url: u, method, body })

    if (u.endsWith('/auth/login')) return ok(200, { access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) return ok(200, { user_id: 'u1', roles: ['SA'], permissions, tenant_id: 't1' })

    // The handoff itself: Admission requests, the Enrollment BC creates (ACT-22).
    if (u === `/admission-requests/${ADMISSION}/enroll` && method === 'POST') {
      if (opts.enrollForbidden) return denied('admission.enroll')
      return ok(201, { ...admission, status: 'ENROLLED', enrollment_id: ENROLLMENT })
    }
    if (u === `/admission-requests/${ADMISSION}/placement-tests`) return ok(200, PLACEMENT_TESTS)
    if (u === `/placement-tests/${PLACEMENT_TEST}/result`) return ok(200, PLACEMENT_RESULT_ROW)
    if (u === `/placement-results/${PLACEMENT_RESULT}/level-overrides`) return ok(200, opts.overrides ?? [])
    if (u === `/admission-requests/${ADMISSION}`) return ok(200, admission)

    if (u === `/enrollments/${ENROLLMENT}/assign-group` && method === 'POST') {
      return ok(200, { ...ENROLLMENT_ROW, group_id: (body?.group_id as string) ?? GROUP })
    }
    if (u === `/enrollments/${ENROLLMENT}`) return ok(200, ENROLLMENT_ROW)
    if (u === `/finance/enrollments/${ENROLLMENT}/contract`) {
      return opts.contract
        ? ok(200, opts.contract)
        : ok(404, { detail: { code: 'NOT_FOUND', message: 'No contract for this enrollment' } })
    }

    if (u === `/students/${STUDENT}/guardians`) return ok(200, STUDENT_GUARDIANS)
    if (u === `/students/${STUDENT}`) return ok(200, STUDENT_ROW)
    // The paged scan the student search runs; only the first page carries a row.
    if (u.startsWith('/students?')) {
      return ok(200, new URL(u, 'http://x').searchParams.get('offset') === '0' ? [STUDENT_ROW] : [])
    }
    if (u === `/guardians/${GUARDIAN}/students`) {
      const n = opts.guardianStudents ?? 2
      return ok(200, Array.from({ length: n }, (_, i) => ({
        id: `sg-${i}`, school_id: 't1', student_id: i === 0 ? STUDENT : `stu-${i + 9}`,
        guardian_id: GUARDIAN, relationship: 'MOTHER',
      })))
    }
    if (u === `/guardians/${GUARDIAN}`) return ok(200, SARA)
    if (u === `/guardians/${FATHER}`) return ok(200, KARIM)

    if (u === `/groups/${GROUP}/teachers`) return ok(200, opts.groupTeachers ?? [])
    if (u.startsWith('/groups?')) return ok(200, opts.groups ?? [GROUP_ROW])
    if (u.startsWith('/teachers/')) return ok(200, TEACHERS)

    if (u.endsWith('/subjects')) return ok(200, [{ id: SUBJECT, code: 'ENG', name: 'English' }])
    if (u.endsWith('/programs')) return ok(200, [{ id: PROGRAM, code: 'PRG-B1', name: 'General English' }])
    if (u.endsWith('/curricula')) return ok(200, [{ id: CURRICULUM, code: 'CUR-A', name: 'Standard', program_id: PROGRAM }])
    if (u.endsWith('/levels')) {
      return ok(200, [
        { id: LEVEL, code: 'L1', name: 'Beginner 1', curriculum_id: CURRICULUM },
        { id: LEVEL_ALT, code: 'L2', name: 'Beginner 2', curriculum_id: CURRICULUM },
      ])
    }
    return ok(200, [])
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

function renderEnroll(opts: SeedOptions = {}) {
  const calls = seedBackend(opts)
  render(
    <MemoryRouter initialEntries={[`/admissions/${ADMISSION}/enroll`]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/admissions/:admissionId/enroll" element={<AdmissionEnroll />} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return calls
}

/** Wait until the card itself is on screen, not just the shell. */
async function openCard() {
  await waitFor(() => expect(screen.getByRole('button', { name: 'Create Enrollment' })).toBeTruthy())
}

async function enroll() {
  await openCard()
  fireEvent.click(screen.getByRole('button', { name: 'Create Enrollment' }))
  await waitFor(() => expect(screen.getByText('Enrollment created')).toBeTruthy())
}

const writes = (calls: FetchCall[]) =>
  calls.filter((c) => c.method !== 'GET' && !c.url.includes('/auth/'))

const posted = (calls: FetchCall[], url: string) =>
  calls.filter((c) => c.url === url && c.method === 'POST')

/** Everything the operator can read, as one string. */
const pageText = () => document.body.textContent ?? ''

describe('ENROLL STUDENT — the confirmed-admission handoff (ACT-29)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('1 — a confirmed admission enrolls in one action, and the Enrollment BC is what creates', async () => {
    const calls = renderEnroll()
    await openCard()
    fireEvent.click(screen.getByRole('button', { name: 'Create Enrollment' }))
    await waitFor(() => expect(screen.getByText('Enrollment created')).toBeTruthy())
    // One request, to the ADMISSION: the screen never posts /enrollments itself.
    expect(posted(calls, `/admission-requests/${ADMISSION}/enroll`).length).toBe(1)
    expect(posted(calls, '/enrollments').length).toBe(0)
    expect(screen.getByText('ENR-2026-0007')).toBeTruthy()
  })

  it('2 — the existing student is reused, never registered a second time', async () => {
    const calls = renderEnroll({ admission: { ...CONFIRMED, student_id: null } })
    await openCard()
    // Not a registration form: none of the identity fields is offered here.
    expect(screen.queryByLabelText('First name')).toBeNull()
    expect(screen.queryByLabelText('Last name')).toBeNull()
    expect(screen.queryByLabelText('Birth date')).toBeNull()
    // ACT-01 — this is now the EXCEPTIONAL path, so it costs a deliberate click
    // first: a request with no student normally produces its own, and the
    // global search is for an applicant who was already a student. What the
    // test proves is unchanged — the existing record is reused, and nothing is
    // registered a second time.
    fireEvent.click(screen.getByRole('button', { name: 'Link an existing student instead' }))
    fireEvent.change(screen.getByLabelText('Find the student (name, code, phone or email)'), { target: { value: 'Ali' } })
    fireEvent.click(screen.getByRole('button', { name: 'Search students' }))
    await waitFor(() => expect(screen.getByRole('button', { name: 'Use this student' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Use this student' }))
    await waitFor(() => expect(screen.getByText('STU-0001')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Create Enrollment' }))
    await waitFor(() => expect(screen.getByText('Enrollment created')).toBeTruthy())
    expect(posted(calls, `/admission-requests/${ADMISSION}/enroll`)[0].body).toEqual({ student_id: STUDENT })
    expect(calls.filter((c) => c.url.startsWith('/students') && c.method !== 'GET')).toEqual([])
  })

  it('3 — the guardian on the admission is carried as context, in words', async () => {
    const calls = renderEnroll()
    await openCard()
    await waitFor(() => expect(screen.getAllByRole('link', { name: 'Sara Benali' }).length).toBeGreaterThan(0))
    for (const link of screen.getAllByRole('link', { name: 'Sara Benali' })) {
      expect(link.getAttribute('href')).toBe(`/guardians/${GUARDIAN}`)
    }
    expect(screen.getAllByText('0555111222').length).toBeGreaterThan(0)
    // The relationship is a fact in words, and not a rank.
    expect(screen.getByText('Mother')).toBeTruthy()
    expect(screen.getByText('Father')).toBeTruthy()
    expect(screen.queryByText('MOTHER')).toBeNull()
    expect(screen.queryByText('FATHER')).toBeNull()
    expect(pageText()).toMatch(/There is no primary among them/)
    // Enrolling neither creates nor changes a guardian.
    expect(calls.filter((c) => c.url.startsWith('/guardians') && c.method !== 'GET')).toEqual([])
  })

  it('4 — a guardian with one student says one student', async () => {
    renderEnroll({ guardianStudents: 1 })
    await openCard()
    await waitFor(() => expect(screen.getByText(/1 student/)).toBeTruthy())
    expect(pageText()).not.toMatch(/sibling/i)
    expect(pageText()).not.toMatch(/3 students/)
  })

  it('5 — a guardian with several students says how many, and no money follows from it', async () => {
    renderEnroll({ guardianStudents: 4 })
    await openCard()
    await waitFor(() => expect(screen.getByText(/4 students/)).toBeTruthy())
    for (const forbidden of [/sibling/i, /family billing/i, /discount/i, /payer/i, /tuition/i, /price/i]) {
      expect(pageText()).not.toMatch(forbidden)
    }
  })

  it('6 — the Arabic identity survives the handoff untouched', async () => {
    renderEnroll()
    await openCard()
    await waitFor(() => expect(screen.getAllByText('علي بن علي').length).toBeGreaterThan(0))
    for (const node of screen.getAllByText('علي بن علي')) {
      expect(node.getAttribute('lang')).toBe('ar')
      expect(node.getAttribute('dir')).toBe('rtl')
    }
    const guardianAr = screen.getByText('سارة بن علي')
    expect(guardianAr.getAttribute('lang')).toBe('ar')
    expect(guardianAr.getAttribute('dir')).toBe('rtl')
  })

  it('7 — the admission’s academic path prefills and is never re-asked', async () => {
    renderEnroll()
    await openCard()
    await waitFor(() => expect(screen.getAllByText('ENG · English').length).toBeGreaterThan(0))
    expect(screen.getByText('PRG-B1 · General English')).toBeTruthy()
    // The curriculum is derived from the level, not asked for a second time.
    expect(screen.getByText('CUR-A · Standard')).toBeTruthy()
    // R-2.1 — one form for a Level on this screen, and it names the Program the
    // Level belongs to. Here it agrees with the Program shown above it; in the
    // compatible-groups table below it is the only thing that would reveal a
    // group sitting under a different Program.
    expect(screen.getAllByText('General English · Beginner 1 (L1)').length).toBeGreaterThan(0)
    // Read, not re-chosen: the server refuses a divergent path, so no control offers one.
    expect(screen.queryByLabelText('Subject / language')).toBeNull()
    expect(screen.queryByLabelText('Program')).toBeNull()
    expect(screen.queryByLabelText('Curriculum')).toBeNull()
    expect(screen.queryByLabelText('Level')).toBeNull()
    expect(pageText()).toMatch(/Carried over from the admission/)
  })

  it('7b — the curriculum gate opens on the code the backend actually enforces', async () => {
    // PA-01 P0-3: `curricula.view` is a phrase with no grant behind it; the
    // only code `/api/v1/curricula` enforces and `seed_identity_roles.py`
    // assigns is singular. This principal holds exactly that academic family,
    // so the curriculum must be fetched and named rather than reported as a
    // permission the operator does not have.
    const calls = renderEnroll({
      permissions: [
        'admission.view', 'enrollments.create', 'enrollments.view',
        'students.view', 'subjects.view', 'programs.view',
        'curriculum.view', 'levels.view', 'groups.view',
      ],
    })
    await openCard()
    await waitFor(() => expect(screen.getByText('CUR-A · Standard')).toBeTruthy())
    expect(calls.some((c) => c.url.endsWith('/curricula'))).toBe(true)
  })

  it('8 — the placement result is shown as recorded, with no score invented', async () => {
    const calls = renderEnroll()
    await openCard()
    await waitFor(() => expect(screen.getByText('Reads simple sentences aloud with help')).toBeTruthy())
    expect(screen.getByText('Recommended level')).toBeTruthy()
    expect(screen.getByText(/as recommended/)).toBeTruthy()
    // §20.6 — there is no score, band or grade to show, so none is shown.
    for (const invented of [/score/i, /\bband\b/i, /\bgrade\b/i, /\bpoints\b/i]) {
      expect(pageText()).not.toMatch(invented)
    }
    // Nothing is re-run: placement rows are read, never written from here.
    expect(calls.filter((c) => c.url.includes('placement') && c.method !== 'GET')).toEqual([])
  })

  it('9 — a management override is shown beside the recommendation, both kept', async () => {
    renderEnroll({ overrides: [OVERRIDE] })
    await openCard()
    await waitFor(() => expect(screen.getByText(/management override/)).toBeTruthy())
    // The recommendation keeps its own value after an override exists.
    expect(screen.getAllByText('General English · Beginner 1 (L1)').length).toBeGreaterThan(0)
    expect(screen.getByText('General English · Beginner 2 (L2)')).toBeTruthy()
    expect(screen.getByText('Interviewed with the coordinator')).toBeTruthy()
    // The deciding actor is an internal id: attributed as management, never printed.
    expect(pageText()).not.toContain('usr-44')
    // An override is a record, not a command — it does not move the enrollment.
    expect(pageText()).toMatch(/neither moves an\s+enrollment/)
  })

  it('10 — compatible groups are narrowed server-side and read as names', async () => {
    const calls = renderEnroll()
    await openCard()
    await waitFor(() => expect(screen.getByText('GRP-A · Morning A')).toBeTruthy())
    const groupReads = calls.filter((c) => c.url.startsWith('/groups?'))
    expect(groupReads.length).toBeGreaterThan(0)
    const last = groupReads[groupReads.length - 1].url
    expect(last).toContain(`subject_id=${SUBJECT}`)
    expect(last).toContain(`program_id=${PROGRAM}`)
    expect(last).toContain(`level_id=${LEVEL}`)
    // What a group declares, and nothing it does not: a range, not free seats.
    expect(screen.getByText('6–12')).toBeTruthy()
    expect(screen.getByText('Open')).toBeTruthy()
    expect(pageText()).toMatch(/not a live count of free\s+seats/)
  })

  it('11 — a group uuid is never a label', async () => {
    renderEnroll()
    await openCard()
    await waitFor(() => expect(screen.getByText('GRP-A · Morning A')).toBeTruthy())
    expect(pageText()).not.toContain(GROUP)
    fireEvent.click(screen.getByRole('button', { name: 'Use this group' }))
    await waitFor(() => expect(screen.getByRole('link', { name: 'GRP-A · Morning A' })).toBeTruthy())
    // The id lives in the href, where it belongs — never in the text.
    expect(screen.getByRole('link', { name: 'GRP-A · Morning A' }).getAttribute('href')).toBe(`/groups/${GROUP}`)
    expect(pageText()).not.toContain(GROUP)
  })

  it('12 — a teacher is never invented: an unstaffed group says so', async () => {
    renderEnroll()
    await openCard()
    await waitFor(() => expect(screen.getByRole('button', { name: 'Use this group' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Use this group' }))
    await waitFor(() => expect(screen.getByText('No teacher is assigned to this group yet')).toBeTruthy())
  })

  it('12 — a staffed group names the teacher it actually has, and no salary', async () => {
    renderEnroll({ groupTeachers: [ASSIGNMENT] })
    await openCard()
    await waitFor(() => expect(screen.getByRole('button', { name: 'Use this group' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Use this group' }))
    await waitFor(() => expect(screen.getByText(/T-01 · Nadia Cherif \(primary teacher\)/)).toBeTruthy())
    expect(pageText()).not.toContain('PRIMARY')
    expect(pageText()).not.toContain('90000')
    expect(pageText()).toMatch(/never assigned\s+by enrolling/)
  })

  it('13 — enrolling creates no group', async () => {
    const calls = renderEnroll()
    await enroll()
    expect(calls.filter((c) => c.url.startsWith('/groups') && c.method !== 'GET')).toEqual([])
    expect(screen.getByText(/No group yet/)).toBeTruthy()
  })

  it('14 — a chosen group is a second, explicit command, and no teacher is assigned by it', async () => {
    const calls = renderEnroll()
    await openCard()
    await waitFor(() => expect(screen.getByRole('button', { name: 'Use this group' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Use this group' }))
    fireEvent.click(screen.getByRole('button', { name: 'Create Enrollment' }))
    await waitFor(() => expect(screen.getByText('Enrollment created')).toBeTruthy())
    // Its own call, reported on its own line.
    expect(posted(calls, `/enrollments/${ENROLLMENT}/assign-group`).length).toBe(1)
    expect(posted(calls, `/enrollments/${ENROLLMENT}/assign-group`)[0].body).toEqual({ group_id: GROUP })
    expect(screen.getByText('Assigned to GRP-A · Morning A.')).toBeTruthy()
    // The teaching assignment is the Teacher BC's own act, never a side effect.
    expect(posted(calls, `/groups/${GROUP}/teachers`).length).toBe(0)
  })

  it('15 — the enrollment hands off to Finance as a link the operator takes', async () => {
    renderEnroll()
    await enroll()
    const handoff = screen.getByRole('link', { name: 'Hand off to Finance' })
    expect(handoff.getAttribute('href')).toBe(`/finance/contracts/new?enrollment_id=${ENROLLMENT}`)
    expect(pageText()).toMatch(/created no contract, no invoice and no payment/)
  })

  it('15 — an enrollment Finance already priced links to the contract instead', async () => {
    renderEnroll({ contract: { id: 'con-9', school_id: 't1', enrollment_id: ENROLLMENT, currency: 'DZD', status: 'ACTIVE' } })
    await enroll()
    await waitFor(() => expect(screen.getByText(/already exists for this enrollment/)).toBeTruthy())
    expect(screen.getByRole('link', { name: 'Open it' }).getAttribute('href')).toBe('/finance/contracts/con-9')
    expect(screen.queryByRole('link', { name: 'Hand off to Finance' })).toBeNull()
  })

  it('16 — no contract, no invoice and no payment is created by enrolling', async () => {
    const calls = renderEnroll()
    await enroll()
    // The whole write set of an enrollment: the handoff, and nothing else.
    expect(writes(calls).map((c) => c.url)).toEqual([`/admission-requests/${ADMISSION}/enroll`])
    for (const money of ['/finance/contracts', '/finance/invoices', '/finance/refunds', '/payments']) {
      expect(calls.filter((c) => c.url.includes(money) && c.method !== 'GET')).toEqual([])
    }
  })

  it('17 — traceability runs both ways, by name and never by uuid', async () => {
    renderEnroll()
    await openCard()
    // Where it came from.
    expect(screen.getByText(/From the confirmed admission of/)).toBeTruthy()
    expect(screen.getAllByText('Ali Benali').length).toBeGreaterThan(0)
    expect(screen.getByText('Confirmed')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Create Enrollment' }))
    await waitFor(() => expect(screen.getByText('Enrollment created')).toBeTruthy())
    // Where it went. ACT-05 keeps the forward half on the request itself.
    expect(screen.getByRole('link', { name: 'Open the enrollment' }).getAttribute('href'))
      .toBe(`/enrollments?enrollment_id=${ENROLLMENT}`)
    expect(screen.getByRole('link', { name: 'Ali Benali' }).getAttribute('href')).toBe(`/students/${STUDENT}`)
    expect(pageText()).not.toContain(ADMISSION)
    expect(pageText()).not.toContain(ENROLLMENT)
  })

  // 18 — the server rule (403 on an unauthorized action) is asserted in
  // `backend/tests/api/business/`, and so is 19 (tenant isolation): neither can
  // be proved from the client. What the client owes is the other half — an
  // action it cannot authorize is not offered, and nothing is sent in its place.
  it('18 — without admission.enroll the action is not offered and nothing is sent', async () => {
    const calls = renderEnroll({ permissions: FULL.filter((p) => p !== 'admission.enroll') })
    // REPAIR-03: the reason beside the disabled button is operator language.
    await waitFor(() => expect(
      screen.getByText("You don't have permission to enroll a student from an admission."),
    ).toBeTruthy())
    expect(pageText()).not.toContain('admission.enroll')
    const cta = screen.getByRole('button', { name: 'Create Enrollment' }) as HTMLButtonElement
    expect(cta.disabled).toBe(true)
    fireEvent.click(cta)
    expect(writes(calls)).toEqual([])
  })

  it('18 — the server’s second claim on this path is named before the click', async () => {
    renderEnroll({ permissions: FULL.filter((p) => p !== 'enrollments.create') })
    await waitFor(() => expect(
      screen.getByText(
        'Creating the enrollment is part of this action.'
        + " You don't have permission to enroll students.",
      ),
    ).toBeTruthy())
    expect(pageText()).not.toContain('enrollments.create')
    expect((screen.getByRole('button', { name: 'Create Enrollment' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it('18 — a refusal from the server is reported, and nothing is claimed to have happened', async () => {
    renderEnroll({ enrollForbidden: true })
    await openCard()
    fireEvent.click(screen.getByRole('button', { name: 'Create Enrollment' }))
    // The fixture returns the wire body verbatim ("Missing permission:
    // admission.enroll"). REPAIR-03 rewrites it once, in the API client, so the
    // 403 arrives on screen as a sentence — the status handling is untouched.
    await waitFor(() => expect(
      screen.getByText(
        /You don't have permission to enroll a student from an admission\. Contact a School Admin if you need access\./,
      ),
    ).toBeTruthy())
    expect(pageText()).not.toContain('admission.enroll')
    expect(screen.queryByText('Enrollment created')).toBeNull()
  })

  it('20 — every status reads as words, before and after the handoff', async () => {
    renderEnroll()
    await openCard()
    await waitFor(() => expect(screen.getByText('GRP-A · Morning A')).toBeTruthy())
    const tokens = /\b(NEW|CONFIRMED|ENROLLED|PENDING|ACTIVE|CANCELLED|DECLINED|DEFERRED|WAITING_PLACEMENT|WAITING_PAYMENT|OPEN|PLANNING|ARCHIVED|COMPLETED)\b/
    expect(pageText()).not.toMatch(tokens)
    expect(screen.getByText('Confirmed')).toBeTruthy()
    expect(screen.getByText('Active')).toBeTruthy()
    expect(screen.getByText('Open')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Create Enrollment' }))
    await waitFor(() => expect(screen.getByText('Enrollment created')).toBeTruthy())
    expect(screen.getByText('Pending')).toBeTruthy()
    expect(pageText()).not.toMatch(tokens)
  })

  it('20 — an unconfirmed admission says so in words and offers no enrollment', async () => {
    const calls = renderEnroll({ admission: { ...CONFIRMED, status: 'NEW' } })
    await waitFor(() => expect(screen.getByText('Not confirmed yet')).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Create Enrollment' })).toBeNull()
    expect(pageText()).not.toMatch(/\bNEW\b/)
    expect(writes(calls)).toEqual([])
  })

  it('20 — an already-enrolled admission is terminal, and links rather than repeats', async () => {
    const calls = renderEnroll({ admission: { ...CONFIRMED, status: 'ENROLLED', enrollment_id: ENROLLMENT } })
    await waitFor(() => expect(screen.getByText('Already enrolled')).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Create Enrollment' })).toBeNull()
    expect(screen.getByRole('link', { name: 'Open the enrollment' }).getAttribute('href'))
      .toBe(`/enrollments?enrollment_id=${ENROLLMENT}`)
    expect(pageText()).toMatch(/there is no second enrollment from the same admission/)
    expect(writes(calls)).toEqual([])
  })
})

// ---------------------------------------------------------------------------
// PILOT-HARDENING-F1 — the group-less outcome, with the way forward named.
//
// This card already said "No group yet"; what it did not do was say where the
// group gets assigned. It pointed at "the group screens", which is not where
// Assign group lives. The guidance here comes from the same helper
// EnrollmentForm uses, so one business condition is explained one way.
// ---------------------------------------------------------------------------
describe('ENROLL STUDENT — next step after a group-less creation (PILOT-HARDENING-F1)', () => {
  beforeEach(() => vi.restoreAllMocks())

  const NEXT_STEP = 'Assign group / continue enrollment'

  it('F1-4 — the group-less outcome provides the authorized navigation', async () => {
    renderEnroll()
    await enroll()
    // The plain statement that there is no group survives — it is the thing that
    // must never be lost, or a group-less enrollment reads as a grouped one.
    await waitFor(() => expect(screen.getByText(/No group yet/)).toBeTruthy())
    const link = screen.getByRole('link', { name: NEXT_STEP })
    expect(link.getAttribute('href')).toBe(`/students/${STUDENT}?tab=enrollments`)
    // And the misleading destination is gone.
    expect(pageText()).not.toMatch(/assign one from the group screens/)
  })

  it('F1-5 — a chosen group keeps the existing outcome, with no next-step guidance', async () => {
    const calls = renderEnroll()
    await openCard()
    fireEvent.click(screen.getByRole('button', { name: 'Use this group' }))
    fireEvent.click(screen.getByRole('button', { name: 'Create Enrollment' }))
    await waitFor(() => expect(screen.getByText('Enrollment created')).toBeTruthy())
    // Unchanged: its own sentence, its own single explicit command.
    expect(screen.getByText(/Assigned to/)).toBeTruthy()
    expect(posted(calls, `/enrollments/${ENROLLMENT}/assign-group`).length).toBe(1)
    // Nothing to guide, so nothing is offered.
    expect(screen.queryByText(/No group yet/)).toBeNull()
    expect(screen.queryByRole('link', { name: NEXT_STEP })).toBeNull()
  })

  it('F1-6 — without enrollments.update the outcome promises no assignment', async () => {
    renderEnroll({ permissions: FULL.filter((p) => p !== 'enrollments.update') })
    await enroll()
    await waitFor(() => expect(screen.getByText(/No group yet/)).toBeTruthy())
    // No control that looks like it would work, and the gap is named instead.
    expect(screen.queryByRole('link', { name: NEXT_STEP })).toBeNull()
    expect(pageText()).toMatch(/You don't have permission to update enrollments/)
  })

  it('F1-7 — with enrollments.update the same outcome is actionable', async () => {
    // FULL carries enrollments.update, so this is the contrast with the case above.
    renderEnroll()
    await enroll()
    await waitFor(() => expect(screen.getByRole('link', { name: NEXT_STEP })).toBeTruthy())
    expect(pageText()).not.toMatch(/You don't have permission to update enrollments/)
  })

  it('F1-8/9 — the guidance assigns no group and activates no enrollment', async () => {
    const calls = renderEnroll()
    await enroll()
    await waitFor(() => expect(screen.getByText(/No group yet/)).toBeTruthy())
    // The handoff is the only write: guidance is navigation, not an action.
    expect(writes(calls).map((c) => c.url)).toEqual([`/admission-requests/${ADMISSION}/enroll`])
    expect(calls.some((c) => c.url.includes('assign-group'))).toBe(false)
    expect(calls.some((c) => c.url.includes('transfer-group'))).toBe(false)
    expect(calls.some((c) => c.url.includes('activate'))).toBe(false)
    expect(calls.filter((c) => c.url.startsWith('/groups') && c.method !== 'GET')).toEqual([])
  })
})







