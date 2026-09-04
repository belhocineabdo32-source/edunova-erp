import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import GroupDetail from './GroupDetail'
import TeacherDetail from './TeacherDetail'

// ACT-28 (GOV-11) — teacher assignment on the coordinator UI.
//
// What these pin, beyond "it renders":
//   * P-06 name resolution is gated on `teachers.view`. With it, the group
//     shows a NAME; without it, an em dash — and the screen does not even ask
//     for the teacher list, so a `groups.view`-only coordinator triggers no
//     teacher read (R8).
//   * NO compensation reaches the screen. The mocked teacher list carries a
//     salary (T-8 is a live defect); it must not appear anywhere in the group's
//     teacher panel, and the assignment payload has no such field to render.
//   * The write gate is `groups.update`: no form without it.
//   * "Unassign" issues POST .../end, never DELETE — and the closed row stays
//     visible with its dates (R4/R5).
//   * R12 (single active PRIMARY) surfaces as the server's 409 message.

const GROUP = 'grp-1'
const TEACHER = 'tch-1'

const OPEN_ASSIGNMENT = {
  id: 'asg-1',
  school_id: 't1',
  group_id: GROUP,
  teacher_id: TEACHER,
  role: 'PRIMARY',
  effective_from: '2026-09-01',
  effective_to: null,
  notes: 'Rentrée',
}

const CLOSED_ASSIGNMENT = {
  id: 'asg-0',
  school_id: 't1',
  group_id: GROUP,
  teacher_id: 'tch-0',
  role: 'PRIMARY',
  effective_from: '2025-09-01',
  effective_to: '2026-06-30',
  notes: null,
}

// The salary is here ON PURPOSE: an absent salary in the DOM must be the
// screen's doing, not the fixture's.
const TEACHER_LIST = {
  items: [
    {
      id: TEACHER, user_id: 'u-1', employee_code: 'EMP-001',
      first_name: 'Amina', last_name: 'Bensalem',
      email: 'amina@example.com', salary: '48000.00', is_active: true,
    },
    {
      id: 'tch-0', user_id: 'u-0', employee_code: 'EMP-000',
      first_name: 'Karim', last_name: 'Haddad',
      email: 'karim@example.com', salary: '52000.00', is_active: true,
    },
  ],
  page: 1, page_size: 100, total: 2, pages: 1,
}

interface MockOptions {
  assignments?: unknown
  permissions?: string[]
  assignStatus?: number
  assignBody?: unknown
  endBody?: unknown
  teacherGroups?: unknown
}

function seedBackend(opts: MockOptions) {
  const {
    assignments = [OPEN_ASSIGNMENT],
    permissions = ['groups.view', 'teachers.view'],
    assignStatus = 201,
    assignBody = OPEN_ASSIGNMENT,
    endBody = { ...OPEN_ASSIGNMENT, effective_to: '2026-12-31' },
    teacherGroups = [OPEN_ASSIGNMENT, CLOSED_ASSIGNMENT],
  } = opts
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    const method = init?.method ?? 'GET'
    const json = (body: unknown, status = 200) =>
      ({ ok: status >= 200 && status < 300, status, json: async () => body }) as Response
    if (u.endsWith('/auth/login')) return json({ access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) return json({ user_id: 'u1', roles: ['SA'], permissions, tenant_id: 't1' })
    if (u.includes(`/groups/${GROUP}/teachers`)) {
      if (method === 'POST' && u.endsWith('/end')) return json(endBody)
      if (method === 'POST') return json(assignBody, assignStatus)
      return json(assignments)
    }
    if (u.includes(`/teachers/${TEACHER}/groups`)) return json(teacherGroups)
    if (u.endsWith(`/groups/${GROUP}`)) {
      return json({ id: GROUP, code: 'G-A1', name: 'Group A1', min_capacity: 1, max_capacity: 30, status: 'PLANNING' })
    }
    if (u.endsWith(`/teachers/${TEACHER}`)) {
      return json({
        id: TEACHER, user_id: 'u-1', employee_code: 'EMP-001',
        first_name: 'Amina', last_name: 'Bensalem', email: 'amina@example.com',
        salary: '48000.00', is_active: true,
      })
    }
    if (u.includes('/teachers')) return json(TEACHER_LIST)
    if (u.includes('/groups')) return json([{ id: GROUP, code: 'G-A1', name: 'Group A1' }])
    return json([])
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return fetchMock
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

function renderAt(path: string, element: React.ReactNode, routePath: string, opts: MockOptions) {
  const fetchMock = seedBackend(opts)
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path={routePath} element={element} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return fetchMock
}

const renderGroup = (opts: MockOptions = {}) =>
  renderAt(`/groups/${GROUP}`, <GroupDetail />, '/groups/:groupId', opts)

const renderTeacher = (opts: MockOptions = {}) =>
  renderAt(`/teachers/${TEACHER}`, <TeacherDetail />, '/teachers/:teacherId', opts)

describe('GroupDetail — who teaches Group A? (GOV-11 §4.6)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('answers the question from the group, with the teacher name (P-06)', async () => {
    renderGroup({ permissions: ['groups.view', 'teachers.view'] })
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    await waitFor(() => expect(screen.getByText('EMP-001 · Amina Bensalem')).toBeTruthy())
    // ACT-30 — the role reads in words. The ratified token itself must not be
    // on screen (no raw enum labels).
    expect(screen.getByText('Main teacher')).toBeTruthy()
    expect(screen.queryByText('PRIMARY')).toBeNull()
    expect(screen.getByText('2026-09-01')).toBeTruthy()
    // An open interval reads as "Current", not as a blank cell.
    expect(screen.getByText('Current')).toBeTruthy()
  })

  it('shows an em dash instead of a name without teachers.view, and asks for no teacher list', async () => {
    const fetchMock = renderGroup({ permissions: ['groups.view'] })
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    await waitFor(() => expect(screen.getByText('2026-09-01')).toBeTruthy())
    expect(screen.queryByText('EMP-001 · Amina Bensalem')).toBeNull()
    expect(screen.queryByText('Amina')).toBeNull()
    // R8: the assignment read must not become a teacher-record read. The
    // group-scoped assignment path also contains "/teachers", so it is excluded
    // explicitly — what must be absent is a call to the Teacher BC itself.
    const teacherListCalls = fetchMock.mock.calls
      .map((c) => String(c[0]))
      .filter((u) => u.includes('/teachers') && !u.includes('/groups/'))
    expect(teacherListCalls).toEqual([])
  })

  it('renders no compensation anywhere, though the teacher list carries a salary', async () => {
    renderGroup({ permissions: ['groups.view', 'teachers.view', 'groups.update'] })
    await waitFor(() => expect(screen.getByText('EMP-001 · Amina Bensalem')).toBeTruthy())
    const text = document.body.textContent ?? ''
    for (const forbidden of ['48000', '52000', 'Salary', 'salary', 'Rate', 'Compensation']) {
      expect(text).not.toContain(forbidden)
    }
  })

  it('keeps a closed interval visible with its dates and no End action', async () => {
    renderGroup({
      assignments: [CLOSED_ASSIGNMENT],
      permissions: ['groups.view', 'teachers.view', 'groups.update'],
    })
    await waitFor(() => expect(screen.getByText('2025-09-01')).toBeTruthy())
    expect(screen.getByText('2026-06-30')).toBeTruthy()
    // History is not re-closed, so the row offers no End action.
    expect(screen.queryByRole('button', { name: 'End assignment' })).toBeNull()
  })

  it('shows the empty state when nobody teaches the group yet', async () => {
    renderGroup({ assignments: [] })
    await waitFor(() => expect(screen.getByText('No teacher assigned')).toBeTruthy())
  })
})

describe('GroupDetail — managing the assignment (groups.update)', () => {
  beforeEach(() => vi.restoreAllMocks())

  const WRITER = ['groups.view', 'groups.update', 'teachers.view']

  it('offers no assignment form to a groups.view-only coordinator', async () => {
    renderGroup({ permissions: ['groups.view', 'teachers.view'] })
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Assign teacher' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'End assignment' })).toBeNull()
  })

  it('assigns a teacher with the role and interval the coordinator chose', async () => {
    const fetchMock = renderGroup({ assignments: [], permissions: WRITER })
    await waitFor(() => expect(screen.getByRole('button', { name: 'Assign teacher' })).toBeTruthy())
    await waitFor(() => expect(screen.getByRole('option', { name: 'EMP-001 · Amina Bensalem' })).toBeTruthy())

    fireEvent.change(screen.getByRole('combobox', { name: 'Teacher' }), { target: { value: TEACHER } })
    fireEvent.change(screen.getByRole('combobox', { name: 'Role' }), { target: { value: 'CO_TEACHER' } })
    fireEvent.change(screen.getByLabelText('Effective from'), { target: { value: '2026-09-01' } })
    fireEvent.change(screen.getByLabelText('Notes'), { target: { value: 'Rentrée' } })
    fireEvent.click(screen.getByRole('button', { name: 'Assign teacher' }))

    await waitFor(() => {
      const post = fetchMock.mock.calls.find(
        (c) => (c[1] as RequestInit | undefined)?.method === 'POST'
          && String(c[0]).endsWith(`/groups/${GROUP}/teachers`),
      )
      expect(post).toBeTruthy()
      expect(JSON.parse(String((post?.[1] as RequestInit).body))).toEqual({
        teacher_id: TEACHER,
        effective_from: '2026-09-01',
        role: 'CO_TEACHER',
        notes: 'Rentrée',
      })
    })
  })

  it('surfaces the server’s 409 when a second PRIMARY overlaps (R12)', async () => {
    renderGroup({
      permissions: WRITER,
      assignStatus: 409,
      assignBody: { detail: { code: 'HTTP_ERROR', message: 'A PRIMARY teacher is already assigned to this group for an overlapping period (single active PRIMARY rule)' } },
    })
    await waitFor(() => expect(screen.getByRole('combobox', { name: 'Teacher' })).toBeTruthy())
    fireEvent.change(screen.getByRole('combobox', { name: 'Teacher' }), { target: { value: TEACHER } })
    fireEvent.click(screen.getByRole('button', { name: 'Assign teacher' }))
    await waitFor(() => expect(screen.getByText(/single active PRIMARY rule/)).toBeTruthy())
  })

  it('unassigns by closing the interval — POST …/end, never DELETE', async () => {
    const fetchMock = renderGroup({ permissions: WRITER })
    await waitFor(() => expect(screen.getByRole('button', { name: 'End assignment' })).toBeTruthy())
    // ACT-30 — ending is a two-step, in-row confirmation: no request goes out on
    // the first click, and the date is a real date input, not a free-text prompt.
    fireEvent.click(screen.getByRole('button', { name: 'End assignment' }))
    expect(fetchMock.mock.calls.some((c) => String(c[0]).includes('/end'))).toBe(false)
    fireEvent.change(screen.getByLabelText('Last day of this assignment'), {
      target: { value: '2026-12-31' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Confirm end' }))

    await waitFor(() => {
      const end = fetchMock.mock.calls.find((c) => String(c[0]).endsWith(`/teachers/${OPEN_ASSIGNMENT.id}/end`))
      expect(end).toBeTruthy()
      expect((end?.[1] as RequestInit).method).toBe('POST')
      expect(JSON.parse(String((end?.[1] as RequestInit).body))).toEqual({ effective_to: '2026-12-31' })
    })
    // Nothing in this flow may issue a DELETE.
    expect(fetchMock.mock.calls.some((c) => (c[1] as RequestInit | undefined)?.method === 'DELETE')).toBe(false)
    // The row survives the close and now shows its end date.
    await waitFor(() => expect(screen.getByText('2026-12-31')).toBeTruthy())
    expect(screen.getByText('2026-09-01')).toBeTruthy()
  })

  it('does nothing when the coordinator cancels the confirmation', async () => {
    const fetchMock = renderGroup({ permissions: WRITER })
    await waitFor(() => expect(screen.getByRole('button', { name: 'End assignment' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'End assignment' }))
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    await new Promise((r) => setTimeout(r, 20))
    expect(fetchMock.mock.calls.some((c) => String(c[0]).includes('/end'))).toBe(false)
    // Cancelling puts the row back the way it was: still open, still endable.
    expect(screen.getByText('Current')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'End assignment' })).toBeTruthy()
  })
})

describe('TeacherDetail — which groups does this teacher take? (ACT-28)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('lists the teacher’s groups, closed intervals included', async () => {
    renderTeacher({ permissions: ['teachers.view', 'groups.view'] })
    await waitFor(() => expect(screen.getByText('Amina Bensalem')).toBeTruthy())
    await waitFor(() => expect(screen.getAllByText('G-A1 · Group A1').length).toBeGreaterThan(0))
    expect(screen.getByText('2026-09-01')).toBeTruthy()
    expect(screen.getByText('Current')).toBeTruthy()
    // The earlier interval is the answer to "which groups did this teacher
    // take?" — it stays (R4).
    expect(screen.getByText('2025-09-01')).toBeTruthy()
    expect(screen.getByText('2026-06-30')).toBeTruthy()
  })

  it('hides the panel and asks for nothing without groups.view', async () => {
    const fetchMock = renderTeacher({ permissions: ['teachers.view'] })
    await waitFor(() => expect(screen.getByText('Amina Bensalem')).toBeTruthy())
    expect(screen.queryByText('Groups')).toBeNull()
    expect(fetchMock.mock.calls.some((c) => String(c[0]).includes('/groups'))).toBe(false)
  })

  it('offers no assignment controls on the teacher screen', async () => {
    renderTeacher({ permissions: ['teachers.view', 'teachers.update', 'groups.view', 'groups.update'] })
    await waitFor(() => expect(screen.getAllByText('G-A1 · Group A1').length).toBeGreaterThan(0))
    // Assignment is managed on the group (BD-005: the group owns it).
    expect(screen.queryByRole('button', { name: 'Assign teacher' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'End assignment' })).toBeNull()
  })

  // ACT-30 — the teacher → group leg of the navigation chain.
  it('walks back to the group by name, with the role in words', async () => {
    renderTeacher({ permissions: ['teachers.view', 'groups.view'] })
    await waitFor(() => expect(screen.getAllByRole('link', { name: 'G-A1 · Group A1' }).length).toBe(2))
    const links = screen.getAllByRole('link', { name: 'G-A1 · Group A1' })
    expect(links.every((a) => a.getAttribute('href') === `/groups/${GROUP}`)).toBe(true)
    // Both fixture rows are PRIMARY: the token is never the label here either.
    expect(screen.getAllByText('Main teacher').length).toBe(2)
    expect(screen.queryByText('PRIMARY')).toBeNull()
    expect(document.body.textContent ?? '').not.toContain(GROUP)
  })

  it('reads the group name once, bounded, and falls back to an em dash', async () => {
    // The group behind the assignment is outside the bounded name page, so the
    // label cannot be resolved. The row stays and the link stays usable — what
    // must not happen is a UUID appearing as the label.
    const fetchMock = renderTeacher({
      permissions: ['teachers.view', 'groups.view'],
      teacherGroups: [{ ...OPEN_ASSIGNMENT, group_id: 'grp-unknown' }],
    })
    await waitFor(() => expect(screen.getByRole('link', { name: 'Open this group' })).toBeTruthy())
    expect(screen.getByRole('link', { name: 'Open this group' }).getAttribute('href')).toBe('/groups/grp-unknown')
    expect(document.body.textContent ?? '').not.toContain('grp-unknown')
    const nameReads = fetchMock.mock.calls
      .map((c) => String(c[0]))
      .filter((u) => u.includes('/groups') && !u.includes('/teachers/'))
    expect(nameReads.length).toBe(1)
    expect(nameReads[0]).toContain('limit=100')
  })
})
