// Lesson timestamps — reading the API's ACTUAL serialization.
//
// `lessons.date`, `lessons.start_time` and `lessons.end_time` are
// `DateTime(timezone=True)` columns (lesson_table.py) typed `datetime | None`
// on `LessonDTO`, so the API serializes all three as full ISO-8601 instants
// (`2026-08-29T09:00:00+00:00`) — NOT as `YYYY-MM-DD` and `HH:MM`. Screens that
// sliced the first 10 or 5 characters off those strings, or compared one
// directly against a `YYYY-MM-DD` day key, were reading a format the server
// never sends.
//
// Every helper here parses the value as an INSTANT and renders it in the
// browser's LOCAL timezone — the convention every other dated screen already
// follows. That is a presentation choice, not a timezone business rule: no
// school-day, cutoff or fixed-offset policy is invented here, because Product
// Truth states none.

/** The subset of a Lesson these helpers read. Structural on purpose: it keeps
 *  this module free of a dependency on the full client type. */
export interface LessonTimes {
  date?: string | null
  start_time?: string | null
  end_time?: string | null
}

/** Parse an API timestamp into an instant, or null when absent/unparseable.
 *  A malformed value degrades to "unknown" rather than to an Invalid Date that
 *  would render as `NaN:NaN` on a card. */
export function parseInstant(value?: string | null): Date | null {
  if (!value) return null
  const d = new Date(value)
  return Number.isNaN(d.getTime()) ? null : d
}

/** Local calendar day of an instant, as `YYYY-MM-DD`.
 *
 *  Deliberately not `toISOString().slice(0, 10)`: that returns the UTC day, so
 *  a 21:00 lesson in Algiers (UTC+1) would bucket into the previous day for
 *  every user east of Greenwich, and an early-morning one into the next day for
 *  users west of it. */
export function isoDay(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

/** The local calendar day a lesson falls on, as `YYYY-MM-DD`, or `''` when the
 *  lesson carries no usable timestamp.
 *
 *  `date` is the calendar anchor the server filters `?from=`/`?to=` on, so it
 *  is authoritative; `start_time` is the fallback for a row that carries a time
 *  but no date. */
export function lessonDay(lesson: LessonTimes): string {
  const d = parseInstant(lesson.date) ?? parseInstant(lesson.start_time)
  return d ? isoDay(d) : ''
}

/** `HH:MM` in the local timezone, or `''` when there is no timestamp. */
export function localTime(value?: string | null): string {
  const d = parseInstant(value)
  if (!d) return ''
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

/** Minutes since local midnight — the sort key within a day. An untimed lesson
 *  sorts last rather than jumping to the top of the morning. */
export function minuteOfDay(value?: string | null): number {
  const d = parseInstant(value)
  return d ? d.getHours() * 60 + d.getMinutes() : Number.MAX_SAFE_INTEGER
}

/** `HH:MM–HH:MM`, or just the start when there is no end. */
export function timeRangeLabel(lesson: LessonTimes, fallback = '—'): string {
  const start = localTime(lesson.start_time)
  if (!start) return fallback
  const end = localTime(lesson.end_time)
  return end ? `${start}–${end}` : start
}

const WEEKDAY = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']

/** `Saturday 14 Mar` for a lesson's day, in the local timezone. */
export function lessonDateLabel(lesson: LessonTimes, fallback = '—'): string {
  const d = parseInstant(lesson.date) ?? parseInstant(lesson.start_time)
  if (!d) return fallback
  const day = String(d.getDate()).padStart(2, '0')
  const month = d.toLocaleString('en-GB', { month: 'short' })
  return `${WEEKDAY[d.getDay()]} ${day} ${month}`
}
