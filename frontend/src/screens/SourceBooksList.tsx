import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type BookPackageVersion, type LevelRef, type Program, type SourceBook, type Subject } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'
import {
  groupProgramsBySubject,
  UNASSIGNED_SUBJECT_KEY,
  UNASSIGNED_SUBJECT_LABEL,
} from '../api/academicContext'

// GATE 3 P0 — Package-first Books. Primary: Packages (Package -> Level -> Books).
// Source Books flat list is secondary (inside Packages view / admin).
//
// R-2.2 — the subject filter and the subject badge read `program.subject_id`
// (migration t3c4d5e6f7a8). They used to read a hardcoded `SUBJECT_OF_PROGRAM`
// name→token map and a hardcoded `'ALL' | 'EN' | 'FR'` filter state, which meant
// the toolbar could offer only those two subjects and any package under a Program
// the map did not name showed a '—' badge and was unreachable by either filter.
// The filter is now the Subject's own id and its button label the Subject's own
// name; `''` still means "all".
const ALL_SUBJECTS = ''

export default function SourceBooksList() {
  const { user } = useAuth()
  const canView = (user?.permissions?.includes('books.view') ?? false) || (user?.permissions?.includes('books.manage') ?? false)
  const canManage = user?.permissions?.includes('books.manage') ?? false
  const [view, setView] = useState<'packages' | 'sources'>('packages')
  const [books, setBooks] = useState<SourceBook[] | null>(null)
  const [programs, setPrograms] = useState<Program[] | null>(null)
  const [levels, setLevels] = useState<LevelRef[] | null>(null)
  const [packages, setPackages] = useState<BookPackageVersion[] | null>(null)
  const [curricula, setCurricula] = useState<{ id: string; program_id: string }[] | null>(null)
  const [subjects, setSubjects] = useState<Subject[] | null>(null)
  // R-2.2: a Subject id, or ALL_SUBJECTS for no filter.
  const [filter, setFilter] = useState<string>(ALL_SUBJECTS)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!canView) return
    const load = async () => {
      setError(null)
      const [sb, p, l, pkgs, cur, sj] = await Promise.all([
        api.get<SourceBook[]>('/api/v1/book-source-books?include_inactive=true'),
        api.get<Program[]>('/api/v1/programs'),
        api.get<LevelRef[]>('/api/v1/levels'),
        api.get<BookPackageVersion[]>('/api/v1/book-packages'),
        api.get<{ id: string; program_id: string }[]>('/api/v1/curricula'),
        api.get<Subject[]>('/api/v1/subjects'),
      ])
      if (sb.ok) setBooks(Array.isArray(sb.data) ? sb.data : []); else setError(sb.error?.message ?? 'Failed to load books')
      if (p.ok) setPrograms(Array.isArray(p.data) ? p.data : [])
      if (l.ok) setLevels(Array.isArray(l.data) ? l.data : [])
      if (pkgs.ok) setPackages(Array.isArray(pkgs.data) ? pkgs.data : [])
      if (cur.ok) setCurricula(Array.isArray(cur.data) ? cur.data : [])
      // Subjects only name the filter buttons, so a caller without `subjects.view`
      // degrades to the unfiltered list instead of hanging on LoadingState.
      setSubjects(sj.ok && Array.isArray(sj.data) ? sj.data : [])
    }
    void load()
  }, [canView])

  const toggle = async (b: SourceBook) => {
    const next = !b.is_active
    if (!window.confirm(`${next ? 'Activate' : 'Deactivate'} source book "${b.title}"?`)) return
    setBusy(true)
    const r = await api.post<SourceBook>(`/api/v1/book-source-books/${b.id}/${next ? 'activate' : 'deactivate'}`)
    setBusy(false)
    if (!r.ok || !r.data) { setError(r.error?.message ?? 'Failed to update source book'); return }
    setBooks((prev) => (prev ?? []).map((x) => (x.id === r.data?.id ? r.data : x)))
  }

  const programById = useMemo(() => new Map((programs ?? []).map((p) => [p.id, p] as const)), [programs])
  const levelById = useMemo(() => new Map((levels ?? []).map((l) => [l.id, l] as const)), [levels])
  const curById = useMemo(() => new Map((curricula ?? []).map((c) => [c.id, c] as const)), [curricula])
  const subjectById = useMemo(() => new Map((subjects ?? []).map((s) => [s.id, s] as const)), [subjects])

  /** The Programs that actually carry a loaded package, via Level → Curriculum. */
  const packagedPrograms = useMemo(() => {
    const ids = new Set<string>()
    for (const pkg of packages ?? []) {
      const lvl = levelById.get(pkg.level_id)
      const cur = lvl ? curById.get(lvl.curriculum_id) : undefined
      if (cur) ids.add(cur.program_id)
    }
    return (programs ?? []).filter((p) => ids.has(p.id))
  }, [packages, programs, levelById, curById])

  // R-2.2 — one filter button per Subject that can actually produce a non-empty
  // list, plus the explicit "No subject recorded" group when some packaged
  // Program carries no Subject. Deactivated Programs are NOT excluded: this is a
  // browse surface (R-2.3 case A), and dropping them would make their packages
  // unreachable by any filter.
  const subjectGroups = useMemo(
    () =>
      groupProgramsBySubject(
        packagedPrograms,
        (subjects ?? []).filter((s) => s.is_active),
      ).filter((group) => group.programs.length > 0),
    [packagedPrograms, subjects],
  )

  const filteredPackages = useMemo(() => {
    if (!packages || !programs || !levels || !curricula) return null
    if (filter === ALL_SUBJECTS) return packages
    const progIds = new Set(
      (programs ?? [])
        .filter((pr) => (pr.subject_id ?? UNASSIGNED_SUBJECT_KEY) === filter)
        .map((pr) => pr.id),
    )
    const curIds = new Set((curricula ?? []).filter((c) => progIds.has(c.program_id)).map((c) => c.id))
    const lvlIds = new Set((levels ?? []).filter((lv) => curIds.has(lv.curriculum_id)).map((lv) => lv.id))
    return packages.filter((pkg) => lvlIds.has(pkg.level_id))
  }, [packages, programs, levels, curricula, filter])

  const programOfPackage = (pkg: BookPackageVersion): Program | null => {
    const lvl = levelById.get(pkg.level_id)
    if (!lvl) return null
    const cur = curById.get(lvl.curriculum_id)
    if (!cur) return null
    return programById.get(cur.program_id) ?? null
  }
  /**
   * The Subject badge. Reads `program.subject_id` and shows that Subject's own
   * name; a Program with no recorded Subject says so instead of showing a bare
   * dash, which is what previously made an unmapped Program indistinguishable
   * from an unresolvable one.
   */
  const subjectLabelOfPackage = (pkg: BookPackageVersion): string => {
    const program = programOfPackage(pkg)
    if (!program) return '—'
    if (!program.subject_id) return UNASSIGNED_SUBJECT_LABEL
    return subjectById.get(program.subject_id)?.name ?? UNASSIGNED_SUBJECT_LABEL
  }

  if (!canView) return <EmptyState title="No access" hint={permissionDenied('books.view', { contact: true })} />

  return (
    <div>
      <div className="card-header"><h1>Books</h1></div>
      <div className="toolbar" style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
        <button className={`btn ${view === 'packages' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setView('packages')}>Packages</button>
        <button className={`btn ${view === 'sources' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setView('sources')}>Source Books</button>
        {view === 'packages' ? (
          <>
            <span className="sep">|</span>
            <button className={`btn ${filter === ALL_SUBJECTS ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setFilter(ALL_SUBJECTS)}>All</button>
            {subjectGroups.map((group) => (
              <button
                key={group.key}
                className={`btn ${filter === group.key ? 'btn-primary' : 'btn-secondary'}`}
                onClick={() => setFilter(group.key)}
              >
                {group.label}
              </button>
            ))}
            <Link to="/academics/catalog" className="linklike">Academic Catalog</Link>
          </>
        ) : canManage ? <Link className="btn btn-primary" to="/books/new">+ Add Source Book</Link> : null}
      </div>
      <p className="text-muted" style={{ fontSize: 'var(--text-sm)', marginTop: 8 }}>
        {view === 'packages' ? 'Package-first: each package groups the physical books for one level (Student Book, Workbook, Grammar Book).' : 'Publisher source materials — flat list (not the primary for package sales).'}
      </p>
      {error ? <ErrorState message={error} /> : null}
      {view === 'packages' ? (
        <>
          {!filteredPackages && !error ? <LoadingState label="Loading packages..." /> : null}
          {filteredPackages && filteredPackages.length === 0 ? <EmptyState title="No book packages" hint={canManage ? 'Create a package for a level to begin (via Academic Catalog).' : undefined} /> : null}
          {filteredPackages && filteredPackages.length > 0 ? (
            <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
              <table className="table">
                <thead><tr><th>Package</th><th>Level</th><th>Program</th><th>Status</th><th></th></tr></thead>
                <tbody>
                  {filteredPackages.map((pkg) => {
                    const lvl = levelById.get(pkg.level_id)
                    const lvlLabel = lvl ? `${lvl.code} - ${lvl.name}` : '—'
                    const progName = programOfPackage(pkg)?.name ?? '—'
                    const subjLabel = subjectLabelOfPackage(pkg)
                    return (
                      <tr key={pkg.entity_id}>
                        <td>{pkg.name} <span className="text-muted">{pkg.code}</span> <span className="badge badge-neutral">{subjLabel}</span></td>
                        <td>{lvlLabel}</td>
                        <td>{progName}</td>
                        <td><StatusBadge status={pkg.status} /></td>
                        <td><Link to={`/levels/${pkg.level_id}/book-packages/${pkg.entity_id}/versions`}>Versions</Link></td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          ) : null}
        </>
      ) : (
        <>
          {!books && !error ? <LoadingState label="Loading source books..." /> : null}
          {books && books.length === 0 ? <EmptyState title="No source books" hint={canManage ? 'Add the first source book to begin.' : undefined} /> : null}
          {books && books.length > 0 ? (
            <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
              <table className="table">
                <thead><tr><th>Title</th><th>Publisher ref</th><th>Status</th><th></th></tr></thead>
                <tbody>
                  {books.map((b) => (
                    <tr key={b.id}>
                      <td>{b.title}</td>
                      <td>{b.publisher_ref ?? '—'}</td>
                      <td><StatusBadge status={b.is_active ? 'ACTIVE' : 'INACTIVE'} /></td>
                      <td>
                        {canManage ? <Link to={`/books/${b.id}/edit`}>Edit</Link> : null}
                        {canManage ? <span className="sep"> - </span> : null}
                        {canManage ? <button className="linklike" disabled={busy} onClick={() => void toggle(b)}>{b.is_active ? 'Deactivate' : 'Activate'}</button> : null}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : null}
        </>
      )}
    </div>
  )
}
