import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type Teacher, type TeacherPayload, type TeacherUpdatePayload } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// Teacher create + edit form.
// Create mirrors the certified TeacherCreate (extra=forbid): first_name,
// last_name, email, phone, password, employee_code, specialization,
// qualification, hire_date, salary. The backend owns user_id/tenant_id/
// is_active — never sent.
// Edit mirrors the certified TeacherUpdate (extra=forbid): field edits
// only — email and password are NOT updatable; is_active is handled by
// the detail screen's lifecycle actions, never by this form.

const EMPTY = {
  first_name: '',
  last_name: '',
  email: '',
  phone: '',
  password: '',
  employee_code: '',
  specialization: '',
  qualification: '',
  hire_date: '',
  salary: '',
}

export default function TeacherForm() {
  const { teacherId } = useParams<{ teacherId: string }>()
  const isEdit = teacherId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()

  const requiredPermission = isEdit ? 'teachers.update' : 'teachers.create'
  const canAct = user?.permissions?.includes(requiredPermission) ?? false

  const [form, setForm] = useState({ ...EMPTY })
  const [initial, setInitial] = useState<Teacher | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!isEdit || !teacherId) return
    const load = async () => {
      setError(null)
      const r = await api.getTeacher(teacherId)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Teacher not found')
        return
      }
      setInitial(r.data)
      const t = r.data
      setForm({
        first_name: t.first_name ?? '',
        last_name: t.last_name ?? '',
        email: t.email ?? '',
        phone: t.phone ?? '',
        password: '',
        employee_code: t.employee_code ?? '',
        specialization: t.specialization ?? '',
        qualification: t.qualification ?? '',
        hire_date: t.hire_date ?? '',
        salary: t.salary == null ? '' : String(t.salary),
      })
    }
    void load()
  }, [isEdit, teacherId])

  if (!canAct) {
    return <EmptyState title="No access" hint={permissionDenied(requiredPermission, { contact: true })} />
  }

  const set = (key: keyof typeof EMPTY) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm((f) => ({ ...f, [key]: e.target.value }))

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    const salaryNumber = form.salary.trim() === '' ? null : Number(form.salary)
    if (!form.first_name.trim() || !form.last_name.trim() || !form.email.trim()) {
      setError('First name, last name and email are required.')
      return
    }
    if (!isEdit && !form.password) {
      setError('Password is required to create a teacher account.')
      return
    }
    if (!form.employee_code.trim()) {
      setError('Employee code is required.')
      return
    }
    if (form.salary.trim() !== '' && (Number.isNaN(salaryNumber) || salaryNumber! < 0)) {
      setError('Salary must be a non-negative number.')
      return
    }
    const empty = (v: string) => (v.trim() === '' ? null : v.trim())
    setBusy(true)
    const r = isEdit
      ? await api.updateTeacher(teacherId, {
          first_name: form.first_name.trim(),
          last_name: form.last_name.trim(),
          phone: empty(form.phone),
          specialization: empty(form.specialization),
          qualification: empty(form.qualification),
          hire_date: empty(form.hire_date),
          salary: salaryNumber,
        } satisfies TeacherUpdatePayload)
      : await api.createTeacher({
          first_name: form.first_name.trim(),
          last_name: form.last_name.trim(),
          email: form.email.trim(),
          phone: empty(form.phone),
          password: form.password,
          employee_code: form.employee_code.trim(),
          specialization: empty(form.specialization),
          qualification: empty(form.qualification),
          hire_date: empty(form.hire_date),
          salary: salaryNumber,
        } satisfies TeacherPayload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isEdit ? 'Failed to save teacher' : 'Failed to create teacher'))
      return
    }
    navigate(isEdit ? `/teachers/${teacherId}` : `/teachers/${r.data.id}`, { replace: true })
  }

  if (isEdit && !initial && !error) return <LoadingState label="Loading teacher…" />

  return (
    <div>
      <Link to={isEdit ? `/teachers/${teacherId}` : '/teachers'}>
        {isEdit ? '← Teacher' : '← Teachers'}
      </Link>
      <h1 style={{ marginTop: 8 }}>{isEdit ? 'Edit teacher' : 'Add teacher'}</h1>
      {error ? <ErrorState message={error} /> : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="first_name">First name</label>
            <input id="first_name" className="input" style={{ width: '100%' }} value={form.first_name} onChange={set('first_name')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="last_name">Last name</label>
            <input id="last_name" className="input" style={{ width: '100%' }} value={form.last_name} onChange={set('last_name')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="email">Email</label>
            <input id="email" className="input" style={{ width: '100%' }} type="email" value={form.email} onChange={set('email')} disabled={isEdit} title={isEdit ? 'Email is not updatable by the certified contract' : undefined} />
          </div>
          <div className="field">
            <label className="label" htmlFor="phone">Phone</label>
            <input id="phone" className="input" style={{ width: '100%' }} value={form.phone} onChange={set('phone')} />
          </div>
          {!isEdit ? (
            <div className="field">
              <label className="label" htmlFor="password">Password</label>
              <input id="password" className="input" style={{ width: '100%' }} type="password" value={form.password} onChange={set('password')} />
            </div>
          ) : null}
          <div className="field">
            <label className="label" htmlFor="employee_code">Employee code</label>
            <input id="employee_code" className="input" style={{ width: '100%' }} value={form.employee_code} onChange={set('employee_code')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="specialization">Specialization</label>
            <input id="specialization" className="input" style={{ width: '100%' }} value={form.specialization} onChange={set('specialization')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="qualification">Qualification</label>
            <input id="qualification" className="input" style={{ width: '100%' }} value={form.qualification} onChange={set('qualification')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="hire_date">Hire date</label>
            <input id="hire_date" className="input" style={{ width: '100%' }} type="date" value={form.hire_date} onChange={set('hire_date')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="salary">Salary</label>
            <input id="salary" className="input" style={{ width: '100%' }} type="number" min={0} step="0.01" value={form.salary} onChange={set('salary')} />
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Saving…' : isEdit ? 'Save teacher' : 'Create teacher'}
          </button>
          <Link className="btn btn-secondary" to={isEdit ? `/teachers/${teacherId}` : '/teachers'}>Cancel</Link>
        </div>
      </form>
    </div>
  )
}
