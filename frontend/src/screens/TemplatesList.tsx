import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type TemplateItem } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-045 T1 — Template Management list. Templates are generic rendering
// artifacts (no business document meaning); versions live under each
// template (DRAFT → PUBLISHED → RETIRED).
export default function TemplatesList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('template.create') ?? false
  const [templates, setTemplates] = useState<TemplateItem[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<TemplateItem[]>('/api/v1/templates')
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load templates')
        return
      }
      setTemplates(r.data ?? [])
    }
    void load()
  }, [])

  return (
    <div>
      <div className="card-header"><h1>Templates</h1></div>
      <div className="toolbar">
        <span className="text-muted">Generic rendering templates — versioned, tenant-scoped</span>
        {canCreate ? (
          <Link className="btn btn-primary" to="/templates/new">+ New Template</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!templates && !error ? <LoadingState label="Loading templates…" /> : null}
      {templates && templates.length === 0 ? (
        <EmptyState title="No templates" hint={canCreate ? 'Create the first template to begin.' : undefined} />
      ) : null}
      {templates && templates.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Code</th><th>Name</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {templates.map((t) => (
                <tr key={t.id}>
                  <td>{t.code}</td>
                  <td>{t.name}</td>
                  <td><StatusBadge status={t.is_active ? 'ACTIVE' : 'INACTIVE'} /></td>
                  <td>
                    <Link to={`/templates/${t.id}`}>Versions →</Link>
                    <span className="sep"> · </span>
                    <Link to={`/templates/${t.id}/edit`}>Edit</Link>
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
