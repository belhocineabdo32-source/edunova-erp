import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type BookPackageVersion, type Group, type Lesson, type Enrollment, type Student, type Subject, type Program, type LevelRef, type Curriculum, type GroupTeacherAssignment, type AssignmentRoleValue } from '../api/client'
import { lessonDateLabel, lessonDay, minuteOfDay, timeRangeLabel } from '../api/lessonTime'
import { DetailItem, EmptyState, ErrorState, LoadingState, StatusBadge, STATUS_LABELS, TEACHER_ASSIGNMENT_ROLE_LABELS, teacherRoleLabel } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Certified group lifecycle matrix mirror (ADR-030 §5 — UI gating only;
// backend re-validates every transition). ARCHIVED is terminal.
const GROUP_TRANSITIONS: Record<string, string[]> = {
  PLANNING: ['OPEN'],
  OPEN: ['ACTIVE', 'COMPLETED'],
  ACTIVE: ['PAUSED', 'COMPLETED'],
  PAUSED: ['ACTIVE', 'COMPLETED'],
  COMPLETED: ['ARCHIVED'],
  ARCHIVED: [],
}

// Lesson day and time come from `api/lessonTime.ts`. `lessons.date`,
// `start_time` and `end_time` are DateTime(timezone=True) columns serialized as
// full ISO-8601 instants, so this screen used to append `T00:00:00` to an
// already-complete timestamp (producing an Invalid Date that fell back to
// printing the raw ISO string) and slice `HH:MM` off the front of another. Both
// are read as instants now, in the same local timezone the Schedule uses.

const codeName = (code?: string | null, name?: string | null) => [code, name].filter(Boolean).join(' · ')

// ACT-30 — "Never expose UUIDs as primary UI labels". A reference whose name
// could not be resolved (no permission on the reference API, or the row is
// outside the bounded page) reads as an em dash. The raw id is not information
// to the person at the desk, and printing it would be the UUID leak the brief
// forbids; an em dash is honest about what is unknown.
const refLabel = (map: Map<string, string>, id?: string | null) =>
  (id ? map.get(id) : undefined) ?? '—'

const statusLabel = (token: string) => STATUS_LABELS[token] ?? token

// ACT-28 (GOV-11) — R3 fixes the roles exactly. No fourth role may be added
// here: the vocabulary is ratified, not a UI convenience.
const ASSIGNMENT_ROLES: AssignmentRoleValue[] = ['PRIMARY', 'CO_TEACHER', 'SUBSTITUTE']

const today = () => new Date().toISOString().slice(0, 10)

export default function GroupDetail() {
  const { groupId } = useParams<{ groupId: string }>()
  const { user } = useAuth()
  const canUpdate = user?.permissions?.includes('groups.update') ?? false
  const canViewAttendance = user?.permissions?.includes('attendance.view') ?? false
  // PILOT-HARDENING-F3 — creating a session for THIS group. Read from the same
  // permission SessionForm and the workspace already gate on; no permission is
  // added, widened or reinterpreted here.
  const canCreateSession = user?.permissions?.includes('attendance.create') ?? false
  const canViewAssessments = user?.permissions?.includes('assessment.view') ?? false
  const canViewSubjects = user?.permissions?.includes('subjects.view') ?? false
  const canViewPrograms = user?.permissions?.includes('programs.view') ?? false
  const canViewCurricula = user?.permissions?.includes('curriculum.view') ?? false
  const canViewLevels = user?.permissions?.includes('levels.view') ?? false
  // S4 — the assigned book package is readable only under books.view; with
  // no permission the row stays an honest em dash.
  const canViewBooks = user?.permissions?.includes('books.view') ?? false
  const canViewStudents = user?.permissions?.includes('students.view') ?? false
  // ACT-28: gates NAME RESOLUTION only (P-06). The assignment surface itself is
  // `groups.*`; a coordinator without `teachers.view` still sees and manages
  // assignments, just with ids instead of names.
  const canViewTeachers = user?.permissions?.includes('teachers.view') ?? false
  const [group, setGroup] = useState<Group | null>(null)
  const [lessons, setLessons] = useState<Lesson[] | null>(null)
  const [enrollments, setEnrollments] = useState<Enrollment[] | null>(null)
  const [subjectMap, setSubjectMap] = useState<Map<string, string>>(new Map())
  const [programMap, setProgramMap] = useState<Map<string, string>>(new Map())
  const [curriculumMap, setCurriculumMap] = useState<Map<string, string>>(new Map())
  const [levelMap, setLevelMap] = useState<Map<string, string>>(new Map())
  const [packageMap, setPackageMap] = useState<Map<string, string>>(new Map())
  const [levelsRef, setLevelsRef] = useState<LevelRef[]>([])
  const [studentMap, setStudentMap] = useState<Map<string, string>>(new Map())
  // ACT-28 — the Group-owned teacher assignment. `teacherMap` retains ONLY
  // id → label: the teacher list response carries a salary (T-8), and nothing
  // but the label may enter this screen's state.
  const [assignments, setAssignments] = useState<GroupTeacherAssignment[] | null>(null)
  const [teacherMap, setTeacherMap] = useState<Map<string, string>>(new Map())
  const [teacherIds, setTeacherIds] = useState<string[]>([])
  const [assignTeacherId, setAssignTeacherId] = useState('')
  const [assignFrom, setAssignFrom] = useState(today)
  const [assignRole, setAssignRole] = useState<AssignmentRoleValue>('PRIMARY')
  const [assignNotes, setAssignNotes] = useState('')
  const [assignError, setAssignError] = useState<string | null>(null)
  // ACT-30 — which assignment row is being ended, and on what date.
  const [endingId, setEndingId] = useState<string | null>(null)
  const [endingDate, setEndingDate] = useState(today)
  const [error, setError] = useState<string | null>(null)
  // CAP-04 — the read-only occupancy fact (OD-G7). Fetched on mount alongside
  // the group itself; `null` means "not yet loaded" and renders as "—".
  const [occupancy, setOccupancy] = useState<number | null>(null)

  useEffect(() => {
    if (!groupId) return
    const load = async () => {
      setError(null)
      const g = await api.get<Group>(`/api/v1/groups/${groupId}`)
      if (!g.ok || !g.data) {
        setError(g.error?.message ?? 'Group not found')
        return
      }
      setGroup(g.data)
      // GET /lessons and GET /enrollments return list[...] JSON arrays
      // (backend response_model). Array.isArray guards against any 200
      // payload that is not the expected list (never crashes the screen —
      // an unexpected shape degrades to "no rows").
      const l = await api.get<Lesson[]>('/api/v1/lessons', { group_id: groupId })
      if (l.ok) setLessons(Array.isArray(l.data) ? l.data : [])
      // No room is read for a lesson. `lessons` has no room column, and the
      // only candidate join — `learning_sessions.lesson` — is FREE TEXT that
      // ADR-032 §9 explicitly refuses to read as a `lesson_id`. Matching it
      // against a lesson id is that rejected bridge, and it silently mislabels
      // any session whose free-text note happens to collide. The column reads
      // as an em dash until Product Truth authorizes rooms as resources (S-2,
      // NOT_DECIDED).
      // ACT-10 (E-5): the roster is a bounded server query, not a client scan
      // over every enrollment in the tenant. The server returns the CURRENT
      // members of this group; a membership a later assignment closed is
      // history and is deliberately absent. A row count here is not a
      // capacity or occupancy figure; the occupancy is displayed separately
      // via the CAP-04 endpoint (OD-G7).
      const e = await api.get<Enrollment[]>('/api/v1/enrollments', { group_id: groupId })
      if (e.ok) setEnrollments(Array.isArray(e.data) ? e.data : [])
      // CAP-04 — the occupied-seat count (OD-G7). A separate read; failure
      // degrades to "—" rather than blocking the whole screen.
      const occ = await api.getGroupOccupancy(groupId)
      if (occ.ok && occ.data) setOccupancy(occ.data.occupied_count)
      // ACT-28 (GOV-11 §4.6): "who teaches Group A?" — answered from the group.
      // Closed intervals come back too and are shown: they are the answer to
      // "who taught it before?" (R4), not noise to filter out.
      const ta = await api.listGroupTeachers(groupId, { limit: 100 })
      if (ta.ok) setAssignments(Array.isArray(ta.data) ? ta.data : [])
    }
    void load()
  }, [groupId])

  // ACADEMIC-01 (Group context): resolve academic context + student names from
  // existing reference APIs (StudentDetail.loadNameMaps precedent). Gate by
  // permission; any failure leaves the map empty and the UI falls back to the
  // raw id (honest, never crashes).
  useEffect(() => {
    if (!groupId) return
    const tasks: Array<Promise<void>> = []
    if (canViewSubjects) {
      tasks.push((async () => {
        const r = await api.get<Subject[]>('/api/v1/subjects')
        if (r.ok) setSubjectMap(new Map((r.data ?? []).map((s) => [s.id, codeName(s.code, s.name)])))
      })())
    }
    if (canViewPrograms) {
      tasks.push((async () => {
        const r = await api.get<Program[]>('/api/v1/programs')
        if (r.ok) setProgramMap(new Map((r.data ?? []).map((p) => [p.id, codeName(p.code, p.name)])))
      })())
    }
    if (canViewCurricula) {
      tasks.push((async () => {
        const r = await api.get<Curriculum[]>('/api/v1/curricula')
        if (r.ok) setCurriculumMap(new Map((r.data ?? []).map((c) => [c.id, codeName(c.code, c.name)])))
      })())
    }
    if (canViewLevels) {
      tasks.push((async () => {
        const r = await api.get<LevelRef[]>('/api/v1/levels')
        if (r.ok) {
          const list = Array.isArray(r.data) ? r.data : []
          setLevelsRef(list)
          setLevelMap(new Map(list.map((l) => [l.id, codeName(l.code, l.name)])))
        }
      })())
    }
    if (canViewStudents) {
      tasks.push((async () => {
        const r = await api.get<Student[]>('/api/v1/students', { limit: 100 })
        if (r.ok) setStudentMap(new Map((r.data ?? []).map((s) => [s.id, codeName(s.student_code, `${s.first_name} ${s.last_name}`)])))
      })())
    }
    if (canViewTeachers) {
      // P-06 (GOV-11 §4.4): the API returns teacher IDS; the NAME is resolved
      // here, behind `teachers.view`. Only the label is kept — the response's
      // `salary` is dropped on the floor and never reaches state or render.
      tasks.push((async () => {
        const r = await api.listTeachers({ page_size: 100 })
        const items = r.ok && Array.isArray(r.data?.items) ? r.data.items : []
        setTeacherMap(new Map(items.map((t) => [t.id, codeName(t.employee_code, `${t.first_name} ${t.last_name}`)])))
        setTeacherIds(items.filter((t) => t.is_active !== false).map((t) => t.id))
      })())
    }
    Promise.all(tasks).catch(() => { /* maps stay empty → raw-id fallback */ })
  }, [groupId, canViewSubjects, canViewPrograms, canViewCurricula, canViewLevels, canViewStudents, canViewTeachers])

  // S4 — label the assigned book package from the level's current package
  // list (the assignment is the logical entity_id). Failures leave the map
  // empty; the row then reads honestly rather than guessing a name.
  useEffect(() => {
    const levelId = group?.level_id
    if (!canViewBooks || !levelId) {
      setPackageMap(new Map())
      return
    }
    const loadPackages = async () => {
      const r = await api.get<BookPackageVersion[]>(
        `/api/v1/book-packages?level_id=${encodeURIComponent(levelId)}`,
      )
      if (r.ok && Array.isArray(r.data)) {
        setPackageMap(
          new Map(
            r.data.map((p) => [
              p.entity_id,
              [codeName(p.code, p.name), p.price_amount != null ? `(${p.price_amount} ${p.currency ?? ''})` : '']
                .filter(Boolean)
                .join(' '),
            ]),
          ),
        )
      }
    }
    void loadPackages()
  }, [group?.level_id, canViewBooks])

  const transition = async (target: string) => {
    if (!groupId) return
    if ((target === 'COMPLETED' || target === 'ARCHIVED') && !window.confirm(`Move this group to ${statusLabel(target)}? ${target === 'ARCHIVED' ? 'Archiving is final.' : ''}`)) {
      return
    }
    setError(null)
    const r = await api.transitionGroup(groupId, target as 'PLANNING' | 'OPEN' | 'ACTIVE' | 'PAUSED' | 'COMPLETED' | 'ARCHIVED')
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Group transition failed')
      return
    }
    setGroup(r.data)
  }

  // ACT-28 — assign a teacher to this group over an interval.
  const assignTeacher = async () => {
    if (!groupId) return
    setAssignError(null)
    const teacherId = assignTeacherId.trim()
    if (!teacherId) {
      setAssignError('Select a teacher')
      return
    }
    if (!assignFrom) {
      setAssignError('Effective from is required')
      return
    }
    const r = await api.assignGroupTeacher(groupId, {
      teacher_id: teacherId,
      effective_from: assignFrom,
      role: assignRole,
      notes: assignNotes.trim() ? assignNotes.trim() : null,
    })
    if (!r.ok || !r.data) {
      // R12 surfaces as 409: one active PRIMARY per group per effective time.
      // Show the server's message rather than a guess — the rule is the
      // backend's, and this screen must not restate it as if it were its own.
      setAssignError(r.error?.message ?? 'Assignment failed')
      return
    }
    setAssignments((prev) => [...(prev ?? []), r.data as GroupTeacherAssignment])
    setAssignTeacherId('')
    setAssignNotes('')
  }

  // "Unassign" = close the interval. Never a delete: the row stays, keeps its
  // `effective_from`, and gains an `effective_to` (R4/R5). The end date is
  // picked in the row itself and confirmed explicitly — a destructive-looking
  // action must not be one keystroke away, and a free-text prompt cannot be
  // validated, cancelled cleanly, or read by a screen reader.
  const endAssignment = async (assignment: GroupTeacherAssignment) => {
    if (!groupId) return
    if (!endingDate) {
      setAssignError('Choose the date this assignment ends')
      return
    }
    setAssignError(null)
    const r = await api.endGroupTeacher(groupId, assignment.id, endingDate)
    if (!r.ok || !r.data) {
      setAssignError(r.error?.message ?? 'Could not end this assignment')
      return
    }
    const updated = r.data
    setAssignments((prev) => (prev ?? []).map((a) => (a.id === updated.id ? updated : a)))
    setEndingId(null)
  }

  if (error) return <ErrorState message={error} />
  if (!group) return <LoadingState label="Loading group…" />

  const subject = refLabel(subjectMap, group.subject_id)
  const program = refLabel(programMap, group.program_id)
  const levelLabel = refLabel(levelMap, group.level_id)
  const levelRef = group.level_id ? levelsRef.find((lv) => lv.id === group.level_id) : undefined
  const curriculum = refLabel(curriculumMap, levelRef?.curriculum_id)
  const bookPackage = group.book_package_id
    ? (packageMap.get(group.book_package_id) ?? 'Assigned package')
    : '—'

  // Chronological by instant, so the schedule reads as a schedule. Undated and
  // untimed rows sort last rather than opening the table.
  const orderedLessons = [...(lessons ?? [])].sort((a, b) => {
    const day = (l: Lesson) => lessonDay(l) || '￿'
    return day(a).localeCompare(day(b)) || minuteOfDay(a.start_time) - minuteOfDay(b.start_time)
  })

  return (
    <div>
      <Link to="/groups">← Groups</Link>
      <div className="toolbar" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 8 }}>
        <h1 style={{ margin: 0 }}>{group.name}</h1>
        <div style={{ display: 'flex', gap: 8 }}>
          {canViewAttendance ? (
            <Link className="btn btn-secondary" to={`/attendance/workspace?group_id=${group.id}`}>Take Attendance</Link>
          ) : null}
          {canUpdate ? (
            <Link className="btn btn-secondary" to={`/groups/${group.id}/edit`}>Edit</Link>
          ) : null}
        </div>
      </div>
      {/* ACT-30 — the group workspace is one page with named sections; the
          nav jumps, it does not re-fetch or duplicate the screens those
          sections hand off to. */}
      <nav aria-label="Group sections" className="text-muted" style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginTop: 8 }}>
        <a href="#overview">Overview</a>
        <a href="#teachers">Teacher</a>
        <a href="#schedule">Schedule</a>
        <a href="#students">Students</a>
        {canViewAttendance ? <a href="#attendance">Attendance</a> : null}
        {canViewAssessments ? <a href="#assessments">Assessments</a> : null}
      </nav>
      <h2 id="overview" style={{ marginTop: 16 }}>Overview</h2>
      <div className="card">
        <div className="detail-grid">
          <DetailItem label="Code" value={group.code} />
          <DetailItem label="Status" value={<StatusBadge status={group.status} />} />
          <DetailItem label="Capacity" value={`${group.min_capacity}–${group.max_capacity}`} />
          {/* CAP-04 — read-only occupied-seat count (OD-G7). The occupancy
              endpoint returns ACTIVE enrollments whose current_group_id is this
              group; no other status participates. When the fetch fails or has
              not completed, the value degrades to "—" rather than showing a
              misleading 0. */}
          <DetailItem
            label="Occupied"
            value={occupancy !== null ? String(occupancy) : '—'}
          />
          <DetailItem label="Branch" value={group.branch ?? '—'} />
          <DetailItem label="Subject" value={subject} />
          <DetailItem label="Program" value={program} />
          <DetailItem label="Curriculum" value={curriculum} />
          <DetailItem label="Level" value={levelLabel} />
          <DetailItem label="Book package" value={canViewBooks ? bookPackage : '—'} />
        </div>
        {canUpdate && (GROUP_TRANSITIONS[group.status ?? ''] ?? []).length > 0 ? (
          <div className="toolbar" style={{ marginTop: 12, padding: 0 }}>
            {(GROUP_TRANSITIONS[group.status ?? ''] ?? []).map((target) => (
              <button key={target} className="btn btn-secondary" onClick={() => void transition(target)}>
                → {statusLabel(target)}
              </button>
            ))}
          </div>
        ) : null}
      </div>
      <h2 id="teachers" style={{ marginTop: 24 }}>Teachers</h2>
      {assignError ? <ErrorState message={assignError} /> : null}
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {assignments && assignments.length === 0 ? (
          <EmptyState
            title="No teacher assigned"
            hint={canUpdate
              ? 'Use the form below to assign a main teacher, a co-teacher or a substitute.'
              : 'A coordinator can assign one from this page.'}
          />
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Teacher</th><th>Role</th><th>From</th><th>To</th><th>Notes</th>
                {canUpdate ? <th></th> : null}
              </tr>
            </thead>
            <tbody>
              {(assignments ?? []).map((a) => {
                // P-06: the name is shown only behind `teachers.view`. Without
                // it the row is still there — an em dash is honest, an invented
                // label would not be, and the raw teacher id is never printed.
                const label = canViewTeachers ? refLabel(teacherMap, a.teacher_id) : '—'
                const isOpen = !a.effective_to
                const isEnding = endingId === a.id
                return (
                  <tr key={a.id}>
                    <td>{canViewTeachers ? <Link to={`/teachers/${a.teacher_id}`}>{label}</Link> : label}</td>
                    <td><StatusBadge status={a.role} label={teacherRoleLabel(a.role)} /></td>
                    <td>{a.effective_from}</td>
                    <td>{a.effective_to ?? 'Current'}</td>
                    <td>{a.notes ?? '—'}</td>
                    {canUpdate ? (
                      <td>
                        {isOpen && !isEnding ? (
                          <button className="btn btn-secondary" onClick={() => { setEndingDate(today()); setEndingId(a.id) }}>
                            End assignment
                          </button>
                        ) : null}
                        {isOpen && isEnding ? (
                          <div style={{ display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap' }}>
                            <label>
                              Last day
                              <input
                                aria-label="Last day of this assignment"
                                type="date"
                                value={endingDate}
                                onChange={(ev) => setEndingDate(ev.target.value)}
                              />
                            </label>
                            <button className="btn btn-danger" onClick={() => void endAssignment(a)}>
                              Confirm end
                            </button>
                            <button className="btn btn-secondary" onClick={() => setEndingId(null)}>Cancel</button>
                          </div>
                        ) : null}
                      </td>
                    ) : null}
                  </tr>
                )
              })}
            </tbody>
          </table>
        )}
      </div>
      {canUpdate ? (
        <div className="card" style={{ marginTop: 12 }}>
          <h3 style={{ marginTop: 0 }}>Assign a teacher</h3>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'flex-end' }}>
            <label>
              Teacher
              {canViewTeachers ? (
                <select aria-label="Teacher" value={assignTeacherId} onChange={(ev) => setAssignTeacherId(ev.target.value)}>
                  <option value="">Select a teacher…</option>
                  {teacherIds.map((id) => (
                    <option key={id} value={id}>{teacherMap.get(id) ?? id}</option>
                  ))}
                </select>
              ) : (
                // Without `teachers.view` there is no roster to choose from —
                // the id is typed. The write gate is still `groups.update`, so
                // this is not a permission workaround, just an honest fallback.
                <input aria-label="Teacher" value={assignTeacherId} placeholder="Teacher id" onChange={(ev) => setAssignTeacherId(ev.target.value)} />
              )}
            </label>
            <label>
              Role
              <select aria-label="Role" value={assignRole} onChange={(ev) => setAssignRole(ev.target.value as AssignmentRoleValue)}>
                {ASSIGNMENT_ROLES.map((role) => (
                  <option key={role} value={role}>{TEACHER_ASSIGNMENT_ROLE_LABELS[role] ?? role}</option>
                ))}
              </select>
            </label>
            <label>
              From
              <input aria-label="Effective from" type="date" value={assignFrom} onChange={(ev) => setAssignFrom(ev.target.value)} />
            </label>
            <label>
              Notes
              <input aria-label="Notes" value={assignNotes} onChange={(ev) => setAssignNotes(ev.target.value)} />
            </label>
            <button className="btn" onClick={() => void assignTeacher()}>Assign teacher</button>
          </div>
        </div>
      ) : null}
      <h2 id="schedule" style={{ marginTop: 24 }}>Schedule</h2>
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {lessons && lessons.length === 0 ? <EmptyState title="No lessons for this group" /> : (
          <table className="table">
            <thead>
              <tr><th>Day</th><th>Time</th><th>Topic</th><th>Teacher</th><th>Room</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {orderedLessons.map((l) => (
                <tr key={l.id}>
                  <td>{lessonDateLabel(l)}</td>
                  <td>{timeRangeLabel(l)}</td>
                  <td>{l.topic ?? '—'}</td>
                  <td>{l.substitute_teacher_name ?? l.teacher_name ?? '—'}</td>
                  <td>—</td>
                  <td><StatusBadge status={l.status} /></td>
                  <td><Link to={`/lessons/${l.id}`}>Open</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      <h2 id="students" style={{ marginTop: 24 }}>Students</h2>
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {enrollments && enrollments.length === 0 ? <EmptyState title="No enrollments in this group" /> : (
          <table className="table">
            <thead>
              <tr><th>Student</th><th>Enrollment</th><th>Status</th></tr>
            </thead>
            <tbody>
              {(enrollments ?? []).map((enr) => {
                  const studentLabel = enr.student_id ? (studentMap.get(enr.student_id) ?? '—') : '—'
                  const enrollmentLabel = [enr.level_code, enr.level_name].filter(Boolean).join(' · ') || 'Enrollment'
                  return (
                    <tr key={enr.id}>
                      <td>{enr.student_id ? <Link to={`/students/${enr.student_id}`}>{studentLabel}</Link> : '—'}</td>
                      <td>{enrollmentLabel}</td>
                      <td><StatusBadge status={enr.status} /></td>
                    </tr>
                  )
                })}
            </tbody>
          </table>
        )}
      </div>
      {/* ACT-30 — Attendance and Assessments are handed off, not rebuilt here.
          Both screens already answer "for this group" server-side, so the
          section is a deep link plus the one sentence the desk needs; A-1 and
          the Attendance/Assessment redesign boundaries stay untouched. */}
      {canViewAttendance ? (
        <>
          <h2 id="attendance" style={{ marginTop: 24 }}>Attendance</h2>
          <div className="card">
            <p className="text-muted" style={{ marginTop: 0 }}>
              Attendance is recorded per lesson. Open the workspace for this group, or a
              single lesson from the Schedule above.
            </p>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <Link className="btn btn-secondary" to={`/attendance/workspace?group_id=${group.id}`}>
                Open attendance for this group
              </Link>
              {/* PILOT-HARDENING-F3 — a session created from here is a session
                  OF THIS GROUP, so the group travels with the link and the
                  form does not ask for it again. Gated on the same
                  `attendance.create` the form itself enforces, so this offers
                  no action the destination would refuse. */}
              {canCreateSession ? (
                <Link
                  className="btn btn-secondary"
                  to={`/attendance/sessions/new?group_id=${group.id}`}
                >
                  New Session
                </Link>
              ) : null}
            </div>
          </div>
        </>
      ) : null}
      {canViewAssessments ? (
        <>
          <h2 id="assessments" style={{ marginTop: 24 }}>Assessments</h2>
          <div className="card">
            <p className="text-muted" style={{ marginTop: 0 }}>
              Assessments belonging to this group, on the Assessments screen.
            </p>
            <Link className="btn btn-secondary" to={`/assessments?group_id=${group.id}`}>
              Open assessments for this group
            </Link>
          </div>
        </>
      ) : null}
    </div>
  )
}
