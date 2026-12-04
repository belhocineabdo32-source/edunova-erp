import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import ContractsList from './ContractsList'

// CAP-02 / PA-01 P2-4 — the contracts screen resolves a student name through
// the enrollment list. That list is paged (default 20, maximum 100), so a
// single unpaged read resolves only the first page and every later contract
// renders as "Contract — <date>" although its student exists. This pins the
// whole-list walk, using the first row of page two as the contract's enrollment.

const CONTRACT = 'con-101'
const ENROLLMENT = 'enr-101'
const STUDENT = 'stu-101'
const PERMISSIONS = ['finance.contract_view', 'enrollments.view', 'students.view']

interface FetchCall {
  url: string
}

function pageRows<T>(make: (index: number) => T, offset: number, total: number): T[] {
  const start = offset
  const end = Math.min(offset + 100, total)
  return Array.from({ length: Math.max(0, end - start) }, (_, i) => make(start + i))
}

function seedBackend() {
  const calls: FetchCall[] = []
  const json = (data: unknown) => ({ ok: true, status: 200, json: async () => data }) as Response

  const fetchMock = vi.fn(async (url: RequestInfo) => {
    const raw = String(url)
    calls.push({ url: raw })
    const parsed = new URL(raw, 'http://localhost')
    const path = parsed.pathname
    const offset = Number(parsed.searchParams.get('offset') ?? '0')

    if (path.endsWith('/auth/login')) return json({ access_token: 'tok', refresh_token: 'rt' })
    if (path.endsWith('/users/me')) {
      return json({ user_id: 'u1', roles: ['SA'], permissions: PERMISSIONS, tenant_id: 't1' })
    }
    if (path === '/finance/contracts') {
      return json([{
        id: CONTRACT, school_id: 'sch-1', enrollment_id: ENROLLMENT, currency: 'DZD',
        base_amount: '50000.00', discount_amount: '0.00', registration_fee: '0.00',
        status: 'ACTIVE', invoices: [],
      }])
    }
    if (path === '/enrollments') {
      // The contract's enrollment is the 101st row: the first page cannot
      // contain it, which is exactly the production shape the audit observed.
      if (offset === 0) return json(pageRows((i) => ({ id: `enr-${i}`, student_id: `stu-${i}`, status: 'ACTIVE' }), 0, 100))
      return json([{ id: ENROLLMENT, student_id: STUDENT, status: 'ACTIVE' }])
    }
    if (path === '/students') {
      if (offset === 0) {
        return json(pageRows((i) => ({ id: `stu-${i}`, first_name: `Student ${i}`, last_name: 'Earlier' }), 0, 100))
      }
      return json([{ id: STUDENT, first_name: 'Page', last_name: 'Two', student_code: 'STU-101' }])
    }
    return json({})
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

describe('ContractsList — student resolution across pages (CAP-02)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('resolves a contract whose enrollment is on the second page', async () => {
    const calls = seedBackend()
    render(
      <MemoryRouter initialEntries={['/finance/contracts']}>
        <AuthProvider><Harness><ContractsList /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))

    await waitFor(() => expect(screen.getByRole('link', { name: 'Page Two' })).toBeTruthy())
    expect(screen.queryByText(/^Contract —/)).toBeNull()
    expect(calls.some((c) => c.url.includes('/enrollments') && c.url.includes('offset=100'))).toBe(true)
    expect(calls.some((c) => c.url.includes('/students') && c.url.includes('offset=100'))).toBe(true)
  })
})
