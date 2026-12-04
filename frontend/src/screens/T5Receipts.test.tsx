import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import ReceiptsList from './ReceiptsList'
import ReceiptDetail from './ReceiptDetail'

// ADR-045 T5 — Payment Receipt UI (immutable receipts; manual print).

const RECEIPT = {
  id: 'rc-1', school_id: 't1', document_type: 'payment_receipt',
  source_ref: 'pay-1', snapshot_id: 'snap-1',
  sha256: 'b'.repeat(64), mime: 'text/html', size: 88,
  lifecycle: 'GENERATED', generated_at: '2026-09-01T10:00:00Z',
  generated_by: 'u1', finalized_at: null, finalized_by: null,
  created_at: '2026-09-01T10:00:00Z',
}

const CONFIG = {
  id: 'cfg-1', school_id: 't1', template_id: 'tpl-1', template_version: 1,
  locale: null, numbering_enabled: false, numbering_prefix: 'REC-', next_sequence: 1,
}

const PERMS = ['receipt.view', 'receipt.generate', 'receipt.download']

function seedBackend(permissions: string[], opts: { failList?: boolean } = {}) {
  const calls: { url: string; init?: RequestInit }[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    calls.push({ url: u, init })
    if (u.endsWith('/auth/login')) {
      return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    }
    if (u.endsWith('/users/me')) {
      return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['School Admin'], permissions, tenant_id: 't1' }) } as Response
    }
    if (u.endsWith('/receipts/config') && init?.method === 'PUT') {
      return { ok: true, status: 200, json: async () => ({ ...CONFIG, numbering_enabled: true, next_sequence: 2 }) } as Response
    }
    if (u.endsWith('/receipts/config')) {
      return { ok: true, status: 200, json: async () => CONFIG } as Response
    }
    if (u.endsWith('/receipts/rc-1/download')) {
      return { ok: true, status: 200, blob: async () => new Blob(['<html>Receipt</html>'], { type: 'text/html' }) } as unknown as Response
    }
    if (u.endsWith('/receipts/rc-1')) {
      return { ok: true, status: 200, json: async () => RECEIPT } as Response
    }
    if (u.endsWith('/receipts')) {
      if (opts.failList) {
        return {
          ok: false,
          status: 404,
          json: async () => ({ detail: { code: 'NOT_FOUND', message: 'Receipts are unavailable' } }),
        } as Response
      }
      return { ok: true, status: 200, json: async () => ([RECEIPT]) } as Response
    }
    if (u.endsWith('/templates')) {
      return { ok: true, status: 200, json: async () => ([{ id: 'tpl-1', school_id: 't1', code: 'receipt', name: 'Receipt', is_active: true, created_at: null, updated_at: null }]) } as Response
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
      <button data-testid="do-login" onClick={() => void login('admin@example.com', 'password1')}>login</button>
      {children}
    </div>
  )
}

beforeEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('ReceiptsList', () => {
  it('lists immutable receipts with payment ref + config form', async () => {
    seedBackend(PERMS)
    render(
      <MemoryRouter initialEntries={['/receipts']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/receipts" element={<ReceiptsList />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText(/Receipt — /)).toBeTruthy())
    // Raw receipt/payment UUIDs must not be user-facing labels.
    expect(screen.queryByText(/rc-1/)).toBeNull()
    expect(screen.queryByText('pay-1')).toBeNull()
    expect(screen.getByText('GENERATED')).toBeTruthy()
    expect(screen.getByText('Receipt configuration')).toBeTruthy()
    expect(screen.getByText(/numbering disabled/)).toBeTruthy()
  })

  it('surfaces a failed receipt list as an error, not a forever-loading or empty list (P2-5)', async () => {
    seedBackend(PERMS, { failList: true })
    render(
      <MemoryRouter initialEntries={['/receipts']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/receipts" element={<ReceiptsList />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Receipts are unavailable'))
    // The three states stay distinct: a failed read is neither "still loading"
    // nor "there is nothing here".
    expect(screen.queryByText('Loading receipts…')).toBeNull()
    expect(screen.queryByText('No receipts')).toBeNull()
  })

  it('saves the receipt configuration', async () => {
    const calls = seedBackend(PERMS)
    render(
      <MemoryRouter initialEntries={['/receipts']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/receipts" element={<ReceiptsList />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText(/Receipt template/)).toBeTruthy())
    fireEvent.change(screen.getByLabelText(/Receipt template/), { target: { value: 'tpl-1' } })
    fireEvent.change(screen.getByLabelText(/Numbering/), { target: { value: 'true' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save configuration' }))
    await waitFor(() => expect(screen.getByText(/numbering REC-/)).toBeTruthy())
    const put = calls.find((c) => c.url.endsWith('/receipts/config') && c.init?.method === 'PUT')
    expect(put).toBeTruthy()
    const body = JSON.parse(String(put?.init?.body ?? '{}'))
    expect(body).toMatchObject({ template_id: 'tpl-1', numbering_enabled: true })
  })
})

describe('ReceiptDetail', () => {
  it('shows payment ref + integrity + manual print (never auto-print)', async () => {
    seedBackend(PERMS)
    render(
      <MemoryRouter initialEntries={['/receipts/rc-1']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/receipts/:receiptId" element={<ReceiptDetail />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText(/bbbbbbbbbbbb/)).toBeTruthy())
    expect(screen.queryByText('pay-1')).toBeNull()
    expect(screen.getByRole('button', { name: 'Print' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Download' })).toBeTruthy()
    expect(screen.getByText(/manual browser action and never modifies the payment/)).toBeTruthy()
  })
})
