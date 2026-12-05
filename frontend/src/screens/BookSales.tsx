import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  api,
  type BookProductVersion,
  type Enrollment,
  type FinanceBookSale,
  type FinanceBookSaleItemPayload,
  type Group,
  type Student,
} from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'
import { fetchAllPages } from '../api/pagination'
import { studentDisplayName } from '../api/studentSearch'
import { fmtDA } from '../api/financeFormat'

// S5 (F-DP-04) — Book Sales. A sale is one financial obligation recorded
// against the enrollment's existing ACTIVE contract and expressed as a
// BOOKS-only invoice. There is NO stock movement and NO catalogue price:
// the unit price is captured per line from the operator. A product must be
// a current version of the enrollment group's level (server-validated);
// no ACTIVE contract is a 409, never a silent invoice on nothing.

interface DraftItem {
  product_entity_id: string
  quantity: string
  unit_amount: string
}

const emptyItem = (): DraftItem => ({ product_entity_id: '', quantity: '1', unit_amount: '' })

export default function BookSales() {
  const { user } = useAuth()
  const canView = user?.permissions?.includes('finance.book_sale_view') ?? false
  const canCreate = user?.permissions?.includes('finance.book_sale_create') ?? false
  const canViewEnrollments = user?.permissions?.includes('enrollments.view') ?? false
  const canViewStudents = user?.permissions?.includes('students.view') ?? false
  const canViewGroups = user?.permissions?.includes('groups.view') ?? false

  const [sales, setSales] = useState<FinanceBookSale[] | null>(null)
  const [enrollments, setEnrollments] = useState<Enrollment[]>([])
  const [students, setStudents] = useState<Student[]>([])
  const [groups, setGroups] = useState<Group[]>([])
  const [products, setProducts] = useState<BookProductVersion[]>([])
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  const [enrollmentId, setEnrollmentId] = useState('')
  const [items, setItems] = useState<DraftItem[]>([emptyItem()])
  const [busy, setBusy] = useState(false)
  const [productsLoading, setProductsLoading] = useState(false)

  const loadSales = async () => {
    const r = await api.listBookSales()
    if (r.ok && Array.isArray(r.data)) setSales(r.data)
    else setSales([])
  }

  useEffect(() => {
    if (!canView) return
    const load = async () => {
      setError(null)
      const [e, st, g] = await Promise.all([
        canViewEnrollments
          ? fetchAllPages<Enrollment>('/api/v1/enrollments')
          : api.noop<Enrollment[]>(),
        canViewStudents ? fetchAllPages<Student>('/api/v1/students') : api.noop<Student[]>(),
        canViewGroups ? fetchAllPages<Group>('/api/v1/groups') : api.noop<Group[]>(),
      ])
      if (e.ok && Array.isArray(e.data)) setEnrollments(e.data)
      if (st.ok && Array.isArray(st.data)) setStudents(st.data)
      if (g.ok && Array.isArray(g.data)) setGroups(g.data)
      await loadSales()
    }
    void load()
  }, [canView, canViewEnrollments, canViewStudents, canViewGroups])

  const maps = useMemo(() => {
    const enrollmentById = new Map(enrollments.map((e) => [e.id, e]))
    const studentById = new Map(students.map((s) => [s.id, s]))
    const groupById = new Map(groups.map((g) => [g.id, g]))
    return { enrollmentById, studentById, groupById }
  }, [enrollments, students, groups])

  const selectedEnrollment = enrollmentId ? maps.enrollmentById.get(enrollmentId) : undefined
  const selectedGroup = selectedEnrollment
    ? maps.groupById.get(selectedEnrollment.current_group_id ?? selectedEnrollment.group_id ?? '')
    : undefined
  // The backend resolves the group level (the sale's rule); this is the same
  // coordinate used to offer that level's current products.
  const levelId = selectedGroup?.level_id ?? selectedEnrollment?.level_id ?? null

  useEffect(() => {
    if (!levelId) {
      setProducts([])
      return
    }
    let cancelled = false
    const loadProducts = async () => {
      setProductsLoading(true)
      const r = await api.get<BookProductVersion[]>(
        `/api/v1/book-products?level_id=${encodeURIComponent(levelId)}`,
      )
      if (cancelled) return
      setProducts(r.ok && Array.isArray(r.data) ? r.data : [])
      setProductsLoading(false)
    }
    void loadProducts()
    return () => {
      cancelled = true
    }
  }, [levelId])

  if (!canView) {
    return <EmptyState title="No access" hint={permissionDenied('finance.book_sale_view', { contact: true })} />
  }

  const enrollmentLabel = (e: Enrollment) => {
    const student = maps.studentById.get(e.student_id)
    const group = maps.groupById.get(e.current_group_id ?? e.group_id ?? '')
    return [
      student ? studentDisplayName(student) : 'Student',
      group ? group.code : e.level_id ? 'Level set' : '',
      e.enrollment_number ?? '',
    ]
      .filter(Boolean)
      .join(' · ')
  }

  const studentLabel = (sale: FinanceBookSale) => {
    const student = maps.studentById.get(sale.student_id)
    return student ? studentDisplayName(student) : 'Student'
  }

  const setItem = (index: number, patch: Partial<DraftItem>) => {
    setItems((prev) => prev.map((item, i) => (i === index ? { ...item, ...patch } : item)))
  }

  const removeItem = (index: number) => {
    setItems((prev) => (prev.length === 1 ? [emptyItem()] : prev.filter((_, i) => i !== index)))
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setNotice(null)
    if (!enrollmentId) {
      setError('Choose the enrollment this sale belongs to.')
      return
    }
    const payloadItems: FinanceBookSaleItemPayload[] = []
    for (const item of items) {
      if (!item.product_entity_id) {
        setError('Every line needs a book product.')
        return
      }
      const quantity = Number(item.quantity)
      if (!Number.isInteger(quantity) || quantity < 1) {
        setError('Quantity must be a positive whole number.')
        return
      }
      const unit = Number(item.unit_amount)
      if (item.unit_amount.trim() === '' || Number.isNaN(unit) || unit < 0) {
        setError('Unit price must be zero or a positive amount.')
        return
      }
      payloadItems.push({
        product_entity_id: item.product_entity_id,
        quantity,
        unit_amount: unit,
      })
    }
    if (payloadItems.reduce((sum, item) => sum + item.quantity * item.unit_amount, 0) <= 0) {
      // A sale is a financial obligation; the server rejects a zero total
      // (it would produce a BOOKS invoice with no components).
      setError('The sale total must be greater than zero.')
      return
    }
    setBusy(true)
    const r = await api.recordBookSale({ enrollment_id: enrollmentId, items: payloadItems })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Book sale failed. Nothing was invoiced.')
      return
    }
    setNotice(`Book sale recorded — invoice ${r.data.invoice_id.slice(0, 8)} for ${fmtDA(r.data.total_amount)}`)
    setEnrollmentId('')
    setItems([emptyItem()])
    await loadSales()
  }

  const total = items.reduce((sum, item) => {
    const q = Number(item.quantity)
    const u = Number(item.unit_amount)
    return Number.isFinite(q) && Number.isFinite(u) ? sum + q * u : sum
  }, 0)

  return (
    <div>
      <div className="card-header"><h1>Book Sales</h1></div>
      <p className="text-muted" style={{ fontSize: 'var(--text-sm)', marginBottom: 12 }}>
        Books sold on an existing enrollment contract. Each sale becomes its own BOOKS invoice;
        the price is what the operator captures here, never a catalogue figure.
      </p>

      {notice ? <div className="alert alert-success">{notice}</div> : null}
      {error ? <ErrorState message={error} /> : null}
      {!sales && !error ? <LoadingState label="Loading book sales…" /> : null}

      {canCreate ? (
        <div className="card" style={{ marginBottom: 16 }}>
          <h3>Record a book sale</h3>
          {!canViewEnrollments ? (
            <p className="text-muted">
              {permissionDenied('enrollments.view')} A sale must name the enrollment it belongs to.
            </p>
          ) : (
            <form onSubmit={submit}>
              <div className="detail-grid">
                <div className="field" style={{ gridColumn: '1 / -1' }}>
                  <label className="label" htmlFor="sale_enrollment">Enrollment</label>
                  <select
                    id="sale_enrollment"
                    className="select"
                    style={{ width: '100%' }}
                    value={enrollmentId}
                    onChange={(e) => setEnrollmentId(e.target.value)}
                  >
                    <option value="">Select enrollment</option>
                    {enrollments.map((e) => (
                      <option key={e.id} value={e.id}>{enrollmentLabel(e)}</option>
                    ))}
                  </select>
                  {selectedEnrollment ? (
                    levelId ? null : (
                      <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                        This enrollment has no group level; its books cannot be resolved.
                      </p>
                    )
                  ) : null}
                </div>
              </div>

              {enrollmentId ? (
                <>
                  <h4 style={{ marginTop: 12 }}>Lines</h4>
                  {productsLoading ? <p className="text-muted">Loading books for this level…</p> : null}
                  {!productsLoading && products.length === 0 && levelId ? (
                    <p className="text-muted">No current book products configured for this level.</p>
                  ) : null}
                  {items.map((item, index) => (
                    <div key={index} className="detail-grid" style={{ alignItems: 'end', marginBottom: 8 }}>
                      <div className="field">
                        <label className="label" htmlFor={`sale_product_${index}`}>Book</label>
                        <select
                          id={`sale_product_${index}`}
                          className="select"
                          style={{ width: '100%' }}
                          value={item.product_entity_id}
                          onChange={(e) => setItem(index, { product_entity_id: e.target.value })}
                        >
                          <option value="">Select book</option>
                          {products.map((p) => (
                            <option key={p.entity_id} value={p.entity_id}>{p.code} · {p.name}</option>
                          ))}
                        </select>
                      </div>
                      <div className="field">
                        <label className="label" htmlFor={`sale_qty_${index}`}>Quantity</label>
                        <input
                          id={`sale_qty_${index}`}
                          className="input"
                          style={{ width: '100%' }}
                          type="number"
                          min={1}
                          step={1}
                          value={item.quantity}
                          onChange={(e) => setItem(index, { quantity: e.target.value })}
                        />
                      </div>
                      <div className="field">
                        <label className="label" htmlFor={`sale_unit_${index}`}>Unit price</label>
                        <input
                          id={`sale_unit_${index}`}
                          className="input"
                          style={{ width: '100%' }}
                          type="number"
                          min={0}
                          step="0.01"
                          value={item.unit_amount}
                          onChange={(e) => setItem(index, { unit_amount: e.target.value })}
                        />
                      </div>
                      <div className="field">
                        <button
                          type="button"
                          className="btn btn-secondary"
                          onClick={() => removeItem(index)}
                          aria-label={`Remove line ${index + 1}`}
                        >
                          Remove
                        </button>
                      </div>
                    </div>
                  ))}
                  <div className="toolbar" style={{ padding: 0, flexWrap: 'wrap' }}>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => setItems((prev) => [...prev, emptyItem()])}
                    >
                      + Add line
                    </button>
                    <span className="text-muted">Sale total: <strong>{fmtDA(total)}</strong></span>
                  </div>
                </>
              ) : null}

              <div className="toolbar" style={{ marginTop: 12 }}>
                <button className="btn btn-primary" type="submit" disabled={busy || !enrollmentId}>
                  {busy ? 'Recording…' : 'Record book sale'}
                </button>
              </div>
            </form>
          )}
        </div>
      ) : null}

      <h2>Recorded sales</h2>
      {sales && sales.length === 0 ? (
        <EmptyState title="No book sales" hint={canCreate ? 'Record the first sale above.' : undefined} />
      ) : null}
      {sales && sales.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr>
                <th>Sold at</th>
                <th>Student</th>
                <th>Items</th>
                <th style={{ textAlign: 'right' }}>Total</th>
                <th>Invoice</th>
              </tr>
            </thead>
            <tbody>
              {sales.map((sale) => (
                <tr key={sale.id}>
                  <td>{new Date(sale.sold_at).toLocaleString()}</td>
                  <td>{studentLabel(sale)}</td>
                  <td>{sale.items.map((i) => `${i.product_name} ×${i.quantity}`).join(', ')}</td>
                  <td style={{ textAlign: 'right' }}>{fmtDA(sale.total_amount)}</td>
                  <td><Link to={`/finance/invoices/${sale.invoice_id}`}>View invoice</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}
