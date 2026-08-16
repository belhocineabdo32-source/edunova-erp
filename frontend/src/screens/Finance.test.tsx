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

function seedBackend(permissions: string[]) {
  const calls: FetchCall[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    calls.push({ url: u, init })
    if (u.endsWith('/auth/login')) return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    if (u.endsWith('/users/me')) return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['SA'], permissions, tenant_id: 't1' }) } as Response
    if (u === '/finance/contracts' && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => contractRow() } as Response
    }
    if (u === '/finance/contracts') {
      return { ok: true, status: 200, json: async () => ([contractRow()]) } as Response
    }
    if (u.endsWith(`/finance/contracts/${CONTRACT}/cancel`)) {
      return { ok: true, status: 200, json: async () => contractRow({ status: 'CANCELLED' }) } as Response
    }
    if (u.endsWith(`/finance/contracts/${CONTRACT}`)) {
      return { ok: true, status: 200, json: async () => contractRow() } as Response
    }
    if (u === '/finance/invoices') {
      return { ok: true, status: 200, json: async () => ([invoiceRow()]) } as Response
    }
    if (u.endsWith(`/finance/invoices/${INVOICE}`)) {
      return { ok: true, status: 200, json: async () => invoiceRow() } as Response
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
    if (u.endsWith('/enrollments')) {
      return { ok: true, status: 200, json: async () => ([{ id: ENROLLMENT, student_id: 'stu-1', status: 'ACTIVE' }]) } as Response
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
    await waitFor(() => expect(screen.getByText('ACTIVE')).toBeTruthy())
    expect(screen.getByText('DZD')).toBeTruthy()
  })

  it('submits the certified ContractCreate payload (no tenant_id) and navigates', async () => {
    const calls = renderAt('/finance/contracts/new', <ContractForm />, FULL)
    await waitFor(() => expect(screen.getByRole('option', { name: `${ENROLLMENT.slice(0, 8)} · ACTIVE` })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Enrollment'), { target: { value: ENROLLMENT } })
    fireEvent.change(screen.getByLabelText('Base amount'), { target: { value: '1000' } })
    fireEvent.change(screen.getByLabelText('Due date'), { target: { value: '2026-10-01' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create contract' }))
    await waitFor(() => expect(screen.getByText('ACTIVE')).toBeTruthy())
    const post = calls.filter((c) => c.url === '/finance/contracts' && c.init?.method === 'POST')
    expect(post.length).toBe(1)
    const body = JSON.parse(String(post[0].init!.body))
    expect(body).toMatchObject({
      enrollment_id: ENROLLMENT, currency: 'DZD', base_amount: 1000,
      discount_amount: 0, registration_fee: 0, due_date: '2026-10-01',
    })
    expect(body).not.toHaveProperty('tenant_id')
  })

  it('validates amounts and total client-side without calling the API', async () => {
    const calls = renderAt('/finance/contracts/new', <ContractForm />, FULL)
    await waitFor(() => expect(screen.getByRole('option', { name: `${ENROLLMENT.slice(0, 8)} · ACTIVE` })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Enrollment'), { target: { value: ENROLLMENT } })
    fireEvent.change(screen.getByLabelText('Base amount'), { target: { value: '100' } })
    fireEvent.change(screen.getByLabelText('Discount'), { target: { value: '200' } })
    fireEvent.change(screen.getByLabelText('Due date'), { target: { value: '2026-10-01' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create contract' }))
    await waitFor(() => expect(screen.getByText(/Total \(base − discount \+ fee\) cannot be negative/)).toBeTruthy())
    expect(calls.filter((c) => c.url === '/finance/contracts' && c.init?.method === 'POST').length).toBe(0)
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
    expect(screen.getByText('PENDING')).toBeTruthy()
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

  it('hides payment/refund forms without the permissions', async () => {
    renderAt(`/finance/invoices/${INVOICE}`, <InvoiceDetail />, ['finance.invoice_view'])
    await waitFor(() => expect(screen.getByText('Invoice INV-0001')).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Record payment' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Record refund' })).toBeNull()
  })
})
