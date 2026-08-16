import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type Student, type Enrollment, type AttendanceRecord } from '../api/client'
import { DetailItem, EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Certified enrollment lifecycle mirror (ADR-029 §7.2 — UI gating only;
// the backend remains authoritative and re-validates every transition).
// Only actions whose endpoints the frontend exposes are listed.
const ENROLLMENT_ACTIONS: Record<string, string[]> = {
  PENDING: ['ACTIVE', 'CANCELLED'],
  WAITING_PLACEMENT: ['ACTIVE', 'CANCELLED'],
  WAITING_PAYMENT: ['ACTIVE', 'CANCELLED'],
  ACTIVE: ['PAUSED', 'PROMOTED', 'WITHDRAWN', 'FAILED', 'COMPLETED'],
  PAUSED: ['ACTIVE', 'COMPLETED', 'WITHDRAWN', 'CANCELLED'],
}

export default function StudentDetail() {
  const navigate = useNavigate()
  const { studentId } = useParams<{ studentId: string }>()
  const { user } = useAuth()
  const canUpdate = user?.permissions?.includes('students.update') ?? false
  const canEnroll = user?.permissions?.includes('enrollments.create') ?? false
  const canUpdateEnrollment = user?.permissions?.includes('enrollments.update') ?? false
  const canAdmissionCreate = user?.permissions?.includes('admission.create') ?? false
  const canAssessmentCreate = user?.permissions?.includes('assessment.create') ?? false
  const canViewContract = user?.permissions?.includes('finance.contract_view') ?? false
  const [student, setStudent] = useState<Student | null>(null)
  const [enrollments, setEnrollments] = useState<Enrollment[] | null>(null)
  const [attendance, setAttendance] = useState<AttendanceRecord[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!studentId) return
    const load = async () => {
      setError(null)
      const s = await api.get<Student>(`/api/v1/students/${studentId}`)
      if (!s.ok || !s.data) {
        setError(s.error?.message ?? 'Student not found')
        return
      }
      setStudent(s.data)
      const e = await api.get<Enrollment[]>(`/api/v1/enrollments`, { student_id: studentId })
      if (e.ok) {
        const list = e.data ?? []
        setEnrollments(list)
        // Attendance is per-enrollment (existing API) — load the first
        // enrollment's records (bounded pilot).
        if (list.length > 0) {
          const a = await api.get<AttendanceRecord[]>(`/api/v1/enrollments/${list[0].id}/attendance`)
          if (a.ok) setAttendance(a.data ?? [])
        } else {
          setAttendance([])
        }
      }
    }
    void load()
  }, [studentId])

  const viewContract = async (enrollmentId: string) => {
    setError(null)
    const c = await api.getContractByEnrollment(enrollmentId)
    if (!c.ok || !c.data) {
      setError(c.error?.message ?? 'No contract for this enrollment')
      return
    }
    navigate(`/finance/contracts/${c.data.id}`)
  }

  const runEnrollmentAction = async (enrollmentId: string, target: string, currentStatus: string) => {
    setError(null)
    let result: { ok: boolean; error?: { message?: string } } | null = null
    if (target === 'ACTIVE') {
      // PAUSED → ACTIVE uses the certified resume endpoint; initial states
      // (PENDING/WAITING_*) use activate (ADR-029 §7.2).
      const r = currentStatus === 'PAUSED'
        ? await api.resumeEnrollment(enrollmentId)
        : await api.activateEnrollment(enrollmentId)
      result = r
    } else if (target === 'PAUSED') {
      const r = await api.pauseEnrollment(enrollmentId)
      result = r
    } else if (target === 'COMPLETED') {
      const r = await api.completeEnrollment(enrollmentId)
      result = r
    } else if (target === 'CANCELLED') {
      if (!window.confirm('Cancel this enrollment? This is final for the enrollment record.')) return
      const reason = window.prompt('Reason (optional)') ?? undefined
      const r = await api.cancelEnrollment(enrollmentId, reason)
      result = r
    } else if (target === 'WITHDRAWN') {
      if (!window.confirm('Withdraw this enrollment? This is final for the enrollment record.')) return
      const reason = window.prompt('Reason (optional)') ?? undefined
      const r = await api.withdrawEnrollment(enrollmentId, reason)
      result = r
    } else if (target === 'FAILED') {
      if (!window.confirm('Mark this enrollment as failed? This is final for the enrollment record.')) return
      const reason = window.prompt('Reason (optional)') ?? undefined
      const r = await api.failEnrollment(enrollmentId, reason)
      result = r
    } else if (target === 'PROMOTED') {
      const nextLevelCode = window.prompt('Next level code (required)')?.trim()
      if (!nextLevelCode) return
      const nextLevelName = window.prompt('Next level name (optional)') ?? ''
      const r = await api.promoteEnrollment(enrollmentId, nextLevelCode, nextLevelName)
      result = r
    }
    if (result && !result.ok) {
      setError(result.error?.message ?? 'Enrollment action failed')
      return
    }
    const e = await api.get<Enrollment[]>(`/api/v1/enrollments`, { student_id: studentId })
    if (e.ok) setEnrollments(e.data ?? [])
  }

  if (error) return <ErrorState message={error} />
  if (!student) return <LoadingState label="Loading student…" />

  return (
    <div>
      <Link to="/students">← Students</Link>
      <div className="toolbar" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 8 }}>
        <h1 style={{ margin: 0 }}>{student.first_name} {student.last_name}</h1>
        {canUpdate ? (
          <Link className="btn btn-secondary" to={`/students/${student.id}/edit`}>Edit</Link>
        ) : null}
      </div>
      <div className="card">
        <div className="detail-grid">
          <DetailItem label="Code" value={student.student_code} />
          <DetailItem label="Email" value={student.email} />
          <DetailItem label="Phone" value={student.phone} />
          <DetailItem label="Gender" value={student.gender} />
          <DetailItem label="Status" value={<StatusBadge status={student.status} />} />
          <DetailItem label="Guardian" value={student.guardian_name} />
        </div>
      </div>
      <h2 style={{ marginTop: 24 }}>Enrollments</h2>
      {(canEnroll || canAdmissionCreate || canAssessmentCreate) && student ? (
        <div className="toolbar" style={{ marginTop: 0, marginBottom: 8 }}>
          {canEnroll ? (
            <Link className="btn btn-primary" to={`/students/${student.id}/enroll`}>+ Enroll</Link>
          ) : null}
          {canAdmissionCreate ? (
            <Link className="btn btn-secondary" to={`/admissions/new?studentId=${student.id}`}>+ New Admission</Link>
          ) : null}
          {canAssessmentCreate ? (
            <Link className="btn btn-secondary" to={`/assessments/new?studentId=${student.id}`}>+ New Assessment</Link>
          ) : null}
        </div>
      ) : null}
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {enrollments && enrollments.length === 0 ? (
          <EmptyState title="No enrollments" />
        ) : (
          <table className="table">
            <thead>
              <tr><th>Status</th><th>Group</th><th></th></tr>
            </thead>
            <tbody>
              {(enrollments ?? []).map((enr) => (
                <tr key={enr.id}>
                  <td><StatusBadge status={enr.status} /></td>
                  <td>{enr.group_id ?? '—'}</td>
                  <td style={{ whiteSpace: 'nowrap' }}>
                    {enr.group_id ? <Link to={`/groups/${enr.group_id}`}>View group</Link> : null}
                    {canViewContract ? (
                      <>
                        {enr.group_id ? ' · ' : ''}
                        <Link to="#" onClick={(e) => { e.preventDefault(); void viewContract(enr.id) }}>Contract</Link>
                      </>
                    ) : null}
                    {canUpdateEnrollment
                      ? (ENROLLMENT_ACTIONS[enr.status ?? ''] ?? []).map((target) => (
                        <button
                          key={target}
                          className="btn btn-secondary"
                          style={{ padding: '2px 8px', marginLeft: 6 }}
                          onClick={() => void runEnrollmentAction(enr.id, target, enr.status ?? '')}
                        >
                          {target === 'ACTIVE' ? (enr.status === 'PAUSED' ? 'Resume' : 'Activate') : target === 'PAUSED' ? 'Pause' : target === 'COMPLETED' ? 'Complete' : target === 'CANCELLED' ? 'Cancel' : target === 'WITHDRAWN' ? 'Withdraw' : target === 'FAILED' ? 'Fail' : 'Promote'}
                        </button>
                      ))
                      : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      <h2 style={{ marginTop: 24 }}>Attendance</h2>
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {attendance && attendance.length === 0 ? (
          <EmptyState title="No attendance records" />
        ) : (
          <table className="table">
            <thead>
              <tr><th>Session</th><th>Status</th></tr>
            </thead>
            <tbody>
              {(attendance ?? []).map((rec) => (
                <tr key={rec.id}>
                  <td>{rec.session_id}</td>
                  <td><StatusBadge status={rec.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
