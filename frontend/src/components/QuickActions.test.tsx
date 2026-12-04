import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import QuickActions from './QuickActions'

function seedFetch(permissions: string[]) {
  const fetchMock = vi.fn(async (url: RequestInfo) => {
    const u = String(url)
    if (u.endsWith('/auth/login')) {
      return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    }
    if (u.endsWith('/users/me')) {
      return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['School Admin'], permissions, tenant_id: 't1' }) } as Response
    }
    return { ok: true, status: 200, json: async () => ({}) } as Response
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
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

function renderQuickActions(permissions: string[]) {
  seedFetch(permissions)
  render(
    <MemoryRouter initialEntries={['/']}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/" element={<QuickActions />} />
            <Route path="/students/new" element={<div>NEW STUDENT PAGE</div>} />
            <Route path="/admissions/new" element={<div>NEW ADMISSION PAGE</div>} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
}

describe('QuickActions (permission-gated creation menu)', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('renders nothing when the user holds no create permissions', async () => {
    renderQuickActions([])
    await waitFor(() => expect(screen.getByTestId('authed')).toBeTruthy())
    expect(screen.queryByRole('button', { name: /^New$/ })).toBeNull()
  })

  it('lists only the actions the user is permitted to perform', async () => {
    renderQuickActions(['students.create', 'admission.create'])
    await waitFor(() => expect(screen.getByTestId('authed')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: /^New$/ }))
    expect(screen.getByRole('menuitem', { name: /New Registration/ })).toBeTruthy()
    // groups.create not granted -> the action must not be listed
    expect(screen.queryByRole('menuitem', { name: /New Group/ })).toBeNull()
  })

  // ACT-01 — Admission is the SINGLE operational entry point for registering a
  // new student, so this menu offers ONE way to start one. It used to offer two:
  // "New Student" -> /students/new, which posted straight to `/students` and
  // skipped placement, the management decision and confirmation entirely.
  it('offers exactly one way to start a new student, and it is Admission', async () => {
    renderQuickActions(['students.create', 'admission.create'])
    await waitFor(() => expect(screen.getByTestId('authed')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: /^New$/ }))
    expect(screen.queryByRole('menuitem', { name: /New Student/ })).toBeNull()
    const entries = screen.getAllByRole('menuitem')
    expect(entries.filter((e) => e.getAttribute('href') === '/students/new')).toHaveLength(0)
    expect(entries.filter((e) => e.getAttribute('href') === '/admissions/new')).toHaveLength(1)
  })

  // The corollary: holding `students.create` alone no longer puts a
  // "register a student" action in this menu, because the action it named is
  // gone. Student management itself is untouched — it is reached from the
  // Students list, which is not this menu.
  it('shows no creation entry for students.create on its own', async () => {
    renderQuickActions(['students.create'])
    await waitFor(() => expect(screen.getByTestId('authed')).toBeTruthy())
    expect(screen.queryByRole('button', { name: /^New$/ })).toBeNull()
  })

  it('navigates to the existing route for an action', async () => {
    renderQuickActions(['admission.create'])
    await waitFor(() => expect(screen.getByTestId('authed')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: /^New$/ }))
    fireEvent.click(screen.getByRole('menuitem', { name: /New Registration/ }))
    await waitFor(() => expect(screen.getByText('NEW ADMISSION PAGE')).toBeTruthy())
  })
})