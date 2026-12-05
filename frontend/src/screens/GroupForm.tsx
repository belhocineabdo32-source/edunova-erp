import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type BookPackageVersion, type Curriculum, type EducationalSegmentValue, type Group, type GroupPayload, type LevelRef, type Program, type Subject } from '../api/client'
import { buildLevelContext, creatableOptions, programsForSubject, UNASSIGNED_SUBJECT_MARKER } from '../api/academicContext'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// Operational CRUD Phase 1 · Sprint 2 — Groups form (create + edit).
// Uses the certified GroupCreate / GroupUpdate contract
// (app/schemas/group.py — extra=forbid; GroupStatus name-tokens
// PLANNING/OPEN/ACTIVE/PAUSED/COMPLETED/ARCHIVED; min<=max capacity).
// The form NEVER sends tenant_id — the backend resolves it server-side.
// D2 (Flexible Academic Depth): Create requires subject_id; program_id
// and level_id are optional. When provided, they must reference valid
// entities. Curriculum is UI-only navigation (not sent to backend).
//
// Registration UX-01: an optional Educational Segment (K/T/S/GA) is
// explicit on the Group (RATIFIED — never derived). Choosing a Segment
// makes the Group operational: the server generates the immutable code
// (e.g. EN-K-L2-G01) and preserves any Code entered as legacy_source_code.
// The final code is always server-authoritative. D2 validation: segment
// requires level_id (backend enforces EN-<SUBJECT>-<SEGMENT>-<LEVEL>-G<NN>).

const GROUP_STATUSES = ['PLANNING', 'OPEN', 'ACTIVE', 'PAUSED', 'COMPLETED', 'ARCHIVED']
const GROUP_SEGMENTS: EducationalSegmentValue[] = ['K', 'T', 'S', 'GA']

const EMPTY = {
  code: '',
  name: '',
  branch: '',
  min_capacity: '1',
  max_capacity: '30',
  status: 'PLANNING',
  is_active: 'true',
  segment: '',
  subject_id: '',
  program_id: '',
  curriculum_id: '',
  level_id: '',
  book_package_id: '',
}

export default function GroupForm() {
  const { groupId } = useParams<{ groupId: string }>()
  const isEdit = groupId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()

  const requiredPermission = isEdit ? 'groups.update' : 'groups.create'
  const canAct = user?.permissions?.includes(requiredPermission) ?? false
  // D2: Subject is the only required academic coordinate. Program, Curriculum and
  // Level improve navigation/selection when the real structure uses them, but a
  // missing optional list must not block a subject-only group.
  const canViewSubjects = user?.permissions?.includes('subjects.view') ?? false
  const canViewPrograms = user?.permissions?.includes('programs.view') ?? false
  const canViewCurricula = user?.permissions?.includes('curriculum.view') ?? false
  const canViewLevels = user?.permissions?.includes('levels.view') ?? false
  // S4 — the optional package assignment is readable under books.view and
  // saved through the group's own create/update permission.
  const canViewBooks = user?.permissions?.includes('books.view') ?? false
  const canLoadRefs = canViewSubjects || canViewPrograms || canViewCurricula || canViewLevels

  const [form, setForm] = useState({ ...EMPTY })
  const [initial, setInitial] = useState<Group | null>(null)
  // R-2: the reference rows in their authoritative shapes. The local
  // {id, code, name} `Reference` interface they used to be held in could not
  // carry `program_id`, `subject_id` or `is_active`, which is why the chain here
  // was neither dependent nor lifecycle-aware.
  const [subjects, setSubjects] = useState<Subject[] | null>(null)
  const [programs, setPrograms] = useState<Program[] | null>(null)
  const [curricula, setCurricula] = useState<Curriculum[] | null>(null)
  const [levels, setLevels] = useState<LevelRef[] | null>(null)
  const [packages, setPackages] = useState<BookPackageVersion[]>([])
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)

  useEffect(() => {
    if (!canLoadRefs) return
    const loadRefs = async () => {
      const [s, p, c, l] = await Promise.all([
        canViewSubjects ? api.get<Subject[]>('/api/v1/subjects') : api.noop<Subject[]>(),
        canViewPrograms ? api.get<Program[]>('/api/v1/programs') : api.noop<Program[]>(),
        canViewCurricula ? api.get<Curriculum[]>('/api/v1/curricula') : api.noop<Curriculum[]>(),
        canViewLevels ? api.get<LevelRef[]>('/api/v1/levels') : api.noop<LevelRef[]>(),
      ])
      setSubjects(s.ok ? (s.data ?? []) : [])
      setPrograms(p.ok ? (p.data ?? []) : [])
      setCurricula(c.ok ? (c.data ?? []) : [])
      setLevels(l.ok ? (l.data ?? []) : [])
    }
    void loadRefs()
  }, [canLoadRefs, canViewSubjects, canViewPrograms, canViewCurricula, canViewLevels])

  useEffect(() => {
    if (!canViewBooks || !form.level_id) {
      setPackages([])
      return
    }
    const loadPackages = async () => {
      const r = await api.get<BookPackageVersion[]>(
        `/api/v1/book-packages?level_id=${encodeURIComponent(form.level_id)}`,
      )
      setPackages(r.ok && Array.isArray(r.data) ? r.data : [])
    }
    void loadPackages()
  }, [canViewBooks, form.level_id])

  useEffect(() => {
    if (!isEdit || !groupId) return
    const load = async () => {
      setError(null)
      const r = await api.get<Group>(`/api/v1/groups/${groupId}`)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Group not found')
        return
      }
      setInitial(r.data)
      const g = r.data
      setForm({
        code: g.code ?? '',
        name: g.name ?? '',
        branch: g.branch ?? '',
        min_capacity: String(g.min_capacity ?? 1),
        max_capacity: String(g.max_capacity ?? 30),
        status: g.status ?? 'PLANNING',
        is_active: g.is_active === false ? 'false' : 'true',
        segment: g.segment ?? '',
        subject_id: g.subject_id ?? '',
        program_id: g.program_id ?? '',
        curriculum_id: '',
        level_id: g.level_id ?? '',
        book_package_id: g.book_package_id ?? '',
      })
    }
    void load()
  }, [isEdit, groupId])

  // R-2.1 — the Level named from Program → Curriculum → Level. Declared before
  // the permission guard below because hooks may not sit after an early return.
  const levelContext = useMemo(() => buildLevelContext(curricula, programs), [curricula, programs])

  // R-2.3 — the academic chain on this screen is rendered for CREATE only (the
  // edit form never shows it, because a Group's academic path is immutable after
  // creation), so these are creation selectors without exception and deactivated
  // records are excluded outright. R-2.2 — the Program list narrows to the chosen
  // Subject through `program.subject_id`.
  const subjectOptions = useMemo(
    () => creatableOptions(subjects, form.subject_id),
    [subjects, form.subject_id],
  )
  const programOptions = useMemo(
    () =>
      form.subject_id
        ? programsForSubject(creatableOptions(programs, form.program_id), form.subject_id)
        : [],
    [programs, form.program_id, form.subject_id],
  )
  const curriculumOptions = useMemo(
    () =>
      form.program_id
        ? creatableOptions(curricula, form.curriculum_id).filter(
            (c) => c.program_id === form.program_id,
          )
        : [],
    [curricula, form.curriculum_id, form.program_id],
  )
  const levelOptions = useMemo(
    () =>
      form.program_id && form.curriculum_id
        ? creatableOptions(levels, form.level_id).filter(
            (l) => l.curriculum_id === form.curriculum_id,
          )
        : [],
    [levels, form.level_id, form.curriculum_id, form.program_id],
  )

  if (!canAct) {
    return <EmptyState title="No access" hint={permissionDenied(requiredPermission, { contact: true })} />
  }

  const set = (key: keyof typeof EMPTY) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm((f) => ({ ...f, [key]: e.target.value }))

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null); setNotice(null)
    const code = form.code.trim()
    const name = form.name.trim()
    const min = Number(form.min_capacity)
    const max = Number(form.max_capacity)
    const segmentSelected = Boolean(form.segment)
    if (!segmentSelected && (!code || !name)) {
      setError('Code and name are required.')
      return
    }
    if (!name) {
      setError('Name is required.')
      return
    }
    if (!segmentSelected && !code) {
      setError('Code is required when no educational segment is selected.')
      return
    }
    if (!Number.isInteger(min) || min < 1 || !Number.isInteger(max) || max < 1) {
      setError('Capacity values must be positive whole numbers.')
      return
    }
    if (min > max) {
      setError('min_capacity cannot exceed max_capacity.')
      return
    }
    if (!isEdit) {
      if (!form.subject_id) {
        setError('Subject is required to create a group.')
        return
      }
      if (form.level_id && (!form.program_id || !form.curriculum_id)) {
        setError('A level requires its program and curriculum.')
        return
      }
      if (segmentSelected && !form.level_id) {
        setError('An educational segment requires a level.')
        return
      }
    }
    setBusy(true)
    const payload: GroupPayload = {
      name,
      branch: form.branch.trim() === '' ? null : form.branch.trim(),
      min_capacity: min,
      max_capacity: max,
      is_active: form.is_active === 'true',
    }
    if (code) {
      payload.code = code
    }
    if (isEdit && initial) {
      // The certified GroupUpdate treats an explicit status as a lifecycle
      // TRANSITION request — the domain rejects a no-op (PLANNING → PLANNING).
      // Only send status when the user actually changed it.
      if (form.status !== initial.status) {
        payload.status = form.status as GroupPayload['status']
      }
    } else if (!isEdit) {
      payload.status = form.status as GroupPayload['status']
    }
    if (!isEdit) {
      payload.subject_id = form.subject_id
      // D2: program_id/level_id are optional (flexible academic depth).
      // Only send if provided.
      if (form.program_id) {
        payload.program_id = form.program_id
      }
      if (form.level_id) {
        payload.level_id = form.level_id
      }
      if (form.book_package_id) {
        payload.book_package_id = form.book_package_id
      }
      if (form.segment) {
        payload.segment = form.segment as EducationalSegmentValue
      }
    } else if (initial && form.book_package_id !== (initial.book_package_id ?? '')) {
      // S4 — assigning, replacing or clearing the package is an explicit
      // update; an untouched select sends nothing.
      payload.book_package_id = form.book_package_id || null
    }
    const r = isEdit
      ? await api.put<Group>(`/api/v1/groups/${groupId}`, payload)
      : await api.post<Group>('/api/v1/groups', payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isEdit ? 'Failed to save group' : 'Failed to create group'))
      return
    }
    if (!isEdit) {
      setNotice(`Group ${r.data.code} created`)
      navigate(`/groups/${r.data.id}`, { replace: true })
      return
    }
    setNotice('Group saved')
    navigate(`/groups/${groupId}`, { replace: true })
  }

  if (isEdit && !initial && !error) return <LoadingState label="Loading group…" />

  return (
    <div>
      <Link to={isEdit ? `/groups/${groupId}` : '/groups'}>
        {isEdit ? '← Group' : '← Groups'}
      </Link>
      <h1 style={{ marginTop: 8 }}>{isEdit ? 'Edit group' : 'Add group'}</h1>
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      {error ? <ErrorState message={error} /> : null}
      {!isEdit && !canViewSubjects ? (
        <div className="alert alert-info" role="note" style={{ marginBottom: 12 }}>
          {permissionDenied('subjects.view')} A new group requires a subject, so this form cannot
          submit without it.
        </div>
      ) : !isEdit && (!canViewPrograms || !canViewCurricula || !canViewLevels) ? (
        <div className="alert alert-info" role="note" style={{ marginBottom: 12 }}>
          {permissionDenied(
            [!canViewPrograms && 'programs.view', !canViewCurricula && 'curriculum.view', !canViewLevels && 'levels.view']
              .filter((p): p is string => Boolean(p)),
          )} Program, curriculum, and level are optional (D2 flexible academic depth). A subject-only
          group can still be created.
        </div>
      ) : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="code">Code</label>
            <input id="code" className="input" style={{ width: '100%' }} maxLength={20} value={form.code} onChange={set('code')} />
            {!isEdit ? (
              <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                Required unless an educational segment is selected; with a segment, this is preserved
                as the legacy source code.
              </p>
            ) : null}
          </div>
          <div className="field">
            <label className="label" htmlFor="name">Name</label>
            <input id="name" className="input" style={{ width: '100%' }} maxLength={100} value={form.name} onChange={set('name')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="branch">Branch</label>
            <input id="branch" className="input" style={{ width: '100%' }} maxLength={100} value={form.branch} onChange={set('branch')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="min_capacity">Min capacity</label>
            <input id="min_capacity" className="input" style={{ width: '100%' }} type="number" min={1} value={form.min_capacity} onChange={set('min_capacity')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="max_capacity">Max capacity</label>
            <input id="max_capacity" className="input" style={{ width: '100%' }} type="number" min={1} value={form.max_capacity} onChange={set('max_capacity')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="status">Status</label>
            <select id="status" className="select" style={{ width: '100%' }} value={form.status} onChange={set('status')}>
              {GROUP_STATUSES.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>
          {!isEdit ? (
            <>
              <div className="field">
                <label className="label" htmlFor="subject_id">Subject</label>
                <select id="subject_id" className="select" style={{ width: '100%' }} value={form.subject_id} onChange={(e) => {
                  // R-2.2: the Subject narrows the Program list, so the three
                  // downstream selections are cleared with it.
                  set('subject_id')(e)
                  setForm((f) => ({ ...f, program_id: '', curriculum_id: '', level_id: '', book_package_id: '' }))
                }}>
                  <option value="">Select subject</option>
                  {subjectOptions.map((s) => (
                    <option key={s.id} value={s.id}>{s.code} · {s.name}</option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label className="label" htmlFor="program_id">Program</label>
                <select
                  id="program_id"
                  className="select"
                  style={{ width: '100%' }}
                  value={form.program_id}
                  disabled={!form.subject_id || !canViewPrograms}
                  onChange={(e) => {
                    set('program_id')(e)
                    setForm((f) => ({ ...f, curriculum_id: '', level_id: '', book_package_id: '' }))
                  }}
                >
                  <option value="">No program</option>
                  {programOptions.map((p) => (
                    <option key={p.id} value={p.id}>{p.code} · {p.name}{p.subject_id ? '' : UNASSIGNED_SUBJECT_MARKER}</option>
                  ))}
                </select>
                <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                  Optional — choose only if this group belongs to a program.
                </p>
              </div>
              <div className="field">
                <label className="label" htmlFor="curriculum_id">Curriculum</label>
                <select
                  id="curriculum_id"
                  className="select"
                  style={{ width: '100%' }}
                  value={form.curriculum_id}
                  disabled={!form.program_id || !canViewCurricula}
                  onChange={(e) => {
                    set('curriculum_id')(e)
                    setForm((f) => ({ ...f, level_id: '', book_package_id: '' }))
                  }}
                >
                  <option value="">No curriculum</option>
                  {curriculumOptions.map((c) => (
                    <option key={c.id} value={c.id}>{c.code} · {c.name}</option>
                  ))}
                </select>
                <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                  Optional — required only when a level is selected.
                </p>
              </div>
              <div className="field">
                <label className="label" htmlFor="level_id">Level</label>
                <select
                  id="level_id"
                  className="select"
                  style={{ width: '100%' }}
                  value={form.level_id}
                  disabled={!form.program_id || !form.curriculum_id || !canViewLevels}
                  onChange={(e) => {
                    set('level_id')(e)
                    // S4 — a package belongs to one level: a new level clears it.
                    setForm((f) => ({ ...f, book_package_id: '' }))
                  }}
                >
                  <option value="">No level</option>
                  {levelOptions.map((l) => (
                    <option key={l.id} value={l.id}>{levelContext.optionLabel(l)}</option>
                  ))}
                </select>
                <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                  Optional — choose only if this group belongs to a level.
                </p>
              </div>
              <div className="field">
                <label className="label" htmlFor="segment">Educational Segment</label>
                <select id="segment" className="select" style={{ width: '100%' }} value={form.segment} onChange={set('segment')}>
                  <option value="">— Manual code (no segment) —</option>
                  {GROUP_SEGMENTS.map((s) => (
                    <option key={s} value={s}>{s} · {s === 'K' ? 'Kids' : s === 'T' ? 'Teen' : s === 'S' ? 'Senior' : 'Grand Adolescent'}</option>
                  ))}
                </select>
              </div>
            </>
          ) : null}
          {canViewBooks && form.level_id ? (
            <div className="field">
              <label className="label" htmlFor="book_package_id">Book package</label>
              <select
                id="book_package_id"
                className="select"
                style={{ width: '100%' }}
                value={form.book_package_id}
                onChange={set('book_package_id')}
              >
                <option value="">No package</option>
                {form.book_package_id &&
                !packages.some((p) => p.entity_id === form.book_package_id) ? (
                  <option value={form.book_package_id}>Currently assigned package</option>
                ) : null}
                {packages.map((p) => (
                  <option key={p.entity_id} value={p.entity_id}>
                    {p.code} · {p.name}
                    {p.price_amount != null ? ` — ${p.price_amount} ${p.currency ?? ''}`.trimEnd() : ''}
                  </option>
                ))}
              </select>
              <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                Optional — the priced package this group&apos;s contracts capture as the book fee.
                The price is read when the contract is created; changing it later never rewrites
                existing contracts.
              </p>
            </div>
          ) : null}
        </div>
        {!isEdit && form.segment ? (
          <div className="alert alert-info" role="note" style={{ marginTop: 12 }}>
            Educational Segment selected — the server will generate the immutable operational
            group code ({form.subject_id ? 'Subject' : '<subject>'}-{form.segment}-{form.level_id ? 'Level' : '<level>'}-NN, e.g. EN-K-L2-G01)
            and preserve the Code you entered above as the legacy reference. Segment is explicit on the
            Group and never derived from age, grade, program, curriculum, publisher or textbook.
            {!form.level_id ? ' Note: Segment requires a Level selection.' : ''}
          </div>
        ) : null}
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button
            className="btn btn-primary"
            type="submit"
            disabled={busy || (!isEdit && (!canViewSubjects || subjects === null))}
          >
            {busy ? 'Saving…' : isEdit ? 'Save group' : 'Create group'}
          </button>
          <Link className="btn btn-secondary" to={isEdit ? `/groups/${groupId}` : '/groups'}>
            Cancel
          </Link>
        </div>
      </form>
    </div>
  )
}
