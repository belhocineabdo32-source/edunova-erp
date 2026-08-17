// EduNova Operational UX (UX-02) — Student 360 workspace.
//
// FIND STUDENT → UNDERSTAND STUDENT → ACT IMMEDIATELY.
//
// This screen composes EXISTING certified endpoints only (no new backend):
//   - GET /students/{id}                     identity
//   - GET /enrollments?student_id=            enrollments
//   - GET /enrollments/{id}/attendance       attendance (per enrollment)
//   - GET /sessions                          session name resolution
//   - GET /groups | /subjects | /programs    name resolution for context
//   - GET /assessments?student_id=           assessments
//   - GET /certificates (+ client filter)    certificates for the student
//   - GET /finance/enrollments/{id}/contract finance state per enrollment
//   - POST /enrollments/{id}/assign-group    assign to group (existing)
//   - POST /enrollments/{id}/transfer-group  transfer group (existing)
//
// Every optional fetch is permission-gated by the EXISTING permission claims.
// Backend remains authoritative; this UI never invents data or business rules.

import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  api,
  type Assessment,
  type AttendanceRecord,
  type CertificateItem,
  type Enrollment,
  type FinanceContract,
  type Group,
  type LearningSession,
  type Program,
  type Student,
  type Subject,
} from '../api/client'
import { DetailItem, EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { studentDisplayName } from '../api/studentSearch'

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

interface ContractSummary {
  contract: FinanceContract
  outstanding: number
}

type PickerMode = 'assign' | 'transfer'

interface PickerState {
  enrollmentId: string
  mode: PickerMode
}

function labelFor(target: string, currentStatus: string): string {
  switch (target) {
    case 'ACTIVE': return currentStatus === 'PAUSED' ? 'Resume' : 'Activate'
    case 'PAUSED': return 'Pause'
    case 'COMPLETED': return 'Complete'
    case 'CANCELLED': return 'Cancel'
    case 'WITHDRAWN': return 'Withdraw'
    case 'FAILED': return 'Fail'
    default: return 'Promote'
  }
}

export default function StudentDetail() {
  const { studentId } = useParams<{ studentId: string }>()
  const { user } = useAuth()

  const canViewStudents = user?.permissions?.includes('students.view') ?? false
  const canUpdate = user?.permissions?.includes('students.update') ?? false
  const canViewEnrollments = user?.permissions?.includes('enrollments.view') ?? false
  const canUpdateEnrollment = user?.permissions?.includes('enrollments.update') ?? false
  const canEnroll = user?.permissions?.includes('enrollments.create') ?? false
  const canAdmissionCreate = user?.permissions?.includes('admission.create') ?? false
  const canAssessmentCreate = user?.permissions?.includes('assessment.create') ?? false
  const canViewAssessments = user?.permissions?.includes('assessment.view') ?? false
  const canViewAttendance = user?.permissions?.includes('attendance.view') ?? false
  const canViewContract = user?.permissions?.includes('finance.contract_view') ?? false
  const canViewCertificates = user?.permissions?.includes('certificate.view') ?? false
  const canViewGroups = user?.permissions?.includes('groups.view') ?? false
  const canViewSubjects = user?.permissions?.includes('subjects.view') ?? false
  const canViewPrograms = user?.permissions?.includes('programs.view') ?? false

  const [student, setStudent] = useState<Student | null>(null)
  const [enrollments, setEnrollments] = useState<Enrollment[] | null>(null)
  const [attendanceByEnrollment, setAttendanceByEnrollment] = useState<Record<string, AttendanceRecord[]>>({})
  const [contractByEnrollment, setContractByEnrollment] = useState<Record<string, ContractSummary | null>>({})
  const [assessments, setAssessments] = useState<Assessment[] | null>(null)
  const [certificates, setCertificates] = useState<CertificateItem[] | null>(null)
  const [groupMap, setGroupMap] = useState<Map<string, string>>(new Map())
  const [sessionMap, setSessionMap] = useState<Map<string, string>>(new Map())
  const [subjectMap, setSubjectMap] = useState<Map<string, string>>(new Map())
  const [programMap, setProgramMap] = useState<Map<string, string>>(new Map())

  const [loading, setLoading] = useState(true)
  const [contextLoading, setContextLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [sectionErrors, setSectionErrors] = useState<Record<string, string>>({})

  // Assign / Transfer group picker (per enrollment).
  const [picker, setPicker] = useState<PickerState | null>(null)
  const [pickerGroupId, setPickerGroupId] = useState('')
  const [pickerBusy, setPickerBusy] = useState(false)
  const [pickerError, setPickerError] = useState<string | null>(null)

  const loadNameMaps = async () => {
    const tasks: Array<Promise<void>> = []
    if (canViewGroups) {
      tasks.push((async () => {
        try {
          const r = await api.get<Group[]>('/api/v1/groups', { limit: 100 })
          if (r.ok) {
            setGroupMap(new Map((r.data ?? []).map((g) => [g.id, [g.code, g.name].filter(Boolean).join(' · ')])))
          }
        } catch { /* map stays empty → raw-id fallback (honest) */ }
      })())
    }
    if (canViewSubjects) {
      tasks.push((async () => {
        try {
          const r = await api.get<Subject[]>('/api/v1/subjects')
          if (r.ok) setSubjectMap(new Map((r.data ?? []).map((s) => [s.id, [s.code, s.name].filter(Boolean).join(' · ')])))
        } catch { /* ignore */ }
      })())
    }
    if (canViewPrograms) {
      tasks.push((async () => {
        try {
          const r = await api.get<Program[]>('/api/v1/programs')
          if (r.ok) setProgramMap(new Map((r.data ?? []).map((p) => [p.id, [p.code, p.name].filter(Boolean).join(' · ')])))
        } catch { /* ignore */ }
      })())
    }
    if (canViewAttendance) {
      tasks.push((async () => {
        try {
          const r = await api.get<LearningSession[]>('/api/v1/sessions', { limit: 100 })
          if (r.ok) {
            setSessionMap(new Map(
              (r.data ?? []).map((s) => [s.id, s.starts_at ? new Date(s.starts_at).toLocaleString() : s.id]),
            ))
          }
        } catch { /* ignore */ }
      })())
    }
    await Promise.all(tasks)
  }

  const loadAttendanceFor = async (list: Enrollment[]) => {
    if (!canViewAttendance) return
    const results = await Promise.all(
      list.map(async (en) => {
        const r = await api.get<AttendanceRecord[]>(`/api/v1/enrollments/${en.id}/attendance`)
        return { id: en.id, data: r.ok ? (r.data ?? []) : [] }
      }),
    )
    setAttendanceByEnrollment(Object.fromEntries(results.map((r) => [r.id, r.data])))
  }

  const loadContractsFor = async (list: Enrollment[]) => {
    if (!canViewContract) return
    const results = await Promise.all(
      list.map(async (en) => {
        const r = await api.getContractByEnrollment(en.id)
        if (r.ok && r.data) {
          const outstanding = (r.data.invoices ?? []).reduce((sum, inv) => sum + Number(inv.balance ?? 0), 0)
          return { id: en.id, summary: { contract: r.data, outstanding } as ContractSummary }
        }
        return { id: en.id, summary: null as ContractSummary | null }
      }),
    )
    setContractByEnrollment(Object.fromEntries(results.map((r) => [r.id, r.summary])))
  }

  const loadAssessmentsFor = async () => {
    if (!canViewAssessments) return
    const r = await api.get<Assessment[]>('/api/v1/assessments', { student_id: studentId })
    if (r.ok) {
      setAssessments(r.data ?? [])
    } else {
      setAssessments([])
      setSectionErrors((p) => ({ ...p, assessments: r.error?.message ?? 'Could not load assessments' }))
    }
  }

  const loadCertificatesFor = async () => {
    if (!canViewCertificates) return
    const r = await api.get<CertificateItem[]>('/api/v1/certificates')
    if (r.ok) {
      setCertificates((r.data ?? []).filter((c) => c.student_id === studentId))
    } else {
      setCertificates([])
    }
  }

  const loadContext = async (list: Enrollment[]) => {
    setContextLoading(true)
    await Promise.all([
      loadNameMaps(),
      loadAttendanceFor(list),
      loadContractsFor(list),
      loadAssessmentsFor(),
      loadCertificatesFor(),
    ])
    setContextLoading(false)
  }

  const loadAll = async () => {
    if (!studentId || !canViewStudents) return
    setLoading(true)
    setError(null)
    setSectionErrors({})

    const s = await api.get<Student>(`/api/v1/students/${studentId}`)
    if (!s.ok || !s.data) {
      setError(s.error?.message ?? 'Student not found')
      setLoading(false)
      return
    }
    setStudent(s.data)

    let list: Enrollment[] = []
    if (canViewEnrollments) {
      const e = await api.get<Enrollment[]>('/api/v1/enrollments', { student_id: studentId })
      if (e.ok) {
        list = e.data ?? []
      } else {
        setSectionErrors((p) => ({ ...p, enrollments: e.error?.message ?? 'Could not load enrollments' }))
      }
    }
    setEnrollments(list)
    setLoading(false)
    await loadContext(list)
  }

  useEffect(() => {
    void loadAll()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [
    studentId,
    canViewStudents,
    canViewEnrollments,
    canViewGroups,
    canViewSubjects,
    canViewPrograms,
    canViewAttendance,
    canViewContract,
    canViewAssessments,
    canViewCertificates,
  ])

  const refreshEnrollments = async () => {
    if (!studentId || !canViewEnrollments) return
    const e = await api.get<Enrollment[]>('/api/v1/enrollments', { student_id: studentId })
    if (e.ok) {
      const list = e.data ?? []
      setEnrollments(list)
      await loadAttendanceFor(list)
      await loadContractsFor(list)
    }
  }

  const runEnrollmentAction = async (enrollmentId: string, target: string, currentStatus: string) => {
    setError(null)
    setNotice(null)
    let result: { ok: boolean; error?: { message?: string } } | null = null
    if (target === 'ACTIVE') {
      // PAUSED → ACTIVE uses the certified resume endpoint; initial states
      // (PENDING/WAITING_*) use activate (ADR-029 §7.2).
      result = currentStatus === 'PAUSED'
        ? await api.resumeEnrollment(enrollmentId)
        : await api.activateEnrollment(enrollmentId)
    } else if (target === 'PAUSED') {
      result = await api.pauseEnrollment(enrollmentId)
    } else if (target === 'COMPLETED') {
      result = await api.completeEnrollment(enrollmentId)
    } else if (target === 'CANCELLED') {
      if (!window.confirm('Cancel this enrollment? This is final for the enrollment record.')) return
      const reason = window.prompt('Reason (optional)') ?? undefined
      result = await api.cancelEnrollment(enrollmentId, reason)
    } else if (target === 'WITHDRAWN') {
      if (!window.confirm('Withdraw this enrollment? This is final for the enrollment record.')) return
      const reason = window.prompt('Reason (optional)') ?? undefined
      result = await api.withdrawEnrollment(enrollmentId, reason)
    } else if (target === 'FAILED') {
      if (!window.confirm('Mark this enrollment as failed? This is final for the enrollment record.')) return
      const reason = window.prompt('Reason (optional)') ?? undefined
      result = await api.failEnrollment(enrollmentId, reason)
    } else if (target === 'PROMOTED') {
      const nextLevelCode = window.prompt('Next level code (required)')?.trim()
      if (!nextLevelCode) return
      const nextLevelName = window.prompt('Next level name (optional)') ?? ''
      result = await api.promoteEnrollment(enrollmentId, nextLevelCode, nextLevelName)
    }
    if (result && !result.ok) {
      setError(result.error?.message ?? 'Enrollment action failed')
      return
    }
    setNotice(`${labelFor(target, currentStatus)}d: enrollment ${enrollmentId.slice(0, 8)}`)
    await refreshEnrollments()
  }

  const openPicker = (enrollmentId: string, mode: PickerMode) => {
    setPicker({ enrollmentId, mode })
    setPickerGroupId('')
    setPickerError(null)
  }

  const closePicker = () => {
    setPicker(null)
    setPickerGroupId('')
    setPickerError(null)
  }

  const groupName = (id: string | null | undefined): string | null => {
    if (!id) return null
    return groupMap.get(id) ?? null
  }

  const submitGroupChange = async () => {
    if (!picker || !pickerGroupId) return
    if (!student) return
    const targetGroupName = groupMap.get(pickerGroupId) ?? pickerGroupId
    const currentGroupName = groupName(
      (enrollments ?? []).find((en) => en.id === picker.enrollmentId)?.group_id ?? null,
    )
    const subject = studentDisplayName(student)
    const action =
      picker.mode === 'assign'
        ? `Assign ${subject} to group "${targetGroupName}"?`
        : `Transfer ${subject} from "${currentGroupName ?? 'no group'}" to "${targetGroupName}"?`
    if (!window.confirm(action)) return
    setPickerBusy(true)
    setPickerError(null)
    setNotice(null)
    const r = await api.post<Enrollment>(
      picker.mode === 'assign'
        ? `/api/v1/enrollments/${picker.enrollmentId}/assign-group`
        : `/api/v1/enrollments/${picker.enrollmentId}/transfer-group`,
      { group_id: pickerGroupId },
    )
    setPickerBusy(false)
    if (!r.ok || !r.data) {
      setPickerError(r.error?.message ?? 'Group change failed')
      return
    }
    setNotice(picker.mode === 'assign' ? `Assigned to "${targetGroupName}".` : `Transferred to "${targetGroupName}".`)
    closePicker()
    await refreshEnrollments()
  }

  if (!canViewStudents) {
    return <EmptyState title="No access" hint="You need students.view to view students." />
  }
  if (error) return <ErrorState message={error} />
  if (loading || !student) return <LoadingState label="Loading student…" />

  const activeEnrollmentCount = (enrollments ?? []).filter((en) => en.status === 'ACTIVE').length
  const enrolledGroups = Array.from(
    new Set((enrollments ?? []).map((en) => en.group_id ?? en.current_group_id).filter(Boolean) as string[]),
  )
  const totalAttendanceRecords = Object.values(attendanceByEnrollment).reduce((sum, rows) => sum + rows.length, 0)

  return (
    <div className="student-360">
      <Link to="/students">← Students</Link>

      {/* WHO is this student? */}
      <div className="toolbar" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 8 }}>
        <h1 style={{ margin: 0 }}>{studentDisplayName(student)}</h1>
        {canUpdate ? (
          <Link className="btn btn-secondary" to={`/students/${student.id}/edit`}>Edit</Link>
        ) : null}
      </div>

      {notice ? <div className="alert alert-success" role="status">{notice}</div> : null}

      <div className="card">
        <div className="detail-grid">
          <DetailItem label="Code" value={student.student_code} />
          <DetailItem label="Status" value={<StatusBadge status={student.status} />} />
          <DetailItem label="Email" value={student.email} />
          <DetailItem label="Phone" value={student.phone} />
          <DetailItem label="Guardian" value={student.guardian_name} />
          <DetailItem label="Guardian phone" value={student.guardian_phone} />
        </div>
      </div>

      {/* SITUATION SUMMARY (derived from existing data — never invented) */}
      <div className="detail-grid" style={{ marginTop: 16 }}>
        <div className="card summary-card">
          <div className="card-title">Enrollments</div>
          <p className="summary-value">{enrollments === null ? '…' : enrollments.length}</p>
          <p className="text-muted" style={{ fontSize: 'var(--text-sm)' }}>{activeEnrollmentCount} active</p>
        </div>
        <div className="card summary-card">
          <div className="card-title">Groups</div>
          <p className="summary-value">{enrolledGroups.length}</p>
          <p className="text-muted" style={{ fontSize: 'var(--text-sm)' }}>
            {enrolledGroups.length === 0 ? 'not assigned' : 'assigned'}
          </p>
        </div>
        <div className="card summary-card">
          <div className="card-title">Attendance</div>
          <p className="summary-value">{contextLoading ? '…' : totalAttendanceRecords}</p>
          <p className="text-muted" style={{ fontSize: 'var(--text-sm)' }}>records visible</p>
        </div>
        <div className="card summary-card">
          <div className="card-title">Assessments</div>
          <p className="summary-value">{assessments === null ? '…' : assessments.length}</p>
          <p className="text-muted" style={{ fontSize: 'var(--text-sm)' }}>
            {certificates === null ? '' : `${certificates.length} certificate${certificates.length === 1 ? '' : 's'}`}
          </p>
        </div>
      </div>

      {/* WHAT can I do next? — create quick actions */}
      {(canEnroll || canAdmissionCreate || canAssessmentCreate) ? (
        <div className="toolbar" style={{ marginTop: 16 }}>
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

      {/* ENROLLMENTS — current situation + assign/transfer actions */}
      <h2 style={{ marginTop: 24 }}>Enrollments</h2>
      {sectionErrors.enrollments ? <ErrorState message={sectionErrors.enrollments} /> : null}
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {enrollments === null ? (
          <LoadingState label="Loading enrollments…" />
        ) : enrollments.length === 0 ? (
          <EmptyState
            title="No enrollments"
            hint={canEnroll ? 'Use + Enroll to register this student in a program.' : undefined}
          />
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Level</th>
                <th>Group</th>
                <th>Status</th>
                <th>Finance</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {enrollments.map((enr) => {
                const currentGroupId = enr.group_id ?? enr.current_group_id
                const currentGroup = groupName(currentGroupId)
                const subject = enr.subject_id ? subjectMap.get(enr.subject_id) : undefined
                const program = enr.program_id ? programMap.get(enr.program_id) : undefined
                const contract = contractByEnrollment[enr.id]
                const isPickerOpen = picker?.enrollmentId === enr.id
                return (
                  <tr key={enr.id}>
                    <td>
                      <div>{[enr.level_code, enr.level_name].filter(Boolean).join(' · ') || '—'}</div>
                      {(subject || program) ? (
                        <div className="text-muted" style={{ fontSize: 'var(--text-xs)' }}>
                          {[subject, program].filter(Boolean).join(' · ')}
                        </div>
                      ) : null}
                    </td>
                    <td>
                      {currentGroup ? <Link to={`/groups/${currentGroupId}`}>{currentGroup}</Link> : '—'}
                    </td>
                    <td><StatusBadge status={enr.status} /></td>
                    <td>
                      {canViewContract ? (
                        contract === null ? (
                          <span className="text-muted">No contract</span>
                        ) : contract === undefined ? (
                          <span className="text-muted">…</span>
                        ) : (
                          <Link to={`/finance/contracts/${contract.contract.id}`}>
                            {contract.contract.status}
                            {contract.outstanding > 0 ? ` · ${contract.outstanding} outstanding` : ' · settled'}
                          </Link>
                        )
                      ) : (
                        <span className="text-muted">—</span>
                      )}
                    </td>
                    <td>
                      {currentGroupId ? <Link to={`/groups/${currentGroupId}`}>Group</Link> : null}
                      {canViewContract && contract ? (
                        <>
                          {currentGroupId ? ' · ' : ''}
                          <Link to={`/finance/contracts/${contract.contract.id}`}>Contract</Link>
                        </>
                      ) : null}
                      {canUpdateEnrollment ? (
                        <div className="toolbar" style={{ flexWrap: 'wrap', gap: 4, padding: 0, marginTop: 6 }}>
                          {currentGroupId
                            ? <button className="btn btn-secondary btn-sm" onClick={() => openPicker(enr.id, 'transfer')}>Transfer group</button>
                            : <button className="btn btn-secondary btn-sm" onClick={() => openPicker(enr.id, 'assign')}>Assign group</button>}
                          {(ENROLLMENT_ACTIONS[enr.status ?? ''] ?? []).map((target) => (
                            <button
                              key={target}
                              className="btn btn-secondary btn-sm"
                              onClick={() => void runEnrollmentAction(enr.id, target, enr.status ?? '')}
                            >
                              {labelFor(target, enr.status ?? '')}
                            </button>
                          ))}
                        </div>
                      ) : null}
                      {isPickerOpen ? (
                        <div className="group-picker" style={{ marginTop: 8 }}>
                          {picker?.mode === 'transfer' ? (
                            <p className="text-muted" style={{ fontSize: 'var(--text-sm)', marginBottom: 8 }}>
                              {`Current group: ${currentGroup ?? '—'}`}
                            </p>
                          ) : null}
                          <div className="toolbar" style={{ padding: 0, flexWrap: 'wrap', gap: 6 }}>
                            <label className="label" htmlFor="group-picker-select" style={{ marginBottom: 0 }}>
                              {picker?.mode === 'assign' ? 'Assign to group' : 'Transfer to group'}
                            </label>
                            <select
                              id="group-picker-select"
                              className="select"
                              aria-label={picker?.mode === 'assign' ? 'Assign to group' : 'Transfer to group'}
                              value={pickerGroupId}
                              onChange={(e) => setPickerGroupId(e.target.value)}
                            >
                              <option value="">Select a group</option>
                              {Array.from(groupMap.entries())
                                .filter(([id]) => picker?.mode !== 'transfer' || id !== currentGroupId)
                                .map(([id, name]) => (
                                  <option key={id} value={id}>{name}</option>
                                ))}
                            </select>
                            <button
                              className="btn btn-primary btn-sm"
                              disabled={pickerBusy || !pickerGroupId}
                              onClick={() => void submitGroupChange()}
                            >
                              {pickerBusy ? 'Working…' : picker?.mode === 'assign' ? 'Assign' : 'Transfer'}
                            </button>
                            <button className="btn btn-secondary btn-sm" disabled={pickerBusy} onClick={closePicker}>Cancel</button>
                          </div>
                          {pickerError ? <div className="alert alert-error" role="alert" style={{ marginTop: 8 }}>{pickerError}</div> : null}
                          {groupMap.size === 0 ? (
                            <p className="text-muted" style={{ fontSize: 'var(--text-sm)', marginTop: 8 }}>
                              No group list loaded (groups.view missing) — group changes are unavailable here.
                            </p>
                          ) : null}
                        </div>
                      ) : null}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        )}
      </div>

      {/* ATTENDANCE — per-enrollment, name-resolved sessions */}
      {canViewAttendance ? (
        <>
          <h2 style={{ marginTop: 24 }}>Attendance</h2>
          <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            {contextLoading && Object.keys(attendanceByEnrollment).length === 0 ? (
              <LoadingState label="Loading attendance…" />
            ) : (enrollments ?? []).length === 0 ? (
              <EmptyState title="No enrollment" hint="Attendance is recorded per enrollment." />
            ) : (
              (enrollments ?? []).map((enr) => {
                const rows = attendanceByEnrollment[enr.id] ?? []
                if (rows.length === 0) {
                  return (
                    <div key={enr.id} className="attendance-block">
                      <div className="attendance-block-title">{enr.level_code ?? enr.id.slice(0, 8)}</div>
                      <EmptyState title="No attendance records for this enrollment" />
                    </div>
                  )
                }
                const present = rows.filter((r) => r.status === 'present').length
                const late = rows.filter((r) => r.status === 'late').length
                const absent = rows.filter((r) => r.status === 'absent').length
                const excused = rows.filter((r) => r.status === 'excused').length
                return (
                  <div key={enr.id} className="attendance-block">
                    <div className="attendance-block-title">
                      {enr.level_code ?? enr.id.slice(0, 8)} ·{' '}
                      <span className="text-muted">
                        {rows.length} sessions — {present} present · {late} late · {absent} absent · {excused} excused
                      </span>
                    </div>
                    <table className="table">
                      <thead>
                        <tr><th>Session</th><th>Status</th></tr>
                      </thead>
                      <tbody>
                        {rows.slice().reverse().slice(0, 20).map((rec) => (
                          <tr key={rec.id}>
                            <td>{sessionMap.get(rec.session_id) ?? rec.session_id.slice(0, 8)}</td>
                            <td><StatusBadge status={rec.status} /></td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )
              })
            )}
          </div>
        </>
      ) : null}

      {/* ASSESSMENTS — via the certified student_id filter */}
      {canViewAssessments ? (
        <>
          <h2 style={{ marginTop: 24 }}>Assessments</h2>
          {sectionErrors.assessments ? <ErrorState message={sectionErrors.assessments} /> : null}
          <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            {assessments === null ? (
              <LoadingState label="Loading assessments…" />
            ) : assessments.length === 0 ? (
              <EmptyState title="No assessments for this student" />
            ) : (
              <table className="table">
                <thead>
                  <tr><th>Status</th><th>Scheduled</th><th>Result</th><th></th></tr>
                </thead>
                <tbody>
                  {assessments.map((a) => {
                    const mine = (a.results ?? []).find((res) => res.student_id === studentId)
                    return (
                      <tr key={a.id}>
                        <td><StatusBadge status={a.status} /></td>
                        <td>{a.scheduled_date ? new Date(a.scheduled_date).toLocaleDateString() : '—'}</td>
                        <td>{mine ? [mine.pass_fail, mine.overall_score != null ? String(mine.overall_score) : null, mine.overall_grade].filter(Boolean).join(' · ') : '—'}</td>
                        <td><Link to={`/assessments/${a.id}`}>View</Link></td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            )}
          </div>
        </>
      ) : null}

      {/* CERTIFICATES — existing data filtered by student_id */}
      {canViewCertificates ? (
        <>
          <h2 style={{ marginTop: 24 }}>Certificates</h2>
          <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            {certificates === null ? (
              <LoadingState label="Loading certificates…" />
            ) : certificates.length === 0 ? (
              <EmptyState title="No certificates for this student" />
            ) : (
              <table className="table">
                <thead>
                  <tr><th>Number</th><th>Context</th><th>Lifecycle</th><th></th></tr>
                </thead>
                <tbody>
                  {certificates.map((c) => (
                    <tr key={c.id}>
                      <td>{c.certificate_number ?? '—'}</td>
                      <td>{c.achievement_context_type}</td>
                      <td><StatusBadge status={c.lifecycle} /></td>
                      <td><Link to={`/certificates/${c.id}`}>View</Link></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </>
      ) : null}
    </div>
  )
}