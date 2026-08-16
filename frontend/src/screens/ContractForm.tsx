import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, type Enrollment, type FinanceContractPayload } from '../api/client'
import { EmptyState, ErrorState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Contract create form — mirrors the certified ContractCreate
// (extra=forbid): enrollment_id*, currency (default DZD), base_amount*
// (ge 0), discount_amount (default 0), registration_fee (default 0),
// due_date*. total = base - discount + fee must be >= 0 (backend
// re-validates). Creating a contract also issues its first invoice
// (backend behavior).

export default function ContractForm() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('finance.contract_create') ?? false
  const canLoadEnrollments = user?.permissions?.includes('enrollments.view') ?? false

  const [enrollments, setEnrollments] = useState<Enrollment[]>([])
  const [enrollmentId, setEnrollmentId] = useState('')
  const [currency, setCurrency] = useState('DZD')
  const [baseAmount, setBaseAmount] = useState('')
  const [discount, setDiscount] = useState('0')
  const [fee, setFee] = useState('0')
  const [dueDate, setDueDate] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!canLoadEnrollments) return
    const load = async () => {
      const e = await api.get<Enrollment[]>('/api/v1/enrollments')
      if (e.ok) setEnrollments(e.data ?? [])
    }
    void load()
  }, [canLoadEnrollments])

  if (!canCreate) {
    return <EmptyState title="No access" hint="You need finance.contract_create to create contracts." />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    const base = Number(baseAmount)
    const disc = Number(discount || 0)
    const regFee = Number(fee || 0)
    if (!enrollmentId) { setError('Enrollment is required.'); return }
    if (baseAmount.trim() === '' || Number.isNaN(base) || base < 0) {
      setError('Base amount must be a non-negative number.')
      return
    }
    if (Number.isNaN(disc) || disc < 0 || Number.isNaN(regFee) || regFee < 0) {
      setError('Discount and fee must be non-negative numbers.')
      return
    }
    if (base - disc + regFee < 0) {
      setError('Total (base − discount + fee) cannot be negative.')
      return
    }
    if (!dueDate) { setError('Due date is required.'); return }
    const payload: FinanceContractPayload = {
      enrollment_id: enrollmentId,
      currency: currency.trim() === '' ? 'DZD' : currency.trim(),
      base_amount: base,
      discount_amount: disc,
      registration_fee: regFee,
      due_date: dueDate,
    }
    setBusy(true)
    const r = await api.createContract(payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Failed to create contract')
      return
    }
    navigate(`/finance/contracts/${r.data.id}`, { replace: true })
  }

  return (
    <div>
      <Link to="/finance/contracts">← Contracts</Link>
      <h1 style={{ marginTop: 8 }}>New contract</h1>
      {error ? <ErrorState message={error} /> : null}
      {!canLoadEnrollments ? (
        <div className="alert alert-info" role="note">
          You need enrollments.view to load the enrollment list required by the backend contract.
        </div>
      ) : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="enrollment_id">Enrollment</label>
            <select id="enrollment_id" className="select" style={{ width: '100%' }} value={enrollmentId} onChange={(e) => setEnrollmentId(e.target.value)}>
              <option value="">Select enrollment</option>
              {enrollments.map((en) => (
                <option key={en.id} value={en.id}>{en.id.slice(0, 8)} · {en.status}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="currency">Currency</label>
            <input id="currency" className="input" style={{ width: '100%' }} maxLength={10} value={currency} onChange={(e) => setCurrency(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="base_amount">Base amount</label>
            <input id="base_amount" className="input" style={{ width: '100%' }} type="number" min={0} step="0.01" value={baseAmount} onChange={(e) => setBaseAmount(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="discount">Discount</label>
            <input id="discount" className="input" style={{ width: '100%' }} type="number" min={0} step="0.01" value={discount} onChange={(e) => setDiscount(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="fee">Registration fee</label>
            <input id="fee" className="input" style={{ width: '100%' }} type="number" min={0} step="0.01" value={fee} onChange={(e) => setFee(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="due_date">Due date</label>
            <input id="due_date" className="input" style={{ width: '100%' }} type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy || !canLoadEnrollments}>
            {busy ? 'Saving…' : 'Create contract'}
          </button>
          <Link className="btn btn-secondary" to="/finance/contracts">Cancel</Link>
        </div>
      </form>
    </div>
  )
}
