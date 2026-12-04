import { describe, expect, it, vi, beforeEach } from 'vitest'
import { act, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from './AuthContext'
import { api } from '../api/client'

function Probe() {
  const { isAuthenticated, user } = useAuth()
  return (
    <div>
      <span data-testid="auth">{String(isAuthenticated)}</span>
      <span data-testid="username">{user?.username ?? 'none'}</span>
    </div>
  )
}

function renderWithAuth() {
  return render(
    <MemoryRouter>
      <AuthProvider>
        <Probe />
      </AuthProvider>
    </MemoryRouter>,
  )
}

describe('AuthContext', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    vi.stubGlobal('fetch', vi.fn())
    api.clearTokens()
  })

  it('starts unauthenticated', () => {
    renderWithAuth()
    expect(screen.getByTestId('auth').textContent).toBe('false')
  })

  it('login stores tokens and loads /users/me claims', async () => {
    vi.mocked(fetch)
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({ access_token: 'a', refresh_token: 'r', user_id: 'u1', username: 'admin' }),
      } as Response)
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({ user_id: 'u1', username: 'admin', roles: ['School Admin'], permissions: ['students.view'], tenant_id: 't1' }),
      } as Response)

    let loginFn: ((u: string, p: string) => Promise<{ ok: boolean }>) | null = null
    function Capture() {
      const { login } = useAuth()
      loginFn = login
      return <Probe />
    }
    render(
      <MemoryRouter>
        <AuthProvider>
          <Capture />
        </AuthProvider>
      </MemoryRouter>,
    )
    await loginFn!('admin@edunova.com', 'pw')
    await waitFor(() => expect(screen.getByTestId('auth').textContent).toBe('true'))
    expect(screen.getByTestId('username').textContent).toBe('admin')
    // H-4: the login payload must match the certified backend LoginRequest
    // ({email, password} — never {username}).
    const [loginUrl, loginInit] = vi.mocked(fetch).mock.calls[0]
    expect(String(loginUrl)).toBe('/api/v1/auth/login')
    const loginBody = JSON.parse(String(loginInit?.body))
    expect(loginBody).toEqual({ email: 'admin@edunova.com', password: 'pw' })
    expect('username' in loginBody).toBe(false)
  })

  it('login failure does not set authenticated state', async () => {
    vi.mocked(fetch).mockResolvedValueOnce({
      ok: false,
      status: 401,
      json: async () => ({ detail: { code: 'UNAUTHORIZED', message: 'Bad credentials' } }),
    } as Response)

    let loginFn: ((u: string, p: string) => Promise<{ ok: boolean; error?: string }>) | null = null
    function Capture() {
      const { login } = useAuth()
      loginFn = login
      return <Probe />
    }
    render(
      <MemoryRouter>
        <AuthProvider>
          <Capture />
        </AuthProvider>
      </MemoryRouter>,
    )
    const result = await loginFn!('admin', 'bad')
    expect(result.ok).toBe(false)
    expect(screen.getByTestId('auth').textContent).toBe('false')
    void api
  })

  it('a refused refresh drops the cached session', async () => {
    vi.mocked(fetch)
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({ access_token: 'a1', refresh_token: 'r1', user_id: 'u1', username: 'admin' }),
      } as Response)
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({ user_id: 'u1', username: 'admin', roles: [], permissions: [], tenant_id: 't1' }),
      } as Response)

    let loginFn: ((u: string, p: string) => Promise<{ ok: boolean }>) | null = null
    let refreshFn: (() => Promise<void>) | null = null
    function Capture() {
      const { login, refreshCurrentUser } = useAuth()
      loginFn = login
      refreshFn = refreshCurrentUser
      return <Probe />
    }
    render(
      <MemoryRouter>
        <AuthProvider>
          <Capture />
        </AuthProvider>
      </MemoryRouter>,
    )
    await loginFn!('admin@edunova.com', 'pw')
    await waitFor(() => expect(screen.getByTestId('auth').textContent).toBe('true'))

    // The access token is refused, then the refresh token is refused too.
    vi.mocked(fetch).mockReset()
    vi.mocked(fetch)
      .mockResolvedValueOnce({
        ok: false,
        status: 401,
        json: async () => ({ detail: { code: 'UNAUTHORIZED', message: 'Token expired' } }),
      } as Response)
      .mockResolvedValueOnce({
        ok: false,
        status: 401,
        json: async () => ({ detail: { code: 'UNAUTHORIZED', message: 'Refresh refused' } }),
      } as Response)

    await act(async () => {
      await refreshFn!()
    })
    await waitFor(() => expect(screen.getByTestId('auth').textContent).toBe('false'))
    expect(screen.getByTestId('username').textContent).toBe('none')
    expect(api.hasToken()).toBe(false)
  })
})
