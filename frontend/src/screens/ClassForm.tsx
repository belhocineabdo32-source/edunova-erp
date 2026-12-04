import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type AcademicYear, type ClassItem, type ClassPayload, type ReferenceItem } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'
import { creatableOptions, INACTIVE_MARKER, isRetainedInactive } from '../api/academicContext'

// Class create/edit form — mirrors the certified ClassCreate/ClassUpdate
// contracts (extra=forbid): code/name/program_id/academic_year_id required
// on create; capacity (ge 1, default 30) and display_order (ge 1,
// default 1); is_active NOT accepted on create (backend owns it);
// the is_active lifecycle edge is handled on the list screen.
//
// R-2.3 case B — this is the one screen that offers a Program selector while
// EDITING an existing record, so it is the one screen that needs the retained
// value: a deactivated Program is not offerable to a new class, but if the class
// being edited already sits under one, dropping it from the list would blank
// `program_id` on the next save. It stays selected, marked inactive.

export default function ClassForm() {
  const { classId } = useParams<{ classId: string }>()
  const isEdit = classId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()

  const requiredPermission = isEdit ? 'classes.update' : 'classes.create'
  const canAct = user?.permissions?.includes(requiredPermission) ?? false
  const canLoadRefs =
    (user?.permissions?.includes('programs.view') ?? false) &&
    (user?.permissions?.includes('academic_years.view') ?? false)

  const [code, setCode] = useState('')
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [capacity, setCapacity] = useState('30')
  const [displayOrder, setDisplayOrder] = useState('1')
  const [programId, setProgramId] = useState('')
  const [academicYearId, setAcademicYearId] = useState('')
  const [programs, setPrograms] = useState<ReferenceItem[]>([])
  const [years, setYears] = useState<AcademicYear[]>([])
  const [initial, setInitial] = useState<ClassItem | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!canLoadRefs) return
    const loadRefs = async () => {
      const [p, y] = await Promise.all([
        api.get<ReferenceItem[]>('/api/v1/programs'),
        api.listAcademicYears(),
      ])
      if (p.ok) setPrograms(p.data ?? [])
      if (y.ok) setYears(y.data ?? [])
    }
    void loadRefs()
  }, [canLoadRefs])

  useEffect(() => {
    if (!isEdit || !classId) return
    const load = async () => {
      setError(null)
      const r = await api.getClass(classId)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Class not found')
        return
      }
      setInitial(r.data)
      setCode(r.data.code ?? '')
      setName(r.data.name ?? '')
      setDescription(r.data.description ?? '')
      setCapacity(String(r.data.capacity ?? 30))
      setDisplayOrder(String(r.data.display_order ?? 1))
      setProgramId(r.data.program_id ?? '')
      setAcademicYearId(r.data.academic_year_id ?? '')
    }
    void load()
  }, [isEdit, classId])

  // Declared before the permission guard below, because hooks may not sit after
  // an early return. Academic years are deliberately untouched: R-2 excludes
  // Academic Year, and their lifecycle is a status, not `is_active`.
  const programOptions = useMemo(() => creatableOptions(programs, programId), [programs, programId])
  const retainedInactiveProgram = useMemo(
    () => isRetainedInactive(programs, programId),
    [programs, programId],
  )

  if (!canAct) {
    return <EmptyState title="No access" hint={permissionDenied(requiredPermission, { contact: true })} />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    const cap = Number(capacity)
    const order = Number(displayOrder)
    if (!code.trim() || !name.trim()) {
      setError('Code and name are required.')
      return
    }
    if (!Number.isInteger(cap) || cap < 1) {
      setError('Capacity must be a positive whole number.')
      return
    }
    if (!Number.isInteger(order) || order < 1) {
      setError('Display order must be a positive whole number.')
      return
    }
    if (!isEdit && (!programId || !academicYearId)) {
      setError('Program and academic year are required.')
      return
    }
    const payload: ClassPayload = {
      code: code.trim(),
      name: name.trim(),
      description: description.trim() === '' ? null : description.trim(),
      capacity: cap,
      display_order: order,
      program_id: programId,
      academic_year_id: academicYearId,
    }
    setBusy(true)
    const r = isEdit
      ? await api.updateClass(classId, { ...payload, is_active: undefined })
      : await api.createClass(payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isEdit ? 'Failed to save class' : 'Failed to create class'))
      return
    }
    navigate('/classes', { replace: true })
  }

  if (isEdit && !initial && !error) return <LoadingState label="Loading class…" />

  return (
    <div>
      <Link to="/classes">← Classes</Link>
      <h1 style={{ marginTop: 8 }}>{isEdit ? 'Edit class' : 'Add class'}</h1>
      {error ? <ErrorState message={error} /> : null}
      {!canLoadRefs ? (
        <div className="alert alert-info" role="note">
          {permissionDenied(['programs.view', 'academic_years.view'])} The class
          form needs those lists to offer a program and academic year.
        </div>
      ) : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="code">Code</label>
            <input id="code" className="input" style={{ width: '100%' }} maxLength={20} value={code} onChange={(e) => setCode(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="name">Name</label>
            <input id="name" className="input" style={{ width: '100%' }} maxLength={100} value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="description">Description</label>
            <input id="description" className="input" style={{ width: '100%' }} maxLength={255} value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="capacity">Capacity</label>
            <input id="capacity" className="input" style={{ width: '100%' }} type="number" min={1} value={capacity} onChange={(e) => setCapacity(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="display_order">Display order</label>
            <input id="display_order" className="input" style={{ width: '100%' }} type="number" min={1} value={displayOrder} onChange={(e) => setDisplayOrder(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="program_id">Program</label>
            <select id="program_id" className="select" style={{ width: '100%' }} value={programId} onChange={(e) => setProgramId(e.target.value)}>
              <option value="">Select program</option>
              {programOptions.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.code} · {p.name}{p.is_active === false ? INACTIVE_MARKER : ''}
                </option>
              ))}
            </select>
            {retainedInactiveProgram ? (
              <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                This program is deactivated. It stays selected so saving the class does not
                change it; it is not offered to a new class.
              </p>
            ) : null}
          </div>
          <div className="field">
            <label className="label" htmlFor="academic_year_id">Academic year</label>
            <select id="academic_year_id" className="select" style={{ width: '100%' }} value={academicYearId} onChange={(e) => setAcademicYearId(e.target.value)}>
              <option value="">Select academic year</option>
              {years.map((y) => (
                <option key={y.id} value={y.id}>{y.name}</option>
              ))}
            </select>
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy || !canLoadRefs}>
            {busy ? 'Saving…' : isEdit ? 'Save class' : 'Create class'}
          </button>
          <Link className="btn btn-secondary" to="/classes">Cancel</Link>
        </div>
      </form>
    </div>
  )
}
