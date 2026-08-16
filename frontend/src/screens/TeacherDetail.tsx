import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type Teacher } from '../api/client'
import { DetailItem, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Teacher detail + lifecycle (is_active only — the certified RT lifecycle;
// NO delete UI). Deactivation asks for confirmation; backend errors
// (400/403/409) surface as visible failure states.

export default function TeacherDetail() {
  const { teacherId } = useParams<{ teacherId: string }>()
  const { user } = useAuth()
  const canUpdate = user?.permissions?.includes('teachers.update') ?? false
  const [teacher, setTeacher] = useState<Teacher | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const load = async () => {
    if (!teacherId) return
    setError(null)
    const r = await api.getTeacher(teacherId)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Teacher not found')
      return
    }
    setTeacher(r.data)
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [teacherId])

  const setActive = async (isActive: boolean) => {
    if (!teacherId) return
    if (!isActive && !window.confirm('Deactivate this teacher? The teacher record remains and can be reactivated (no deletion occurs).')) {
      return
    }
    setBusy(true); setError(null); setNotice(null)
    const r = await api.updateTeacher(teacherId, { is_active: isActive })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Lifecycle update failed')
      return
    }
    setNotice(isActive ? 'Teacher reactivated' : 'Teacher deactivated')
    await load()
  }

  if (error) return <ErrorState message={error} />
  if (!teacher) return <LoadingState label="Loading teacher…" />

  return (
    <div>
      <Link to="/teachers">← Teachers</Link>
      <div className="toolbar" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 8 }}>
        <h1 style={{ margin: 0 }}>{teacher.first_name} {teacher.last_name}</h1>
        {canUpdate ? (
          <div style={{ display: 'flex', gap: 8 }}>
            <Link className="btn btn-secondary" to={`/teachers/${teacher.id}/edit`}>Edit</Link>
            {teacher.is_active ? (
              <button className="btn btn-secondary" disabled={busy} onClick={() => void setActive(false)}>
                {busy ? 'Working…' : 'Deactivate'}
              </button>
            ) : (
              <button className="btn btn-primary" disabled={busy} onClick={() => void setActive(true)}>
                {busy ? 'Working…' : 'Reactivate'}
              </button>
            )}
          </div>
        ) : null}
      </div>
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      <div className="card">
        <div className="detail-grid">
          <DetailItem label="Employee code" value={teacher.employee_code} />
          <DetailItem label="Status" value={<StatusBadge status={teacher.is_active ? 'ACTIVE' : 'INACTIVE'} />} />
          <DetailItem label="Email" value={teacher.email} />
          <DetailItem label="Phone" value={teacher.phone} />
          <DetailItem label="Specialization" value={teacher.specialization} />
          <DetailItem label="Qualification" value={teacher.qualification} />
          <DetailItem label="Hire date" value={teacher.hire_date} />
          <DetailItem label="Salary" value={teacher.salary == null ? '—' : String(teacher.salary)} />
        </div>
      </div>
    </div>
  )
}
