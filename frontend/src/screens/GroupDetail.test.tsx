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

const GROUP = 'grp-1'

interface MockOptions {
  enrollments: unknown
  lessons?: unknown
  enrollmentsStatus?: number
}

function seedBackend({ enrollments, lessons = [], enrollmentsStatus = 200 }: MockOptions) {
  const fetchMock = vi.fn(async (url: RequestInfo) => {
    const u = String(url)
    if (u.endsWith('/auth/login')) return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    if (u.endsWith('/users/me')) return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['SA'], permissions: ['groups.view'], tenant_id: 't1' }) } as Response
    if (u.endsWith(`/groups/${GROUP}`)) {
      return { ok: true, status: 200, json: async () => ({ id: GROUP, code: 'G-A1', name: 'Group A1', min_capacity: 1, max_capacity: 30, status: 'PLANNING' }) } as Response
    }
    if (u.includes('/lessons?')) return { ok: true, status: 200, json: async () => lessons } as Response
    if (u.endsWith('/enrollments')) {
      return { ok: enrollmentsStatus >= 200 && enrollmentsStatus < 300, status: enrollmentsStatus, json: async () => enrollments } as Response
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
  seedBackend(opts)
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
    await waitFor(() => expect(screen.getByText('enr-1')).toBeTruthy())
    // client-side group filter: only this group's enrollment is listed
    expect(screen.queryByText('enr-2')).toBeNull()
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

  it('filters by current_group_id when group_id is absent', async () => {
    renderGroupDetail({
      enrollments: [{ id: 'enr-c', student_id: 'stu-1', current_group_id: GROUP, status: 'ACTIVE' }],
    })
    await waitFor(() => expect(screen.getByText('enr-c')).toBeTruthy())
  })
})
