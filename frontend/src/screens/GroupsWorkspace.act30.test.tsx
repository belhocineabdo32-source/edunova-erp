import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import GroupsList from './GroupsList'
import GroupDetail from './GroupDetail'
import AssessmentsList from './AssessmentsList'

// ACT-30 (Groups + Teacher Assignment V2) — the Group workspace as a workflow.
//
// What these pin:
//   * The finder narrows on the SERVER (GET /groups?subject_id=&program_id=
//     &level_id=, ACT-29). A screen that paged the catalogue and filtered in
//     the browser would keep passing an "it shows one row" assertion, so the
//     request itself is asserted.
//   * Academic columns and the detail header read as words. No UUID is a label
//     anywhere, and an unresolved reference is an em dash — not a truncated id.
//   * Capacity is the DECLARED min–max the group carries. G-2/G-7 are
//     NOT_DECIDED: no occupancy, no "full", no derived threshold.
//   * The workspace HANDS OFF: Attendance and Assessments are deep links
//     carrying group_id, and the Assessments screen turns that into a server
//     query instead of scanning every assessment.
//   * Navigation closes the three chains: group → teacher, group → student,
//     and the group's lessons → lesson.

const GROUP = 'grp-1'
const OTHER = 'grp-2'

const GROUPS = [
  {
    id: GROUP, code: 'G-A1', name: 'Group A1', status: 'PLANNING',
    min_capacity: 6, max_capacity: 24,
    subject_id: 'sub-1', program_id: 'prg-1', level_id: 'lvl-1',
  },
  {
    id: OTHER, code: 'G-B2', name: 'Group B2', status: 'OPEN',
    min_capacity: 8, max_capacity: 30,
    subject_id: 'sub-2', program_id: 'prg-2', level_id: 'lvl-2',
  },
]

const SUBJECTS = [
  { id: 'sub-1', code: 'ENG', name: 'English' },
  { id: 'sub-2', code: 'FRA', name: 'French' },
]
const PROGRAMS = [
  { id: 'prg-1', code: 'PRG-ENG', name: 'English Program' },
  { id: 'prg-2', code: 'PRG-FRA', name: 'French Program' },
]
const CURRICULA = [
  { id: 'cur-1', code: 'FNF', name: 'Family and Friends', program_id: 'prg-1' },
  { id: 'cur-2', code: 'ALT', name: 'Alter Ego', program_id: 'prg-2' },
]
const LEVELS = [
  { id: 'lvl-1', code: 'L1', name: 'Level 1', curriculum_id: 'cur-1' },
  { id: 'lvl-2', code: 'L2', name: 'Level 2', curriculum_id: 'cur-2' },
]

const READER = ['groups.view', 'subjects.view', 'programs.view', 'curriculum.view', 'levels.view']

interface Call { url: string; method: string }

interface MockOptions {
  permissions?: string[]
  assessments?: unknown
  lessons?: unknown
  enrollments?: unknown
  assignments?: unknown
}

function seedBackend(opts: MockOptions = {}) {
  const {
    permissions = READER,
    assessments = [],
    lessons = [],
    enrollments = [],
    assignments = [],
  } = opts
  const calls: Call[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    const method = init?.method ?? 'GET'
    calls.push({ url: u, method })
    const json = (body: unknown, status = 200) =>
      ({ ok: status >= 200 && status < 300, status, json: async () => body }) as Response
    if (u.endsWith('/auth/login')) return json({ access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) return json({ user_id: 'u1', roles: ['SA'], permissions, tenant_id: 't1' })
    if (u.includes('/subjects')) return json(SUBJECTS)
    if (u.includes('/programs')) return json(PROGRAMS)
    if (u.includes('/curricula')) return json(CURRICULA)
    if (u.includes('/levels')) return json(LEVELS)
    if (u.includes('/students')) {
      return json([{ id: 'stu-1', student_code: 'S1', first_name: 'Ada', last_name: 'Lovelace' }])
    }
    if (u.includes('/teachers')) {
      if (u.includes(`/groups/${GROUP}/teachers`)) return json(assignments)
      return json({
        items: [{
          id: 'tch-1', user_id: 'u-1', employee_code: 'EMP-001',
          first_name: 'Amina', last_name: 'Bensalem', is_active: true,
        }],
        page: 1, page_size: 100, total: 1, pages: 1,
      })
    }
    if (u.includes('/assessments')) return json(assessments)
    if (u.includes('/lessons')) return json(lessons)
    if (u.includes('/sessions')) return json([])
    if (u.includes('/enrollments')) return json(enrollments)
    if (u.endsWith(`/groups/${GROUP}`)) return json(GROUPS[0])
    if (u.includes('/groups')) {
      // The route applies the academic filters in SQL; the mock applies exactly
      // the same equality so a screen that stopped sending them fails here.
      const q = new URL(u, 'http://x').searchParams
      const rows = GROUPS.filter((g) =>
        (!q.get('subject_id') || g.subject_id === q.get('subject_id'))
        && (!q.get('program_id') || g.program_id === q.get('program_id'))
        && (!q.get('level_id') || g.level_id === q.get('level_id')))
      return json(rows)
    }
    return json([])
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

function renderAt(path: string, element: React.ReactNode, routePath: string, opts: MockOptions = {}) {
  const calls = seedBackend(opts)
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
  return calls
}

const groupReads = (calls: Call[]) =>
  calls.filter((c) => c.url.includes('/groups') && c.method === 'GET' && !c.url.includes('/teachers'))

// The filter <select>s carry the same labels as the columns, so a row assertion
// has to be scoped to the row or it would pass on an <option> alone.
const rowFor = (name: string) =>
  screen.getByRole('link', { name }).closest('tr') as HTMLElement

describe('GroupsList — the group finder (ACT-30)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('lists groups with academic context in words, never as ids', async () => {
    renderAt('/groups', <GroupsList />, '/groups')
    await waitFor(() => expect(screen.getByRole('link', { name: 'Group A1' })).toBeTruthy())
    await waitFor(() => expect(within(rowFor('Group A1')).getByText('ENG · English')).toBeTruthy())
    const row = within(rowFor('Group A1'))
    expect(row.getByText('PRG-ENG · English Program')).toBeTruthy()
    expect(row.getByText('L1 · Level 1')).toBeTruthy()
    expect(row.getByText('Planning')).toBeTruthy()
    // Declared capacity only — no occupancy, no "full" (G-2/G-7 NOT_DECIDED).
    expect(row.getByText('6–24')).toBeTruthy()
    const text = document.body.textContent ?? ''
    for (const id of ['sub-1', 'prg-1', 'lvl-1', 'grp-1']) expect(text).not.toContain(id)
  })

  it('narrows on the server when a subject is chosen', async () => {
    const calls = renderAt('/groups', <GroupsList />, '/groups')
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    await waitFor(() => expect(screen.getByRole('option', { name: 'FRA · French' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Filter by subject'), { target: { value: 'sub-2' } })

    await waitFor(() => expect(screen.getByText('Group B2')).toBeTruthy())
    // The narrowing is the server's: the request carries the filter…
    expect(groupReads(calls).some((c) => c.url.includes('subject_id=sub-2'))).toBe(true)
    // …and the excluded row is gone because the server excluded it.
    expect(screen.queryByText('Group A1')).toBeNull()
  })

  // R-2.1 — the Level filter's option labels now carry the Program they belong
  // to, because "L1 · Level 2" names one level here but six in the live
  // catalogue. The row cells below are unchanged: they sit beside a Program
  // column already, so `code · name` there is not ambiguous.
  it('offers only the levels of the chosen program, each named with its program', async () => {
    renderAt('/groups', <GroupsList />, '/groups')
    await waitFor(() => expect(screen.getByRole('option', { name: 'French Program · Level 2 (L2)' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Filter by program'), { target: { value: 'prg-1' } })
    await waitFor(() => expect(screen.queryByRole('option', { name: 'French Program · Level 2 (L2)' })).toBeNull())
    expect(screen.getByRole('option', { name: 'English Program · Level 1 (L1)' })).toBeTruthy()
  })

  it('refines the loaded page without inventing a server parameter', async () => {
    const calls = renderAt('/groups', <GroupsList />, '/groups')
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    const before = groupReads(calls).length
    fireEvent.change(screen.getByLabelText('Refine this page by code or name'), { target: { value: 'B2' } })
    await waitFor(() => expect(screen.queryByText('Group A1')).toBeNull())
    expect(screen.getByText('Group B2')).toBeTruthy()
    // GET /groups has no text-search parameter. Refining must not post one, and
    // must not re-query at all.
    expect(groupReads(calls).length).toBe(before)
    expect(calls.some((c) => c.url.includes('search='))).toBe(false)
  })

  it('says so when the filters exclude everything', async () => {
    renderAt('/groups', <GroupsList />, '/groups')
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Refine this page by code or name'), { target: { value: 'zzz' } })
    await waitFor(() => expect(screen.getByText('No groups match these filters')).toBeTruthy())
  })

  it('shows an em dash for a reference it may not read', async () => {
    // groups.view alone: the row is still there, the academic columns are not
    // invented, and no reference read is issued.
    const calls = renderAt('/groups', <GroupsList />, '/groups', { permissions: ['groups.view'] })
    await waitFor(() => expect(screen.getByRole('link', { name: 'Group A1' })).toBeTruthy())
    // Subject, Program and Level all read as an em dash — not as a raw id.
    expect(within(rowFor('Group A1')).getAllByText('—').length).toBe(3)
    expect(screen.queryByLabelText('Filter by subject')).toBeNull()
    expect(calls.some((c) => c.url.includes('/subjects') || c.url.includes('/levels'))).toBe(false)
    const text = document.body.textContent ?? ''
    for (const id of ['sub-1', 'prg-1', 'lvl-1']) expect(text).not.toContain(id)
  })
})

describe('GroupDetail — the operational workspace (ACT-30)', () => {
  beforeEach(() => vi.restoreAllMocks())

  const FULL = [...READER, 'students.view', 'enrollments.view', 'teachers.view', 'teaching.view', 'attendance.view', 'assessment.view']

  it('is one page with the workflow sections, in words', async () => {
    renderAt(`/groups/${GROUP}`, <GroupDetail />, '/groups/:groupId', { permissions: FULL })
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    const nav = screen.getByRole('navigation', { name: 'Group sections' })
    for (const section of ['Overview', 'Teacher', 'Schedule', 'Students', 'Attendance', 'Assessments']) {
      expect(nav.textContent).toContain(section)
    }
    // Status reads as a word, not as the stored token.
    expect(screen.getByText('Planning')).toBeTruthy()
    expect(screen.queryByText('PLANNING')).toBeNull()
    expect(screen.getByText('6–24')).toBeTruthy()
  })

  it('hands attendance and assessments off by deep link instead of rebuilding them', async () => {
    renderAt(`/groups/${GROUP}`, <GroupDetail />, '/groups/:groupId', { permissions: FULL })
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    const attendance = screen.getByRole('link', { name: 'Open attendance for this group' })
    expect(attendance.getAttribute('href')).toBe(`/attendance/workspace?group_id=${GROUP}`)
    expect(screen.getByRole('link', { name: 'Take Attendance' }).getAttribute('href'))
      .toBe(`/attendance/workspace?group_id=${GROUP}`)
    const assessments = screen.getByRole('link', { name: 'Open assessments for this group' })
    expect(assessments.getAttribute('href')).toBe(`/assessments?group_id=${GROUP}`)
    // Handing off means NOT re-implementing: the group screen renders no
    // attendance marking control and no assessment result grid of its own.
    expect(screen.queryByRole('button', { name: 'Save attendance' })).toBeNull()
    expect(screen.queryByRole('columnheader', { name: 'Score' })).toBeNull()
  })

  it('drops the handoff sections the caller may not open', async () => {
    renderAt(`/groups/${GROUP}`, <GroupDetail />, '/groups/:groupId', {
      permissions: [...READER, 'teachers.view'],
    })
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    expect(screen.queryByRole('link', { name: 'Open attendance for this group' })).toBeNull()
    expect(screen.queryByRole('link', { name: 'Open assessments for this group' })).toBeNull()
    expect(screen.queryByRole('link', { name: 'Take Attendance' })).toBeNull()
  })

  it('reaches the teacher, the student and the lesson from the group', async () => {
    renderAt(`/groups/${GROUP}`, <GroupDetail />, '/groups/:groupId', {
      permissions: FULL,
      assignments: [{
        id: 'asg-1', school_id: 't1', group_id: GROUP, teacher_id: 'tch-1',
        role: 'PRIMARY', effective_from: '2026-09-01', effective_to: null, notes: null,
      }],
      enrollments: [{ id: 'enr-1', student_id: 'stu-1', group_id: GROUP, status: 'ACTIVE', level_code: 'L1', level_name: 'Level 1' }],
      lessons: [{ id: 'les-1', group_id: GROUP, date: '2026-09-05', status: 'SCHEDULED', topic: 'Unit 1' }],
    })
    await waitFor(() => expect(screen.getByText('EMP-001 · Amina Bensalem')).toBeTruthy())
    expect(screen.getByRole('link', { name: 'EMP-001 · Amina Bensalem' }).getAttribute('href'))
      .toBe('/teachers/tch-1')
    await waitFor(() => expect(screen.getByRole('link', { name: 'S1 · Ada Lovelace' })).toBeTruthy())
    expect(screen.getByRole('link', { name: 'S1 · Ada Lovelace' }).getAttribute('href'))
      .toBe('/students/stu-1')
    expect(screen.getByRole('link', { name: 'Open' }).getAttribute('href')).toBe('/lessons/les-1')
    // The teacher row reads in words and carries no compensation.
    expect(screen.getByText('Main teacher')).toBeTruthy()
    expect(document.body.textContent ?? '').not.toContain('Salary')
  })

  it('asks the server for this group’s lessons rather than the whole timetable', async () => {
    const calls = renderAt(`/groups/${GROUP}`, <GroupDetail />, '/groups/:groupId', { permissions: FULL })
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    await waitFor(() => expect(calls.some((c) => c.url.includes('/lessons'))).toBe(true))
    expect(calls.filter((c) => c.url.includes('/lessons'))
      .every((c) => c.url.includes(`group_id=${GROUP}`))).toBe(true)
  })

  // PILOT-HARDENING-F3 — a session created from a group is a session OF that
  // group, so the group travels with the link and the form never asks for it
  // again. The affordance is gated on the same `attendance.create` the form
  // itself enforces: nothing here offers an action the destination refuses.
  it('F3-1 — Group → New Session carries the group_id', async () => {
    renderAt(`/groups/${GROUP}`, <GroupDetail />, '/groups/:groupId', {
      permissions: [...FULL, 'attendance.create'],
    })
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    const link = screen.getByRole('link', { name: 'New Session' })
    expect(link.getAttribute('href')).toBe(`/attendance/sessions/new?group_id=${GROUP}`)
    // The handoff already there is unchanged beside it — F3 adds a way in, it
    // does not re-route the one operators already use.
    expect(screen.getByRole('link', { name: 'Open attendance for this group' })
      .getAttribute('href')).toBe(`/attendance/workspace?group_id=${GROUP}`)
  })

  it('F3-1b — offers no session creation the caller may not perform', async () => {
    // FULL carries attendance.view but NOT attendance.create: the attendance
    // section still opens exactly as before, and the creation affordance is
    // absent rather than offered and then refused by the form.
    renderAt(`/groups/${GROUP}`, <GroupDetail />, '/groups/:groupId', { permissions: FULL })
    await waitFor(() => expect(screen.getByText('Group A1')).toBeTruthy())
    expect(screen.getByRole('link', { name: 'Open attendance for this group' })).toBeTruthy()
    expect(screen.queryByRole('link', { name: 'New Session' })).toBeNull()
  })
})

describe('AssessmentsList — the group handoff lands (ACT-30)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('filters on the server and names the group it is showing', async () => {
    const calls = renderAt(
      `/assessments?group_id=${GROUP}`, <AssessmentsList />, '/assessments',
      {
        permissions: [...READER, 'assessment.view'],
        assessments: [{
          id: 'as-1', group_id: GROUP, program_id: 'prg-1', level_id: 'lvl-1',
          status: 'SCHEDULED', scheduled_date: '2026-10-01', results: [],
        }],
      },
    )
    await waitFor(() => expect(screen.getByText('PRG-ENG · English Program')).toBeTruthy())
    const reads = calls.filter((c) => c.url.includes('/assessments'))
    expect(reads.length).toBeGreaterThan(0)
    expect(reads.every((c) => c.url.includes(`group_id=${GROUP}`))).toBe(true)
    // The banner says which group, by name, and offers the way back out.
    expect(screen.getByText(/Showing assessments for G-A1 · Group A1/)).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Show all assessments' })).toBeTruthy()
    expect(screen.getByText('L1 · Level 1')).toBeTruthy()
  })

  it('says the group has none instead of showing an empty table', async () => {
    renderAt(`/assessments?group_id=${GROUP}`, <AssessmentsList />, '/assessments', {
      permissions: [...READER, 'assessment.view'],
    })
    await waitFor(() => expect(screen.getByText('No assessments for this group')).toBeTruthy())
  })
})
