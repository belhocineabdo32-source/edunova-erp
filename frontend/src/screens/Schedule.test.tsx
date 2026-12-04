import { describe, expect, it, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import Schedule from './Schedule'

// ---------------------------------------------------------------------------
// Schedule — the interim Saturday-first weekly timetable (Product Truth S-1).
//
// FIXTURES ARE REAL API SERIALIZATION. `lessons.date`, `start_time` and
// `end_time` are `DateTime(timezone=True)` columns, so the API sends three full
// ISO-8601 instants (`2026-08-29T08:00:00+00:00`) — never `YYYY-MM-DD` and
// never `HH:MM`. An earlier version of this suite fed the screen date-only and
// `09:00` strings, which is why it could not catch the bucketing defect: the
// screen sliced characters off a value the server does not send in that shape.
//
// Every instant below is built from a LOCAL wall-clock moment and serialized to
// UTC, exactly as the backend does. That keeps the expectations true in any
// timezone the suite runs in without pinning `TZ`, and it is the same round
// trip a real row makes: stored as an instant, displayed in the reader's zone.
// ---------------------------------------------------------------------------

const GROUP_ENG = '7c9e6679-7425-40de-944b-e07fc1f90ae7'
const GROUP_MATH = 'c2b0f5e1-3a4d-4f7b-9c81-2d6e5a0b1f34'
const LESSON_SAT = 'f47ac10b-58cc-4372-a567-0e02b2c3d479'
const LESSON_MON = '9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d'
const LESSON_FRI = '3f2504e0-4f89-11d3-9a0c-0305e82c3301'
const TEACHER_AHMED = '16fd2706-8baf-433b-82eb-8c7fada847da'
const TEACHER_SARA = '0b6f3a1c-9d2e-4a55-8f10-7c4b6e9d2a31'
const SUBJECT_ENG = 'a3bb189e-8bf9-3888-9912-ace4e6543002'
const SUBJECT_MATH = 'd9428888-122b-11e1-b85c-61cd3cbb3210'
const PROGRAM_FNF = '2c9a1c8e-1f4c-4f8a-9f3e-6a1b2c3d4e5f'
const LEVEL_L3 = '5d41402a-bc4b-4a76-b971-9d911017c592'

/** The Saturday that opens the school week containing `anchor` (S-3). */
function startOfWeek(anchor: Date): Date {
  const d = new Date(anchor)
  d.setDate(d.getDate() - ((d.getDay() + 1) % 7))
  d.setHours(0, 0, 0, 0)
  return d
}

const SATURDAY = startOfWeek(new Date())
const DAY = (i: number): Date => {
  const d = new Date(SATURDAY)
  d.setDate(SATURDAY.getDate() + i)
  return d
}

/** A timezone-aware instant in the API's own serialization: Python's
 *  `datetime.isoformat()` renders the offset as `+00:00`, not `Z`. */
function instant(day: Date, hours: number, minutes = 0): string {
  const d = new Date(day)
  d.setHours(hours, minutes, 0, 0)
  return d.toISOString().replace('Z', '+00:00')
}

/** `YYYY-MM-DD` in the local zone — the `?from=`/`?to=` bound format. */
function isoDay(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

interface LessonFixture {
  id: string
  group_id: string
  lesson_number: number
  topic: string
  program_code: string
  level_code: string
  teacher_id: string
  teacher_name: string
  date: string
  start_time: string
  end_time: string
  status: string
}

function lesson(
  id: string,
  groupId: string,
  day: Date,
  startHour: number,
  endHour: number,
  teacherId: string,
  teacherName: string,
  topic: string,
): LessonFixture {
  return {
    id,
    group_id: groupId,
    lesson_number: 1,
    topic,
    program_code: 'FNF',
    level_code: 'L3',
    teacher_id: teacherId,
    teacher_name: teacherName,
    // The calendar anchor is itself a timestamp column, not a date column.
    date: instant(day, 12),
    start_time: instant(day, startHour, 0),
    end_time: instant(day, endHour, 30),
    status: 'SCHEDULED',
  }
}

const LESSONS: LessonFixture[] = [
  lesson(LESSON_SAT, GROUP_ENG, DAY(0), 9, 10, TEACHER_AHMED, 'Ahmed Ben Ali', 'Unit 1 — Greetings'),
  lesson(LESSON_MON, GROUP_MATH, DAY(2), 14, 15, TEACHER_SARA, 'Sara Kadi', 'Fractions'),
  // An evening lesson on the last day of the week: both week edges are covered,
  // and in any zone east of UTC+5 this instant falls on the FOLLOWING UTC day,
  // so a UTC-sliced reading would drop it out of the week entirely.
  lesson(LESSON_FRI, GROUP_ENG, DAY(6), 19, 20, TEACHER_AHMED, 'Ahmed Ben Ali', 'Unit 2 — Numbers'),
]

const GROUPS = [
  { id: GROUP_ENG, code: 'ENG-L3-A', name: 'English Group A', subject_id: SUBJECT_ENG, program_id: PROGRAM_FNF, level_id: LEVEL_L3 },
  { id: GROUP_MATH, code: 'MAT-L3-B', name: 'Maths Group B', subject_id: SUBJECT_MATH, program_id: PROGRAM_FNF, level_id: LEVEL_L3 },
]
const SUBJECTS = [
  { id: SUBJECT_ENG, code: 'ENG', name: 'English' },
  { id: SUBJECT_MATH, code: 'MAT', name: 'Mathematics' },
]
const PROGRAMS = [{ id: PROGRAM_FNF, code: 'FNF', name: 'Family and Friends' }]
const LEVELS = [{ id: LEVEL_L3, code: 'L3', name: 'Level 3', curriculum_id: 'c1' }]
const TEACHERS = [
  { id: TEACHER_AHMED, first_name: 'Ahmed', last_name: 'Ben Ali' },
  { id: TEACHER_SARA, first_name: 'Sara', last_name: 'Kadi' },
]

const ALL_UUIDS = [
  GROUP_ENG, GROUP_MATH, LESSON_SAT, LESSON_MON, LESSON_FRI,
  TEACHER_AHMED, TEACHER_SARA, SUBJECT_ENG, SUBJECT_MATH, PROGRAM_FNF, LEVEL_L3,
]

const FULL = ['teaching.view', 'attendance.view', 'groups.view', 'teachers.view', 'subjects.view', 'programs.view', 'levels.view']

interface SeedOptions {
  lessons?: LessonFixture[]
  /** Replaces the `/lessons` handler entirely — for error and loading states. */
  lessonsResponse?: () => Promise<Response>
}

interface Seeded {
  fetchMock: ReturnType<typeof vi.fn>
  urls: string[]
}

function seedFetch(permissions: string[], options: SeedOptions = {}): Seeded {
  const urls: string[] = []
  const json = (data: unknown) => ({ ok: true, status: 200, json: async () => data }) as Response
  const fetchMock = vi.fn(async (url: RequestInfo) => {
    const u = String(url)
    urls.push(u)
    if (u.endsWith('/auth/login')) return json({ access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) return json({ user_id: 'u-principal', roles: ['R'], permissions, tenant_id: 'tn-1' })
    if (u.includes('/lessons')) {
      if (options.lessonsResponse) return options.lessonsResponse()
      return json(options.lessons ?? LESSONS)
    }
    if (u.includes('/groups')) return json(GROUPS)
    if (u.includes('/subjects')) return json(SUBJECTS)
    if (u.includes('/programs')) return json(PROGRAMS)
    if (u.includes('/levels')) return json(LEVELS)
    if (u.includes('/teachers')) return json({ items: TEACHERS })
    return json({})
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return { fetchMock, urls }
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

function renderSchedule(permissions: string[], options: SeedOptions = {}) {
  const seeded = seedFetch(permissions, options)
  const { container } = render(
    <MemoryRouter>
      <AuthProvider>
        <Harness><Schedule /></Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
  return { ...seeded, container }
}

const cards = (c: HTMLElement) => Array.from(c.querySelectorAll('.lesson-card')) as HTMLElement[]
const cardText = (c: HTMLElement) => cards(c).map((card) => card.textContent ?? '').join(' | ')
const waitForCards = (c: HTMLElement, n: number) => waitFor(() => expect(cards(c).length).toBe(n))
const lessonUrls = (urls: string[]) => urls.filter((u) => u.includes('/lessons'))

describe('Schedule — timestamp reading', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('buckets each lesson onto its local calendar day', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)

    const columnOf = (label: string) =>
      container.querySelector<HTMLElement>(`[aria-label="${label}"]`)

    const saturday = columnOf(`Saturday ${DAY(0).getDate()} ${DAY(0).toLocaleString('en-GB', { month: 'long' })}`)
    const monday = columnOf(`Monday ${DAY(2).getDate()} ${DAY(2).toLocaleString('en-GB', { month: 'long' })}`)
    const friday = columnOf(`Friday ${DAY(6).getDate()} ${DAY(6).toLocaleString('en-GB', { month: 'long' })}`)

    expect(saturday?.querySelectorAll('.lesson-card').length).toBe(1)
    expect(monday?.querySelectorAll('.lesson-card').length).toBe(1)
    expect(friday?.querySelectorAll('.lesson-card').length).toBe(1)
    expect(saturday?.textContent).toContain('English')
    expect(monday?.textContent).toContain('Mathematics')
    expect(friday?.textContent).toContain('English')
  })

  it('displays the local wall-clock time of the instant, not a sliced string', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)
    const text = cardText(container)
    expect(text).toContain('09:00')
    expect(text).toContain('10:30')
    expect(text).toContain('14:00')
    expect(text).toContain('19:00')
    // The raw instant never reaches the page.
    expect(container.textContent).not.toContain('+00:00')
    expect(container.textContent).not.toContain('T09:00')
  })

  it('renders a lesson with no timestamps without inventing one', async () => {
    const untimed = {
      ...LESSONS[0],
      start_time: null as unknown as string,
      end_time: null as unknown as string,
    }
    const { container } = renderSchedule(FULL, { lessons: [untimed] })
    await waitForCards(container, 1)
    expect(cardText(container)).toContain('Time not set')
    expect(cardText(container)).not.toContain('NaN')
  })
})

describe('Schedule — weekly grid', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('opens on a Saturday-first week and labels the range', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)

    const columns = Array.from(container.querySelectorAll('.week-day-col'))
    expect(columns.length).toBe(7)
    expect(columns.map((c) => c.querySelector('.week-day-name')?.textContent))
      .toEqual(['Sat', 'Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri'])
    expect(screen.getByText(/^Saturday .* — Friday /)).toBeTruthy()
  })

  it('marks the day containing now as today', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)
    const today = container.querySelectorAll('.week-day-col.is-today')
    expect(today.length).toBe(1)
    expect(today[0].textContent).toContain('Today')
  })

  it('bounds the server query to the displayed week, inclusive at both ends', async () => {
    const { container, urls } = renderSchedule(FULL)
    await waitForCards(container, 3)
    const first = lessonUrls(urls)[0]
    expect(first).toContain(`from=${isoDay(DAY(0))}`)
    expect(first).toContain(`to=${isoDay(DAY(6))}`)
  })
})

describe('Schedule — week navigation', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('moves to the next week and re-queries the new bounds', async () => {
    const { container, urls } = renderSchedule(FULL)
    await waitForCards(container, 3)
    const before = lessonUrls(urls).length

    fireEvent.click(screen.getByRole('button', { name: /next week/i }))
    await waitFor(() => expect(lessonUrls(urls).length).toBeGreaterThan(before))

    const nextSaturday = new Date(SATURDAY)
    nextSaturday.setDate(SATURDAY.getDate() + 7)
    const nextFriday = new Date(nextSaturday)
    nextFriday.setDate(nextSaturday.getDate() + 6)

    const latest = lessonUrls(urls)[lessonUrls(urls).length - 1]
    expect(latest).toContain(`from=${isoDay(nextSaturday)}`)
    expect(latest).toContain(`to=${isoDay(nextFriday)}`)
  })

  it('moves to the previous week and back to the current one', async () => {
    const { container, urls } = renderSchedule(FULL)
    await waitForCards(container, 3)

    fireEvent.click(screen.getByRole('button', { name: /previous week/i }))
    const prevSaturday = new Date(SATURDAY)
    prevSaturday.setDate(SATURDAY.getDate() - 7)
    await waitFor(() =>
      expect(lessonUrls(urls)[lessonUrls(urls).length - 1]).toContain(`from=${isoDay(prevSaturday)}`))

    fireEvent.click(screen.getByRole('button', { name: /this week/i }))
    await waitFor(() =>
      expect(lessonUrls(urls)[lessonUrls(urls).length - 1]).toContain(`from=${isoDay(SATURDAY)}`))
  })
})

describe('Schedule — lesson card content', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows human-readable subject, program, level, group and teacher', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)
    const text = cardText(container)
    expect(text).toContain('English')
    expect(text).toContain('Mathematics')
    expect(text).toContain('Family and Friends')
    expect(text).toContain('L3')
    expect(text).toContain('ENG-L3-A · English Group A')
    expect(text).toContain('Ahmed Ben Ali')
    expect(text).toContain('Sara Kadi')
  })

  it('shows no identifier anywhere in the visible text', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)
    for (const id of ALL_UUIDS) {
      expect(container.textContent).not.toContain(id)
    }
  })

  it('labels the status instead of printing the enum token', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)
    expect(cardText(container)).toContain('Scheduled')
    expect(container.textContent).not.toContain('SCHEDULED')
  })

  it('shows an em dash for room, which no lesson authoritatively has', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)
    for (const card of cards(container)) {
      const labels = Array.from(card.querySelectorAll('dt')).map((dt) => dt.textContent)
      const roomIndex = labels.indexOf('Room')
      expect(roomIndex).toBeGreaterThanOrEqual(0)
      expect(card.querySelectorAll('dd')[roomIndex].textContent).toBe('—')
    }
  })

  it('never borrows a room from a learning session', async () => {
    // ADR-032 §9 freezes `learning_sessions.lesson` as free text, so a session
    // carrying a room and a lesson-shaped string must NOT reach the card.
    const { container, urls } = renderSchedule(FULL)
    await waitForCards(container, 3)
    expect(urls.some((u) => u.includes('/sessions'))).toBe(false)
  })

  it('shows the substitute teacher when the lesson records one', async () => {
    const substituted = {
      ...LESSONS[0],
      substitute_teacher_id: TEACHER_SARA,
      substitute_teacher_name: 'Sara Kadi',
    }
    const { container } = renderSchedule(FULL, { lessons: [substituted] })
    await waitForCards(container, 1)
    expect(cardText(container)).toContain('Sara Kadi')
    expect(cardText(container)).toContain('(substitute)')
  })
})

describe('Schedule — handoffs', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('links a lesson to its group by human-readable label', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)
    const groupLink = screen.getAllByRole('link', { name: 'ENG-L3-A · English Group A' })[0]
    expect(groupLink.getAttribute('href')).toBe(`/groups/${GROUP_ENG}`)
  })

  it('links a lesson to the attendance workspace with attendance.view', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)
    const links = screen.getAllByRole('link', { name: 'Attendance' })
    expect(links.length).toBe(3)
    expect(links[0].getAttribute('href')).toContain('/attendance/workspace?group_id=')
  })

  it('hides the attendance handoff without attendance.view', async () => {
    const { container } = renderSchedule(FULL.filter((p) => p !== 'attendance.view'))
    await waitForCards(container, 3)
    expect(screen.queryByRole('link', { name: 'Attendance' })).toBeNull()
  })

  it('always offers the lesson itself', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)
    const open = screen.getAllByRole('link', { name: 'Open lesson' })
    expect(open.length).toBe(3)
    expect(open[0].getAttribute('href')).toMatch(/^\/lessons\//)
  })
})

describe('Schedule — filters', () => {
  beforeEach(() => vi.restoreAllMocks())

  const groupSelect = () => screen.getByLabelText('Filter by group') as HTMLSelectElement
  const teacherSelect = () => screen.getByLabelText('Filter by teacher') as HTMLSelectElement
  const subjectSelect = () => screen.getByLabelText('Filter by subject') as HTMLSelectElement

  it('narrows the week by group', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)
    fireEvent.change(groupSelect(), { target: { value: GROUP_MATH } })
    await waitForCards(container, 1)
    expect(cardText(container)).toContain('Mathematics')
    expect(cardText(container)).not.toContain('English')
  })

  it('narrows the week by teacher', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)
    fireEvent.change(teacherSelect(), { target: { value: TEACHER_SARA } })
    await waitForCards(container, 1)
    expect(cardText(container)).toContain('Sara Kadi')
    expect(cardText(container)).not.toContain('Ahmed Ben Ali')
  })

  it('narrows the week by subject', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)
    fireEvent.change(subjectSelect(), { target: { value: SUBJECT_ENG } })
    await waitForCards(container, 2)
    expect(cardText(container)).not.toContain('Mathematics')
  })

  it('explains an empty result and clears back to the full week', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)
    fireEvent.change(groupSelect(), { target: { value: GROUP_MATH } })
    fireEvent.change(teacherSelect(), { target: { value: TEACHER_AHMED } })
    await waitFor(() => expect(screen.getByText('No lessons match these filters')).toBeTruthy())

    fireEvent.click(screen.getByRole('button', { name: 'Clear filters' }))
    await waitForCards(container, 3)
  })

  it('does not re-query the server when a filter changes', async () => {
    const { container, urls } = renderSchedule(FULL)
    await waitForCards(container, 3)
    const before = lessonUrls(urls).length
    fireEvent.change(groupSelect(), { target: { value: GROUP_ENG } })
    await waitForCards(container, 2)
    expect(lessonUrls(urls).length).toBe(before)
  })
})

describe('Schedule — authorization', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('gates the screen on teaching.view', async () => {
    renderSchedule([])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
    expect(screen.queryByText('Schedule')).toBeNull()
  })

  it('requests only the endpoints the principal may read', async () => {
    const { container, urls } = renderSchedule(['teaching.view'])
    await waitForCards(container, 3)
    expect(lessonUrls(urls).length).toBeGreaterThan(0)
    expect(urls.some((u) => u.includes('/teachers'))).toBe(false)
    expect(urls.some((u) => u.includes('/groups'))).toBe(false)
    expect(urls.some((u) => u.includes('/subjects'))).toBe(false)
    expect(urls.some((u) => u.includes('/programs'))).toBe(false)
    expect(urls.some((u) => u.includes('/levels'))).toBe(false)
  })

  it('offers no filter the principal is not allowed to populate', async () => {
    const { container } = renderSchedule(['teaching.view'])
    await waitForCards(container, 3)
    expect(screen.queryByLabelText('Filter by group')).toBeNull()
    expect(screen.queryByLabelText('Filter by teacher')).toBeNull()
    expect(screen.queryByLabelText('Filter by subject')).toBeNull()
  })

  it('still renders the week, with unreadable references as em dashes', async () => {
    const { container } = renderSchedule(['teaching.view'])
    await waitForCards(container, 3)
    // The teacher NAME is carried on the lesson payload teaching.view already
    // returns, so it stays; what disappears is the link into the teacher
    // record, which needs teachers.view.
    expect(cardText(container)).toContain('Ahmed Ben Ali')
    expect(screen.queryByRole('link', { name: 'Ahmed Ben Ali' })).toBeNull()
    expect(screen.queryByRole('link', { name: /English Group A/ })).toBeNull()
    for (const card of cards(container)) {
      const labels = Array.from(card.querySelectorAll('dt')).map((dt) => dt.textContent)
      const dds = card.querySelectorAll('dd')
      expect(dds[labels.indexOf('Group')].textContent).toBe('—')
    }
  })
})

describe('Schedule — day view', () => {
  const realMatchMedia = window.matchMedia

  beforeEach(() => vi.restoreAllMocks())
  afterEach(() => {
    window.matchMedia = realMatchMedia
  })

  function stubNarrowViewport() {
    window.matchMedia = ((query: string) => ({
      matches: query.includes('max-width: 560px'),
      media: query,
      onchange: null,
      addListener: () => {},
      removeListener: () => {},
      addEventListener: () => {},
      removeEventListener: () => {},
      dispatchEvent: () => false,
    })) as unknown as typeof window.matchMedia
  }

  it('opens as a single-day list on a narrow viewport', async () => {
    stubNarrowViewport()
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 1)
    expect(container.querySelector('.week-grid')).toBeNull()
    expect(container.querySelector('.day-list')).toBeTruthy()
    expect(cardText(container)).toContain('English')
  })

  it('lets the reader step through the days and back to the whole week', async () => {
    stubNarrowViewport()
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 1)

    fireEvent.click(screen.getByRole('button', { name: `Mon ${DAY(2).getDate()}` }))
    await waitFor(() => expect(cardText(container)).toContain('Mathematics'))

    fireEvent.click(screen.getByRole('button', { name: 'Whole week' }))
    await waitForCards(container, 3)
    expect(container.querySelector('.week-grid')).toBeTruthy()
  })

  it('says so honestly on a day with nothing scheduled', async () => {
    const { container } = renderSchedule(FULL)
    await waitForCards(container, 3)
    fireEvent.change(screen.getByLabelText('Jump to day'), { target: { value: '1' } })
    await waitFor(() => expect(screen.getByText('No lessons on this day')).toBeTruthy())
  })
})

describe('Schedule — week, error and loading states', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows an empty week rather than a blank grid', async () => {
    renderSchedule(FULL, { lessons: [] })
    await waitFor(() => expect(screen.getByText('No lessons scheduled')).toBeTruthy())
  })

  it('surfaces the backend message when the week cannot be loaded', async () => {
    renderSchedule(FULL, {
      lessonsResponse: async () => ({
        ok: false,
        status: 503,
        json: async () => ({ code: 'UNAVAILABLE', message: 'Teaching service is unavailable' }),
      }) as Response,
    })
    await waitFor(() => expect(screen.getByRole('alert').textContent).toContain('Teaching service is unavailable'))
  })

  it('shows a loading state until the week resolves', async () => {
    let release: (() => void) | undefined
    const gate = new Promise<void>((resolve) => { release = resolve })
    renderSchedule(FULL, {
      lessonsResponse: async () => {
        await gate
        return { ok: true, status: 200, json: async () => LESSONS } as Response
      },
    })
    await waitFor(() => expect(screen.getByRole('status').textContent).toContain('Loading the schedule'))
    release?.()
    await waitFor(() => expect(screen.queryByRole('status')).toBeNull())
  })
})

describe('F4 — Schedule → Attendance context handoff (PILOT-HARDENING-F4)', () => {
  it('F4-S1 — Attendance links carry group_id, date, and time from the lesson', async () => {
    renderSchedule(FULL)
    await waitFor(() => expect(screen.getAllByText('Ahmed Ben Ali').length).toBeGreaterThan(0))
    // Every lesson card with attendance.view offers an "Attendance" link.
    const links = screen.getAllByRole('link', { name: 'Attendance' })
    expect(links.length).toBeGreaterThan(0)
    // Each link carries the lesson's group_id, date (YYYY-MM-DD), and time (HH:MM).
    for (const link of links) {
      const href = link.getAttribute('href')!
      expect(href).toMatch(/^\/attendance\/workspace\?/)
      expect(href).toMatch(/group_id=/)
      expect(href).toMatch(/date=\d{4}-\d{2}-\d{2}/)
      expect(href).toMatch(/time=\d{2}:\d{2}/)
    }
  })

  it('F4-S2 — Attendance link is absent when attendance.view is missing', async () => {
    renderSchedule(['teaching.view', 'groups.view', 'teachers.view', 'subjects.view', 'programs.view', 'levels.view'])
    await waitFor(() => expect(screen.getAllByText('Ahmed Ben Ali').length).toBeGreaterThan(0))
    // Filter out the "Open lesson" links to check only attendance links
    const attendanceLinks = screen.getAllByRole('link').filter(
      (link) => link.getAttribute('href')?.includes('/attendance/workspace')
    )
    expect(attendanceLinks).toEqual([])
  })
})
