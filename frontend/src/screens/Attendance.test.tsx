import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import Attendance from '../screens/Attendance'

const ENROLLMENT_ID = 'enr-0000000000000000000000000001'
const SESSION_ID = 'ses-0000000000000000000000000001'

interface FetchCall {
  url: string
  init?: RequestInit
}

function seedBackend(permissions: string[], enrollmentStatus: string) {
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
    if (u.endsWith('/sessions')) {
      return { ok: true, status: 200, json: async () => ([{ id: SESSION_ID, group_id: 'g1', starts_at: '2026-09-01T09:00:00Z', duration_minutes: 90, room: 'R1' }]) } as Response
    }
    if (u.endsWith('/enrollments')) {
      return { ok: true, status: 200, json: async () => ([{ id: ENROLLMENT_ID, student_id: 'stu-1', group_id: 'g1', status: enrollmentStatus, level_code: 'L1' }]) } as Response
    }
    if (u.includes('/attendance')) {
      return { ok: true, status: 200, json: async () => ([]) } as Response
    }
    return { ok: true, status: 200, json: async () => ({}) } as Response
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return calls
}

async function selectOption(label: string, value: string) {
  const el = screen.getByLabelText(label)
  await waitFor(() => {
    const opt = el.querySelector(`option[value="${value}"]`)
    if (!opt) throw new Error('option not loaded yet')
  })
  fireEvent.change(el, { target: { value } })
}

function Harness({ children }: { children: React.ReactNode }) {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('admin', 'pw')}>login</button>
      {children}
    </div>
  )
}

function renderAttendance(permissions: string[], enrollmentStatus = 'ACTIVE') {
  const calls = seedBackend(permissions, enrollmentStatus)
  render(
    <MemoryRouter>
      <AuthProvider>
        <Harness>
          <Attendance />
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
  return calls
}

describe('Attendance actor RBAC (Reception-recorded; Teacher view-only)', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('shows the record workflow for a user WITH attendance.record (Reception/School Admin)', async () => {
    renderAttendance(['attendance.view', 'attendance.record', 'enrollments.view'])
    await waitFor(() => expect(screen.getByRole('button', { name: 'Record attendance' })).toBeTruthy())
    expect(screen.getByText('Learning sessions')).toBeTruthy()
  })

  it('hides the record workflow for a Teacher (attendance.view only — no attendance.record)', async () => {
    renderAttendance(['attendance.view', 'enrollments.view'])
    // Sessions remain visible (attendance.view retained)…
    await waitFor(() => expect(screen.getByText('Learning sessions')).toBeTruthy())
    await waitFor(() => expect(screen.getByText('R1')).toBeTruthy())
    // …but no record form / Record button (attendance.record absent).
    expect(screen.queryByRole('button', { name: 'Record attendance' })).toBeNull()
    expect(screen.queryByLabelText('Status')).toBeNull()
  })

  it('shows the read-only empty state without attendance.view', async () => {
    renderAttendance(['students.view'])
    await waitFor(() => expect(screen.getByText(/No access/)).toBeTruthy())
  })
})

describe('Attendance (H-2 lowercase status contract)', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('submits the lowercase API status values, not uppercase name-tokens', async () => {
    const calls = renderAttendance(['attendance.view', 'attendance.record', 'enrollments.view'])
    await waitFor(() => expect(screen.getByLabelText('Session')).toBeTruthy())
    // H-2: option values must be the API enum (present/late/absent/excused).
    const options = Array.from(screen.getByLabelText('Status').querySelectorAll('option'))
      .map((o) => ({ value: (o as HTMLOptionElement).value, label: (o as HTMLOptionElement).textContent }))
    expect(options).toEqual([
      { value: 'present', label: 'Present' },
      { value: 'late', label: 'Late' },
      { value: 'absent', label: 'Absent' },
      { value: 'excused', label: 'Excused' },
    ])
    // Select session + enrollment and record.
    await selectOption('Session', SESSION_ID)
    await selectOption('Enrollment', ENROLLMENT_ID)
    fireEvent.click(screen.getByRole('button', { name: 'Record attendance' }))
    await waitFor(() => {
      const post = calls.find((c) => c.url === '/attendance')
      expect(post).toBeTruthy()
      expect(JSON.parse(String(post!.init?.body))).toEqual({
        session_id: SESSION_ID,
        enrollment_id: ENROLLMENT_ID,
        status: 'present',
      })
    })
  })
})

describe('Attendance (H-3 ACTIVE-enrollment context)', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('shows the ACTIVE-enrollment rule and disables recording for non-ACTIVE enrollments', async () => {
    renderAttendance(['attendance.view', 'attendance.record', 'enrollments.view'], 'PENDING')
    await waitFor(() => expect(screen.getByLabelText('Enrollment')).toBeTruthy())
    expect(screen.getByText(/can only be recorded for an active enrollment/i)).toBeTruthy()
    await selectOption('Enrollment', ENROLLMENT_ID)
    // The selected enrollment is PENDING -> record button disabled + context shown.
    await waitFor(() => expect(screen.getByText(/cannot be recorded for this enrollment state/i)).toBeTruthy())
    const button = screen.getByRole('button', { name: 'Record attendance' }) as HTMLButtonElement
    expect(button.disabled).toBe(true)
  })

  it('enables recording for an ACTIVE enrollment and shows the acted-upon context', async () => {
    renderAttendance(['attendance.view', 'attendance.record', 'enrollments.view'], 'ACTIVE')
    await waitFor(() => expect(screen.getByLabelText('Enrollment')).toBeTruthy())
    await selectOption('Enrollment', ENROLLMENT_ID)
    await selectOption('Session', SESSION_ID)
    await waitFor(() => expect(screen.getByText(/Acting on enrollment/i)).toBeTruthy())
    expect(screen.getByText('ACTIVE')).toBeTruthy()
    const button = screen.getByRole('button', { name: 'Record attendance' }) as HTMLButtonElement
    expect(button.disabled).toBe(false)
  })

  it('falls back to a manual enrollment id input for roles without enrollments.view', async () => {
    // Teacher-like: attendance.record without enrollments.view.
    renderAttendance(['attendance.view', 'attendance.record'])
    await waitFor(() => expect(screen.getByPlaceholderText('enrollment id')).toBeTruthy())
    // The rule hint is still visible without the enrollment list.
    expect(screen.getByText(/can only be recorded for an active enrollment/i)).toBeTruthy()
  })
})
