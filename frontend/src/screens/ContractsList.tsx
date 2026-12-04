import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Enrollment, type FinanceContract, type Student } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { studentDisplayName } from '../api/studentSearch'
import { fetchAllPages } from '../api/pagination'
import { fmtDA, contractStatusLabel } from '../api/financeFormat'

// Finance section — Contracts list (certified surface).
// Rows are labeled by resolved student name (permission-gated), never by UUID.

export default function ContractsList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('finance.contract_create') ?? false
  const canViewEnrollments = user?.permissions?.includes('enrollments.view') ?? false
  const canViewStudents = user?.permissions?.includes('students.view') ?? false
  const [items, setItems] = useState<FinanceContract[] | null>(null)
  const [enrollments, setEnrollments] = useState<Enrollment[]>([])
  const [students, setStudents] = useState<Student[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const [r, e, st] = await Promise.all([
        api.listContracts(),
        canViewEnrollments ? fetchAllPages<Enrollment>('/api/v1/enrollments') : api.noop<Enrollment[]>(),
        canViewStudents ? fetchAllPages<Student>('/api/v1/students') : api.noop<Student[]>(),
      ])
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load contracts')
        return
      }
      setItems(r.data ?? [])
      if (e.ok && Array.isArray(e.data)) setEnrollments(e.data)
      if (st.ok && Array.isArray(st.data)) setStudents(st.data)
    }
    void load()
  }, [canViewEnrollments, canViewStudents])

  const studentByEnrollment = useMemo(() => {
    const studentById = new Map(students.map((s) => [s.id, s]))
    return new Map(enrollments.map((e) => [e.id, studentById.get(e.student_id) ?? null]))
  }, [enrollments, students])

  return (
    <div>
      <div className="card-header"><h1>Contracts</h1></div>
      <div className="toolbar">
        <Link className="btn btn-secondary" to="/finance/accounts">Student Accounts</Link>
        <Link className="btn btn-secondary" to="/finance/invoices">Invoices</Link>
        <Link className="btn btn-secondary" to="/finance/billing-periods">Billing periods</Link>
        {canCreate ? (
          <Link className="btn btn-primary" to="/finance/contracts/new">+ New Contract</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!items && !error ? <LoadingState label="Loading contracts…" /> : null}
      {items && items.length === 0 ? (
        <EmptyState title="No contracts" hint={canCreate ? 'Create a contract to begin.' : undefined} />
      ) : null}
      {items && items.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Student</th><th>Currency</th><th>Base amount</th><th>Billing</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {items.map((c) => {
                const student = studentByEnrollment.get(c.enrollment_id) ?? null
                return (
                  <tr key={c.id}>
                    <td>
                      {student ? (
                        <Link to={`/students/${student.id}`}>{studentDisplayName(student)}</Link>
                      ) : (
                        <span className="text-muted">{c.created_at ? `Contract — ${new Date(c.created_at).toLocaleDateString()}` : 'Contract'}</span>
                      )}
                    </td>
                    <td>{c.currency}</td>
                    <td>{fmtDA(c.base_amount)}</td>
                    <td>
                      {c.monthly_amount !== null && c.monthly_amount !== undefined
                        ? `Monthly · ${fmtDA(c.monthly_amount)}`
                        : 'One-shot'}
                    </td>
                    <td><StatusBadge status={c.status} label={contractStatusLabel(c.status)} /></td>
                    <td><Link to={`/finance/contracts/${c.id}`}>View</Link></td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}
