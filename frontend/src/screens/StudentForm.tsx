import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import {
  GUARDIAN_RELATIONSHIPS,
  api,
  type Guardian,
  type GuardianRelationshipValue,
  type Student,
  type StudentGuardian,
  type StudentPayload,
} from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import GuardianPicker from '../components/GuardianPicker'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// Operational CRUD Sprint 1 — Students form (create + edit).
// Uses the certified backend contract (StudentCreate / StudentUpdate,
// app/schemas/student.py — extra=forbid; created students land ACTIVE;
// update accepts the same fields all-optional). The form NEVER sends
// `status` (lifecycle edge is not a field edit) and never supplies
// tenant_id — the backend resolves both server-side.
//
// ACT-26 (ADR-037 §18, Amendment A1) adds guardian capture at registration
// through the picker below. Two representations now coexist on this screen and
// **they are not the same field**: `guardian_name`/`guardian_phone` are the
// legacy free-text columns §18.6 keeps exactly as they are, and the picker
// selects or registers a first-class guardian record that gets *linked* to the
// student after it is created. Nothing synchronises the two in either
// direction — typing a name above creates no guardian, and selecting a guardian
// below rewrites nothing above.

const EMPTY = {
  student_code: '',
  first_name: '',
  last_name: '',
  first_name_ar: '',
  last_name_ar: '',
  gender: 'MALE' as 'MALE' | 'FEMALE',
  birth_date: '',
  email: '',
  phone: '',
  address: '',
  guardian_name: '',
  guardian_phone: '',
  enrollment_date: '',
}

function toPayload(form: typeof EMPTY, isEdit: boolean): StudentPayload {
  const empty = (v: string) => (v.trim() === '' ? null : v.trim())
  const payload: StudentPayload = {
    student_code: form.student_code.trim(),
    first_name: form.first_name.trim(),
    last_name: form.last_name.trim(),
    first_name_ar: empty(form.first_name_ar),
    last_name_ar: empty(form.last_name_ar),
    gender: form.gender,
    birth_date: empty(form.birth_date),
    email: empty(form.email),
    phone: empty(form.phone),
    address: empty(form.address),
    guardian_name: empty(form.guardian_name),
    guardian_phone: empty(form.guardian_phone),
    enrollment_date: isEdit ? undefined : empty(form.enrollment_date),
  }
  // StudentUpdate (extra=forbid) has no enrollment_date — never send it on edit.
  if (isEdit) delete payload.enrollment_date
  return payload
}

export default function StudentForm() {
  const { studentId } = useParams<{ studentId: string }>()
  const isEdit = studentId !== undefined
  const navigate = useNavigate()
  const [search] = useSearchParams()
  const { user } = useAuth()

  const requiredPermission = isEdit ? 'students.update' : 'students.create'
  const canAct = user?.permissions?.includes(requiredPermission) ?? false
  // Registration UX-01 duplicate review: best-effort (UI only), uses the
  // existing students list contract (limit/offset) — never a new backend
  // search API. Requires students.view; absent -> review is skipped.
  const canViewStudents = user?.permissions?.includes('students.view') ?? false

  const [form, setForm] = useState({ ...EMPTY })
  const [initial, setInitial] = useState<Student | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)
  const [candidates, setCandidates] = useState<Student[] | null>(null)
  const [duplicatesReviewed, setDuplicatesReviewed] = useState(false)
  // ACT-26 (ADR-037 §18, Amendment A1) — the guardian captured at
  // registration. This is a *first-class guardian record*, chosen or created by
  // the operator through the picker below; it is not the free-text
  // `guardian_name`/`guardian_phone` pair above, and neither writes to the
  // other in either direction (§18.6). The link is optional at registration
  // (§18.10 item 3) and is created after the student exists, because the link
  // needs both ids.
  const [guardian, setGuardian] = useState<Guardian | null>(null)
  const [relationship, setRelationship] =
    useState<GuardianRelationshipValue>('FATHER')

  // ACT-27 — arriving from a guardian's page with `?guardian=<id>` pre-selects
  // that guardian instead of making the operator search for the person they
  // just came from. It is only ever a pre-selection: the picker still shows it
  // with Clear selection, the link is still the same explicit second write, and
  // an id that cannot be read simply leaves the picker empty rather than
  // failing the registration.
  const presetGuardianId = search.get('guardian')
  useEffect(() => {
    if (isEdit || !presetGuardianId) return
    let cancelled = false
    const load = async () => {
      const r = await api.get<Guardian>(`/api/v1/guardians/${presetGuardianId}`)
      if (!cancelled && r.ok && r.data) setGuardian(r.data)
    }
    void load()
    return () => {
      cancelled = true
    }
  }, [isEdit, presetGuardianId])

  useEffect(() => {
    if (!isEdit || !studentId) return
    const load = async () => {
      setError(null)
      const r = await api.get<Student>(`/api/v1/students/${studentId}`)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Student not found')
        return
      }
      setInitial(r.data)
      const s = r.data
      setForm({
        student_code: s.student_code ?? '',
        first_name: s.first_name ?? '',
        last_name: s.last_name ?? '',
        first_name_ar: s.first_name_ar ?? '',
        last_name_ar: s.last_name_ar ?? '',
        gender: s.gender === 'FEMALE' ? 'FEMALE' : 'MALE',
        birth_date: s.birth_date ?? '',
        email: s.email ?? '',
        phone: s.phone ?? '',
        address: s.address ?? '',
        guardian_name: s.guardian_name ?? '',
        guardian_phone: s.guardian_phone ?? '',
        enrollment_date: s.enrollment_date ?? '',
      })
    }
    void load()
  }, [isEdit, studentId])

  if (!canAct) {
    return (
      <EmptyState
        title="No access"
        hint={permissionDenied(requiredPermission, { contact: true })}
      />
    )
  }

  const set = (key: keyof typeof EMPTY) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm((f) => ({ ...f, [key]: e.target.value }))

  const findCandidates = (list: Student[]): Student[] => {
    const first = form.first_name.trim().toLowerCase()
    const last = form.last_name.trim().toLowerCase()
    const phone = form.phone.trim()
    const guardianPhone = form.guardian_phone.trim()
    const birthDate = form.birth_date.trim()
    return list.filter((s) => {
      if (!(s.first_name ?? '').toLowerCase().includes(first) || !(s.last_name ?? '').toLowerCase().includes(last)) {
        return false
      }
      if (phone && s.phone && s.phone === phone) return true
      if (guardianPhone && s.guardian_phone && s.guardian_phone === guardianPhone) return true
      if (birthDate && s.birth_date && s.birth_date === birthDate) return true
      return true // same (partial) full name alone is a review candidate
    })
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null); setNotice(null)
    if (!form.student_code.trim() || !form.first_name.trim() || !form.last_name.trim()) {
      setError('Code, first name and last name are required.')
      return
    }
    // New-student duplicate review gate (Registration UX-01): fetch the
    // existing students (existing contract, window-limited to the latest
    // 100) and present candidate matches for review — never auto-merge.
    if (!isEdit && canViewStudents && candidates === null) {
      setBusy(true)
      const r = await api.get<Student[]>('/api/v1/students', { limit: 100 })
      setBusy(false)
      if (r.ok && Array.isArray(r.data)) {
        const found = findCandidates(r.data)
        setCandidates(found)
        if (found.length > 0) {
          setDuplicatesReviewed(false)
          setError('Possible duplicate student record found — review the candidate(s) and confirm below before creating.')
          return
        }
      }
    }
    if (!isEdit && candidates && candidates.length > 0 && !duplicatesReviewed) {
      setError('Review the possible duplicate student record(s) and confirm before creating.')
      return
    }
    setBusy(true)
    const payload = toPayload(form, isEdit)
    const r = isEdit
      ? await api.put<Student>(`/api/v1/students/${studentId}`, payload)
      : await api.post<Student>('/api/v1/students', payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isEdit ? 'Failed to save student' : 'Failed to create student'))
      return
    }
    if (!isEdit) {
      // The guardian link, when the operator selected one. A failure here is
      // reported without discarding the student: the two are separate writes
      // and the student is already created.
      if (guardian) {
        const linked = await api.post<StudentGuardian>(
          `/api/v1/students/${r.data.id}/guardians`,
          { guardian_id: guardian.id, relationship },
        )
        if (!linked.ok) {
          setError(
            `Student ${r.data.student_code} was created, but linking ${guardian.full_name} failed: ${
              linked.error?.message ?? 'unknown error'
            }. Link the guardian from the student's Guardians tab.`,
          )
          navigate(`/students/${r.data.id}?tab=guardians`, { replace: true })
          return
        }
      }
      setNotice(`Student ${r.data.student_code} created`)
      navigate(`/students/${r.data.id}`, { replace: true })
      return
    }
    setNotice('Student saved')
    navigate(`/students/${studentId}`, { replace: true })
  }

  if (isEdit && !initial && !error) return <LoadingState label="Loading student…" />

  return (
    <div>
      <Link to={isEdit ? `/students/${studentId}` : '/students'}>
        {isEdit ? '← Student' : '← Students'}
      </Link>
      <h1 style={{ marginTop: 8 }}>{isEdit ? 'Edit student' : 'Add student'}</h1>
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      {error ? <ErrorState message={error} /> : null}
      {candidates && candidates.length > 0 ? (
        <div className="alert alert-warning" role="note" style={{ marginBottom: 12 }}>
          <strong>Possible duplicate student record(s)</strong> — review before creating:
          <ul style={{ margin: 8 }}>
            {candidates.map((c) => (
              <li key={c.id}>
                {c.first_name} {c.last_name} · {c.student_code}
                {c.phone ? ` · ${c.phone}` : ''}
                {c.birth_date ? ` · ${c.birth_date}` : ''}
              </li>
            ))}
          </ul>
          <label>
            <input
              type="checkbox"
              checked={duplicatesReviewed}
              onChange={(e) => setDuplicatesReviewed(e.target.checked)}
            />{' '}
            I reviewed the candidates — this is a distinct record. (Students are never auto-merged or overwritten.)
          </label>
        </div>
      ) : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="student_code">Code</label>
            <input id="student_code" className="input" style={{ width: '100%' }} maxLength={30} value={form.student_code} onChange={set('student_code')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="first_name">First name</label>
            <input id="first_name" className="input" style={{ width: '100%' }} maxLength={100} value={form.first_name} onChange={set('first_name')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="last_name">Last name</label>
            <input id="last_name" className="input" style={{ width: '100%' }} maxLength={100} value={form.last_name} onChange={set('last_name')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="first_name_ar">الاسم بالعربية</label>
            <input id="first_name_ar" className="input" style={{ width: '100%' }} dir="rtl" lang="ar" maxLength={100} value={form.first_name_ar} onChange={set('first_name_ar')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="last_name_ar">اللقب بالعربية</label>
            <input id="last_name_ar" className="input" style={{ width: '100%' }} dir="rtl" lang="ar" maxLength={100} value={form.last_name_ar} onChange={set('last_name_ar')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="gender">Gender</label>
            <select id="gender" className="select" style={{ width: '100%' }} value={form.gender} onChange={set('gender')}>
              <option value="MALE">MALE</option>
              <option value="FEMALE">FEMALE</option>
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="birth_date">Birth date</label>
            <input id="birth_date" className="input" style={{ width: '100%' }} type="date" value={form.birth_date} onChange={set('birth_date')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="email">Email</label>
            <input id="email" className="input" style={{ width: '100%' }} type="email" value={form.email} onChange={set('email')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="phone">Phone</label>
            <input id="phone" className="input" style={{ width: '100%' }} maxLength={30} value={form.phone} onChange={set('phone')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="address">Address</label>
            <input id="address" className="input" style={{ width: '100%' }} maxLength={255} value={form.address} onChange={set('address')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="guardian_name">Guardian name (free text)</label>
            <input id="guardian_name" className="input" style={{ width: '100%' }} maxLength={150} value={form.guardian_name} onChange={set('guardian_name')} />
          </div>
          <div className="field">
            <label className="label" htmlFor="guardian_phone">Guardian phone (free text)</label>
            <input id="guardian_phone" className="input" style={{ width: '100%' }} maxLength={30} value={form.guardian_phone} onChange={set('guardian_phone')} />
          </div>
          {!isEdit ? (
            <div className="field">
              <label className="label" htmlFor="enrollment_date">Enrollment date</label>
              <input id="enrollment_date" className="input" style={{ width: '100%' }} type="date" value={form.enrollment_date} onChange={set('enrollment_date')} />
            </div>
          ) : null}
        </div>
        {!isEdit ? (
          <>
            <GuardianPicker
              selected={guardian}
              onSelect={setGuardian}
              disabled={busy}
            />
            {guardian ? (
              <div className="field" style={{ marginTop: 8 }}>
                <label className="label" htmlFor="relationship">
                  Relationship to the student
                </label>
                {/* Three ratified labels, PG name-tokens verbatim. None of them
                    is a rank: a primary guardian is NOT_DECIDED (§18.10
                    item 4). */}
                <select
                  id="relationship"
                  className="select"
                  value={relationship}
                  onChange={(e) =>
                    setRelationship(e.target.value as GuardianRelationshipValue)
                  }
                >
                  {GUARDIAN_RELATIONSHIPS.map((label) => (
                    <option key={label} value={label}>
                      {label}
                    </option>
                  ))}
                </select>
              </div>
            ) : null}
          </>
        ) : null}
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Saving…' : isEdit ? 'Save student' : 'Create student'}
          </button>
          <Link className="btn btn-secondary" to={isEdit ? `/students/${studentId}` : '/students'}>
            Cancel
          </Link>
        </div>
      </form>
    </div>
  )
}
