import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, type Program, type Subject } from '../api/client'
import { UNASSIGNED_SUBJECT_LABEL } from '../api/academicContext'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Academic Configuration — Programs (ADR-031 Program BC).
// Program = the teaching program / method / methodology used for a subject
// (e.g., Family and Friends, Beehive, Édito). Lifecycle: is_active boolean
// ONLY (no status enum). Deletion uses the existing backend guard — a
// program referenced by curricula/enrollments/groups returns 409 and the
// backend error is surfaced as-is (no cascade, no bypass).
// Each program drills into its Curricula (Phase 1: Program → 0..N Curriculum).
//
// ACT-23 (ADR-033 §20.6/§20.8): the Placement test column displays the one
// released Program flag. It is a declaration, not a gate — a program that
// requires a placement test still deactivates and still deletes here, because
// §20.7 puts the only authorized gate on Admission's own Confirm command.
export default function ProgramsList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('programs.create') ?? false
  const canUpdate = user?.permissions?.includes('programs.update') ?? false
  const canDelete = user?.permissions?.includes('programs.delete') ?? false
  const canViewCurricula = user?.permissions?.includes('curriculum.view') ?? false
  const canViewSubjects = user?.permissions?.includes('subjects.view') ?? false
  // Contextual navigation: ?subject_id=<id> pre-narrows this list to one
  // subject (the SubjectsList "Programs →" link). It initializes the existing
  // subjectFilter control, so the operator can still clear or change it.
  const [searchParams] = useSearchParams()
  const [programs, setPrograms] = useState<Program[] | null>(null)
  const [subjects, setSubjects] = useState<Subject[] | null>(null)
  const [search, setSearch] = useState('')
  const [subjectFilter, setSubjectFilter] = useState(searchParams.get('subject_id') ?? '')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const [programResult, subjectResult] = await Promise.all([
        api.get<Program[]>('/api/v1/programs'),
        canViewSubjects ? api.get<Subject[]>('/api/v1/subjects') : api.noop<Subject[]>(),
      ])
      if (!programResult.ok) {
        setError(programResult.error?.message ?? 'Failed to load programs')
        return
      }
      setPrograms(programResult.data ?? [])
      if (subjectResult.ok && Array.isArray(subjectResult.data)) {
        setSubjects(subjectResult.data)
      }
    }
    void load()
  }, [canViewSubjects])

  const subjectById = useMemo(
    () => new Map((subjects ?? []).map((s) => [s.id, s] as const)),
    [subjects],
  )

  const subjectLabel = (program: Program): string => {
    if (!program.subject_id) return UNASSIGNED_SUBJECT_LABEL
    const subject = subjectById.get(program.subject_id)
    return subject ? `${subject.code} · ${subject.name}` : 'Subject unavailable'
  }

  const filteredPrograms = useMemo(() => {
    const needle = search.trim().toLowerCase()
    return (programs ?? []).filter((p) => {
      if (subjectFilter === '__no_subject__' && p.subject_id) return false
      if (subjectFilter && subjectFilter !== '__no_subject__' && p.subject_id !== subjectFilter) return false
      if (!needle) return true
      return `${p.code} ${p.name}`.toLowerCase().includes(needle)
    })
  }, [programs, search, subjectFilter])

  const toggle = async (p: Program) => {
    const next = !p.is_active
    if (!window.confirm(`${next ? 'Activate' : 'Deactivate'} program ${p.code}?`)) return
    setBusy(true)
    const r = await api.put<Program>(`/api/v1/programs/${p.id}`, { is_active: next })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Failed to update program')
      return
    }
    setPrograms((prev) => (prev ?? []).map((x) => (x.id === r.data?.id ? r.data : x)))
  }

  const remove = async (p: Program) => {
    if (!window.confirm(`Delete program ${p.code}? This is refused when the program is referenced by curricula, enrollments or groups.`)) return
    setBusy(true)
    const r = await api.delete(`/api/v1/programs/${p.id}`)
    setBusy(false)
    if (!r.ok) {
      setError(r.error?.message ?? 'Failed to delete program')
      return
    }
    setPrograms((prev) => (prev ?? []).filter((x) => x.id !== p.id))
  }

  return (
    <div>
      <div className="card-header"><h1>Programs</h1></div>
      <div className="toolbar">
        <span className="text-muted">Teaching programs / methods — each program holds its own curricula</span>
        <input
          id="program-search"
          className="input"
          type="search"
          placeholder="Search code or name"
          aria-label="Search programs"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{ maxWidth: 240 }}
        />
        <select
          id="program-subject-filter"
          className="select"
          aria-label="Filter programs by subject"
          value={subjectFilter}
          onChange={(e) => setSubjectFilter(e.target.value)}
          style={{ maxWidth: 240 }}
          disabled={!canViewSubjects}
        >
          <option value="">All subjects</option>
          <option value="__no_subject__">{UNASSIGNED_SUBJECT_LABEL}</option>
          {(subjects ?? []).map((s) => (
            <option key={s.id} value={s.id}>{s.code} · {s.name}</option>
          ))}
        </select>
        {canCreate ? (
          <Link className="btn btn-primary" to="/programs/new">+ Add Program</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!programs && !error ? <LoadingState label="Loading programs…" /> : null}
      {programs && programs.length === 0 ? (
        <EmptyState title="No programs" hint={canCreate ? 'Add the first program to begin.' : undefined} />
      ) : null}
      {programs && programs.length > 0 && filteredPrograms.length === 0 ? (
        <EmptyState title="No programs match the filters" hint="Clear the search or subject filter to see every program." />
      ) : null}
      {filteredPrograms.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Code</th><th>Name</th><th>Subject</th><th>Order</th><th>Status</th><th>Placement test</th><th></th></tr>
            </thead>
            <tbody>
              {filteredPrograms.map((p) => (
                <tr key={p.id}>
                  <td>{p.code}</td>
                  <td>{p.name}</td>
                  <td>{subjectLabel(p)}</td>
                  <td>{p.display_order}</td>
                  <td><StatusBadge status={p.is_active ? 'ACTIVE' : 'INACTIVE'} /></td>
                  <td>{p.requires_placement_test ? 'Required' : '—'}</td>
                  <td>
                    {canViewCurricula ? <Link to={`/programs/${p.id}/curricula`}>Curricula →</Link> : null}
                    {canUpdate ? <span className="sep"> · </span> : null}
                    {canUpdate ? <Link to={`/programs/${p.id}/edit`}>Edit</Link> : null}
                    {canUpdate ? <span className="sep"> · </span> : null}
                    {canUpdate ? (
                      <button className="linklike" disabled={busy} onClick={() => void toggle(p)}>
                        {p.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    ) : null}
                    {canDelete ? <span className="sep"> · </span> : null}
                    {canDelete ? (
                      <button className="linklike" disabled={busy} onClick={() => void remove(p)}>Delete</button>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}
