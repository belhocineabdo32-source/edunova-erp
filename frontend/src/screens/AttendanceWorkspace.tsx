import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import {
  api,
  ATTENDANCE_STATUSES,
  attendanceStatusLabel,
  type AttendanceRecord,
  type AttendanceStatusValue,
  type Enrollment,
  type Group,
  type GroupTeacherAssignment,
  type LearningSession,
  type LevelRef,
  type Program,
  type Student,
  type Subject,
  type TeacherListResponse,
} from '../api/client'
import { isFutureSession, sessionDay, sessionDuration, sessionLabel, sessionSortKey, sessionTime, sessionTimeRange } from '../api/sessionTime'
import {
  EmptyState,
  ErrorState,
  LoadingState,
  StatusBadge,
  teacherRoleLabel,
} from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// ---------------------------------------------------------------------------
// ATTENDANCE V2 — the operational register.
//
// The workflow this screen completes:
//
//   Schedule → Lesson → (group) → Attendance Workspace → session → roster
//   → statuses → one atomic save → confirmation
//
// It is the ONLY attendance surface: `/attendance` is a redirect to this route
// (App.tsx), so there is no second workflow to drift from (A-4).
//
// Four boundaries, each one a rule rather than an omission:
//
//   * NO IDENTIFIER IS EVER A LABEL. A session is named by its date, time and
//     room via `sessionLabel`, never by a slice of its id. Naming a register by
//     a truncated UUID is precisely how attendance is recorded against the
//     wrong class, which is the A-4 defect this act closes.
//
//   * NO CORRECTIONS, UNDER ANY NAME. Attendance corrections are rejected
//     vocabulary (A-3, OUT_OF_SCOPE under ADR-032). A row that is already
//     recorded is LOCKED here and is never re-sent, because the backend treats
//     a repeat as a 409 and — the save being atomic — would refuse the whole
//     register along with it.
//
//   * ONE ATOMIC WRITE (ACT-12 / A-6). `POST /sessions/{id}/attendance` commits
//     the register in a single unit of work, so there is exactly one outcome to
//     report and no such thing as "saved for some students". This screen never
//     loops over students.
//
//   * NOTHING IS DERIVED FROM THE REGISTER. The counts below tally the rows on
//     screen. There is no attendance rate, no threshold and no "at risk" flag:
//     A-5 is NOT_DECIDED and sits in the POLICY_UNDEFINED register, and a
//     percentage on an operational screen is how an undecided threshold gets
//     built by accident.
//
// Every read is gated on the permission its own endpoint enforces, so a
// principal missing one gets an honest partial screen instead of a spinner that
// never resolves.
// ---------------------------------------------------------------------------

const EM_DASH = '—'

const codeName = (code?: string | null, name?: string | null) =>
  [code, name].filter(Boolean).join(' · ')

/** An enrollment may only carry attendance while it is ACTIVE — the backend
 *  validator refuses anything else with a 409 (ADR-032 §4.4). Showing such a
 *  row as recordable would offer an action guaranteed to fail, and hiding it
 *  entirely would silently shrink the roster, so it is shown and explained. */
const RECORDABLE_STATUS = 'ACTIVE'

interface RosterRow {
  enrollment: Enrollment
  studentLabel: string
  recordable: boolean
  record?: AttendanceRecord
}

export default function AttendanceWorkspace() {
  const { user } = useAuth()
  const [params, setParams] = useSearchParams()
  const permissions = user?.permissions
  const can = (code: string): boolean => permissions?.includes(code) ?? false

  const canView = can('attendance.view')
  const canRecord = can('attendance.record')
  const canCreateSession = can('attendance.create')
  const canGroups = can('groups.view')
  const canEnrollments = can('enrollments.view')
  const canStudents = can('students.view')
  const canTeachers = can('teachers.view')

  // Route is state (P-10): the workspace is linkable, so Schedule and the
  // lesson can hand off directly to a group — and a session list to a session.
  const groupId = params.get('group_id') ?? ''
  const sessionId = params.get('session_id') ?? ''
  // PILOT-HARDENING-F4 — the lesson handoff may also carry the lesson's
  // scheduled date and start time, so the workspace can attempt to preselect
  // the exact session from existing data alone. These are hints for a safe
  // match, never an instruction: when the context is ambiguous the workspace
  // must leave the session to the operator.
  const lessonDate = params.get('date') ?? ''
  const lessonTime = params.get('time') ?? ''

  const [sessions, setSessions] = useState<LearningSession[] | null>(null)
  const [groups, setGroups] = useState<Group[] | null>(null)
  const [coreError, setCoreError] = useState<string | null>(null)

  const [subjectMap, setSubjectMap] = useState<Map<string, string>>(new Map())
  const [programMap, setProgramMap] = useState<Map<string, string>>(new Map())
  const [levelMap, setLevelMap] = useState<Map<string, string>>(new Map())
  const [studentMap, setStudentMap] = useState<Map<string, string>>(new Map())
  const [teacherMap, setTeacherMap] = useState<Map<string, string>>(new Map())

  const [enrollments, setEnrollments] = useState<Enrollment[] | null>(null)
  const [enrollmentsError, setEnrollmentsError] = useState<string | null>(null)
  const [assignments, setAssignments] = useState<GroupTeacherAssignment[]>([])

  const [records, setRecords] = useState<Map<string, AttendanceRecord>>(new Map())
  const [recordsLoading, setRecordsLoading] = useState(false)
  const [recordsError, setRecordsError] = useState<string | null>(null)

  const [drafts, setDrafts] = useState<Record<string, AttendanceStatusValue>>({})
  const [savedIds, setSavedIds] = useState<Set<string>>(new Set())
  const [saveError, setSaveError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  // --- Core lists ----------------------------------------------------------
  // `/sessions` needs only `attendance.view`, so the session picker works for
  // any principal who may see this screen. The group list is separate and
  // gated: without `groups.view` the register is still operable, it simply
  // cannot be narrowed by group.
  useEffect(() => {
    if (!canView) return
    let cancelled = false
    const load = async () => {
      const [s, g] = await Promise.all([
        api.get<LearningSession[]>('/api/v1/sessions', { limit: 100 }),
        canGroups ? api.get<Group[]>('/api/v1/groups', { limit: 100 }) : api.noop<Group[]>(),
      ])
      if (cancelled) return
      setSessions(s.ok && Array.isArray(s.data) ? s.data : [])
      setGroups(g.ok && Array.isArray(g.data) ? g.data : [])
      // Only the session list is load-bearing: without it there is no register
      // to take, so its failure is the one that becomes an error state.
      setCoreError(s.ok ? null : (s.error?.message ?? `Could not load the sessions (HTTP ${s.status})`))
    }
    void load()
    return () => { cancelled = true }
  }, [canView, canGroups])

  // --- Reference labels ----------------------------------------------------
  // Each slot is gated on its own endpoint's permission. `api.noop()` keeps the
  // shape without issuing a request the principal cannot make, so a missing
  // permission costs a label — never the screen.
  useEffect(() => {
    if (!canView) return
    let cancelled = false
    const load = async () => {
      const [st, sub, prg, lvl, tch] = await Promise.all([
        // limit=100 is deliberate: the route's default is 20, and a roster read
        // through a 20-row name map renders every student past the twentieth as
        // an em dash — a silent wrong-name risk, not a cosmetic one.
        canStudents ? api.get<Student[]>('/api/v1/students', { limit: 100 }) : api.noop<Student[]>(),
        can('subjects.view') ? api.get<Subject[]>('/api/v1/subjects') : api.noop<Subject[]>(),
        can('programs.view') ? api.get<Program[]>('/api/v1/programs') : api.noop<Program[]>(),
        can('levels.view') ? api.get<LevelRef[]>('/api/v1/levels') : api.noop<LevelRef[]>(),
        canTeachers ? api.listTeachers({ page_size: 100 }) : api.noop<TeacherListResponse>(),
      ])
      if (cancelled) return
      if (st.ok && Array.isArray(st.data)) {
        setStudentMap(new Map(st.data.map((s) => [
          s.id,
          codeName(s.student_code, `${s.first_name ?? ''} ${s.last_name ?? ''}`.trim()),
        ])))
      }
      if (sub.ok && Array.isArray(sub.data)) {
        setSubjectMap(new Map(sub.data.map((x) => [x.id, codeName(x.code, x.name)])))
      }
      if (prg.ok && Array.isArray(prg.data)) {
        setProgramMap(new Map(prg.data.map((x) => [x.id, codeName(x.code, x.name)])))
      }
      if (lvl.ok && Array.isArray(lvl.data)) {
        setLevelMap(new Map(lvl.data.map((x) => [x.id, codeName(x.code, x.name)])))
      }
      // The teachers page carries a salary; only the label is kept, so no
      // compensation value reaches state or render (GOV-11 §4.4).
      const items = tch.ok && Array.isArray(tch.data?.items) ? tch.data.items : []
      setTeacherMap(new Map(items.map((t) => [
        t.id,
        codeName(t.employee_code, `${t.first_name ?? ''} ${t.last_name ?? ''}`.trim()),
      ])))
    }
    void load()
    return () => { cancelled = true }
  }, [canView, canStudents, canTeachers, permissions])

  // --- The roster is a bounded SERVER query (ACT-10 / E-5) ------------------
  // `?group_id=` returns the group's CURRENT members. The previous version read
  // every enrollment in the tenant and filtered in the browser, which grows
  // without bound and — because `GET /enrollments` is unpaginated — got slower
  // with every enrollment the school ever created.
  useEffect(() => {
    if (!canView || !canEnrollments || !groupId) {
      setEnrollments(null)
      setEnrollmentsError(null)
      return
    }
    let cancelled = false
    const load = async () => {
      setEnrollments(null)
      setEnrollmentsError(null)
      const r = await api.get<Enrollment[]>('/api/v1/enrollments', { group_id: groupId })
      if (cancelled) return
      if (r.ok && Array.isArray(r.data)) {
        setEnrollments(r.data)
      } else {
        setEnrollments([])
        setEnrollmentsError(r.error?.message ?? `Could not load the roster (HTTP ${r.status})`)
      }
    }
    void load()
    return () => { cancelled = true }
  }, [canView, canEnrollments, groupId])

  // Who teaches this group (ACT-28 / GOV-11 §4.6) — the authoritative answer,
  // replacing the em dash this screen used to print unconditionally.
  useEffect(() => {
    if (!canGroups || !groupId) {
      setAssignments([])
      return
    }
    let cancelled = false
    const load = async () => {
      const r = await api.listGroupTeachers(groupId, { limit: 100 })
      if (cancelled) return
      setAssignments(r.ok && Array.isArray(r.data) ? r.data : [])
    }
    void load()
    return () => { cancelled = true }
  }, [canGroups, groupId])

  const sessionsForGroup = useMemo(() => {
    const all = sessions ?? []
    // `GET /sessions` accepts no group filter, so narrowing is a client-side
    // refinement over the page the server returned — never an authorization
    // boundary, and no invented query parameter.
    const scoped = groupId ? all.filter((s) => s.group_id === groupId) : all
    return scoped.slice().sort((a, b) => sessionSortKey(b) - sessionSortKey(a))
  }, [sessions, groupId])

  const selectedSession = useMemo(
    () => (sessions ?? []).find((s) => s.id === sessionId),
    [sessions, sessionId],
  )

  // X-DP-02 (2026-12-04): attendance is a fact about a class that ran. The
  // backend refuses a later calendar day; the screen says so before the save,
  // so a future register can never be filled in and then rejected. "Today" is
  // allowed even later in the day — the register is taken while the class runs.
  const futureSession = selectedSession ? isFutureSession(selectedSession) : false

  // PILOT-HARDENING-F4 — preselect the EXACT session a lesson handoff meant.
  // A link carries the lesson's own context: group, its local calendar day and
  // its local start time. The session list is matched on all three (a session
  // is on the same group, on the same displayed day, starting at the same
  // displayed time — both sides read in local time by their own helpers), and
  // ONLY a single, exact match is auto-selected. Zero matches, several
  // matches, or missing context are all left to the operator: never a guess.
  const preselectTarget = useMemo(() => {
    if (!sessions || sessionId) return null
    if (!groupId || !lessonDate || !lessonTime) return null
    const matches = sessions.filter(
      (s) => s.group_id === groupId
        && sessionDay(s) === lessonDate
        && sessionTime(s.starts_at) === lessonTime,
    )
    return matches.length === 1 ? matches[0] : null
  }, [sessions, sessionId, groupId, lessonDate, lessonTime])

  // One shot, exactly like the `?session_id=` derivation above: when the safe
  // target exists, put its id in the URL (route is state) and consume the
  // date/time hints so a later manual change is never re-fought by the link.
  useEffect(() => {
    if (!preselectTarget) return
    const next = new URLSearchParams(params)
    next.set('session_id', preselectTarget.id)
    next.delete('date')
    next.delete('time')
    setParams(next, { replace: true })
  }, [preselectTarget, params, setParams])

  const roster = useMemo<RosterRow[]>(() => {
    if (!enrollments) return []
    return enrollments
      .map((enrollment) => ({
        enrollment,
        studentLabel: enrollment.student_id
          ? (studentMap.get(enrollment.student_id) ?? EM_DASH)
          : EM_DASH,
        recordable: enrollment.status === RECORDABLE_STATUS,
        record: records.get(enrollment.id),
      }))
      .sort((a, b) => a.studentLabel.localeCompare(b.studentLabel))
  }, [enrollments, studentMap, records])

  // --- Existing attendance for the selected session -------------------------
  // Read per enrollment because that is the only shape the API offers: there is
  // no `GET /sessions/{id}/attendance`, and inventing one is a backend act this
  // one does not carry. The fan-out is now bounded by the GROUP ROSTER rather
  // than by the tenant, which is what makes it operationally safe.
  const rosterKey = useMemo(
    () => (enrollments ?? []).map((e) => e.id).join(','),
    [enrollments],
  )

  useEffect(() => {
    if (!sessionId || !enrollments || enrollments.length === 0) {
      setRecords(new Map())
      setDrafts({})
      setSavedIds(new Set())
      return
    }
    let cancelled = false
    const load = async () => {
      setRecordsLoading(true)
      setRecordsError(null)
      setSaveError(null)
      setNotice(null)
      const results = await Promise.all(
        enrollments.map(async (enr) => {
          const r = await api.get<AttendanceRecord[]>(`/api/v1/enrollments/${enr.id}/attendance`)
          const rows = r.ok && Array.isArray(r.data) ? r.data : []
          return {
            id: enr.id,
            ok: r.ok,
            message: r.error?.message,
            match: rows.find((rec) => rec.session_id === sessionId),
          }
        }),
      )
      if (cancelled) return
      setRecordsLoading(false)
      const failed = results.filter((r) => !r.ok)
      if (failed.length > 0) {
        // Naming the count matters: a partially-read register must not look
        // like an empty one, or the operator re-records rows that already exist
        // and the atomic save refuses the whole thing.
        setRecordsError(
          `Recorded attendance could not be read for ${failed.length} of ${results.length} students ` +
          `(${failed[0].message ?? 'request failed'}). Rows may appear unrecorded when they are not.`,
        )
      }
      const found = new Map<string, AttendanceRecord>()
      const saved = new Set<string>()
      const nextDrafts: Record<string, AttendanceStatusValue> = {}
      for (const result of results) {
        if (result.match) {
          found.set(result.id, result.match)
          saved.add(result.id)
          nextDrafts[result.id] = result.match.status as AttendanceStatusValue
        } else {
          // Present is the default because it is the common case for a class
          // that ran; it is a starting point the operator changes, not a claim.
          nextDrafts[result.id] = 'present'
        }
      }
      setRecords(found)
      setSavedIds(saved)
      setDrafts(nextDrafts)
    }
    void load()
    return () => { cancelled = true }
  }, [sessionId, rosterKey, enrollments])

  // --- Derived context ------------------------------------------------------
  const selectedGroup = (groups ?? []).find((g) => g.id === groupId)
  const subject = selectedGroup?.subject_id ? (subjectMap.get(selectedGroup.subject_id) ?? EM_DASH) : EM_DASH
  const program = selectedGroup?.program_id ? (programMap.get(selectedGroup.program_id) ?? EM_DASH) : EM_DASH
  const level = selectedGroup?.level_id ? (levelMap.get(selectedGroup.level_id) ?? EM_DASH) : EM_DASH
  const groupLabel = selectedGroup ? codeName(selectedGroup.code, selectedGroup.name) : EM_DASH

  /** The teachers currently assigned to this group. A closed interval is
   *  history, not staffing, so only open or still-current ones are shown. */
  const currentTeachers = useMemo(() => {
    const today = new Date()
    const todayIso = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`
    return assignments
      .filter((a) => !a.effective_to || a.effective_to >= todayIso)
      .map((a) => {
        const name = teacherMap.get(a.teacher_id)
        return name ? `${name} (${teacherRoleLabel(a.role)})` : null
      })
      .filter((label): label is string => label !== null)
  }, [assignments, teacherMap])

  const pending = roster.filter((row) => row.recordable && !savedIds.has(row.enrollment.id))
  const pendingCount = pending.length

  const summary = useMemo(() => {
    const counts: Record<AttendanceStatusValue, number> = { present: 0, late: 0, absent: 0, excused: 0 }
    for (const row of roster) {
      const status = drafts[row.enrollment.id]
      if (status && status in counts) counts[status] += 1
    }
    return counts
  }, [roster, drafts])

  // Losing a taken register to a stray navigation means taking it again from
  // memory. The guard is only armed while something is genuinely unsaved.
  useEffect(() => {
    if (pendingCount === 0) return
    const handler = (e: BeforeUnloadEvent) => {
      e.preventDefault()
      e.returnValue = ''
    }
    window.addEventListener('beforeunload', handler)
    return () => window.removeEventListener('beforeunload', handler)
  }, [pendingCount])

  // --- Actions --------------------------------------------------------------
  const setParam = (key: string, value: string, clear: string[] = []) => {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    for (const k of clear) next.delete(k)
    setParams(next, { replace: true })
    setSaveError(null)
    setNotice(null)
  }

  // The lesson-handoff hints (`date`/`time`) describe ONE lesson in ONE group.
  // As soon as the operator deliberately changes the group or the session,
  // that context is stale: clear the hints so they can never re-fire against a
  // choice the operator made with different context in mind.
  const selectGroup = (value: string) =>
    setParam('group_id', value, ['session_id', 'date', 'time'])

  const selectSession = (value: string) => {
    const next = new URLSearchParams(params)
    if (value) next.set('session_id', value)
    else next.delete('session_id')
    next.delete('date')
    next.delete('time')
    // Arriving by link with only a session, the group is whatever that session
    // belongs to. Deriving it from the session's OWN `group_id` is reading the
    // session, not bridging lesson to session — the join ADR-032 §9 forbids is
    // `learning_sessions.lesson`, which nothing here touches.
    const session = (sessions ?? []).find((s) => s.id === value)
    if (session?.group_id) next.set('group_id', session.group_id)
    setParams(next, { replace: true })
    setSaveError(null)
    setNotice(null)
  }

  // A session in the URL fixes the group, so a link that carries only
  // `?session_id=` still lands on a complete register.
  useEffect(() => {
    if (!sessionId || groupId) return
    const session = (sessions ?? []).find((s) => s.id === sessionId)
    if (!session?.group_id) return
    const next = new URLSearchParams(params)
    next.set('group_id', session.group_id)
    setParams(next, { replace: true })
  }, [sessionId, groupId, sessions, params, setParams])

  const setDraft = (enrollmentId: string, status: AttendanceStatusValue) => {
    setDrafts((prev) => ({ ...prev, [enrollmentId]: status }))
    setNotice(null)
  }

  const markAll = (status: AttendanceStatusValue) => {
    setDrafts((prev) => {
      const next = { ...prev }
      for (const row of pending) next[row.enrollment.id] = status
      return next
    })
    setNotice(null)
  }

  const save = async () => {
    if (!sessionId) {
      setSaveError('Choose a learning session before saving the register.')
      return
    }
    if (selectedSession && isFutureSession(selectedSession)) {
      setSaveError(
        'Attendance cannot be recorded for a session in the future. Choose today’s session or an earlier one.',
      )
      return
    }
    if (pendingCount === 0) {
      setNotice('Nothing to save — every recordable row on this register is already recorded.')
      return
    }
    setBusy(true)
    setSaveError(null)
    setNotice(null)
    // ONE call for the whole register (ACT-12). The backend commits it in a
    // single unit of work, so the outcome is binary and there is no partial
    // register to reconcile afterwards.
    const r = await api.post<AttendanceRecord[]>(`/api/v1/sessions/${sessionId}/attendance`, {
      entries: pending.map((row) => ({
        enrollment_id: row.enrollment.id,
        status: drafts[row.enrollment.id] ?? 'present',
      })),
    })
    setBusy(false)
    if (!r.ok) {
      setSaveError(
        `Attendance was not saved: ${r.error?.message ?? 'the register was rejected'}. ` +
        'Nothing was recorded — every row is still editable, so correct the register and save again.',
      )
      return
    }
    const written = Array.isArray(r.data) ? r.data : []
    setRecords((prev) => {
      const next = new Map(prev)
      for (const rec of written) next.set(rec.enrollment_id, rec)
      return next
    })
    setSavedIds((prev) => {
      const next = new Set(prev)
      for (const rec of written) next.add(rec.enrollment_id)
      return next
    })
    setNotice(
      `Register saved — ${written.length} student${written.length === 1 ? '' : 's'} recorded for this session.`,
    )
  }

  // --- Rendering ------------------------------------------------------------
  if (!canView) {
    return (
      <EmptyState
        title="No access"
        hint={permissionDenied('attendance.view', { contact: true })}
      />
    )
  }

  if (sessions === null || groups === null) {
    return <LoadingState label="Loading the attendance register…" />
  }

  if (coreError) {
    return <ErrorState message={`Could not load the attendance register: ${coreError}`} />
  }

  const sessionMissing = Boolean(sessionId) && selectedSession === undefined

  const renderStatusControl = (row: RosterRow) => {
    const recorded = row.record
    if (recorded) {
      return (
        <>
          <StatusBadge status={String(recorded.status).toUpperCase()} />{' '}
          <span className="text-muted register-locked">recorded</span>
        </>
      )
    }
    if (!row.recordable) {
      return (
        <span className="text-muted register-locked">
          Enrollment is {attendanceStatusLabel(row.enrollment.status ?? '') || (row.enrollment.status ?? 'not active')} — not recordable
        </span>
      )
    }
    const current = drafts[row.enrollment.id] ?? 'present'
    return (
      <div className="status-toggle" role="group" aria-label={`Status for ${row.studentLabel}`}>
        {ATTENDANCE_STATUSES.map((option) => (
          <button
            key={option.value}
            type="button"
            className={`status-toggle-btn${current === option.value ? ' is-active' : ''}`}
            aria-pressed={current === option.value}
            disabled={!canRecord || futureSession}
            onClick={() => setDraft(row.enrollment.id, option.value)}
          >
            {option.label}
          </button>
        ))}
      </div>
    )
  }

  return (
    <div>
      <div className="schedule-bar">
        <div>
          <h1>Attendance</h1>
          <p className="schedule-week-range">
            {selectedSession ? sessionLabel(selectedSession) : 'Choose a session to take the register'}
          </p>
        </div>
        <div className="schedule-week-nav">
          {canGroups && groupId ? (
            <Link className="btn btn-secondary" to={`/groups/${groupId}`}>Open group</Link>
          ) : null}
          {canCreateSession ? (
            // PILOT-HARDENING-F3 — the group already on screen travels with the
            // link, so creating a session from a group context does not ask for
            // that group a second time. With no group selected the link is
            // unchanged: a globally-created session is not handed a group it
            // never had.
            <Link
              className="btn btn-secondary"
              to={groupId ? `/attendance/sessions/new?group_id=${groupId}` : '/attendance/sessions/new'}
            >
              New session
            </Link>
          ) : null}
        </div>
      </div>

      {saveError ? <ErrorState message={saveError} /> : null}
      {notice ? <div className="alert alert-success" role="status">{notice}</div> : null}

      <div className="schedule-controls">
        <div className="schedule-filters">
          {canGroups ? (
            <div className="schedule-field">
              <label className="label" htmlFor="aw-group">Group</label>
              <select
                id="aw-group"
                className="select"
                aria-label="Group"
                value={groupId}
                onChange={(e) => selectGroup(e.target.value)}
              >
                <option value="">All groups</option>
                {(groups ?? []).map((g) => (
                  <option key={g.id} value={g.id}>{codeName(g.code, g.name)}</option>
                ))}
              </select>
            </div>
          ) : null}
          <div className="schedule-field">
            <label className="label" htmlFor="aw-session">Learning session</label>
            <select
              id="aw-session"
              className="select"
              aria-label="Learning session"
              value={sessionId}
              onChange={(e) => selectSession(e.target.value)}
            >
              <option value="">Select session</option>
              {sessionsForGroup.map((s) => (
                // Never `s.id.slice(...)`: a session is named by when it ran.
                <option key={s.id} value={s.id}>{sessionLabel(s)}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {groupId && sessionsForGroup.length === 0 ? (
        <EmptyState
          title="This group has no learning session"
          hint={
            canCreateSession
              ? 'Attendance is recorded against a session. Create one to take the register.'
              : 'Attendance is recorded against a session, and this group has none yet.'
          }
        />
      ) : null}

      {sessionMissing ? (
        <ErrorState
          message={
            'That learning session is not in the most recent 100 sessions, so its register cannot be opened from a link. ' +
            'Choose the session from the list instead.'
          }
        />
      ) : null}

      {selectedSession ? (
        <div className="card register-context">
          <div className="detail-grid">
            <div className="detail-item">
              <div className="detail-label">Session</div>
              <div className="detail-value">
                {sessionTimeRange(selectedSession) || EM_DASH}
                {sessionDuration(selectedSession) ? ` · ${sessionDuration(selectedSession)}` : ''}
              </div>
            </div>
            <div className="detail-item">
              <div className="detail-label">Group</div>
              <div className="detail-value">
                {canGroups && selectedGroup
                  ? <Link to={`/groups/${selectedGroup.id}`}>{groupLabel}</Link>
                  : groupLabel}
              </div>
            </div>
            <div className="detail-item">
              <div className="detail-label">Academic context</div>
              <div className="detail-value">{[subject, program, level].join(' · ')}</div>
            </div>
            <div className="detail-item">
              <div className="detail-label">Teacher</div>
              <div className="detail-value">
                {currentTeachers.length > 0 ? currentTeachers.join(', ') : EM_DASH}
              </div>
            </div>
            <div className="detail-item">
              {/* The room IS authoritative for a session — `learning_sessions`
                  owns the column. This is the one place attendance may show it;
                  a LESSON has no room, and ADR-032 §9 forbids borrowing this
                  one across that boundary. */}
              <div className="detail-label">Room</div>
              <div className="detail-value">{selectedSession.room || EM_DASH}</div>
            </div>
          </div>
        </div>
      ) : null}

      {selectedSession && !canEnrollments ? (
        <EmptyState
          title="The roster is not available to you"
          hint={`${permissionDenied('enrollments.view')} Attendance is recorded per enrollment, so the register cannot be built without it.`}
        />
      ) : null}

      {selectedSession && canEnrollments ? (
        <div className="card register">
          {futureSession ? (
            <div className="alert alert-warning" role="note">
              This session is in the future. Attendance records a class that ran, so this
              register becomes editable on the session day.
            </div>
          ) : null}
          {enrollmentsError ? <ErrorState message={enrollmentsError} /> : null}
          {recordsError ? <ErrorState message={recordsError} /> : null}

          {enrollments === null ? (
            <LoadingState label="Loading the roster…" />
          ) : roster.length === 0 ? (
            <EmptyState
              title="No students are enrolled in this group"
              hint="Attendance is recorded per enrollment, so an empty group has no register."
            />
          ) : (
            <>
              <div className="register-head">
                <div className="register-counts">
                  <span className="register-total">{roster.length} students</span>
                  <span className="badge badge-success">{summary.present} Present</span>
                  <span className="badge badge-danger">{summary.absent} Absent</span>
                  <span className="badge badge-warning">{summary.late} Late</span>
                  <span className="badge badge-neutral">{summary.excused} Excused</span>
                </div>
                {canRecord && !futureSession && pendingCount > 0 ? (
                  <div className="register-bulk">
                    <span className="text-muted">Mark all remaining</span>
                    {ATTENDANCE_STATUSES.map((option) => (
                      <button
                        key={option.value}
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => markAll(option.value)}
                      >
                        {option.label}
                      </button>
                    ))}
                  </div>
                ) : null}
              </div>

              {recordsLoading ? <LoadingState label="Reading what is already recorded…" /> : null}

              <table className="table register-table">
                <thead>
                  <tr><th>Student</th><th>Enrollment</th><th>Status</th></tr>
                </thead>
                <tbody>
                  {roster.map((row) => (
                    <tr key={row.enrollment.id}>
                      <td>
                        {canStudents && row.enrollment.student_id && row.studentLabel !== EM_DASH
                          ? <Link to={`/students/${row.enrollment.student_id}`}>{row.studentLabel}</Link>
                          : row.studentLabel}
                      </td>
                      <td className="text-muted">
                        {[row.enrollment.level_code, row.enrollment.level_name].filter(Boolean).join(' · ') || EM_DASH}
                      </td>
                      <td>{renderStatusControl(row)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <div className="register-actions">
                {canRecord ? (
                  <>
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={() => void save()}
                      disabled={busy || pendingCount === 0 || recordsLoading || futureSession}
                    >
                      {busy ? 'Saving…' : 'Save register'}
                    </button>
                    <span className="text-muted">
                      {futureSession
                        ? 'Read-only until the session day.'
                        : pendingCount === 0
                          ? 'Every recordable row is already recorded.'
                          : `${pendingCount} unsaved ${pendingCount === 1 ? 'row' : 'rows'} — saved together, or not at all.`}
                    </span>
                  </>
                ) : (
                  <span className="text-muted">
                    You can read this register. {permissionDenied('attendance.record')}
                  </span>
                )}
              </div>
            </>
          )}
        </div>
      ) : null}

      {!sessionId && !sessionMissing ? (
        <EmptyState
          title="Choose a learning session"
          hint="Attendance is anchored to a session, so pick the session whose register you are taking. Selecting a group first narrows the list."
        />
      ) : null}
    </div>
  )
}
