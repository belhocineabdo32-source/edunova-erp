import { useEffect, useState } from 'react'
import {
  api,
  type AttendanceRecord,
  type AttendanceStatusValue,
  type Enrollment,
  type LearningSession,
} from '../../api/client'
import DataTable, { type Column } from '../../components/DataTable'
import { EmptyState, LoadingState, StatusBadge } from '../../components/ui'
import { useAuth } from '../../auth/AuthContext'
import { permissionDenied } from '../../auth/permissionMessages'
import type { Student360TabProps } from './tabs'

// ACT-14 — Student 360 Attendance panel.
//
// Attendance is recorded per enrollment against a session (A-2), so the register
// is read per enrollment and the session ids are resolved to a readable time.
// When a session cannot be resolved the row says so; it never falls back to
// printing the UUID, which is the S360-6 / P-06 violation ACT-02 repaired and
// this act must not reintroduce.
//
// The panel reports what is recorded and nothing derived from it: no attendance
// rate, no threshold, no "at risk" flag. A-5 is NOT_DECIDED and sits in the
// POLICY_UNDEFINED register, and a percentage on a student page is exactly how
// an undecided threshold gets built by accident. The per-enrollment counts below
// are a tally of the rows on screen, not a judgement about them.

const STATUSES: AttendanceStatusValue[] = ['present', 'late', 'absent', 'excused']

export default function AttendanceTab({ enrollments }: Student360TabProps) {
  const { user } = useAuth()
  const canViewAttendance = user?.permissions?.includes('attendance.view') ?? false

  const [byEnrollment, setByEnrollment] = useState<Record<string, AttendanceRecord[]> | null>(null)
  const [sessionMap, setSessionMap] = useState<Map<string, string>>(new Map())

  useEffect(() => {
    if (!canViewAttendance) return
    let cancelled = false
    const load = async () => {
      const [sessions, ...records] = await Promise.all([
        api.get<LearningSession[]>('/api/v1/sessions', { limit: 100 }),
        ...enrollments.map(async (en: Enrollment) => {
          const r = await api.get<AttendanceRecord[]>(`/api/v1/enrollments/${en.id}/attendance`)
          return { id: en.id, rows: r.ok ? (r.data ?? []) : [] }
        }),
      ])
      if (cancelled) return
      if (sessions.ok) {
        setSessionMap(new Map(
          (sessions.data ?? []).map((s) => [
            s.id,
            s.starts_at ? new Date(s.starts_at).toLocaleString() : s.id,
          ]),
        ))
      }
      setByEnrollment(Object.fromEntries(records.map((r) => [r.id, r.rows])))
    }
    void load()
    return () => { cancelled = true }
  }, [canViewAttendance, enrollments])

  if (!canViewAttendance) {
    return (
      <EmptyState
        title="Attendance is not available"
        hint={permissionDenied('attendance.view', { contact: true })}
      />
    )
  }

  if (enrollments.length === 0) {
    return (
      <div className="card card-flush">
        <EmptyState title="No enrollment" hint="Attendance is recorded per enrollment." />
      </div>
    )
  }

  if (byEnrollment === null) {
    return <LoadingState label="Loading attendance…" />
  }

  // FRONTEND V2 §8/§24 PHASE 4 — the register renders on the shared table with
  // the same two columns the local markup carried. The cells read ``sessionMap``
  // from this render, which is why the columns are declared here and not at
  // module scope; nothing is sorted or filtered on this side (§21).
  const columns: Column<AttendanceRecord>[] = [
    {
      key: 'session',
      header: 'Session',
      className: 'col-nowrap',
      cell: (rec) => sessionMap.get(rec.session_id) ?? '— session unavailable',
    },
    { key: 'status', header: 'Status', cell: (rec) => <StatusBadge status={rec.status} /> },
  ]

  return (
    <div className="card card-flush">
      {enrollments.map((enr) => {
        const rows = byEnrollment[enr.id] ?? []
        // ACT-02 / P-06: the level code names the block. Without one, say so —
        // never the enrollment id.
        if (rows.length === 0) {
          return (
            <div key={enr.id} className="attendance-block">
              <div className="attendance-block-title">{enr.level_code ?? '— level not set'}</div>
              <EmptyState title="No attendance records for this enrollment" />
            </div>
          )
        }
        const counts = STATUSES.map((s) => rows.filter((r) => r.status === s).length)
        // The most recent sessions first, and only the most recent 20 — the same
        // window this panel has always shown. The tally above counts every row
        // that was read, so when the window cuts the register short the panel
        // says so instead of letting the two numbers disagree in silence (§5).
        const shown = rows.slice().reverse().slice(0, 20)
        return (
          <div key={enr.id} className="attendance-block">
            <div className="attendance-block-title">
              {enr.level_code ?? '— level not set'} ·{' '}
              <span className="text-muted">
                {rows.length} sessions — {counts[0]} present · {counts[1]} late · {counts[2]} absent · {counts[3]} excused
              </span>
            </div>
            <DataTable
              rows={shown}
              rowKey={(rec) => rec.id}
              columns={columns}
              caption={`Attendance recorded for ${enr.level_code ?? 'this enrollment'}`}
            />
            {shown.length < rows.length ? (
              <p className="text-sm text-muted">
                Showing the {shown.length} most recent of {rows.length} recorded sessions.
              </p>
            ) : null}
          </div>
        )
      })}
    </div>
  )
}
