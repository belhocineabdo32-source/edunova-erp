import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import SourceBooksList from './SourceBooksList'

const SOURCE_BOOKS = [
  { id: 'src-1', school_id: 't1', title: 'MAS Level 1', publisher_ref: 'MAS', is_active: true, created_at: '', updated_at: '' },
  { id: 'src-2', school_id: 't1', title: 'Math Practice', publisher_ref: null, is_active: false, created_at: '', updated_at: '' },
]

function seedFetch(permissions: string[]) {
  const fetchMock = vi.fn(async (url: RequestInfo) => {
    const u = String(url)
    if (u.endsWith('/auth/login')) {
      return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    }
    if (u.endsWith('/users/me')) {
      return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['School Admin'], permissions, tenant_id: 't1' }) } as Response
    }
    if (u.includes('/book-source-books')) {
      return { ok: true, status: 200, json: async () => SOURCE_BOOKS } as Response
    }
    if (u.includes('/programs') || u.includes('/levels') || u.includes('/book-packages') || u.includes('/book-products') || u.includes('/curricula')) {
      return { ok: true, status: 200, json: async () => [] } as Response
    }
    return { ok: true, status: 200, json: async () => ({}) } as Response
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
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

function renderList(permissions: string[]) {
  seedFetch(permissions)
  render(
    <MemoryRouter>
      <AuthProvider>
        <Harness>
          <SourceBooksList />
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
}

describe('SourceBooksList (ADR-044 Phase 2)', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('lists source books for a books.view holder', async () => {
    renderList(['books.view'])
    await waitFor(() => expect(screen.getByText('Books')).toBeTruthy())
    screen.getByText('Source Books').click()
    await waitFor(() => expect(screen.getByText('MAS Level 1')).toBeTruthy())
    expect(screen.getByText('Math Practice')).toBeTruthy()
    expect(screen.getByText('MAS')).toBeTruthy()
  })

  it('does not expose manage actions to a view-only holder (server enforces)', async () => {
    renderList(['books.view'])
    await waitFor(() => expect(screen.getByText('Books')).toBeTruthy())
    screen.getByText('Source Books').click()
    await waitFor(() => expect(screen.getByText('MAS Level 1')).toBeTruthy())
    expect(screen.queryByText('+ Add Source Book')).toBeNull()
    expect(screen.queryByText('Deactivate')).toBeNull()
  })

  it('shows manage actions only with books.manage', async () => {
    renderList(['books.manage'])
    await waitFor(() => expect(screen.getByText('Books')).toBeTruthy())
    screen.getByText('Source Books').click()
    await waitFor(() => expect(screen.getByText('MAS Level 1')).toBeTruthy())
    expect(screen.getByText('+ Add Source Book')).toBeTruthy()
    expect(screen.getByText('Deactivate')).toBeTruthy()
    expect(screen.getByText('Activate')).toBeTruthy()
  })
})
