import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  api,
  type ApiResult,
  type Enrollment,
  type FinancePaymentPayload,
  type Student,
  type StudentAccount,
  type Subject,
  type Program,
  type LevelRef,
  type Group,
} from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'
import { studentDisplayName } from '../api/studentSearch'
import {
  fmtDA,
  financeStatusFrom,
  financeStatusLabel,
  METHOD_LABEL,
  type FinStatus,
} from '../api/financeFormat'

// CAP-02: the list endpoints accept ``limit``/``offset`` and default to 20 rows.
// A single call therefore returns a *prefix* of the tenant's rows — correct on a
// small dataset, silently dropping the newest enrolment once the tenant grows
// past the default. Since account cards resolve their student name through the
// enrolment, a dropped enrolment renders as "—" rather than as an error.
//
// Walking the offsets until a short page comes back makes the result
// independent of tenant size. PAGE_SIZE is the endpoint's own maximum: a batch
// size, not a business cap.
const PAGE_SIZE = 100

async function fetchAllPages<T>(path: string): Promise<ApiResult<T[]>> {
  const rows: T[] = []
  for (let offset = 0; ; offset += PAGE_SIZE) {
    const page = await api.get<T[]>(path, { limit: PAGE_SIZE, offset })
    if (!page.ok) return page
    const batch = Array.isArray(page.data) ? page.data : []
    rows.push(...batch)
    if (batch.length < PAGE_SIZE) return { ...page, data: rows }
  }
}

// Operatonal Finance UX — Student Account landing.
// Human-readable roll-up: STUENT → ACCOUNT → CONTRACT → PAYMENT → RECEIPT.
// Every student contract is shown separately (no cross-contract merging). All
// money is displayed as "60,000 DA". UUIDs are never primary labels.
//
// ACT-11: the money arrives already summed from GET /finance/student-accounts.
// This screen no longer walks nested invoice arrays to total anything; it reads
// three figures per contract and formats them. The status label stays a display
// derivation over paid and remaining, because the backend owns no such field.
// There is no Overpaid option below: F-4 makes overpayment impossible, so the
// state was unreachable and offering a filter for it claimed a capability.

const FIN_STATUS_FILTERS: { value: 'ALL' | FinStatus; label: string }[] = [
  { value: 'ALL', label: 'All' },
  { value: 'UNPAID', label: 'Unpaid' },
  { value: 'PARTIALLY_PAID', label: 'Partially paid' },
  { value: 'PAID', label: 'Paid' },
]

interface AccountRow {
  account: StudentAccount
  enrollment: Enrollment | null
  student: Student | null
}

export default function StudentAccounts() {
  const { user } = useAuth()
  const canView = user?.permissions?.includes('finance.contract_view') ?? false
  const canRecord = user?.permissions?.includes('finance.payment_record') ?? false
  const canViewStudents = user?.permissions?.includes('students.view') ?? false
  const canViewEnrollments = user?.permissions?.includes('enrollments.view') ?? false

  const [accounts, setAccounts] = useState<StudentAccount[] | null>(null)
  const [enrollments, setEnrollments] = useState<Enrollment[]>([])
  const [students, setStudents] = useState<Student[]>([])
  const [subjects, setSubjects] = useState<Subject[]>([])
  const [programs, setPrograms] = useState<Program[]>([])
  const [levels, setLevels] = useState<LevelRef[]>([])
  const [groups, setGroups] = useState<Group[]>([])
  const [query, setQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState<'ALL' | FinStatus>('ALL')
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  // Add-payment dialog state (per contract/invoice).
  const [paying, setPaying] = useState<AccountRow | null>(null)
  const [payAmount, setPayAmount] = useState('')
  const [payMethod, setPayMethod] = useState('CASH')
  const [payReference, setPayReference] = useState('')
  const [payBusy, setPayBusy] = useState(false)
  const [payError, setPayError] = useState<string | null>(null)

  useEffect(() => {
    if (!canView) return
    const load = async () => {
      setError(null)
      const [c, e, st, su, pr, lv, g] = await Promise.all([
        api.listStudentAccounts(),
        canViewEnrollments ? fetchAllPages<Enrollment>('/api/v1/enrollments') : api.noop<Enrollment[]>(),
        canViewStudents ? fetchAllPages<Student>('/api/v1/students') : api.noop<Student[]>(),
        api.get<Subject[]>('/api/v1/subjects'),
        api.get<Program[]>('/api/v1/programs'),
        api.get<LevelRef[]>('/api/v1/levels'),
        api.get<Group[]>('/api/v1/groups', { limit: 100 }),
      ])
      const failed = [c, e, st, su, pr, lv, g].filter((r) => !r.ok)
      if (failed.length > 0) {
        setError(failed.map((r) => r.error?.message ?? `HTTP ${r.status}`).join('; '))
      }
      if (c.ok && Array.isArray(c.data)) setAccounts(c.data)
      if (e.ok && Array.isArray(e.data)) setEnrollments(e.data)
      if (st.ok && Array.isArray(st.data)) setStudents(st.data)
      if (su.ok && Array.isArray(su.data)) setSubjects(su.data)
      if (pr.ok && Array.isArray(pr.data)) setPrograms(pr.data)
      if (lv.ok && Array.isArray(lv.data)) setLevels(lv.data)
      if (g.ok && Array.isArray(g.data)) setGroups(g.data)
    }
    void load()
  }, [canView, canViewEnrollments, canViewStudents])

  const maps = useMemo(() => {
    const enrollmentById = new Map(enrollments.map((e) => [e.id, e]))
    const studentById = new Map(students.map((s) => [s.id, s]))
    const subjectById = new Map(subjects.map((s) => [s.id, s.name]))
    const programById = new Map(programs.map((p) => [p.id, p.name]))
    const levelById = new Map(levels.map((l) => [l.id, l]))
    const groupById = new Map(groups.map((g) => [g.id, g]))
    return { enrollmentById, studentById, subjectById, programById, levelById, groupById }
  }, [enrollments, students, subjects, programs, levels, groups])

  // One row per contract, exactly as the aggregate returns them
  // (multi-enrollment = separate rows, never merged). The join below is for
  // names and academic context only — no money is derived on this side.
  const rows = useMemo<AccountRow[]>(() => {
    if (!accounts) return []
    return accounts.map((account) => {
      const enrollment = maps.enrollmentById.get(account.enrollment_id) ?? null
      const student = enrollment ? (maps.studentById.get(enrollment.student_id) ?? null) : null
      return { account, enrollment, student }
    })
  }, [accounts, maps])

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    return rows.filter((r) => {
      const name = r.student ? studentDisplayName(r.student).toLowerCase() : ''
      const matchQuery = !q || name.includes(q) || (r.student?.student_code ?? '').toLowerCase().includes(q)
      if (!matchQuery) return false
      if (statusFilter === 'ALL') return true
      return financeStatusFrom(Number(r.account.paid_amount), Number(r.account.remaining_amount)) === statusFilter
    })
  }, [rows, query, statusFilter])

  if (!canView) return <EmptyState title="No access" hint={permissionDenied('finance.contract_view', { contact: true })} />

  const openPayment = (r: AccountRow) => {
    setPaying(r); setPayAmount(''); setPayMethod('CASH'); setPayReference(''); setPayError(null)
  }

  const confirmPayment = async () => {
    if (!paying) return
    setPayError(null)
    const amount = Number(payAmount)
    if (payAmount.trim() === '' || Number.isNaN(amount) || amount <= 0) {
      setPayError('Please enter a payment amount greater than zero.')
      return
    }
    const invoiceId = paying.account.invoice_id
    if (!invoiceId) { setPayError('This contract has no invoice to pay against.'); return }
    const remaining = Number(paying.account.invoice_balance ?? 0)
    if (amount > remaining) {
      setPayError(`The payment (${fmtDA(amount)}) exceeds the remaining balance (${fmtDA(remaining)}).`)
      return
    }
    const payload: FinancePaymentPayload = {
      amount,
      method: payMethod as FinancePaymentPayload['method'],
      reference: payReference.trim() === '' ? null : payReference.trim(),
    }
    setPayBusy(true)
    const r = await api.recordPayment(invoiceId, payload)
    setPayBusy(false)
    if (!r.ok || !r.data) {
      setPayError(r.error?.message ?? 'Payment failed. No money was taken.')
      return
    }
    setNotice('Payment recorded')
    setPaying(null)
    // refresh accounts
    const rc = await api.listStudentAccounts()
    if (rc.ok) setAccounts(rc.data ?? [])
  }

  return (
    <div>
      <div className="card-header"><h1>Student Accounts</h1></div>
      <p className="text-muted" style={{ fontSize: 'var(--text-sm)', marginBottom: 12 }}>
        Student-centric finance — each row is one student&apos;s contract.
      </p>

      {notice ? <div className="alert alert-success">{notice}</div> : null}
      {error ? <ErrorState message={error} /> : null}
      {!accounts && !error ? <LoadingState label="Loading student accounts…" /> : null}

      {/* Search + status filter */}
      <div className="toolbar" style={{ flexWrap: 'wrap', gap: 8, padding: 0 }}>
        <input
          className="input"
          style={{ flex: '1 1 240px', maxWidth: 360 }}
          placeholder="Search student…"
          aria-label="Search student"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <select className="select" aria-label="Filter by status" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value as 'ALL' | FinStatus)}>
          {FIN_STATUS_FILTERS.map((f) => (<option key={f.value} value={f.value}>{f.label}</option>))}
        </select>
      </div>
      {students.length >= 100 ? (
        <p className="text-muted" role="note" style={{ fontSize: 'var(--text-xs)', marginTop: 4 }}>
          Name search covers the first 100 students loaded — open Students for a full search.
        </p>
      ) : null}

      {accounts && accounts.length === 0 ? (
        <EmptyState title="No contracts found" hint="Contracts appear after enrollments are created." />
      ) : null}
      {filtered.length === 0 && accounts && accounts.length > 0 ? (
        <EmptyState title="No accounts match your search / filter" hint="Clear the search or choose a different status." />
      ) : null}

      {filtered.length > 0 ? (
        <div className="account-cards">
          {filtered.map((r) => (
            <AccountCard
              key={r.account.contract_id}
              row={r}
              maps={maps}
              canRecord={canRecord}
              onPay={() => openPayment(r)}
            />
          ))}
        </div>
      ) : null}

      {paying ? (
        <PaymentDialog
          row={paying}
          amount={payAmount}
          setAmount={setPayAmount}
          method={payMethod}
          setMethod={setPayMethod}
          reference={payReference}
          setReference={setPayReference}
          busy={payBusy}
          error={payError}
          onCancel={() => setPaying(null)}
          onConfirm={() => void confirmPayment()}
        />
      ) : null}
    </div>
  )
}

interface Maps {
  enrollmentById: Map<string, Enrollment>
  studentById: Map<string, Student>
  subjectById: Map<string, string>
  programById: Map<string, string>
  levelById: Map<string, LevelRef>
  groupById: Map<string, Group>
}

function AccountCard({ row, maps, canRecord, onPay }: {
  row: AccountRow
  maps: Maps
  canRecord: boolean
  onPay: () => void
}) {
  const { account, enrollment, student } = row
  const total = Number(account.total_amount)
  const remaining = Number(account.remaining_amount)
  const paid = Number(account.paid_amount)
  const status = financeStatusFrom(paid, remaining)

  const subject = enrollment?.subject_id ? maps.subjectById.get(enrollment.subject_id) : undefined
  const program = enrollment?.program_id ? maps.programById.get(enrollment.program_id) : undefined
  const level = enrollment?.level_id ? maps.levelById.get(enrollment.level_id) : undefined
  const group = enrollment ? (enrollment.group_id ?? enrollment.current_group_id ? maps.groupById.get((enrollment.group_id ?? enrollment.current_group_id) as string) : undefined) : undefined

  return (
    <div className="account-card">
      <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, alignItems: 'flex-start' }}>
        <div>
          <div style={{ fontWeight: 700 }}>
            {student ? (
              <Link to={`/students/${student.id}`}>{studentDisplayName(student)}</Link>
            ) : (maps.studentById.size ? '—' : 'Student')}
          </div>
          {student?.first_name_ar || student?.last_name_ar ? (
            <div dir="rtl" lang="ar" className="text-muted">{student.first_name_ar} {student.last_name_ar}</div>
          ) : null}
        </div>
        <StatusBadge status={status} label={financeStatusLabel(status)} />
      </div>

      <div className="text-muted" style={{ fontSize: 'var(--text-sm)', marginTop: 4 }}>
        {[subject, program, level ? `${level.code}${level.name && level.name !== level.code ? ` (${level.name})` : ''}` : ''].filter(Boolean).join(' · ') || 'Course'}
        {group ? ` · ${group.code}` : ''}
      </div>

      <div className="account-summary">
        <div><span>Course price</span><strong>{fmtDA(total)}</strong></div>
        <div><span>Paid</span><strong>{fmtDA(paid)}</strong></div>
        <div className="highlight"><span>Remaining</span><strong>{fmtDA(remaining)}</strong></div>
      </div>

      <div className="toolbar" style={{ marginTop: 12, padding: 0, flexWrap: 'wrap' }}>
        {canRecord && account.invoice_id && Number(account.invoice_balance ?? 0) > 0 ? (
          <button className="btn btn-primary" onClick={onPay}>+ Add Payment</button>
        ) : null}
        <Link className="btn btn-secondary" to={`/finance/contracts/${account.contract_id}`}>Contract</Link>
        {account.invoice_id ? <Link className="btn btn-secondary" to={`/finance/invoices/${account.invoice_id}`}>Invoice</Link> : <span className="text-muted" style={{ fontSize: 13 }}>No invoice</span>}
        {student ? <Link className="btn btn-secondary" to={`/students/${student.id}`}>Student 360</Link> : null}
      </div>
    </div>
  )
}

// ---- Payment dialog (preview + confirm; no fake success) ------------------
function PaymentDialog({ row, amount, setAmount, method, setMethod, reference, setReference, busy, error, onCancel, onConfirm }: {
  row: AccountRow
  amount: string
  setAmount: (v: string) => void
  method: string
  setMethod: (v: string) => void
  reference: string
  setReference: (v: string) => void
  busy: boolean
  error: string | null
  onCancel: () => void
  onConfirm: () => void
}) {
  const remaining = Number(row.account.invoice_balance ?? 0)
  const amountVal = Number(amount)
  const next = Number.isFinite(amountVal) ? Math.max(0, remaining - amountVal) : remaining
  const { student } = row
  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-card">
        <h3>Add Payment</h3>
        {student ? <p className="text-muted">{studentDisplayName(student)}</p> : null}
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="pay_amount_da">Amount (DA)</label>
            <input id="pay_amount_da" className="input" type="number" min={0} value={amount} onChange={(e) => setAmount(e.target.value)} autoFocus />
          </div>
          <div className="field">
            <label className="label" htmlFor="pay_method">Method</label>
            <select id="pay_method" className="select" value={method} onChange={(e) => setMethod(e.target.value)}>
              {Object.entries(METHOD_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="pay_reference">Reference</label>
            <input id="pay_reference" className="input" value={reference} onChange={(e) => setReference(e.target.value)} />
          </div>
        </div>
        <div className="alert alert-info" role="note" style={{ marginTop: 12 }}>
          Current remaining: <strong>{fmtDA(remaining)}</strong> · Payment: <strong>{fmtDA(amount)}</strong> · Remaining after: <strong>{fmtDA(next)}</strong>
        </div>
        {error ? <ErrorState message={error} /> : null}
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-secondary" onClick={onCancel} disabled={busy}>Cancel</button>
          <button className="btn btn-primary" onClick={onConfirm} disabled={busy}>{busy ? 'Recording…' : 'Confirm Payment'}</button>
        </div>
      </div>
    </div>
  )
}