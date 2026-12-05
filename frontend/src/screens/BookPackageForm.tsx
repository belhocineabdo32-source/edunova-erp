import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type BookPackagePayload, type BookPackageVersion, type BookPackageVersionPayload, type BookProductVersion } from '../api/client'
import { EmptyState, ErrorState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// ADR-044 Phase 2 — Book Package form. Two modes:
//  * create first version       (POST /book-packages)
//  * prepare successor version  (POST /book-packages/{entity}/versions) —
//    the successor carries an EXPLICIT full composition (TD §I; required),
//    and each item's product must belong to the package's own Level (422).
// Composition is membership-only — no quantity (Q-B4 remains OPEN).
export default function BookPackageForm() {
  const { levelId, entityId } = useParams<{ levelId: string; entityId?: string }>()
  const isPrepare = entityId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()
  const canManage = user?.permissions?.includes('books.manage') ?? false

  const [products, setProducts] = useState<BookProductVersion[]>([])
  const [name, setName] = useState('')
  const [code, setCode] = useState('')
  const [description, setDescription] = useState('')
  const [displayOrder, setDisplayOrder] = useState('1')
  const [priceAmount, setPriceAmount] = useState('')
  const [currency, setCurrency] = useState('DZD')
  const [effectiveFrom, setEffectiveFrom] = useState(new Date().toISOString().slice(0, 10))
  const [selected, setSelected] = useState<Set<string>>(new Set())
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<BookProductVersion[]>(`/api/v1/book-products?level_id=${levelId}`)
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load products')
        return
      }
      setProducts(r.data ?? [])
      if (isPrepare && entityId) {
        const versions = await api.get<BookPackageVersion[]>(`/api/v1/book-packages/${entityId}/versions`)
        if (versions.ok && (versions.data ?? []).length > 0) {
          const current = [...(versions.data ?? [])].sort((a, b) => b.effective_from.localeCompare(a.effective_from))[0]
          setName(current.name)
          setCode(current.code)
          setDescription(current.description ?? '')
          setDisplayOrder(String(current.display_order))
          setPriceAmount(current.price_amount != null ? String(current.price_amount) : '')
          setCurrency(current.currency ?? 'DZD')
          setSelected(new Set(current.items.map((i) => i.product_entity_id)))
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
    if (entityId && levelId) return `/levels/${levelId}/book-packages/${entityId}/versions`
    return `/levels/${levelId}/book-packages`
  }

  const toggleItem = (productEntityId: string) => {
    setSelected((prev) => {
      const next = new Set(prev)
      if (next.has(productEntityId)) next.delete(productEntityId)
      else next.add(productEntityId)
      return next
    })
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!name.trim() || !code.trim()) {
      setError('Name and code are required.')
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
    // S4 — price and currency travel together: both or neither.
    const trimmedPrice = priceAmount.trim()
    const trimmedCurrency = currency.trim()
    let price: number | undefined
    if (trimmedPrice !== '') {
      price = Number(trimmedPrice)
      if (!Number.isFinite(price) || price < 0) {
        setError('Price must be zero or a positive amount.')
        return
      }
      if (trimmedCurrency === '') {
        setError('A priced package needs a currency.')
        return
      }
    }
    const items = [...selected].map((product_entity_id) => ({ product_entity_id }))
    const payload: BookPackagePayload = {
      level_id: levelId as string,
      name: name.trim(),
      code: code.trim(),
      description: description.trim() === '' ? null : description.trim(),
      display_order: order,
      price_amount: price,
      currency: price !== undefined ? trimmedCurrency.toUpperCase() : null,
      effective_from: effectiveFrom,
      items,
    }
    setBusy(true)
    let r
    if (isPrepare) {
      const v: BookPackageVersionPayload = { ...payload, items }
      r = await api.post<BookPackageVersion>(`/api/v1/book-packages/${entityId}/versions`, v)
    } else {
      r = await api.post<BookPackageVersion>('/api/v1/book-packages', payload)
    }
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isPrepare ? 'Failed to prepare version' : 'Failed to create package'))
      return
    }
    navigate(isPrepare && levelId ? `/levels/${levelId}/book-packages/${r.data.entity_id}/versions` : back(), { replace: true })
  }

  return (
    <div>
      <Link to={back()}>← {isPrepare ? 'Versions' : 'Book Packages'}</Link>
      <h1 style={{ marginTop: 8 }}>{isPrepare ? 'Prepare new package version' : 'Add book package'}</h1>
      {error ? <ErrorState message={error} /> : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="name">Name</label>
            <input id="name" className="input" style={{ width: '100%' }} maxLength={100} value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="code">Code</label>
            <input id="code" className="input" style={{ width: '100%' }} maxLength={20} value={code} onChange={(e) => setCode(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="description">Description (optional)</label>
            <input id="description" className="input" style={{ width: '100%' }} maxLength={255} value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="display_order">Display order</label>
            <input id="display_order" className="input" style={{ width: '100%' }} type="number" min={1} value={displayOrder} onChange={(e) => setDisplayOrder(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="price_amount">Package price (optional)</label>
            <input
              id="price_amount"
              className="input"
              style={{ width: '100%' }}
              type="number"
              min={0}
              step="0.01"
              value={priceAmount}
              onChange={(e) => setPriceAmount(e.target.value)}
              placeholder="Leave empty for configuration only"
            />
          </div>
          <div className="field">
            <label className="label" htmlFor="currency">Currency</label>
            <input
              id="currency"
              className="input"
              style={{ width: '100%' }}
              maxLength={10}
              value={currency}
              onChange={(e) => setCurrency(e.target.value)}
              disabled={priceAmount.trim() === ''}
            />
          </div>
          <div className="field">
            <label className="label" htmlFor="effective_from">Effective from</label>
            <input id="effective_from" className="input" style={{ width: '100%' }} type="date" value={effectiveFrom} onChange={(e) => setEffectiveFrom(e.target.value)} />
          </div>
        </div>
        <div className="field" style={{ marginTop: 16 }}>
          <label className="label">Products in this package (same level only — membership, no quantity)</label>
          {products.length === 0 ? <p className="text-muted">No current products configured for this level yet.</p> : null}
          {products.map((p) => (
            <label key={p.entity_id} style={{ display: 'block', marginTop: 4 }}>
              <input type="checkbox" checked={selected.has(p.entity_id)} onChange={() => toggleItem(p.entity_id)} />{' '}
              {p.code} — {p.name}
            </label>
          ))}
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Saving…' : isPrepare ? 'Prepare version' : 'Create package'}
          </button>
          <Link className="btn btn-secondary" to={back()}>Cancel</Link>
        </div>
      </form>
    </div>
  )
}
