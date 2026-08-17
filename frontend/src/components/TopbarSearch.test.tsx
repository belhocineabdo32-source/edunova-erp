import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import TopbarSearch from './TopbarSearch'

const STUDENTS = [
  { id: 'stu-1', student_code: 'STU-001', first_name: 'Ali', last_name: 'Benali', email: 'ali@example.com', phone: '0550123456', status: 'ACTIVE' },
  { id: 'stu-2', student_code: 'STU-002', first_name: 'Sara', last_name: 'Haddad', email: 'sara@example.com', status: 'ACTIVE' },
]

function seedFetch(permissions: string[], opts?: { failStudents?: boolean }) {
  const fetchMock = vi.fn(async (url: RequestInfo, _init?: RequestInit) => {
    const u = String(url)
    if (u.endsWith('/auth/login')) {
      return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    }
    if (u.endsWith('/users/me')) {
      return { ok: true, status: 200, json: async () => ({ user_id: 'u1', username: 'admin', roles: ['School Admin'], permissions, tenant_id: 't1' }) } as Response
    }
    if (u.startsWith('/students')) {
      if (opts?.failStudents) {
        return { ok: false, status: 500, json: async () => ({ detail: { code: 'SERVER_ERROR', message: 'Students backend failed' } }) } as Response
      }
      // Only the first page carries data — later pages are empty, mirroring
      // a small-school dataset (avoids duplicate rows in results).
      const qs = new URLSearchParams(u.split('?')[1] ?? '')
      if (qs.get('offset') !== '0') return { ok: true, status: 200, json: async () => [] } as Response
      return { ok: true, status: 200, json: async () => STUDENTS } as Response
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

function renderSearch(permissions: string[], opts?: { failStudents?: boolean }) {
  seedFetch(permissions, opts)
  render(
    <MemoryRouter initialEntries={['/']}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/" element={<TopbarSearch />} />
            <Route path="/students/:id" element={<div>STUDENT PAGE</div>} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
}

async function typeQuery(q: string) {
  fireEvent.change(screen.getByLabelText('Find a student'), { target: { value: q } })
}

describe('TopbarSearch (global student search)', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('renders nothing without students.view', async () => {
    renderSearch(['attendance.view'])
    await waitFor(() => expect(screen.getByTestId('authed')).toBeTruthy())
    expect(screen.queryByLabelText('Find a student')).toBeNull()
  })

  it('shows matching students after the debounce', async () => {
    renderSearch(['students.view'])
    await waitFor(() => expect(screen.getByLabelText('Find a student')).toBeTruthy())
    await typeQuery('sara')
    await waitFor(() => expect(screen.getByText('Sara Haddad')).toBeTruthy(), { timeout: 2000 })
    expect(screen.queryByText('Ali Benali')).toBeNull()
  })

  it('navigates to the student detail on click', async () => {
    renderSearch(['students.view'])
    await waitFor(() => expect(screen.getByLabelText('Find a student')).toBeTruthy())
    await typeQuery('ali')
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy(), { timeout: 2000 })
    fireEvent.mouseDown(screen.getByText('Ali Benali'))
    await waitFor(() => expect(screen.getByText('STUDENT PAGE')).toBeTruthy())
  })

  it('supports keyboard-first selection (Enter on the highlighted result)', async () => {
    renderSearch(['students.view'])
    await waitFor(() => expect(screen.getByLabelText('Find a student')).toBeTruthy())
    await typeQuery('ali')
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy(), { timeout: 2000 })
    fireEvent.keyDown(screen.getByLabelText('Find a student'), { key: 'Enter' })
    await waitFor(() => expect(screen.getByText('STUDENT PAGE')).toBeTruthy())
  })

  it('closes the popover on Escape', async () => {
    renderSearch(['students.view'])
    await waitFor(() => expect(screen.getByLabelText('Find a student')).toBeTruthy())
    await typeQuery('ali')
    await waitFor(() => expect(screen.getByText('Ali Benali')).toBeTruthy(), { timeout: 2000 })
    fireEvent.keyDown(screen.getByLabelText('Find a student'), { key: 'Escape' })
    expect(screen.queryByText('Ali Benali')).toBeNull()
  })

  it('shows an honest empty state for a non-matching query', async () => {
    renderSearch(['students.view'])
    await waitFor(() => expect(screen.getByLabelText('Find a student')).toBeTruthy())
    await typeQuery('noone')
    await waitFor(() => expect(screen.getByText(/No students match/)).toBeTruthy(), { timeout: 2000 })
  })

  it('surfaces a backend failure as an error state', async () => {
    renderSearch(['students.view'], { failStudents: true })
    await waitFor(() => expect(screen.getByLabelText('Find a student')).toBeTruthy())
    await typeQuery('ali')
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Students backend failed'), { timeout: 2000 })
  })
})