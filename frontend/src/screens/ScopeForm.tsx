import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type Scope, type ScopePayload } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// ADR-044 Phase 1 (Q3) — Scope/Unit create/edit form. Create anchors the
// scope to the Level from the route (Level → 0..N Scope); level_id is never
// editable. School-specific labels (Unit / Chapter) are expressed via the
// configured code/name — no hard-coded vocabulary. The form NEVER sends
// tenant_id.
export default function ScopeForm() {
  const { levelId, scopeId } = useParams<{ levelId?: string; scopeId?: string }>()
  const isEdit = scopeId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()

  const requiredPermission = isEdit ? 'scopes.update' : 'scopes.create'
  const canAct = user?.permissions?.includes(requiredPermission) ?? false

  const [code, setCode] = useState('')
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [displayOrder, setDisplayOrder] = useState('1')
  const [isActive, setIsActive] = useState('true')
  const [initial, setInitial] = useState<Scope | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!isEdit || !scopeId) return
    const load = async () => {
      setError(null)
      const r = await api.get<Scope>(`/api/v1/scopes/${scopeId}`)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Scope not found')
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
  }, [isEdit, scopeId])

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
    const payload: ScopePayload = {
      code: code.trim(),
      name: name.trim(),
      description: description.trim() === '' ? null : description.trim(),
      display_order: order,
      is_active: isActive === 'true',
    }
    setBusy(true)
    const r = isEdit
      ? await api.put<Scope>(`/api/v1/scopes/${scopeId}`, payload)
      : await api.post<Scope>('/api/v1/scopes', { ...payload, level_id: levelId })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isEdit ? 'Failed to save scope' : 'Failed to create scope'))
      return
    }
    const back = isEdit ? r.data.level_id : levelId
    navigate(`/levels/${back}/scopes`, { replace: true })
  }

  if (isEdit && !initial && !error) return <LoadingState label="Loading scope…" />

  return (
    <div>
      <Link to={`/levels/${levelId ?? initial?.level_id ?? ''}/scopes`}>← Scopes</Link>
      <h1 style={{ marginTop: 8 }}>{isEdit ? 'Edit scope' : 'Add scope'}</h1>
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
            {busy ? 'Saving…' : isEdit ? 'Save scope' : 'Create scope'}
          </button>
          <Link className="btn btn-secondary" to={`/levels/${levelId ?? initial?.level_id ?? ''}/scopes`}>
            Cancel
          </Link>
        </div>
      </form>
    </div>
  )
}
