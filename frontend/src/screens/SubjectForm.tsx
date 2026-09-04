import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type Subject, type SubjectPayload } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// Academic Configuration — Subject create/edit form.
// Consumes the certified SubjectCreate / SubjectUpdate contracts
// (extra=forbid). Create: code/name required; description/display_order/
// color/icon optional; NO is_active on create (backend creates active).
// Edit: every field optional; is_active is a plain toggle (deactivation
// replaces delete — ADR-036 R-1). The form NEVER sends tenant_id.
export default function SubjectForm() {
  const { subjectId } = useParams<{ subjectId: string }>()
  const isEdit = subjectId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()

  const requiredPermission = isEdit ? 'subjects.update' : 'subjects.create'
  const canAct = user?.permissions?.includes(requiredPermission) ?? false

  const [code, setCode] = useState('')
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [displayOrder, setDisplayOrder] = useState('1')
  const [color, setColor] = useState('')
  const [icon, setIcon] = useState('')
  const [isActive, setIsActive] = useState('true')
  const [initial, setInitial] = useState<Subject | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!isEdit || !subjectId) return
    const load = async () => {
      setError(null)
      const r = await api.get<Subject>(`/api/v1/subjects/${subjectId}`)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Subject not found')
        return
      }
      setInitial(r.data)
      setCode(r.data.code)
      setName(r.data.name)
      setDescription(r.data.description ?? '')
      setDisplayOrder(String(r.data.display_order))
      setColor(r.data.color ?? '')
      setIcon(r.data.icon ?? '')
      setIsActive(r.data.is_active ? 'true' : 'false')
    }
    void load()
  }, [isEdit, subjectId])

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
    if (!Number.isInteger(order) || order < 0 || order > 9999) {
      setError('Display order must be a whole number between 0 and 9999.')
      return
    }
    const payload: SubjectPayload = {
      code: code.trim(),
      name: name.trim(),
      description: description.trim() === '' ? null : description.trim(),
      display_order: order,
      color: color.trim() === '' ? null : color.trim(),
      icon: icon.trim() === '' ? null : icon.trim(),
    }
    setBusy(true)
    const r = isEdit
      ? await api.put<Subject>(`/api/v1/subjects/${subjectId}`, { ...payload, is_active: isActive === 'true' })
      : await api.post<Subject>('/api/v1/subjects', payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isEdit ? 'Failed to save subject' : 'Failed to create subject'))
      return
    }
    navigate('/subjects', { replace: true })
  }

  if (isEdit && !initial && !error) return <LoadingState label="Loading subject…" />

  return (
    <div>
      <Link to="/subjects">← Subjects</Link>
      <h1 style={{ marginTop: 8 }}>{isEdit ? 'Edit subject' : 'Add subject'}</h1>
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
            <input id="description" className="input" style={{ width: '100%' }} maxLength={2000} value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="display_order">Display order</label>
            <input id="display_order" className="input" style={{ width: '100%' }} type="number" min={0} max={9999} value={displayOrder} onChange={(e) => setDisplayOrder(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="color">Color (optional)</label>
            <input id="color" className="input" style={{ width: '100%' }} maxLength={20} value={color} onChange={(e) => setColor(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="icon">Icon (optional)</label>
            <input id="icon" className="input" style={{ width: '100%' }} maxLength={100} value={icon} onChange={(e) => setIcon(e.target.value)} />
          </div>
          {isEdit ? (
            <div className="field">
              <label className="label" htmlFor="is_active">Status</label>
              <select id="is_active" className="select" style={{ width: '100%' }} value={isActive} onChange={(e) => setIsActive(e.target.value)}>
                <option value="true">Active</option>
                <option value="false">Inactive</option>
              </select>
            </div>
          ) : null}
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Saving…' : isEdit ? 'Save subject' : 'Create subject'}
          </button>
          <Link className="btn btn-secondary" to="/subjects">Cancel</Link>
        </div>
      </form>
    </div>
  )
}
