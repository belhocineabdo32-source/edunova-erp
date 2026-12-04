import { describe, expect, it } from 'vitest'
import { isFutureSession, sessionDay } from './sessionTime'

// X-DP-02 (2026-12-04): the boundary is the calendar day in the desk's local
// wall clock, not the minute. `starts_at` carries no offset, so a fixed local
// `now` keeps these assertions free of the host timezone.
describe('isFutureSession', () => {
  const now = new Date(2026, 11, 4, 9, 30) // 2026-12-04 09:30 local

  it('treats a later calendar day as future', () => {
    expect(isFutureSession({ starts_at: '2026-12-05T00:00:00' }, now)).toBe(true)
  })

  it('allows a session later today', () => {
    expect(isFutureSession({ starts_at: '2026-12-04T23:59:00' }, now)).toBe(false)
  })

  it('allows a past session', () => {
    expect(isFutureSession({ starts_at: '2026-08-18T10:00:00' }, now)).toBe(false)
  })

  it('never guesses for a missing or unparseable timestamp', () => {
    expect(isFutureSession({ starts_at: null }, now)).toBe(false)
    expect(isFutureSession({ starts_at: 'not-a-date' }, now)).toBe(false)
  })

  it('reads the day in local wall-clock terms, not UTC', () => {
    expect(sessionDay({ starts_at: '2026-12-04T23:30:00' })).toBe('2026-12-04')
  })
})
