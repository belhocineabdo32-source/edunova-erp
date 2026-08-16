import { useEffect, useState } from 'react'
import {
  api,
  type LearningSession,
  type AttendanceRecord,
  type Enrollment,
  type AttendanceStatusValue,
  ATTENDANCE_STATUSES,
  attendanceStatusLabel,
} from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { Link } from 'react-router-dom'

// H-3: the backend records attendance only for ACTIVE enrollments
// (enrollments domain rule). The UI surfaces that context instead of
// hiding the failure behind a generic error.
const ACTIVE_ENROLLMENT_HINT =
  'Attendance can only be recorded for an active enrollment. Enrollments in PENDING or other states are rejected by the backend — activate the enrollment before recording.'

export default function Attendance() {
  const { user } = useAuth()
  const [sessions, setSessions] = useState<LearningSession[] | null>(null)
  const [enrollments, setEnrollments] = useState<Enrollment[] | null>(null)
  const [records, setRecords] = useState<AttendanceRecord[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [selectedSession, setSelectedSession] = useState<string>('')
  const [selectedEnrollment, setSelectedEnrollment] = useState<string>('')
  const [status, setStatus] = useState<AttendanceStatusValue>('present')
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)

  const canRecord = user?.permissions?.includes('attendance.record') ?? false
  const canView = user?.permissions?.includes('attendance.view') ?? false
  const canCreateSession = user?.permissions?.includes('attendance.create') ?? false
  const canListEnrollments = user?.permissions?.includes('enrollments.view') ?? false

  useEffect(() => {
    if (!canView) return
    const load = async () => {
      setError(null)
      const [s, e] = await Promise.all([
        api.get<LearningSession[]>('/api/v1/sessions'),
        canListEnrollments ? api.get<Enrollment[]>('/api/v1/enrollments') : Promise.resolve(null),
      ])
      if (!s.ok) { setError(s.error?.message ?? 'Failed to load sessions'); return }
      setSessions(s.data ?? [])
      if (e) {
        if (!e.ok) { setError(e.error?.message ?? 'Failed to load enrollments'); return }
        setEnrollments(e.data ?? [])
      }
    }
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [canView, canListEnrollments])

  const selectedEnrollmentRow = (enrollments ?? []).find((en) => en.id === selectedEnrollment) ?? null
  const isActiveEnrollment = selectedEnrollmentRow?.status === 'ACTIVE'

  const fetchRecords = async (enrollmentId: string) => {
    setError(null)
    const r = await api.get<AttendanceRecord[]>(`/api/v1/enrollments/${enrollmentId}/attendance`)
    if (!r.ok) { setError(r.error?.message ?? 'Failed to load attendance records'); return }
    setRecords(r.data ?? [])
  }

  const record = async () => {
    if (!selectedSession || !selectedEnrollment || !isActiveEnrollment) return
    setBusy(true); setError(null); setNotice(null)
    const r = await api.post<AttendanceRecord>('/api/v1/attendance', {
      session_id: selectedSession,
      enrollment_id: selectedEnrollment,
      status,
    })
    setBusy(false)
    if (!r.ok) { setError(r.error?.message ?? 'Failed to record attendance'); return }
    setNotice('Attendance recorded')
    await fetchRecords(selectedEnrollment)
  }

  if (!canView) return <EmptyState title="No access" hint="You need attendance.view to view attendance." />

  return (
    <div>
      <h1>Attendance</h1>
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      {error ? <ErrorState message={error} /> : null}
      <div className="card" style={{ marginBottom: 16 }}>
        <div className="toolbar" style={{ justifyContent: 'space-between' }}>
          <h3 style={{ margin: 0 }}>Learning sessions</h3>
          {canCreateSession ? (
            <Link className="btn btn-primary" to="/attendance/sessions/new">+ New Session</Link>
          ) : null}
        </div>
        {!sessions ? <LoadingState label="Loading sessions…" /> : sessions.length === 0 ? (
          <EmptyState title="No sessions" />
        ) : (
          <table className="table">
            <thead>
              <tr><th>Session</th><th>Group</th><th>Starts</th><th>Duration</th><th>Room</th></tr>
            </thead>
            <tbody>
              {sessions.map((s) => (
                <tr key={s.id}>
                  <td>{s.id.slice(0, 8)}</td>
                  <td>{s.group_id}</td>
                  <td>{new Date(s.starts_at).toLocaleString()}</td>
                  <td>{s.duration_minutes} min</td>
                  <td>{s.room ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      {canRecord ? (
        <div className="card">
          <h3>Record attendance</h3>
          <div className="alert alert-info" role="note" style={{ marginBottom: 12 }}>
            {ACTIVE_ENROLLMENT_HINT}
          </div>
          <div className="detail-grid">
            <div className="field">
              <label className="label" htmlFor="session">Session</label>
              <select id="session" className="select" style={{ width: '100%' }} value={selectedSession} onChange={(e) => setSelectedSession(e.target.value)}>
                <option value="">Select session</option>
                {(sessions ?? []).map((s) => (
                  <option key={s.id} value={s.id}>{s.id.slice(0, 8)} · {s.group_id}</option>
                ))}
              </select>
            </div>
            {canListEnrollments ? (
              <div className="field">
                <label className="label" htmlFor="enrollment">Enrollment</label>
                <select id="enrollment" className="select" style={{ width: '100%' }} value={selectedEnrollment} onChange={(e) => { setSelectedEnrollment(e.target.value); void fetchRecords(e.target.value) }}>
                  <option value="">Select enrollment</option>
                  {(enrollments ?? []).map((en) => (
                    <option key={en.id} value={en.id}>
                      {en.id.slice(0, 8)} · student {en.student_id.slice(0, 8)} · {en.status}
                    </option>
                  ))}
                </select>
              </div>
            ) : (
              <div className="field">
                <label className="label" htmlFor="enrollment">Enrollment</label>
                <input id="enrollment" className="input" style={{ width: '100%' }} placeholder="enrollment id" value={selectedEnrollment} onChange={(e) => { setSelectedEnrollment(e.target.value); void fetchRecords(e.target.value) }} />
              </div>
            )}
            <div className="field">
              <label className="label" htmlFor="status">Status</label>
              <select id="status" className="select" style={{ width: '100%' }} value={status} onChange={(e) => setStatus(e.target.value as AttendanceStatusValue)}>
                {ATTENDANCE_STATUSES.map((s) => (
                  <option key={s.value} value={s.value}>{s.label}</option>
                ))}
              </select>
            </div>
          </div>
          {selectedEnrollmentRow ? (
            <p style={{ marginTop: 8 }}>
              Acting on enrollment <strong>{selectedEnrollmentRow.id.slice(0, 8)}</strong>{' '}
              (student <strong>{selectedEnrollmentRow.student_id.slice(0, 8)}</strong>,{' '}
              {selectedEnrollmentRow.group_id ? <>group <strong>{selectedEnrollmentRow.group_id.slice(0, 8)}</strong>, </> : null}
              status <StatusBadge status={selectedEnrollmentRow.status ?? 'unknown'} />
              )
              {!isActiveEnrollment ? (
                <span className="text-muted"> — attendance cannot be recorded for this enrollment state.</span>
              ) : null}
            </p>
          ) : null}
          <button
            className="btn btn-primary"
            disabled={busy || !selectedSession || !selectedEnrollment || (canListEnrollments && !isActiveEnrollment)}
            onClick={record}
          >
            {busy ? 'Recording…' : 'Record attendance'}
          </button>
        </div>
      ) : null}
      <h2 style={{ marginTop: 24 }}>Records for enrollment</h2>
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {!selectedEnrollment ? <EmptyState title="Select an enrollment to view its records" /> : records && records.length === 0 ? <EmptyState title="No attendance records yet" /> : (
          <table className="table">
            <thead>
              <tr><th>Enrollment</th><th>Session</th><th>Status</th><th>Recorded</th></tr>
            </thead>
            <tbody>
              {(records ?? []).map((r) => (
                <tr key={r.id}>
                  <td>{r.enrollment_id.slice(0, 8)}</td>
                  <td>{r.session_id.slice(0, 8)}</td>
                  <td><StatusBadge status={attendanceStatusLabel(r.status)} /></td>
                  <td>{r.recorded_at ? new Date(r.recorded_at).toLocaleString() : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
