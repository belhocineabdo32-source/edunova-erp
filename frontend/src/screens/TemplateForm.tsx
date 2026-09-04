import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type TemplateItem, type TemplatePayload } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// ADR-045 T1 — Template create/edit form (code/name/is_active only;
// versions and definitions are managed on the versions screen).
export default function TemplateForm() {
  const { templateId } = useParams<{ templateId: string }>()
  const isEdit = templateId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()

  const requiredPermission = isEdit ? 'template.update' : 'template.create'
  const canAct = user?.permissions?.includes(requiredPermission) ?? false

  const [code, setCode] = useState('')
  const [name, setName] = useState('')
  const [isActive, setIsActive] = useState('true')
  const [initial, setInitial] = useState<TemplateItem | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!isEdit || !templateId) return
    const load = async () => {
      setError(null)
      const r = await api.get<TemplateItem>(`/api/v1/templates/${templateId}`)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Template not found')
        return
      }
      setInitial(r.data)
      setCode(r.data.code)
      setName(r.data.name)
      setIsActive(r.data.is_active ? 'true' : 'false')
    }
    void load()
  }, [isEdit, templateId])

  if (!canAct) {
    return <EmptyState title="No access" hint={permissionDenied(requiredPermission, { contact: true })} />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!code.trim() || !name.trim()) {
      setError('Code and name are required.')
      return
    }
    const payload: TemplatePayload = {
      code: code.trim(),
      name: name.trim(),
      is_active: isActive === 'true',
    }
    setBusy(true)
    const r = isEdit
      ? await api.put<TemplateItem>(`/api/v1/templates/${templateId}`, { name: payload.name, is_active: payload.is_active })
      : await api.post<TemplateItem>('/api/v1/templates', payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isEdit ? 'Failed to save template' : 'Failed to create template'))
      return
    }
    navigate(isEdit ? `/templates/${templateId}` : `/templates/${r.data.id}`, { replace: true })
  }

  if (isEdit && !initial && !error) return <LoadingState label="Loading template…" />

  return (
    <div>
      <Link to="/templates">← Templates</Link>
      <h1 style={{ marginTop: 8 }}>{isEdit ? 'Edit template' : 'New template'}</h1>
      {error ? <ErrorState message={error} /> : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="code">Code</label>
            <input id="code" className="input" style={{ width: '100%' }} maxLength={50} value={code} onChange={(e) => setCode(e.target.value)} disabled={isEdit} />
          </div>
          <div className="field">
            <label className="label" htmlFor="name">Name</label>
            <input id="name" className="input" style={{ width: '100%' }} maxLength={100} value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="is_active">Status</label>
            <select id="is_active" className="select" style={{ width: '100%' }} value={isActive} onChange={(e) => setIsActive(e.target.value)}>
              <option value="true">Active</option>
              <option value="false">Inactive</option>
            </select>
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Saving…' : isEdit ? 'Save template' : 'Create template'}
          </button>
          <Link className="btn btn-secondary" to={isEdit ? `/templates/${templateId}` : '/templates'}>Cancel</Link>
        </div>
      </form>
    </div>
  )
}
