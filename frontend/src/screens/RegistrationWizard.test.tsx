import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import RegistrationWizard from '../screens/RegistrationWizard'

// ACT-07 — the wizard makes sequential, non-transactional calls. When one
// fails, the earlier ones have already committed. These tests assert the
// partial-failure summary names each artifact as created or not created
// strictly from the real call outcome — it never reports intent.
//
// ACT-01 — this wizard is NO LONGER the new-registration path: Admission is the
// single student intake, and the second describe below pins the two things that
// changed here. It still exists and still works, so `completeStudentStep` now
// answers the gender question the way an operator has to — explicitly. That is
// the point: the step used to accept a blank gender and post `MALE`.

const SUBJECT = 'sub-1'
const PROGRAM = 'prg-1'
const CURRICULUM = 'cur-1'
const LEVEL = 'lvl-1'
const STUDENT = 'stu-1'
const ENROLLMENT = 'enr-1'
const CONTRACT = 'con-1'
const INVOICE = 'inv-1'

type FailPoint = 'student' | 'enrollment' | 'contract' | 'payment' | undefined

function seedBackend(permissions: string[], failAt?: FailPoint) {
  const R = (status: number, data: unknown) =>
    ({ ok: status < 400, status, json: async () => data }) as Response
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    const method = (init?.method ?? 'GET').toUpperCase()
    if (u.endsWith('/auth/login')) return R(200, { access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) return R(200, { user_id: 'u1', roles: ['School Admin'], permissions, tenant_id: 't1' })
    if (u.endsWith('/subjects')) return R(200, [{ id: SUBJECT, code: 'ENG', name: 'English' }])
    if (u.endsWith('/programs')) return R(200, [{ id: PROGRAM, code: 'P', name: 'B1', subject_id: SUBJECT }])
    if (u.endsWith('/curricula')) return R(200, [{ id: CURRICULUM, code: 'C', name: 'Default', program_id: PROGRAM }])
    if (u.endsWith('/levels')) return R(200, [{ id: LEVEL, code: 'L1', name: 'Level 1', curriculum_id: CURRICULUM }])
    if (u.endsWith('/groups')) return R(200, [])
    if (u.includes('/students?') && method === 'GET') return R(200, []) // duplicate scan
    if (u.endsWith('/students') && method === 'POST') {
      if (failAt === 'student') return R(400, { code: 'VALIDATION', message: 'student boom' })
      return R(201, { id: STUDENT, student_code: 'S1', first_name: 'Ada', last_name: 'Lovelace', gender: 'FEMALE', status: 'ACTIVE' })
    }
    if (u.endsWith('/enrollments') && method === 'POST') {
      if (failAt === 'enrollment') return R(409, { code: 'CONFLICT', message: 'enrollment boom' })
      return R(201, { id: ENROLLMENT, student_id: STUDENT, subject_id: SUBJECT, program_id: PROGRAM, level_id: LEVEL, level_code: 'L1', level_name: 'Level 1', group_id: null, status: 'PENDING' })
    }
    if (u.endsWith('/finance/contracts') && method === 'POST') {
      if (failAt === 'contract') return R(400, { code: 'VALIDATION', message: 'contract boom' })
      return R(201, { id: CONTRACT, enrollment_id: ENROLLMENT, base_amount: 1000, discount_amount: 0, registration_fee: 0, invoices: [{ id: INVOICE, amount: 1000, balance: 1000 }] })
    }
    if (u.includes(`/finance/invoices/${INVOICE}/payments`) && method === 'POST') {
      if (failAt === 'payment') return R(400, { code: 'VALIDATION', message: 'payment boom' })
      return R(201, { id: 'pay-1', amount: 500 })
    }
    if (u.endsWith(`/finance/contracts/${CONTRACT}`) && method === 'GET') {
      return R(200, { id: CONTRACT, base_amount: 1000, discount_amount: 0, registration_fee: 0, invoices: [{ id: INVOICE, amount: 1000, balance: 500 }] })
    }
    return R(200, {})
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
}

function Harness() {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('a@b.c', 'pw')}>login</button>
      <RegistrationWizard />
    </div>
  )
}

const PERMS = ['students.create', 'enrollments.create', 'subjects.view', 'programs.view', 'levels.view', 'groups.view']

function renderWizard(failAt?: FailPoint) {
  seedBackend(PERMS, failAt)
  const { container } = render(
    <MemoryRouter>
      <AuthProvider>
        <Harness />
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return container
}

// The stubbed fetch, read back. ACT-01's assertions are about what was SENT —
// a screen that refuses cannot be proved by its wording alone, only by the
// absence of the call.
type Call = [RequestInfo, RequestInit | undefined]
const fetchCalls = (): Call[] =>
  (globalThis.fetch as unknown as { mock: { calls: Call[] } }).mock.calls
const studentPosts = () =>
  fetchCalls().filter(
    ([u, init]) =>
      String(u).endsWith('/students') && (init?.method ?? 'GET').toUpperCase() === 'POST',
  )

async function completeStudentStep(container: HTMLElement, gender = 'FEMALE') {
  await waitFor(() => expect(screen.getByRole('button', { name: /Save Student/ })).toBeTruthy())
  const inputs = container.querySelectorAll('input.input')
  fireEvent.change(inputs[0], { target: { value: 'Ada' } })
  fireEvent.change(inputs[1], { target: { value: 'Lovelace' } })
  // ACT-01 — the one select on this step. It has no default and the step
  // refuses without it, so every path through the wizard answers it.
  fireEvent.change(container.querySelectorAll('select.select')[0], { target: { value: gender } })
  fireEvent.click(screen.getByRole('button', { name: /Save Student/ }))
}

async function completeAcademicStep(container: HTMLElement) {
  await waitFor(() => expect(screen.getByRole('button', { name: /Save Enrollment/ })).toBeTruthy())
  const sel = () => container.querySelectorAll('select.select')
  fireEvent.change(sel()[0], { target: { value: SUBJECT } })
  fireEvent.change(sel()[1], { target: { value: PROGRAM } })
  await waitFor(() => expect(screen.getByRole('option', { name: 'Default' })).toBeTruthy())
  fireEvent.change(sel()[2], { target: { value: CURRICULUM } })
  await waitFor(() => expect(screen.getByRole('option', { name: /L1/ })).toBeTruthy())
  fireEvent.change(sel()[3], { target: { value: LEVEL } })
  fireEvent.click(screen.getByRole('button', { name: /Save Enrollment/ }))
}

async function reachFinanceStep(container: HTMLElement) {
  await completeStudentStep(container)
  await completeAcademicStep(container)
  await waitFor(() => expect(screen.getByRole('button', { name: /Continue to Finance/ })).toBeTruthy())
  fireEvent.click(screen.getByRole('button', { name: /Continue to Finance/ }))
  await waitFor(() => expect(screen.getByRole('button', { name: /Create Contract/ })).toBeTruthy())
}

function financeInputs(container: HTMLElement) {
  return container.querySelectorAll('input.input')
}

describe('RegistrationWizard — ACT-07 partial-failure reporting', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('a successful run reaches confirmation with no failure summary', async () => {
    const container = renderWizard(undefined)
    await reachFinanceStep(container)
    fireEvent.change(financeInputs(container)[0], { target: { value: '1000' } })
    fireEvent.click(screen.getByRole('button', { name: /Create Contract/ }))
    await waitFor(() => expect(screen.getByText(/Registration completed successfully/)).toBeTruthy())
    expect(screen.queryByTestId('wizard-failure-summary')).toBeNull()
  })

  it('requires a discount reason before creating the contract (P2)', async () => {
    const container = renderWizard(undefined)
    await reachFinanceStep(container)
    const inputs = financeInputs(container)
    fireEvent.change(inputs[0], { target: { value: '1000' } })
    fireEvent.change(inputs[1], { target: { value: '100' } })
    fireEvent.click(screen.getByRole('button', { name: /Create Contract/ }))
    await waitFor(() => expect(screen.getByText(/A discount needs a reason/)).toBeTruthy())
    // No contract write while the reason is missing.
    expect(
      fetchCalls().filter(
        ([u, init]) =>
          String(u).endsWith('/finance/contracts') &&
          (init?.method ?? 'GET').toUpperCase() === 'POST',
      ),
    ).toHaveLength(0)

    fireEvent.change(inputs[2], { target: { value: 'Sibling discount' } })
    fireEvent.click(screen.getByRole('button', { name: /Create Contract/ }))
    await waitFor(() => expect(screen.getByText(/Registration completed successfully/)).toBeTruthy())
    const posts = fetchCalls().filter(
      ([u, init]) =>
        String(u).endsWith('/finance/contracts') &&
        (init?.method ?? 'GET').toUpperCase() === 'POST',
    )
    expect(posts).toHaveLength(1)
    expect(JSON.parse(String(posts[0][1]!.body))).toMatchObject({
      discount_amount: 100,
      discount_reason: 'Sibling discount',
    })
  })

  it('student create failure: nothing is reported as created; resume points at Student', async () => {
    const container = renderWizard('student')
    await completeStudentStep(container)
    const summary = await screen.findByTestId('wizard-failure-summary')
    expect(summary.textContent).toContain('Student — not created')
    expect(summary.textContent).toContain('Enrollment — not created')
    expect(summary.textContent).toContain('Contract — not created')
    expect(screen.getByRole('button', { name: 'Resume from Student' })).toBeTruthy()
  })

  it('enrollment create failure: student created, enrollment not; resume points at Academic', async () => {
    const container = renderWizard('enrollment')
    await completeStudentStep(container)
    await completeAcademicStep(container)
    const summary = await screen.findByTestId('wizard-failure-summary')
    expect(summary.textContent).toContain('Student — created')
    expect(summary.textContent).toContain('Enrollment — not created')
    expect(summary.textContent).toContain('Contract — not created')
    expect(screen.getByRole('button', { name: 'Resume from Academic' })).toBeTruthy()
  })

  it('contract create failure: student + enrollment created, contract not; resume points at Finance', async () => {
    const container = renderWizard('contract')
    await reachFinanceStep(container)
    fireEvent.change(financeInputs(container)[0], { target: { value: '1000' } })
    fireEvent.click(screen.getByRole('button', { name: /Create Contract/ }))
    const summary = await screen.findByTestId('wizard-failure-summary')
    expect(summary.textContent).toContain('Student — created')
    expect(summary.textContent).toContain('Enrollment — created')
    expect(summary.textContent).toContain('Contract — not created')
    expect(screen.getByRole('button', { name: 'Resume from Finance' })).toBeTruthy()
  })

  it('payment failure: contract created but payment NOT reported as recorded; resume is blocked', async () => {
    const container = renderWizard('payment')
    await reachFinanceStep(container)
    fireEvent.change(financeInputs(container)[0], { target: { value: '1000' } })
    fireEvent.change(financeInputs(container)[5], { target: { value: '500' } })
    fireEvent.click(screen.getByRole('button', { name: /Create Contract/ }))
    const summary = await screen.findByTestId('wizard-failure-summary')
    expect(summary.textContent).toContain('Contract — created')
    // The critical guarantee: a failed payment call is never reported as recorded.
    expect(summary.textContent).toContain('Initial payment — not recorded')
    expect(summary.textContent).not.toContain('Initial payment — recorded')
    // Re-running would duplicate the contract, so no resume button is offered.
    expect(screen.queryByRole('button', { name: /Resume from/ })).toBeNull()
    expect(summary.textContent).toContain('record the payment against its invoice from the Finance module')
  })
})

// ---------------------------------------------------------------------------
// ACT-01 — ADMISSION IS THE SINGLE STUDENT INTAKE
//
// Exactly two things changed in this wizard, and both are asserted here. It is
// not deleted and its Academic, Group and Finance steps are untouched: the five
// tests above still run through them unchanged.
describe('RegistrationWizard — ACT-01 (no longer the new-registration path)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('sends the operator to Admission to register a new student', async () => {
    renderWizard(undefined)
    const banner = await screen.findByTestId('wizard-admission-first')
    expect(banner.textContent).toContain('Registering a new student? Start at Admission.')
    const link = screen.getByRole('link', { name: /Start an admission/ })
    expect(link.getAttribute('href')).toBe('/admissions/new')
  })

  it('refuses to save a student with no gender — and posts nothing', async () => {
    const container = renderWizard(undefined)
    await waitFor(() => expect(screen.getByRole('button', { name: /Save Student/ })).toBeTruthy())
    const inputs = container.querySelectorAll('input.input')
    fireEvent.change(inputs[0], { target: { value: 'Ada' } })
    fireEvent.change(inputs[1], { target: { value: 'Lovelace' } })
    // Gender deliberately left as the empty placeholder.
    const gender = container.querySelectorAll('select.select')[0] as HTMLSelectElement
    expect(gender.checkValidity()).toBe(false)

    // First refusal: the field is `required`, so the browser never submits.
    fireEvent.click(screen.getByRole('button', { name: /Save Student/ }))
    expect(studentPosts()).toHaveLength(0)

    // Second refusal, and the one that matters: submitting the form directly
    // skips interactive validation, so this reaches the wizard's own guard —
    // the code that used to turn an empty gender into `MALE`. It now says so
    // and still sends nothing.
    fireEvent.submit(container.querySelector('form.card') as HTMLFormElement)
    await waitFor(() =>
      expect(screen.getByText(/select the student's gender/i)).toBeTruthy(),
    )
    expect(studentPosts()).toHaveLength(0)
  })

  it('posts the gender that was selected — MALE is never fabricated', async () => {
    const container = renderWizard(undefined)
    await completeStudentStep(container, 'FEMALE')
    await waitFor(() => expect(studentPosts()).toHaveLength(1))
    const body = JSON.parse(String(studentPosts()[0][1]?.body)) as { gender: string }
    expect(body.gender).toBe('FEMALE')
  })

  it('the gender select offers no pre-selected value', async () => {
    const container = renderWizard(undefined)
    await waitFor(() => expect(screen.getByRole('button', { name: /Save Student/ })).toBeTruthy())
    const gender = container.querySelectorAll('select.select')[0] as HTMLSelectElement
    expect(gender.value).toBe('')
    expect(gender.required).toBe(true)
  })
})
