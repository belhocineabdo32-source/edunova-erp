import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type BookProductVersion } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-044 Phase 2 — Book Product version timeline for one logical entity
// (entity_id). Rows are ordered by effective_from; the resolved CURRENT row
// (greatest ACTIVE effective_from <= today) is flagged. Future-dated rows are
// "prepared"; retiring is explicit and never automatic (Q11). Effective
// versions are immutable — every change means a new version, not an edit.
export default function BookProductVersionsList() {
  const { levelId, entityId } = useParams<{ levelId: string; entityId: string }>()
  const { user } = useAuth()
  const canManage = user?.permissions?.includes('books.manage') ?? false
  const [versions, setVersions] = useState<BookProductVersion[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<BookProductVersion[]>(`/api/v1/book-products/${entityId}/versions`)
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load versions')
        return
      }
      setVersions(r.data ?? [])
    }
    void load()
  }, [entityId])

  const retire = async (v: BookProductVersion) => {
    if (!window.confirm(`Retire version ${v.name} (effective ${v.effective_from})?`)) return
    setBusy(true)
    const r = await api.post<BookProductVersion>(`/api/v1/book-products/${v.id}/retire`)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Failed to retire version')
      return
    }
    setVersions((prev) => (prev ?? []).map((x) => (x.id === r.data?.id ? r.data : x)))
  }

  return (
    <div>
      <Link to={`/levels/${levelId}/books`}>← Book Products</Link>
      <h1 style={{ marginTop: 8 }}>Product versions</h1>
      <div className="toolbar">
        <span className="text-muted">Version timeline — effective versions are immutable</span>
        {canManage ? <Link className="btn btn-primary" to={`/levels/${levelId}/books/${entityId}/versions/new`}>+ Prepare version</Link> : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!versions && !error ? <LoadingState label="Loading versions…" /> : null}
      {versions && versions.length === 0 ? <EmptyState title="No versions" /> : null}
      {versions && versions.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Name</th><th>Code</th><th>Effective from</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {versions.map((v) => (
                <tr key={v.id}>
                  <td>{v.name}</td>
                  <td>{v.code}</td>
                  <td>{v.effective_from}{v.is_current ? ' · Current' : ''}</td>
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
