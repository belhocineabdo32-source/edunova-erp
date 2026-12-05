import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type BookPackageVersion } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-044 Phase 2 — Book Packages for one Level (Q6). A package is a
// commercial grouping of that SAME level's products; it never replaces the
// products. Rows are the CURRENT resolved package versions.
export default function BookPackagesList() {
  const { levelId } = useParams<{ levelId: string }>()
  const { user } = useAuth()
  const canManage = user?.permissions?.includes('books.manage') ?? false
  const [packages, setPackages] = useState<BookPackageVersion[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<BookPackageVersion[]>(`/api/v1/book-packages?level_id=${levelId}`)
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load book packages')
        return
      }
      setPackages(r.data ?? [])
    }
    void load()
  }, [levelId])

  return (
    <div>
      <Link to="/programs">← Programs</Link>
      <h1 style={{ marginTop: 8 }}>Book Packages</h1>
      <div className="toolbar">
        <span className="text-muted">Commercial groupings of this level&apos;s products</span>
        {canManage ? <Link className="btn btn-primary" to={`/levels/${levelId}/book-packages/new`}>+ Add Book Package</Link> : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!packages && !error ? <LoadingState label="Loading book packages…" /> : null}
      {packages && packages.length === 0 ? (
        <EmptyState title="No book packages" hint={canManage ? 'Add the first package for this level.' : undefined} />
      ) : null}
      {packages && packages.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Code</th><th>Name</th><th>Price</th><th>Description</th><th>Effective from</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {packages.map((k) => (
                <tr key={k.entity_id}>
                  <td>{k.code}</td>
                  <td>{k.name}</td>
                  <td>{k.price_amount != null ? `${k.price_amount} ${k.currency ?? ''}`.trim() : '—'}</td>
                  <td>{k.description ?? '—'}</td>
                  <td>{k.effective_from}{k.is_current ? ' · Current' : ''}</td>
                  <td><StatusBadge status={k.status} /></td>
                  <td>
                    <Link to={`/levels/${levelId}/book-packages/${k.entity_id}/versions`}>Versions →</Link>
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
