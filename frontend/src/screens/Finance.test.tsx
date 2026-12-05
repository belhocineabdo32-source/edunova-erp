import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import ContractsList from '../screens/ContractsList'
import ContractForm from '../screens/ContractForm'
import ContractDetail from '../screens/ContractDetail'
import InvoicesList from '../screens/InvoicesList'
import InvoiceDetail from '../screens/InvoiceDetail'

const CONTRACT = 'con-1'
const INVOICE = 'inv-1'
const ENROLLMENT = 'enr-1'

interface FetchCall {
  url: string
  init?: RequestInit
}

function invoiceRow(overrides: Record<string, unknown> = {}) {
  return {
    id: INVOICE, school_id: 'sch-1', contract_id: CONTRACT, number: 'INV-0001',
    due_date: '2026-10-01', amount: '1000.00', balance: '1000.00', status: 'PENDING',
    payments: [],
    ...overrides,
  }
}

function contractRow(overrides: Record<string, unknown> = {}) {
  return {
    id: CONTRACT, school_id: 'sch-1', enrollment_id: ENROLLMENT, currency: 'DZD',
    base_amount: '1000.00', discount_amount: '0.00', registration_fee: '0.00',
    status: 'ACTIVE', invoices: [invoiceRow()],
    ...overrides,
  }
}

function seedBackend(permissions: string[], opts: { contractForEnrollment?: boolean; enrollmentInList?: boolean; invoice?: Record<string, unknown>; contract?: Record<string, unknown> } = {}) {
  const calls: FetchCall[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    const path = new URL(u, 'http://localhost').pathname
    calls.push({ url: u, init })
    if (u.endsWith('/auth/login')) return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    if (u.endsWith('/users/me')) return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['SA'], permissions, tenant_id: 't1' }) } as Response
    // ACT-29 — the one-contract-per-enrollment read (ADR-035 §5). Absence is a
    // 404, exactly as the API answers it, so the screen's honest branch is the
    // one under test rather than a permissive mock.
    if (u.includes('/finance/enrollments/') && u.endsWith('/contract')) {
      return opts.contractForEnrollment
        ? { ok: true, status: 200, json: async () => contractRow(opts.contract) } as Response
        : { ok: false, status: 404, json: async () => ({ detail: { code: 'NOT_FOUND', message: 'No contract for this enrollment' } }) } as Response
    }
    if (u === '/finance/contracts' && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => contractRow(opts.contract) } as Response
    }
    if (u === '/finance/contracts') {
      return { ok: true, status: 200, json: async () => ([contractRow({ ...opts.contract, invoices: [invoiceRow(opts.invoice)] })]) } as Response
    }
    if (u.endsWith(`/finance/contracts/${CONTRACT}/cancel`)) {
      return { ok: true, status: 200, json: async () => contractRow({ ...opts.contract, status: 'CANCELLED' }) } as Response
    }
    if (u.endsWith(`/finance/contracts/${CONTRACT}`)) {
      return { ok: true, status: 200, json: async () => contractRow({ ...opts.contract, invoices: [invoiceRow(opts.invoice)] }) } as Response
    }
    if (u === '/finance/invoices') {
      return { ok: true, status: 200, json: async () => ([invoiceRow(opts.invoice)]) } as Response
    }
    if (u.endsWith(`/finance/invoices/${INVOICE}`)) {
      return { ok: true, status: 200, json: async () => invoiceRow(opts.invoice) } as Response
    }
    if (u.includes(`/finance/invoices/${INVOICE}/payments`) && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => ({ id: 'pay-1', invoice_id: INVOICE, amount: '500.00', method: 'CASH' }) } as Response
    }
    if (u.includes(`/finance/invoices/${INVOICE}/payments`)) {
      return { ok: true, status: 200, json: async () => ([]) } as Response
    }
    if (u.includes(`/finance/invoices/${INVOICE}/refunds`)) {
      return { ok: true, status: 200, json: async () => ([]) } as Response
    }
    if (u === '/finance/refunds' && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => ({ id: 'rf-1', contract_id: CONTRACT, invoice_id: INVOICE, amount: '200.00', reason: 'r', status: 'RECORDED' }) } as Response
    }
    if (path === '/enrollments') {
      // ACT-29 — the list read is paged and unfiltered. `enrollmentInList: false`
      // is the ordinary case of a freshly created enrollment that simply is not
      // on the first page, which must not drop the handoff.
      return {
        ok: true, status: 200,
        json: async () => (opts.enrollmentInList === false ? [] : [{ id: ENROLLMENT, student_id: 'stu-1', status: 'ACTIVE' }]),
      } as Response
    }
    // ACT-29 — the handed-off enrollment, read by id because the list above is
    // paged and unfiltered. This one carries its number and level.
    if (u.startsWith('/enrollments/')) {
      return {
        ok: true, status: 200,
        json: async () => ({
          id: ENROLLMENT, student_id: 'stu-1', status: 'ACTIVE',
          enrollment_number: 'ENR-2026-0007', level_code: 'L1', level_name: 'Beginner 1',
        }),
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

function renderAt(path: string, _element: React.ReactNode, permissions: string[], opts: { contractForEnrollment?: boolean; enrollmentInList?: boolean; invoice?: Record<string, unknown>; contract?: Record<string, unknown> } = {}) {
  const calls = seedBackend(permissions, opts)
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/finance/contracts" element={<ContractsList />} />
            <Route path="/finance/contracts/new" element={<ContractForm />} />
            <Route path="/finance/contracts/:contractId" element={<ContractDetail />} />
            <Route path="/finance/invoices" element={<InvoicesList />} />
            <Route path="/finance/invoices/:invoiceId" element={<InvoiceDetail />} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return calls
}

const FULL = ['finance.contract_view', 'finance.contract_create', 'finance.contract_cancel', 'finance.invoice_view', 'finance.invoice_create', 'finance.payment_view', 'finance.payment_record', 'finance.refund_view', 'finance.refund_create', 'enrollments.view']

describe('Contracts', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders the contracts list', async () => {
    seedBackend(['finance.contract_view'])
    render(
      <MemoryRouter initialEntries={['/finance/contracts']}>
        <AuthProvider><Harness><ContractsList /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Active')).toBeTruthy())
    expect(screen.getByText('DZD')).toBeTruthy()
  })

  it('submits the certified ContractCreate payload (no tenant_id) and navigates', async () => {
    const calls = renderAt('/finance/contracts/new', <ContractForm />, FULL)
    await waitFor(() => expect(screen.getByRole('option', { name: 'Enrollment · Active' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Enrollment'), { target: { value: ENROLLMENT } })
    fireEvent.change(screen.getByLabelText('Base amount'), { target: { value: '1000' } })
    fireEvent.change(screen.getByLabelText('Due date'), { target: { value: '2026-10-01' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create contract' }))
    await waitFor(() => expect(screen.getByText('Active')).toBeTruthy())
    const post = calls.filter((c) => c.url === '/finance/contracts' && c.init?.method === 'POST')
    expect(post.length).toBe(1)
    const body = JSON.parse(String(post[0].init!.body))
    expect(body).toMatchObject({
      enrollment_id: ENROLLMENT, currency: 'DZD', base_amount: 1000,
      discount_amount: 0, registration_fee: 0, due_date: '2026-10-01',
    })
    expect(body).not.toHaveProperty('tenant_id')
    expect(body).not.toHaveProperty('monthly_amount')
  })

  it('sends monthly_amount when set, enabling monthly billing (ADR-048)', async () => {
    const calls = renderAt('/finance/contracts/new', <ContractForm />, FULL)
    await waitFor(() => expect(screen.getByRole('option', { name: 'Enrollment · Active' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Enrollment'), { target: { value: ENROLLMENT } })
    fireEvent.change(screen.getByLabelText('Base amount'), { target: { value: '1000' } })
    fireEvent.change(screen.getByLabelText('Monthly amount (optional)'), { target: { value: '3000' } })
    fireEvent.change(screen.getByLabelText('Due date'), { target: { value: '2026-10-01' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create contract' }))
    await waitFor(() => expect(screen.getByText('Active')).toBeTruthy())
    const post = calls.filter((c) => c.url === '/finance/contracts' && c.init?.method === 'POST')
    expect(post.length).toBe(1)
    expect(JSON.parse(String(post[0].init!.body))).toMatchObject({
      enrollment_id: ENROLLMENT, base_amount: 1000, monthly_amount: 3000,
    })
  })

  it('validates amounts and total client-side without calling the API', async () => {
    const calls = renderAt('/finance/contracts/new', <ContractForm />, FULL)
    await waitFor(() => expect(screen.getByRole('option', { name: 'Enrollment · Active' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Enrollment'), { target: { value: ENROLLMENT } })
    fireEvent.change(screen.getByLabelText('Base amount'), { target: { value: '100' } })
    fireEvent.change(screen.getByLabelText('Discount'), { target: { value: '200' } })
    fireEvent.change(screen.getByLabelText('Due date'), { target: { value: '2026-10-01' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create contract' }))
    await waitFor(() => expect(screen.getByText(/Total \(base − discount \+ fee\) cannot be negative/)).toBeTruthy())
    expect(calls.filter((c) => c.url === '/finance/contracts' && c.init?.method === 'POST').length).toBe(0)
  })

  it('requires a reason before sending a discount and carries it in the payload (P2)', async () => {
    const calls = renderAt('/finance/contracts/new', <ContractForm />, FULL)
    await waitFor(() => expect(screen.getByRole('option', { name: 'Enrollment · Active' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Enrollment'), { target: { value: ENROLLMENT } })
    fireEvent.change(screen.getByLabelText('Base amount'), { target: { value: '1000' } })
    fireEvent.change(screen.getByLabelText('Discount'), { target: { value: '100' } })
    fireEvent.change(screen.getByLabelText('Due date'), { target: { value: '2026-10-01' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create contract' }))
    await waitFor(() => expect(screen.getByText(/A discount needs a reason/)).toBeTruthy())
    // No write while the reason is missing.
    expect(calls.filter((c) => c.url === '/finance/contracts' && c.init?.method === 'POST').length).toBe(0)

    fireEvent.change(screen.getByLabelText(/Discount reason/), { target: { value: 'Sibling discount' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create contract' }))
    await waitFor(() => expect(screen.getByText('Active')).toBeTruthy())
    const post = calls.filter((c) => c.url === '/finance/contracts' && c.init?.method === 'POST')
    expect(post.length).toBe(1)
    const body = JSON.parse(String(post[0].init!.body))
    expect(body).toMatchObject({ discount_amount: 100, discount_reason: 'Sibling discount' })
    expect(body).not.toHaveProperty('discount_actor_id')
  })

  it('shows the recorded discount reason on the contract detail (P2)', async () => {
    renderAt(`/finance/contracts/${CONTRACT}`, <ContractDetail />, FULL, { contract: { discount_amount: '100.00', discount_reason: 'Sibling discount' } })
    await waitFor(() => expect(screen.getByText('INV-0001')).toBeTruthy())
    expect(screen.getByText('Discount reason')).toBeTruthy()
    expect(screen.getByText('Sibling discount')).toBeTruthy()
  })

  it('shows invoices on detail and cancels ACTIVE contracts with confirmation', async () => {
    const calls = renderAt(`/finance/contracts/${CONTRACT}`, <ContractDetail />, FULL)
    await waitFor(() => expect(screen.getByText('INV-0001')).toBeTruthy())
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    fireEvent.click(screen.getByRole('button', { name: 'Cancel contract' }))
    await waitFor(() => expect(calls.some((c) => c.url.includes(`/finance/contracts/${CONTRACT}/cancel`))).toBe(true))
  })

  it('gates create without finance.contract_create', async () => {
    renderAt('/finance/contracts/new', <ContractForm />, ['finance.contract_view'])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })

  // ACT-29 — the RECEIVING END of the enrollment → finance handoff. The handoff
  // is a link: opening this form reads, and writes nothing.
  it('prefills the enrollment handed off from the enrollment card, reading it by id', async () => {
    const calls = renderAt(`/finance/contracts/new?enrollment_id=${ENROLLMENT}`, <ContractForm />, FULL, { enrollmentInList: false })
    await waitFor(() => expect(screen.getByRole('option', { name: 'ENR-2026-0007 · L1 Beginner 1 · Active' })).toBeTruthy())
    // Preselected, so the operator does not pick the enrollment again.
    expect((screen.getByLabelText('Enrollment') as HTMLSelectElement).value).toBe(ENROLLMENT)
    // Read by id — the paged list above answered with nothing.
    expect(calls.some((c) => c.url === `/enrollments/${ENROLLMENT}`)).toBe(true)
    expect(screen.getByText(/Handed off from enrollment ENR-2026-0007/)).toBeTruthy()
    expect(screen.getByText(/no price is suggested/)).toBeTruthy()
    // Human-readable status, never the enum token, and never the raw id.
    expect(screen.queryByText(/ACTIVE/)).toBeNull()
    expect(screen.queryByText(new RegExp(ENROLLMENT))).toBeNull()
  })

  it('writes nothing — no contract, no invoice, no payment — merely by opening the handoff', async () => {
    const calls = renderAt(`/finance/contracts/new?enrollment_id=${ENROLLMENT}`, <ContractForm />, FULL)
    await waitFor(() => expect(screen.getByText(/Handed off from enrollment/)).toBeTruthy())
    const writes = calls.filter((c) => (c.init?.method ?? 'GET') !== 'GET' && !c.url.includes('/auth/'))
    expect(writes).toEqual([])
    // No price is suggested, computed or remembered — GD-8 / CR-13 are undecided.
    expect((screen.getByLabelText('Base amount') as HTMLInputElement).value).toBe('')
  })

  it('offers the existing contract instead of a second one for the same enrollment', async () => {
    const calls = renderAt(`/finance/contracts/new?enrollment_id=${ENROLLMENT}`, <ContractForm />, FULL, { contractForEnrollment: true })
    await waitFor(() => expect(screen.getByText(/already has a contract/)).toBeTruthy())
    expect(screen.getByRole('link', { name: 'Open it' }).getAttribute('href')).toBe(`/finance/contracts/${CONTRACT}`)
    const submit = screen.getByRole('button', { name: 'Create contract' }) as HTMLButtonElement
    expect(submit.disabled).toBe(true)
    fireEvent.click(submit)
    expect(calls.filter((c) => c.url === '/finance/contracts' && c.init?.method === 'POST').length).toBe(0)
  })

  it('names finance.invoice_create up front, because creating the contract issues its invoice', async () => {
    renderAt('/finance/contracts/new', <ContractForm />, ['finance.contract_view', 'finance.contract_create', 'enrollments.view'])
    await waitFor(() => expect(screen.getByText(/also issues its first invoice/)).toBeTruthy())
    expect((screen.getByRole('button', { name: 'Create contract' }) as HTMLButtonElement).disabled).toBe(true)
  })
})

describe('Invoices + Payments + Refunds', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders the invoices list', async () => {
    seedBackend(['finance.invoice_view'])
    render(
      <MemoryRouter initialEntries={['/finance/invoices']}>
        <AuthProvider><Harness><InvoicesList /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('INV-0001')).toBeTruthy())
    expect(screen.getByText('Pending')).toBeTruthy()
  })

  it('shows the billing period and the derived overdue badge only when due', async () => {
    seedBackend(['finance.invoice_view'], {
      invoice: { due_date: '2000-01-01', period_start: '2026-12-01', period_end: '2026-12-31' },
    })
    render(
      <MemoryRouter initialEntries={['/finance/invoices']}>
        <AuthProvider><Harness><InvoicesList /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('2026-12-01 → 2026-12-31')).toBeTruthy())
    expect(screen.getByText('Overdue', { selector: 'span.badge' })).toBeTruthy()
  })

  it('does not call a future invoice overdue', async () => {
    seedBackend(['finance.invoice_view'], {
      invoice: { due_date: '2999-01-01', period_start: '2026-12-01', period_end: '2026-12-31' },
    })
    render(
      <MemoryRouter initialEntries={['/finance/invoices']}>
        <AuthProvider><Harness><InvoicesList /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('2026-12-01 → 2026-12-31')).toBeTruthy())
    expect(screen.queryByText('Overdue', { selector: 'span.badge' })).toBeNull()
  })

  it('records a payment with the certified payload', async () => {
    const calls = renderAt(`/finance/invoices/${INVOICE}`, <InvoiceDetail />, FULL)
    await waitFor(() => expect(screen.getByText('Invoice INV-0001')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Amount'), { target: { value: '500' } })
    fireEvent.change(screen.getByLabelText('Method'), { target: { value: 'CASH' } })
    fireEvent.change(screen.getByLabelText('Reference'), { target: { value: 'R-1' } })
    fireEvent.click(screen.getByRole('button', { name: 'Record payment' }))
    await waitFor(() => expect(calls.some((c) => c.url.includes(`/finance/invoices/${INVOICE}/payments`) && c.init?.method === 'POST')).toBe(true))
  })

  it('records a refund with the certified payload (reason + idempotency key required)', async () => {
    const calls = renderAt(`/finance/invoices/${INVOICE}`, <InvoiceDetail />, FULL)
    await waitFor(() => expect(screen.getByText('Invoice INV-0001')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Refund amount'), { target: { value: '200' } })
    fireEvent.change(screen.getByLabelText('Reason (required)'), { target: { value: 'Overpaid' } })
    fireEvent.change(screen.getByLabelText('Idempotency key (required)'), { target: { value: 'idem-1' } })
    fireEvent.click(screen.getByRole('button', { name: 'Record refund' }))
    await waitFor(() => expect(calls.some((c) => c.url === '/finance/refunds' && c.init?.method === 'POST')).toBe(true))
  })

  it('renders the invoice lines and totals them to the amount (P2)', async () => {
    renderAt(`/finance/invoices/${INVOICE}`, <InvoiceDetail />, FULL, {
      invoice: {
        amount: '950.00', balance: '950.00',
        lines: [
          { id: 'ln-1', invoice_id: INVOICE, line_type: 'TUITION', amount: '900.00', description: null },
          { id: 'ln-2', invoice_id: INVOICE, line_type: 'REGISTRATION', amount: '50.00', description: null },
        ],
      },
    })
    await waitFor(() => expect(screen.getByText('Invoice INV-0001')).toBeTruthy())
    expect(screen.getByText('Lines')).toBeTruthy()
    expect(screen.getByText('Tuition')).toBeTruthy()
    expect(screen.getByText('Registration')).toBeTruthy()
    // One "Total" row, reading the invoice's own amount.
    expect(screen.getByText('Total')).toBeTruthy()
    expect(screen.getAllByText('950 DA').length).toBeGreaterThan(0)
  })

  it('hides payment/refund forms without the permissions', async () => {
    renderAt(`/finance/invoices/${INVOICE}`, <InvoiceDetail />, ['finance.invoice_view'])
    await waitFor(() => expect(screen.getByText('Invoice INV-0001')).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Record payment' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Record refund' })).toBeNull()
  })
})
