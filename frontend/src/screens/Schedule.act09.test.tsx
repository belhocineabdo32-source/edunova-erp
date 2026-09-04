import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import Schedule from './Schedule'

// ACT-09 (S-6) — the weekly view issues a bounded server query instead of
// scanning every lesson. The bounds are the displayed week's first and last
// day, inclusive at both ends, matching the route's documented semantics.
//
// The bounds themselves are `YYYY-MM-DD` because that is what `?from=`/`?to=`
// take; the lesson ROWS the route returns are timezone-aware instants, so the
// one fixture below is serialized the way the API actually serializes it.

// Saturday-first Algerian week containing the anchor.
function expectedWeek(anchor: Date): { from: string; to: string } {
  const start = new Date(anchor)
  start.setDate(start.getDate() - ((start.getDay() + 1) % 7))
  const end = new Date(start)
  end.setDate(start.getDate() + 6)
  const iso = (d: Date) =>
    `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
  return { from: iso(start), to: iso(end) }
}

/** One lesson on the displayed week's Saturday, as a real instant payload. */
function weekLessons(anchor: Date) {
  const day = new Date(anchor)
  day.setDate(day.getDate() - ((day.getDay() + 1) % 7))
  const at = (hours: number, minutes: number) => {
    const d = new Date(day)
    d.setHours(hours, minutes, 0, 0)
    return d.toISOString().replace('Z', '+00:00')
  }
  return [
    {
      id: 'f47ac10b-58cc-4372-a567-0e02b2c3d479',
      group_id: '7c9e6679-7425-40de-944b-e07fc1f90ae7',
      lesson_number: 1,
      topic: 'Unit 1',
      program_code: 'FNF',
      level_code: 'L3',
      teacher_id: '16fd2706-8baf-433b-82eb-8c7fada847da',
      teacher_name: 'Ahmed Ben Ali',
      date: at(12, 0),
      start_time: at(9, 0),
      end_time: at(10, 30),
      status: 'SCHEDULED',
    },
  ]
}

function seedFetch() {
  const lessonUrls: string[] = []
  const fetchMock = vi.fn(async (url: RequestInfo) => {
    const u = String(url)
    if (u.endsWith('/auth/login')) return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    if (u.endsWith('/users/me')) return { ok: true, status: 200, json: async () => ({ user_id: 'u9', roles: ['SA'], permissions: ['teaching.view'], tenant_id: 't1' }) } as Response
    if (u.includes('/lessons')) {
      lessonUrls.push(u)
      // The rows belong to whichever week the screen asked for; the assertions
      // below read the URL, so a fixed week's worth of rows is enough.
      return { ok: true, status: 200, json: async () => weekLessons(new Date()) } as Response
    }
    if (u.includes('/teachers')) return { ok: true, status: 200, json: async () => ({ items: [] }) } as Response
    return { ok: true, status: 200, json: async () => [] } as Response
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return lessonUrls
}

function Harness() {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('admin', 'pw')}>login</button>
      <Schedule />
    </div>
  )
}

function renderSchedule() {
  const lessonUrls = seedFetch()
  render(
    <MemoryRouter>
      <AuthProvider><Harness /></AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
  return lessonUrls
}

describe('Schedule — ACT-09 bounded week query', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('requests only the displayed week, inclusive at both ends', async () => {
    const lessonUrls = renderSchedule()
    await waitFor(() => expect(lessonUrls.length).toBeGreaterThan(0))
    const { from, to } = expectedWeek(new Date())
    expect(lessonUrls[0]).toContain(`from=${from}`)
    expect(lessonUrls[0]).toContain(`to=${to}`)
  })

  it('re-queries with the new bounds when the week changes', async () => {
    const lessonUrls = renderSchedule()
    await waitFor(() => expect(lessonUrls.length).toBeGreaterThan(0))
    const before = lessonUrls.length

    fireEvent.click(screen.getByRole('button', { name: /next week/i }))
    await waitFor(() => expect(lessonUrls.length).toBeGreaterThan(before))

    const nextAnchor = new Date()
    nextAnchor.setDate(nextAnchor.getDate() + 7)
    const { from, to } = expectedWeek(nextAnchor)
    const latest = lessonUrls[lessonUrls.length - 1]
    expect(latest).toContain(`from=${from}`)
    expect(latest).toContain(`to=${to}`)
  })
})
