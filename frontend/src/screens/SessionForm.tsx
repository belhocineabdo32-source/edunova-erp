import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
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
  const { user } = useAuth()

  const canCreate = user?.permissions?.includes('attendance.create') ?? false
  const canLoadGroups = user?.permissions?.includes('groups.view') ?? false

  const [groups, setGroups] = useState<ReferenceItem[] | null>(null)
  const [groupId, setGroupId] = useState('')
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
      if (g.ok) setGroups(g.data ?? [])
    }
    void load()
  }, [canLoadGroups])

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
    navigate('/attendance/workspace', { replace: true })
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
