import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import EnrollmentsList from './EnrollmentsList'

// ACT-10 (E-5) — a group roster is a bounded server query. The mock applies
// the ``group_id`` filter itself, exactly as the route does, so a screen that
// went back to scanning every enrollment client-side would fail here.
//
// resolvePath strips the /api/v1 prefix for business routes, so the wire path
// is /enrollments (H-1 route mapping).

const ROWS = [
  { id: 'enr-1', student_id: 'stu-1', group_id: 'grp-1', level_code: 'L1', level_name: 'Level 1', status: 'ACTIVE' },
  { id: 'enr-2', student_id: 'stu-2', group_id: 'grp-2', level_code: 'L1', level_name: 'Level 1', status: 'ACTIVE' },
  { id: 'enr-3', student_id: 'stu-3', group_id: null, level_code: 'L1', level_name: 'Level 1', status: 'PENDING' },
]

function seedFetch() {
  const fetchMock = vi.fn(async (url: RequestInfo) => {
    const u = String(url)
    if (u.endsWith('/auth/login')) return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    if (u.endsWith('/users/me')) return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['SA'], permissions: ['enrollments.view', 'students.view', 'groups.view'], tenant_id: 't1' }) } as Response
    if (u.includes('/students')) return { ok: true, status: 200, json: async () => ([
      { id: 'stu-1', student_code: 'S1', first_name: 'Ada', last_name: 'Lovelace' },
      { id: 'stu-2', student_code: 'S2', first_name: 'Grace', last_name: 'Hopper' },
      { id: 'stu-3', student_code: 'S3', first_name: 'Alan', last_name: 'Turing' },
    ]) } as Response
    if (u.includes('/groups')) return { ok: true, status: 200, json: async () => ([
      { id: 'grp-1', code: 'G-1', name: 'Group One' },
      { id: 'grp-2', code: 'G-2', name: 'Group Two' },
    ]) } as Response
    if (u.includes('/enrollments')) {
      const wanted = new URL(u, 'http://x').searchParams.get('group_id')
      const body = wanted ? ROWS.filter((r) => r.group_id === wanted) : ROWS
      return { ok: true, status: 200, json: async () => body } as Response
    }
    return { ok: true, status: 200, json: async () => [] } as Response
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return fetchMock
}

function Harness() {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('a@b.c', 'pw')}>login</button>
      <EnrollmentsList />
    </div>
  )
}

function renderList(entry: string) {
  const fetchMock = seedFetch()
  render(
    <MemoryRouter initialEntries={[entry]}>
      <AuthProvider><Harness /></AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return () => fetchMock.mock.calls
    .map((c) => String(c[0]))
    .filter((u) => u.includes('/enrollments'))
}

describe('EnrollmentsList — ACT-10 group roster', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('requests the roster from the server when group_id is in the URL', async () => {
    const enrollmentCalls = renderList('/enrollments?group_id=grp-1')
    await waitFor(() => expect(enrollmentCalls().length).toBeGreaterThan(0))
    expect(enrollmentCalls().every((u) => u.includes('group_id=grp-1'))).toBe(true)

    await waitFor(() => expect(document.querySelectorAll('tbody tr').length).toBe(1))
    expect(screen.getByText('Ada Lovelace')).toBeTruthy()
    expect(screen.queryByText('Grace Hopper')).toBeNull()
    expect(screen.getByTestId('roster-filter-note').textContent).toContain('Group One')
  })

  it('leaves the unfiltered list unchanged when no group is given', async () => {
    const enrollmentCalls = renderList('/enrollments')
    await waitFor(() => expect(enrollmentCalls().length).toBeGreaterThan(0))
    expect(enrollmentCalls().some((u) => u.includes('group_id'))).toBe(false)

    // Every enrollment, including the one that has no group at all.
    await waitFor(() => expect(document.querySelectorAll('tbody tr').length).toBe(3))
    expect(screen.queryByTestId('roster-filter-note')).toBeNull()
  })

  it('shows an honest empty roster rather than the whole tenant', async () => {
    const enrollmentCalls = renderList('/enrollments?group_id=grp-empty')
    await waitFor(() => expect(enrollmentCalls().length).toBeGreaterThan(0))
    await waitFor(() => expect(screen.getByText('No enrollments in this group')).toBeTruthy())
    expect(document.querySelectorAll('tbody tr').length).toBe(0)
  })
})
