import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes, useSearchParams } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import SessionForm from '../screens/SessionForm'

const GROUP = 'grp-1'
// A second group, offered only where a test needs to prove the operator can
// still choose. The default fixture stays the single group the existing tests
// were written against, so nothing about them changes.
const GROUP_B = 'grp-2'
const DEFAULT_GROUPS = [{ id: GROUP, code: 'G-A1', name: 'Group A1' }]
const TWO_GROUPS = [...DEFAULT_GROUPS, { id: GROUP_B, code: 'G-B2', name: 'Group B2' }]

interface FetchCall {
  url: string
  init?: RequestInit
}

function seedBackend(permissions: string[], groups: unknown[] = DEFAULT_GROUPS) {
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
      return { ok: true, status: 200, json: async () => groups } as Response
    }
    if (u.endsWith('/sessions')) {
      // `LearningSessionResponse` extends the create contract, so the real
      // response carries BOTH the new id and the group that holds it. Echoing
      // the submitted group is what makes the post-create navigation testable
      // against the value the server actually recorded.
      const body = init?.body ? JSON.parse(String(init.body)) as { group_id?: string } : {}
      return {
        ok: true, status: 201,
        json: async () => ({
          id: 'ses-1',
          group_id: body.group_id ?? GROUP,
          starts_at: '2026-09-01T09:00:00Z',
          duration_minutes: 90,
          room: 'R1',
        }),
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

/** The destination stub prints the query it was reached with, because the
 *  whole of F3's post-create behaviour IS that query. */
function WorkspaceStub() {
  const [params] = useSearchParams()
  return <div data-testid="attendance-route">{params.toString()}</div>
}

function renderAt(permissions: string[], path = '/attendance/sessions/new', groups?: unknown[]) {
  const calls = seedBackend(permissions, groups)
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/attendance/sessions/new" element={<SessionForm />} />
            <Route path="/attendance/workspace" element={<WorkspaceStub />} />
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

describe('SessionForm — group context handoff (PILOT-HARDENING-F3)', () => {
  beforeEach(() => vi.restoreAllMocks())

  const PERMS = ['attendance.create', 'attendance.view', 'groups.view']

  /** Fill everything but the group, so a test asserts on the group alone. */
  async function fillSessionFields() {
    await waitFor(() => expect(screen.getByRole('option', { name: 'G-A1 · Group A1' })).toBeTruthy())
    fireEvent.input(screen.getByLabelText('Starts at'), { target: { value: '2026-09-01T09:00:00' } })
    fireEvent.change(screen.getByLabelText('Duration (minutes)'), { target: { value: '90' } })
  }

  it('F3-2 — opened from a group, that group is already selected', async () => {
    renderAt(PERMS, `/attendance/sessions/new?group_id=${GROUP}`)
    await fillSessionFields()
    // The re-selection F3 removes: the operator arrives and the answer is
    // already in the field, not waiting to be found again.
    expect((screen.getByLabelText('Group') as HTMLSelectElement).value).toBe(GROUP)
  })

  it('F3-3 — opened globally, no group is artificially selected', async () => {
    // The header quick action carries no group, so none is invented: a
    // globally-created session is not handed a group it never asked for.
    renderAt(PERMS)
    await fillSessionFields()
    expect((screen.getByLabelText('Group') as HTMLSelectElement).value).toBe('')
  })

  it('F3-4 — the carried group is a starting point, not a lock', async () => {
    renderAt(PERMS, `/attendance/sessions/new?group_id=${GROUP}`, TWO_GROUPS)
    await fillSessionFields()
    expect((screen.getByLabelText('Group') as HTMLSelectElement).value).toBe(GROUP)
    // The selector is the same selector, still changeable, and the operator's
    // own choice is what gets submitted.
    fireEvent.change(screen.getByLabelText('Group'), { target: { value: GROUP_B } })
    fireEvent.click(screen.getByRole('button', { name: 'Create session' }))
    await waitFor(() => expect(screen.getByTestId('attendance-route')).toBeTruthy())
    const post = fetchMockCalls().find((c) => c.url === '/sessions' && c.init?.method === 'POST')
    expect(JSON.parse(String(post!.init!.body)).group_id).toBe(GROUP_B)
  })

  it('F3-5 — creating a session opens its own register, named by the response', async () => {
    renderAt(PERMS, `/attendance/sessions/new?group_id=${GROUP}`)
    await fillSessionFields()
    fireEvent.click(screen.getByRole('button', { name: 'Create session' }))
    // Both values come from the POST response, so the workspace is handed the
    // session that exists rather than being left to look for it.
    await waitFor(() =>
      expect(screen.getByTestId('attendance-route').textContent)
        .toBe(`group_id=${GROUP}&session_id=ses-1`))
    // Exactly one session is created: the navigation is not a second create.
    expect(fetchMockCalls().filter((c) => c.url === '/sessions' && c.init?.method === 'POST').length).toBe(1)
  })

  it('F3-5b — a carried group the caller is not offered is dropped, never submitted unseen', async () => {
    // The id is not in the group list this operator may read. Keeping it would
    // leave a value in state that the selector cannot show and the submit would
    // still send — a group chosen by nobody. It falls back to an honest choice.
    renderAt(PERMS, '/attendance/sessions/new?group_id=grp-not-offered')
    await fillSessionFields()
    expect((screen.getByLabelText('Group') as HTMLSelectElement).value).toBe('')
    fireEvent.click(screen.getByRole('button', { name: 'Create session' }))
    await waitFor(() => expect(screen.getByText(/Group and start time are required/)).toBeTruthy())
    expect(fetchMockCalls().filter((c) => c.url === '/sessions' && c.init?.method === 'POST').length).toBe(0)
  })

  it('F3-5c — carrying a group does not widen access to the form', async () => {
    // Permission gating is untouched by the context: no attendance.create means
    // no form, whether or not a group arrived with the link.
    renderAt(['attendance.view', 'groups.view'], `/attendance/sessions/new?group_id=${GROUP}`)
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
    expect(screen.queryByLabelText('Group')).toBeNull()
  })
})
