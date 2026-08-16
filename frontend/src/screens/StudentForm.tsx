import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type Student, type StudentPayload } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Operational CRUD Sprint 1 — Students form (create + edit).
// Uses the certified backend contract (StudentCreate / StudentUpdate,
// app/schemas/student.py — extra=forbid; created students land ACTIVE;
// update accepts the same fields all-optional). The form NEVER sends
// `status` (lifecycle edge is not a field edit) and never supplies
// tenant_id — the backend resolves both server-side.

const EMPTY = {
  student_code: '',
  first_name: '',
  last_name: '',
  gender: 'MALE' as 'MALE' | 'FEMALE',
  birth_date: '',
  email: '',
  phone: '',
  address: '',
  guardian_name: '',
  guardian_phone: '',
  enrollment_date: '',
}

function toPayload(form: typeof EMPTY, isEdit: boolean): StudentPayload {
  const empty = (v: string) => (v.trim() === '' ? null : v.trim())
  const payload: StudentPayload = {
    student_code: form.student_code.trim(),
    first_name: form.first_name.trim(),
    last_name: form.last_name.trim(),
    gender: form.gender,
    birth_date: empty(form.birth_date),
    email: empty(form.email),
    phone: empty(form.phone),
    address: empty(form.address),
    guardian_name: empty(form.guardian_name),
    guardian_phone: empty(form.guardian_phone),
    enrollment_date: isEdit ? undefined : empty(form.enrollment_date),
  }
  // StudentUpdate (extra=forbid) has no enrollment_date — never send it on edit.
  if (isEdit) delete payload.enrollment_date
  return payload
}

export default function StudentForm() {
  const { studentId } = useParams<{ studentId: string }>()
  const isEdit = studentId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()

  const requiredPermission = isEdit ? 'students.update' : 'students.create'
  const canAct = user?.permissions?.includes(requiredPermission) ?? false

  const [form, setForm] = useState({ ...EMPTY })
  const [initial, setInitial] = useState<Student | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)

  useEffect(() => {
    if (!isEdit || !studentId) return
    const load = async () => {
      setError(null)
      const r = await api.get<Student>(`/api/v1/students/${studentId}`)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Student not found')
        return
      }
      setInitial(r.data)
      const s = r.data
      setForm({
        student_code: s.student_code ?? '',
        first_name: s.first_name ?? '',
        last_name: s.last_name ?? '',
        gender: s.gender === 'FEMALE' ? 'FEMALE' : 'MALE',
        birth_date: s.birth_date ?? '',
        email: s.email ?? '',
        phone: s.phone ?? '',
        address: s.address ?? '',
        guardian_name: s.guardian_name ?? '',
        guardian_phone: s.guardian_phone ?? '',
        enrollment_date: s.enrollment_date ?? '',
      })
    }
    void load()
  }, [isEdit, studentId])

  if (!canAct) {
    return (
      <EmptyState
        title="No access"
        hint={`You need ${requiredPermission} to ${isEdit ? 'edit' : 'add'} students.`}
      />
    )
  }

  const set = (key: keyof typeof EMPTY) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm((f) => ({ ...f, [key]: e.target.value }))

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null); setNotice(null)
    if (!form.student_code.trim() || !form.first_name.trim() || !form.last_name.trim()) {
      setError('Code, first name and last name are required.')
      return
    }
    setBusy(true)
    const payload = toPayload(form, isEdit)
    const r = isEdit
      ? await api.put<Student>(`/api/v1/students/${studentId}`, payload)
      : await api.post<Student>('/api/v1/students', payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isEdit ? 'Failed to save student' : 'Failed to create student'))
      return
    }
    if (!isEdit) {
      setNotice(`Student ${r.data.student_code} created`)
      navigate(`/students/${r.data.id}`, { replace: true })
      return
    }
    setNotice('Student saved')
    navigate(`/students/${studentId}`, { replace: true })
  }

  if (isEdit && !initial && !error) return <LoadingState label="Loading student…" />

  return (
    <div>
      <Link to={isEdit ? `/students/${studentId}` : '/students'}>
        {isEdit ? '← Student' : '← Students'}
      </Link>
      <h1 style={{ marginTop: 8 }}>{isEdit ? 'Edit student' : 'Add student'}</h1>
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      {error ? <ErrorState message={error} /> : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="student_code">Code</label>
            <input id="student_code" className="input" style={{ width: '100%' }} maxLength={30} value={form.student_code} onChange={set('student_code')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="first_name">First name</label>
            <input id="first_name" className="input" style={{ width: '100%' }} maxLength={100} value={form.first_name} onChange={set('first_name')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="last_name">Last name</label>
            <input id="last_name" className="input" style={{ width: '100%' }} maxLength={100} value={form.last_name} onChange={set('last_name')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="gender">Gender</label>
            <select id="gender" className="select" style={{ width: '100%' }} value={form.gender} onChange={set('gender')}>
              <option value="MALE">MALE</option>
              <option value="FEMALE">FEMALE</option>
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="birth_date">Birth date</label>
            <input id="birth_date" className="input" style={{ width: '100%' }} type="date" value={form.birth_date} onChange={set('birth_date')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="email">Email</label>
            <input id="email" className="input" style={{ width: '100%' }} type="email" value={form.email} onChange={set('email')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="phone">Phone</label>
            <input id="phone" className="input" style={{ width: '100%' }} maxLength={30} value={form.phone} onChange={set('phone')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="address">Address</label>
            <input id="address" className="input" style={{ width: '100%' }} maxLength={255} value={form.address} onChange={set('address')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="guardian_name">Guardian name</label>
            <input id="guardian_name" className="input" style={{ width: '100%' }} maxLength={150} value={form.guardian_name} onChange={set('guardian_name')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="guardian_phone">Guardian phone</label>
            <input id="guardian_phone" className="input" style={{ width: '100%' }} maxLength={30} value={form.guardian_phone} onChange={set('guardian_phone')} />
          </div>
          {!isEdit ? (
            <div className="field">
              <label className="label" htmlFor="enrollment_date">Enrollment date</label>
              <input id="enrollment_date" className="input" style={{ width: '100%' }} type="date" value={form.enrollment_date} onChange={set('enrollment_date')} />
            </div>
          ) : null}
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Saving…' : isEdit ? 'Save student' : 'Create student'}
          </button>
          <Link className="btn btn-secondary" to={isEdit ? `/students/${studentId}` : '/students'}>
            Cancel
          </Link>
        </div>
      </form>
    </div>
  )
}
