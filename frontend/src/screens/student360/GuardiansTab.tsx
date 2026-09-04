import { Fragment, useCallback, useEffect, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import {
  GUARDIAN_RELATIONSHIPS,
  api,
  type Guardian,
  type GuardianRelationshipValue,
  type Student,
  type StudentGuardian,
} from '../../api/client'
import DataTable, { type Column } from '../../components/DataTable'
import { EmptyState, ErrorState, GUARDIAN_RELATIONSHIP_LABELS, LoadingState } from '../../components/ui'
import { useAuth } from '../../auth/AuthContext'
import { failureText, loadFailureText } from '../../components/operatorGuidance'
import { permissionDenied } from '../../auth/permissionMessages'
import { studentDisplayName } from '../../api/studentSearch'
import GuardianPicker from '../../components/GuardianPicker'
import type { Student360TabProps } from './tabs'

// ACT-26 (ADR-037 §18, Amendment A1) — Student 360 Guardians panel.
//
// Two reads and two writes, all on the students permission family (§18.9 —
// zero new permission codes):
//   GET    /students/{id}/guardians            students.view
//   GET    /students/{id}/siblings             students.view
//   POST   /students/{id}/guardians            students.update
//   DELETE /students/{id}/guardians/{gid}      students.update
//
// **The list has no first.** §18.10 item 4 leaves a primary guardian, an
// emergency contact and pickup authority undecided, so position here carries no
// meaning: no star, no "primary" badge, no reorder control, and no sort the
// operator could mistake for a ranking.
//
// **Unlinking removes an association, never a person.** §18.10 item 2: "No
// DELETE on guardians, no cascade from students, no orphan cleanup. An unlinked
// guardian row is retained." So the control below says Unlink, not Delete, and
// there is no guardian-delete button anywhere on this screen.
//
// **Siblings are derived per request** (§18.6) — a read over the link table, not
// a stored list. There is no family object to name, so nothing is grouped under
// one, and nothing financial follows: §18.7 ships the party model with no payer
// field, and family billing and the sibling discount stay NOT_DECIDED (OD-8,
// GD-12, E-14, GOV-10). No amount, balance or discount appears here.
export default function GuardiansTab({ studentId, onNotice }: Student360TabProps) {
  const { user } = useAuth()
  const canUpdate = user?.permissions?.includes('students.update') ?? false

  const [links, setLinks] = useState<StudentGuardian[] | null>(null)
  const [siblings, setSiblings] = useState<Student[] | null>(null)
  // REPAIR-04 §7 — a sibling read that failed and a student with no siblings
  // are different answers, and the panel used to give both the same one. This
  // holds the failure so the empty branch can stop claiming a fact it does not
  // have. No extra request: it is the same read, reported honestly.
  const [siblingError, setSiblingError] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [picked, setPicked] = useState<Guardian | null>(null)
  const [relationship, setRelationship] =
    useState<GuardianRelationshipValue>('FATHER')

  const load = useCallback(async () => {
    setError(null)
    const [linkResult, siblingResult] = await Promise.all([
      api.get<StudentGuardian[]>(`/api/v1/students/${studentId}/guardians`),
      api.get<Student[]>(`/api/v1/students/${studentId}/siblings`),
    ])
    if (!linkResult.ok || !Array.isArray(linkResult.data)) {
      setError(loadFailureText(linkResult.status, linkResult.error, 'the guardians for this student'))
      setLinks([])
    } else {
      setLinks(linkResult.data)
    }
    // The sibling derivation is a separate read and a separate failure: a
    // guardian list that loaded is still worth showing.
    if (siblingResult.ok && Array.isArray(siblingResult.data)) {
      setSiblingError(null)
      setSiblings(siblingResult.data)
    } else {
      setSiblingError(loadFailureText(siblingResult.status, siblingResult.error, 'the siblings of this student'))
      setSiblings([])
    }
  }, [studentId])

  useEffect(() => {
    void load()
  }, [load])

  const link = async () => {
    if (!picked) {
      setError('Search for or register a guardian first.')
      return
    }
    setError(null)
    setBusy(true)
    const r = await api.post<StudentGuardian>(
      `/api/v1/students/${studentId}/guardians`,
      { guardian_id: picked.id, relationship },
    )
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(failureText(r.status, r.error, 'linking the guardian'))
      return
    }
    onNotice(`${picked.full_name} linked as ${relationshipLabel(relationship).toLowerCase()}`)
    setPicked(null)
    await load()
  }

  const unlink = async (row: StudentGuardian) => {
    setError(null)
    setBusy(true)
    const r = await api.delete(
      `/api/v1/students/${studentId}/guardians/${row.guardian_id}`,
    )
    setBusy(false)
    if (!r.ok) {
      setError(failureText(r.status, r.error, 'unlinking the guardian'))
      return
    }
    // The guardian record itself is untouched and stays searchable for reuse
    // (§18.10 item 2).
    onNotice(
      `${row.guardian?.full_name ?? 'Guardian'} unlinked — the guardian record is kept`,
    )
    await load()
  }

  // The guardian is named by what is recorded for them, in the order an operator
  // reads it: Latin name, Arabic name, phone. The Arabic name is tagged as
  // Arabic rather than folded into one joined string, so it is announced in its
  // own language and laid out right-to-left inside a left-to-right row (§18/§20).
  const describe = (g?: Guardian | null): ReactNode => {
    if (!g) return '—'
    const parts: ReactNode[] = []
    if (g.full_name) parts.push(g.full_name)
    if (g.full_name_ar) {
      parts.push(<span lang="ar" dir="rtl">{g.full_name_ar}</span>)
    }
    if (g.phone) parts.push(g.phone)
    if (parts.length === 0) return '—'
    return parts.map((part, i) => (
      <Fragment key={i}>
        {i > 0 ? ' · ' : null}
        {part}
      </Fragment>
    ))
  }

  // ACT-29 — the relationship is stored as an enum and read as a word. The token
  // stays the value on the wire (the POST body below still sends FATHER), so this
  // is presentation only, and an unknown token still prints rather than vanishing.
  const relationshipLabel = (value: string) =>
    GUARDIAN_RELATIONSHIP_LABELS[value] ?? value

  if (links === null) return <LoadingState label="Loading guardians…" />

  // FRONTEND V2 §8/§24 PHASE 4 — the link list moves onto the shared table with
  // the same two columns, plus the Unlink control when the principal may write.
  // There is deliberately no rank, order or sort control among them: §18.10 item
  // 4 leaves a primary guardian NOT_DECIDED, and a sortable header is how a
  // ranking gets implied without anyone deciding one.
  const columns: Column<StudentGuardian>[] = [
    { key: 'guardian', header: 'Guardian', cell: (row) => describe(row.guardian) },
    {
      key: 'relationship',
      header: 'Relationship',
      cell: (row) => relationshipLabel(row.relationship),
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
          onClick={() => void unlink(row)}
        >
          Unlink
        </button>
      ),
    })
  }

  return (
    <div>
      {error ? <ErrorState message={error} /> : null}

      <h3>Guardians</h3>
      <p className="text-sm text-muted">
        A student may have several guardians and a guardian may stand for
        several students. This list is not ordered by importance.
      </p>
      <div className="card card-flush">
        <DataTable
          rows={links}
          rowKey={(row) => row.id}
          columns={columns}
          caption="Guardians linked to this student"
          emptyTitle="No guardian linked"
          emptyHint={
            canUpdate
              ? 'No guardian is linked to this student yet. A guardian is optional — link one below when there is one to record.'
              : 'No guardian is linked to this student yet. A guardian is optional, and nothing is blocked by this.'
          }
        />
      </div>

      {canUpdate ? (
        <>
          <GuardianPicker
            selected={picked}
            onSelect={setPicked}
            disabled={busy}
          />
          <div className="toolbar">
            <div className="field">
              <label className="label" htmlFor="guardian_relationship">
                Relationship
              </label>
              {/* The relationship is an attribute of the pair, not part of its
                  key (§18.5) — re-linking the same guardian with a different
                  label corrects the existing row rather than adding one. No
                  label ranks above another. */}
              <select
                id="guardian_relationship"
                className="select"
                value={relationship}
                disabled={busy}
                onChange={(e) =>
                  setRelationship(e.target.value as GuardianRelationshipValue)
                }
              >
                {GUARDIAN_RELATIONSHIPS.map((value) => (
                  <option key={value} value={value}>
                    {relationshipLabel(value)}
                  </option>
                ))}
              </select>
            </div>
            <button
              className="btn btn-primary"
              type="button"
              disabled={busy || !picked}
              onClick={() => void link()}
            >
              {busy ? 'Linking…' : 'Link guardian'}
            </button>
          </div>
        </>
      ) : (
        <p className="text-sm text-muted">{permissionDenied('students.update')}</p>
      )}
      <h3 className="card-section">Siblings</h3>
      <p className="text-sm text-muted">
        Students who share a guardian with this one. Derived on every visit —
        nothing is stored, counted or grouped into a family record.
      </p>
      {siblingError ? (
        <EmptyState title="Siblings could not be loaded" hint={siblingError} />
      ) : siblings === null || siblings.length === 0 ? (
        <EmptyState
          title="No sibling found"
          hint="A sibling appears here as soon as another student shares one of this student's guardians."
        />
      ) : (
        <ul className="list">
          {siblings.map((s) => (
            <li key={s.id}>
              <Link to={`/students/${s.id}`}>{studentDisplayName(s)}</Link>
              {s.student_code ? ` · ${s.student_code}` : ''}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
