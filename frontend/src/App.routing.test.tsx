import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { Link, MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from './auth/AuthContext'
import App from './App'

// ACT-01 (Product Truth §11 A-4): /attendance must redirect to the
// workspace — the workspace is the only primary attendance surface.
// Screens are stubbed: this test asserts routing, not screen behaviour.
vi.mock('./screens/Dashboard', () => ({
  default: () => <div data-testid="dashboard-stub">dashboard</div>,
}))
vi.mock('./screens/AttendanceWorkspace', () => ({
  default: () => <div data-testid="workspace-stub">attendance workspace</div>,
}))
vi.mock('./screens/AdmissionForm', () => ({
  default: () => <div data-testid="admission-form-stub">admission form</div>,
}))
vi.mock('./screens/RegistrationWizard', () => ({
  default: () => <div data-testid="registration-wizard-stub">registration wizard</div>,
}))

function seedBackend(permissions: string[]) {
  vi.stubGlobal('fetch', vi.fn(async (url: RequestInfo) => {
    const u = String(url)
    if (u.endsWith('/auth/login')) {
      return {
        ok: true, status: 200,
        json: async () => ({ access_token: 'tok', refresh_token: 'rt', user_id: 'u1', username: 'admin' }),
      } as Response
    }
    if (u.endsWith('/users/me')) {
      return {
        ok: true, status: 200,
        json: async () => ({ user_id: 'u1', username: 'admin', roles: ['School Admin'], permissions, tenant_id: 't1' }),
      } as Response
    }
    return { ok: true, status: 200, json: async () => ([]) } as Response
  }) as unknown as typeof fetch)
}

function Harness({ children }: { children: React.ReactNode }) {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('admin', 'pw')}>login</button>
      <Link data-testid="go-legacy-attendance" to="/attendance">legacy attendance</Link>
      {children}
    </div>
  )
}

describe('App routing — legacy /attendance retirement (ACT-01)', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('redirects /attendance to the attendance workspace', async () => {
    seedBackend(['attendance.view'])
    render(
      <MemoryRouter initialEntries={['/login']}>
        <AuthProvider>
          <Harness>
            <App />
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByTestId('dashboard-stub')).toBeTruthy())

    screen.getByTestId('go-legacy-attendance').click()
    await waitFor(() => expect(screen.getByTestId('workspace-stub')).toBeTruthy())
    // The legacy screen is gone from the bundle entirely.
    expect(screen.queryByText('Classic attendance')).toBeNull()
  })
})

// ACT-01 FINAL BLOCKER — /intake/new must resolve to Admission, not to an
// independent RegistrationWizard intake flow, even when entered directly.
describe('App routing — /intake/new retirement (ACT-01)', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('redirects /intake/new to /admissions/new without rendering RegistrationWizard', async () => {
    seedBackend(['admission.create'])
    render(
      <MemoryRouter initialEntries={['/login']}>
        <AuthProvider>
          <Harness>
            <Link data-testid="go-intake-new" to="/intake/new">intake new</Link>
            <App />
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByTestId('dashboard-stub')).toBeTruthy())

    screen.getByTestId('go-intake-new').click()
    await waitFor(() => expect(screen.getByTestId('admission-form-stub')).toBeTruthy())
    expect(screen.queryByTestId('registration-wizard-stub')).toBeNull()
  })
})

// X-DP-06 (2026-12-04): an authenticated unknown path must show an honest
// not-found surface instead of silently redirecting to the dashboard (which
// makes a broken link look like it worked). An unauthenticated visitor still
// lands on /login.
describe('App routing — unknown path (X-DP-06)', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('renders a not-found surface for an authenticated user', async () => {
    seedBackend(['students.view'])
    render(
      <MemoryRouter initialEntries={['/login']}>
        <AuthProvider>
          <Harness>
            <Link data-testid="go-nowhere" to="/does-not-exist">nowhere</Link>
            <App />
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByTestId('dashboard-stub')).toBeTruthy())

    screen.getByTestId('go-nowhere').click()
    await waitFor(() => expect(screen.getByText('Page not found')).toBeTruthy())
    expect(screen.getByText(/does-not-exist/)).toBeTruthy()
    // The shell stays usable: this is not a dead end.
    expect(screen.getByText('Logout')).toBeTruthy()
  })

  it('sends an unauthenticated visitor to /login', async () => {
    seedBackend([])
    render(
      <MemoryRouter initialEntries={['/does-not-exist']}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>,
    )
    await waitFor(() => expect(screen.getByRole('button', { name: 'Sign in' })).toBeTruthy())
    expect(screen.queryByText('Page not found')).toBeNull()
  })
})
