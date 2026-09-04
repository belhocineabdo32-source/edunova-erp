import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type AcademicYear, type AcademicYearPayload } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// Academic Year create/edit form — mirrors the certified
// AcademicYearCreate/AcademicYearUpdate contracts (extra=forbid):
// name/start_date/end_date required on create; is_current optional
// (the backend's current-switch demotes the previous current).
// status lifecycle edge is NOT edited here (backend-owned).

export default function AcademicYearForm() {
  const { yearId } = useParams<{ yearId: string }>()
  const isEdit = yearId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()

  const requiredPermission = isEdit ? 'academic_years.update' : 'academic_years.create'
  const canAct = user?.permissions?.includes(requiredPermission) ?? false

  const [name, setName] = useState('')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [isCurrent, setIsCurrent] = useState(false)
  const [initial, setInitial] = useState<AcademicYear | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!isEdit || !yearId) return
    const load = async () => {
      setError(null)
      const r = await api.getAcademicYear(yearId)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Academic year not found')
        return
      }
      setInitial(r.data)
      setName(r.data.name ?? '')
      setStartDate(r.data.start_date ?? '')
      setEndDate(r.data.end_date ?? '')
      setIsCurrent(r.data.is_current ?? false)
    }
    void load()
  }, [isEdit, yearId])

  if (!canAct) {
    return <EmptyState title="No access" hint={permissionDenied(requiredPermission, { contact: true })} />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!name.trim() || !startDate || !endDate) {
      setError('Name, start date and end date are required.')
      return
    }
    if (startDate > endDate) {
      setError('Start date cannot be after end date.')
      return
    }
    const payload: AcademicYearPayload = { name: name.trim(), start_date: startDate, end_date: endDate, is_current: isCurrent }
    setBusy(true)
    const r = isEdit
      ? await api.updateAcademicYear(yearId, payload)
      : await api.createAcademicYear(payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isEdit ? 'Failed to save academic year' : 'Failed to create academic year'))
      return
    }
    navigate('/academic-years', { replace: true })
  }

  if (isEdit && !initial && !error) return <LoadingState label="Loading academic year…" />

  return (
    <div>
      <Link to="/academic-years">← Academic Years</Link>
      <h1 style={{ marginTop: 8 }}>{isEdit ? 'Edit academic year' : 'Add academic year'}</h1>
      {error ? <ErrorState message={error} /> : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="name">Name</label>
            <input id="name" className="input" style={{ width: '100%' }} maxLength={50} value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="start_date">Start date</label>
            <input id="start_date" className="input" style={{ width: '100%' }} type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="end_date">End date</label>
            <input id="end_date" className="input" style={{ width: '100%' }} type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="is_current">Current year</label>
            <input id="is_current" type="checkbox" checked={isCurrent} onChange={(e) => setIsCurrent(e.target.checked)} />
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Saving…' : isEdit ? 'Save year' : 'Create year'}
          </button>
          <Link className="btn btn-secondary" to="/academic-years">Cancel</Link>
        </div>
      </form>
    </div>
  )
}
