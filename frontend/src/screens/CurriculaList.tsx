import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type Curriculum } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-044 Phase 1 (Q1) — Curricula list for one Program. Each curriculum
// drills into its Levels (Q2).
export default function CurriculaList() {
  const { programId } = useParams<{ programId: string }>()
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('curriculum.create') ?? false
  const canUpdate = user?.permissions?.includes('curriculum.update') ?? false
  const canDelete = user?.permissions?.includes('curriculum.delete') ?? false
  const canViewLevels = user?.permissions?.includes('levels.view') ?? false
  const [curricula, setCurricula] = useState<Curriculum[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<Curriculum[]>(`/api/v1/curricula?program_id=${programId}`)
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load curricula')
        return
      }
      setCurricula(r.data ?? [])
    }
    void load()
  }, [programId])

  const remove = async (id: string) => {
    if (!window.confirm('Delete this curriculum?')) return
    setBusy(true)
    const r = await api.delete(`/api/v1/curricula/${id}`)
    setBusy(false)
    if (!r.ok) {
      setError(r.error?.message ?? 'Failed to delete curriculum')
      return
    }
    setCurricula((prev) => (prev ?? []).filter((c) => c.id !== id))
  }

  return (
    <div>
      <Link to="/programs">← Programs</Link>
      <h1 style={{ marginTop: 8 }}>Curricula</h1>
      <div className="toolbar">
        <span className="text-muted">A program may have zero or many curricula</span>
        {canCreate ? (
          <Link className="btn btn-primary" to={`/programs/${programId}/curricula/new`}>+ Add Curriculum</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!curricula && !error ? <LoadingState label="Loading curricula…" /> : null}
      {curricula && curricula.length === 0 ? (
        <EmptyState title="No curricula" hint={canCreate ? 'Add the first curriculum for this program.' : undefined} />
      ) : null}
      {curricula && curricula.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Code</th><th>Name</th><th>Order</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {curricula.map((c) => (
                <tr key={c.id}>
                  <td>{c.code}</td>
                  <td>{c.name}</td>
                  <td>{c.display_order}</td>
                  <td><StatusBadge status={c.is_active ? 'ACTIVE' : 'INACTIVE'} /></td>
                  <td>
                    {canViewLevels ? <Link to={`/curricula/${c.id}/levels`}>Levels →</Link> : null}
                    {canUpdate ? <span className="sep"> · </span> : null}
                    {canUpdate ? <Link to={`/curricula/${c.id}/edit`}>Edit</Link> : null}
                    {canDelete ? <span className="sep"> · </span> : null}
                    {canDelete ? (
                      <button className="linklike" disabled={busy} onClick={() => void remove(c.id)}>Delete</button>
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
