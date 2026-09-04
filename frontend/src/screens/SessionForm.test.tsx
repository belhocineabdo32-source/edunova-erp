import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import SessionForm from '../screens/SessionForm'

const GROUP = 'grp-1'

interface FetchCall {
  url: string
  init?: RequestInit
}

function seedBackend(permissions: string[]) {
  const calls: FetchCall[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    calls.push({ url: u, init })
    if (u.endsWith('/auth/login')) {
      return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    }
    if (u.endsWith('/users/me')) {
      return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['School Admin'], permissions, tenant_id: 't1' }) } as Response
    }
    if (u.endsWith('/groups')) {
      return { ok: true, status: 200, json: async () => ([{ id: GROUP, code: 'G-A1', name: 'Group A1' }]) } as Response
    }
    if (u.endsWith('/sessions')) {
      return {
        ok: true, status: 201,
        json: async () => ({ id: 'ses-1', group_id: GROUP, starts_at: '2026-09-01T09:00:00Z', duration_minutes: 90, room: 'R1' }),
      } as Response
    }
    return { ok: true, status: 200, json: async () => ({}) } as Response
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

function renderAt(permissions: string[]) {
  const calls = seedBackend(permissions)
  render(
    <MemoryRouter initialEntries={['/attendance/sessions/new']}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/attendance/sessions/new" element={<SessionForm />} />
            <Route path="/attendance/workspace" element={<div data-testid="attendance-route">attendance</div>} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return calls
}

function fetchMockCalls(): FetchCall[] {
  const m = globalThis.fetch as unknown as { mock?: { calls: Array<[unknown, unknown]> } }
  if (!m.mock) return []
  return m.mock.calls.map(([url, init]) => ({ url: String(url), init: init as RequestInit | undefined }))
}

describe('SessionForm', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('submits the certified LearningSessionCreate payload and navigates to attendance', async () => {
    renderAt(['attendance.create', 'attendance.view', 'groups.view'])
    await waitFor(() => expect(screen.getByRole('option', { name: 'G-A1 · Group A1' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Group'), { target: { value: GROUP } })
    fireEvent.input(screen.getByLabelText('Starts at'), { target: { value: '2026-09-01T09:00:00' } })
    fireEvent.change(screen.getByLabelText('Duration (minutes)'), { target: { value: '90' } })
    fireEvent.change(screen.getByLabelText('Room'), { target: { value: 'R1' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create session' }))
    await waitFor(() => expect(screen.getByTestId('attendance-route')).toBeTruthy())
    const post = fetchMockCalls().find((c) => c.url === '/sessions' && c.init?.method === 'POST')
    expect(post).toBeTruthy()
    const body = JSON.parse(String(post!.init!.body))
    expect(body).toMatchObject({ group_id: GROUP, duration_minutes: 90, room: 'R1' })
    expect(typeof body.starts_at).toBe('string')
    expect(body).not.toHaveProperty('tenant_id')
  })

  it('validates required fields and duration client-side without calling the API', async () => {
    const calls = renderAt(['attendance.create', 'attendance.view', 'groups.view'])
    await waitFor(() => expect(screen.getByRole('option', { name: 'G-A1 · Group A1' })).toBeTruthy())
    const form = screen.getByRole('button', { name: 'Create session' }).closest('form') as HTMLFormElement
    fireEvent.submit(form)
    await waitFor(() => expect(screen.getByText(/Group and start time are required/)).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Group'), { target: { value: GROUP } })
    fireEvent.input(screen.getByLabelText('Starts at'), { target: { value: '2026-09-01T09:00:00' } })
    fireEvent.change(screen.getByLabelText('Duration (minutes)'), { target: { value: '0' } })
    fireEvent.submit(form)
    await waitFor(() => expect(screen.getByText(/Duration must be a positive whole number/)).toBeTruthy())
    expect(calls.filter((c) => c.url === '/sessions').length).toBe(0)
  })

  it('gates the form for roles without attendance.create', async () => {
    renderAt(['attendance.view'])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })
})
