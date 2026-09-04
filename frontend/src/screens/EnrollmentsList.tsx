import { Link, useSearchParams } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { api, type Enrollment, type Group, type Student } from '../api/client'
import PageHeader from '../components/PageHeader'
import DataTable, { type Column } from '../components/DataTable'
import { EmptyState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'
import { loadFailureText } from '../components/operatorGuidance'
import { studentDisplayName } from '../api/studentSearch'

// P0 GATE 3 — human-readable enrollment rows.
// Student → Subject/Program/Level → Group → Status. No UUID prefix as primary.
//
// FRONTEND V2 §9, §24 PHASE 4: the list keeps its two URL narrowings and its
// four reads. It gains the shared table and a header that says which of the
// three views is on screen, because "one enrollment" and "all enrollments"
// looked identical apart from a sentence of body text.
const codeName = (code?: string | null, name?: string | null) => [code, name].filter(Boolean).join(' · ')

export default function EnrollmentsList() {
  const { user } = useAuth()
  // ACT-10 (E-5): ``?group_id=`` narrows this list to one group's roster with
  // a bounded server query. The rows are CURRENT members; a membership a
  // later assignment closed is history and is not a roster row. The count of
  // rows is not an occupancy figure (G-2, G-7 are NOT_DECIDED).
  const [searchParams] = useSearchParams()
  const groupFilter = searchParams.get('group_id') ?? ''
  // ACT-13: ``?enrollment_id=`` opens this screen on exactly one enrollment —
  // the target of the forward link on AdmissionDetail. It reads the single-row
  // endpoint rather than filtering a list client-side, so the row is fetched by
  // id and a reference the tenant does not own simply fails to resolve. This is
  // narrowing, not a detail route: the same table renders, one row deep.
  const enrollmentFilter = searchParams.get('enrollment_id') ?? ''
  const canView = user?.permissions?.includes('enrollments.view') ?? false
  const canCreate = user?.permissions?.includes('enrollments.create') ?? false
  const canViewStudents = user?.permissions?.includes('students.view') ?? false
  const canViewGroups = user?.permissions?.includes('groups.view') ?? false

  const [enrollments, setEnrollments] = useState<Enrollment[] | null>(null)
  const [studentMap, setStudentMap] = useState<Map<string, string>>(new Map())
  const [groupMap, setGroupMap] = useState<Map<string, string>>(new Map())
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!canView) return
    const load = async () => {
      setError(null)
      // ACT-13: one enrollment by id when the forward link asked for one.
      if (enrollmentFilter) {
        const one = await api.get<Enrollment>(`/api/v1/enrollments/${enrollmentFilter}`)
        if (!one.ok) {
          setError(loadFailureText(one.status, one.error, 'this enrollment'))
          return
        }
        setEnrollments(one.data && typeof one.data.id === 'string' ? [one.data] : [])
        return
      }
      const r = await api.get<Enrollment[]>(
        '/api/v1/enrollments',
        groupFilter ? { group_id: groupFilter } : undefined,
      )
      if (!r.ok) {
        setError(loadFailureText(r.status, r.error, 'the enrollments'))
        return
      }
      setEnrollments(Array.isArray(r.data) ? r.data : [])
    }
    void load()
  }, [canView, groupFilter, enrollmentFilter])

  useEffect(() => {
    if (!canView || !enrollments || enrollments.length === 0) return
    if (canViewStudents) {
      void api.get<Student[]>('/api/v1/students', { limit: 100 }).then((r) => {
        if (r.ok) setStudentMap(new Map((r.data ?? []).map((s) => [s.id, studentDisplayName(s)])))
      })
    }
    if (canViewGroups) {
      void api.get<Group[]>('/api/v1/groups', { limit: 100 }).then((r) => {
        if (r.ok) setGroupMap(new Map((r.data ?? []).map((g) => [g.id, codeName(g.code, g.name)])))
      })
    }
  }, [canView, enrollments, canViewStudents, canViewGroups])

  if (!canView) return <EmptyState title="No access" hint={permissionDenied('enrollments.view', { contact: true })} />

  const columns: Column<Enrollment>[] = [
    {
      key: 'student',
      header: 'Student',
      cell: (e) => <Link to={`/students/${e.student_id}`}>{studentMap.get(e.student_id) ?? '—'}</Link>,
    },
    {
      key: 'level',
      header: 'Level',
      cell: (e) => [e.level_code, e.level_name].filter(Boolean).join(' · ') || '—',
    },
    {
      key: 'group',
      header: 'Group',
      cell: (e) => {
        const groupId = e.group_id ?? e.current_group_id
        return groupId ? <Link to={`/groups/${groupId}`}>{groupMap.get(groupId) ?? '—'}</Link> : '—'
      },
    },
    { key: 'status', header: 'Status', cell: (e) => <StatusBadge status={e.status} /> },
    {
      key: 'actions',
      header: '',
      align: 'end',
      className: 'row-actions',
      cell: (e) => <Link to={`/students/${e.student_id}`}>Student</Link>,
    },
  ]

  const subtitle = enrollmentFilter
    ? 'One enrollment, opened from the request it came from.'
    : groupFilter
      ? 'Current members of one group.'
      : 'Every enrollment recorded at this school.'

  return (
    <div>
      <PageHeader
        title="Enrollments"
        subtitle={subtitle}
        actions={canCreate ? <Link className="btn btn-primary" to="/students">+ New Enrollment</Link> : null}
        meta={enrollmentFilter || groupFilter ? (
          <>
            {/* ACT-13: the same escape hatch the roster filter offers. A narrowed
                view must always say it is narrowed and offer the way back. */}
            {enrollmentFilter ? (
              <span className="text-sm" data-testid="enrollment-filter-note">
                Showing one enrollment{' — '}
                <Link to="/enrollments">show all enrollments</Link>
              </span>
            ) : null}
            {groupFilter ? (
              <span className="text-sm" data-testid="roster-filter-note">
                Showing the roster of{' '}
                {groupMap.get(groupFilter) ?? groupFilter}
                {' — '}
                <Link to="/enrollments">show all enrollments</Link>
              </span>
            ) : null}
          </>
        ) : undefined}
      />
      <div className="card card-flush">
        <DataTable
          error={error}
          rows={enrollments}
          rowKey={(e) => e.id}
          columns={columns}
          caption="Enrollments"
          loadingLabel="Loading enrollments…"
          emptyTitle={enrollmentFilter
            ? 'Enrollment not found'
            : groupFilter ? 'No enrollments in this group' : 'No enrollments found'}
        />
      </div>
    </div>
  )
}
