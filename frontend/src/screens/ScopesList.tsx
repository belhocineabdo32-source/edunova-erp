import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type Scope } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-044 Phase 1 (Q3) — Scopes/Units list for one Level. Scope naming is
// school-specific configuration (Unit / Chapter / Scope) via code/name.
export default function ScopesList() {
  const { levelId } = useParams<{ levelId: string }>()
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('scopes.create') ?? false
  const canUpdate = user?.permissions?.includes('scopes.update') ?? false
  const canDelete = user?.permissions?.includes('scopes.delete') ?? false
  const [scopes, setScopes] = useState<Scope[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<Scope[]>(`/api/v1/scopes?level_id=${levelId}`)
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load scopes')
        return
      }
      setScopes(r.data ?? [])
    }
    void load()
  }, [levelId])

  const remove = async (id: string) => {
    if (!window.confirm('Delete this scope?')) return
    setBusy(true)
    const r = await api.delete(`/api/v1/scopes/${id}`)
    setBusy(false)
    if (!r.ok) {
      setError(r.error?.message ?? 'Failed to delete scope')
      return
    }
    setScopes((prev) => (prev ?? []).filter((s) => s.id !== id))
  }

  return (
    <div>
      <Link to="/programs">← Programs</Link>
      <h1 style={{ marginTop: 8 }}>Scopes / Units</h1>
      <div className="toolbar">
        <span className="text-muted">Each scope belongs to exactly one level</span>
        {canCreate ? (
          <Link className="btn btn-primary" to={`/levels/${levelId}/scopes/new`}>+ Add Scope</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!scopes && !error ? <LoadingState label="Loading scopes…" /> : null}
      {scopes && scopes.length === 0 ? (
        <EmptyState title="No scopes" hint={canCreate ? 'Add the first scope for this level.' : undefined} />
      ) : null}
      {scopes && scopes.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Code</th><th>Name</th><th>Order</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {scopes.map((s) => (
                <tr key={s.id}>
                  <td>{s.code}</td>
                  <td>{s.name}</td>
                  <td>{s.display_order}</td>
                  <td><StatusBadge status={s.is_active ? 'ACTIVE' : 'INACTIVE'} /></td>
                  <td>
                    {canUpdate ? <Link to={`/scopes/${s.id}/edit`}>Edit</Link> : null}
                    {canDelete ? <span className="sep"> · </span> : null}
                    {canDelete ? (
                      <button className="linklike" disabled={busy} onClick={() => void remove(s.id)}>Delete</button>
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
