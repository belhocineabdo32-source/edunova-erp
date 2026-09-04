import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type EducationalSegmentValue, type Group, type GroupPayload, type LevelRef } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// Operational CRUD Phase 1 · Sprint 2 — Groups form (create + edit).
// Uses the certified GroupCreate / GroupUpdate contract
// (app/schemas/group.py — extra=forbid; GroupStatus name-tokens
// PLANNING/OPEN/ACTIVE/PAUSED/COMPLETED/ARCHIVED; min<=max capacity).
// The form NEVER sends tenant_id — the backend resolves it server-side.
// Create requires subject/program/level references (loaded from the
// existing reference APIs when the user holds the view permissions).
//
// Registration UX-01: an optional Educational Segment (K/T/S/GA) is
// explicit on the Group (RATIFIED — never derived). Choosing a Segment
// makes the Group operational: the server generates the immutable code
// (e.g. EN-K-L2-G01) and preserves any Code entered as legacy_source_code.
// The final code is always server-authoritative.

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
}

interface Reference {
  id: string
  code: string
  name: string
}

export default function GroupForm() {
  const { groupId } = useParams<{ groupId: string }>()
  const isEdit = groupId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()

  const requiredPermission = isEdit ? 'groups.update' : 'groups.create'
  const canAct = user?.permissions?.includes(requiredPermission) ?? false
  const canLoadRefs =
    (user?.permissions?.includes('subjects.view') ?? false) &&
    (user?.permissions?.includes('programs.view') ?? false) &&
    (user?.permissions?.includes('curriculum.view') ?? false) &&
    (user?.permissions?.includes('levels.view') ?? false)

  const [form, setForm] = useState({ ...EMPTY })
  const [initial, setInitial] = useState<Group | null>(null)
  const [subjects, setSubjects] = useState<Reference[] | null>(null)
  const [programs, setPrograms] = useState<Reference[] | null>(null)
  const [curricula, setCurricula] = useState<Reference[] | null>(null)
  const [levels, setLevels] = useState<LevelRef[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)

  useEffect(() => {
    if (!canLoadRefs) return
    const loadRefs = async () => {
      const [s, p, c, l] = await Promise.all([
        api.get<Reference[]>('/api/v1/subjects'),
        api.get<Reference[]>('/api/v1/programs'),
        api.get<Reference[]>('/api/v1/curricula'),
        api.get<LevelRef[]>('/api/v1/levels'),
      ])
      if (s.ok) setSubjects(s.data ?? [])
      if (p.ok) setPrograms(p.data ?? [])
      if (c.ok) setCurricula(c.data ?? [])
      if (l.ok) setLevels(l.data ?? [])
    }
    void loadRefs()
  }, [canLoadRefs])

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
      })
    }
    void load()
  }, [isEdit, groupId])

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
    if (!code || !name) {
      setError('Code and name are required.')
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
    if (!isEdit && (!form.subject_id || !form.program_id || !form.curriculum_id || !form.level_id)) {
      setError('Subject, program, curriculum and level are required to create a group.')
      return
    }
    setBusy(true)
    const payload: GroupPayload = {
      code,
      name,
      branch: form.branch.trim() === '' ? null : form.branch.trim(),
      min_capacity: min,
      max_capacity: max,
      is_active: form.is_active === 'true',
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
      payload.program_id = form.program_id
      payload.level_id = form.level_id
      if (form.segment) {
        payload.segment = form.segment as EducationalSegmentValue
      }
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
      {!isEdit && !canLoadRefs ? (
        <div className="alert alert-info" role="note" style={{ marginBottom: 12 }}>
          {permissionDenied(['subjects.view', 'programs.view', 'curriculum.view', 'levels.view'])} A
          new group needs those lists to name its subject, program, curriculum and level.
          Editing existing groups remains available.
        </div>
      ) : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="code">Code</label>
            <input id="code" className="input" style={{ width: '100%' }} maxLength={20} value={form.code} onChange={set('code')} />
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
                <select id="subject_id" className="select" style={{ width: '100%' }} value={form.subject_id} onChange={set('subject_id')}>
                  <option value="">Select subject</option>
                  {(subjects ?? []).map((s) => (
                    <option key={s.id} value={s.id}>{s.code} · {s.name}</option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label className="label" htmlFor="program_id">Program</label>
                <select id="program_id" className="select" style={{ width: '100%' }} value={form.program_id} onChange={(e) => {
                  set('program_id')(e)
                  setForm((f) => ({ ...f, curriculum_id: '', level_id: '' }))
                }}>
                  <option value="">Select program</option>
                  {(programs ?? []).map((p) => (
                    <option key={p.id} value={p.id}>{p.code} · {p.name}</option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label className="label" htmlFor="curriculum_id">Curriculum</label>
                <select id="curriculum_id" className="select" style={{ width: '100%' }} value={form.curriculum_id} onChange={(e) => {
                  set('curriculum_id')(e)
                  setForm((f) => ({ ...f, level_id: '' }))
                }}>
                  <option value="">Select curriculum</option>
                  {(curricula ?? []).filter((c) => !form.program_id || (c as { program_id?: string }).program_id === form.program_id).map((c) => (
                    <option key={c.id} value={c.id}>{c.code} · {c.name}</option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label className="label" htmlFor="level_id">Level</label>
                <select id="level_id" className="select" style={{ width: '100%' }} value={form.level_id} onChange={set('level_id')}>
                  <option value="">Select level</option>
                  {(levels ?? []).filter((l) => !form.curriculum_id || l.curriculum_id === form.curriculum_id).map((l) => (
                    <option key={l.id} value={l.id}>{l.code} · {l.name}</option>
                  ))}
                </select>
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
        </div>
        {!isEdit && form.segment ? (
          <div className="alert alert-info" role="note" style={{ marginTop: 12 }}>
            Educational Segment selected — the server will generate the immutable operational
            group code ({form.subject_id ? 'Subject' : '<subject>'}-{form.segment}-Level-NN, e.g. EN-K-L2-G01)
            and preserve the Code you entered above as the legacy reference. Segment is explicit on the
            Group and never derived from age, grade, program, curriculum, publisher or textbook.
          </div>
        ) : null}
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy || (!isEdit && !canLoadRefs)}>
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
