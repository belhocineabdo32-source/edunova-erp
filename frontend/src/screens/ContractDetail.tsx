import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type Enrollment, type FinanceContract, type Student } from '../api/client'
import { DetailItem, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { studentDisplayName } from '../api/studentSearch'
import { fmtDA, contractTotal, contractRemaining, contractPaid, financeStatus, financeStatusLabel, contractStatusLabel, invoiceStatusLabel, isInvoiceOverdue } from '../api/financeFormat'

// GATE 3 P0 — Contract header shows student + level (not enrollment UUID).


export default function ContractDetail() {
  const { contractId } = useParams<{ contractId: string }>()
  const { user } = useAuth()
  const canCancel = user?.permissions?.includes('finance.contract_cancel') ?? false
  const canViewStudents = user?.permissions?.includes('students.view') ?? false
  const canViewEnrollments = user?.permissions?.includes('enrollments.view') ?? false
  const [contract, setContract] = useState<FinanceContract | null>(null)
  const [enrollment, setEnrollment] = useState<Enrollment | null>(null)
  const [student, setStudent] = useState<Student | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const load = async () => {
    if (!contractId) return
    setError(null)
    const r = await api.getContract(contractId)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Contract not found')
      return
    }
    setContract(r.data)
    // GATE 3: resolve student + level for human-readable header (no UUID primary).
    if (canViewEnrollments) {
      const er = await api.get<Enrollment>(`/api/v1/enrollments/${r.data.enrollment_id}`)
      if (er.ok && er.data) {
        setEnrollment(er.data)
        if (canViewStudents) {
          const sr = await api.get<Student>(`/api/v1/students/${er.data.student_id}`)
          if (sr.ok && sr.data) setStudent(sr.data)
        }
      }
    }
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [contractId])

  const cancel = async () => {
    if (!contractId) return
    if (!window.confirm('Cancel this contract? This voids the contract permanently.')) return
    setBusy(true); setError(null); setNotice(null)
    const r = await api.cancelContract(contractId)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Cancellation failed')
      return
    }
    setNotice('Contract cancelled')
    await load()
  }

  if (error) return <ErrorState message={error} />
  if (!contract) return <LoadingState label="Loading contract…" />

  return (
    <div>
      <Link to="/finance/contracts">← Contracts</Link>
      <h1 style={{ marginTop: 8 }}>Contract</h1>
      {student ? <p className="text-muted" style={{ marginTop: 4 }}>{studentDisplayName(student)} · {enrollment ? [enrollment.level_code, enrollment.level_name].filter(Boolean).join(' · ') : '—'} · <Link to={`/students/${student.id}`}>View student</Link></p> : null}
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      <div className="card">
        <div className="detail-grid">
          <DetailItem label="Status" value={<StatusBadge status={contract.status} label={contractStatusLabel(contract.status)} />} />
          <DetailItem label="Financial status" value={financeStatusLabel(financeStatus(contract))} />
          <DetailItem label="Student" value={student ? <Link to={`/students/${student.id}`}>{studentDisplayName(student)}</Link> : '—'} />
          <DetailItem label="Level" value={enrollment ? [enrollment.level_code, enrollment.level_name].filter(Boolean).join(' · ') || '—' : '—'} />
          <DetailItem label="Currency" value={contract.currency} />
          <DetailItem label="Course price (base)" value={fmtDA(contract.base_amount)} />
          <DetailItem label="Discount" value={fmtDA(contract.discount_amount)} />
          {contract.discount_reason ? (
            <DetailItem label="Discount reason" value={contract.discount_reason} />
          ) : null}
          <DetailItem label="Registration fee" value={fmtDA(contract.registration_fee)} />
          {contract.book_fee != null ? (
            <DetailItem label="Book package fee" value={fmtDA(contract.book_fee)} />
          ) : null}
          {contract.monthly_amount !== null && contract.monthly_amount !== undefined ? (
            <DetailItem label="Monthly amount" value={fmtDA(contract.monthly_amount)} />
          ) : null}
          <DetailItem label="Total" value={fmtDA(contractTotal(contract))} />
          <DetailItem label="Paid" value={fmtDA(contractPaid(contract))} />
          <DetailItem label="Remaining" value={fmtDA(contractRemaining(contract))} />
        </div>
        {canCancel && contract.status === 'ACTIVE' ? (
          <div className="toolbar" style={{ marginTop: 12, padding: 0 }}>
            <button className="btn btn-secondary" disabled={busy} onClick={cancel}>Cancel contract</button>
          </div>
        ) : null}
      </div>
      <h2 style={{ marginTop: 24 }}>Invoices</h2>
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {contract.invoices.length === 0 ? (
          <p className="text-muted" style={{ padding: 16 }}>No invoices.</p>
        ) : (
          <table className="table">
            <thead>
              <tr><th>Number</th><th>Period</th><th>Due</th><th>Amount</th><th>Balance</th><th>Status</th><th>Overdue</th><th></th></tr>
            </thead>
            <tbody>
              {contract.invoices.map((inv) => (
                <tr key={inv.id}>
                  <td>{inv.number}</td>
                  <td>{inv.period_start ? `${inv.period_start} → ${inv.period_end}` : '—'}</td>
                  <td>{inv.due_date}</td>
                  <td>{fmtDA(inv.amount)}</td>
                  <td>{fmtDA(inv.balance)}</td>
                  <td><StatusBadge status={inv.status} label={invoiceStatusLabel(inv.status)} /></td>
                  <td>{isInvoiceOverdue(inv) ? <span className="badge badge-danger">Overdue</span> : '—'}</td>
                  <td><Link to={`/finance/invoices/${inv.id}`}>View invoice</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
