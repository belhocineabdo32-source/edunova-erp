import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type BookProductPayload, type BookProductVersion, type Scope, type SourceBook } from '../api/client'
import { EmptyState, ErrorState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// ADR-044 Phase 2 — Book Product form. Two modes:
//  * create first version  (POST /book-products)
//  * prepare successor version (POST /book-products/{entity}/versions) —
//    effective_from must be strictly later than the current version's
//    (backdating is rejected 422) and the code must be unused among ACTIVE
//    versions (409 §K.7). Effective versions are immutable — a change always
//    means a NEW version, never an edit of the past.
export default function BookProductForm() {
  const { levelId, entityId } = useParams<{ levelId: string; entityId?: string }>()
  const isPrepare = entityId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()
  const canManage = user?.permissions?.includes('books.manage') ?? false

  const [sourceBooks, setSourceBooks] = useState<SourceBook[]>([])
  const [scopes, setScopes] = useState<Scope[]>([])
  const [sourceBookId, setSourceBookId] = useState('')
  const [name, setName] = useState('')
  const [code, setCode] = useState('')
  const [displayOrder, setDisplayOrder] = useState('1')
  const [scopeId, setScopeId] = useState('')
  const [effectiveFrom, setEffectiveFrom] = useState(new Date().toISOString().slice(0, 10))
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const [src, scp] = await Promise.all([
        api.get<SourceBook[]>('/api/v1/book-source-books'),
        levelId ? api.get<Scope[]>(`/api/v1/scopes?level_id=${levelId}`) : Promise.resolve(null),
      ])
      if (!src.ok) {
        setError(src.error?.message ?? 'Failed to load source books')
        return
      }
      setSourceBooks(src.data ?? [])
      setScopes(scp?.ok ? (scp.data ?? []) : [])
      if (!isPrepare && (src.data ?? []).length > 0 && sourceBookId === '') {
        setSourceBookId((src.data ?? [])[0].id)
      }
      if (isPrepare && entityId && levelId) {
        const versions = await api.get<BookProductVersion[]>(`/api/v1/book-products/${entityId}/versions`)
        if (versions.ok && (versions.data ?? []).length > 0) {
          const current = [...(versions.data ?? [])].sort((a, b) => b.effective_from.localeCompare(a.effective_from))[0]
          setName(current.name)
          setCode(current.code)
          setDisplayOrder(String(current.display_order))
          setScopeId(current.scope_id ?? '')
          setSourceBookId(current.source_book_id)
          setEffectiveFrom(new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString().slice(0, 10))
        }
      }
    }
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [levelId, entityId, isPrepare])

  if (!canManage) {
    return <EmptyState title="No access" hint={permissionDenied('books.manage', { contact: true })} />
  }

  const back = () => {
    if (entityId && levelId) return `/levels/${levelId}/books/${entityId}/versions`
    return `/levels/${levelId}/books`
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!sourceBookId || !name.trim() || !code.trim()) {
      setError('Source book, name and code are required.')
      return
    }
    const order = Number(displayOrder)
    if (!Number.isInteger(order) || order < 1) {
      setError('Display order must be a positive whole number.')
      return
    }
    if (!effectiveFrom) {
      setError('Effective from date is required.')
      return
    }
    const payload: BookProductPayload = {
      level_id: levelId as string,
      source_book_id: sourceBookId,
      name: name.trim(),
      code: code.trim(),
      display_order: order,
      scope_id: scopeId === '' ? null : scopeId,
      effective_from: effectiveFrom,
    }
    setBusy(true)
    const r = isPrepare
      ? await api.post<BookProductVersion>(`/api/v1/book-products/${entityId}/versions`, payload)
      : await api.post<BookProductVersion>('/api/v1/book-products', payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isPrepare ? 'Failed to prepare version' : 'Failed to create product'))
      return
    }
    navigate(isPrepare && levelId ? `/levels/${levelId}/books/${r.data.entity_id}/versions` : back(), { replace: true })
  }

  return (
    <div>
      <Link to={back()}>← {isPrepare ? 'Versions' : 'Book Products'}</Link>
      <h1 style={{ marginTop: 8 }}>{isPrepare ? 'Prepare new version' : 'Add book product'}</h1>
      {error ? <ErrorState message={error} /> : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="source_book_id">Source book</label>
            <select id="source_book_id" className="select" style={{ width: '100%' }} value={sourceBookId} onChange={(e) => setSourceBookId(e.target.value)}>
              {sourceBooks.map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="name">Name</label>
            <input id="name" className="input" style={{ width: '100%' }} maxLength={100} value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="code">Code</label>
            <input id="code" className="input" style={{ width: '100%' }} maxLength={20} value={code} onChange={(e) => setCode(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="display_order">Display order</label>
            <input id="display_order" className="input" style={{ width: '100%' }} type="number" min={1} value={displayOrder} onChange={(e) => setDisplayOrder(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="scope_id">Scope (optional — same level)</label>
            <select id="scope_id" className="select" style={{ width: '100%' }} value={scopeId} onChange={(e) => setScopeId(e.target.value)}>
              <option value="">—</option>
              {scopes.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="effective_from">Effective from</label>
            <input id="effective_from" className="input" style={{ width: '100%' }} type="date" value={effectiveFrom} onChange={(e) => setEffectiveFrom(e.target.value)} />
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Saving…' : isPrepare ? 'Prepare version' : 'Create product'}
          </button>
          <Link className="btn btn-secondary" to={back()}>Cancel</Link>
        </div>
      </form>
    </div>
  )
}
