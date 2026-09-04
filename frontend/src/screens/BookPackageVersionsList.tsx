import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type BookPackageVersion } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-044 Phase 2 — Book Package version timeline. Each version has its own
// composition (items); composition is captured per version and pinned to the
// product versions valid at composition time (historical preservation —
// TD §D/§E). Only the current version is flagged; retirement is explicit.
export default function BookPackageVersionsList() {
  const { levelId, entityId } = useParams<{ levelId: string; entityId: string }>()
  const { user } = useAuth()
  const canManage = user?.permissions?.includes('books.manage') ?? false
  const [versions, setVersions] = useState<BookPackageVersion[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<BookPackageVersion[]>(`/api/v1/book-packages/${entityId}/versions`)
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load versions')
        return
      }
      setVersions(r.data ?? [])
    }
    void load()
  }, [entityId])

  const retire = async (v: BookPackageVersion) => {
    if (!window.confirm(`Retire package version ${v.name} (effective ${v.effective_from})?`)) return
    setBusy(true)
    const r = await api.post<BookPackageVersion>(`/api/v1/book-packages/${v.id}/retire`)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Failed to retire version')
      return
    }
    setVersions((prev) => (prev ?? []).map((x) => (x.id === r.data?.id ? r.data : x)))
  }

  return (
    <div>
      <Link to={`/levels/${levelId}/book-packages`}>← Book Packages</Link>
      <h1 style={{ marginTop: 8 }}>Package versions</h1>
      <div className="toolbar">
        <span className="text-muted">Each version has its own composition</span>
        {canManage ? <Link className="btn btn-primary" to={`/levels/${levelId}/book-packages/${entityId}/versions/new`}>+ Prepare version</Link> : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!versions && !error ? <LoadingState label="Loading versions…" /> : null}
      {versions && versions.length === 0 ? <EmptyState title="No versions" /> : null}
      {versions && versions.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Name</th><th>Code</th><th>Effective from</th><th>Products</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {versions.map((v) => (
                <tr key={v.id}>
                  <td>{v.name}</td>
                  <td>{v.code}</td>
                  <td>{v.effective_from}{v.is_current ? ' · Current' : ''}</td>
                  <td>
                    {v.items.length === 0
                      ? <span className="text-muted">—</span>
                      : v.items.map((i) => i.product_entity_id).join(', ')}
                  </td>
                  <td><StatusBadge status={v.status} /></td>
                  <td>
                    {canManage && v.status === 'ACTIVE' ? (
                      <button className="linklike" disabled={busy} onClick={() => void retire(v)}>Retire</button>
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
