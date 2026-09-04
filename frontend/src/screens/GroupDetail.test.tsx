import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import GroupDetail from './GroupDetail'

// GroupDetail enrollment-request contract tests (H-1 route mapping; the
// backend GET /enrollments returns list[EnrollmentResponse] — a JSON array).
// Covers: normal array payload, unexpected-but-200 object payload (the
// Lifecycle.test fallback shape that caused the unhandled rejections),
// empty array, and error response. None of these may crash the screen.
//
// ACT-10 (E-5): the roster is now a bounded server query. The mock therefore
// applies the ``group_id`` filter itself, exactly as the route does — a test
// that filtered client-side would keep passing after the screen stopped
// asking for the right rows.

const GROUP = 'grp-1'

interface MockOptions {
  enrollments: unknown
  lessons?: unknown
  enrollmentsStatus?: number
  permissions?: string[]
}

function seedBackend({ enrollments, lessons = [], enrollmentsStatus = 200, permissions = ['groups.view'] }: MockOptions) {
  const fetchMock = vi.fn(async (url: RequestInfo) => {
    const u = String(url)
    if (u.endsWith('/auth/login')) return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    if (u.endsWith('/users/me')) return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['SA'], permissions, tenant_id: 't1' }) } as Response
    if (u.endsWith(`/groups/${GROUP}`)) {
      return { ok: true, status: 200, json: async () => ({ id: GROUP, code: 'G-A1', name: 'Group A1', min_capacity: 1, max_capacity: 30, status: 'PLANNING', subject_id: 'sub-1', program_id: 'prg-1', level_id: 'lvl-1' }) } as Response
    }
    if (u.endsWith('/subjects')) return { ok: true, status: 200, json: async () => ([{ id: 'sub-1', code: 'ENG', name: 'English' }]) } as Response
    if (u.endsWith('/programs')) return { ok: true, status: 200, json: async () => ([{ id: 'prg-1', code: 'PRG-ENG', name: 'English Program' }]) } as Response
    if (u.endsWith('/curricula')) return { ok: true, status: 200, json: async () => ([{ id: 'cur-1', code: 'FNF', name: 'Family and Friends' }]) } as Response
    if (u.endsWith('/levels')) return { ok: true, status: 200, json: async () => ([{ id: 'lvl-1', code: 'L1', name: 'Level 1', curriculum_id: 'cur-1' }]) } as Response
    // ACT-30: the name-resolution read is bounded (`?limit=100`), so the mock
    // matches the path rather than the whole URL.
    if (u.includes('/students')) return { ok: true, status: 200, json: async () => ([{ id: 'stu-1', student_code: 'S1', first_name: 'Ada', last_name: 'Lovelace' }]) } as Response
    if (u.includes('/lessons?')) return { ok: true, status: 200, json: async () => lessons } as Response
    if (u.includes('/enrollments')) {
      const ok = enrollmentsStatus >= 200 && enrollmentsStatus < 300
      const wanted = new URL(u, 'http://x').searchParams.get('group_id')
      const body = ok && wanted && Array.isArray(enrollments)
        ? (enrollments as Array<Record<string, unknown>>).filter(
            (e) => e.group_id === wanted || e.current_group_id === wanted,
          )
        : enrollments
      return { ok, status: enrollmentsStatus, json: async () => body } as Response
    }
    return { ok: true, status: 200, json: async () => ({}) } as Response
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

function renderGroupDetail(opts: MockOptions) {
  const fetchMock = seedBackend(opts)
  render(
    <MemoryRouter initialEntries={[`/groups/${GROUP}`]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/groups/:groupId" element={<GroupDetail />} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return fetchMock
}

describe('GroupDetail enrollment response handling', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders matching enrollments from a normal array response', async () => {
    renderGroupDetail({
      enrollments: [
        { id: 'enr-1', student_id: 'stu-1', group_id: GROUP, status: 'ACTIVE' },
        { id: 'enr-2', student_id: 'stu-2', group_id: 'other-group', status: 'ACTIVE' },
      ],
    })
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    // Human-readable enrollment label — no raw UUID slice anywhere.
    await waitFor(() => expect(document.querySelectorAll('tbody tr').length).toBe(1))
    expect(screen.queryByText(/enr-/)).toBeNull()
  })

  it('does not crash on an unexpected 200 object payload (treats as no rows)', async () => {
    // This is the exact shape the Lifecycle.test fallback mock returned for
    // the unfiltered /enrollments call: ok:true with a plain object body.
    const rejections: unknown[] = []
    const onUnhandled = (e: unknown) => rejections.push(e)
    window.addEventListener('unhandledrejection', onUnhandled)
    try {
      renderGroupDetail({ enrollments: {} })
      await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
      // the screen settles on the empty state, no (e.data ?? []).filter crash
      await waitFor(() => expect(screen.getByText('No enrollments in this group')).toBeTruthy())
      await new Promise((r) => setTimeout(r, 50))
      expect(rejections).toEqual([])
    } finally {
      window.removeEventListener('unhandledrejection', onUnhandled)
    }
  })

  it('shows the empty state for an empty array response', async () => {
    renderGroupDetail({ enrollments: [] })
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    await waitFor(() => expect(screen.getByText('No enrollments in this group')).toBeTruthy())
  })

  it('renders the group when the enrollment request fails (error response)', async () => {
    renderGroupDetail({ enrollments: { detail: { code: 'HTTP_ERROR', message: 'boom' } }, enrollmentsStatus: 500 })
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    // failed enrollment fetch is skipped (enrollments stays null): the
    // section renders an empty table — no crash, no group-level error state
    expect(screen.queryByText('boom')).toBeNull()
    expect(screen.getByText('Enrollment')).toBeTruthy()
    expect(document.querySelectorAll('tbody tr').length).toBe(0)
  })

  it('asks the server for this group’s roster instead of every enrollment', async () => {
    const fetchMock = renderGroupDetail({
      enrollments: [{ id: 'enr-1', student_id: 'stu-1', group_id: GROUP, status: 'ACTIVE' }],
    })
    // resolvePath strips the /api/v1 prefix for business routes, so the wire
    // path is /enrollments (H-1 route mapping).
    const enrollmentCalls = () => fetchMock.mock.calls
      .map((c) => String(c[0]))
      .filter((u) => u.includes('/enrollments'))
    await waitFor(() => expect(enrollmentCalls().length).toBeGreaterThan(0))
    // Every enrollment request is bounded to this group — an unfiltered one
    // would be the client scan ACT-10 removed.
    expect(enrollmentCalls().every((u) => u.includes(`group_id=${GROUP}`))).toBe(true)
  })

  it('renders a roster row whose membership is carried by current_group_id', async () => {
    renderGroupDetail({
      enrollments: [{ id: 'enr-c', student_id: 'stu-1', current_group_id: GROUP, status: 'ACTIVE' }],
    })
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    expect(screen.queryByText(/enr-/)).toBeNull()
  })

  it('renders human-readable academic context and student names (ACADEMIC-01)', async () => {
    renderGroupDetail({
      enrollments: [{ id: 'enr-1', student_id: 'stu-1', group_id: GROUP, status: 'ACTIVE' }],
      permissions: ['groups.view', 'subjects.view', 'programs.view', 'curriculum.view', 'levels.view', 'students.view'],
    })
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    // Academic context rows (no raw UUIDs).
    expect(screen.getByText('ENG · English')).toBeTruthy()
    expect(screen.getByText('PRG-ENG · English Program')).toBeTruthy()
    expect(screen.getByText('FNF · Family and Friends')).toBeTruthy()
    expect(screen.getByText('L1 · Level 1')).toBeTruthy()
    // The students table shows the student name instead of the raw UUID.
    expect(screen.getByText('S1 · Ada Lovelace')).toBeTruthy()
    expect(screen.queryByText('stu-1')).toBeNull()
  })
})
