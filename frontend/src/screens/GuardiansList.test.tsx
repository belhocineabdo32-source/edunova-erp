import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import GuardiansList from './GuardiansList'

// Test doubles mirror the real route resolution: business routes are fetched
// WITHOUT the /api/v1 prefix (resolvePath strips it for non-identity routes).
const GUARDIANS = [
  { id: 'g-1', full_name: 'John Smith', full_name_ar: null, phone: '0550123456' },
  { id: 'g-2', full_name: 'Jane Doe', full_name_ar: 'جين دو', phone: '0550789012' },
  { id: 'g-3', full_name: 'Bob Johnson', full_name_ar: null, phone: '0661122334' },
]

function seedFetch(permissions: string[], rows: unknown[] = GUARDIANS) {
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
    if (u.startsWith('/guardians')) {
      // The list endpoint always returns a flat array — no total metadata.
      const qs = new URLSearchParams(u.split('?')[1] ?? '')
      const q = qs.get('q')
      const limit = Number(qs.get('limit') ?? 20)
      const offset = Number(qs.get('offset') ?? 0)
      let pool = rows as Array<Record<string, string | null>>
      if (q) {
        // Backend semantics: search matches name/phone.
        pool = pool.filter((g) => (g.full_name ?? '').toLowerCase().includes(q.toLowerCase()) || (g.phone ?? '').includes(q))
      }
      return { ok: true, status: 200, json: async () => pool.slice(offset, offset + limit) } as Response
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

function renderList(permissions: string[], rows?: unknown[]) {
  const calls = seedFetch(permissions, rows)
  render(
    <MemoryRouter>
      <AuthProvider>
        <Harness>
          <GuardiansList />
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
  return calls
}

const guardianCalls = (calls: string[]) => calls.filter((u) => u.startsWith('/guardians'))

describe('GuardiansList (full list browse/search/paginate)', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('loads the first page of guardians automatically — no search term entered', async () => {
    const calls = renderList(['students.view'])
    await waitFor(() => expect(screen.getByText('John Smith')).toBeTruthy())
    expect(screen.getByText('Jane Doe')).toBeTruthy()
    expect(screen.getByText('Bob Johnson')).toBeTruthy()
    const gcalls = guardianCalls(calls)
    expect(gcalls.length).toBeGreaterThan(0)
    // The initial browse request is explicit limit=20&offset=0 with no q.
    expect(gcalls[0]).toContain('limit=20')
    expect(gcalls[0]).toContain('offset=0')
    expect(gcalls[0]).not.toContain('q=')
  })

  it('replaces the old search-only empty message entirely', async () => {
    renderList(['students.view'])
    await waitFor(() => expect(screen.getByText('John Smith')).toBeTruthy())
    expect(screen.queryByText(/There is no full guardian list to browse/i)).toBeNull()
    expect(screen.queryByText(/no full guardian list/i)).toBeNull()
  })

  it('sends q to the backend on search (server-side search)', async () => {
    const calls = renderList(['students.view'])
    await waitFor(() => expect(screen.getByText('John Smith')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Search guardians'), { target: { value: 'smith' } })
    fireEvent.click(screen.getByText('Search'))
    // Smith matches only John Smith server-side.
    await waitFor(() => expect(screen.getByText(/Search results/)).toBeTruthy())
    expect(screen.getByText('John Smith')).toBeTruthy()
    expect(screen.queryByText('Jane Doe')).toBeNull()
    expect(screen.queryByText('Bob Johnson')).toBeNull()
    // The request carries q with the bounded search limit (no offset needed for a single server page).
    const searchCalls = calls.filter((u) => u.startsWith('/guardians') && u.includes('q='))
    expect(searchCalls.length).toBeGreaterThan(0)
    const last = searchCalls[searchCalls.length - 1]
    expect(last).toContain('q=smith')
    expect(last).toContain('limit=50')
  })

  it('does not filter client-side — a search returns only what the server sent', async () => {
    const calls = renderList(['students.view'])
    await waitFor(() => expect(screen.getByText('John Smith')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Search guardians'), { target: { value: 'jane' } })
    fireEvent.click(screen.getByText('Search'))
    await waitFor(() => expect(screen.getByText('Jane Doe')).toBeTruthy())
    expect(screen.queryByText('John Smith')).toBeNull()
    expect(screen.queryByText('Bob Johnson')).toBeNull()
    // And a no-match term shows the zero-results state.
    fireEvent.change(screen.getByLabelText('Search guardians'), { target: { value: 'zzz' } })
    fireEvent.click(screen.getByText('Search'))
    await waitFor(() => expect(screen.getByText(/No guardians match "zzz"/)).toBeTruthy())
    expect(guardianCalls(calls).some((u) => u.includes('q=zzz'))).toBe(true)
  })

  it('clearing the search returns to the browse table', async () => {
    renderList(['students.view'])
    await waitFor(() => expect(screen.getByText('John Smith')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Search guardians'), { target: { value: 'jane' } })
    fireEvent.click(screen.getByText('Search'))
    await waitFor(() => expect(screen.getByText('Jane Doe')).toBeTruthy())
    fireEvent.click(screen.getByText('Clear search'))
    await waitFor(() => expect(screen.getByText('John Smith')).toBeTruthy())
    expect(screen.getByText('Bob Johnson')).toBeTruthy()
    // Back on the browse table heading.
    expect(screen.getByText('All Guardians')).toBeTruthy()
  })

  it('shows the correct empty state when no guardians are registered', async () => {
    const calls = renderList(['students.view', 'students.create'], [])
    await waitFor(() => expect(screen.getByText(/No guardians registered yet/)).toBeTruthy())
    // Browse request still fires against an empty tenant.
    expect(guardianCalls(calls).length).toBeGreaterThan(0)
    expect(screen.getByText('+ New Guardian')).toBeTruthy()
  })

  it('keeps "Register a new guardian" capability available via + New Guardian', async () => {
    renderList(['students.view', 'students.create'])
    await waitFor(() => expect(screen.getByText('John Smith')).toBeTruthy())
    fireEvent.click(screen.getByText('+ New Guardian'))
    // The panel header announces the register capability (GuardianPicker's own
    // identical button text lives inside the panel too, hence the header query).
    expect(screen.getByRole('heading', { name: 'Register a new guardian' })).toBeTruthy()
  })

  it('does not show the + New Guardian action without students.create', async () => {
    renderList(['students.view'])
    await waitFor(() => expect(screen.getByText('John Smith')).toBeTruthy())
    expect(screen.queryByText('+ New Guardian')).toBeNull()
  })

  it('each row View navigates to the existing GuardianDetail route', async () => {
    renderList(['students.view'])
    await waitFor(() => expect(screen.getByText('John Smith')).toBeTruthy())
    const viewLinks = screen.getAllByText('View')
    expect(viewLinks.length).toBe(3)
    expect((viewLinks[0].closest('a') as HTMLAnchorElement).getAttribute('href')).toBe('/guardians/g-1')
  })

  it('browses pages through limit/offset — no fabricated total', async () => {
    const many = Array.from({ length: 25 }, (_, i) => ({
      id: `g-${i + 1}`,
      full_name: `Guardian ${i + 1}`,
      full_name_ar: null,
      phone: `0550000${i}`,
    }))
    const calls = renderList(['students.view'], many)
    await waitFor(() => expect(screen.getByText('Guardian 1')).toBeTruthy())
    // No total metadata exists — the pager must not invent "of N".
    expect(screen.queryByText(/of 25/)).toBeNull()
    // Page 0 is full (20 rows) so Next exists; only the first 20 show.
    expect(screen.getByText('Guardian 20')).toBeTruthy()
    expect(screen.queryByText('Guardian 21')).toBeNull()
    fireEvent.click(screen.getByText('Next ›'))
    await waitFor(() => expect(screen.getByText('Guardian 21')).toBeTruthy())
    const offsetCalls = calls.filter((u) => u.startsWith('/guardians') && u.includes('offset=20'))
    expect(offsetCalls.length).toBeGreaterThan(0)
    fireEvent.click(screen.getByText('‹ Prev'))
    await waitFor(() => expect(screen.getByText('Guardian 1')).toBeTruthy())
    expect(screen.getByText('Guardian 20')).toBeTruthy()
  })
})