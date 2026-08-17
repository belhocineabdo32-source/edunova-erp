import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import StudentsList from './StudentsList'

const STUDENTS = [
  { id: 'stu-1', student_code: 'STU-001', first_name: 'Ali', last_name: 'Benali', email: 'ali@example.com', phone: '0550123456', status: 'ACTIVE' },
  { id: 'stu-2', student_code: 'STU-002', first_name: 'Sara', last_name: 'Haddad', email: 'sara@example.com', status: 'ACTIVE' },
  { id: 'stu-3', student_code: 'STU-003', first_name: 'Omar', last_name: 'Haddad', guardian_name: 'Sami Haddad', guardian_phone: '0661111111', status: 'ACTIVE' },
]

function seedFetch(permissions: string[]) {
  const calls: string[] = []
  const fetchMock = vi.fn(async (url: RequestInfo) => {
    const u = String(url)
    calls.push(u)
    if (u.endsWith('/auth/login')) {
      return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    }
    if (u.endsWith('/users/me')) {
      return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['School Admin'], permissions, tenant_id: 't1' }) } as Response
    }
    if (u.startsWith('/students')) {
      // Only the first page carries data (mirrors a small school) so the
      // client-side composition sees each student exactly once.
      const qs = new URLSearchParams(u.split('?')[1] ?? '')
      if (qs.get('offset') !== '0') return { ok: true, status: 200, json: async () => [] } as Response
      return { ok: true, status: 200, json: async () => STUDENTS } as Response
    }
    return { ok: true, status: 200, json: async () => ({}) } as Response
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

function renderList(permissions: string[]) {
  const calls = seedFetch(permissions)
  render(
    <MemoryRouter>
      <AuthProvider>
        <Harness>
          <StudentsList />
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
  return calls
}

describe('StudentsList (honest client-side search)', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('lists students in browse mode (no query)', async () => {
    renderList(['students.view'])
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    expect(screen.getByText('Sara Haddad')).toBeTruthy()
    expect(screen.getByText('Omar Haddad')).toBeTruthy()
  })

  it('never sends the unsupported search parameter to the backend', async () => {
    const calls = renderList(['students.view'])
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    const studentCalls = calls.filter((u) => u.startsWith('/students'))
    expect(studentCalls.length).toBeGreaterThan(0)
    // UX-01: the backend list endpoint accepts limit/offset only — a `search`
    // parameter is a lie. It must never be sent.
    expect(studentCalls.every((u) => !u.includes('search='))).toBe(true)
  })

  it('filters results client-side while a search is active', async () => {
    renderList(['students.view'])
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Search students'), { target: { value: 'sara' } })
    await waitFor(() => expect(screen.getByText('Sara Haddad')).toBeTruthy(), { timeout: 2000 })
    expect(screen.queryByText('Ali Benali')).toBeNull()
    expect(screen.queryByText('Omar Haddad')).toBeNull()
  })

  it('matches by guardian name in search mode', async () => {
    renderList(['students.view'])
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Search students'), { target: { value: 'sami' } })
    await waitFor(() => expect(screen.getByText('Omar Haddad')).toBeTruthy(), { timeout: 2000 })
    expect(screen.queryByText('Ali Benali')).toBeNull()
  })

  it('shows an honest empty state for a non-matching search', async () => {
    renderList(['students.view'])
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Search students'), { target: { value: 'nobody' } })
    await waitFor(() => expect(screen.getByText(/No students match/)).toBeTruthy(), { timeout: 2000 })
  })

  it('clearing the query returns to the browse table', async () => {
    renderList(['students.view'])
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Search students'), { target: { value: 'sara' } })
    await waitFor(() => expect(screen.getByText('Sara Haddad')).toBeTruthy(), { timeout: 2000 })
    fireEvent.change(screen.getByLabelText('Search students'), { target: { value: '' } })
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy(), { timeout: 2000 })
  })
})