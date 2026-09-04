import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import RegistrationWizard from '../screens/RegistrationWizard'

// ACT-07 — the wizard makes sequential, non-transactional calls. When one
// fails, the earlier ones have already committed. These tests assert the
// partial-failure summary names each artifact as created or not created
// strictly from the real call outcome — it never reports intent.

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

async function completeStudentStep(container: HTMLElement) {
  await waitFor(() => expect(screen.getByRole('button', { name: /Save Student/ })).toBeTruthy())
  const inputs = container.querySelectorAll('input.input')
  fireEvent.change(inputs[0], { target: { value: 'Ada' } })
  fireEvent.change(inputs[1], { target: { value: 'Lovelace' } })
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
    fireEvent.change(financeInputs(container)[4], { target: { value: '500' } })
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
