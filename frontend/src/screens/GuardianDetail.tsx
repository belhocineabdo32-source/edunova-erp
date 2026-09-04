import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  GUARDIAN_RELATIONSHIPS,
  api,
  type Guardian,
  type GuardianRelationshipValue,
  type Student,
  type StudentGuardian,
} from '../api/client'
import { searchStudents, studentDisplayName } from '../api/studentSearch'
import DataTable, { type Column } from '../components/DataTable'
import { FilterBar, FilterField } from '../components/FilterBar'
import PageHeader from '../components/PageHeader'
import { DetailItem, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'
import { failureText, loadFailureText } from '../components/operatorGuidance'

// Admission V2 — one guardian, and the students they stand for (ACT-26/ACT-27,
// ADR-037 §18).
//
// This is the page §18.2 ruling 2 needs in order to be visible: the Student 360
// tab shows one student's guardians, and this shows one guardian's students, so
// the 1..N direction — "a column cannot express … one guardian for many
// students" (§18.6) — is finally readable from the guardian's side. The list of
// students here **is** the sibling set: siblings are derived from the shared
// guardian on every read (§18.6), so there is no family record, no `family_id`,
// no stored count and nothing to keep in step.
//
// Three reads, three writes, all on the students permission family (§18.9 ships
// **zero** new codes and §18.8 forbids a `guardians.*` family):
//   GET    /guardians/{id}                      students.view
//   GET    /guardians/{id}/students             students.view
//   GET    /students/{id}                       students.view   (name resolution)
//   PUT    /guardians/{id}                      students.update
//   POST   /students/{id}/guardians             students.update
//   DELETE /students/{id}/guardians/{gid}       students.update
//
// The link rows carry `student_id` and no student name, so each one is resolved
// through the students read before it is shown: P-06 forbids a UUID as a primary
// label, and "sg-4f2a…" is not a child.
//
// Deliberately absent, and not to be added: no guardian delete (§18.10 item 2 —
// there is no `DELETE /guardians/{id}` and an unlinked guardian is retained); no
// merge, dedup or duplicate warning (item 1); no primary/emergency/pickup badge
// and no ranking (item 4); nothing financial — no payer, balance, family account
// or sibling discount (§18.7).

const RELATIONSHIP_LABELS: Record<GuardianRelationshipValue, string> = {
  FATHER: 'Father',
  MOTHER: 'Mother',
  OTHER: 'Other',
}

/** One link row with its student resolved for display. */
interface LinkedStudent {
  link: StudentGuardian
  student: Student | null
}

export default function GuardianDetail() {
  const { guardianId = '' } = useParams()
  const { user } = useAuth()
  const canView = user?.permissions?.includes('students.view') ?? false
  const canUpdate = user?.permissions?.includes('students.update') ?? false

  const [guardian, setGuardian] = useState<Guardian | null>(null)
  const [rows, setRows] = useState<LinkedStudent[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  // Identity editing — a separate draft so a half-typed correction never
  // becomes the value shown in the header.
  const [editing, setEditing] = useState(false)
  const [draftName, setDraftName] = useState('')
  const [draftNameAr, setDraftNameAr] = useState('')
  const [draftPhone, setDraftPhone] = useState('')

  // Linking another student to this guardian.
  const [term, setTerm] = useState('')
  const [candidates, setCandidates] = useState<Student[] | null>(null)
  const [scan, setScan] = useState<{ scanned: number; truncated: boolean } | null>(null)
  const [searching, setSearching] = useState(false)
  const [relationship, setRelationship] = useState<GuardianRelationshipValue>('FATHER')

  const load = useCallback(async () => {
    setError(null)
    const [g, links] = await Promise.all([
      api.get<Guardian>(`/api/v1/guardians/${guardianId}`),
      api.get<StudentGuardian[]>(`/api/v1/guardians/${guardianId}/students`),
    ])
    if (!g.ok || !g.data) {
      setError(loadFailureText(g.status, g.error, 'this guardian'))
      setRows([])
      return
    }
    setGuardian(g.data)
    if (!links.ok || !Array.isArray(links.data)) {
      setError(loadFailureText(links.status, links.error, 'the students linked to this guardian'))
      setRows([])
      return
    }
    // Resolve each linked student so the list reads as people, not ids (P-06).
    // One read per link, in parallel: a guardian stands for a handful of
    // students, and there is no batch read to reach for.
    const resolved = await Promise.all(
      links.data.map(async (link) => {
        const s = await api.get<Student>(`/api/v1/students/${link.student_id}`)
        return { link, student: s.ok && s.data ? s.data : null }
      }),
    )
    setRows(resolved)
  }, [guardianId])

  useEffect(() => {
    if (canView && guardianId) void load()
  }, [canView, guardianId, load])

  const startEdit = () => {
    if (!guardian) return
    setDraftName(guardian.full_name)
    setDraftNameAr(guardian.full_name_ar ?? '')
    setDraftPhone(guardian.phone ?? '')
    setEditing(true)
    setError(null)
    setNotice(null)
  }

  const saveIdentity = async () => {
    const name = draftName.trim()
    if (name === '') {
      setError('A guardian name is required.')
      return
    }
    setError(null)
    setNotice(null)
    setBusy(true)
    const blank = (v: string) => (v.trim() === '' ? null : v.trim())
    const r = await api.put<Guardian>(`/api/v1/guardians/${guardianId}`, {
      full_name: name,
      full_name_ar: blank(draftNameAr),
      phone: blank(draftPhone),
    })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(failureText(r.status, r.error, 'saving the guardian'))
      return
    }
    setGuardian(r.data)
    setEditing(false)
    // Said out loud because it is the one thing an operator would assume wrong:
    // the two free-text columns on the student record are a different, older
    // capture and the server synchronises neither direction.
    setNotice(
      'Guardian saved. The guardian name and phone typed on a student record are separate fields and are left as they were.',
    )
  }

  // The student search is the honest bounded scan the API allows — there is no
  // server-side student search — and it runs only when asked for.
  const findStudents = async () => {
    if (term.trim() === '') {
      setError('Enter a student name, code, email or phone to search for.')
      return
    }
    setError(null)
    setNotice(null)
    setSearching(true)
    try {
      const result = await searchStudents(api, term)
      setCandidates(result.matches)
      setScan({ scanned: result.scanned, truncated: result.truncated })
      if (result.matches.length === 0) {
        // REPAIR-04 — names the control that is on screen beside the search,
        // and offers the cheaper fix (a shorter term) before the bigger one.
        setNotice('No student matched that search. Try a shorter term, or register a new student with this guardian already selected.')
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Student search failed')
    } finally {
      setSearching(false)
    }
  }

  const linkStudent = async (student: Student) => {
    setError(null)
    setNotice(null)
    setBusy(true)
    const r = await api.post<StudentGuardian>(
      `/api/v1/students/${student.id}/guardians`,
      { guardian_id: guardianId, relationship },
    )
    setBusy(false)
    if (!r.ok || !r.data) {
      // A 409 here means this pair already carries this relationship — the
      // server's answer, reported as it came rather than dressed up as a
      // duplicate-person warning (§18.10 item 1 withholds that concept).
      setError(failureText(r.status, r.error, 'linking the student'))
      return
    }
    setNotice(
      `${studentDisplayName(student)} linked as ${RELATIONSHIP_LABELS[relationship]}`,
    )
    setCandidates(null)
    setTerm('')
    setScan(null)
    await load()
  }

  const unlinkStudent = async (row: LinkedStudent) => {
    const who = row.student ? studentDisplayName(row.student) : 'this student'
    if (
      !window.confirm(
        `Unlink ${who} from this guardian? The guardian record itself is kept and stays searchable.`,
      )
    )
      return
    setError(null)
    setNotice(null)
    setBusy(true)
    const r = await api.delete(
      `/api/v1/students/${row.link.student_id}/guardians/${guardianId}`,
    )
    setBusy(false)
    if (!r.ok) {
      setError(failureText(r.status, r.error, 'unlinking the student'))
      return
    }
    setNotice(`${who} unlinked — the guardian record is kept`)
    await load()
  }

  if (!canView) {
    return (
      <div className="alert alert-info" role="note">
        {permissionDenied('students.view', { contact: true })}
      </div>
    )
  }
  if (rows === null) return <LoadingState label="Loading guardian…" />
  if (!guardian) {
    return (
      <div>
        {error ? <ErrorState message={error} /> : null}
        <p className="text-muted">
          <Link to="/guardians">Back to guardians</Link>
        </p>
      </div>
    )
  }

  // FRONTEND V2 §7/§24 PHASE 4 — the linked students on the shared table. The
  // order is the server's and means nothing: there is no primary guardian,
  // emergency contact or pickup authority to rank by (§18.10 item 4), so there
  // is no sort control here and no column that would imply one.
  const columns: Column<LinkedStudent>[] = [
    {
      key: 'student',
      header: 'Student',
      cell: ({ student }) =>
        student ? (
          <>
            <Link to={`/students/${student.id}`}>{studentDisplayName(student)}</Link>
            {student.first_name_ar || student.last_name_ar ? (
              <div dir="rtl" lang="ar" className="text-sm text-muted">
                {[student.first_name_ar, student.last_name_ar].filter(Boolean).join(' ')}
              </div>
            ) : null}
          </>
        ) : (
          // The link exists but the student read failed. Say that, rather than
          // printing the id as if it were a name (P-06). No permission branch:
          // the whole screen already requires `students.view`, so a refusal here
          // is not a case this cell can be in.
          <span className="text-muted">This student could not be loaded</span>
        ),
    },
    {
      key: 'code',
      header: 'Code',
      className: 'col-nowrap',
      cell: ({ student }) => student?.student_code ?? '—',
    },
    {
      key: 'relationship',
      header: 'Relationship',
      cell: ({ link }) => RELATIONSHIP_LABELS[link.relationship] ?? link.relationship,
    },
  ]
  if (canUpdate) {
    columns.push({
      key: 'action',
      header: 'Action',
      align: 'end',
      cell: (row) => (
        <button
          className="btn btn-secondary btn-sm"
          type="button"
          disabled={busy}
          onClick={() => void unlinkStudent(row)}
        >
          Unlink
        </button>
      ),
    })
  }

  return (
    <div>
      {/* The name is the heading, so the last crumb is the word "Guardian":
          a crumb repeating the name would print it twice above the same card.
          Edit is the only action a guardian has — there is no delete and no
          lifecycle to act on (§18.5, §18.10 item 2). */}
      <PageHeader
        breadcrumb={[{ label: 'Guardians', to: '/guardians' }, { label: 'Guardian' }]}
        title={guardian.full_name}
        subtitle="One guardian, and every student they stand for. Two of those students are siblings by that fact alone."
        actions={
          canUpdate && !editing ? (
            <button className="btn btn-secondary" type="button" onClick={startEdit}>
              Edit guardian
            </button>
          ) : null
        }
      />
      {notice ? (
        <div className="alert alert-success" role="status">
          {notice}
        </div>
      ) : null}
      {error ? <ErrorState message={error} /> : null}

      <div className="card">
        <h3>Identity and contact</h3>
        {editing ? (
          <>
            <div className="detail-grid">
              <div className="field">
                <label className="label" htmlFor="g_full_name">
                  Full name
                </label>
                <input
                  id="g_full_name"
                  className="input"
                  maxLength={150}
                  value={draftName}
                  disabled={busy}
                  onChange={(e) => setDraftName(e.target.value)}
                />
              </div>
              <div className="field">
                <label className="label" htmlFor="g_full_name_ar">
                  الاسم بالعربية
                </label>
                {/* Independent of the Latin name in both directions — nothing is
                    transliterated and nothing is auto-filled (P-07). */}
                <input
                  id="g_full_name_ar"
                  className="input"
                  dir="rtl"
                  lang="ar"
                  maxLength={150}
                  value={draftNameAr}
                  disabled={busy}
                  onChange={(e) => setDraftNameAr(e.target.value)}
                />
              </div>
              <div className="field">
                <label className="label" htmlFor="g_phone">
                  Phone
                </label>
                <input
                  id="g_phone"
                  className="input"
                  maxLength={30}
                  value={draftPhone}
                  disabled={busy}
                  onChange={(e) => setDraftPhone(e.target.value)}
                />
              </div>
            </div>
            <div className="form-actions">
              <button
                className="btn btn-primary"
                type="button"
                disabled={busy}
                onClick={() => void saveIdentity()}
              >
                {busy ? 'Saving…' : 'Save guardian'}
              </button>
              <button
                className="btn btn-secondary"
                type="button"
                disabled={busy}
                onClick={() => {
                  setEditing(false)
                  setError(null)
                }}
              >
                Cancel
              </button>
            </div>
          </>
        ) : (
          <div className="detail-grid">
            <DetailItem label="Full name" value={guardian.full_name} />
            <DetailItem
              label="الاسم بالعربية"
              value={
                guardian.full_name_ar ? (
                  <span dir="rtl" lang="ar">
                    {guardian.full_name_ar}
                  </span>
                ) : (
                  '—'
                )
              }
            />
            <DetailItem label="Phone" value={guardian.phone ?? '—'} />
          </div>
        )}
        {/* No status, no lifecycle and no delete: a guardian has neither
            (§18.5), and §18.10 item 2 keeps an unlinked guardian on file. */}
        <p className="text-sm text-muted">
          A guardian has no status and is never deleted — unlinking a student
          leaves the guardian on file for reuse.
        </p>
      </div>

      {/* The count is in the title because it is the answer to the question the
          page exists to ask — how many students does this guardian stand for —
          and it is the length of the list below it, not a stored figure (§5). */}
      <div className="section-header">
        <h3 className="section-title">
          Students {rows.length > 0 ? `(${rows.length})` : ''}
        </h3>
      </div>
      <p className="text-sm text-muted">
        Every student this guardian stands for. Two or more of them are
        siblings by that fact alone — the relationship is read, never stored,
        and no family record, balance or discount follows from it.
      </p>
      <div className="card card-flush">
        <DataTable
          rows={rows}
          rowKey={({ link }) => link.id}
          columns={columns}
          caption="Students this guardian stands for"
          emptyTitle="No student linked yet"
          emptyHint={
            canUpdate
              ? 'Link an existing student below, or register a new one for this guardian.'
              : 'A guardian with no student is a valid record.'
          }
        />
      </div>

      {canUpdate ? (
        <div className="card">
          <h3>Add a student to this guardian</h3>
          <p className="text-sm text-muted">
            Link a student who is already registered, or register a new one with
            this guardian already selected.
          </p>
          {/* The search button is a plain button and the form owns Enter, so a
              click cannot fire both handlers and send the scan twice (§21). */}
          <FilterBar
            label="Student search"
            onSubmit={() => void findStudents()}
            actions={
              <>
                <button
                  className="btn btn-secondary"
                  type="button"
                  disabled={busy || searching}
                  onClick={() => void findStudents()}
                >
                  {searching ? 'Searching…' : 'Search students'}
                </button>
                <Link className="btn btn-primary" to={`/students/new?guardian=${guardianId}`}>
                  + Register a new student
                </Link>
              </>
            }
          >
            <FilterField label="Find the student (name, code, email or phone)" wide>
              {(id) => (
                <input
                  id={id}
                  className="input"
                  value={term}
                  maxLength={150}
                  disabled={busy || searching}
                  onChange={(e) => setTerm(e.target.value)}
                />
              )}
            </FilterField>
            {/* The relationship is not a filter: it narrows nothing and is read
                when a row below is linked. It sits in the same bar because it is
                part of the same decision, and it is labelled as what it will
                record. An attribute of the pair, not part of its key (§18.5):
                linking the same student again with a different label corrects
                the existing row. No label outranks another. */}
            <FilterField label="Relationship to the student">
              {(id) => (
                <select
                  id={id}
                  className="select"
                  value={relationship}
                  disabled={busy}
                  onChange={(e) =>
                    setRelationship(e.target.value as GuardianRelationshipValue)
                  }
                >
                  {GUARDIAN_RELATIONSHIPS.map((value) => (
                    <option key={value} value={value}>
                      {RELATIONSHIP_LABELS[value]}
                    </option>
                  ))}
                </select>
              )}
            </FilterField>
          </FilterBar>
          {scan ? (
            // The scan boundary, stated: there is no server-side student search,
            // so this is a bounded client-side scan and says how far it reached.
            <p className="text-sm text-muted">
              Scanned the first {scan.scanned} student
              {scan.scanned === 1 ? '' : 's'}
              {scan.truncated ? ' — there may be more beyond that' : ''}.
            </p>
          ) : null}
          {candidates && candidates.length > 0 ? (
            <ul className="list block-gap">
              {candidates.map((s) => (
                <li key={s.id} className="row-between">
                  <span>
                    {studentDisplayName(s)}
                    {s.student_code ? ` · ${s.student_code}` : ''}
                  </span>
                  <button
                    className="btn btn-secondary btn-sm"
                    type="button"
                    disabled={busy}
                    onClick={() => void linkStudent(s)}
                  >
                    Link this student
                  </button>
                </li>
              ))}
            </ul>
          ) : null}
        </div>
      ) : (
        <p className="text-sm text-muted">
          {permissionDenied('students.update')}
        </p>
      )}
    </div>
  )
}
