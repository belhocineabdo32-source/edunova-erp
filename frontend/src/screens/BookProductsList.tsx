import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type BookProductVersion } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-044 Phase 2 — Operational Book Products for one Level (Q4/Q5).
// Each row is the CURRENT resolved version of a logical product (greatest
// active effective_from <= today). Products belong to exactly ONE Level;
// Level ownership is the level_id column (no link tables). No delete —
// retirement is the lifecycle; a configured product is never removed.
export default function BookProductsList() {
  const { levelId } = useParams<{ levelId: string }>()
  const { user } = useAuth()
  const canManage = user?.permissions?.includes('books.manage') ?? false
  const [products, setProducts] = useState<BookProductVersion[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<BookProductVersion[]>(`/api/v1/book-products?level_id=${levelId}`)
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load book products')
        return
      }
      setProducts(r.data ?? [])
    }
    void load()
  }, [levelId])

  return (
    <div>
      <Link to="/programs">← Programs</Link>
      <h1 style={{ marginTop: 8 }}>Book Products</h1>
      <div className="toolbar">
        <span className="text-muted">Operational products configured for this level (current versions)</span>
        {canManage ? <Link className="btn btn-primary" to={`/levels/${levelId}/books/new`}>+ Add Book Product</Link> : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!products && !error ? <LoadingState label="Loading book products…" /> : null}
      {products && products.length === 0 ? (
        <EmptyState title="No book products" hint={canManage ? 'Add the first product for this level (bookless is valid).' : undefined} />
      ) : null}
      {products && products.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Code</th><th>Name</th><th>Source book</th><th>Effective from</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {products.map((p) => (
                <tr key={p.entity_id}>
                  <td>{p.code}</td>
                  <td>{p.name}</td>
                  <td>{p.source_title ?? '—'}</td>
                  <td>{p.effective_from}{p.is_current ? ' · Current' : ''}</td>
                  <td><StatusBadge status={p.status} /></td>
                  <td>
                    <Link to={`/levels/${levelId}/books/${p.entity_id}/versions`}>Versions →</Link>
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
