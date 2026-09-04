import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type BookPackageVersion, type LevelRef, type Program, type SourceBook } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// GATE 3 P0 — Package-first Books. Primary: Packages (Package -> Level -> Books).
// Grammar Friends is NOT a Program — it is a GRAMMAR_BOOK resource whose books
// are composed INTO the Family & Friends packages (Class Book . Workbook .
// Grammar Book), so it is intentionally absent from the subject map.
// Source Books flat list is secondary (inside Packages view / admin).
const SUBJECT_OF_PROGRAM: Record<string, 'EN' | 'FR'> = {
  'Family and Friends': 'EN', Beehive: 'EN',
  'Les Loustics': 'FR', Imagine: 'FR', Edito: 'FR', 'Édito': 'FR',
}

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
  const [filter, setFilter] = useState<'ALL' | 'EN' | 'FR'>('ALL')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!canView) return
    const load = async () => {
      setError(null)
      const [sb, p, l, pkgs, cur] = await Promise.all([
        api.get<SourceBook[]>('/api/v1/book-source-books?include_inactive=true'),
        api.get<Program[]>('/api/v1/programs'),
        api.get<LevelRef[]>('/api/v1/levels'),
        api.get<BookPackageVersion[]>('/api/v1/book-packages'),
        api.get<{ id: string; program_id: string }[]>('/api/v1/curricula'),
      ])
      if (sb.ok) setBooks(Array.isArray(sb.data) ? sb.data : []); else setError(sb.error?.message ?? 'Failed to load books')
      if (p.ok) setPrograms(Array.isArray(p.data) ? p.data : [])
      if (l.ok) setLevels(Array.isArray(l.data) ? l.data : [])
      if (pkgs.ok) setPackages(Array.isArray(pkgs.data) ? pkgs.data : [])
      if (cur.ok) setCurricula(Array.isArray(cur.data) ? cur.data : [])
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

  const programById = useMemo(() => new Map((programs ?? []).map((p) => [p.id, p.name] as const)), [programs])
  const levelById = useMemo(() => new Map((levels ?? []).map((l) => [l.id, l] as const)), [levels])
  const curById = useMemo(() => new Map((curricula ?? []).map((c) => [c.id, c] as const)), [curricula])

  const filteredPackages = useMemo(() => {
    if (!packages || !programs || !levels || !curricula) return null
    if (filter === 'ALL') return packages
    const progIds = new Set((programs ?? []).filter((pr) => SUBJECT_OF_PROGRAM[pr.name] === filter).map((pr) => pr.id))
    const curIds = new Set((curricula ?? []).filter((c) => progIds.has(c.program_id)).map((c) => c.id))
    const lvlIds = new Set((levels ?? []).filter((lv) => curIds.has(lv.curriculum_id)).map((lv) => lv.id))
    return packages.filter((pkg) => lvlIds.has(pkg.level_id))
  }, [packages, programs, levels, curricula, filter])

  const programOfPackage = (pkg: BookPackageVersion): string | null => {
    const lvl = levelById.get(pkg.level_id)
    if (!lvl) return null
    const cur = curById.get(lvl.curriculum_id)
    if (!cur) return null
    return programById.get(cur.program_id) ?? null
  }
  const subjectOfPackage = (pkg: BookPackageVersion): 'EN' | 'FR' | null => {
    const name = programOfPackage(pkg)
    return name ? (SUBJECT_OF_PROGRAM[name] as 'EN' | 'FR' | undefined) ?? null : null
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
            <button className={`btn ${filter === 'ALL' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setFilter('ALL')}>All</button>
            <button className={`btn ${filter === 'EN' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setFilter('EN')}>English</button>
            <button className={`btn ${filter === 'FR' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setFilter('FR')}>Francais</button>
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
                    const progName = programOfPackage(pkg) ?? '—'
                    const subj = subjectOfPackage(pkg)
                    const subjLabel = subj === 'EN' ? 'English' : subj === 'FR' ? 'Francais' : '—'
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
