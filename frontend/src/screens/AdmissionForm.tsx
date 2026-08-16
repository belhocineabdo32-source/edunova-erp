import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, type AdmissionCreatePayload, type LevelRef, type ReferenceItem, type Student } from '../api/client'
import { EmptyState, ErrorState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Admission create form — mirrors the certified AdmissionRequestCreate
// (extra=forbid): first_name/last_name/program_id/level_id required;
// email/phone/guardian fields optional; student_id optional (pre-filled
// from the ?studentId= query when launched from StudentDetail — the
// server resolves tenant_id; the frontend never sends it).

export default function AdmissionForm() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const [params] = useSearchParams()
  const studentId = params.get('studentId') ?? ''

  const canCreate = user?.permissions?.includes('admission.create') ?? false
  const canLoadRefs =
    (user?.permissions?.includes('programs.view') ?? false) &&
    (user?.permissions?.includes('levels.view') ?? false)

  const [firstName, setFirstName] = useState('')
  const [lastName, setLastName] = useState('')
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [guardianName, setGuardianName] = useState('')
  const [guardianPhone, setGuardianPhone] = useState('')
  const [programId, setProgramId] = useState('')
  const [curriculumId, setCurriculumId] = useState('')
  const [levelId, setLevelId] = useState('')
  const [programs, setPrograms] = useState<ReferenceItem[]>([])
  const [curricula, setCurricula] = useState<ReferenceItem[]>([])
  const [levels, setLevels] = useState<LevelRef[]>([])
  const [student, setStudent] = useState<Student | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!canLoadRefs) return
    const load = async () => {
      const [p, c, l] = await Promise.all([
        api.get<ReferenceItem[]>('/api/v1/programs'),
        api.get<ReferenceItem[]>('/api/v1/curricula'),
        api.get<LevelRef[]>('/api/v1/levels'),
      ])
      if (p.ok) setPrograms(p.data ?? [])
      if (c.ok) setCurricula(c.data ?? [])
      if (l.ok) setLevels(l.data ?? [])
    }
    void load()
  }, [canLoadRefs])

  useEffect(() => {
    if (!studentId) return
    const load = async () => {
      const s = await api.get<Student>(`/api/v1/students/${studentId}`)
      if (s.ok && s.data) {
        setStudent(s.data)
        setFirstName(s.data.first_name ?? '')
        setLastName(s.data.last_name ?? '')
        setEmail(s.data.email ?? '')
        setPhone(s.data.phone ?? '')
        setGuardianName(s.data.guardian_name ?? '')
        setGuardianPhone(s.data.guardian_phone ?? '')
      }
    }
    void load()
  }, [studentId])

  if (!canCreate) {
    return <EmptyState title="No access" hint="You need admission.create to create admission requests." />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!firstName.trim() || !lastName.trim()) {
      setError('First name and last name are required.')
      return
    }
    if (!programId || !levelId) {
      setError('Program and level are required.')
      return
    }
    const empty = (v: string) => (v.trim() === '' ? null : v.trim())
    const payload: AdmissionCreatePayload = {
      first_name: firstName.trim(),
      last_name: lastName.trim(),
      program_id: programId,
      level_id: levelId,
      email: empty(email),
      phone: empty(phone),
      guardian_name: empty(guardianName),
      guardian_phone: empty(guardianPhone),
      student_id: studentId === '' ? null : studentId,
    }
    setBusy(true)
    const r = await api.createAdmission(payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Failed to create admission request')
      return
    }
    navigate(`/admissions/${r.data.id}`, { replace: true })
  }

  return (
    <div>
      <Link to={studentId ? `/students/${studentId}` : '/admissions'}>
        {studentId ? '← Student' : '← Admissions'}
      </Link>
      <h1 style={{ marginTop: 8 }}>New admission</h1>
      {error ? <ErrorState message={error} /> : null}
      {student ? (
        <p className="text-muted">
          Applicant: <strong>{student.first_name} {student.last_name}</strong> ({student.student_code})
        </p>
      ) : null}
      {!canLoadRefs ? (
        <div className="alert alert-info" role="note">
          You need programs.view and levels.view to load the admission reference data required by the backend contract.
        </div>
      ) : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="first_name">First name</label>
            <input id="first_name" className="input" style={{ width: '100%' }} maxLength={100} value={firstName} onChange={(e) => setFirstName(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="last_name">Last name</label>
            <input id="last_name" className="input" style={{ width: '100%' }} maxLength={100} value={lastName} onChange={(e) => setLastName(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="email">Email</label>
            <input id="email" className="input" style={{ width: '100%' }} type="email" maxLength={255} value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="phone">Phone</label>
            <input id="phone" className="input" style={{ width: '100%' }} maxLength={50} value={phone} onChange={(e) => setPhone(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="guardian_name">Guardian name</label>
            <input id="guardian_name" className="input" style={{ width: '100%' }} maxLength={150} value={guardianName} onChange={(e) => setGuardianName(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="guardian_phone">Guardian phone</label>
            <input id="guardian_phone" className="input" style={{ width: '100%' }} maxLength={50} value={guardianPhone} onChange={(e) => setGuardianPhone(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="program_id">Program</label>
            <select id="program_id" className="select" style={{ width: '100%' }} value={programId} onChange={(e) => {
              setProgramId(e.target.value)
              setCurriculumId('')
              setLevelId('')
            }}>
              <option value="">Select program</option>
              {programs.map((p) => (
                <option key={p.id} value={p.id}>{p.code} · {p.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="curriculum_id">Curriculum</label>
            <select id="curriculum_id" className="select" style={{ width: '100%' }} value={curriculumId} onChange={(e) => {
              setCurriculumId(e.target.value)
              setLevelId('')
            }}>
              <option value="">Select curriculum</option>
              {curricula.filter((c) => !programId || (c as { program_id?: string }).program_id === programId).map((c) => (
                <option key={c.id} value={c.id}>{c.code} · {c.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="level_id">Level</label>
            <select id="level_id" className="select" style={{ width: '100%' }} value={levelId} onChange={(e) => setLevelId(e.target.value)}>
              <option value="">Select level</option>
              {levels.filter((l) => !curriculumId || l.curriculum_id === curriculumId).map((l) => (
                <option key={l.id} value={l.id}>{l.code} · {l.name}</option>
              ))}
            </select>
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy || !canLoadRefs}>
            {busy ? 'Saving…' : 'Create admission'}
          </button>
          <Link className="btn btn-secondary" to={studentId ? `/students/${studentId}` : '/admissions'}>Cancel</Link>
        </div>
      </form>
    </div>
  )
}
