import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, type LearningSession, type ReferenceItem, type SessionPayload } from '../api/client'
import { EmptyState, ErrorState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// Operational exposure — Learning session creation form.
// Mirrors the certified LearningSessionCreate contract (extra=forbid):
// group_id + starts_at + duration_minutes(gt 0) required;
// room/lesson/homework/notes optional. No tenant_id ever sent.

export default function SessionForm() {
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const { user } = useAuth()

  const canCreate = user?.permissions?.includes('attendance.create') ?? false
  const canLoadGroups = user?.permissions?.includes('groups.view') ?? false

  // PILOT-HARDENING-F3 — the group a session is being created FROM.
  //
  // A session belongs to exactly one group, so an operator who reaches this
  // form from a group already knows the answer; making them find it again in a
  // selector is the re-selection F3 removes. The carried id is an INITIAL
  // VALUE and nothing more:
  //
  //   * the selector stays the same selector, still changeable — the operator
  //     is never locked into a group they arrived with;
  //   * an explicit change always wins, because the carried id is only ever
  //     read into state once, at mount;
  //   * arriving with NO group (the global header action) preselects nothing,
  //     so a globally-created session is never handed a group it did not ask
  //     for.
  //
  // No lesson is involved and no session is inferred: `group_id` is a field
  // this form already required, so carrying it is context, not a new relation.
  const contextGroupId = params.get('group_id') ?? ''

  const [groups, setGroups] = useState<ReferenceItem[] | null>(null)
  const [groupId, setGroupId] = useState(contextGroupId)
  const [startsAt, setStartsAt] = useState('')
  const [duration, setDuration] = useState('90')
  const [room, setRoom] = useState('')
  const [lesson, setLesson] = useState('')
  const [homework, setHomework] = useState('')
  const [notes, setNotes] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!canLoadGroups) return
    const load = async () => {
      const g = await api.get<ReferenceItem[]>('/api/v1/groups')
      if (g.ok) {
        const list = g.data ?? []
        setGroups(list)
        // A carried group this operator is NOT offered would otherwise sit in
        // state invisible in the selector and still be submitted — a group
        // chosen by nobody. Drop it back to the honest "Select group".
        // Guarded on the value still being the carried one, so an operator who
        // has already picked a different group is never overridden.
        setGroupId((current) =>
          current === contextGroupId && !list.some((item) => item.id === contextGroupId)
            ? ''
            : current,
        )
      }
    }
    void load()
  }, [canLoadGroups, contextGroupId])

  if (!canCreate) {
    return <EmptyState title="No access" hint={permissionDenied('attendance.create', { contact: true })} />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    const minutes = Number(duration)
    if (!groupId || startsAt.trim() === '') {
      setError('Group and start time are required.')
      return
    }
    if (!Number.isInteger(minutes) || minutes < 1) {
      setError('Duration must be a positive whole number of minutes.')
      return
    }
    const payload: SessionPayload = {
      group_id: groupId,
      starts_at: new Date(startsAt).toISOString(),
      duration_minutes: minutes,
      room: room.trim() === '' ? null : room.trim(),
      lesson: lesson.trim() === '' ? null : lesson.trim(),
      homework: homework.trim() === '' ? null : homework.trim(),
      notes: notes.trim() === '' ? null : notes.trim(),
    }
    setBusy(true)
    const r = await api.post<LearningSession>('/api/v1/sessions', payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Failed to create session')
      return
    }
    // PILOT-HARDENING-F3 — open the register for the session just created.
    //
    // The POST response is the authority on what exists: `LearningSessionResponse`
    // extends the create contract, so it carries BOTH the new `id` and the
    // `group_id` that holds it. Both are read from there rather than from form
    // state, because what the server recorded is what the workspace must show.
    //
    // `session_id` is explicit, so the workspace selects this session outright.
    // Nothing is searched for and nothing is guessed: the alternative was
    // arriving at an empty workspace and making the operator find, in a
    // selector, the very session they had just created. The session API
    // contract is untouched — this is navigation, not a second lookup.
    const created = r.data
    const query = new URLSearchParams({
      group_id: created.group_id,
      session_id: created.id,
    })
    navigate(`/attendance/workspace?${query.toString()}`, { replace: true })
  }

  return (
    <div>
      <Link to="/attendance/workspace">← Attendance</Link>
      <h1 style={{ marginTop: 8 }}>New learning session</h1>
      {error ? <ErrorState message={error} /> : null}
      {!canLoadGroups ? (
        <div className="alert alert-info" role="note">
          {permissionDenied('groups.view')} A session is held by a group, so the
          list cannot be offered without it.
        </div>
      ) : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="group_id">Group</label>
            <select id="group_id" className="select" style={{ width: '100%' }} value={groupId} onChange={(e) => setGroupId(e.target.value)}>
              <option value="">Select group</option>
              {(groups ?? []).map((g) => (
                <option key={g.id} value={g.id}>{g.code} · {g.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="starts_at">Starts at</label>
            <input id="starts_at" className="input" style={{ width: '100%' }} type="datetime-local" value={startsAt} onChange={(e) => setStartsAt(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="duration">Duration (minutes)</label>
            <input id="duration" className="input" style={{ width: '100%' }} type="number" min={1} value={duration} onChange={(e) => setDuration(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="room">Room</label>
            <input id="room" className="input" style={{ width: '100%' }} maxLength={100} value={room} onChange={(e) => setRoom(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="lesson">Lesson</label>
            <input id="lesson" className="input" style={{ width: '100%' }} maxLength={255} value={lesson} onChange={(e) => setLesson(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="homework">Homework</label>
            <input id="homework" className="input" style={{ width: '100%' }} maxLength={500} value={homework} onChange={(e) => setHomework(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="notes">Notes</label>
            <input id="notes" className="input" style={{ width: '100%' }} maxLength={1000} value={notes} onChange={(e) => setNotes(e.target.value)} />
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy || !canLoadGroups}>
            {busy ? 'Saving…' : 'Create session'}
          </button>
          <Link className="btn btn-secondary" to="/attendance/workspace">Cancel</Link>
        </div>
      </form>
    </div>
  )
}
