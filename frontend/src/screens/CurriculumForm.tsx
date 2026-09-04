import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type Curriculum, type CurriculumPayload } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// ADR-044 Phase 1 (Q1) — Curriculum create/edit form. Create anchors the
// curriculum to the Program from the route (Program → 0..N Curriculum);
// program_id is never editable (the ratified model has no re-parenting for
// curricula). The form NEVER sends tenant_id — the backend resolves it.
export default function CurriculumForm() {
  const { programId, curriculumId } = useParams<{ programId?: string; curriculumId?: string }>()
  const isEdit = curriculumId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()

  const requiredPermission = isEdit ? 'curriculum.update' : 'curriculum.create'
  const canAct = user?.permissions?.includes(requiredPermission) ?? false

  const [code, setCode] = useState('')
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [displayOrder, setDisplayOrder] = useState('1')
  const [isActive, setIsActive] = useState('true')
  const [initial, setInitial] = useState<Curriculum | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!isEdit || !curriculumId) return
    const load = async () => {
      setError(null)
      const r = await api.get<Curriculum>(`/api/v1/curricula/${curriculumId}`)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Curriculum not found')
        return
      }
      setInitial(r.data)
      setCode(r.data.code)
      setName(r.data.name)
      setDescription(r.data.description ?? '')
      setDisplayOrder(String(r.data.display_order))
      setIsActive(r.data.is_active ? 'true' : 'false')
    }
    void load()
  }, [isEdit, curriculumId])

  if (!canAct) {
    return <EmptyState title="No access" hint={permissionDenied(requiredPermission, { contact: true })} />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    const order = Number(displayOrder)
    if (!code.trim() || !name.trim()) {
      setError('Code and name are required.')
      return
    }
    if (!Number.isInteger(order) || order < 1) {
      setError('Display order must be a positive whole number.')
      return
    }
    const payload: CurriculumPayload = {
      code: code.trim(),
      name: name.trim(),
      description: description.trim() === '' ? null : description.trim(),
      display_order: order,
      is_active: isActive === 'true',
    }
    setBusy(true)
    const r = isEdit
      ? await api.put<Curriculum>(`/api/v1/curricula/${curriculumId}`, payload)
      : await api.post<Curriculum>(`/api/v1/curricula`, { ...payload, program_id: programId })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isEdit ? 'Failed to save curriculum' : 'Failed to create curriculum'))
      return
    }
    navigate(isEdit ? `/programs/${r.data.program_id}/curricula` : `/programs/${programId}/curricula`, { replace: true })
  }

  if (isEdit && !initial && !error) return <LoadingState label="Loading curriculum…" />

  return (
    <div>
      <Link to={`/programs/${programId ?? initial?.program_id ?? ''}/curricula`}>← Curricula</Link>
      <h1 style={{ marginTop: 8 }}>{isEdit ? 'Edit curriculum' : 'Add curriculum'}</h1>
      {error ? <ErrorState message={error} /> : null}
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
            <label className="label" htmlFor="display_order">Display order</label>
            <input id="display_order" className="input" style={{ width: '100%' }} type="number" min={1} value={displayOrder} onChange={(e) => setDisplayOrder(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="is_active">Active</label>
            <select id="is_active" className="select" style={{ width: '100%' }} value={isActive} onChange={(e) => setIsActive(e.target.value)}>
              <option value="true">Active</option>
              <option value="false">Inactive</option>
            </select>
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Saving…' : isEdit ? 'Save curriculum' : 'Create curriculum'}
          </button>
          <Link className="btn btn-secondary" to={`/programs/${programId ?? initial?.program_id ?? ''}/curricula`}>
            Cancel
          </Link>
        </div>
      </form>
    </div>
  )
}
