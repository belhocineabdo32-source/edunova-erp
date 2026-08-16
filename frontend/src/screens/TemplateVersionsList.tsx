import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type TemplateVersionItem } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-045 T1 — Template Versions screen.
// Lifecycle: DRAFT (editable) → PUBLISHED (immutable) → RETIRED.
// Published versions are never edited in place — substantive changes
// create a NEW version (ADR-044 Q10–Q12).
export default function TemplateVersionsList() {
  const { templateId } = useParams<{ templateId: string }>()
  const { user } = useAuth()
  const canUpdate = user?.permissions?.includes('template.update') ?? false
  const canPublish = user?.permissions?.includes('template.publish') ?? false
  const canRetire = user?.permissions?.includes('template.retire') ?? false
  const [versions, setVersions] = useState<TemplateVersionItem[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<TemplateVersionItem[]>(`/api/v1/templates/${templateId}/versions`)
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load versions')
        return
      }
      setVersions(r.data ?? [])
    }
    void load()
  }, [templateId])

  const act = async (number: number, action: 'publish' | 'retire') => {
    if (!window.confirm(`${action === 'publish' ? 'Publish' : 'Retire'} version ${number}?${action === 'publish' ? ' A published version becomes immutable.' : ''}`)) return
    setBusy(true)
    const r = await api.post<TemplateVersionItem>(`/api/v1/templates/${templateId}/versions/${number}/${action}`, {})
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? `Failed to ${action} version`)
      return
    }
    setVersions((prev) => (prev ?? []).map((v) => (v.number === number ? r.data! : v)))
  }

  return (
    <div>
      <Link to="/templates">← Templates</Link>
      <h1 style={{ marginTop: 8 }}>Template Versions</h1>
      <div className="toolbar">
        <span className="text-muted">DRAFT → PUBLISHED → RETIRED — published versions are immutable</span>
        {canUpdate ? (
          <Link className="btn btn-primary" to={`/templates/${templateId}/versions/new`}>+ New Version</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!versions && !error ? <LoadingState label="Loading versions…" /> : null}
      {versions && versions.length === 0 ? (
        <EmptyState title="No versions" hint={canUpdate ? 'Create the first draft version.' : undefined} />
      ) : null}
      {versions && versions.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>#</th><th>Status</th><th>Effective from</th><th></th></tr>
            </thead>
            <tbody>
              {versions.map((v) => (
                <tr key={v.id}>
                  <td>v{v.number}</td>
                  <td><StatusBadge status={v.status} /></td>
                  <td>{v.effective_from ?? '—'}</td>
                  <td>
                    <Link to={`/templates/${templateId}/versions/${v.number}/preview`}>Preview</Link>
                    {v.status === 'DRAFT' && canUpdate ? <span className="sep"> · </span> : null}
                    {v.status === 'DRAFT' && canUpdate ? <Link to={`/templates/${templateId}/versions/${v.number}/edit`}>Edit</Link> : null}
                    {v.status === 'DRAFT' && canPublish ? <span className="sep"> · </span> : null}
                    {v.status === 'DRAFT' && canPublish ? (
                      <button className="linklike" disabled={busy} onClick={() => void act(v.number, 'publish')}>Publish</button>
                    ) : null}
                    {v.status === 'PUBLISHED' && canRetire ? <span className="sep"> · </span> : null}
                    {v.status === 'PUBLISHED' && canRetire ? (
                      <button className="linklike" disabled={busy} onClick={() => void act(v.number, 'retire')}>Retire</button>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}
