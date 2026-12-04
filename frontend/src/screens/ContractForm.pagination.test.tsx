import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import ContractForm from './ContractForm'

// CAP-02 — the contract form's enrollment and student reads are paged
// (default 20, maximum 100). A single unpaged read offers only the first page
// of enrollments, so an enrollment past it cannot be chosen at all, and its
// student resolves to the number instead of a name. Both walks are pinned here
// through a row that only exists on page two.

const TARGET = 'enr-101'
const STUDENT = 'stu-101'
const PERMISSIONS = [
  'finance.contract_view', 'finance.contract_create', 'finance.invoice_create',
  'enrollments.view', 'students.view',
]

interface FetchCall {
  url: string
}

function rows<T>(make: (index: number) => T, count: number): T[] {
  return Array.from({ length: count }, (_, i) => make(i))
}

function seedBackend() {
  const calls: FetchCall[] = []
  const json = (data: unknown, status = 200) =>
    ({ ok: status < 400, status, json: async () => data }) as Response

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
    if (path === '/enrollments') {
      if (offset === 0) {
        return json(rows((i) => ({
          id: `enr-${i}`, student_id: `stu-${i}`, status: 'ACTIVE',
          level_code: 'L1', level_name: 'Level 1',
        }), 100))
      }
      return json([{
        id: TARGET, student_id: STUDENT, status: 'ACTIVE',
        level_code: 'L3', level_name: 'Level 3',
      }])
    }
    if (path === '/students') {
      if (offset === 0) {
        return json(rows((i) => ({ id: `stu-${i}`, first_name: `Student ${i}`, last_name: 'Earlier' }), 100))
      }
      return json([{ id: STUDENT, first_name: 'Zahra', last_name: 'Late', student_code: 'STU-101' }])
    }
    // Contract-by-enrollment, currency and any other probe: an honest "none".
    return json({}, 404)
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

describe('ContractForm — the enrollment picker spans every page (CAP-02)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('offers an enrollment from page two and resolves its student name', async () => {
    const calls = seedBackend()
    render(
      <MemoryRouter initialEntries={['/finance/contracts/new']}>
        <AuthProvider><Harness><ContractForm /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))

    await waitFor(() => expect(screen.getByRole('option', { name: /Zahra Late/ })).toBeTruthy())
    expect(screen.getByRole('option', { name: /Zahra Late/ }).getAttribute('value')).toBe(TARGET)
    expect(calls.some((c) => c.url.includes('/enrollments') && c.url.includes('offset=100'))).toBe(true)
    expect(calls.some((c) => c.url.includes('/students') && c.url.includes('offset=100'))).toBe(true)
  })
})
