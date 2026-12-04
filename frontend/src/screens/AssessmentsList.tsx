import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, type Assessment, type Group, type LevelRef, type Program, type Subject } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionRequiredNote } from '../auth/permissionMessages'

// P0 GATE 3 — human-readable subject/program/level columns via bounded name maps (no UUID primary).
// D2-C: subject and program/level are optional anchors; an absent anchor reads as
// an honest absence, never as a placeholder or raw id.
const codeName = (code?: string | null, name?: string | null) => [code, name].filter(Boolean).join(' · ')

const academicLabel = (
  map: Map<string, string>,
  id: string | null | undefined,
  canView: boolean,
  permission: string,
  absentLabel: string,
): string => {
  if (!id) return absentLabel
  return map.get(id) ?? (canView ? '—' : `— ${permissionRequiredNote(permission)}`)
}

export default function AssessmentsList() {
  const { user } = useAuth()
  const [params] = useSearchParams()
  // ACT-30 — the Group workspace hands off here with ?group_id=. The filter is
  // applied by the server (GET /assessments?group_id=), not by scanning every
  // assessment in the browser.
  const groupId = params.get('group_id') ?? ''
  const canCreate = user?.permissions?.includes('assessment.create') ?? false
  const canViewGroups = user?.permissions?.includes('groups.view') ?? false
  const canViewSubjects = user?.permissions?.includes('subjects.view') ?? false
  const canViewPrograms = user?.permissions?.includes('programs.view') ?? false
  const canViewLevels = user?.permissions?.includes('levels.view') ?? false
  const [items, setItems] = useState<Assessment[] | null>(null)
  const [groupLabel, setGroupLabel] = useState<string | null>(null)
  const [subjectMap, setSubjectMap] = useState<Map<string, string>>(new Map())
  const [programMap, setProgramMap] = useState<Map<string, string>>(new Map())
  const [levelMap, setLevelMap] = useState<Map<string, string>>(new Map())
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      setError(null)
      setItems(null)
      const r = await api.listAssessments(groupId ? { group_id: groupId } : undefined)
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load assessments')
        return
      }
      setItems(r.data ?? [])
    }
    void load()
  }, [groupId])

  // The banner names the group in words; without `groups.view` there is no
  // name to resolve, and the raw id is never printed as a label.
  useEffect(() => {
    if (!groupId || !canViewGroups) {
      setGroupLabel(null)
      return
    }
    void api.get<Group>(`/api/v1/groups/${groupId}`).then((r) => {
      if (r.ok && r.data) setGroupLabel(codeName(r.data.code, r.data.name))
    })
  }, [groupId, canViewGroups])

  useEffect(() => {
    if (!canViewSubjects) return
    void api.get<Subject[]>('/api/v1/subjects').then((r) => {
      if (r.ok) setSubjectMap(new Map((r.data ?? []).map((s) => [s.id, codeName(s.code, s.name)])))
    })
  }, [canViewSubjects])
  useEffect(() => {
    if (!canViewPrograms) return
    void api.get<Program[]>('/api/v1/programs').then((r) => {
      if (r.ok) setProgramMap(new Map((r.data ?? []).map((p) => [p.id, codeName(p.code, p.name)])))
    })
  }, [canViewPrograms])
  useEffect(() => {
    if (!canViewLevels) return
    void api.get<LevelRef[]>('/api/v1/levels').then((r) => {
      if (r.ok) setLevelMap(new Map((r.data ?? []).map((l) => [l.id, codeName(l.code, l.name)])))
    })
  }, [canViewLevels])

  return (
    <div>
      <div className="card-header"><h1>Assessments</h1></div>
      <div className="toolbar">
        <span className="text-muted">Assessment lifecycle: SCHEDULED → IN_PROGRESS → COMPLETED → PUBLISHED</span>
        {canCreate ? (
          <Link className="btn btn-primary" to="/assessments/new">+ New Assessment</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {groupId ? (
        <div className="toolbar" style={{ justifyContent: 'space-between' }}>
          <span>Showing assessments for {groupLabel ?? 'the selected group'}.</span>
          <Link to="/assessments">Show all assessments</Link>
        </div>
      ) : null}
      {!items && !error ? <LoadingState label="Loading assessments…" /> : null}
      {items && items.length === 0 ? (
        <EmptyState
          title={groupId ? 'No assessments for this group' : 'No assessments'}
          hint={canCreate ? 'Create an assessment to begin.' : undefined}
        />
      ) : null}
      {items && items.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Subject</th><th>Program</th><th>Level</th><th>Status</th><th>Scheduled</th><th>Results</th><th></th></tr>
            </thead>
            <tbody>
              {items.map((a) => {
                // ACT-30 — an unresolved reference reads as an em dash. The
                // previous truncated-UUID fallback was still a UUID on screen.
                const subjectLabel = academicLabel(subjectMap, a.subject_id, canViewSubjects, 'subjects.view', 'Not set')
                const programLabel = academicLabel(programMap, a.program_id, canViewPrograms, 'programs.view', 'Not set')
                const levelLabel = academicLabel(levelMap, a.level_id, canViewLevels, 'levels.view', 'Not set')
                return (
                <tr key={a.id}>
                  <td>{subjectLabel}</td>
                  <td>{programLabel}</td>
                  <td>{levelLabel}</td>
                  <td><StatusBadge status={a.status} /></td>
                  <td>{a.scheduled_date ?? '—'}</td>
                  <td>{a.results.length}</td>
                  <td><Link to={`/assessments/${a.id}`}>View</Link></td>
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
