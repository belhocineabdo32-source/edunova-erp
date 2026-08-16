import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import LessonForm from '../screens/LessonForm'

const GROUP = 'grp-1'
const PROGRAM = 'prg-1'
const LEVEL = 'lvl-1'
const CURRICULUM = 'cur-1'
const TEACHER = 'tch-1'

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
    if (u.endsWith('/curricula')) {
      return { ok: true, status: 200, json: async () => ([{ id: CURRICULUM, code: 'CUR', name: 'Default', program_id: PROGRAM }]) } as Response
    }
    if (u.endsWith('/programs')) {
      return { ok: true, status: 200, json: async () => ([{ id: PROGRAM, code: 'PRG-B1', name: 'B1' }]) } as Response
    }
    if (u.endsWith('/levels')) {
      return { ok: true, status: 200, json: async () => ([{ id: LEVEL, code: 'L1', name: 'Level 1', curriculum_id: CURRICULUM }]) } as Response
    }
    if (u.endsWith('/teachers/')) {
      return { ok: true, status: 200, json: async () => ({ items: [{ id: TEACHER, first_name: 'Prof', last_name: 'One', employee_code: 'T1' }] }) } as Response
    }
    if (u.endsWith('/lessons')) {
      return {
        ok: true, status: 201,
        json: async () => ({ id: 'les-1', group_id: GROUP, lesson_number: 1, level_code: 'L1', program_code: 'PRG-B1', teacher_id: TEACHER, teacher_name: 'Prof One', status: 'SCHEDULED' }),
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
    <MemoryRouter initialEntries={['/lessons/new']}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/lessons/new" element={<LessonForm />} />
            <Route path="/lessons/:lessonId" element={<div data-testid="lesson-detail-route">lesson</div>} />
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

const REF_PERMS = ['teaching.create', 'teaching.view', 'groups.view', 'programs.view', 'levels.view', 'teachers.view']

describe('LessonForm', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('submits the certified LessonCreate payload and navigates to the lesson', async () => {
    renderAt(REF_PERMS)
    await waitFor(() => expect(screen.getByRole('option', { name: 'Prof One · T1' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Group'), { target: { value: GROUP } })
    fireEvent.change(screen.getByLabelText('Lesson number'), { target: { value: '2' } })
    fireEvent.change(screen.getByLabelText('Program'), { target: { value: PROGRAM } })
    fireEvent.change(screen.getByLabelText('Curriculum'), { target: { value: CURRICULUM } })
    fireEvent.change(screen.getByLabelText('Level'), { target: { value: LEVEL } })
    fireEvent.change(screen.getByLabelText('Teacher'), { target: { value: TEACHER } })
    fireEvent.click(screen.getByRole('button', { name: 'Schedule lesson' }))
    await waitFor(() => expect(screen.getByTestId('lesson-detail-route')).toBeTruthy())
    const post = fetchMockCalls().find((c) => c.url === '/lessons' && c.init?.method === 'POST')
    expect(post).toBeTruthy()
    const body = JSON.parse(String(post!.init!.body))
    expect(body).toMatchObject({
      group_id: GROUP,
      lesson_number: 2,
      level_code: 'L1',
      program_code: 'PRG-B1',
      teacher_id: TEACHER,
      teacher_name: 'Prof One',
    })
    expect(body).not.toHaveProperty('tenant_id')
  })

  it('validates required selections client-side without calling the API', async () => {
    const calls = renderAt(REF_PERMS)
    await waitFor(() => expect(screen.getByRole('option', { name: 'Prof One · T1' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Schedule lesson' }))
    await waitFor(() => expect(screen.getByText(/Group and a positive whole lesson number are required/)).toBeTruthy())
    expect(calls.filter((c) => c.url === '/lessons').length).toBe(0)
  })

  it('gates the form for roles without teaching.create', async () => {
    renderAt(['teaching.view'])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })
})
