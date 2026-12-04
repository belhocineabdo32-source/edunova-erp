import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  api,
  type ApiResult,
  type Enrollment,
  type Group,
  type Program,
  type Subject,
} from '../../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../../components/ui'
import DataTable, { type Column } from '../../components/DataTable'
import { useAuth } from '../../auth/AuthContext'
import { permissionDenied } from '../../auth/permissionMessages'
import { failureText } from '../../components/operatorGuidance'
import { studentDisplayName } from '../../api/studentSearch'
import type { Student360TabProps } from './tabs'

// ACT-14 — Student 360 Enrollments panel.
//
// This tab owns the enrollment situation and the writes that change it. It
// loads its OWN name-resolution data (groups, subjects, programs) when it
// mounts, which is the point of the split: those three requests used to fire on
// every visit to the workspace, including visits that only needed Finance.
//
// The Finance column that used to sit in this table now lives in the Finance
// tab, reading the server-side aggregate (ACT-11) instead of one contract
// request per enrollment row.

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

type PickerMode = 'assign' | 'transfer'

interface PickerState {
  enrollmentId: string
  mode: PickerMode
}

export function labelFor(target: string, currentStatus: string): string {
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

export default function EnrollmentsTab({
  studentId,
  student,
  enrollments,
  onNotice,
  onEnrollmentsChanged,
}: Student360TabProps) {
  const { user } = useAuth()
  const canViewEnrollments = user?.permissions?.includes('enrollments.view') ?? false
  const canUpdateEnrollment = user?.permissions?.includes('enrollments.update') ?? false
  const canEnroll = user?.permissions?.includes('enrollments.create') ?? false
  const canViewGroups = user?.permissions?.includes('groups.view') ?? false
  const canViewSubjects = user?.permissions?.includes('subjects.view') ?? false
  const canViewPrograms = user?.permissions?.includes('programs.view') ?? false

  const [groupMap, setGroupMap] = useState<Map<string, string>>(new Map())
  const [subjectMap, setSubjectMap] = useState<Map<string, string>>(new Map())
  const [programMap, setProgramMap] = useState<Map<string, string>>(new Map())
  const [namesLoaded, setNamesLoaded] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)

  // Assign / Transfer group picker (per enrollment).
  const [picker, setPicker] = useState<PickerState | null>(null)
  const [pickerGroupId, setPickerGroupId] = useState('')
  const [pickerBusy, setPickerBusy] = useState(false)
  const [pickerError, setPickerError] = useState<string | null>(null)
  // ACT-30 — the ASSIGN picker offers the groups this enrollment could actually
  // join, narrowed by the server on the enrollment's own subject/program/level
  // (GET /groups?subject_id=&program_id=&level_id=, ACT-29). `null` = not
  // narrowed (transfer mode, or the academic coordinates are unknown).
  const [compatibleGroups, setCompatibleGroups] = useState<Map<string, string> | null>(null)
  const [compatibleBusy, setCompatibleBusy] = useState(false)

  useEffect(() => {
    let cancelled = false
    const load = async () => {
      const [g, s, p] = await Promise.all([
        canViewGroups ? api.get<Group[]>('/api/v1/groups', { limit: 100 }) : api.noop<Group[]>(),
        canViewSubjects ? api.get<Subject[]>('/api/v1/subjects') : api.noop<Subject[]>(),
        canViewPrograms ? api.get<Program[]>('/api/v1/programs') : api.noop<Program[]>(),
      ])
      if (cancelled) return
      // A failed map is not a failed tab: the rows still render, falling back to
      // an honest placeholder rather than a raw id (P-06).
      if (g.ok) setGroupMap(new Map((g.data ?? []).map((x) => [x.id, [x.code, x.name].filter(Boolean).join(' · ')])))
      if (s.ok) setSubjectMap(new Map((s.data ?? []).map((x) => [x.id, [x.code, x.name].filter(Boolean).join(' · ')])))
      if (p.ok) setProgramMap(new Map((p.data ?? []).map((x) => [x.id, [x.code, x.name].filter(Boolean).join(' · ')])))
      setNamesLoaded(true)
    }
    void load()
    return () => { cancelled = true }
  }, [canViewGroups, canViewSubjects, canViewPrograms])

  const pickerEnrollment = useMemo(
    () => (picker ? enrollments.find((en) => en.id === picker.enrollmentId) ?? null : null),
    [picker, enrollments],
  )

  // ASSIGN narrows to groups on the enrollment's own academic coordinates
  // (D2). Subject is always present; program and level are optional. Absent
  // program/level are themselves coordinates: a subject-only enrollment may
  // only join a subject-only group, not one that carries a program/level. The
  // server cannot filter for NULL, so the local filter below enforces the
  // exact nullable match.
  //
  // The ratified TRANSFER (ADR-029 §7.2) deliberately does NOT narrow: moving
  // a student to a different subject or level is the point of a terminal
  // transfer. Either way this is a convenience, never the rule — the backend
  // re-validates every assignment against the PERSISTED enrollment
  // (ACADEMIC-01), so a request built by hand for an incompatible group is
  // still refused.
  useEffect(() => {
    if (!picker || picker.mode !== 'assign' || !canViewGroups) {
      setCompatibleGroups(null)
      return
    }
    const enr = pickerEnrollment
    if (!enr?.subject_id) {
      // Without even a subject there is nothing to narrow ON; showing the full
      // list is honest, and the server still decides.
      setCompatibleGroups(null)
      return
    }
    const params: Record<string, string | number> = { subject_id: enr.subject_id, limit: 100 }
    if (enr.program_id) params.program_id = enr.program_id
    if (enr.level_id) params.level_id = enr.level_id
    let cancelled = false
    setCompatibleBusy(true)
    void api
      .get<Group[]>('/api/v1/groups', params)
      .then((r) => {
        if (cancelled) return
        setCompatibleBusy(false)
        const wantedProgram = enr.program_id ?? null
        const wantedLevel = enr.level_id ?? null
        setCompatibleGroups(
          r.ok
            ? new Map(
                (r.data ?? [])
                  .filter(
                    (x) =>
                      (x.subject_id ?? null) === enr.subject_id &&
                      (x.program_id ?? null) === wantedProgram &&
                      (x.level_id ?? null) === wantedLevel,
                  )
                  .map((x) => [x.id, [x.code, x.name].filter(Boolean).join(' · ')]),
              )
            : null,
        )
      })
    return () => { cancelled = true }
  }, [picker, pickerEnrollment, canViewGroups])

  const pickerGroups = compatibleGroups ?? groupMap
  const groupOptions = useMemo(() => Array.from(pickerGroups.entries()), [pickerGroups])
  const optionLabel = (id: string) => compatibleGroups?.get(id) ?? groupMap.get(id) ?? '—'

  const groupName = (id: string | null | undefined): string | null => {
    if (!id) return null
    return groupMap.get(id) ?? null
  }

  const runEnrollmentAction = async (enrollmentId: string, target: string, currentStatus: string) => {
    setActionError(null)
    // REPAIR-04 — was a narrowed `{ ok, error?: { message? } }`, which threw away
    // the status and the error code the client already returns. The full result
    // type is what lets the refusal be categorized (§7) instead of printed raw;
    // every branch below already assigns an ApiResult<Enrollment>.
    let result: ApiResult<Enrollment> | null = null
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
      // Kept inside the panel: a refused transition must not blank the
      // workspace the operator is reading.
      setActionError(failureText(result.status, result.error, 'this enrollment change'))
      return
    }
    onNotice(`${labelFor(target, currentStatus)}d`)
    await onEnrollmentsChanged()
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

  const submitGroupChange = async () => {
    if (!picker || !pickerGroupId) return
    const targetGroupName = optionLabel(pickerGroupId)
    const currentGroupName = groupName(
      enrollments.find((en) => en.id === picker.enrollmentId)?.group_id ?? null,
    )
    const subject = studentDisplayName(student)
    const action =
      picker.mode === 'assign'
        ? `Assign ${subject} to group "${targetGroupName}"?`
        : `Transfer ${subject} from "${currentGroupName ?? 'no group'}" to "${targetGroupName}"?`
    if (!window.confirm(action)) return
    setPickerBusy(true)
    setPickerError(null)
    const r = await api.post<Enrollment>(
      picker.mode === 'assign'
        ? `/api/v1/enrollments/${picker.enrollmentId}/assign-group`
        : `/api/v1/enrollments/${picker.enrollmentId}/transfer-group`,
      { group_id: pickerGroupId },
    )
    setPickerBusy(false)
    if (!r.ok || !r.data) {
      setPickerError(failureText(r.status, r.error, picker.mode === 'assign' ? 'assigning the group' : 'transferring the group'))
      return
    }
    onNotice(picker.mode === 'assign' ? `Assigned to "${targetGroupName}".` : `Transferred to "${targetGroupName}".`)
    closePicker()
    await onEnrollmentsChanged()
  }

  if (!canViewEnrollments) {
    return (
      <EmptyState
        title="Enrollments are not available"
        hint={permissionDenied('enrollments.view', { contact: true })}
      />
    )
  }

  // FRONTEND V2 §8/§24 PHASE 4 — the same four columns on the shared table. The
  // cells read this render's name maps and the open picker's local state, so the
  // set is rebuilt per render rather than hoisted; nothing here sorts or filters
  // the rows, which arrive in the order the shell read them (§21).
  const columns: Column<Enrollment>[] = [
    {
      key: 'level',
      header: 'Level',
      cell: (enr) => {
        const subject = enr.subject_id ? subjectMap.get(enr.subject_id) : undefined
        const program = enr.program_id ? programMap.get(enr.program_id) : undefined
        return (
          <>
            <div>{[enr.level_code, enr.level_name].filter(Boolean).join(' · ') || '—'}</div>
            {(subject || program) ? (
              <div className="text-xs text-muted">
                {[subject, program].filter(Boolean).join(' · ')}
              </div>
            ) : null}
          </>
        )
      },
    },
    {
      key: 'group',
      header: 'Group',
      cell: (enr) => {
        const currentGroupId = enr.group_id ?? enr.current_group_id
        const currentGroup = groupName(currentGroupId)
        if (currentGroup) return <Link to={`/groups/${currentGroupId}`}>{currentGroup}</Link>
        // A group is recorded but its name has not arrived yet: say the name is
        // pending, never print the id in its place (P-06).
        return currentGroupId && !namesLoaded ? <span className="text-muted">…</span> : '—'
      },
    },
    { key: 'status', header: 'Status', cell: (enr) => <StatusBadge status={enr.status} /> },
    {
      key: 'actions',
      header: 'Actions',
      // Deliberately not `.row-actions`: that class holds a cell on one line,
      // and this one carries a wrapping button group and, when it is open, the
      // assign/transfer picker with its own explanations.
      cell: (enr) => {
        const currentGroupId = enr.group_id ?? enr.current_group_id
        const currentGroup = groupName(currentGroupId)
        const isPickerOpen = picker?.enrollmentId === enr.id
        return (
          <>
            {currentGroupId ? <Link to={`/groups/${currentGroupId}`}>Group</Link> : null}
            {canUpdateEnrollment ? (
              <div className="cell-actions">
                <Link
                  className="btn btn-secondary btn-sm"
                  to={`/students/${studentId}/registrations/${enr.id}/confirm`}
                >
                  Confirm registration
                </Link>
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
              <div className="group-picker">
                {picker?.mode === 'transfer' ? (
                  <p className="text-sm text-muted">
                    {`Current group: ${currentGroup ?? '—'}`}
                  </p>
                ) : null}
                {picker?.mode === 'assign' && compatibleGroups ? (
                  <p className="text-sm text-muted">
                    Only groups on this enrollment’s subject, program and level are listed.
                  </p>
                ) : null}
                <div className="row">
                  <label className="label" htmlFor="group-picker-select">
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
                    {groupOptions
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
                {pickerError ? <div className="alert alert-error" role="alert">{pickerError}</div> : null}
                {groupMap.size === 0 ? (
                  <p className="text-sm text-muted">
                    {permissionDenied('groups.view')} Group changes are unavailable without it.
                  </p>
                ) : null}
                {groupMap.size > 0 && !compatibleBusy && compatibleGroups?.size === 0 ? (
                  <p className="text-sm text-muted">
                    No group exists yet on this enrollment’s subject, program and level.
                    Groups are opened by management, never created automatically here.
                  </p>
                ) : null}
              </div>
            ) : null}
          </>
        )
      },
    },
  ]

  return (
    <div>
      {actionError ? <ErrorState message={actionError} /> : null}
      <div className="card card-flush">
        <DataTable
          rows={enrollments}
          rowKey={(enr) => enr.id}
          columns={columns}
          caption="Enrollments recorded for this student"
          emptyTitle="No enrollments"
          emptyHint={
            canEnroll
              ? 'This student is not enrolled in anything yet. Use + Enroll Student to register them in a program.'
              : 'This student is not enrolled in anything yet. Enrolling is done by a colleague with enrollment access.'
          }
        />
      </div>
      {!namesLoaded && enrollments.length > 0 ? (
        <LoadingState label="Resolving group, subject and program names…" />
      ) : null}
    </div>
  )
}
