import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { UNASSIGNED_SUBJECT_KEY, groupProgramsBySubject } from '../api/academicContext'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ---------------------------------------------------------------------------
// MAS Academic Catalog / Books — PACKAGE-FIRST UX (frontend, no new contracts).
//
// Drilldown:  Subject -> Program cards -> Level navigation
//             -> Package detail: Class Book / Workbook / Grammar Book (+ units).
//
// UUIDs, book_source_books / book_products / program/curriculum ids are never
// shown to staff. Internal enum names are mapped to human labels.
//
// R-2.2 — the Subject a Program belongs to is read from `program.subject_id`
// (the authoritative reference added by migration t3c4d5e6f7a8). It used to come
// from a hardcoded `SUBJECT_OF_PROGRAM` name→token map used as a filter, with two
// consequences this repair removes:
//
//   * the subject landing was the literal pair `['EN', 'FR']`, so the catalog
//     could not show a third Subject even after one was configured; and
//   * `activePrograms` required a map hit, so every active Program the map did
//     not happen to name was dropped from the catalog without a trace —
//     `PRG-PL1` among them.
//
// Programs whose Subject is not recorded are now shown under an explicit
// "No subject recorded" group rather than silently dropped. That includes
// `Grammar Friends`, which the header of this file previously described as "not a
// program" while the database records it as one; R-2 states the discrepancy and
// changes neither the data nor the product rule.
// ---------------------------------------------------------------------------

const PROGRAM_PUBLISHER: Record<string, string> = {
  'Family and Friends': 'OUP',
  Beehive: 'OUP',
  'Édito': 'Didier',
  Edito: 'Didier',
  'Les Loustics': 'Hachette FLE',
  Imagine: 'Didier',
}

// Sort levels: STARTER first, then numeric L1..L12, then alphabetically (CEFR).
function levelRank(code: string): number {
  if (code === 'STARTER') return 0
  const m = /^L(\d+)$/.exec(code)
  return m ? 1000 + Number(m[1]) : 2000
}
const byLevelKey = (a: string, b: string) => levelRank(a) - levelRank(b)

// ALLOWED unit derivation — F&F and Beehive only (authoritative mapping).
// Odd MAS level -> units 1–7 (F&F / GF) or 1–5 (Beehive); even -> 8–15 / 6–10.
function unitsForLevel(program: string, code: string): string | null {
  const m = /^L(\d+)$/.exec(code)
  if (!m) return null
  const n = Number(m[1])
  const odd = n % 2 === 1
  if (program === 'Beehive') return odd ? 'Units 1–5' : 'Units 6–10'
  if (program === 'Family and Friends') return odd ? 'Units 1–7' : 'Units 8–15'
  return null
}

function bookKind(name: string): string {
  const t = (name || '').toLowerCase()
  if (t.includes('grammar')) return 'Grammar Book'
  if (t.includes('workbook') || t.includes('cahier')) return 'Workbook'
  if (t.includes('class book')) return 'Class Book'
  if (t.includes('student') || t.includes("student's book") || t.includes('livre')) return 'Class Book'
  return 'Book'
}

interface SubjectRow { id: string; code: string; name: string; is_active: boolean; display_order: number }
interface ProgramRow { id: string; code: string; name: string; is_active: boolean; subject_id: string | null }
interface CurriculumRow { id: string; program_id: string; code: string; name: string; is_active: boolean }
interface LevelRow { id: string; code: string; name: string; curriculum_id: string; is_active: boolean }
interface SourceBookRow { id: string; title: string }
interface ProductRow { id: string; entity_id: string; level_id: string; name: string; code: string; status: string }
interface PackageRow {
  id: string; entity_id: string; level_id: string; name: string; code: string;
  description: string | null; status: string;
  items: { product_entity_id: string; product_version_id: string }[];
}

type View =
  | { kind: 'landing' }
  // R-2.2: a Subject id, or UNASSIGNED_SUBJECT_KEY for the Programs whose
  // Subject is not recorded. It used to be the literal token union 'EN' | 'FR',
  // which is why a third Subject could never be reached from this screen.
  | { kind: 'subject'; subjectKey: string }
  | { kind: 'program'; programId: string }
  | { kind: 'level'; programId: string; levelId: string }

// Package detail carries MULTIPLE books; a "level" and its package are shown
// together, so the level and package views share the package-detail renderer.

export default function AcademicCatalog() {
  // D1 UX V2 keeps academic configuration OUT of the primary nav and inside this
  // catalog, which makes the catalog the only sanctioned entry point to the
  // Subject / Program / Book admin screens. Those screens are fully implemented
  // and permission-gated, but nothing else in the shell links to them — so
  // without these links an operator can only reach them by typing the URL, and
  // the "configure a subject and a program first" empty state below points at
  // work the operator has no way to start. Each link is gated on the same read
  // permission its destination already enforces, so nothing is offered that the
  // destination would refuse.
  const { user } = useAuth()
  const canManageCurricula = user?.permissions?.includes('curriculum.view') ?? false
  const canEditLevel = user?.permissions?.includes('levels.update') ?? false
  const canManageScopes = user?.permissions?.includes('scopes.view') ?? false
  const canManageBooks =
    (user?.permissions?.includes('books.view') ?? false) ||
    (user?.permissions?.includes('books.manage') ?? false)
  const adminLinks = useMemo(() => {
    const has = (code: string) => user?.permissions?.includes(code) ?? false
    const links: Array<{ to: string; label: string }> = []
    if (has('subjects.view')) links.push({ to: '/subjects', label: 'Manage Subjects' })
    if (has('programs.view')) links.push({ to: '/programs', label: 'Manage Programs' })
    if (has('books.view') || has('books.manage')) links.push({ to: '/books', label: 'Manage Books' })
    return links
  }, [user])

  const [subjects, setSubjects] = useState<SubjectRow[] | null>(null)
  const [programs, setPrograms] = useState<ProgramRow[] | null>(null)
  const [curricula, setCurricula] = useState<CurriculumRow[] | null>(null)
  const [levels, setLevels] = useState<LevelRow[] | null>(null)
  const [packages, setPackages] = useState<PackageRow[] | null>(null)
  const [products, setProducts] = useState<ProductRow[] | null>(null)
  const [sourceBooks, setSourceBooks] = useState<SourceBookRow[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [view, setView] = useState<View>({ kind: 'landing' })

  useEffect(() => {
    const load = async () => {
      setError(null)
      const [sj, p, cu, lv, pk, pr, sb] = await Promise.all([
        api.get<SubjectRow[]>('/api/v1/subjects'),
        api.get<ProgramRow[]>('/api/v1/programs'),
        api.get<CurriculumRow[]>('/api/v1/curricula'),
        api.get<LevelRow[]>('/api/v1/levels'),
        api.get<PackageRow[]>('/api/v1/book-packages'),
        api.get<ProductRow[]>('/api/v1/book-products'),
        api.get<SourceBookRow[]>('/api/v1/book-source-books?include_inactive=true'),
      ])
      const firstErr = [sj, p, cu, lv, pk, pr, sb].find((r) => !r.ok)
      if (firstErr) { setError(firstErr.error?.message ?? 'Failed to load catalog'); return }
      setSubjects(Array.isArray(sj.data) ? sj.data : [])
      setPrograms(Array.isArray(p.data) ? p.data : [])
      setCurricula(Array.isArray(cu.data) ? cu.data : [])
      setLevels(Array.isArray(lv.data) ? lv.data : [])
      setPackages(Array.isArray(pk.data) ? pk.data : [])
      setProducts(Array.isArray(pr.data) ? pr.data : [])
      setSourceBooks(Array.isArray(sb.data) ? sb.data : [])
    }
    void load()
  }, [])

  const productByEntity = useMemo(() => new Map((products ?? []).map((x) => [x.entity_id, x] as const)), [products])

  // R-2.2/R-2.3 — the catalog is a browsing surface, so `is_active` is the only
  // condition: a deactivated Program is configuration that is no longer offered
  // and does not belong in the browse tree, but a Program whose Subject is
  // unrecorded is perfectly real and is no longer dropped on that account. The
  // second clause of the old filter (`&& SUBJECT_OF_PROGRAM[p.name]`) is exactly
  // what made `PRG-PL1` invisible.
  const activePrograms = useMemo(
    () => (programs ?? []).filter((p) => p.is_active),
    [programs],
  )

  // R-2.2 — one group per active Subject, driven by `program.subject_id`, plus a
  // trailing group for Programs with no Subject recorded. Empty Subjects are
  // dropped here: an active Subject with no Program is a real configuration
  // state, but a card that leads to an empty list is not worth a click.
  const subjectGroups = useMemo(
    () =>
      groupProgramsBySubject(
        activePrograms,
        (subjects ?? []).filter((sj) => sj.is_active),
      ).filter((group) => group.programs.length > 0),
    [activePrograms, subjects],
  )

  const subjectKeyOf = (program: ProgramRow): string => program.subject_id ?? UNASSIGNED_SUBJECT_KEY

  const subjectLabelOf = (key: string): string =>
    subjectGroups.find((group) => group.key === key)?.label ?? 'Subjects'

  const programLevels = (programId: string): LevelRow[] => {
    const curIds = new Set((curricula ?? []).filter((c) => c.program_id === programId).map((c) => c.id))
    return (levels ?? [])
      .filter((l) => curIds.has(l.curriculum_id) && l.is_active)
      .sort((a, b) => byLevelKey(a.code, b.code))
  }

  const programPackages = (programId: string): PackageRow[] => {
    const lvlIds = new Set(programLevels(programId).map((l) => l.id))
    return (packages ?? []).filter((pk) => pk.status !== 'RETIRED' && lvlIds.has(pk.level_id))
  }

  const packageForLevel = (programId: string, level: LevelRow): PackageRow | null => {
    return programPackages(programId).find((pk) => pk.level_id === level.id) ?? null
  }

  // Resolve the package a level should display. F&F/Beehive even levels share
  // the odd level's package (Level 2 shows Level 1's books, units 8–15), so we
  // fall back to the odd-partner level's package when a level has none of its own.
  const packageForLevelWithPartner = (programId: string, level: LevelRow): { pkg: PackageRow | null; showAs: string } => {
    const direct = packageForLevel(programId, level)
    if (direct) return { pkg: direct, showAs: level.code }
    const m = /^L(\d+)$/.exec(level.code)
    if (!m) return { pkg: null, showAs: level.code }
    const odd = Number(m[1]) % 2 === 1 ? Number(m[1]) : Number(m[1]) - 1
    const partner = programLevels(programId).find((l) => l.code === `L${odd}`)
    if (!partner) return { pkg: null, showAs: level.code }
    return { pkg: packageForLevel(programId, partner), showAs: level.code }
  }

  const loading = !subjects || !programs || !curricula || !levels || !packages || !products || !sourceBooks
  if (loading && !error) return <LoadingState label="Loading academic catalog…" />
  if (error) return <ErrorState message={error} />

  const publishName = (name: string): string =>
    PROGRAM_PUBLISHER[name] ?? '—'

  // ---- Subject landing ----------------------------------------------------
  if (view.kind === 'landing') {
    return (
      <div>
        <h1>Academic Catalog</h1>
        <p className="text-muted">Choose a subject, then a program, a level, and its book package.</p>
        {adminLinks.length > 0 ? (
          <div style={{ display: 'flex', gap: 8, marginTop: 12, flexWrap: 'wrap' }}>
            {adminLinks.map((link) => (
              <Link key={link.to} className="btn btn-secondary" to={link.to}>{link.label}</Link>
            ))}
          </div>
        ) : null}
        {subjectGroups.length === 0 ? (
          <EmptyState
            title="No programs to browse"
            hint="No active program is configured yet. Configure a subject and a program first."
          />
        ) : (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 16, marginTop: 16 }}>
            {subjectGroups.map((group) => (
              <button key={group.key} className="card" style={{ textAlign: 'left', cursor: 'pointer', padding: 20 }}
                onClick={() => setView({ kind: 'subject', subjectKey: group.key })}>
                <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>{group.label}</div>
                <div className="text-muted">
                  {group.programs.map((p) => p.name).join(' · ')}
                </div>
              </button>
            ))}
          </div>
        )}
      </div>
    )
  }

  // ---- Subject -> program cards -------------------------------------------
  if (view.kind === 'subject') {
    const subjectKey = view.subjectKey
    const list = subjectGroups.find((group) => group.key === subjectKey)?.programs ?? []
    return (
      <div>
        <button className="btn btn-secondary" onClick={() => setView({ kind: 'landing' })}>← Subjects</button>
        <h1 style={{ marginTop: 8 }}>{subjectLabelOf(subjectKey)}</h1>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: 16, marginTop: 16 }}>
          {list.map((prog) => {
            const lvls = programLevels(prog.id)
            const pkgs = programPackages(prog.id)
            return (
              <button key={prog.id} className="card" style={{ textAlign: 'left', cursor: 'pointer', padding: 16 }}
                onClick={() => setView({ kind: 'program', programId: prog.id })}>
                <strong style={{ fontSize: '1.1rem' }}>{prog.name}</strong>
                <div className="text-muted">{publishName(prog.name)}</div>
                <div className="text-muted" style={{ marginTop: 6 }}>
                  {lvls.length} levels · {pkgs.length} book package{pkgs.length === 1 ? '' : 's'}
                </div>
              </button>
            )
          })}
        </div>
      </div>
    )
  }

  // ---- Program -> level navigation ----------------------------------------
  if (view.kind === 'program') {
    const prog = (programs ?? []).find((p) => p.id === view.programId)
    if (!prog) return <ErrorState message="Program not found" />
    const lvls = programLevels(prog.id)
    return (
      <div>
        <button className="btn btn-secondary"
          onClick={() => setView({ kind: 'subject', subjectKey: subjectKeyOf(prog) })}>
          ← {subjectLabelOf(subjectKeyOf(prog))}
        </button>
        <h1 style={{ marginTop: 8 }}>{prog.name}</h1>
        <div className="text-muted" style={{ marginBottom: 12 }}>
          {publishName(prog.name)} — choose a level to see its book package.
        </div>
        {canManageCurricula ? (
          <div className="toolbar" style={{ marginBottom: 12 }}>
            <Link className="btn btn-secondary" to={`/programs/${prog.id}/curricula`}>
              Manage Curricula
            </Link>
          </div>
        ) : null}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))', gap: 12 }}>
          {lvls.map((lvl) => {
            const { pkg } = packageForLevelWithPartner(prog.id, lvl)
            const bookCount = pkg ? (pkg.items?.length ?? 0) : 0
            return (
              <button key={lvl.id} className="card"
                style={{ textAlign: 'left', cursor: 'pointer', padding: 14 }}
                onClick={() => setView({ kind: 'level', programId: prog.id, levelId: lvl.id })}>
                <div style={{ fontWeight: 700 }}>{lvl.name !== lvl.code ? lvl.name : lvl.code}</div>
                <div className="text-muted" style={{ fontSize: 'var(--text-sm)' }}>
                  {pkg ? `${bookCount} book${bookCount === 1 ? '' : 's'}` : 'No package'}
                </div>
              </button>
            )
          })}
        </div>
      </div>
    )
  }

  // ---- Level -> Package detail (Class Book / Workbook / Grammar Book) ------
  const lvl = view.kind === 'level'
    ? (levels ?? []).find((l) => l.id === view.levelId)
    : undefined
  if (view.kind === 'level' && lvl) {
    const prog = (programs ?? []).find((p) => p.id === view.programId)
    const resolved = packageForLevelWithPartner(view.programId, lvl)
    const pkg = resolved.pkg
    const unitRange = unitsForLevel(prog?.name ?? '', lvl.code)
    return (
      <div>
        <button className="btn btn-secondary"
          onClick={() => setView({ kind: 'program', programId: view.programId })}>
          ← Program
        </button>
        <h1 style={{ marginTop: 8 }}>
          {prog?.name} — {lvl.name !== lvl.code ? `${lvl.name} (${lvl.code})` : lvl.code}
        </h1>
        {unitRange ? (
          <p className="text-muted" style={{ marginBottom: 12 }}>MAS scope: {unitRange}</p>
        ) : null}
        {(canEditLevel || canManageScopes || canManageBooks) ? (
          <div className="toolbar" style={{ marginBottom: 12, flexWrap: 'wrap', gap: 8 }}>
            {canEditLevel ? (
              <Link className="btn btn-secondary" to={`/levels/${lvl.id}/edit`}>Manage Level</Link>
            ) : null}
            {canManageScopes ? (
              <Link className="btn btn-secondary" to={`/levels/${lvl.id}/scopes`}>Manage Scopes</Link>
            ) : null}
            {canManageBooks ? (
              <Link className="btn btn-secondary" to={`/levels/${lvl.id}/books`}>Manage Book Products</Link>
            ) : null}
            {canManageBooks ? (
              <Link className="btn btn-secondary" to={`/levels/${lvl.id}/book-packages`}>Manage Book Packages</Link>
            ) : null}
          </div>
        ) : null}
        {!pkg ? (
          <EmptyState title="No book package for this level" hint="This level has no composed book package yet." />
        ) : (
          <>
            <div className="toolbar" style={{ marginBottom: 8 }}>
              <span className="text-muted">Book Package</span>
              <span className="text-muted">{pkg.description ? `· ${pkg.description}` : ''}</span>
            </div>
            <div className="book-cards">
              {(pkg.items ?? []).map((it) => {
                const prod = productByEntity.get(it.product_entity_id)
                if (!prod) return null
                return (
                  <div key={it.product_entity_id} className="card" style={{ padding: 16 }}>
                    <div style={{ fontWeight: 700, color: 'var(--color-primary)' }}>{bookKind(prod.name)}</div>
                    <div style={{ marginTop: 6 }}>{prod.name}</div>
                    {unitRange ? <div className="text-muted" style={{ fontSize: 'var(--text-sm)', marginTop: 4 }}>{unitRange}</div> : null}
                  </div>
                )
              })}
            </div>
          </>
        )}
      </div>
    )
  }

  return null
}