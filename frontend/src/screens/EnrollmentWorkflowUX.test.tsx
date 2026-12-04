import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { useState } from 'react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import AdmissionEnroll from './AdmissionEnroll'
import AdmissionDetail from './AdmissionDetail'
import StudentDetail from './StudentDetail'
import EnrollmentForm from './EnrollmentForm'
import GuardianPicker from '../components/GuardianPicker'
import type { AdmissionStatusValue, Guardian } from '../api/client'

// REPAIR-04 — ENROLLMENT + GUARDIAN OPERATOR WORKFLOW UX.
//
// The nine cases the repair brief mandates, each rendered through the real
// screen rather than through the helper: an admission with no student record, an
// admission that can be enrolled, an admission that cannot, a linked guardian, no
// linked guardian, an empty guardian lookup, a refusal, an unreachable backend,
// and an empty enrollment list in Student 360.
//
// Every case asserts the same four things in its own terms — the operator is
// told where the record stands, why the next thing is unavailable, what to do
// about it, and nothing that the system cannot actually do. The negative
// assertions matter as much as the positive ones: the sentences this repair
// removed were removed because they named actions the server refuses, and a test
// that only checks the new wording would not notice them coming back.

const ADMISSION = 'adm-7'
const STUDENT = 'stu-1'
const GUARDIAN_ID = 'gua-1'
const SUBJECT = 'sub-1'
const PROGRAM = 'prg-1'
const LEVEL = 'lvl-1'

const ENROLL_PERMS = [
  'admission.view', 'admission.enroll', 'admission.decide', 'admission.create', 'admission.cancel',
  'enrollments.create', 'enrollments.view', 'students.view', 'students.create', 'students.update',
  'subjects.view', 'programs.view', 'curriculum.view', 'levels.view', 'groups.view', 'teachers.view',
]

const ADMISSION_ROW = {
  id: ADMISSION, school_id: 't1',
  first_name: 'Ali', last_name: 'Benali', first_name_ar: 'علي', last_name_ar: 'بن علي',
  subject_id: SUBJECT, program_id: PROGRAM, level_id: LEVEL,
  status: 'CONFIRMED' as AdmissionStatusValue,
  student_id: STUDENT, guardian_id: GUARDIAN_ID,
  guardian_name: 'Sara Benali', guardian_phone: '0555111222',
}

const STUDENT_ROW = {
  id: STUDENT, school_id: 't1', student_code: 'STU-0001',
  first_name: 'Ali', last_name: 'Benali', status: 'ACTIVE',
}

const SARA: Guardian = {
  id: GUARDIAN_ID, school_id: 't1', full_name: 'Sara Benali',
  full_name_ar: 'سارة بن علي', phone: '0555111222',
}

const STUDENT_GUARDIANS = [
  { id: 'sg-1', school_id: 't1', student_id: STUDENT, guardian_id: GUARDIAN_ID, relationship: 'MOTHER', guardian: SARA },
]

interface FetchCall { url: string; method: string; body?: Record<string, unknown> }

interface SeedOptions {
  permissions?: string[]
  admission?: Record<string, unknown>
  /** Guardian links on the STUDENT — where a guardian actually attaches. */
  guardianLinks?: Array<Record<string, unknown>>
  enrollments?: Array<Record<string, unknown>>
  guardianResults?: Guardian[]
  /** Every read answers 0/NETWORK, as `client.ts` reports an unreachable API. */
  offline?: boolean
  /** The admission read answers 403 with the sentence REPAIR-03 produces. */
  denyAdmissionRead?: boolean
  /** How the guardian search answers, when the test is about the answer. */
  failGuardianSearch?: { status: number; code: string; message: string }
  failSiblings?: boolean
  /** How the enroll POST answers, when the test is about the answer. */
  enrollFailure?: { status: number; code: string; message: string }
  /** ACT-01 — how the student-materialization POST answers. Its success case is
   *  always the same shape (the request, now carrying its student), so only the
   *  refusal needs seeding. */
  materializeFailure?: { status: number; code: string; message: string }
  /** The enroll POST alone loses the network; every read has already landed. */
  offlineEnroll?: boolean
  /** Admission rows answered for `?student_id=` — the Student 360 history. */
  studentAdmissions?: Array<Record<string, unknown>>
  /** How `/subjects` answers, for the reference-list read `EnrollmentForm` needs. */
  failReferenceLists?: { status: number; code: string; message: string }
}

/** Everything the operator can read, as one string. */
const pageText = () => document.body.textContent ?? ''

/** The writes that reached the wire. `[]` is the anti-regression assertion: this
 *  repair changed sentences, and a sentence does not POST. */
const writes = (calls: FetchCall[]) =>
  calls.filter((c) => c.method !== 'GET' && !c.url.includes('/auth/'))

function seedBackend(opts: SeedOptions = {}): FetchCall[] {
  const calls: FetchCall[] = []
  const permissions = opts.permissions ?? ENROLL_PERMS
  const admission = opts.admission ?? ADMISSION_ROW
  const guardianLinks = opts.guardianLinks ?? STUDENT_GUARDIANS

  const ok = (status: number, data: unknown) =>
    ({ ok: status < 400, status, json: async () => data }) as Response
  const fail = (status: number, code: string, message: string) =>
    ({ ok: false, status, json: async () => ({ detail: { code, message } }) }) as Response

  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    const method = (init?.method ?? 'GET').toUpperCase()
    const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : undefined
    calls.push({ url: u, method, body })

    if (u.endsWith('/auth/login')) return ok(200, { access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) {
      return ok(200, { user_id: 'u1', username: 'admin', roles: ['School Admin'], permissions, tenant_id: 't1' })
    }
    // §7 D — the identity calls land, and then the network is gone. `client.ts`
    // turns a thrown fetch into `{status: 0, code: 'NETWORK'}`, which is what the
    // screens read: nothing about this case is inferred from message text.
    if (opts.offline) throw new TypeError('Failed to fetch')

    if (u.startsWith('/guardians') && method === 'GET' && !u.includes('/students')) {
      if (opts.failGuardianSearch) {
        const f = opts.failGuardianSearch
        return fail(f.status, f.code, f.message)
      }
      if (u === `/guardians/${GUARDIAN_ID}`) return ok(200, SARA)
      return ok(200, opts.guardianResults ?? [SARA])
    }
    if (u === `/guardians/${GUARDIAN_ID}/students`) return ok(200, guardianLinks)
    if (u.startsWith('/students/') && u.endsWith('/siblings')) {
      return opts.failSiblings ? fail(500, 'ERROR', 'Sibling join failed') : ok(200, [])
    }
    if (u.startsWith('/students/') && u.endsWith('/guardians') && method === 'GET') {
      return ok(200, guardianLinks)
    }
    if (u === `/admission-requests/${ADMISSION}/enroll` && method === 'POST') {
      if (opts.offlineEnroll) throw new TypeError('Failed to fetch')
      if (opts.enrollFailure) {
        return fail(opts.enrollFailure.status, opts.enrollFailure.code, opts.enrollFailure.message)
      }
      return ok(201, { ...admission, status: 'ENROLLED', enrollment_id: 'enr-1' })
    }
    // ACT-01 — the admission produces its own student. Ahead of the
    // `/admission-requests` catch-all below, which answers GETs to the list.
    if (u === `/admission-requests/${ADMISSION}/student` && method === 'POST') {
      if (opts.materializeFailure) {
        const f = opts.materializeFailure
        return fail(f.status, f.code, f.message)
      }
      return ok(201, { ...admission, student_id: STUDENT, missing_intake_data: [] })
    }
    if (u === `/admission-requests/${ADMISSION}`) {
      return opts.denyAdmissionRead
        ? fail(403, 'FORBIDDEN', 'Missing permission: admission.view')
        : ok(200, admission)
    }
    if (u.startsWith('/admission-requests')) return ok(200, opts.studentAdmissions ?? [])
    if (u.startsWith('/students?')) {
      return ok(200, new URL(u, 'http://x').searchParams.get('offset') === '0' ? [STUDENT_ROW] : [])
    }
    if (u.startsWith(`/students/${STUDENT}`)) return ok(200, STUDENT_ROW)
    if (u.startsWith('/enrollments?')) return ok(200, opts.enrollments ?? [])
    if (u.endsWith('/subjects')) {
      return opts.failReferenceLists
        ? fail(opts.failReferenceLists.status, opts.failReferenceLists.code, opts.failReferenceLists.message)
        : ok(200, [{ id: SUBJECT, code: 'ENG', name: 'English' }])
    }
    if (u.endsWith('/programs')) return ok(200, [{ id: PROGRAM, code: 'PRG-B1', name: 'General English' }])
    if (u.endsWith('/levels')) return ok(200, [{ id: LEVEL, code: 'L1', name: 'Beginner 1' }])
    return ok(200, [])
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return calls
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

async function renderScreen(entry: string, path: string, element: React.ReactNode, opts: SeedOptions = {}) {
  const calls = seedBackend(opts)
  render(
    <MemoryRouter initialEntries={[entry]}>
      <AuthProvider>
        <Harness>
          <Routes><Route path={path} element={element} /></Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  await waitFor(() => expect(screen.getByTestId('authed')).toBeTruthy())
  return calls
}

const renderEnroll = (opts: SeedOptions = {}) =>
  renderScreen(`/admissions/${ADMISSION}/enroll`, '/admissions/:admissionId/enroll', <AdmissionEnroll />, opts)

const renderDetail = (opts: SeedOptions = {}) =>
  renderScreen(`/admissions/${ADMISSION}`, '/admissions/:admissionId', <AdmissionDetail />, opts)

const render360 = (opts: SeedOptions = {}, tab = '') =>
  renderScreen(`/students/${STUDENT}${tab}`, '/students/:studentId', <StudentDetail />, opts)

/** The other enrollment entry point: `+ Enroll Student` from the student, not from an
 *  admission. Same command underneath, its own screen and its own reads. */
const renderEnrollForm = (opts: SeedOptions = {}) =>
  renderScreen(`/students/${STUDENT}/enroll`, '/students/:studentId/enroll', <EnrollmentForm />, opts)

/** The picker is controlled, exactly as both of its call sites mount it. */
function PickerHost({ allowRegister }: { allowRegister?: boolean }) {
  const [selected, setSelected] = useState<Guardian | null>(null)
  return (
    <GuardianPicker
      selected={selected}
      onSelect={setSelected}
      {...(allowRegister === undefined ? {} : { allowRegister })}
    />
  )
}

async function renderPicker(opts: SeedOptions & { allowRegister?: boolean } = {}) {
  const calls = seedBackend(opts)
  render(
    <MemoryRouter initialEntries={['/']}>
      <AuthProvider>
        <Harness><PickerHost allowRegister={opts.allowRegister} /></Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  await waitFor(() => expect(screen.getByTestId('authed')).toBeTruthy())
  return calls
}

async function searchGuardians(term: string) {
  fireEvent.change(await screen.findByLabelText('Guardian search'), { target: { value: term } })
  fireEvent.click(screen.getByRole('button', { name: 'Search guardians' }))
}

// ---------------------------------------------------------------------------
// §10.1 / §10.2 — the student record, present and absent.
// ---------------------------------------------------------------------------

describe('REPAIR-04 §10.1 — an admission with no student record', () => {
  beforeEach(() => vi.restoreAllMocks())

  // ACT-01 changed what "no student record" MEANS on this card, and these three
  // cases were rewritten to the new meaning rather than patched around it.
  // REPAIR-04's four-part contract is intact — state, why, next action, and no
  // claim about anything the system cannot do — but the next action is no longer
  // "go and find this person among every student on file". Admission is the
  // single intake, so the student is created FROM this request, right here.
  it('says what is missing and what the operator does, not what the record lacks', async () => {
    const calls = await renderEnroll({ admission: { ...ADMISSION_ROW, student_id: null } })
    await waitFor(() => expect(screen.getByRole('button', { name: 'Create Enrollment' })).toBeTruthy())

    // The sentences the audit quoted, in every shape they were written in.
    expect(pageText()).not.toMatch(/has no student record/i)
    expect(pageText()).not.toMatch(/Enrollment cannot proceed/i)
    expect(pageText()).not.toMatch(/student_id|student record is missing/i)

    // [Current state] [Why] [Next action] — and the next action is a control on
    // this card, not a hunt through the Students dataset.
    expect(screen.getByTestId('student-not-materialized')).toBeTruthy()
    expect(pageText()).toContain('This admission has not produced its student yet.')
    expect(screen.getByRole('button', { name: 'Create the student' })).toBeTruthy()
    // The search still exists, because a pre-existing student is a real case —
    // but it is behind a click and labelled as the exception, never the path.
    expect(screen.queryByLabelText('Find the student (name, code, phone or email)')).toBeNull()
    expect(screen.getByRole('button', { name: 'Link an existing student instead' })).toBeTruthy()
    expect(pageText()).toContain('Exceptional — only for an applicant who was already registered')

    // The action stays offered and stays refused, and nothing was written.
    expect((screen.getByRole('button', { name: 'Create Enrollment' }) as HTMLButtonElement).disabled).toBe(true)
    expect(pageText()).toContain('Before enrolling, create the student from this admission in the Student section above.')
    expect(writes(calls)).toEqual([])
  })

  it('does not point at a page the operator cannot open', async () => {
    // No `students.create`: materializing the student is not theirs to do, so it
    // is not offered — and the Students page is not named either, because
    // sending someone to a second registration form was the thing ACT-01 ended.
    await renderEnroll({
      admission: { ...ADMISSION_ROW, student_id: null },
      permissions: ENROLL_PERMS.filter((p) => p !== 'students.create'),
    })
    await waitFor(() => expect(screen.getByTestId('student-not-materialized')).toBeTruthy())
    expect(pageText()).not.toMatch(/Students page/)
    expect(screen.queryByRole('button', { name: 'Create the student' })).toBeNull()
    expect(pageText()).toContain('have someone with admission and student access create the student from this admission')
  })

  it('asks nobody to search when the search itself is not available', async () => {
    // No `students.view`. REPAIR-04 sent this role to a colleague, because the
    // search was the only way to a student. ACT-01 gives the card a second way
    // that needs neither claim: materialization goes through Admission and the
    // Student BC, so it still works — and the search simply does not render.
    const calls = await renderEnroll({
      admission: { ...ADMISSION_ROW, student_id: null },
      permissions: ENROLL_PERMS.filter((p) => p !== 'students.view'),
    })
    await waitFor(() => expect(screen.getByTestId('student-not-materialized')).toBeTruthy())
    expect(pageText()).not.toMatch(/Search for the student below/)
    expect(pageText()).not.toMatch(/Students page/)
    expect(screen.queryByRole('button', { name: 'Link an existing student instead' })).toBeNull()
    expect(screen.getByRole('button', { name: 'Create the student' })).toBeTruthy()
    expect(writes(calls)).toEqual([])
  })
})

// ---------------------------------------------------------------------------
// ACT-01 — ADMISSION IS THE SINGLE STUDENT INTAKE
//
// OWNER DECISION 3's completion path, on the screen where an operator meets it:
// "CONFIRMED -> required data missing -> operator supplies missing data ->
// Student materialization -> Enrollment". Every assertion here is about the
// operator supplying and nothing being assumed.
// ---------------------------------------------------------------------------

/** A request CONFIRMED before ACT-01 existed: no student, and the intake it
 *  never captured. `missing_intake_data` is the server's own derivation, read
 *  here rather than recomputed — a screen that worked it out locally would be
 *  free to get it wrong in the direction that invents a value. */
const LEGACY_ROW = {
  ...ADMISSION_ROW,
  student_id: null,
  gender: null,
  guardian_relationship: null,
  missing_intake_data: ['gender', 'guardian_relationship'],
}

describe('ACT-01 — a confirmed admission from before the intake existed', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('names exactly what is missing, and fabricates none of it', async () => {
    await renderEnroll({ admission: LEGACY_ROW })
    const missing = await screen.findByTestId('missing-intake-data')
    expect(missing.textContent).toContain('the student’s gender')
    expect(missing.textContent).toContain('the guardian’s relationship to the applicant')
    expect(missing.textContent).toContain('Nothing has been filled in on your behalf')
    // The record was not quietly repaired on the way in: it is still CONFIRMED
    // and still without a student, and the card opened by reading it.
    expect(pageText()).toMatch(/Confirmed/)
    expect(screen.getByTestId('student-not-materialized')).toBeTruthy()
  })

  it('opens both answers on their empty placeholder — no preselection', async () => {
    await renderEnroll({ admission: LEGACY_ROW })
    const gender = (await screen.findByLabelText(/^Gender/)) as HTMLSelectElement
    const relationship = screen.getByLabelText(/^Guardian relationship/) as HTMLSelectElement
    expect(gender.value).toBe('')
    expect(relationship.value).toBe('')
    // Two labels and three, as ratified — no "unknown", no "other" standing in
    // for an unanswered question.
    expect(Array.from(gender.options).map((o) => o.value)).toEqual(['', 'MALE', 'FEMALE'])
    expect(Array.from(relationship.options).map((o) => o.value)).toEqual(['', 'FATHER', 'MOTHER', 'OTHER'])
  })

  it('refuses an unanswered gender rather than assuming MALE', async () => {
    const calls = await renderEnroll({ admission: LEGACY_ROW })
    await screen.findByLabelText(/^Gender/)
    fireEvent.change(screen.getByLabelText(/^Guardian relationship/), { target: { value: 'MOTHER' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create the student' }))
    await waitFor(() => expect(pageText()).toMatch(/Select the student’s gender/))
    // The whole guarantee: no student was asked for, so nothing could default.
    expect(writes(calls)).toEqual([])
    expect(calls.filter((c) => c.url === `/admission-requests/${ADMISSION}/student`)).toEqual([])
  })

  it('refuses an unanswered relationship when a guardian is referenced', async () => {
    const calls = await renderEnroll({ admission: LEGACY_ROW })
    await screen.findByLabelText(/^Gender/)
    fireEvent.change(screen.getByLabelText(/^Gender/), { target: { value: 'MALE' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create the student' }))
    await waitFor(() => expect(pageText()).toMatch(/Select how this guardian is related/))
    expect(writes(calls)).toEqual([])
  })

  it('sends exactly the two answers, to the admission, and never to /students', async () => {
    const calls = await renderEnroll({ admission: LEGACY_ROW })
    await screen.findByLabelText(/^Gender/)
    fireEvent.change(screen.getByLabelText(/^Gender/), { target: { value: 'FEMALE' } })
    fireEvent.change(screen.getByLabelText(/^Guardian relationship/), { target: { value: 'MOTHER' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create the student' }))

    await waitFor(() => expect(writes(calls)).toHaveLength(1))
    const post = writes(calls)[0]
    // One POST, to the ADMISSION. This screen holds no student form and writes
    // no `students` row of its own — the Student BC creates, through Admission.
    expect(post.url).toBe(`/admission-requests/${ADMISSION}/student`)
    expect(post.body).toEqual({ gender: 'FEMALE', guardian_relationship: 'MOTHER' })
    expect(calls.filter((c) => c.url.startsWith('/students') && c.method === 'POST')).toEqual([])
  })

  it('after materialization the student is a fact, and the search is gone', async () => {
    const calls = await renderEnroll({ admission: LEGACY_ROW })
    await screen.findByLabelText(/^Gender/)
    fireEvent.change(screen.getByLabelText(/^Gender/), { target: { value: 'FEMALE' } })
    fireEvent.change(screen.getByLabelText(/^Guardian relationship/), { target: { value: 'MOTHER' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create the student' }))

    // The section stops being a form: the request now carries its student, so
    // the card reads it like any other admission and the CTA unblocks.
    await waitFor(() => expect(screen.queryByTestId('materialize-student')).toBeNull())
    expect(screen.queryByTestId('missing-intake-data')).toBeNull()
    expect(screen.queryByTestId('student-not-materialized')).toBeNull()
    expect(screen.getByText('Student code')).toBeTruthy()
    const cta = screen.getByRole('button', { name: 'Create Enrollment' }) as HTMLButtonElement
    await waitFor(() => expect(cta.disabled).toBe(false))
    expect(pageText()).not.toMatch(/Before enrolling/)

    // And the enrollment that follows is for THAT student — no id to send, so
    // none is sent, which is how the card proves it is not re-picking someone.
    fireEvent.click(cta)
    await waitFor(() => expect(writes(calls).length).toBe(2))
    expect(writes(calls)[1].url).toBe(`/admission-requests/${ADMISSION}/enroll`)
    expect(writes(calls)[1].body ?? {}).not.toHaveProperty('student_id')
  })

  it('reports the server’s own missing-data refusal instead of retrying blind', async () => {
    // A 400 here is OWNER DECISION 3 arriving from the backend: the request is
    // still short of something this card cannot see. Both answers are filled so
    // the client-side guard passes and the refusal really is the server's — the
    // card prints it, keeps the form standing, and posts nothing further.
    const calls = await renderEnroll({
      admission: LEGACY_ROW,
      materializeFailure: {
        status: 400,
        code: 'VALIDATION',
        message: 'This admission request cannot materialize a student yet: gender must be supplied. Nothing is assumed on your behalf.',
      },
    })
    await screen.findByLabelText(/^Gender/)
    fireEvent.change(screen.getByLabelText(/^Gender/), { target: { value: 'FEMALE' } })
    fireEvent.change(screen.getByLabelText(/^Guardian relationship/), { target: { value: 'MOTHER' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create the student' }))
    await waitFor(() => expect(pageText()).toContain('Nothing is assumed on your behalf.'))
    expect(writes(calls).filter((c) => c.url === `/admission-requests/${ADMISSION}/student`)).toHaveLength(1)
    // Still a form, still unanswered: the refusal did not clear what was typed
    // and did not quietly mark the student as created.
    expect(screen.queryByTestId('materialize-student')).toBeTruthy()
    expect(screen.queryByTestId('student-not-materialized')).toBeTruthy()
  })
})

describe('REPAIR-04 §10.2 — an admission with a student record and the action available', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('offers the enrollment, explains what it will do, and blocks nothing', async () => {
    await renderEnroll()
    const cta = await waitFor(() => screen.getByRole('button', { name: 'Create Enrollment' }) as HTMLButtonElement)
    expect(cta.disabled).toBe(false)
    // No blocker sentence in place of the description of what the button does.
    expect(pageText()).not.toMatch(/Before enrolling|don't have permission/)
    expect(pageText()).toMatch(/Creates the enrollment for Ali Benali/)
    expect(pageText()).toContain('No invoice and no payment are created.')
  })

  it('keeps the request exactly as it was — one enroll call, and nothing else written', async () => {
    const calls = await renderEnroll()
    await waitFor(() => expect(screen.getByRole('button', { name: 'Create Enrollment' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Create Enrollment' }))
    await waitFor(() => expect(writes(calls).length).toBe(1))
    expect(writes(calls)[0].url).toBe(`/admission-requests/${ADMISSION}/enroll`)
    // No student POST, no guardian POST: this repair added no record creation.
    expect(writes(calls).filter((c) => c.url.startsWith('/students') || c.url.startsWith('/guardians'))).toEqual([])
  })
})

// ---------------------------------------------------------------------------
// §10.3 — enrollment unavailable, for a reason the workflow already had.
// ---------------------------------------------------------------------------

describe('REPAIR-04 §10.3 — enrollment unavailable from the current state', () => {
  beforeEach(() => vi.restoreAllMocks())

  const UNAVAILABLE: Array<{ status: AdmissionStatusValue; heading: string; why: RegExp; next: RegExp | null }> = [
    { status: 'NEW', heading: 'Not confirmed yet', why: /This request is new request\./, next: /Confirm the request on the admission page/ },
    { status: 'WAITING', heading: 'Not confirmed yet', why: /waiting for follow-up/, next: /Confirm the request on the admission page/ },
    { status: 'CONTACTED', heading: 'Not confirmed yet', why: /contacted/, next: /Confirm the request on the admission page/ },
    { status: 'CONTACT_SCHEDULED', heading: 'Not confirmed yet', why: /A call is scheduled for this request and has not been logged yet/, next: /Log what happened on the call/ },
    { status: 'DEFERRED', heading: 'Not confirmed yet', why: /while it is set aside/, next: /back to the follow-up queue/ },
    { status: 'DECLINED', heading: 'Enrollment unavailable', why: /is declined and is closed/, next: /recorded as a new admission request/ },
    { status: 'CANCELLED', heading: 'Enrollment unavailable', why: /is cancelled and is closed/, next: /recorded as a new admission request/ },
  ]

  it.each(UNAVAILABLE)('$status — states it, explains it, and offers only what exists', async ({ status, heading, why, next }) => {
    const calls = await renderEnroll({ admission: { ...ADMISSION_ROW, status } })
    await waitFor(() => expect(screen.getByRole('heading', { name: heading })).toBeTruthy())
    expect(pageText()).toMatch(why)
    if (next) expect(pageText()).toMatch(next)

    // The action is not offered, and nothing was sent in its place.
    expect(screen.queryByRole('button', { name: 'Create Enrollment' })).toBeNull()
    expect(writes(calls)).toEqual([])
    // No token, no citation, no permission code reaches the desk.
    expect(pageText()).not.toContain(status)
    expect(pageText()).not.toMatch(/ADR-033|§19|admission\.\w+/)
  })

  it('never tells the four non-confirmable states to confirm the request', async () => {
    // The defect this repair was opened for: "confirm it first" was printed for
    // every non-confirmed state, including the four §19.4 gives no such edge.
    for (const status of ['CONTACT_SCHEDULED', 'DEFERRED', 'DECLINED', 'CANCELLED'] as AdmissionStatusValue[]) {
      document.body.innerHTML = ''
      await renderEnroll({ admission: { ...ADMISSION_ROW, status } })
      await waitFor(() => expect(screen.getAllByRole('heading').length).toBeGreaterThan(0))
      expect(pageText()).not.toMatch(/Confirm the request on the admission page/)
      expect(pageText()).not.toMatch(/confirm it first|Enrolling becomes available once the request is confirmed/)
    }
  })

  it('holds the state and the reason when the operator cannot act on them', async () => {
    // No `admission.decide`: the reason still prints, the instruction does not.
    await renderEnroll({
      admission: { ...ADMISSION_ROW, status: 'NEW' },
      permissions: ENROLL_PERMS.filter((p) => p !== 'admission.decide'),
    })
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Not confirmed yet' })).toBeTruthy())
    expect(pageText()).toMatch(/Enrolling becomes available once the request is confirmed\./)
    expect(pageText()).not.toMatch(/Confirm the request on the admission page/)
    expect(screen.getByRole('link', { name: 'Back to the admission' })).toBeTruthy()
  })

  it('says an enrolled request is done, and does not offer a second enrollment', async () => {
    const calls = await renderEnroll({ admission: { ...ADMISSION_ROW, status: 'ENROLLED', enrollment_id: 'enr-1' } })
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Already enrolled' })).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Create Enrollment' })).toBeNull()
    expect(writes(calls)).toEqual([])
  })
})

// ---------------------------------------------------------------------------
// §7 / §10.7 / §10.8 — five kinds of failure, told apart on the screen.
// ---------------------------------------------------------------------------

describe('REPAIR-04 §10.7 — the operator is not allowed to do this', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('names the refusal in REPAIR-03\'s words, once, and still shows the record', async () => {
    const calls = await renderEnroll({ permissions: ENROLL_PERMS.filter((p) => p !== 'admission.enroll') })
    await waitFor(() => expect(screen.getByRole('button', { name: 'Create Enrollment' })).toBeTruthy())
    // The record is still readable — a refusal on one action is not a blank page.
    expect(screen.getAllByText(/Ali Benali/).length).toBeGreaterThan(0)
    expect(pageText()).toContain("You don't have permission to enroll a student from an admission.")
    // REPAIR-03 owns this sentence; REPAIR-04 does not restate it in its own.
    expect(pageText()).not.toMatch(/admission\.enroll/)
    expect(pageText()).not.toMatch(/did not go through/)
    expect((screen.getByRole('button', { name: 'Create Enrollment' }) as HTMLButtonElement).disabled).toBe(true)
    expect(writes(calls)).toEqual([])
  })

  it('separates the two claims this one action needs', async () => {
    await renderEnroll({ permissions: ENROLL_PERMS.filter((p) => p !== 'enrollments.create') })
    await waitFor(() => expect(screen.getByRole('button', { name: 'Create Enrollment' })).toBeTruthy())
    // Enrolling from an admission also creates an enrollment; the operator is
    // told which half is missing rather than being told "no".
    expect(screen.getByText(
      'Creating the enrollment is part of this action.'
      + " You don't have permission to enroll students.",
    )).toBeTruthy()
  })

  it('reports a refused read as a refusal, not as an empty or broken page', async () => {
    await renderEnroll({ denyAdmissionRead: true })
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    expect(screen.getByRole('alert').textContent).toContain("You don't have permission to view admissions.")
    // Not "we couldn't load it" — that is the network case, and this is not it.
    expect(pageText()).not.toMatch(/Check the connection/)
    expect(pageText()).not.toMatch(/Missing permission/)
  })

  it('reports a refusal the server raised on the action itself', async () => {
    await renderEnroll({
      enrollFailure: { status: 403, code: 'FORBIDDEN', message: 'Missing permission: admission.enroll' },
    })
    await waitFor(() => expect(screen.getByRole('button', { name: 'Create Enrollment' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Create Enrollment' }))
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    // Verbatim from the client boundary: REPAIR-04 adds no second sentence.
    expect(screen.getByRole('alert').textContent).toBe(
      "You don't have permission to enroll a student from an admission."
      + ' Contact a School Admin if you need access.',
    )
    expect(pageText()).not.toMatch(/Missing permission/)
    // Nothing is claimed to have happened.
    expect(pageText()).not.toMatch(/Enrollment created/)
  })
})

describe('REPAIR-04 §10.8 — the backend cannot be reached', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('says so as a connection problem, without naming the plumbing', async () => {
    await renderEnroll({ offline: true })
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    expect(screen.getByRole('alert').textContent).toBe(
      "We couldn't load this admission. Check the connection and try again.",
    )
    expect(pageText()).not.toMatch(/backend|unreachable|NETWORK|fetch|HTTP/i)
  })

  it('distinguishes a failed action from a refused one and from an empty one', async () => {
    await renderEnroll({ offlineEnroll: true })
    await waitFor(() => expect(screen.getByRole('button', { name: 'Create Enrollment' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Create Enrollment' }))
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    expect(screen.getByRole('alert').textContent).toBe(
      "We couldn't reach the school system, so the enrollment did not go through."
      + ' Check the connection and try again.',
    )
    expect(pageText()).not.toMatch(/permission|not found|missing or does not match/i)
    expect(pageText()).not.toMatch(/Enrollment created/)
  })

  it('separates a workflow refusal from both of those', async () => {
    // 422 is what `_fail` returns for INVALID_STATE: the record moved under the
    // operator, which is neither a permission problem nor a connection problem.
    await renderEnroll({
      enrollFailure: { status: 422, code: 'INVALID_STATE', message: 'Admission is not in CONFIRMED state' },
    })
    await waitFor(() => expect(screen.getByRole('button', { name: 'Create Enrollment' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Create Enrollment' }))
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    expect(screen.getByRole('alert').textContent).toContain(
      'The enrollment cannot continue from where this record currently stands.',
    )
    expect(pageText()).not.toMatch(/Check the connection|permission/i)
  })
})

// ---------------------------------------------------------------------------
// The admission page itself — where the same sentence, and an ADR citation,
// were printed to Reception.
// ---------------------------------------------------------------------------

describe('REPAIR-04 — the admission page explains enrolling in the desk\'s words', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('cites no ADR at a receptionist, in any state', async () => {
    for (const status of ['NEW', 'WAITING', 'CONTACT_SCHEDULED', 'CONTACTED', 'DEFERRED'] as AdmissionStatusValue[]) {
      document.body.innerHTML = ''
      await renderDetail({ admission: { ...ADMISSION_ROW, status } })
      await waitFor(() => expect(screen.getByRole('heading', { name: 'Lifecycle' })).toBeTruthy())
      expect(pageText()).not.toMatch(/ADR-033|§19\.4|§19\.3/)
    }
  })

  it('gives a scheduled call its own reason instead of the confirmation one', async () => {
    await renderDetail({ admission: { ...ADMISSION_ROW, status: 'CONTACT_SCHEDULED' } })
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Lifecycle' })).toBeTruthy())
    expect(pageText()).toMatch(/A call is scheduled for this request and has not been logged yet/)
    expect(pageText()).not.toMatch(/Enrolling becomes available once the request is confirmed/)
    // §11 — availability is unchanged: §19.4 gives this state no Confirm edge,
    // and the control was already correctly absent. The wording caught up to it.
    expect(screen.queryByRole('button', { name: 'Confirm' })).toBeNull()
    expect(screen.getByRole('button', { name: 'Defer' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Decline' })).toBeTruthy()
  })

  it('keeps the confirmation reason where confirming is what is actually missing', async () => {
    const calls = await renderDetail({ admission: { ...ADMISSION_ROW, status: 'WAITING' } })
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Lifecycle' })).toBeTruthy())
    expect(pageText()).toMatch(/Enrolling becomes available once the request is confirmed\./)
    expect(screen.getByRole('button', { name: 'Confirm' })).toBeTruthy()
    expect(writes(calls)).toEqual([])
  })

  it('names an absence instead of printing a dash', async () => {
    await renderDetail({
      admission: { ...ADMISSION_ROW, status: 'NEW', student_id: null, guardian_id: null, enrollment_id: null },
    })
    await waitFor(() => expect(screen.getByText('Guardian record')).toBeTruthy())
    const valueOf = (label: string) => screen.getByText(label).nextElementSibling?.textContent?.trim()
    expect(valueOf('Guardian record')).toBe('None linked')
    expect(valueOf('Student')).toBe('Not on this request yet')
    expect(valueOf('Enrollment')).toBe('Not enrolled yet')
  })

  it('reports a failed load as a failed load', async () => {
    await renderDetail({ offline: true })
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    expect(screen.getByRole('alert').textContent).toBe(
      "We couldn't load this admission request. Check the connection and try again.",
    )
    expect(pageText()).not.toMatch(/backend|unreachable|HTTP/i)
  })
})

// ---------------------------------------------------------------------------
// §6 / §10.4 / §10.5 / §10.6 — the guardian, which no rule in this product
// requires. The UI must not imply one, in either direction.
// ---------------------------------------------------------------------------

describe('REPAIR-04 §10.4 — a guardian is linked', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows who the guardian is, and offers no guardian action to take', async () => {
    const calls = await renderEnroll()
    await waitFor(() => expect(screen.getAllByRole('link', { name: 'Sara Benali' }).length).toBeGreaterThan(0))
    expect(screen.getAllByText('0555111222').length).toBeGreaterThan(0)
    // A guardian attaches to the STUDENT — there is no admission-update route,
    // so "linked to this admission" described a relationship the operator could
    // never change from here.
    expect(pageText()).not.toMatch(/linked to this admission/)
    // No ranking, no primary, no requirement invented on the way through.
    expect(pageText()).not.toMatch(/primary guardian|main guardian|guardian is required/i)
    expect(writes(calls)).toEqual([])
  })

  it('still says a guardian exists when the operator may not read guardian records', async () => {
    await renderEnroll({ permissions: ENROLL_PERMS.filter((p) => p !== 'students.view') })
    await waitFor(() => expect(screen.getByText(/A guardian is linked to this applicant\./)).toBeTruthy())
    // The state is told; the refusal is REPAIR-03's sentence, not a blank card.
    expect(pageText()).toContain("You don't have permission to view students.")
    expect(pageText()).not.toMatch(/students\.view/)
  })
})

describe('REPAIR-04 §10.5 — no guardian is linked', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('states the absence, states that it blocks nothing, and points at where a guardian goes', async () => {
    await renderEnroll({ admission: { ...ADMISSION_ROW, guardian_id: null }, guardianLinks: [] })
    await waitFor(() => expect(screen.getByText(/No guardian is linked to this applicant\./)).toBeTruthy())
    // The contact reception wrote down is shown as what it is: contact text.
    expect(pageText()).toMatch(/Reception recorded “Sara Benali · 0555111222” as the contact for this request/)
    expect(pageText()).toContain('A guardian is optional here: enrolling does not require one')
    expect(pageText()).toContain('enrolling never adds or changes a guardian')
    // The only place a guardian can actually be added, named as such.
    expect(pageText()).toContain('A guardian is added on the student’s Guardians tab.')
    // And no rule the product does not have.
    expect(pageText()).not.toMatch(/guardian is required|must have a guardian|before enrolling.*guardian/i)
    // Enrolling stays available: the enroll command asks for student + subject.
    expect((screen.getByRole('button', { name: 'Create Enrollment' }) as HTMLButtonElement).disabled).toBe(false)
  })

  it('does not name the Guardians tab to a role that cannot use it', async () => {
    await renderEnroll({
      admission: { ...ADMISSION_ROW, guardian_id: null },
      guardianLinks: [],
      permissions: ENROLL_PERMS.filter((p) => p !== 'students.update'),
    })
    await waitFor(() => expect(screen.getByText(/No guardian is linked to this applicant\./)).toBeTruthy())
    expect(pageText()).not.toMatch(/Guardians tab/)
    expect(pageText()).toContain('A guardian is optional here')
  })

  it('says the same thing on the student, where linking actually happens', async () => {
    await render360({ guardianLinks: [] })
    fireEvent.click(await screen.findByRole('tab', { name: 'Guardians' }))
    await waitFor(() => expect(screen.getByText('No guardian linked')).toBeTruthy())
    expect(pageText()).toContain('No guardian is linked to this student yet.')
    expect(pageText()).toContain('A guardian is optional — link one below when there is one to record.')
    // The form the sentence points at is on the page.
    expect(screen.getByRole('button', { name: 'Link guardian' })).toBeTruthy()
  })

  it('withholds "link one below" from a role that has no form below', async () => {
    await render360({ guardianLinks: [], permissions: ENROLL_PERMS.filter((p) => p !== 'students.update') })
    fireEvent.click(await screen.findByRole('tab', { name: 'Guardians' }))
    await waitFor(() => expect(screen.getByText('No guardian linked')).toBeTruthy())
    expect(pageText()).not.toMatch(/link one below/)
    expect(pageText()).toContain('A guardian is optional, and nothing is blocked by this.')
    expect(screen.queryByRole('button', { name: 'Link guardian' })).toBeNull()
  })

  it('does not report a failed sibling read as a family with no siblings', async () => {
    await render360({ failSiblings: true })
    fireEvent.click(await screen.findByRole('tab', { name: 'Guardians' }))
    await waitFor(() => expect(screen.getByText('Siblings could not be loaded')).toBeTruthy())
    expect(screen.queryByText('No sibling found')).toBeNull()
    expect(pageText()).toMatch(/We couldn't load the siblings of this student/)
  })
})

// ---------------------------------------------------------------------------
// §10.6 — the guardian lookup comes back with nothing. Four different reasons a
// row is missing from the list, and the operator is owed a different sentence
// for each: nobody matched, the term was never sent, the search was refused,
// the search never arrived. Only the first is an answer about guardians.
// ---------------------------------------------------------------------------

describe('REPAIR-04 §10.6 — the guardian search returns no results', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('says nobody matched, what to try instead, and that registering is there', async () => {
    // The Students mount: `allowRegister` defaults on, and `students.create` is
    // held, so `POST /guardians` really is available to this operator.
    const calls = await renderPicker({ guardianResults: [] })
    await searchGuardians('Benali')
    await waitFor(() =>
      expect(screen.getByText(
        'No guardian matched that search.'
        + ' Try a shorter name or the phone number, or register a new guardian below.',
      )).toBeTruthy())
    // The named next step is on the page, and it is the only one named.
    expect(screen.getByRole('button', { name: 'Register a new guardian' })).toBeTruthy()
    expect(pageText()).not.toMatch(/no results|0 results|not found|does not exist/i)
    // An empty answer is an answer: no alert, and nothing written.
    expect(screen.queryByRole('alert')).toBeNull()
    expect(writes(calls)).toEqual([])
  })

  it('does not offer registering inside the admission flow, which cannot register', async () => {
    // ACT-27/§18.10 item 9 leaves registering-from-admission undecided, so
    // `AdmissionEnroll` mounts the picker with `allowRegister={false}`. The
    // empty state must not send the operator to a button that is not there.
    await renderPicker({ guardianResults: [], allowRegister: false })
    await searchGuardians('Benali')
    await waitFor(() =>
      expect(screen.getByText(
        'No guardian matched that search. Try a shorter name or just the phone number.',
      )).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Register a new guardian' })).toBeNull()
    expect(pageText()).not.toMatch(/register a new guardian below/)
  })

  it('does not offer registering to an operator who may not register', async () => {
    await renderPicker({
      guardianResults: [],
      permissions: ENROLL_PERMS.filter((p) => p !== 'students.create'),
    })
    await searchGuardians('Benali')
    await waitFor(() =>
      expect(screen.getByText(
        'No guardian matched that search. Try a shorter name or just the phone number.',
      )).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Register a new guardian' })).toBeNull()
  })

  it('§7 C — asks for a term instead of searching for nothing', async () => {
    const calls = await renderPicker()
    fireEvent.click(await screen.findByRole('button', { name: 'Search guardians' }))
    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe('Enter a name or phone to search for.'))
    // Not "no guardian matched" — nothing was asked, so nothing answered.
    expect(pageText()).not.toMatch(/No guardian matched/)
    expect(calls.filter((c) => c.url.startsWith('/guardians'))).toEqual([])
  })

  it('§7 D — a search that never arrived is not an empty result', async () => {
    await renderPicker({ offline: true })
    await searchGuardians('Benali')
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    expect(screen.getByRole('alert').textContent).toBe(
      "We couldn't reach the school system, so the guardian search did not go through."
      + ' Check the connection and try again.',
    )
    expect(pageText()).not.toMatch(/No guardian matched/)
    expect(pageText()).not.toMatch(/backend|unreachable|HTTP|Failed to fetch/i)
  })

  it('§7 B — a refused search reads as a refusal, in REPAIR-03’s words', async () => {
    // `GET /guardians` is gated on `students.view` server-side, the same claim
    // the picker gates its search box on, so this is the stale-claims corner.
    // The sentence still has to be the one refusal sentence, not a new one.
    await renderPicker({
      failGuardianSearch: { status: 403, code: 'FORBIDDEN', message: 'Permission required: students.view' },
    })
    await searchGuardians('Benali')
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    expect(screen.getByRole('alert').textContent).toBe(
      "You don't have permission to view students. Contact a School Admin if you need access.",
    )
    expect(pageText()).not.toMatch(/students\.view|Permission required|No guardian matched/)
  })

  it('§7 A/E — a search that failed on the server says so, and blames no one', async () => {
    await renderPicker({
      failGuardianSearch: { status: 500, code: 'ERROR', message: 'Guardian index unavailable' },
    })
    await searchGuardians('Benali')
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    expect(screen.getByRole('alert').textContent).toContain(
      'The guardian search did not go through. Try again, and tell a School Admin if it keeps failing.',
    )
    expect(pageText()).not.toMatch(/No guardian matched|HTTP 500|status 500/)
  })
})

// ---------------------------------------------------------------------------
// §10.9 / §9 — Student 360 with nothing enrolled yet.
// ---------------------------------------------------------------------------

describe('REPAIR-04 §10.9 — an empty enrollment list in Student 360', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('reads as a student with nothing recorded yet, and names the control that is there', async () => {
    const calls = await render360({ enrollments: [] })
    fireEvent.click(await screen.findByRole('tab', { name: 'Enrollments' }))
    await waitFor(() => expect(screen.getByText('No enrollments')).toBeTruthy())
    expect(pageText()).toContain('This student is not enrolled in anything yet.')
    expect(pageText()).toContain('Use + Enroll Student to register them in a program.')
    // The control the sentence names, by the name the sentence uses.
    expect(screen.getByRole('link', { name: '+ Enroll Student' })).toBeTruthy()
    // An empty list is not a fault and not a rule: no error, no invented
    // precondition, and the KPI agrees with the table.
    expect(screen.queryByRole('alert')).toBeNull()
    expect(pageText()).not.toMatch(/guardian is required|payment|contract must|placement test/i)
    const kpi = screen.getAllByText('Enrollments').map((el) => el.closest('.kpi-card')).find(Boolean)
    expect(kpi?.textContent).toContain('0')
    expect(writes(calls)).toEqual([])
  })

  it('does not name + Enroll Student to an operator who does not have it', async () => {
    await render360({ enrollments: [], permissions: ENROLL_PERMS.filter((p) => p !== 'enrollments.create') })
    fireEvent.click(await screen.findByRole('tab', { name: 'Enrollments' }))
    await waitFor(() => expect(screen.getByText('No enrollments')).toBeTruthy())
    expect(pageText()).toContain('Enrolling is done by a colleague with enrollment access.')
    expect(pageText()).not.toMatch(/Use \+ Enroll Student/)
    expect(screen.queryByRole('link', { name: '+ Enroll Student' })).toBeNull()
  })

  it('does not report a failed enrollment read as a student with no enrollments', async () => {
    await render360({ offline: true })
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    expect(pageText()).not.toMatch(/No enrollments\b/)
    expect(pageText()).not.toMatch(/backend|unreachable|HTTP/i)
  })

  it('§9 — tells the desk where a set-aside request stands, in the Next cell', async () => {
    const calls = await render360({ studentAdmissions: [{ ...ADMISSION_ROW, status: 'DEFERRED', enrollment_id: null }] })
    fireEvent.click(await screen.findByRole('tab', { name: 'Admission' }))
    await waitFor(() => expect(screen.getByRole('columnheader', { name: 'Next' })).toBeTruthy())
    expect(pageText()).toContain(
      'This request is deferred, so it cannot be confirmed or enrolled while it is set aside.',
    )
    expect(pageText()).toContain('Add the request back to the follow-up queue from the admission page')
    // The old cell said this for every stage that was not CONFIRMED, including
    // the two that cannot be confirmed at all.
    expect(pageText()).not.toMatch(/Enrolling becomes available once the request is confirmed/)
    // §11 — the only control this cell ever offers is still offered only from
    // CONFIRMED, and no stage was advanced by reading the page.
    expect(screen.queryByRole('link', { name: 'Create Enrollment' })).toBeNull()
    expect(writes(calls)).toEqual([])
  })
})

// ---------------------------------------------------------------------------
// §7 D on the other enrollment screen — `+ Enroll Student` from the student. This read
// printed `HTTP 500` at Reception, which named neither the missing list nor
// anything to do about it.
// ---------------------------------------------------------------------------

describe('REPAIR-04 §10.8 — a failed reference-list read on the student enrollment form', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('names the list and the recourse instead of the status code', async () => {
    const calls = await renderEnrollForm({
      failReferenceLists: { status: 500, code: 'ERROR', message: 'Subject catalogue unavailable' },
    })
    await waitFor(() => expect(screen.getByText(/Some academic reference lists could not be loaded/)).toBeTruthy())
    expect(pageText()).toContain("We couldn't load one of the reference lists.")
    expect(pageText()).toContain('Try again, and tell a School Admin if it keeps failing.')
    expect(pageText()).not.toMatch(/HTTP \d|HTTP_ERROR|status 500/)
    // §11 — the form's own gate is untouched: an incomplete reference set still
    // blocks submission, exactly as it did before the sentence changed.
    expect((screen.getByRole('button', { name: 'Create enrollment' }) as HTMLButtonElement).disabled).toBe(true)
    expect(writes(calls)).toEqual([])
  })
})
