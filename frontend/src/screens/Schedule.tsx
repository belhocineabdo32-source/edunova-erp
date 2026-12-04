import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import {
  api,
  type Group,
  type Lesson,
  type LevelRef,
  type Program,
  type Subject,
  type Teacher,
} from '../api/client'
import { isoDay, lessonDay, localTime, minuteOfDay, timeRangeLabel } from '../api/lessonTime'
import { fetchAllPages } from '../api/pagination'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// ---------------------------------------------------------------------------
// Schedule / Timetable — the INTERIM weekly view (Product Truth S-1).
//
// S-1 authorizes a read-only Saturday-first weekly presentation over the
// existing Lesson (Teaching BC) data, from which staff reach the lesson and
// the attendance workspace. It is NOT a scheduling engine: S-2 leaves
// recurrence, rooms-as-resources, holidays, cancellations, make-up sessions
// and conflict detection NOT_DECIDED, and none of them appear here.
//
// Three boundaries this screen deliberately does not cross:
//
//   * ROOM. `lessons` has no room column. Room exists only on
//     `learning_sessions.room`, and the only field that could tie a session to
//     a lesson is `learning_sessions.lesson`, which ADR-032 §9 freezes as FREE
//     TEXT with no `lesson_id` identity semantics ("attendance anchors to
//     learning_sessions, NOT lessons" — R-8). Reading it as a foreign key is
//     the lesson/session bridge ADR-032 rejected, so there is no authoritative
//     room for a lesson and the field reads as an em dash.
//
//   * TEACHER IDENTITY. `teachers.user_id` is the LEGACY ANCHOR FK into the
//     `users` table (ADR-041 RT-4 — a sentinel row nothing authenticates
//     against), while `/users/me` returns the Identity principal. The two
//     identifier spaces are disjoint, so "am I a teacher?" cannot be answered
//     honestly and is not asked. No principal -> teacher link is manufactured.
//
//   * AUTHORIZATION. Every reference read is gated on the permission its own
//     endpoint requires. A principal who may not read groups/subjects/programs/
//     levels still gets their week; the labels they may not see read as em
//     dashes instead of raising a 403 banner. No permission is added, no role
//     name is hard-coded, and nothing is filtered client-side for security.
// ---------------------------------------------------------------------------

// School week starts on SATURDAY (S-3 — Algerian school week).
const DAY_NAMES = ['Saturday', 'Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'] as const
const DAY_ABBR = ['Sat', 'Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri'] as const

const EM_DASH = '—'

function startOfWeek(anchor: Date): Date {
  const d = new Date(anchor)
  const sinceSaturday = (d.getDay() + 1) % 7 // 0=Sun .. 6=Sat
  d.setDate(d.getDate() - sinceSaturday)
  d.setHours(0, 0, 0, 0)
  return d
}

function weekDays(weekStart: Date): Date[] {
  return Array.from({ length: 7 }, (_, i) => {
    const d = new Date(weekStart)
    d.setDate(weekStart.getDate() + i)
    return d
  })
}

// Timestamp reading (`isoDay`, `lessonDay`, `minuteOfDay`, `timeRangeLabel`)
// lives in `api/lessonTime.ts`: the lesson list here and the one on the group
// workspace read the same three DateTime(timezone=True) fields, and they must
// read them the same way.

function dayHeading(d: Date): string {
  return `${DAY_NAMES[(d.getDay() + 1) % 7]} ${d.getDate()} ${d.toLocaleString('en-GB', { month: 'long' })}`
}

function weekRangeLabel(days: Date[]): string {
  const fmt = (d: Date) => `${d.getDate()} ${d.toLocaleString('en-GB', { month: 'short' })}`
  return `Saturday ${fmt(days[0])} — Friday ${fmt(days[6])} ${days[6].getFullYear()}`
}

/** `?week=` is the displayed week's Saturday (P-10 — route is state). An
 *  absent or unparseable value falls back to the week containing today, so a
 *  hand-edited URL degrades to the default rather than to an empty screen. */
function weekFromParam(raw: string | null): Date {
  if (raw && /^\d{4}-\d{2}-\d{2}$/.test(raw)) {
    const [y, m, d] = raw.split('-').map(Number)
    const parsed = new Date(y, m - 1, d)
    if (!Number.isNaN(parsed.getTime())) return startOfWeek(parsed)
  }
  return startOfWeek(new Date())
}

/** A phone opens on a single day; the seven-column grid is unreadable at that
 *  width. Guarded because jsdom and older browsers may not implement it. */
function prefersDayView(): boolean {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return false
  try {
    return window.matchMedia('(max-width: 560px)').matches
  } catch {
    return false
  }
}

interface ScheduleLesson {
  lesson: Lesson
  day: string
  title: string
  context: string
  groupLabel: string
  teacherId: string
  teacherName: string
  isSubstitute: boolean
}

export default function Schedule() {
  const { user } = useAuth()
  const permissions = user?.permissions
  const can = (code: string): boolean => permissions?.includes(code) ?? false
  const canView = can('teaching.view')
  const canAttendance = can('attendance.view')
  const canGroups = can('groups.view')
  const canTeachers = can('teachers.view')
  const canSubjects = can('subjects.view')

  const [params, setParams] = useSearchParams()
  const weekStart = useMemo(() => weekFromParam(params.get('week')), [params])
  const days = useMemo(() => weekDays(weekStart), [weekStart])
  const todayIso = isoDay(new Date())

  const [lessons, setLessons] = useState<Lesson[] | null>(null)
  const [lessonsError, setLessonsError] = useState<string | null>(null)
  const [groups, setGroups] = useState<Group[]>([])
  const [subjects, setSubjects] = useState<Subject[]>([])
  const [programs, setPrograms] = useState<Program[]>([])
  const [levels, setLevels] = useState<LevelRef[]>([])
  const [teachers, setTeachers] = useState<Teacher[]>([])

  const [groupFilter, setGroupFilter] = useState('')
  const [teacherFilter, setTeacherFilter] = useState('')
  const [subjectFilter, setSubjectFilter] = useState('')
  const [dayIndex, setDayIndex] = useState<number>(() => (prefersDayView() ? 0 : -1)) // -1 = week grid

  // Reference data for human labels. Each slot is gated on the permission its
  // own endpoint enforces: `api.noop()` keeps the shape without issuing a
  // request the principal cannot make, so a Teacher gets a working week
  // instead of four 403s concatenated into an error banner.
  useEffect(() => {
    if (!canView) return
    const load = async () => {
      const [g, s, p, lv, t] = await Promise.all([
        canGroups ? fetchAllPages<Group>('/api/v1/groups') : api.noop<Group[]>(),
        canSubjects ? api.get<Subject[]>('/api/v1/subjects') : api.noop<Subject[]>(),
        can('programs.view') ? api.get<Program[]>('/api/v1/programs') : api.noop<Program[]>(),
        can('levels.view') ? api.get<LevelRef[]>('/api/v1/levels') : api.noop<LevelRef[]>(),
        canTeachers
          ? api.get<Teacher[] | { items?: Teacher[] }>('/api/v1/teachers/', { page_size: 100 })
          : api.noop<Teacher[]>(),
      ])
      if (g.ok && Array.isArray(g.data)) setGroups(g.data)
      if (s.ok && Array.isArray(s.data)) setSubjects(s.data)
      if (p.ok && Array.isArray(p.data)) setPrograms(p.data)
      if (lv.ok && Array.isArray(lv.data)) setLevels(lv.data)
      // /teachers/ returns a wrapped { items } page.
      if (t.ok && t.data) {
        setTeachers(Array.isArray(t.data) ? t.data : (t.data.items ?? []))
      }
    }
    void load()
  }, [canView, canGroups, canSubjects, canTeachers, permissions])

  // The displayed week is a bounded server query (ACT-09 / S-6). `from`/`to`
  // are the week's first and last local day, inclusive at both ends per the
  // route contract, so a Saturday-first week loses no edge day.
  useEffect(() => {
    if (!canView) return
    let cancelled = false
    const load = async () => {
      setLessons(null)
      setLessonsError(null)
      const r = await fetchAllPages<Lesson>('/api/v1/lessons', {
        from: isoDay(days[0]),
        to: isoDay(days[6]),
      })
      if (cancelled) return
      if (r.ok && Array.isArray(r.data)) {
        setLessons(r.data)
      } else {
        setLessonsError(r.error?.message ?? `Could not load the schedule (HTTP ${r.status})`)
        setLessons([])
      }
    }
    void load()
    return () => {
      cancelled = true
    }
  }, [canView, days])

  const maps = useMemo(() => ({
    groupById: new Map(groups.map((g) => [g.id, g])),
    subjectById: new Map(subjects.map((s) => [s.id, s.name])),
    programById: new Map(programs.map((p) => [p.id, p.name])),
    levelById: new Map(levels.map((l) => [l.id, l])),
  }), [groups, subjects, programs, levels])

  const enriched = useMemo<ScheduleLesson[]>(() => {
    if (!lessons) return []
    return lessons.map((lesson) => {
      const group = maps.groupById.get(lesson.group_id)
      const subjectName = group?.subject_id ? maps.subjectById.get(group.subject_id) : undefined
      const programName = group?.program_id ? maps.programById.get(group.program_id) : undefined
      const level = group?.level_id ? maps.levelById.get(group.level_id) : undefined
      const levelName = level?.code ?? lesson.level_code ?? ''
      // Never a UUID: subject if readable, else the lesson's own topic, else
      // its curriculum position.
      const title = subjectName ?? lesson.topic ?? `Lesson ${lesson.lesson_number}`
      const isSubstitute = Boolean(lesson.substitute_teacher_id ?? lesson.substitute_teacher_name)
      return {
        lesson,
        day: lessonDay(lesson),
        title,
        context: [programName ?? lesson.program_code, levelName].filter(Boolean).join(' · ') || EM_DASH,
        groupLabel: group ? [group.code, group.name].filter(Boolean).join(' · ') : EM_DASH,
        teacherId: (isSubstitute ? lesson.substitute_teacher_id : lesson.teacher_id) ?? '',
        teacherName: (isSubstitute ? lesson.substitute_teacher_name : lesson.teacher_name) ?? '',
        isSubstitute,
      }
    })
  }, [lessons, maps])

  // View refinements over the week the server already bounded — a narrowing of
  // what is displayed, never an authorization boundary. Teacher matches on the
  // EFFECTIVE teacher id (substitute when one is recorded), which is the name
  // the card shows; the server's own `?teacher_id=` matches the ASSIGNED
  // teacher, and the two answers differ for a substituted lesson. Choosing
  // between them is a business rule Product Truth does not state, so the
  // filter is kept consistent with what the operator can see.
  const filtered = useMemo(() => enriched.filter((row) => {
    if (groupFilter && row.lesson.group_id !== groupFilter) return false
    if (teacherFilter && row.teacherId !== teacherFilter) return false
    if (subjectFilter) {
      const group = maps.groupById.get(row.lesson.group_id)
      if (group?.subject_id !== subjectFilter) return false
    }
    return true
  }), [enriched, groupFilter, teacherFilter, subjectFilter, maps])

  const lessonsOn = (day: Date): ScheduleLesson[] => {
    const iso = isoDay(day)
    return filtered
      .filter((row) => row.day === iso)
      .sort((a, b) => minuteOfDay(a.lesson.start_time) - minuteOfDay(b.lesson.start_time))
  }

  const goToWeek = (start: Date) => {
    const next = new URLSearchParams(params)
    next.set('week', isoDay(start))
    setParams(next, { replace: false })
  }

  const shiftWeek = (deltaDays: number) => {
    const d = new Date(weekStart)
    d.setDate(d.getDate() + deltaDays)
    goToWeek(startOfWeek(d))
  }

  const hasFilter = Boolean(groupFilter || teacherFilter || subjectFilter)
  const clearFilters = () => {
    setGroupFilter('')
    setTeacherFilter('')
    setSubjectFilter('')
  }

  if (!canView) {
    return (
      <EmptyState
        title="No access"
        hint={permissionDenied('teaching.view', { contact: true })}
      />
    )
  }

  const renderCard = (row: ScheduleLesson) => {
    const { lesson } = row
    return (
      <article key={lesson.id} className="lesson-card">
        <div className="lesson-card-head">
          <span className="lesson-card-time">{timeRangeLabel(lesson, 'Time not set')}</span>
          <StatusBadge status={lesson.status} />
        </div>
        <h3 className="lesson-card-title">{row.title}</h3>
        <p className="lesson-card-context">{row.context}</p>
        <dl className="lesson-card-meta">
          <div>
            <dt>Group</dt>
            <dd>
              {canGroups && row.groupLabel !== EM_DASH
                ? <Link to={`/groups/${lesson.group_id}`}>{row.groupLabel}</Link>
                : row.groupLabel}
            </dd>
          </div>
          <div>
            <dt>Teacher</dt>
            <dd>
              {row.teacherName
                ? (
                  <>
                    {canTeachers && row.teacherId
                      ? <Link to={`/teachers/${row.teacherId}`}>{row.teacherName}</Link>
                      : row.teacherName}
                    {row.isSubstitute ? <span className="text-muted"> (substitute)</span> : null}
                  </>
                )
                : EM_DASH}
            </dd>
          </div>
          <div>
            {/* No authoritative room exists for a lesson: `lessons` has no room
                column, and ADR-032 §9 forbids reading learning_sessions.lesson
                as a lesson id to borrow the session's. An em dash is the honest
                answer; inventing one would be worse than admitting none. */}
            <dt>Room</dt>
            <dd>{EM_DASH}</dd>
          </div>
        </dl>
        <div className="lesson-card-actions">
          <Link className="btn btn-secondary btn-sm" to={`/lessons/${lesson.id}`}>Open lesson</Link>
          {canAttendance ? (
            <Link
              className="btn btn-secondary btn-sm"
              to={`/attendance/workspace?group_id=${lesson.group_id}&date=${lessonDay(lesson)}&time=${localTime(lesson.start_time)}`}
            >
              Attendance
            </Link>
          ) : null}
        </div>
      </article>
    )
  }

  const loading = lessons === null
  const weekIsEmpty = !loading && (lessons?.length ?? 0) === 0
  const filtersHideEverything = !loading && !weekIsEmpty && filtered.length === 0

  return (
    <div>
      <div className="schedule-bar">
        <div>
          <h1>Schedule</h1>
          <p className="schedule-week-range">{weekRangeLabel(days)}</p>
        </div>
        <div className="schedule-week-nav">
          <button type="button" className="btn btn-secondary" onClick={() => shiftWeek(-7)}>
            ‹ Previous week
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => goToWeek(startOfWeek(new Date()))}>
            This week
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => shiftWeek(7)}>
            Next week ›
          </button>
        </div>
      </div>

      <div className="schedule-controls">
        <div className="schedule-filters">
          {canGroups ? (
            <div className="schedule-field">
              <label className="label" htmlFor="schedule-group">Group</label>
              <select
                id="schedule-group"
                className="select"
                aria-label="Filter by group"
                value={groupFilter}
                onChange={(e) => setGroupFilter(e.target.value)}
              >
                <option value="">All groups</option>
                {groups.map((g) => (
                  <option key={g.id} value={g.id}>{[g.code, g.name].filter(Boolean).join(' · ')}</option>
                ))}
              </select>
            </div>
          ) : null}
          {canTeachers ? (
            <div className="schedule-field">
              <label className="label" htmlFor="schedule-teacher">Teacher</label>
              <select
                id="schedule-teacher"
                className="select"
                aria-label="Filter by teacher"
                value={teacherFilter}
                onChange={(e) => setTeacherFilter(e.target.value)}
              >
                <option value="">All teachers</option>
                {teachers.map((t) => (
                  <option key={t.id} value={t.id}>{`${t.first_name ?? ''} ${t.last_name ?? ''}`.trim()}</option>
                ))}
              </select>
            </div>
          ) : null}
          {canSubjects ? (
            <div className="schedule-field">
              <label className="label" htmlFor="schedule-subject">Subject</label>
              <select
                id="schedule-subject"
                className="select"
                aria-label="Filter by subject"
                value={subjectFilter}
                onChange={(e) => setSubjectFilter(e.target.value)}
              >
                <option value="">All subjects</option>
                {subjects.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
              </select>
            </div>
          ) : null}
          {hasFilter ? (
            <button type="button" className="btn btn-secondary schedule-clear" onClick={clearFilters}>
              Clear filters
            </button>
          ) : null}
        </div>
        <div className="schedule-field">
          <label className="label" htmlFor="schedule-view">Show</label>
          <select
            id="schedule-view"
            className="select"
            aria-label="Jump to day"
            value={dayIndex}
            onChange={(e) => setDayIndex(Number(e.target.value))}
          >
            <option value={-1}>Whole week</option>
            {days.map((day, i) => <option key={i} value={i}>{dayHeading(day)}</option>)}
          </select>
        </div>
      </div>

      {lessonsError ? <ErrorState message={lessonsError} /> : null}
      {loading ? <LoadingState label="Loading the schedule…" /> : null}

      {weekIsEmpty && !lessonsError ? (
        <EmptyState
          title="No lessons scheduled"
          hint="Nothing is scheduled in this week. Use the week navigation to look at another week."
        />
      ) : null}

      {filtersHideEverything ? (
        <EmptyState
          title="No lessons match these filters"
          hint="Clear a filter to see the rest of the week."
        />
      ) : null}

      {!loading && filtered.length > 0 && dayIndex === -1 ? (
        <div className="week-grid">
          {days.map((day, i) => {
            const isToday = isoDay(day) === todayIso
            const dayLessons = lessonsOn(day)
            return (
              <section
                key={i}
                className={`week-day-col${isToday ? ' is-today' : ''}`}
                aria-label={dayHeading(day)}
              >
                <header className="week-day-head">
                  <span className="week-day-name">{DAY_ABBR[i]}</span>
                  <span className="week-day-date">{day.getDate()}</span>
                  {isToday ? <span className="week-day-today">Today</span> : null}
                </header>
                <div className="week-day-lessons">
                  {dayLessons.length === 0
                    ? <p className="week-day-empty">No lessons</p>
                    : dayLessons.map(renderCard)}
                </div>
              </section>
            )
          })}
        </div>
      ) : null}

      {!loading && filtered.length > 0 && dayIndex !== -1 ? (
        <div>
          <div className="schedule-day-tabs">
            {days.map((day, i) => (
              <button
                key={i}
                type="button"
                className={`btn ${dayIndex === i ? 'btn-primary' : 'btn-secondary'}`}
                aria-pressed={dayIndex === i}
                onClick={() => setDayIndex(i)}
              >
                {DAY_ABBR[i]} {day.getDate()}
              </button>
            ))}
            <button type="button" className="btn btn-secondary" onClick={() => setDayIndex(-1)}>
              Whole week
            </button>
          </div>
          <h2 className="schedule-day-heading">{dayHeading(days[dayIndex])}</h2>
          {lessonsOn(days[dayIndex]).length === 0 ? (
            <EmptyState title="No lessons on this day" hint="Pick another day, or view the whole week." />
          ) : (
            <div className="day-list">{lessonsOn(days[dayIndex]).map(renderCard)}</div>
          )}
        </div>
      ) : null}
    </div>
  )
}
