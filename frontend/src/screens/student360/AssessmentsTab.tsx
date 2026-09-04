import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Assessment } from '../../api/client'
import DataTable, { type Column } from '../../components/DataTable'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../../components/ui'
import { useAuth } from '../../auth/AuthContext'
import { permissionDenied } from '../../auth/permissionMessages'
import type { Student360TabProps } from './tabs'

// ACT-14 — Student 360 Assessments panel.
//
// Read through the certified ``student_id`` filter, and only this student's
// result is shown from each assessment's result set.
//
// The panel lists assessments and their recorded results. It derives no
// progress, trend or trajectory from them: AS-4 (Student Progress) is
// NOT_DECIDED, and a chart assembled from these rows would build it without a
// ruling.

export default function AssessmentsTab({ studentId }: Student360TabProps) {
  const { user } = useAuth()
  const canViewAssessments = user?.permissions?.includes('assessment.view') ?? false

  const [assessments, setAssessments] = useState<Assessment[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!canViewAssessments) return
    let cancelled = false
    const load = async () => {
      const r = await api.get<Assessment[]>('/api/v1/assessments', { student_id: studentId })
      if (cancelled) return
      if (!r.ok) {
        setError(r.error?.message ?? 'Could not load assessments')
        setAssessments([])
        return
      }
      setAssessments(r.data ?? [])
    }
    void load()
    return () => { cancelled = true }
  }, [canViewAssessments, studentId])

  if (!canViewAssessments) {
    return (
      <EmptyState
        title="Assessments are not available"
        hint={permissionDenied('assessment.view', { contact: true })}
      />
    )
  }

  if (assessments === null) return <LoadingState label="Loading assessments…" />

  // FRONTEND V2 §8/§24 PHASE 4. The result cell keeps joining only what the
  // backend recorded for THIS student — no derived progress, trend or
  // trajectory, because AS-4 is NOT_DECIDED.
  const columns: Column<Assessment>[] = [
    { key: 'status', header: 'Status', cell: (a) => <StatusBadge status={a.status} /> },
    {
      key: 'scheduled',
      header: 'Scheduled',
      className: 'col-nowrap',
      cell: (a) => (a.scheduled_date ? new Date(a.scheduled_date).toLocaleDateString() : '—'),
    },
    {
      key: 'result',
      header: 'Result',
      cell: (a) => {
        const mine = (a.results ?? []).find((res) => res.student_id === studentId)
        return mine
          ? [
              mine.pass_fail,
              mine.overall_score != null ? String(mine.overall_score) : null,
              mine.overall_grade,
            ]
              .filter(Boolean)
              .join(' · ')
          : '—'
      },
    },
    {
      key: 'open',
      header: <span className="sr-only">Actions</span>,
      align: 'end',
      cell: (a) => <Link to={`/assessments/${a.id}`}>View</Link>,
    },
  ]

  return (
    <div>
      {error ? <ErrorState message={error} /> : null}
      <div className="card card-flush">
        {assessments.length === 0 ? (
          <EmptyState title="No assessments for this student" />
        ) : (
          <DataTable
            rows={assessments}
            rowKey={(a) => a.id}
            columns={columns}
            caption="Assessments recorded for this student"
          />
        )}
      </div>
    </div>
  )
}
