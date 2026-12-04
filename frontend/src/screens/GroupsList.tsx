import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Curriculum, type Group, type LevelRef, type Program, type Subject } from '../api/client'
import { INACTIVE_MARKER, buildLevelContext, programsForSubject } from '../api/academicContext'
import PageHeader from '../components/PageHeader'
import DataTable, { type Column } from '../components/DataTable'
import { FilterBar, FilterField } from '../components/FilterBar'
import Pagination from '../components/Pagination'
import { StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

const PAGE_SIZE = 20

const codeName = (code?: string | null, name?: string | null) => [code, name].filter(Boolean).join(' · ')

/**
 * R-2.3 case A — a SEARCH filter, not a creation selector.
 *
 * These three controls narrow an existing catalogue, and live groups sit under
 * deactivated academic records (`eng` and `PRG-B1` are both deactivated and both
 * still carry groups). Dropping them here would make those groups unfindable, so
 * a deactivated record stays offered and is marked instead of removed. This is a
 * deliberate divergence from PA-01 §8.3's blanket phrasing, which does not
 * distinguish searching from creating.
 */
const filterLabel = (label: string, isActive?: boolean) =>
  isActive === false ? `${label}${INACTIVE_MARKER}` : label

// ACT-30 — an unresolved reference reads as an em dash, never as a raw id.
const refLabel = (map: Map<string, string>, id?: string | null) =>
  (id ? map.get(id) : undefined) ?? '—'

/**
 * ACT-30 (Groups V2) — the group finder.
 *
 * The three narrowing controls are the ratified server-side filters on
 * GET /groups (subject_id / program_id / level_id, ACT-29). They are applied by
 * the backend: this screen never pages the whole catalogue to filter it in the
 * browser, and the narrowing is not a security boundary either — `groups.view`
 * is what authorizes the read.
 *
 * The academic columns are resolved through the same reference APIs
 * GroupDetail uses, each behind its own permission. No capacity/occupancy
 * figure is derived here: G-2 and G-7 are NOT_DECIDED, so the capacity column
 * is the declared min–max the group carries and nothing more.
 *
 * FRONTEND V2 §10, §24 PHASE 4: the finder keeps exactly these capabilities and
 * gains the shared filter bar / table / pager. It does NOT gain a teacher or
 * student count column — no group read returns either, and §10 forbids inventing
 * occupancy or teacher scope.
 */
export default function GroupsList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('groups.create') ?? false
  const canUpdate = user?.permissions?.includes('groups.update') ?? false
  const canViewSubjects = user?.permissions?.includes('subjects.view') ?? false
  const canViewPrograms = user?.permissions?.includes('programs.view') ?? false
  const canViewCurricula = user?.permissions?.includes('curriculum.view') ?? false
  const canViewLevels = user?.permissions?.includes('levels.view') ?? false
  const [groups, setGroups] = useState<Group[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [page, setPage] = useState(0)
  const [subjectId, setSubjectId] = useState('')
  const [programId, setProgramId] = useState('')
  const [levelId, setLevelId] = useState('')
  // Page-local refinement only, and labelled as such: GET /groups has no text
  // search parameter, so a "Search" box that posted one was a dead control.
  const [refine, setRefine] = useState('')
  const [subjects, setSubjects] = useState<Subject[]>([])
  const [programs, setPrograms] = useState<Program[]>([])
  const [curricula, setCurricula] = useState<Curriculum[]>([])
  const [levels, setLevels] = useState<LevelRef[]>([])

  useEffect(() => {
    const load = async () => {
      setError(null)
      setGroups(null)
      const result = await api.get<Group[]>('/api/v1/groups', {
        limit: PAGE_SIZE,
        offset: page * PAGE_SIZE,
        subject_id: subjectId || undefined,
        program_id: programId || undefined,
        level_id: levelId || undefined,
      })
      if (!result.ok) {
        setError(result.error?.message ?? 'Failed to load groups')
        return
      }
      setGroups(Array.isArray(result.data) ? result.data : [])
    }
    void load()
  }, [page, subjectId, programId, levelId])

  // Reference data for the filters and the academic columns. Each read is
  // bounded and gated; a failure leaves the map empty and the column falls
  // back to an em dash.
  useEffect(() => {
    const tasks: Array<Promise<void>> = []
    if (canViewSubjects) {
      tasks.push((async () => {
        const r = await api.get<Subject[]>('/api/v1/subjects', { limit: 100 })
        if (r.ok) setSubjects(Array.isArray(r.data) ? r.data : [])
      })())
    }
    if (canViewPrograms) {
      tasks.push((async () => {
        const r = await api.get<Program[]>('/api/v1/programs', { limit: 100 })
        if (r.ok) setPrograms(Array.isArray(r.data) ? r.data : [])
      })())
    }
    if (canViewCurricula) {
      tasks.push((async () => {
        const r = await api.get<Curriculum[]>('/api/v1/curricula', { limit: 100 })
        if (r.ok) setCurricula(Array.isArray(r.data) ? r.data : [])
      })())
    }
    if (canViewLevels) {
      tasks.push((async () => {
        const r = await api.get<LevelRef[]>('/api/v1/levels', { limit: 100 })
        if (r.ok) setLevels(Array.isArray(r.data) ? r.data : [])
      })())
    }
    Promise.all(tasks).catch(() => { /* maps stay empty → em-dash fallback */ })
  }, [canViewSubjects, canViewPrograms, canViewCurricula, canViewLevels])

  const subjectMap = useMemo(
    () => new Map(subjects.map((s) => [s.id, codeName(s.code, s.name)])), [subjects],
  )
  const programMap = useMemo(
    () => new Map(programs.map((p) => [p.id, codeName(p.code, p.name)])), [programs],
  )
  const levelMap = useMemo(
    () => new Map(levels.map((l) => [l.id, codeName(l.code, l.name)])), [levels],
  )
  // Level → Curriculum → Program: the same resolution the backend validator
  // uses, so the Level filter only offers levels that belong to the chosen
  // program instead of the whole catalogue.
  const programByCurriculum = useMemo(
    () => new Map(curricula.map((c) => [c.id, c.program_id])), [curricula],
  )
  // D2 flexible academic depth: Subject is the stable anchor. Program and Level
  // are optional refinements, so choosing a Subject narrows the Program choices
  // without requiring one. The Level filter offers the whole catalogue, each
  // option named with its Program, and narrows once a Program is chosen.
  const programChoices = useMemo(
    () => programsForSubject(programs, subjectId),
    [programs, subjectId],
  )
  const levelChoices = useMemo(() => {
    if (!programId) return levels
    return levels.filter((l) => programByCurriculum.get(l.curriculum_id) === programId)
  }, [levels, programId, programByCurriculum])

  // R-2.1 — the Level filter offered "L1 · Level 1" up to six times over, one per
  // Program, with nothing to tell them apart until a Program was also chosen.
  // The label is composed from the same Level → Curriculum → Program chain the
  // filter above already resolves, and carries the inactive marker for the
  // historical rows this screen must keep offering.
  const levelContext = useMemo(() => buildLevelContext(curricula, programs), [curricula, programs])

  const visible = useMemo(() => {
    const rows = groups ?? []
    const needle = refine.trim().toLowerCase()
    if (!needle) return rows
    return rows.filter((g) =>
      `${g.code ?? ''} ${g.name ?? ''}`.toLowerCase().includes(needle))
  }, [groups, refine])

  const filtered = Boolean(subjectId || programId || levelId)

  const clearFilters = () => {
    setSubjectId('')
    setProgramId('')
    setLevelId('')
    setPage(0)
  }

  const columns: Column<Group>[] = [
    { key: 'code', header: 'Code', cell: (g) => g.code },
    { key: 'name', header: 'Name', cell: (g) => <Link to={`/groups/${g.id}`}>{g.name}</Link> },
    { key: 'subject', header: 'Subject', cell: (g) => refLabel(subjectMap, g.subject_id) },
    { key: 'program', header: 'Program', cell: (g) => refLabel(programMap, g.program_id), secondary: true },
    { key: 'level', header: 'Level', cell: (g) => refLabel(levelMap, g.level_id) },
    { key: 'status', header: 'Status', cell: (g) => <StatusBadge status={g.status} /> },
    // Declared min–max only. Not an occupancy figure (G-2/G-7 NOT_DECIDED).
    { key: 'capacity', header: 'Capacity', cell: (g) => `${g.min_capacity}–${g.max_capacity}` },
    {
      key: 'actions',
      header: '',
      align: 'end',
      className: 'row-actions',
      cell: (g) => (
        <>
          <Link to={`/groups/${g.id}`}>View</Link>
          {canUpdate ? (
            <>
              {' · '}
              <Link to={`/groups/${g.id}/edit`}>Edit</Link>
            </>
          ) : null}
        </>
      ),
    },
  ]

  return (
    <div>
      <PageHeader
        title="Groups"
        subtitle="Teaching groups and the academic path they belong to"
        actions={canCreate ? <Link className="btn btn-primary" to="/groups/new">+ Add Group</Link> : null}
      />

      <FilterBar
        label="Group filters"
        actions={filtered ? (
          <button className="btn btn-secondary" type="button" onClick={clearFilters}>
            Clear filters
          </button>
        ) : null}
      >
        {canViewSubjects ? (
          <FilterField label="Subject">
            {(id) => (
              <select
                id={id}
                aria-label="Filter by subject"
                value={subjectId}
                onChange={(e) => {
                  setSubjectId(e.target.value)
                  setProgramId('')
                  setLevelId('')
                  setPage(0)
                }}
              >
                <option value="">All subjects</option>
                {subjects.map((s) => (
                  <option key={s.id} value={s.id}>{filterLabel(codeName(s.code, s.name), s.is_active)}</option>
                ))}
              </select>
            )}
          </FilterField>
        ) : null}
        {canViewPrograms ? (
          <FilterField label="Program">
            {(id) => (
              <select
                id={id}
                aria-label="Filter by program"
                value={programId}
                disabled={canViewSubjects && !subjectId}
                onChange={(e) => { setProgramId(e.target.value); setLevelId(''); setPage(0) }}
              >
                <option value="">All programs</option>
                {programChoices.map((p) => (
                  <option key={p.id} value={p.id}>{filterLabel(codeName(p.code, p.name), p.is_active)}</option>
                ))}
              </select>
            )}
          </FilterField>
        ) : null}
        {canViewLevels ? (
          <FilterField label="Level">
            {(id) => (
              <select
                id={id}
                aria-label="Filter by level"
                value={levelId}
                onChange={(e) => { setLevelId(e.target.value); setPage(0) }}
              >
                <option value="">All levels</option>
                {levelChoices.map((l) => (
                  <option key={l.id} value={l.id}>{levelContext.optionLabel(l)}</option>
                ))}
              </select>
            )}
          </FilterField>
        ) : null}
        {/* §21: this one narrows the page already in hand — it must never post a
            parameter GET /groups does not have, so it says "this page". */}
        <FilterField label="Refine this page" hint="Code or name, on the loaded page only">
          {(id) => (
            <input
              id={id}
              className="input"
              aria-label="Refine this page by code or name"
              placeholder="Code or name"
              value={refine}
              onChange={(e) => setRefine(e.target.value)}
            />
          )}
        </FilterField>
      </FilterBar>

      <div className="card card-flush">
        <DataTable
          error={error}
          rows={groups === null ? null : visible}
          rowKey={(g) => g.id}
          columns={columns}
          caption="Groups"
          loadingLabel="Loading groups…"
          emptyTitle={filtered || refine ? 'No groups match these filters' : 'No groups found'}
          emptyHint={filtered || refine
            ? 'Widen the subject, program or level filter.'
            : (canCreate ? 'Create a group to begin.' : undefined)}
        />
      </div>
      <Pagination
        page={page}
        pageSize={PAGE_SIZE}
        hasNext={groups !== null && groups.length >= PAGE_SIZE}
        busy={groups === null}
        onChange={setPage}
        label="Groups pagination"
      />
      <p className="text-muted text-xs">
        Capacity is the declared minimum–maximum the group carries. No occupancy or
        “places left” figure is shown — no group read returns one.
      </p>
    </div>
  )
}
