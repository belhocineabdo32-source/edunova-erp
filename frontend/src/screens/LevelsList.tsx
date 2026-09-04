import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type LevelRef } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-044 Phase 1 (Q2) — Levels list for one Curriculum. Each level drills
// into its Scopes (Q3).
export default function LevelsList() {
  const { curriculumId } = useParams<{ curriculumId: string }>()
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('levels.create') ?? false
  const canUpdate = user?.permissions?.includes('levels.update') ?? false
  const canDelete = user?.permissions?.includes('levels.delete') ?? false
  const canViewScopes = user?.permissions?.includes('scopes.view') ?? false
  // ADR-044 Phase 2 — per-Level Books Configuration drill-downs.
  const canViewBooks = user?.permissions?.includes('books.view') ?? false
  const [levels, setLevels] = useState<LevelRef[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<LevelRef[]>(`/api/v1/levels?curriculum_id=${curriculumId}`)
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load levels')
        return
      }
      setLevels(r.data ?? [])
    }
    void load()
  }, [curriculumId])

  const remove = async (id: string) => {
    if (!window.confirm('Delete this level?')) return
    setBusy(true)
    const r = await api.delete(`/api/v1/levels/${id}`)
    setBusy(false)
    if (!r.ok) {
      setError(r.error?.message ?? 'Failed to delete level')
      return
    }
    setLevels((prev) => (prev ?? []).filter((l) => l.id !== id))
  }

  return (
    <div>
      <Link to="/programs">← Programs</Link>
      <h1 style={{ marginTop: 8 }}>Levels</h1>
      <div className="toolbar">
        <span className="text-muted">Each level belongs to exactly one curriculum</span>
        {canCreate ? (
          <Link className="btn btn-primary" to={`/curricula/${curriculumId}/levels/new`}>+ Add Level</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!levels && !error ? <LoadingState label="Loading levels…" /> : null}
      {levels && levels.length === 0 ? (
        <EmptyState title="No levels" hint={canCreate ? 'Add the first level for this curriculum.' : undefined} />
      ) : null}
      {levels && levels.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Code</th><th>Name</th><th>Order</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {levels.map((l) => (
                <tr key={l.id}>
                  <td>{l.code}</td>
                  <td>{l.name}</td>
                  <td>{(l as { display_order?: number }).display_order ?? '—'}</td>
                  <td><StatusBadge status={(l as { is_active?: boolean }).is_active === false ? 'INACTIVE' : 'ACTIVE'} /></td>
                  <td>
                    {canViewScopes ? <Link to={`/levels/${l.id}/scopes`}>Scopes →</Link> : null}
                    {canViewBooks ? <span className="sep"> · </span> : null}
                    {canViewBooks ? <Link to={`/levels/${l.id}/books`}>Books →</Link> : null}
                    {canViewBooks ? <span className="sep"> · </span> : null}
                    {canViewBooks ? <Link to={`/levels/${l.id}/book-packages`}>Packages →</Link> : null}
                    {canUpdate ? <span className="sep"> · </span> : null}
                    {canUpdate ? <Link to={`/levels/${l.id}/edit`}>Edit</Link> : null}
                    {canDelete ? <span className="sep"> · </span> : null}
                    {canDelete ? (
                      <button className="linklike" disabled={busy} onClick={() => void remove(l.id)}>Delete</button>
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
