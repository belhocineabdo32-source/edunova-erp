import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import BillingPeriods from './BillingPeriods'

// ADR-048 — manual monthly issuance. Preview is a dry_run (read-only) and
// the issue call is the same endpoint with dry_run false.

const PERIOD = '2026-12'
const URL = `/finance/billing-periods/${PERIOD}/invoices`

const PREVIEW = {
  period: PERIOD,
  period_start: '2026-12-01',
  period_end: '2026-12-31',
  dry_run: true,
  issued: 0,
  skipped_existing: 1,
  skipped_not_active: 2,
  invoices: [],
  preview: [
    {
      contract_id: 'con-1', number: 'INV-CON1-202612', amount: '1000.00',
      due_date: '2026-12-16', period_start: '2026-12-01', period_end: '2026-12-31',
    },
  ],
}

const ISSUED = {
  ...PREVIEW,
  dry_run: false,
  issued: 1,
  invoices: [
    {
      id: 'inv-1', contract_id: 'con-1', number: 'INV-CON1-202612',
      due_date: '2026-12-16', amount: '1000.00', balance: '1000.00',
      status: 'PENDING', period_start: '2026-12-01', period_end: '2026-12-31',
      payments: [],
    },
  ],
  preview: [],
}

function seed(permissions: string[], onIssue: (body: Record<string, unknown>) => void) {
  const calls: { url: string; init?: RequestInit }[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    calls.push({ url: u, init })
    const ok = (body: unknown) => ({ ok: true, status: 200, json: async () => body }) as Response
    if (u.endsWith('/auth/login')) return ok({ access_token: 't', refresh_token: 'r' })
    if (u.endsWith('/users/me')) return ok({ user_id: 'u', roles: ['SA'], permissions, tenant_id: 't' })
    if (u === URL && init?.method === 'POST') {
      const body = JSON.parse(String(init.body)) as Record<string, unknown>
      onIssue(body)
      return ok(body.dry_run === true ? PREVIEW : ISSUED)
    }
    return ok([])
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return calls
}

function Harness() {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('a@b.c', 'pw')}>login</button>
      <BillingPeriods />
    </div>
  )
}

function renderScreen(permissions: string[], onIssue: (body: Record<string, unknown>) => void) {
  const calls = seed(permissions, onIssue)
  render(
    <MemoryRouter>
      <AuthProvider><Harness /></AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return calls
}

async function setPeriod() {
  const input = await screen.findByLabelText('Period')
  fireEvent.change(input, { target: { value: PERIOD } })
  expect((input as HTMLInputElement).value).toBe(PERIOD)
}

describe('BillingPeriods', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('previews with dry_run true and writes nothing', async () => {
    const bodies: Record<string, unknown>[] = []
    const calls = renderScreen(['finance.invoice_create'], (b) => bodies.push(b))
    await setPeriod()
    fireEvent.click(screen.getByRole('button', { name: 'Preview' }))

    await waitFor(() => expect(screen.getByText('Preview — 2026-12')).toBeTruthy())
    expect(bodies).toEqual([{ dry_run: true }])
    expect(screen.getByText('INV-CON1-202612')).toBeTruthy()
    expect(screen.getByText(/already issued 1/)).toBeTruthy()
    expect(screen.getByText(/inactive 2/)).toBeTruthy()
    expect(calls.filter((c) => c.url === URL && c.init?.method === 'POST')).toHaveLength(1)
  })

  it('issues after confirmation with dry_run false', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    const bodies: Record<string, unknown>[] = []
    renderScreen(['finance.invoice_create'], (b) => bodies.push(b))
    await setPeriod()
    fireEvent.click(screen.getByRole('button', { name: 'Issue invoices' }))

    await waitFor(() => expect(screen.getByText('Issued — 2026-12')).toBeTruthy())
    expect(bodies).toEqual([{ dry_run: false }])
    expect(screen.getByRole('link', { name: 'Open invoices' }).getAttribute('href')).toBe('/finance/invoices')
  })

  it('does not issue when the confirmation is declined', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(false)
    const calls = renderScreen(['finance.invoice_create'], () => undefined)
    await setPeriod()
    fireEvent.click(screen.getByRole('button', { name: 'Issue invoices' }))

    expect(calls.filter((c) => c.url === URL && c.init?.method === 'POST')).toHaveLength(0)
    expect(screen.queryByText(/Issued —/)).toBeNull()
  })

  it('gates the screen without finance.invoice_create', async () => {
    renderScreen(['finance.invoice_view'], () => undefined)
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })
})
