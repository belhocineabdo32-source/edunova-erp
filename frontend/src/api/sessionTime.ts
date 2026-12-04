// Learning-session timestamps — deliberately NOT the lesson helpers.
//
// `learning_sessions.starts_at` is a plain `DateTime` column
// (learning_session_table.py) with NO timezone, while `lessons.date`,
// `lessons.start_time` and `lessons.end_time` are `DateTime(timezone=True)`.
// The two are different kinds of value and must not be read by the same code:
//
//   * a LESSON field is an INSTANT. It carries an offset, and `api/lessonTime.ts`
//     converts it into the reader's local zone.
//   * a SESSION `starts_at` is a WALL CLOCK. The server sends
//     `2026-08-18T10:00:00` with no offset, and 10:00 is what the desk wrote
//     down. Converting it between zones would move a register to a time nobody
//     recorded, so nothing here converts anything.
//
// `new Date('2026-08-18T10:00:00')` parses an offset-less ISO string as local
// time (ES2015+), which is exactly the wall-clock reading we want. A value that
// does arrive with an offset is still parsed correctly; it is simply not a
// shape this column produces.
//
// No helper here ever falls back to an identifier. A session with no usable
// timestamp reads as an honest phrase, because a truncated UUID offered as a
// session label is how an operator records the wrong register (A-4).

/** The subset of a LearningSession these helpers read. Structural on purpose,
 *  so this module needs no dependency on the full client type. */
export interface SessionTimes {
  starts_at?: string | null
  duration_minutes?: number | null
}

const WEEKDAY = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']

/** Parse a session timestamp, or null when absent/unparseable. A malformed
 *  value degrades to "unknown" rather than to an Invalid Date that would
 *  render as `NaN:NaN` on a roster header. */
export function parseSessionStart(value?: string | null): Date | null {
  if (!value) return null
  const d = new Date(value)
  return Number.isNaN(d.getTime()) ? null : d
}

/** `HH:MM` as written. */
export function sessionTime(value?: string | null): string {
  const d = parseSessionStart(value)
  if (!d) return ''
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

/** `Tue 18 Aug 2026` as written. Explicit parts rather than `toLocaleString()`
 *  with no options, whose output changes with the host locale. */
export function sessionDate(value?: string | null): string {
  const d = parseSessionStart(value)
  if (!d) return ''
  const month = d.toLocaleString('en-GB', { month: 'short' })
  return `${WEEKDAY[d.getDay()]} ${String(d.getDate()).padStart(2, '0')} ${month} ${d.getFullYear()}`
}

/** `10:00–11:30`, closing the range with the stored duration.
 *
 *  This is arithmetic on a recorded number, not a scheduling rule: no default
 *  length is invented, so a session carrying no `duration_minutes` shows only
 *  its start. */
export function sessionTimeRange(session: SessionTimes): string {
  const start = parseSessionStart(session.starts_at)
  if (!start) return ''
  const from = sessionTime(session.starts_at)
  const minutes = session.duration_minutes
  if (typeof minutes !== 'number' || !Number.isFinite(minutes) || minutes <= 0) return from
  const end = new Date(start.getTime() + minutes * 60_000)
  return `${from}–${String(end.getHours()).padStart(2, '0')}:${String(end.getMinutes()).padStart(2, '0')}`
}

/** `90 min`, or `''` when the server recorded no duration. */
export function sessionDuration(session: SessionTimes): string {
  const minutes = session.duration_minutes
  if (typeof minutes !== 'number' || !Number.isFinite(minutes) || minutes <= 0) return ''
  return `${minutes} min`
}

/** The label a session is CHOSEN by — `Tue 18 Aug 2026 · 10:00–11:30 · Room 2`.
 *
 *  The room is included because it is authoritative HERE: unlike a lesson, a
 *  learning session owns a `room` column, so showing it reads a real field
 *  rather than inferring one across the boundary ADR-032 §9 froze.
 *
 *  A session with no timestamp is named by what is known about it, and if
 *  nothing is known it says so. It is never named by its id. */
export function sessionLabel(
  session: SessionTimes & { room?: string | null },
  fallback = 'Session with no recorded time',
): string {
  const parts: string[] = []
  const date = sessionDate(session.starts_at)
  const range = sessionTimeRange(session)
  if (date) parts.push(date)
  if (range) parts.push(range)
  if (session.room) parts.push(session.room)
  return parts.length > 0 ? parts.join(' · ') : fallback
}

/** Sort key for a session list — most recent first is the operational order,
 *  since a register is taken for the class that just happened. A session with
 *  no timestamp sorts last rather than to the top. */
export function sessionSortKey(session: SessionTimes): number {
  const d = parseSessionStart(session.starts_at)
  return d ? d.getTime() : Number.NEGATIVE_INFINITY
}

/** Local calendar day of a session, as `YYYY-MM-DD`, or `''`. Deliberately not
 *  `toISOString().slice(0, 10)`, which would return the UTC day and bucket an
 *  evening session into the next one. */
export function sessionDay(session: SessionTimes): string {
  const d = parseSessionStart(session.starts_at)
  if (!d) return ''
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

/** True when the session's calendar day is AFTER today, in the desk's local
 *  wall clock. A session later today is not "future": the register is taken
 *  while that class is running, so the day — not the minute — is the boundary
 *  (X-DP-02, 2026-12-04). An unparseable timestamp is never guessed into the
 *  future; the backend is the authority either way. */
export function isFutureSession(session: SessionTimes, now: Date = new Date()): boolean {
  const day = sessionDay(session)
  if (!day) return false
  const today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
  return day > today
}
