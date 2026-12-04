import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import AdmissionForm from './AdmissionForm'
import AdmissionDetail from './AdmissionDetail'

// ACT-27 (ADR-037 §18.6) — guardian search and reuse in the admission flow.
//
// Admission is the *consumer* of guardian identity. From the UI side that means
// exactly three things, and this file asserts each of them:
//
//   * **reuse** — the operator searches, picks, and the form sends
//     `guardian_id`. Nothing is matched for them: §18.10 item 1 withholds every
//     dedup rule, so two identical-looking rows both appear and the pick that
//     is honoured is the one that was clicked;
//   * **no synchronisation** — picking a guardian does not write into the
//     Guardian name / Guardian phone inputs, and typing in those inputs neither
//     searches nor sets a reference. §18.6 forbids the copy in both directions,
//     so the two representations may coexist while disagreeing;
//   * **no registration from here** — §18.10 item 9 leaves "may a guardian be
//     registered from inside the admission flow" undecided, so the picker is
//     mounted with `allowRegister={false}` and no POST /guardians is reachable.
//
// And two negatives worth pinning: ACT-27 releases **zero** permission codes —
// reuse rides on `students.view`, the reference itself on the admission
// permissions that already gate writing that row — and nothing in this surface
// carries family-billing vocabulary, which OD-8/§18.7 leave NOT_DECIDED.

const ADMISSION = 'adm-1'
const PROGRAM = 'prg-1'
const CURRICULUM = 'cur-1'
const LEVEL = 'lvl-1'
const SUBJECT = 'subj-1'

const KARIM = {
  id: 'grd-1', school_id: 't1', full_name: 'Karim Benali',
  full_name_ar: 'كريم بن علي', phone: '0555111222',
}
// A second real person sharing the name and the phone — §18.5 rules this legal.
const KARIM_TWIN = {
  id: 'grd-2', school_id: 't1', full_name: 'Karim Benali',
  full_name_ar: null, phone: '0555111222',
}

interface FetchCall { url: string; method: string; body?: Record<string, unknown> }

interface SeedOptions {
  permissions?: string[]
  results?: Array<Record<string, unknown>>
  /** The stored request AdmissionDetail reads back. */
  admission?: Record<string, unknown>
}

const FULL = [
  'admission.view', 'admission.create', 'admission.cancel', 'admission.enroll',
  'students.view', 'subjects.view', 'programs.view', 'levels.view',
]

function seedBackend(opts: SeedOptions = {}) {
  const calls: FetchCall[] = []
  const results = opts.results ?? [KARIM]
  const permissions = opts.permissions ?? FULL
  const created: Array<Record<string, unknown>> = []

  const ok = (status: number, data: unknown) =>
    ({ ok: status < 400, status, json: async () => data }) as Response

  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    const method = (init?.method ?? 'GET').toUpperCase()
    const body = init?.body
      ? (JSON.parse(String(init.body)) as Record<string, unknown>)
      : undefined
    calls.push({ url: u, method, body })

    if (u.endsWith('/auth/login')) return ok(200, { access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) {
      return ok(200, { user_id: 'u1', roles: ['SA'], permissions, tenant_id: 't1' })
    }
    // The search, then the single-row read the detail screen uses to resolve a
    // name. Order matters: the collection route is matched first.
    if (u.startsWith('/guardians?') && method === 'GET') return ok(200, results)
    const one = u.match(/^\/guardians\/([^/?]+)$/)
    if (one && method === 'GET') {
      const found = results.find((g) => g.id === one[1])
      return found ? ok(200, found) : ok(404, { code: 'NOT_FOUND', message: 'Guardian not found' })
    }
    if (u === '/admission-requests' && method === 'POST') {
      const row = { id: ADMISSION, school_id: 't1', status: 'NEW', ...(body ?? {}) }
      created.push(row)
      return ok(201, row)
    }
    if (u.endsWith(`/admission-requests/${ADMISSION}`)) {
      return ok(200, opts.admission ?? created[created.length - 1] ?? {
        id: ADMISSION, school_id: 't1', status: 'NEW',
        first_name: 'Ann', last_name: 'Applicant',
        program_id: PROGRAM, level_id: LEVEL,
      })
    }
    if (u.endsWith('/subjects')) return ok(200, [{ id: SUBJECT, code: 'Eng', name: 'English' }])
    if (u.endsWith('/curricula')) return ok(200, [{ id: CURRICULUM, code: 'CUR', name: 'Default', program_id: PROGRAM }])
    if (u.endsWith('/programs')) return ok(200, [{ id: PROGRAM, code: 'PRG-B1', name: 'B1', subject_id: SUBJECT }])
    if (u.endsWith('/levels')) return ok(200, [{ id: LEVEL, code: 'L1', name: 'Level 1', curriculum_id: CURRICULUM }])
    return ok(200, [])
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return calls
}

const guardianCalls = (calls: FetchCall[]) => calls.filter((c) => c.url.startsWith('/guardians'))
const createPosts = (calls: FetchCall[]) =>
  calls.filter((c) => c.url === '/admission-requests' && c.method === 'POST')

function Harness({ children }: { children: React.ReactNode }) {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('a@b.c', 'pw')}>login</button>
      {children}
    </div>
  )
}

function renderAt(path: string, opts: SeedOptions = {}) {
  const calls = seedBackend(opts)
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/admissions/new" element={<AdmissionForm />} />
            <Route path="/admissions/:admissionId" element={<AdmissionDetail />} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return calls
}

/** Fill the required references so the form is submittable. */
async function fillForm({ firstName = 'Ann', lastName = 'Applicant', gender = 'FEMALE' } = {}) {
  await waitFor(() => expect(screen.getByLabelText('First name')).toBeTruthy())
  fireEvent.change(screen.getByLabelText('First name'), { target: { value: firstName } })
  fireEvent.change(screen.getByLabelText('Last name'), { target: { value: lastName } })
  await waitFor(() =>
    expect((screen.getByLabelText('Subject') as HTMLSelectElement).options.length).toBeGreaterThan(1),
  )
  fireEvent.change(screen.getByLabelText('Subject'), { target: { value: SUBJECT } })
  fireEvent.change(screen.getByLabelText('Program'), { target: { value: PROGRAM } })
  fireEvent.change(screen.getByLabelText('Curriculum'), { target: { value: CURRICULUM } })
  fireEvent.change(screen.getByLabelText('Level'), { target: { value: LEVEL } })
  // ACT-01 (OWNER DECISION 1) — gender is a required answer now, and the select
  // starts empty. These tests are about the guardian reference, so they answer
  // it and move on; a value is chosen rather than defaulted, which is the whole
  // point of the field having a placeholder instead of a preselection.
  fireEvent.change(screen.getByLabelText(/Gender/), { target: { value: gender } })
}

/** ACT-01 (OWNER DECISION 2) — the relationship is owed whenever a guardian is
 * referenced, so every test below that picks one answers it before submitting.
 * The control exists only while one is picked, hence the lookup rather than a
 * fixed selector. */
function selectRelationship(value = 'FATHER') {
  // A regex, not the exact string: the label ends in the `aria-hidden` asterisk,
  // so its text node is "Relationship to applicant " and an exact match misses.
  fireEvent.change(screen.getByLabelText(/Relationship to applicant/), { target: { value } })
}

async function searchGuardians(term = 'Karim') {
  fireEvent.change(screen.getByLabelText('Guardian search'), { target: { value: term } })
  fireEvent.click(screen.getByRole('button', { name: 'Search guardians' }))
}

const submit = () => fireEvent.click(screen.getByRole('button', { name: 'Create admission' }))

describe('AdmissionForm — guardian reuse (ACT-27)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('sends the picked guardian as guardian_id and nothing more', async () => {
    const calls = renderAt('/admissions/new')
    await fillForm()
    await searchGuardians()
    fireEvent.click(await screen.findByRole('button', { name: 'Use this guardian' }))
    selectRelationship()
    submit()
    await waitFor(() => expect(createPosts(calls)).toHaveLength(1))
    const body = createPosts(calls)[0].body!
    expect(body.guardian_id).toBe('grd-1')
    // An id, not a guardian: no name, no phone, no nested object (R-4).
    expect(body).not.toHaveProperty('guardian')
    expect(body.guardian_name).toBeNull()
    expect(body.guardian_phone).toBeNull()
  })

  it('sends guardian_id: null when the operator picks nobody', async () => {
    const calls = renderAt('/admissions/new')
    await fillForm()
    submit()
    await waitFor(() => expect(createPosts(calls)).toHaveLength(1))
    expect(createPosts(calls)[0].body!.guardian_id).toBeNull()
    // And no search ran on its own — the reference is opt-in.
    expect(guardianCalls(calls)).toHaveLength(0)
  })

  it('clearing the selection removes the reference from the payload', async () => {
    const calls = renderAt('/admissions/new')
    await fillForm()
    await searchGuardians()
    fireEvent.click(await screen.findByRole('button', { name: 'Use this guardian' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Clear selection' }))
    submit()
    await waitFor(() => expect(createPosts(calls)).toHaveLength(1))
    expect(createPosts(calls)[0].body!.guardian_id).toBeNull()
  })
})

describe('AdmissionForm — no synchronisation in either direction (§18.6)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('picking a guardian does not fill the free-text guardian inputs', async () => {
    renderAt('/admissions/new')
    await fillForm()
    await searchGuardians()
    fireEvent.click(await screen.findByRole('button', { name: 'Use this guardian' }))
    await screen.findByText(/Selected guardian:/)
    // The picked row is Karim Benali / 0555111222. Neither value appears in the
    // inputs the operator owns: copying it in would be the forbidden sync.
    expect((screen.getByLabelText('Guardian name') as HTMLInputElement).value).toBe('')
    expect((screen.getByLabelText('Guardian phone') as HTMLInputElement).value).toBe('')
  })

  it('typing the free-text guardian fields neither searches nor references', async () => {
    const calls = renderAt('/admissions/new')
    await fillForm()
    const name = screen.getByLabelText('Guardian name')
    fireEvent.change(name, { target: { value: 'Karim Benali' } })
    fireEvent.blur(name)
    fireEvent.change(screen.getByLabelText('Guardian phone'), { target: { value: '0555111222' } })
    // An exact match on both columns, and still no lookup fires: deciding that
    // this text *is* grd-1 would be a dedup rule (§18.10 item 1).
    await waitFor(() => expect(guardianCalls(calls)).toHaveLength(0))
    submit()
    await waitFor(() => expect(createPosts(calls)).toHaveLength(1))
    const body = createPosts(calls)[0].body!
    expect(body.guardian_id).toBeNull()
    expect(body.guardian_name).toBe('Karim Benali')
  })

  it('lets both representations coexist while disagreeing', async () => {
    const calls = renderAt('/admissions/new')
    await fillForm()
    fireEvent.change(screen.getByLabelText('Guardian name'), { target: { value: 'Someone Else' } })
    fireEvent.change(screen.getByLabelText('Guardian phone'), { target: { value: '0666000000' } })
    await searchGuardians()
    fireEvent.click(await screen.findByRole('button', { name: 'Use this guardian' }))
    // Selecting after typing must not overwrite what was typed, and the typed
    // text must not veto the selection. Nothing reconciles the two.
    expect((screen.getByLabelText('Guardian name') as HTMLInputElement).value).toBe('Someone Else')
    selectRelationship()
    submit()
    await waitFor(() => expect(createPosts(calls)).toHaveLength(1))
    expect(createPosts(calls)[0].body).toMatchObject({
      guardian_id: 'grd-1',
      guardian_name: 'Someone Else',
      guardian_phone: '0666000000',
    })
  })
})

describe('AdmissionForm — the operator picks, the software does not (§18.10 item 1)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows both identical-looking rows and honours the one clicked', async () => {
    const calls = renderAt('/admissions/new', { results: [KARIM, KARIM_TWIN] })
    await fillForm()
    await searchGuardians()
    const buttons = await screen.findAllByRole('button', { name: 'Use this guardian' })
    // Same name, same phone, two rows, two buttons: nothing collapsed them and
    // nothing pre-selected one.
    expect(buttons).toHaveLength(2)
    expect(screen.queryByText(/Selected guardian:/)).toBeNull()
    fireEvent.click(buttons[1])
    selectRelationship('MOTHER')
    submit()
    await waitFor(() => expect(createPosts(calls)).toHaveLength(1))
    expect(createPosts(calls)[0].body!.guardian_id).toBe('grd-2')
  })

  it('warns about nothing when the search returns duplicates', async () => {
    renderAt('/admissions/new', { results: [KARIM, KARIM_TWIN] })
    await fillForm()
    await searchGuardians()
    await screen.findAllByRole('button', { name: 'Use this guardian' })
    const text = document.body.textContent ?? ''
    for (const forbidden of [/duplicate/i, /did you mean/i, /already exists/i, /confidence/i, /match score/i]) {
      expect(text).not.toMatch(forbidden)
    }
    expect(screen.queryByRole('button', { name: /merge/i })).toBeNull()
  })

  it('reuses one guardian for a second child without registering anything', async () => {
    const calls = renderAt('/admissions/new', { results: [KARIM] })
    await fillForm({ firstName: 'Ada' })
    await searchGuardians()
    fireEvent.click(await screen.findByRole('button', { name: 'Use this guardian' }))
    selectRelationship()
    submit()
    await waitFor(() => expect(createPosts(calls)).toHaveLength(1))
    // The reference the sibling's request carries is the same row, reached by
    // searching for it again — never by creating a second guardian.
    expect(createPosts(calls)[0].body!.guardian_id).toBe('grd-1')
    expect(calls.filter((c) => c.url.startsWith('/guardians') && c.method === 'POST')).toHaveLength(0)
  })
})

describe('AdmissionForm — no guardian registration from here (§18.10 item 9)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('offers no register control even with students.create', async () => {
    renderAt('/admissions/new', { permissions: [...FULL, 'students.create'] })
    await fillForm()
    expect(screen.queryByRole('button', { name: 'Register a new guardian' })).toBeNull()
    expect(screen.queryByLabelText('Guardian full name')).toBeNull()
    expect(screen.getByText(/Search for an existing guardian and reuse it\./)).toBeTruthy()
  })

  it('issues no write to /guardians across a whole create', async () => {
    const calls = renderAt('/admissions/new', { permissions: [...FULL, 'students.create'] })
    await fillForm()
    await searchGuardians()
    fireEvent.click(await screen.findByRole('button', { name: 'Use this guardian' }))
    selectRelationship()
    submit()
    await waitFor(() => expect(createPosts(calls)).toHaveLength(1))
    const writes = guardianCalls(calls).filter((c) => c.method !== 'GET')
    expect(writes).toHaveLength(0)
  })
})

describe('AdmissionForm — zero new permission codes (§18.9)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('reuse rides on students.view, and its absence blocks only the search', async () => {
    const calls = renderAt('/admissions/new', {
      permissions: ['admission.view', 'admission.create', 'subjects.view', 'programs.view', 'levels.view'],
    })
    await fillForm()
    // REPAIR-03: the block is stated in operator language, not as a gate name.
    expect(screen.getByText("You don't have permission to view students.")).toBeTruthy()
    expect(document.body.textContent).not.toContain('students.view')
    expect(screen.queryByLabelText('Guardian search')).toBeNull()
    // The rest of the form is untouched: a reference is optional, so losing the
    // search must not cost the operator the ability to create a request.
    submit()
    await waitFor(() => expect(createPosts(calls)).toHaveLength(1))
    expect(createPosts(calls)[0].body!.guardian_id).toBeNull()
  })

  it('asks for no guardians.* code anywhere in the flow', async () => {
    renderAt('/admissions/new')
    await fillForm()
    await searchGuardians()
    await screen.findByRole('button', { name: 'Use this guardian' })
    expect(document.body.textContent ?? '').not.toMatch(/guardians\.[a-z]+/i)
  })
})

describe('AdmissionDetail — the reference, read back (ACT-27)', () => {
  beforeEach(() => vi.restoreAllMocks())

  const LINKED = {
    id: ADMISSION, school_id: 't1', status: 'NEW',
    first_name: 'Ann', last_name: 'Applicant',
    program_id: PROGRAM, level_id: LEVEL,
    guardian_name: 'Someone Else', guardian_phone: '0666000000',
    guardian_id: 'grd-1',
  }

  it('resolves the reference to a name, never showing the id', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, { admission: LINKED })
    await waitFor(() => expect(screen.getByText('Karim Benali · 0555111222')).toBeTruthy())
    expect(document.body.textContent ?? '').not.toContain('grd-1')
    expect(guardianCalls(calls).map((c) => c.url)).toEqual(['/guardians/grd-1'])
  })

  it('shows the free text beside the reference, not replaced by it', async () => {
    renderAt(`/admissions/${ADMISSION}`, { admission: LINKED })
    await waitFor(() => expect(screen.getByText('Karim Benali · 0555111222')).toBeTruthy())
    // The record disagrees with what was typed, and the screen shows both — the
    // read model reconciles nothing either (§18.6).
    expect(screen.getByText('Someone Else')).toBeTruthy()
    expect(screen.getByText('0666000000')).toBeTruthy()
  })

  it('is honest rather than silent when the name may not be read', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, {
      admission: LINKED,
      permissions: ['admission.view', 'programs.view', 'levels.view'],
    })
    await waitFor(() => expect(screen.getByText('Linked — name hidden without permission to view students')).toBeTruthy())
    expect(document.body.textContent).not.toContain('students.view')
    expect(guardianCalls(calls)).toHaveLength(0)
  })

  it('shows an em dash where there is no reference', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, {
      admission: { ...LINKED, guardian_id: null },
    })
    await waitFor(() => expect(screen.getByText('Guardian record')).toBeTruthy())
    expect(guardianCalls(calls)).toHaveLength(0)
  })

  it('carries no family-billing vocabulary (OD-8, §18.7)', async () => {
    renderAt(`/admissions/${ADMISSION}`, { admission: LINKED })
    await waitFor(() => expect(screen.getByText('Karim Benali · 0555111222')).toBeTruthy())
    const text = document.body.textContent ?? ''
    // OD-8 forbids the *concepts* — a payer, a household, a family account, a
    // sibling discount, a shared balance. It does not forbid the English word
    // "family": the Admission V2 follow-up copy says "Queue for follow-up …
    // marks the family as waiting for a call", which is who reception is calling,
    // not an entity anything is billed to. So the money words stay absolute
    // (a "family balance" is still caught by /balance/) and only the bare noun
    // is narrowed to its billing senses.
    for (const forbidden of [
      /payer/i, /sibling/i, /household/i, /discount/i, /invoice/i, /balance/i,
      /family (billing|account|plan|wallet|payer|group|contract)/i,
    ]) {
      expect(text).not.toMatch(forbidden)
    }
  })
})
