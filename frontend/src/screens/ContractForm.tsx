import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import {
  api,
  type Enrollment,
  type FinanceContract,
  type FinanceContractPayload,
  type Student,
} from '../api/client'
import { studentDisplayName } from '../api/studentSearch'
import { fetchAllPages } from '../api/pagination'
import { EmptyState, ErrorState, STATUS_LABELS } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// Contract create form — mirrors the certified ContractCreate
// (extra=forbid): enrollment_id*, currency (default DZD), base_amount*
// (ge 0), discount_amount (default 0), registration_fee (default 0),
// monthly_amount optional (ADR-048), due_date*. total = base - discount +
// fee must be >= 0 (backend re-validates). Creating a contract also issues
// its first invoice (backend behavior); with a monthly amount that invoice
// is the pro-rated current period plus the one-time registration fee.
//
// ACT-29 (Enrollment V2) — this screen is the RECEIVING END of the enrollment →
// finance handoff, and the handoff is a link, never a call. Enrolling a student
// creates no contract, no invoice and no payment; someone with the finance
// claims opens this form afterwards, from `/finance/contracts/new?enrollment_id=`,
// and decides the amounts. What changed here:
//   * the enrollment named in the query string is preselected and read by id, so
//     it resolves even when it is not on the first page of the list;
//   * the enrollment's status reads as a word, not as its enum token;
//   * both claims the command needs are checked up front — ADR-035 §10 makes
//     creating a contract the invoice issuance, so `finance.invoice_create` is
//     required too, and saying so beats a 403 the operator cannot read;
//   * an enrollment that already has a contract says so and links to it, rather
//     than sending a duplicate the backend rejects with a raw id in the message.
// What did NOT change: no price is suggested, computed or remembered. Pricing
// ownership, billing cadence, discount policy and the payer model are all
// undecided (GD-8 / CR-13 / OD-8), so every amount below is typed by a human.

export default function ContractForm() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('finance.contract_create') ?? false
  const canIssueInvoice = user?.permissions?.includes('finance.invoice_create') ?? false
  const canLoadEnrollments = user?.permissions?.includes('enrollments.view') ?? false
  const canViewStudents = user?.permissions?.includes('students.view') ?? false
  const canViewContract = user?.permissions?.includes('finance.contract_view') ?? false

  // ACT-29 — the enrollment handed off from the enrollment card. It is a
  // preselection, not a lock: the operator may still choose another one.
  const [searchParams] = useSearchParams()
  const handedOffEnrollmentId = searchParams.get('enrollment_id') ?? ''

  const [enrollments, setEnrollments] = useState<Enrollment[]>([])
  const [students, setStudents] = useState<Student[]>([])
  const [handedOff, setHandedOff] = useState<Enrollment | null>(null)
  const [existingContract, setExistingContract] = useState<FinanceContract | null>(null)
  const [enrollmentId, setEnrollmentId] = useState(handedOffEnrollmentId)
  const [currency, setCurrency] = useState('DZD')
  const [baseAmount, setBaseAmount] = useState('')
  const [discount, setDiscount] = useState('0')
  // P2 — a discount is never silent: the reason is required when the
  // amount is above zero (the backend rejects it with 422 otherwise).
  const [discountReason, setDiscountReason] = useState('')
  const [fee, setFee] = useState('0')
  const [monthly, setMonthly] = useState('')
  const [dueDate, setDueDate] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!canLoadEnrollments) return
    const load = async () => {
      const [e, st] = await Promise.all([
        fetchAllPages<Enrollment>('/api/v1/enrollments'),
        canViewStudents ? fetchAllPages<Student>('/api/v1/students') : api.noop<Student[]>(),
      ])
      if (e.ok) setEnrollments(e.data ?? [])
      if (st.ok && Array.isArray(st.data)) setStudents(st.data)
    }
    void load()
  }, [canLoadEnrollments, canViewStudents])

  // ACT-29 — the handed-off enrollment is read by id, so the link resolves
  // even when the enrollment was created after this page loaded its lists (the
  // paged read above walks every page, but it is a snapshot, not a subscription).
  useEffect(() => {
    if (!handedOffEnrollmentId || !canLoadEnrollments) return
    void api.get<Enrollment>(`/api/v1/enrollments/${handedOffEnrollmentId}`).then((r) => {
      if (r.ok && r.data && typeof r.data.id === 'string') setHandedOff(r.data)
    })
  }, [handedOffEnrollmentId, canLoadEnrollments])

  // One contract per enrollment (ADR-035 §5 — a second attempt is a CONFLICT
  // whose message carries the raw id). Where the claim allows the read, say it
  // before the operator types an amount.
  useEffect(() => {
    if (!enrollmentId || !canViewContract) {
      setExistingContract(null)
      return
    }
    void api.getContractByEnrollment(enrollmentId).then((r) => {
      setExistingContract(r.ok && r.data && typeof r.data.id === 'string' ? r.data : null)
    })
  }, [enrollmentId, canViewContract])

  const studentById = new Map(students.map((st) => [st.id, st]))
  // The handed-off enrollment first: it is the one the operator came here for.
  const options = handedOff && !enrollments.some((en) => en.id === handedOff.id)
    ? [handedOff, ...enrollments]
    : enrollments
  // What an enrollment IS, in words: whose it is, at which level, in which
  // state. P-11 — the state reads as a word here too, never as its enum token.
  const enrollmentDescription = (en: Enrollment): string => {
    const student = studentById.get(en.student_id)
    const level = [en.level_code, en.level_name].filter(Boolean).join(' ')
    const state = en.status ? STATUS_LABELS[en.status] ?? en.status : ''
    return [student ? studentDisplayName(student) : '', level, state].filter(Boolean).join(' · ')
  }
  // The picker needs something to click even when the student read is not
  // permitted, so there the number stands in for the name. Where the name is
  // known the number is left out — it is a filing reference, not an identity.
  const enrollmentLabel = (en: Enrollment): string => {
    const stand_in = studentById.has(en.student_id) ? '' : (en.enrollment_number ?? 'Enrollment')
    return [stand_in, enrollmentDescription(en)].filter(Boolean).join(' · ')
  }

  if (!canCreate) {
    return <EmptyState title="No access" hint={permissionDenied('finance.contract_create', { contact: true })} />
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
    const monthlyValue = monthly.trim() === '' ? null : Number(monthly)
    if (monthlyValue !== null && (Number.isNaN(monthlyValue) || monthlyValue < 0)) {
      setError('Monthly amount must be a non-negative number, or left empty.')
      return
    }
    if (base - disc + regFee < 0) {
      setError('Total (base − discount + fee) cannot be negative.')
      return
    }
    if (disc > 0 && discountReason.trim() === '') {
      setError('A discount needs a reason — say why it was granted.')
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
    if (disc > 0) payload.discount_reason = discountReason.trim()
    if (monthlyValue !== null) payload.monthly_amount = monthlyValue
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
          {permissionDenied('enrollments.view')} A contract is written against an
          enrollment, so the list cannot be offered without it.
        </div>
      ) : null}
      {/* ACT-29 — the two claims this one command needs. Creating the contract
          IS issuing its first invoice (ADR-035 §10), so the missing claim is
          named here instead of arriving as a 403 the operator cannot read. */}
      {!canIssueInvoice ? (
        <div className="alert alert-info" role="note">
          Creating a contract also issues its first invoice.{' '}
          {permissionDenied('finance.invoice_create', { contact: true })}
        </div>
      ) : null}
      {/* The handoff, acknowledged: the enrollment already exists and nothing
          about it is being changed here. */}
      {handedOff ? (
        <div className="alert alert-info" role="note">
          Handed off from{' '}
          {handedOff.enrollment_number ? `enrollment ${handedOff.enrollment_number}` : 'an existing enrollment'}
          {enrollmentDescription(handedOff) ? ` — ${enrollmentDescription(handedOff)}` : ''}. The amounts
          below are decided here: nothing about the enrollment itself changes, and no price is suggested.
        </div>
      ) : null}
      {existingContract ? (
        <div className="alert alert-info" role="note">
          This enrollment already has a contract.{' '}
          <Link to={`/finance/contracts/${existingContract.id}`}>Open it</Link>{' '}
          instead of creating a second one.
        </div>
      ) : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="enrollment_id">Enrollment</label>
            <select id="enrollment_id" className="select" style={{ width: '100%' }} value={enrollmentId} onChange={(e) => setEnrollmentId(e.target.value)}>
              <option value="">Select enrollment</option>
              {options.map((en) => (
                <option key={en.id} value={en.id}>{enrollmentLabel(en)}</option>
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
            <label className="label" htmlFor="discount_reason">
              Discount reason {discount && Number(discount) > 0 ? '(required)' : '(only if discounted)'}
            </label>
            <input id="discount_reason" className="input" style={{ width: '100%' }} maxLength={300} value={discountReason} onChange={(e) => setDiscountReason(e.target.value)} placeholder="Why this discount was granted" />
          </div>
          <div className="field">
            <label className="label" htmlFor="fee">Registration fee</label>
            <input id="fee" className="input" style={{ width: '100%' }} type="number" min={0} step="0.01" value={fee} onChange={(e) => setFee(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="monthly_amount">Monthly amount (optional)</label>
            <input id="monthly_amount" className="input" style={{ width: '100%' }} type="number" min={0} step="0.01" value={monthly} onChange={(e) => setMonthly(e.target.value)} placeholder="Leave empty for the legacy one-shot invoice" />
          </div>
          <div className="field">
            <label className="label" htmlFor="due_date">Due date</label>
            <input id="due_date" className="input" style={{ width: '100%' }} type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
          </div>
        </div>
        <p className="text-muted" style={{ marginTop: 12, fontSize: 13 }}>
          If the enrollment&apos;s group assigns a priced book package, the package fee is captured
          automatically on the contract and billed once in the first invoice. It is a fixed price,
          never reduced by the discount.
        </p>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button
            className="btn btn-primary"
            type="submit"
            disabled={busy || !canLoadEnrollments || !canIssueInvoice || existingContract !== null}
          >
            {busy ? 'Saving…' : 'Create contract'}
          </button>
          <Link className="btn btn-secondary" to="/finance/contracts">Cancel</Link>
        </div>
      </form>
    </div>
  )
}
