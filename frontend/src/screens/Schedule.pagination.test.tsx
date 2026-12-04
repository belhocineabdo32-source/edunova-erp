import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import Schedule from './Schedule'

// CAP-02 — the week query is paged (maximum 100 rows). A single page silently
// drops the rest of the week: the screen looks complete and the missing
// lessons are never announced. The 101st lesson of the displayed week is the
// proof that the whole page sequence is walked.

const WEEK = '2026-11-28' // Saturday-first week containing Monday 30 November.

function lessonRow(index: number) {
  return {
    id: `lesson-${index}`,
    group_id: '',
    lesson_number: index + 1,
    topic: index === 100 ? 'Paged Lesson 101' : `Lesson ${index + 1}`,
    level_code: 'L1',
    date: '2026-11-30T12:00:00',
    start_time: '2026-11-30T09:00:00',
    end_time: '2026-11-30T10:00:00',
    status: 'SCHEDULED',
  }
}

interface FetchCall {
  url: string
}

function seedBackend() {
  const calls: FetchCall[] = []
  const json = (data: unknown) => ({ ok: true, status: 200, json: async () => data }) as Response

  const fetchMock = vi.fn(async (url: RequestInfo) => {
    const raw = String(url)
    calls.push({ url: raw })
    const parsed = new URL(raw, 'http://localhost')
    const path = parsed.pathname
    const offset = Number(parsed.searchParams.get('offset') ?? '0')

    if (path.endsWith('/auth/login')) return json({ access_token: 'tok', refresh_token: 'rt' })
    if (path.endsWith('/users/me')) {
      return json({
        user_id: 'u1',
        roles: ['R'],
        permissions: ['teaching.view', 'groups.view'],
        tenant_id: 't1',
      })
    }
    if (path === '/lessons') {
      if (offset === 0) {
        return json(Array.from({ length: 100 }, (_, i) => lessonRow(i)))
      }
      return json([lessonRow(100)])
    }
    if (path === '/groups') return json([])
    return json({})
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

describe('Schedule — the whole week is read, not its first page (CAP-02)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders a lesson that sits past the first 100 rows of the week', async () => {
    const calls = seedBackend()
    render(
      <MemoryRouter initialEntries={[`/schedule?week=${WEEK}`]}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/schedule" element={<Schedule />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))

    await waitFor(() => expect(screen.getByText('Paged Lesson 101')).toBeTruthy())
    expect(calls.some((c) => c.url.includes('/lessons') && c.url.includes('offset=100'))).toBe(true)
  })
})
