import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import StudentDetail from '../screens/StudentDetail'
import GroupDetail from '../screens/GroupDetail'
import LessonView from '../screens/LessonView'
import AcademicYearsList from '../screens/AcademicYearsList'
import ClassesList from '../screens/ClassesList'

const STUDENT = 'stu-1'
const ENR_PENDING = 'enr-pending'
const ENR_ACTIVE = 'enr-active'
const GROUP = 'grp-1'
const LESSON = 'les-1'

interface FetchCall {
  url: string
  init?: RequestInit
}

function seedBackend(permissions: string[]) {
  const calls: FetchCall[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    calls.push({ url: u, init })
    if (u.endsWith('/auth/login')) return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    if (u.endsWith('/users/me')) return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['SA'], permissions, tenant_id: 't1' }) } as Response
    if (u.endsWith(`/students/${STUDENT}`)) {
      return { ok: true, status: 200, json: async () => ({ id: STUDENT, student_code: 'STU-1', first_name: 'Ada', last_name: 'Lovelace', gender: 'FEMALE', status: 'ACTIVE' }) } as Response
    }
    if (u.includes(`/enrollments?student_id=${STUDENT}`)) {
      return {
        ok: true, status: 200,
        json: async () => ([
          { id: ENR_PENDING, student_id: STUDENT, group_id: GROUP, status: 'PENDING' },
          { id: ENR_ACTIVE, student_id: STUDENT, group_id: GROUP, status: 'ACTIVE' },
        ]),
      } as Response
    }
    if (u.includes(`/enrollments/${ENR_PENDING}/activate`) || u.includes(`/enrollments/${ENR_PENDING}/cancel`)) {
      return { ok: true, status: 200, json: async () => ({ id: ENR_PENDING, student_id: STUDENT, status: 'ACTIVE' }) } as Response
    }
    if (u.includes(`/enrollments/${ENR_ACTIVE}/pause`) || u.includes(`/enrollments/${ENR_ACTIVE}/complete`)) {
      return { ok: true, status: 200, json: async () => ({ id: ENR_ACTIVE, student_id: STUDENT, status: 'PAUSED' }) } as Response
    }
    if (u.endsWith(`/groups/${GROUP}`)) {
      return { ok: true, status: 200, json: async () => ({ id: GROUP, code: 'G-A1', name: 'Group A1', min_capacity: 1, max_capacity: 30, status: 'PLANNING' }) } as Response
    }
    if (u.includes(`/groups/${GROUP}/status`)) {
      return { ok: true, status: 200, json: async () => ({ id: GROUP, code: 'G-A1', name: 'Group A1', status: 'OPEN' }) } as Response
    }
    if (u.endsWith(`/lessons/${LESSON}`)) {
      return { ok: true, status: 200, json: async () => ({ id: LESSON, group_id: GROUP, lesson_number: 1, status: 'SCHEDULED', teacher_name: 'Prof One' }) } as Response
    }
    if (u.includes(`/lessons/${LESSON}/cancel`) || u.includes(`/lessons/${LESSON}/postpone`)) {
      return { ok: true, status: 200, json: async () => ({ id: LESSON, group_id: GROUP, lesson_number: 1, status: 'CANCELLED' }) } as Response
    }
    if (u.includes('/lessons?')) {
      return { ok: true, status: 200, json: async () => ([]) } as Response
    }
    if (u.includes('/attendance')) {
      return { ok: true, status: 200, json: async () => ([]) } as Response
    }
    if (u.endsWith('/academic-years')) {
      return { ok: true, status: 200, json: async () => ([{ id: 'ay-1', name: 'AY2026', start_date: '2026-09-01', end_date: '2027-06-30', status: 'ACTIVE', is_current: true }]) } as Response
    }
    if (u.endsWith('/classes')) {
      return { ok: true, status: 200, json: async () => ([{ id: 'cls-1', code: 'C1', name: 'Class One', capacity: 30, display_order: 1, is_active: true, program_id: 'p1', academic_year_id: 'ay-1' }]) } as Response
    }
    if (u.includes(`/classes/cls-1`) && init?.method === 'PUT') {
      return { ok: true, status: 200, json: async () => ({ id: 'cls-1', code: 'C1', name: 'Class One', capacity: 30, display_order: 1, is_active: false }) } as Response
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

function renderAt(path: string, _element: React.ReactNode, permissions: string[]) {
  const calls = seedBackend(permissions)
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/students/:studentId" element={<StudentDetail />} />
            <Route path="/groups/:groupId" element={<GroupDetail />} />
            <Route path="/lessons/:lessonId" element={<LessonView />} />
            <Route path="/academic-years" element={<AcademicYearsList />} />
            <Route path="/classes" element={<ClassesList />} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return calls
}

describe('Enrollment lifecycle (StudentDetail)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows only legal actions per the certified matrix', async () => {
    renderAt(`/students/${STUDENT}`, <StudentDetail />, ['students.view', 'enrollments.view', 'enrollments.update'])
    await waitFor(() => expect(screen.getByText('Ada Lovelace')).toBeTruthy())
    // PENDING row → Activate + Cancel. The enrollments panel is a lazy tab
    // (ACT-14), so the rows arrive after the identity header.
    expect((await screen.findAllByRole('button', { name: 'Activate' })).length).toBeGreaterThan(0)
    expect(screen.getAllByRole('button', { name: 'Cancel' }).length).toBeGreaterThan(0)
    // ACTIVE row → Pause, Complete (legal targets from ACTIVE)
    expect(screen.getAllByRole('button', { name: 'Pause' }).length).toBeGreaterThan(0)
    expect(screen.getAllByRole('button', { name: 'Complete' }).length).toBeGreaterThan(0)
  })

  it('executes a legal transition and refreshes state', async () => {
    const calls = renderAt(`/students/${STUDENT}`, <StudentDetail />, ['students.view', 'enrollments.view', 'enrollments.update'])
    await waitFor(() => expect(screen.getByText('Ada Lovelace')).toBeTruthy())
    fireEvent.click((await screen.findAllByRole('button', { name: 'Activate' }))[0])
    await waitFor(() => expect(calls.some((c) => c.url.includes(`/enrollments/${ENR_PENDING}/activate`))).toBe(true))
  })

  it('hides all lifecycle actions without enrollments.update', async () => {
    renderAt(`/students/${STUDENT}`, <StudentDetail />, ['students.view', 'enrollments.view'])
    await waitFor(() => expect(screen.getByText('Ada Lovelace')).toBeTruthy())
    // Wait for the lazy panel to render its rows, so the absence below is a
    // real absence and not just an unmounted tab.
    expect(await screen.findByText('Pending')).toBeTruthy()
    expect(screen.queryAllByRole('button', { name: 'Activate' }).length).toBe(0)
    expect(screen.queryAllByRole('button', { name: 'Complete' }).length).toBe(0)
  })
})

describe('Group lifecycle (GroupDetail)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows the legal PLANNING transition (→ Open) and executes it', async () => {
    const calls = renderAt(`/groups/${GROUP}`, <GroupDetail />, ['groups.view', 'groups.update'])
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    expect(screen.getByRole('button', { name: '→ Open' })).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: '→ Open' }))
    await waitFor(() => expect(calls.some((c) => c.url.includes(`/groups/${GROUP}/status`) && String(c.init?.body).includes('"OPEN"'))).toBe(true))
  })

  it('hides transition buttons without groups.update', async () => {
    renderAt(`/groups/${GROUP}`, <GroupDetail />, ['groups.view'])
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    expect(screen.queryByRole('button', { name: '→ Open' })).toBeNull()
  })
})

describe('Lesson lifecycle (LessonView)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows cancel/postpone for SCHEDULED and executes cancel with confirmation', async () => {
    const calls = renderAt(`/lessons/${LESSON}`, <LessonView />, ['teaching.view', 'teaching.update'])
    await waitFor(() => expect(screen.getByText('Lesson 1')).toBeTruthy())
    expect(screen.getByRole('button', { name: 'Cancel lesson' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Postpone' })).toBeTruthy()
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    vi.spyOn(window, 'prompt').mockReturnValue(null)
    fireEvent.click(screen.getByRole('button', { name: 'Cancel lesson' }))
    await waitFor(() => expect(calls.some((c) => c.url.includes(`/lessons/${LESSON}/cancel`))).toBe(true))
  })

  it('hides lifecycle actions without teaching.update', async () => {
    renderAt(`/lessons/${LESSON}`, <LessonView />, ['teaching.view'])
    await waitFor(() => expect(screen.getByText('Lesson 1')).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Cancel lesson' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Postpone' })).toBeNull()
  })
})

describe('Academic Years (list)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders the academic years list', async () => {
    renderAt('/academic-years', <AcademicYearsList />, ['academic_years.view'])
    await waitFor(() => expect(screen.getByText('AY2026')).toBeTruthy())
    expect(screen.getByText('Active')).toBeTruthy()
  })
})

describe('Classes (list + lifecycle)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders classes and deactivates via is_active=false', async () => {
    const calls = renderAt('/classes', <ClassesList />, ['classes.view', 'classes.update'])
    await waitFor(() => expect(screen.getByText('Class One')).toBeTruthy())
    expect(screen.getByRole('button', { name: 'Deactivate' })).toBeTruthy()
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    fireEvent.click(screen.getByRole('button', { name: 'Deactivate' }))
    await waitFor(() => expect(calls.some((c) => c.url.includes('/classes/cls-1') && c.init?.method === 'PUT' && String(c.init?.body).includes('"is_active":false'))).toBe(true))
  })

  it('hides lifecycle buttons without classes.update', async () => {
    renderAt('/classes', <ClassesList />, ['classes.view'])
    await waitFor(() => expect(screen.getByText('Class One')).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Deactivate' })).toBeNull()
  })
})
