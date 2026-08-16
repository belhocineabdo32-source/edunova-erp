import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type AdmissionRequest, type Enrollment } from '../api/client'
import { DetailItem, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Admission detail — certified surface. Lifecycle:
// NEW → ENROLLED (terminal; POST /{id}/enroll referencing an EXISTING
// enrollment row created through the Enrollment BC's own surface) or
// CANCELLED (terminal; POST /{id}/cancel — NO body). Notes are add-only
// (POST /{id}/notes, content 1–2000).

export default function AdmissionDetail() {
  const { admissionId } = useParams<{ admissionId: string }>()
  const { user } = useAuth()
  const canCancel = user?.permissions?.includes('admission.cancel') ?? false
  const canEnroll = user?.permissions?.includes('admission.enroll') ?? false
  const canNote = user?.permissions?.includes('admission.create') ?? false
  const [admission, setAdmission] = useState<AdmissionRequest | null>(null)
  const [enrollments, setEnrollments] = useState<Enrollment[]>([])
  const [enrollmentId, setEnrollmentId] = useState('')
  const [note, setNote] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const load = async () => {
    if (!admissionId) return
    setError(null)
    const r = await api.getAdmission(admissionId)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Admission not found')
      return
    }
    setAdmission(r.data)
    if (r.data.student_id) {
      const e = await api.get<Enrollment[]>('/api/v1/enrollments', { student_id: r.data.student_id })
      if (e.ok) setEnrollments(e.data ?? [])
    }
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [admissionId])

  const cancel = async () => {
    if (!admissionId) return
    if (!window.confirm('Cancel this admission? This closes the record permanently.')) return
    setBusy(true); setError(null); setNotice(null)
    const r = await api.cancelAdmission(admissionId)
    setBusy(false)
    if (!r.ok || !r.data) { setError(r.error?.message ?? 'Cancellation failed'); return }
    setNotice('Admission cancelled')
    await load()
  }

  const enroll = async () => {
    if (!admissionId) return
    if (!enrollmentId) { setError('Select an existing enrollment to confirm.'); return }
    if (!window.confirm('Confirm enrollment for this admission? This moves the admission to ENROLLED (final).')) return
    setBusy(true); setError(null); setNotice(null)
    const r = await api.confirmAdmissionEnrollment(admissionId, enrollmentId, admission?.student_id)
    setBusy(false)
    if (!r.ok || !r.data) { setError(r.error?.message ?? 'Enrollment confirmation failed'); return }
    setNotice('Admission enrolled (final)')
    await load()
  }

  const addNote = async () => {
    if (!admissionId) return
    if (!note.trim()) { setError('Note cannot be empty.'); return }
    setBusy(true); setError(null); setNotice(null)
    const r = await api.addAdmissionNote(admissionId, note.trim())
    setBusy(false)
    if (!r.ok || !r.data) { setError(r.error?.message ?? 'Failed to add note'); return }
    setNote(''); setNotice('Note added')
  }

  if (error) return <ErrorState message={error} />
  if (!admission) return <LoadingState label="Loading admission…" />

  return (
    <div>
      <Link to="/admissions">← Admissions</Link>
      <h1 style={{ marginTop: 8 }}>{admission.first_name} {admission.last_name}</h1>
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      <div className="card">
        <div className="detail-grid">
          <DetailItem label="Status" value={<StatusBadge status={admission.status} />} />
          <DetailItem label="Program" value={admission.program_id} />
          <DetailItem label="Level" value={admission.level_id} />
          <DetailItem label="Email" value={admission.email} />
          <DetailItem label="Phone" value={admission.phone} />
          <DetailItem label="Guardian" value={admission.guardian_name} />
          <DetailItem label="Guardian phone" value={admission.guardian_phone} />
          <DetailItem label="Created" value={admission.created_at ? new Date(admission.created_at).toLocaleString() : '—'} />
          <DetailItem
            label="Student"
            value={admission.student_id ? <Link to={`/students/${admission.student_id}`}>View student</Link> : '—'}
          />
        </div>
      </div>
      {admission.status === 'NEW' ? (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Lifecycle</h3>
          {canEnroll ? (
            <div className="toolbar" style={{ padding: 0 }}>
              <select className="select" aria-label="Enrollment" value={enrollmentId} onChange={(e) => setEnrollmentId(e.target.value)}>
                <option value="">Select existing enrollment…</option>
                {enrollments.map((en) => (
                  <option key={en.id} value={en.id}>{en.id.slice(0, 8)} · {en.status}</option>
                ))}
              </select>
              <button className="btn btn-primary" disabled={busy || !enrollmentId} onClick={enroll}>Enroll (final)</button>
            </div>
          ) : null}
          {canCancel ? (
            <button className="btn btn-secondary" style={{ marginTop: 8 }} disabled={busy} onClick={cancel}>Cancel admission</button>
          ) : null}
          {admission.student_id && enrollments.length === 0 ? (
            <p className="text-muted" role="note">
              No enrollments exist for this student yet — create one from the student page before confirming enrollment.
            </p>
          ) : null}
        </div>
      ) : null}
      {canNote ? (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Add note</h3>
          <div className="field">
            <label className="label" htmlFor="note">Note (max 2000)</label>
            <textarea id="note" className="input" style={{ width: '100%' }} rows={3} maxLength={2000} value={note} onChange={(e) => setNote(e.target.value)} />
            <button className="btn btn-secondary" style={{ marginTop: 8 }} disabled={busy || !note.trim()} onClick={addNote}>Add note</button>
          </div>
        </div>
      ) : null}
    </div>
  )
}
