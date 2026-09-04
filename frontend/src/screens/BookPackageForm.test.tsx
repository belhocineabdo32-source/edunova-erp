import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes, useParams } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import BookPackageForm from './BookPackageForm'

const PRODUCTS = [
  { id: 'pv-1', entity_id: 'ent-1', level_id: 'level-a', source_book_id: 'src-1', source_title: 'MAS', name: 'Alpha', code: 'P-1', display_order: 1, scope_id: null, effective_from: '2026-08-17', status: 'ACTIVE', is_current: true, created_at: '', updated_at: '' },
  { id: 'pv-2', entity_id: 'ent-2', level_id: 'level-a', source_book_id: 'src-1', source_title: 'MAS', name: 'Beta', code: 'P-2', display_order: 2, scope_id: null, effective_from: '2026-08-17', status: 'ACTIVE', is_current: true, created_at: '', updated_at: '' },
]

function RouteWrap() {
  const { levelId } = useParams<{ levelId: string }>()
  return <BookPackageForm key={levelId} />
}

function seedFetch() {
  const receivedBodies: string[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    if (u.endsWith('/auth/login')) {
      return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    }
    if (u.endsWith('/users/me')) {
      return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['School Admin'], permissions: ['books.manage'], tenant_id: 't1' }) } as Response
    }
    if (u.includes('/book-products')) {
      return { ok: true, status: 200, json: async () => PRODUCTS } as Response
    }
    if (u.includes('/book-packages')) {
      if (init?.method === 'POST') receivedBodies.push(String(init.body))
      return { ok: true, status: 201, json: async () => ({ id: 'kv-1', entity_id: 'pkg-1', school_id: 't1', level_id: 'level-a', name: 'Pkg', code: 'K-1', description: null, display_order: 1, effective_from: '2026-08-17', status: 'ACTIVE', is_current: true, items: [], created_at: '', updated_at: '' }) } as Response
    }
    return { ok: true, status: 200, json: async () => ({}) } as Response
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return { receivedBodies }
}

function Harness({ children }: { children: React.ReactNode }) {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('admin', 'pw')}>login</button>
      {children}
    </div>
  )
}

function renderForm() {
  const probe = seedFetch()
  render(
    <MemoryRouter initialEntries={['/levels/level-a/book-packages/new']}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/levels/:levelId/book-packages/new" element={<RouteWrap />} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
  return probe
}

describe('BookPackageForm (ADR-044 Phase 2 composition)', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('lists the same-level products as composition candidates', async () => {
    renderForm()
    await waitFor(() => expect(screen.getByText('P-1 — Alpha')).toBeTruthy())
    expect(screen.getByText('P-2 — Beta')).toBeTruthy()
  })

  it('submits the selected products as items (membership, no quantity)', async () => {
    const { receivedBodies } = renderForm()
    await waitFor(() => expect(screen.getByText('P-1 — Alpha')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Pkg' } })
    fireEvent.change(screen.getByLabelText('Code'), { target: { value: 'K-1' } })
    fireEvent.click(screen.getByText('P-1 — Alpha'))
    fireEvent.click(screen.getByRole('button', { name: 'Create package' }))
    await waitFor(() => expect(receivedBodies.length).toBeGreaterThan(0))
    const body = JSON.parse(receivedBodies[0])
    expect(body.items).toEqual([{ product_entity_id: 'ent-1' }])
  })
})
