import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import AppShell from './AppShell'
import { PermissionGate } from './ui'

// Seed a fake backend so the AuthProvider can log in during tests.
function seedBackend(permissions: string[]) {
  vi.stubGlobal('fetch', vi.fn()
    .mockResolvedValueOnce({
      ok: true, status: 200,
      json: async () => ({ access_token: 'tok', refresh_token: 'rt', user_id: 'u1', username: 'admin' }),
    } as Response)
    .mockResolvedValueOnce({
      ok: true, status: 200,
      json: async () => ({ user_id: 'u1', username: 'admin', roles: ['School Admin'], permissions, tenant_id: 't1' }),
    } as Response),
  )
}

function LoginHarness({ children }: { children: React.ReactNode }) {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('admin', 'pw')}>login</button>
      {children}
    </div>
  )
}

describe('AppShell (permission-aware navigation)', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('shows nav items only for granted permissions and exposes logout', async () => {
    seedBackend(['students.view', 'attendance.view']) // Teacher-like subset
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginHarness>
            <AppShell />
          </LoginHarness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('Logout')).toBeTruthy())
    expect(screen.getByText('Students')).toBeTruthy()
    expect(screen.getByText('Attendance')).toBeTruthy()
    // groups.view / teaching.view NOT granted -> hidden
    expect(screen.queryByText('Groups')).toBeNull()
    expect(screen.queryByText('Lessons')).toBeNull()
  })

  it('gates the academic configuration nav items (Subjects/Programs) by permission', async () => {
    // D1 UX V2 — Academic structures are not in primary nav; they live inside
    // Academic Catalog. Only the catalog item is gated on programs.view.
    seedBackend(['programs.view'])
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginHarness>
            <AppShell />
          </LoginHarness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('Logout')).toBeTruthy())
    expect(screen.getByText('Academic Catalog')).toBeTruthy()
    expect(screen.queryByText('Subjects')).toBeNull()
    expect(screen.queryByText('Programs')).toBeNull()
  })

  it('hides Subjects/Programs nav items without their view permissions', async () => {
    // D1 UX V2 — Subjects/Programs are no longer primary nav items (hidden inside Academic Catalog),
    // so they are never in the nav regardless of permission.
    seedBackend([])
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginHarness>
            <AppShell />
          </LoginHarness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('EduNova')).toBeTruthy())
    expect(screen.queryByText('Subjects')).toBeNull()
    expect(screen.queryByText('Programs')).toBeNull()
  })

  it('renders the EduNova brand', async () => {
    seedBackend([])
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginHarness>
            <AppShell />
          </LoginHarness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('EduNova')).toBeTruthy())
  })

  it('groups the nav into sections and hides empty sections (UX-01)', async () => {
    seedBackend(['students.view', 'groups.view'])
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginHarness>
            <AppShell />
          </LoginHarness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('Logout')).toBeTruthy())
    expect(screen.getByText('People')).toBeTruthy()
    expect(screen.getByText('Operations')).toBeTruthy()
    expect(screen.getByText('Students')).toBeTruthy()
    expect(screen.getByText('Groups')).toBeTruthy()
    // D1 UX V2: Student Progress lives under Academics with students.view,
    // so Academics is visible when students.view is held. Empty sections
    // that remain hidden: Registration (needs students.create/admission/enrollments),
    // Administration (needs super_admin).
    expect(screen.getByText('Academics')).toBeTruthy()
    expect(screen.queryByText('Registration')).toBeNull()
    expect(screen.queryByText('Administration')).toBeNull()
  })

  it('renders the topbar search only with students.view (UX-01)', async () => {
    seedBackend(['students.view'])
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginHarness>
            <AppShell />
          </LoginHarness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('Logout')).toBeTruthy())
    expect(screen.getByLabelText('Find a student')).toBeTruthy()
  })

  it('hides the topbar search without students.view (UX-01)', async () => {
    seedBackend(['attendance.view'])
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginHarness>
            <AppShell />
          </LoginHarness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('Logout')).toBeTruthy())
    expect(screen.queryByLabelText('Find a student')).toBeNull()
  })

  it('shows the quick-actions menu only for permitted create actions (UX-01)', async () => {
    // ACT-01 — the menu's new-student entry is Admission's, so the claim that
    // puts something in it is `admission.create`. `students.create` alone no
    // longer names an action here: the direct /students/new quick action was
    // retired when Admission became the single intake.
    seedBackend(['students.view', 'admission.create'])
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginHarness>
            <AppShell />
          </LoginHarness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByRole('button', { name: /^New$/ })).toBeTruthy())
  })

  // ACT-01 — the navigation half of "Admission is the single student intake".
  // "New Registration" is the label an operator looks for when they mean
  // "register this new student"; it now starts an Admission request instead of
  // opening the wizard that posted straight to /students.
  it('starts a new registration at Admission, not at the direct student form', async () => {
    seedBackend(['admission.view', 'admission.create', 'students.view', 'students.create'])
    const { container } = render(
      <MemoryRouter>
        <AuthProvider>
          <LoginHarness>
            <AppShell />
          </LoginHarness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('New Registration')).toBeTruthy())
    const link = screen.getByText('New Registration').closest('a')
    expect(link?.getAttribute('href')).toBe('/admissions/new')
    // The retired wizard route is not reachable from the shell at all.
    const hrefs = Array.from(container.querySelectorAll('a')).map((a) => a.getAttribute('href'))
    expect(hrefs).not.toContain('/intake/new')
    expect(hrefs).not.toContain('/students/new')
  })

  it('shows the Reception nav when any reception-relevant permission is held (UX-03)', async () => {
    seedBackend(['students.view'])
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginHarness>
            <AppShell />
          </LoginHarness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('Logout')).toBeTruthy())
    expect(screen.getByText('Reception')).toBeTruthy()
  })

  it('hides the Reception nav when no reception-relevant permission is held (UX-03)', async () => {
    seedBackend(['certificate.view'])
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginHarness>
            <AppShell />
          </LoginHarness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('Logout')).toBeTruthy())
    expect(screen.queryByText('Reception')).toBeNull()
  })

  // X-DP-06 (2026-12-04): the operational-forms routes existed but were not
  // reachable from the shell. The link is gated on the permission the backend
  // already enforces, and it points at the existing list route.
  it('shows Operational Forms only with operational_form.view', async () => {
    seedBackend(['operational_form.view'])
    const { container } = render(
      <MemoryRouter>
        <AuthProvider>
          <LoginHarness>
            <AppShell />
          </LoginHarness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('Operational Forms')).toBeTruthy())
    const link = screen.getByText('Operational Forms').closest('a')
    expect(link?.getAttribute('href')).toBe('/operational-forms')
    expect(Array.from(container.querySelectorAll('a')).some((a) => a.getAttribute('href') === '/operational-forms')).toBe(true)
  })

  it('hides Operational Forms without operational_form.view', async () => {
    seedBackend(['students.view'])
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginHarness>
            <AppShell />
          </LoginHarness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByText('Logout')).toBeTruthy())
    expect(screen.queryByText('Operational Forms')).toBeNull()
  })
})

describe('PermissionGate', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('shows children when the authenticated user holds the permission', async () => {
    seedBackend(['students.view'])
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginHarness>
            <PermissionGate permission="students.view">
              <span data-testid="visible">allowed</span>
            </PermissionGate>
          </LoginHarness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.getByTestId('visible')).toBeTruthy())
  })

  it('hides children when the permission is missing', async () => {
    seedBackend(['attendance.view'])
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginHarness>
            <PermissionGate permission="students.view">
              <span data-testid="visible">allowed</span>
            </PermissionGate>
          </LoginHarness>
        </AuthProvider>
      </MemoryRouter>,
    )
    screen.getByTestId('do-login').click()
    await waitFor(() => expect(screen.queryByTestId('visible')).toBeNull())
  })
})
