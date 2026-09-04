import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import Schedule from './Schedule'

// ---------------------------------------------------------------------------
// ACT-08 REVISED — the teacher-identity boundary.
//
// This suite used to assert the opposite of what it asserts now: that a
// principal whose id appears in some teacher row's `user_id` lands on that
// teacher's lessons by default. The Schedule V2 reconstruction audit showed the
// premise is false. `teachers.user_id` is the LEGACY ANCHOR FK into the `users`
// table (ADR-041 RT-4 — a sentinel row nothing authenticates against), while
// `/users/me` returns the Identity principal id. The two identifier spaces are
// disjoint, so a match between them is a collision, not a person: the old
// default could silently scope an operator's week to an unrelated teacher, and
// on a real deployment it simply never fired.
//
// Until Product Truth authorizes a principal -> teacher relationship, the
// honest behaviour is to claim nothing. The tests below pin that: no default is
// derived, the whole authorized week is shown, and the filter stays a plain
// operator control. The Teacher-scope question itself is recorded as BLOCKED in
// the implementation report — it is not answered here by guessing.
// ---------------------------------------------------------------------------

const G_ONE = '7c9e6679-7425-40de-944b-e07fc1f90ae7'
const G_TWO = 'c2b0f5e1-3a4d-4f7b-9c81-2d6e5a0b1f34'
const T_AHMED = '16fd2706-8baf-433b-82eb-8c7fada847da'
const T_SARA = '0b6f3a1c-9d2e-4a55-8f10-7c4b6e9d2a31'
const SUBJECT = 'a3bb189e-8bf9-3888-9912-ace4e6543002'
const PROGRAM = '2c9a1c8e-1f4c-4f8a-9f3e-6a1b2c3d4e5f'
const LEVEL = '5d41402a-bc4b-4a76-b971-9d911017c592'

// The principal id that the fixture teacher record below carries in `user_id`.
// A deliberate collision: the screen must NOT read meaning into it.
const COLLIDING_PRINCIPAL = 'u1'

/** Today, inside the week the screen opens on. */
const TODAY = new Date()

/** A timezone-aware instant, as the API serializes `DateTime(timezone=True)`. */
function instant(hours: number, minutes: number): string {
  const d = new Date(TODAY)
  d.setHours(hours, minutes, 0, 0)
  return d.toISOString().replace('Z', '+00:00')
}

const LESSONS = [
  {
    id: 'f47ac10b-58cc-4372-a567-0e02b2c3d479',
    group_id: G_ONE, lesson_number: 1, topic: 'Unit 1',
    program_code: 'FNF', level_code: 'L3',
    teacher_id: T_AHMED, teacher_name: 'Ahmed Ben Ali',
    date: instant(12, 0), start_time: instant(9, 0), end_time: instant(10, 30),
    status: 'SCHEDULED',
  },
  {
    id: '9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d',
    group_id: G_TWO, lesson_number: 1, topic: 'Unit 2',
    program_code: 'FNF', level_code: 'L3',
    teacher_id: T_SARA, teacher_name: 'Sara Kadi',
    date: instant(12, 0), start_time: instant(11, 0), end_time: instant(12, 30),
    status: 'SCHEDULED',
  },
]

const GROUPS = [
  { id: G_ONE, code: 'ENG-ONE', name: 'Group One', subject_id: SUBJECT, program_id: PROGRAM, level_id: LEVEL },
  { id: G_TWO, code: 'ENG-TWO', name: 'Group Two', subject_id: SUBJECT, program_id: PROGRAM, level_id: LEVEL },
]

// Ahmed's teacher row carries `user_id: 'u1'` — the legacy anchor FK. Nothing
// in the screen may treat that as "this is the signed-in person".
const TEACHERS = [
  { id: T_AHMED, user_id: COLLIDING_PRINCIPAL, first_name: 'Ahmed', last_name: 'Ben Ali' },
  { id: T_SARA, user_id: 'u2', first_name: 'Sara', last_name: 'Kadi' },
]

const FULL = ['teaching.view', 'groups.view', 'teachers.view', 'subjects.view', 'programs.view', 'levels.view']

function seedFetch(userId: string, permissions: string[]) {
  const urls: string[] = []
  const json = (data: unknown) => ({ ok: true, status: 200, json: async () => data }) as Response
  const fetchMock = vi.fn(async (url: RequestInfo) => {
    const u = String(url)
    urls.push(u)
    if (u.endsWith('/auth/login')) return json({ access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) return json({ user_id: userId, roles: ['R'], permissions, tenant_id: 't1' })
    if (u.includes('/lessons')) return json(LESSONS)
    if (u.includes('/groups')) return json(GROUPS)
    if (u.includes('/subjects')) return json([{ id: SUBJECT, code: 'ENG', name: 'English' }])
    if (u.includes('/programs')) return json([{ id: PROGRAM, code: 'FNF', name: 'Family and Friends' }])
    if (u.includes('/levels')) return json([{ id: LEVEL, code: 'L3', name: 'Level 3', curriculum_id: 'c1' }])
    if (u.includes('/teachers')) return json({ items: TEACHERS })
    return json({})
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return urls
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

function renderSchedule(userId: string, permissions: string[] = FULL) {
  const urls = seedFetch(userId, permissions)
  const { container } = render(
    <MemoryRouter>
      <AuthProvider>
        <Harness><Schedule /></Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
  return { container, urls }
}

const cards = (c: HTMLElement) => Array.from(c.querySelectorAll('.lesson-card')) as HTMLElement[]
const cardText = (c: HTMLElement) => cards(c).map((card) => card.textContent ?? '').join(' | ')
const waitForCards = (c: HTMLElement, n: number) => waitFor(() => expect(cards(c).length).toBe(n))
const teacherSelect = () => screen.getByLabelText('Filter by teacher') as HTMLSelectElement

describe('Schedule — ACT-08 teacher identity boundary', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('derives no teacher default, even when a teacher row anchors the principal id', async () => {
    const { container } = renderSchedule(COLLIDING_PRINCIPAL)
    await waitForCards(container, 2)
    // The teacher list has loaded — the option exists — and the filter is still
    // unset: the collision was not read as an identity.
    await waitFor(() => expect(teacherSelect().options.length).toBe(TEACHERS.length + 1))
    expect(teacherSelect().value).toBe('')
  })

  it('shows the whole authorized week instead of a silently scoped subset', async () => {
    const { container } = renderSchedule(COLLIDING_PRINCIPAL)
    await waitForCards(container, 2)
    const text = cardText(container)
    expect(text).toContain('Ahmed Ben Ali')
    expect(text).toContain('Sara Kadi')
  })

  it('treats a principal matching no teacher row identically', async () => {
    const { container } = renderSchedule('u-unrelated')
    await waitForCards(container, 2)
    await waitFor(() => expect(teacherSelect().options.length).toBe(TEACHERS.length + 1))
    expect(teacherSelect().value).toBe('')
  })

  it('never claims the current principal is a teacher', async () => {
    const { container } = renderSchedule(COLLIDING_PRINCIPAL)
    await waitForCards(container, 2)
    expect(container.textContent).not.toContain('My lessons')
    expect(container.textContent).not.toContain('My schedule')
    expect(container.textContent).not.toContain('Your lessons')
    // Nor does the principal id leak into the page as though it identified one.
    expect(container.textContent).not.toContain(COLLIDING_PRINCIPAL)
  })

  it('leaves the filter a plain operator control', async () => {
    const { container } = renderSchedule(COLLIDING_PRINCIPAL)
    await waitForCards(container, 2)

    fireEvent.change(teacherSelect(), { target: { value: T_AHMED } })
    await waitForCards(container, 1)
    expect(cardText(container)).toContain('Ahmed Ben Ali')

    fireEvent.change(teacherSelect(), { target: { value: T_SARA } })
    await waitForCards(container, 1)
    expect(cardText(container)).toContain('Sara Kadi')

    fireEvent.change(teacherSelect(), { target: { value: '' } })
    await waitForCards(container, 2)
  })

  it('exposes no teacher record to a principal without teachers.view', async () => {
    const { container, urls } = renderSchedule(COLLIDING_PRINCIPAL, ['teaching.view', 'groups.view'])
    await waitForCards(container, 2)
    expect(urls.some((u) => u.includes('/teachers'))).toBe(false)
    expect(screen.queryByLabelText('Filter by teacher')).toBeNull()
    expect(screen.queryByRole('link', { name: 'Ahmed Ben Ali' })).toBeNull()
  })
})
