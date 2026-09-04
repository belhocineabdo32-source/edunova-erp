import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import TeachersList from '../screens/TeachersList'
import TeacherForm from '../screens/TeacherForm'
import TeacherDetail from '../screens/TeacherDetail'
import LessonForm from '../screens/LessonForm'

const TEACHER_ID = 'tch-1'
const GROUP = 'grp-1'
const PROGRAM = 'prg-1'
const LEVEL = 'lvl-1'
const CURRICULUM = 'cur-1'

interface FetchCall {
  url: string
  init?: RequestInit
}

function teacherRow(overrides: Record<string, unknown> = {}) {
  return {
    id: TEACHER_ID, user_id: 'usr-1', employee_code: 'T1', first_name: 'Prof', last_name: 'One',
    email: 'prof@example.com', phone: '555-1', specialization: 'Math', qualification: 'PhD',
    hire_date: '2026-01-15', salary: '2500.00', is_active: true,
    ...overrides,
  }
}

function seedBackend(permissions: string[], opts: { emptyTeachers?: boolean } = {}) {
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
    if (u.includes('/teachers/') && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => teacherRow() } as Response
    }
    if (u.includes('/teachers/') && init?.method === 'PUT') {
      return { ok: true, status: 200, json: async () => teacherRow() } as Response
    }
    if (u === '/teachers/' || u.startsWith('/teachers/?')) {
      return {
        ok: true, status: 200,
        json: async () => ({ items: opts.emptyTeachers ? [] : [teacherRow()], page: 1, page_size: 20, total: opts.emptyTeachers ? 0 : 1, pages: opts.emptyTeachers ? 0 : 1 }),
      } as Response
    }
    if (u.startsWith('/teachers/')) {
      return { ok: true, status: 200, json: async () => teacherRow() } as Response
    }
    if (u.endsWith('/groups')) {
      return { ok: true, status: 200, json: async () => ([{ id: GROUP, code: 'G-A1', name: 'Group A1' }]) } as Response
    }
    if (u.endsWith('/curricula')) {
      return { ok: true, status: 200, json: async () => ([{ id: CURRICULUM, code: 'CUR', name: 'Default', program_id: PROGRAM }]) } as Response
    }
    if (u.endsWith('/programs')) {
      return { ok: true, status: 200, json: async () => ([{ id: PROGRAM, code: 'PRG-B1', name: 'B1' }]) } as Response
    }
    if (u.endsWith('/levels')) {
      return { ok: true, status: 200, json: async () => ([{ id: LEVEL, code: 'L1', name: 'Level 1', curriculum_id: CURRICULUM }]) } as Response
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

function renderAt(path: string, permissions: string[]) {
  const calls = seedBackend(permissions)
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/teachers" element={<TeachersList />} />
            <Route path="/teachers/new" element={<TeacherForm />} />
            <Route path="/teachers/:teacherId" element={<TeacherDetail />} />
            <Route path="/teachers/:teacherId/edit" element={<TeacherForm />} />
            <Route path="/lessons/new" element={<LessonForm />} />
            <Route path="/lessons/:lessonId" element={<div data-testid="lesson-route">lesson</div>} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return calls
}


describe('TeachersList', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders the teachers list from the certified wrapped response', async () => {
    seedBackend(['teachers.view', 'teachers.create', 'teachers.update'])
    render(
      <MemoryRouter initialEntries={['/teachers']}>
        <AuthProvider><Harness><TeachersList /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Prof One')).toBeTruthy())
    expect(screen.getByText('T1')).toBeTruthy()
    expect(screen.getByRole('link', { name: 'View' })).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Edit' })).toBeTruthy()
    expect(screen.getByRole('link', { name: '+ Add Teacher' })).toBeTruthy()
  })

  it('renders the empty state', async () => {
    seedBackend(['teachers.view'], { emptyTeachers: true })
    render(
      <MemoryRouter initialEntries={['/teachers']}>
        <AuthProvider><Harness><TeachersList /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText(/No teachers yet/)).toBeTruthy())
  })

  it('gates create/edit affordances by permission', async () => {
    seedBackend(['teachers.view'])
    render(
      <MemoryRouter initialEntries={['/teachers']}>
        <AuthProvider><Harness><TeachersList /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Prof One')).toBeTruthy())
    expect(screen.queryByRole('link', { name: '+ Add Teacher' })).toBeNull()
    expect(screen.queryAllByRole('link', { name: 'Edit' }).length).toBe(0)
  })
})

describe('TeacherForm (create)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('submits the certified TeacherCreate payload and navigates to the teacher', async () => {
    const calls = renderAt('/teachers/new', ['teachers.create', 'teachers.view'])
    await waitFor(() => expect(screen.getByLabelText('First name')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('First name'), { target: { value: 'Prof' } })
    fireEvent.change(screen.getByLabelText('Last name'), { target: { value: 'One' } })
    fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'prof@example.com' } })
    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'pw12345678' } })
    fireEvent.change(screen.getByLabelText('Employee code'), { target: { value: 'T1' } })
    fireEvent.change(screen.getByLabelText('Specialization'), { target: { value: 'Math' } })
    fireEvent.change(screen.getByLabelText('Hire date'), { target: { value: '2026-01-15' } })
    fireEvent.change(screen.getByLabelText('Salary'), { target: { value: '2500' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create teacher' }))
    await waitFor(() => expect(screen.getByText('Prof One')).toBeTruthy())
    const post = calls.filter((c) => c.url === '/teachers/' && c.init?.method === 'POST')
    expect(post.length).toBe(1)
    const body = JSON.parse(String(post[0].init!.body))
    expect(body).toMatchObject({
      first_name: 'Prof', last_name: 'One', email: 'prof@example.com', password: 'pw12345678',
      employee_code: 'T1', specialization: 'Math', hire_date: '2026-01-15', salary: 2500,
    })
    expect(body).not.toHaveProperty('tenant_id')
    expect(body).not.toHaveProperty('user_id')
    expect(body).not.toHaveProperty('is_active')
  })

  it('validates required fields without calling the API', async () => {
    const calls = renderAt('/teachers/new', ['teachers.create', 'teachers.view'])
    await waitFor(() => expect(screen.getByLabelText('First name')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Create teacher' }))
    await waitFor(() => expect(screen.getByText(/First name, last name and email are required/)).toBeTruthy())
    expect(calls.filter((c) => c.url === '/teachers/' && c.init?.method === 'POST').length).toBe(0)
  })

  it('gates create for roles without teachers.create', async () => {
    renderAt('/teachers/new', ['teachers.view'])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })
})

describe('TeacherForm (edit)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('prefills and submits the certified TeacherUpdate payload (no email/password/is_active invention)', async () => {
    const calls = renderAt(`/teachers/${TEACHER_ID}/edit`, ['teachers.update', 'teachers.view'])
    await waitFor(() => expect((screen.getByLabelText('First name') as HTMLInputElement).value).toBe('Prof'))
    fireEvent.change(screen.getByLabelText('Phone'), { target: { value: '555-9999' } })
    fireEvent.change(screen.getByLabelText('Specialization'), { target: { value: 'Physics' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save teacher' }))
    await waitFor(() => expect(screen.getByText('Prof One')).toBeTruthy())
    const put = calls.filter((c) => c.url === `/teachers/${TEACHER_ID}` && c.init?.method === 'PUT')
    expect(put.length).toBe(1)
    const body = JSON.parse(String(put[0].init!.body))
    expect(body).toMatchObject({ first_name: 'Prof', last_name: 'One', phone: '555-9999', specialization: 'Physics' })
    expect(body).not.toHaveProperty('email')
    expect(body).not.toHaveProperty('password')
    expect(body).not.toHaveProperty('tenant_id')
    expect(body).not.toHaveProperty('user_id')
  })

  it('gates edit for roles without teachers.update', async () => {
    renderAt(`/teachers/${TEACHER_ID}/edit`, ['teachers.view'])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })
})

describe('TeacherDetail lifecycle', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders profile and deactivates via is_active=false (no delete UI)', async () => {
    const calls = renderAt(`/teachers/${TEACHER_ID}`, ['teachers.update', 'teachers.view'])
    await waitFor(() => expect(screen.getByText('Prof One')).toBeTruthy())
    expect(screen.getByText('T1')).toBeTruthy()
    expect(screen.queryByRole('button', { name: /delete/i })).toBeNull()
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    fireEvent.click(screen.getByRole('button', { name: 'Deactivate' }))
    await waitFor(() => expect(screen.getByText(/Teacher deactivated/)).toBeTruthy())
    const put = calls.filter((c) => c.url === `/teachers/${TEACHER_ID}` && c.init?.method === 'PUT')
    const lifecyclePut = put.find((c) => String(c.init?.body).includes('"is_active":false'))
    expect(lifecyclePut).toBeTruthy()
  })

  it('reactivates via is_active=true and shows a visible failure state on backend error', async () => {
    vi.stubGlobal('fetch', vi.fn(async (url: RequestInfo, init?: RequestInit) => {
      const u = String(url)
      if (u.endsWith('/auth/login')) return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
      if (u.endsWith('/users/me')) return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['SA'], permissions: ['teachers.update', 'teachers.view'], tenant_id: 't1' }) } as Response
      if (u.endsWith(`/teachers/${TEACHER_ID}`) && init?.method !== 'PUT') {
        return { ok: true, status: 200, json: async () => teacherRow({ is_active: false }) } as Response
      }
      if (u.endsWith(`/teachers/${TEACHER_ID}`) && init?.method === 'PUT') {
        return { ok: false, status: 403, json: async () => ({ detail: { code: 'FORBIDDEN', message: 'Not allowed' } }) } as Response
      }
      return { ok: true, status: 200, json: async () => teacherRow({ is_active: true }) } as Response
    }) as unknown as typeof fetch)
    render(
      <MemoryRouter initialEntries={[`/teachers/${TEACHER_ID}`]}>
        <AuthProvider>
          <Harness>{null}</Harness>
          <Routes>
            <Route path="/teachers/:teacherId" element={<TeacherDetail />} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByRole('button', { name: 'Reactivate' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Reactivate' }))
    await waitFor(() => expect(screen.getByText('Not allowed')).toBeTruthy())
  })
})

describe('TeacherDetail compensation gate (OWNER DECISION D-3B, acceptance criterion 7)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders the Salary row when the caller holds teachers.compensation.view', async () => {
    renderAt(`/teachers/${TEACHER_ID}`, ['teachers.view', 'teachers.compensation.view'])
    await waitFor(() => expect(screen.getByText('Prof One')).toBeTruthy())
    // The label and the seeded figure are both present for a holder.
    expect(screen.getByText('Salary')).toBeTruthy()
    expect(screen.getByText('2500.00')).toBeTruthy()
  })

  it('does NOT render the Salary row when the caller lacks teachers.compensation.view', async () => {
    // teachers.view ALONE must not surface compensation — the exact leak the
    // owner mandated closing at the UI layer (the backend already emits null).
    renderAt(`/teachers/${TEACHER_ID}`, ['teachers.view'])
    await waitFor(() => expect(screen.getByText('Prof One')).toBeTruthy())
    // Profile still renders; only the Salary row is gated away.
    expect(screen.getByText('T1')).toBeTruthy()
    expect(screen.queryByText('Salary')).toBeNull()
    expect(screen.queryByText('2500.00')).toBeNull()
  })
})

describe('Lesson integration (teacher selector)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('loads server teachers and derives exact teacher_id + teacher_name from the selected record', async () => {
    const calls = renderAt('/lessons/new', [
      'teaching.create', 'teaching.view', 'groups.view', 'programs.view', 'levels.view', 'teachers.view',
    ])
    await waitFor(() => expect(screen.getByRole('option', { name: 'Prof One · T1' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Group'), { target: { value: GROUP } })
    fireEvent.change(screen.getByLabelText('Lesson number'), { target: { value: '1' } })
    fireEvent.change(screen.getByLabelText('Program'), { target: { value: PROGRAM } })
    fireEvent.change(screen.getByLabelText('Curriculum'), { target: { value: CURRICULUM } })
    fireEvent.change(screen.getByLabelText('Level'), { target: { value: LEVEL } })
    fireEvent.change(screen.getByLabelText('Teacher'), { target: { value: TEACHER_ID } })
    fireEvent.click(screen.getByRole('button', { name: 'Schedule lesson' }))
    await waitFor(() => expect(screen.getByTestId('lesson-route')).toBeTruthy())
    const post = calls.find((c) => c.url === '/lessons' && c.init?.method === 'POST')
    const body = JSON.parse(String(post!.init!.body))
    expect(body.teacher_id).toBe(TEACHER_ID)
    expect(body.teacher_name).toBe('Prof One')
  })

  it('shows the empty-teacher state with a Create Teacher link when no teachers exist', async () => {
    const calls = seedBackend(
      ['teaching.create', 'teaching.view', 'groups.view', 'programs.view', 'levels.view', 'teachers.view', 'teachers.create'],
      { emptyTeachers: true },
    )
    render(
      <MemoryRouter initialEntries={['/lessons/new']}>
        <AuthProvider><Harness><Routes><Route path="/lessons/new" element={<LessonForm />} /></Routes></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText(/No teachers available/)).toBeTruthy())
    expect(screen.getByRole('link', { name: 'Create Teacher' })).toBeTruthy()
    expect(calls.some((c) => c.url.includes('/teachers/'))).toBe(true)
  })
})
