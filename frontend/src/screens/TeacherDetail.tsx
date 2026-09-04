import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type Teacher, type Group, type GroupTeacherAssignment } from '../api/client'
import { DetailItem, EmptyState, ErrorState, LoadingState, StatusBadge, teacherRoleLabel } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Teacher detail + lifecycle (is_active only — the certified RT lifecycle;
// NO delete UI). Deactivation asks for confirmation; backend errors
// (400/403/409) surface as visible failure states.
//
// ACT-28 (GOV-11) adds the read-only "Groups" panel: the same Group-owned
// relation seen from the teacher's side. It is gated on `groups.view` — the
// gate does not move because the path starts with /teachers — and it is NOT a
// teacher-scoped view: nothing here filters by "the caller's own" groups (R8
// keeps T-6 MISSING). Assignment is managed on the group, not here.

// An unresolved group reference reads as an em dash. Printing the raw id would
// put a UUID on screen as a label, which the Group/Teacher UX forbids.
const refLabel = (map: Map<string, string>, id?: string | null) => (id ? map.get(id) ?? '—' : '—')

export default function TeacherDetail() {
  const { teacherId } = useParams<{ teacherId: string }>()
  const { user } = useAuth()
  const canUpdate = user?.permissions?.includes('teachers.update') ?? false
  const canViewGroups = user?.permissions?.includes('groups.view') ?? false
  // OWNER DECISION D-3B: compensation is gated on its own canonical
  // permission, not on teachers.view. The backend is the security boundary
  // (it emits salary=null without this code); this gate is a UI-consistency
  // measure so the "Salary" row is not rendered when the caller cannot see it.
  const canViewCompensation = user?.permissions?.includes('teachers.compensation.view') ?? false
  const [teacher, setTeacher] = useState<Teacher | null>(null)
  const [assignments, setAssignments] = useState<GroupTeacherAssignment[] | null>(null)
  const [groupMap, setGroupMap] = useState<Map<string, string>>(new Map())
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const load = async () => {
    if (!teacherId) return
    setError(null)
    const r = await api.getTeacher(teacherId)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Teacher not found')
      return
    }
    setTeacher(r.data)
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [teacherId])

  useEffect(() => {
    if (!teacherId || !canViewGroups) return
    const loadGroups = async () => {
      const r = await api.listTeacherGroups(teacherId, { limit: 100 })
      if (r.ok) setAssignments(Array.isArray(r.data) ? r.data : [])
      // Group labels come from the group list the caller can already read.
      // Bounded like every other name-resolution read (the route caps at 100).
      const g = await api.get<Group[]>('/api/v1/groups', { limit: 100 })
      if (g.ok && Array.isArray(g.data)) {
        setGroupMap(new Map(g.data.map((grp) => [grp.id, [grp.code, grp.name].filter(Boolean).join(' · ')])))
      }
    }
    void loadGroups()
  }, [teacherId, canViewGroups])

  const setActive = async (isActive: boolean) => {
    if (!teacherId) return
    if (!isActive && !window.confirm('Deactivate this teacher? The teacher record remains and can be reactivated (no deletion occurs).')) {
      return
    }
    setBusy(true); setError(null); setNotice(null)
    const r = await api.updateTeacher(teacherId, { is_active: isActive })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Lifecycle update failed')
      return
    }
    setNotice(isActive ? 'Teacher reactivated' : 'Teacher deactivated')
    await load()
  }

  if (error) return <ErrorState message={error} />
  if (!teacher) return <LoadingState label="Loading teacher…" />

  return (
    <div>
      <Link to="/teachers">← Teachers</Link>
      <div className="toolbar" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 8 }}>
        <h1 style={{ margin: 0 }}>{teacher.first_name} {teacher.last_name}</h1>
        {canUpdate ? (
          <div style={{ display: 'flex', gap: 8 }}>
            <Link className="btn btn-secondary" to={`/teachers/${teacher.id}/edit`}>Edit</Link>
            {teacher.is_active ? (
              <button className="btn btn-secondary" disabled={busy} onClick={() => void setActive(false)}>
                {busy ? 'Working…' : 'Deactivate'}
              </button>
            ) : (
              <button className="btn btn-primary" disabled={busy} onClick={() => void setActive(true)}>
                {busy ? 'Working…' : 'Reactivate'}
              </button>
            )}
          </div>
        ) : null}
      </div>
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      <div className="card">
        <div className="detail-grid">
          <DetailItem label="Employee code" value={teacher.employee_code} />
          <DetailItem label="Status" value={<StatusBadge status={teacher.is_active ? 'ACTIVE' : 'INACTIVE'} />} />
          <DetailItem label="Email" value={teacher.email} />
          <DetailItem label="Phone" value={teacher.phone} />
          <DetailItem label="Specialization" value={teacher.specialization} />
          <DetailItem label="Qualification" value={teacher.qualification} />
          <DetailItem label="Hire date" value={teacher.hire_date} />
          {/* OWNER DECISION D-3B (salary protection): compensation is gated on
              the canonical `teachers.compensation.view` permission — NOT on
              `teachers.view`. The backend is the security boundary and already
              strips `salary` to null for callers without the code; this render
              gate keeps the UI consistent (no empty "Salary —" row that would
              imply the field exists but is blank). School Admin holds the code
              during the transition; Teacher/Receptionist do not. */}
          {canViewCompensation ? (
            <DetailItem label="Salary" value={teacher.salary == null ? '—' : String(teacher.salary)} />
          ) : null}
        </div>
      </div>
      {canViewGroups ? (
        <>
          <h2 style={{ marginTop: 24 }}>Groups</h2>
          <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            {assignments && assignments.length === 0 ? (
              <EmptyState title="This teacher has no group assignment" />
            ) : (
              <table className="table">
                <thead>
                  <tr><th>Group</th><th>Role</th><th>From</th><th>To</th></tr>
                </thead>
                <tbody>
                  {(assignments ?? []).map((a) => {
                    const label = refLabel(groupMap, a.group_id)
                    return (
                      <tr key={a.id}>
                        <td>
                          <Link
                            to={`/groups/${a.group_id}`}
                            aria-label={label === '—' ? 'Open this group' : undefined}
                          >
                            {label}
                          </Link>
                        </td>
                        {/* ACT-30: the role reads in words; the ratified token
                            (PRIMARY/CO_TEACHER/SUBSTITUTE) is not a UI label. */}
                        <td><StatusBadge status={a.role} label={teacherRoleLabel(a.role)} /></td>
                        <td>{a.effective_from}</td>
                        {/* A closed interval stays visible: it is the answer to
                            "which groups did this teacher take?" (R4). */}
                        <td>{a.effective_to ?? 'Current'}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            )}
          </div>
        </>
      ) : null}
    </div>
  )
}
