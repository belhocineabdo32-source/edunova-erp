import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type Program, type ProgramPayload, type Subject } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'
import { creatableOptions, INACTIVE_MARKER, isRetainedInactive } from '../api/academicContext'

// Academic Configuration — Program create/edit form.
// Consumes the certified ProgramCreate / ProgramUpdate contracts: code,
// name, description, display_order, is_active (boolean only — no status
// enum), requires_placement_test. The form NEVER sends tenant_id. Curricula
// are managed from the program's Curricula screen (Phase 1) — the form does
// not touch them.
//
// ACT-23 (ADR-033 §20 Amendment A2): `requires_placement_test` is the one
// Program column §20.8 releases. The control declares *whether* a placement
// test is required — never *how* it is scored — so there is deliberately no
// score, band, grade, threshold, level-mapping or fee input here (§20.6/§20.10
// leave all of that undecided, and the 500 DA placement fee is CR-A6, blocked
// by GOV-09). Setting it requires programs.update, the same code that already
// gates this form (§20.9 — zero new permission codes).
//
// R-2.2: the Subject a program belongs to is set here, on the program, because
// `programs.subject_id` is the authoritative side of Subject 1 ─── * Program.
// This is the only write surface for that reference — without it a program
// created through the UI could never leave "No subject recorded", and the
// relationship would exist in the schema but not in the product. It reuses
// `programs.update` / `programs.create` (no new permission code) and reads the
// list with `subjects.view`; "Not recorded" stays a selectable, expressible
// value because the column is nullable by design.
export default function ProgramForm() {
  const { programId } = useParams<{ programId: string }>()
  const isEdit = programId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()

  const requiredPermission = isEdit ? 'programs.update' : 'programs.create'
  const canAct = user?.permissions?.includes(requiredPermission) ?? false
  const canViewSubjects = user?.permissions?.includes('subjects.view') ?? false

  const [code, setCode] = useState('')
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [displayOrder, setDisplayOrder] = useState('1')
  const [isActive, setIsActive] = useState('true')
  const [requiresPlacementTest, setRequiresPlacementTest] = useState(false)
  const [subjectId, setSubjectId] = useState('')
  const [subjectChanged, setSubjectChanged] = useState(false)
  const [subjects, setSubjects] = useState<Subject[]>([])
  const [initial, setInitial] = useState<Program | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!canViewSubjects) return
    void api.get<Subject[]>('/api/v1/subjects').then((r) => {
      if (r.ok) setSubjects(r.data ?? [])
    })
  }, [canViewSubjects])

  useEffect(() => {
    if (!isEdit || !programId) return
    const load = async () => {
      setError(null)
      const r = await api.get<Program>(`/api/v1/programs/${programId}`)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Program not found')
        return
      }
      setInitial(r.data)
      setCode(r.data.code)
      setName(r.data.name)
      setDescription(r.data.description ?? '')
      setDisplayOrder(String(r.data.display_order))
      setIsActive(r.data.is_active ? 'true' : 'false')
      // `?? false` covers a response served before the column existed; the
      // shipped backend always sends a boolean (NOT NULL).
      setRequiresPlacementTest(r.data.requires_placement_test ?? false)
      // R-2.2: `null` is "not recorded" and maps to the empty option.
      setSubjectId(r.data.subject_id ?? '')
      setSubjectChanged(false)
    }
    void load()
  }, [isEdit, programId])

  // Declared before the permission guard, because hooks may not sit after an
  // early return. On create only active Subjects are offerable; on edit the
  // stored Subject is retained even when deactivated, so saving the program
  // cannot silently retract a live assignment (R-2.3 case B).
  const subjectOptions = useMemo(() => creatableOptions(subjects, subjectId), [subjects, subjectId])
  const retainedInactiveSubject = useMemo(
    () => isRetainedInactive(subjects, subjectId),
    [subjects, subjectId],
  )

  if (!canAct) {
    return <EmptyState title="No access" hint={permissionDenied(requiredPermission, { contact: true })} />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    const order = Number(displayOrder)
    if (!code.trim() || !name.trim()) {
      setError('Code and name are required.')
      return
    }
    if (!Number.isInteger(order) || order < 1) {
      setError('Display order must be a positive whole number.')
      return
    }
    const payload: ProgramPayload = {
      code: code.trim(),
      name: name.trim(),
      description: description.trim() === '' ? null : description.trim(),
      display_order: order,
      is_active: isActive === 'true',
      requires_placement_test: requiresPlacementTest,
      // R-2.2: omitted entirely without `subjects.view`. The backend forwards
      // only the keys that are set, so sending `null` from a form that could
      // not show the Subject list would retract an assignment the operator
      // never saw. Omitting leaves the stored reference untouched.
      ...(canViewSubjects ? {
        subject_id: isEdit && !subjectChanged
          ? (initial?.subject_id ?? null)
          : (subjectId === '' ? null : subjectId),
      } : {}),
    }
    setBusy(true)
    const r = isEdit
      ? await api.put<Program>(`/api/v1/programs/${programId}`, payload)
      : await api.post<Program>('/api/v1/programs', payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isEdit ? 'Failed to save program' : 'Failed to create program'))
      return
    }
    navigate('/programs', { replace: true })
  }

  if (isEdit && !initial && !error) return <LoadingState label="Loading program…" />

  return (
    <div>
      <Link to="/programs">← Programs</Link>
      <h1 style={{ marginTop: 8 }}>{isEdit ? 'Edit program' : 'Add program'}</h1>
      {error ? <ErrorState message={error} /> : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="code">Code</label>
            <input id="code" className="input" style={{ width: '100%' }} maxLength={20} value={code} onChange={(e) => setCode(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="name">Name</label>
            <input id="name" className="input" style={{ width: '100%' }} maxLength={100} value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="subject_id">Subject</label>
            <select
              id="subject_id"
              className="select"
              style={{ width: '100%' }}
              value={subjectId}
              disabled={!canViewSubjects}
              onChange={(e) => { setSubjectChanged(true); setSubjectId(e.target.value) }}
            >
              <option value="">Not recorded</option>
              {/* Keeps the stored value matched — and honest — for a caller who
                  cannot read the subject list. The select is disabled, and
                  `subject_id` is omitted from the payload. */}
              {!canViewSubjects && subjectId ? (
                <option value={subjectId}>Recorded — subjects.view required to show it</option>
              ) : null}
              {canViewSubjects && subjectId && !subjects.some((s) => s.id === subjectId) ? (
                <option value={subjectId}>Recorded — subject unavailable</option>
              ) : null}
              {subjectOptions.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}{s.is_active === false ? INACTIVE_MARKER : ''}
                </option>
              ))}
            </select>
            {!canViewSubjects ? (
              <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                {permissionDenied('subjects.view')} The subject recorded on this program is left
                exactly as it is.
              </p>
            ) : retainedInactiveSubject ? (
              <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                This subject is deactivated. It stays selected so saving the program does not
                retract the assignment; it is not offered to a new program.
              </p>
            ) : (
              <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                The subject this program belongs to. &ldquo;Not recorded&rdquo; is a real value,
                not a blank to be filled in — leave it when no subject applies.
              </p>
            )}
          </div>
          <div className="field">
            <label className="label" htmlFor="description">Description</label>
            <input id="description" className="input" style={{ width: '100%' }} maxLength={255} value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="display_order">Display order</label>
            <input id="display_order" className="input" style={{ width: '100%' }} type="number" min={1} value={displayOrder} onChange={(e) => setDisplayOrder(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="is_active">Status</label>
            <select id="is_active" className="select" style={{ width: '100%' }} value={isActive} onChange={(e) => setIsActive(e.target.value)}>
              <option value="true">Active</option>
              <option value="false">Inactive</option>
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="requires_placement_test">Placement test</label>
            <select
              id="requires_placement_test"
              className="select"
              style={{ width: '100%' }}
              value={requiresPlacementTest ? 'true' : 'false'}
              onChange={(e) => setRequiresPlacementTest(e.target.value === 'true')}
            >
              <option value="false">Not required</option>
              <option value="true">Required</option>
            </select>
            <p className="text-muted" style={{ marginTop: 4 }}>
              Declares that applicants to this program take a placement test. Scheduling
              the test and recording its result happen on the admission request.
            </p>
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Saving…' : isEdit ? 'Save program' : 'Create program'}
          </button>
          <Link className="btn btn-secondary" to="/programs">Cancel</Link>
        </div>
      </form>
    </div>
  )
}
