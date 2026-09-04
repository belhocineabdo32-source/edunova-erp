import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type LevelRef } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// ADR-044 Phase 1 (Q2) — Level create/edit form. Create anchors the level to
// the Curriculum from the route (Curriculum → 0..N Level); curriculum_id is
// never editable (Level is Curriculum-scoped — the ratified Q2 model). The
// form NEVER sends tenant_id.
export default function LevelForm() {
  const { curriculumId, levelId } = useParams<{ curriculumId?: string; levelId?: string }>()
  const isEdit = levelId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()

  const requiredPermission = isEdit ? 'levels.update' : 'levels.create'
  const canAct = user?.permissions?.includes(requiredPermission) ?? false

  const [code, setCode] = useState('')
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [displayOrder, setDisplayOrder] = useState('1')
  const [isActive, setIsActive] = useState('true')
  const [initial, setInitial] = useState<LevelRef | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!isEdit || !levelId) return
    const load = async () => {
      setError(null)
      const r = await api.get<LevelRef>(`/api/v1/levels/${levelId}`)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Level not found')
        return
      }
      setInitial(r.data)
      setCode(r.data.code)
      setName(r.data.name)
      setDisplayOrder(String((r.data as { display_order?: number }).display_order ?? 1))
      setIsActive((r.data as { is_active?: boolean }).is_active === false ? 'false' : 'true')
    }
    void load()
  }, [isEdit, levelId])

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
    const payload = {
      code: code.trim(),
      name: name.trim(),
      description: description.trim() === '' ? null : description.trim(),
      display_order: order,
      is_active: isActive === 'true',
    }
    setBusy(true)
    const r = isEdit
      ? await api.put<LevelRef>(`/api/v1/levels/${levelId}`, payload)
      : await api.post<LevelRef>('/api/v1/levels', { ...payload, curriculum_id: curriculumId })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isEdit ? 'Failed to save level' : 'Failed to create level'))
      return
    }
    const back = isEdit ? (r.data as { curriculum_id?: string }).curriculum_id ?? curriculumId : curriculumId
    navigate(`/curricula/${back}/levels`, { replace: true })
  }

  if (isEdit && !initial && !error) return <LoadingState label="Loading level…" />

  return (
    <div>
      <Link to={`/curricula/${curriculumId ?? (initial as { curriculum_id?: string } | null)?.curriculum_id ?? ''}/levels`}>← Levels</Link>
      <h1 style={{ marginTop: 8 }}>{isEdit ? 'Edit level' : 'Add level'}</h1>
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
            {busy ? 'Saving…' : isEdit ? 'Save level' : 'Create level'}
          </button>
          <Link className="btn btn-secondary" to={`/curricula/${curriculumId ?? (initial as { curriculum_id?: string } | null)?.curriculum_id ?? ''}/levels`}>
            Cancel
          </Link>
        </div>
      </form>
    </div>
  )
}
