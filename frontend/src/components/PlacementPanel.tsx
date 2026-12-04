import { useEffect, useMemo, useState } from 'react'
import {
  api,
  type LevelRef,
  type PlacementLevelOverride,
  type PlacementResult,
  type PlacementTest,
} from '../api/client'
import { DetailItem, StatusBadge } from './ui'
import { useAuth } from '../auth/AuthContext'
import { permissionRequiredNote } from '../auth/permissionMessages'
import {
  buildLevelContext,
  creatableOptions,
  type CurriculumLike,
  type ProgramLike,
} from '../api/academicContext'

// ACT-24 (ADR-033 §20.6, Amendment A2) — the placement surface: a recording
// surface and a result display, on the admission request the test belongs to.
//
// What is NOT here is the point of the act. §20.6 rules that
// "`recommended_level_id` is chosen by whoever records the result, `raw_outcome`
// is free text beside it, and **no derivation logic may be written** — not a
// band table, not a threshold constant, not a mapping function, not a default."
// So this panel offers **no score, band or grade input**: the outcome is one free
// text box and the recommended level is a picker a human chooses from. A numeric
// field here would be the client half of a mapping nobody has ratified, and
// §20.10 item 2 leaves scoring undecided.
//
// Equally absent: any control that acts on the recommendation. OD-2 makes the
// recommended level advice and E-1 forbids Admission to touch enrollment at all,
// so there is no "apply this level" button, no enrol control and no group
// change — recording a result completes the test and nothing else. The override
// is *recorded beside* the recommendation, never over it, which is why the result
// card keeps showing what placement recommended after an override is appended.
//
// Permissions (§20.9, zero new codes): `admission.create` schedules and records,
// `admission.view` reads, `admission.decide` overrides.
//
// R-2.1/R-2.3 — the two level pickers here choose from every level in the school,
// where "L1 · Level 1" names five different levels, so each option carries the
// program it belongs to. `curricula` and `programs` are optional props: the panel
// keeps working without them (the label degrades to the level's own name) and the
// caller passes what its own permissions let it read. Recording a result or an
// override is a NEW record, so a deactivated level is not offered — while the
// result and override cards keep resolving one that was already recorded.
export default function PlacementPanel({
  admissionId,
  levels,
  canViewLevels,
  curricula = [],
  programs = [],
}: {
  admissionId: string
  levels: LevelRef[]
  canViewLevels: boolean
  curricula?: CurriculumLike[]
  programs?: ProgramLike[]
}) {
  const { user } = useAuth()
  const canView = user?.permissions?.includes('admission.view') ?? false
  const canRecord = user?.permissions?.includes('admission.create') ?? false
  const canOverride = user?.permissions?.includes('admission.decide') ?? false

  const [tests, setTests] = useState<PlacementTest[]>([])
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [result, setResult] = useState<PlacementResult | null>(null)
  const [overrides, setOverrides] = useState<PlacementLevelOverride[]>([])
  const [scheduledDate, setScheduledDate] = useState('')
  const [recommendedLevelId, setRecommendedLevelId] = useState('')
  const [rawOutcome, setRawOutcome] = useState('')
  const [overrideLevelId, setOverrideLevelId] = useState('')
  const [reason, setReason] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  // P-06 (ACT-02): a level is shown by its own name plus the program it belongs
  // to where `levels.view` allows it, never as a raw UUID standing in as a label.
  const levelContext = useMemo(() => buildLevelContext(curricula, programs), [curricula, programs])
  const offerableLevels = useMemo(() => creatableOptions(levels), [levels])
  const levelLabel = (id: string) => {
    const level = levels.find((l) => l.id === id)
    const named = level ? levelContext.optionLabel(level) : ''
    if (named) return named
    return canViewLevels ? '—' : `— ${permissionRequiredNote('levels.view')}`
  }

  const loadTests = async () => {
    if (!canView) return
    const r = await api.listPlacementTests(admissionId)
    if (!r.ok || !Array.isArray(r.data)) return
    setTests(r.data)
    // Auto-open the newest test (the list is oldest-first) so the common case —
    // one test on the request — needs no click. Several may coexist: §20.10 item
    // 4 has not ruled on re-taking, so nothing here marks one of them current.
    setSelectedId((current) =>
      current && r.data!.some((t) => t.id === current)
        ? current
        : (r.data![r.data!.length - 1]?.id ?? null),
    )
  }

  // A SCHEDULED test has no result, and the endpoint says so with a 404. That is
  // the expected answer, not a failure, so it clears the card instead of raising.
  const loadResult = async (testId: string) => {
    if (!canView) {
      setResult(null)
      setOverrides([])
      return
    }
    const r = await api.getPlacementResult(testId)
    if (!r.ok || !r.data) {
      setResult(null)
      setOverrides([])
      return
    }
    setResult(r.data)
    const o = await api.listPlacementLevelOverrides(r.data.id)
    setOverrides(o.ok && Array.isArray(o.data) ? o.data : [])
  }

  useEffect(() => {
    void loadTests()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [admissionId, canView])

  useEffect(() => {
    if (!selectedId) {
      setResult(null)
      setOverrides([])
      return
    }
    void loadResult(selectedId)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedId, canView])

  // `scheduled_date` is nullable in §20.6 and gets no default: sending today's
  // date because the box was empty would assert a scheduling fact nobody stated.
  const schedule = async () => {
    setBusy(true); setError(null); setNotice(null)
    const r = await api.schedulePlacementTest(
      admissionId,
      scheduledDate ? { scheduled_date: scheduledDate } : {},
    )
    setBusy(false)
    if (!r.ok || !r.data) { setError(r.error?.message ?? 'Failed to schedule the placement test'); return }
    setScheduledDate('')
    setNotice('Placement test scheduled — the request’s status did not change')
    setSelectedId(r.data.id)
    await loadTests()
  }

  const record = async () => {
    if (!selectedId) return
    if (!recommendedLevelId) { setError('Choose the recommended level.'); return }
    setBusy(true); setError(null); setNotice(null)
    const r = await api.recordPlacementResult(selectedId, {
      recommended_level_id: recommendedLevelId,
      raw_outcome: rawOutcome.trim() ? rawOutcome.trim() : null,
    })
    setBusy(false)
    if (!r.ok || !r.data) { setError(r.error?.message ?? 'Failed to record the result'); return }
    setRecommendedLevelId('')
    setRawOutcome('')
    setNotice('Result recorded — the recommended level is advice, and nothing was enrolled or moved')
    await loadTests()
    await loadResult(selectedId)
  }

  // Appends a row. It does not rewrite the recommendation, which is why the
  // result card is re-read afterwards and still shows the recommended level.
  const override = async () => {
    if (!result) return
    if (!overrideLevelId) { setError('Choose the level to override to.'); return }
    setBusy(true); setError(null); setNotice(null)
    const r = await api.overridePlacementLevel(result.id, {
      overridden_to_level_id: overrideLevelId,
      reason: reason.trim() ? reason.trim() : null,
    })
    setBusy(false)
    if (!r.ok || !r.data) { setError(r.error?.message ?? 'Failed to record the override'); return }
    setOverrideLevelId('')
    setReason('')
    setNotice('Override recorded beside the recommendation — nothing was executed')
    await loadResult(result.placement_test_id)
  }

  const selected = tests.find((t) => t.id === selectedId) ?? null
  const when = (value?: string | null) => (value ? new Date(value).toLocaleString() : '—')

  if (!canView && !canRecord) return null

  return (
    <section className="card" style={{ marginTop: 16 }} aria-labelledby="placement-heading">
      <h3 id="placement-heading">Placement</h3>
      <p className="text-muted" role="note">
        A placement result records what was observed and which level is recommended.
        It enrols nobody, opens no group and does not move this request&apos;s status —
        the recommended level is advice. There is no score, band or grade to enter:
        the outcome is free text.
      </p>
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      {error ? <div className="alert alert-error" role="alert">{error}</div> : null}
      {canRecord ? (
        <div className="field">
          <label className="label" htmlFor="placement-scheduled-date">
            Scheduled date (optional)
          </label>
          <input
            id="placement-scheduled-date"
            className="input"
            type="date"
            value={scheduledDate}
            onChange={(e) => setScheduledDate(e.target.value)}
          />
          <button
            className="btn btn-secondary"
            style={{ marginTop: 8 }}
            disabled={busy}
            onClick={schedule}
          >
            Schedule placement test
          </button>
        </div>
      ) : null}
      {canView && tests.length === 0 ? (
        <p className="text-muted">No placement test has been scheduled for this request.</p>
      ) : null}
      {canView && tests.length > 0 ? (
        <table className="table">
          <caption className="text-muted" style={{ captionSide: 'bottom', textAlign: 'left' }}>
            &quot;Required then&quot; is the programme&apos;s flag as it stood when the test was
            scheduled, not a live reading — the two may legitimately differ.
          </caption>
          <thead>
            <tr>
              <th scope="col">Status</th>
              <th scope="col">Scheduled</th>
              <th scope="col">Required then</th>
              <th scope="col">Created</th>
              <th scope="col">Open</th>
            </tr>
          </thead>
          <tbody>
            {tests.map((t) => (
              <tr key={t.id}>
                <td><StatusBadge status={t.status} /></td>
                <td>{t.scheduled_date ?? '—'}</td>
                <td>{t.requires_flag_at_scheduling ? 'Yes' : 'No'}</td>
                <td>{when(t.created_at)}</td>
                <td>
                  {t.id === selectedId ? (
                    <span className="text-muted">Open</span>
                  ) : (
                    <button
                      className="btn btn-secondary"
                      onClick={() => setSelectedId(t.id)}
                    >
                      Open
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : null}
      {selected && !result && canRecord ? (
        <div className="field" style={{ marginTop: 16 }}>
          <h4>Record the result</h4>
          <label className="label" htmlFor="placement-recommended-level">
            Recommended level (required)
          </label>
          <select
            id="placement-recommended-level"
            className="select"
            value={recommendedLevelId}
            onChange={(e) => setRecommendedLevelId(e.target.value)}
          >
            <option value="">Choose a level…</option>
            {offerableLevels.map((l) => (
              <option key={l.id} value={l.id}>{levelContext.label(l)}</option>
            ))}
          </select>
          {/* Free text, never parsed: §20.6 — "not a score, not a grade, not a
              band". The label says so, so nobody types 72 expecting a rule. */}
          <label className="label" style={{ marginTop: 8 }} htmlFor="placement-raw-outcome">
            Outcome notes (optional, max 2000) — free text, not a score or a grade
          </label>
          <textarea
            id="placement-raw-outcome"
            className="input"
            style={{ width: '100%' }}
            rows={3}
            maxLength={2000}
            value={rawOutcome}
            onChange={(e) => setRawOutcome(e.target.value)}
          />
          <button
            className="btn btn-primary"
            style={{ marginTop: 8 }}
            disabled={busy || !recommendedLevelId}
            onClick={record}
          >
            Record result
          </button>
        </div>
      ) : null}
      {selected && !result && !canRecord ? (
        <p className="text-muted" style={{ marginTop: 16 }}>
          No result has been recorded for the open test.
        </p>
      ) : null}
      {result ? (
        <div style={{ marginTop: 16 }}>
          <h4>Result</h4>
          <div className="detail-grid">
            <DetailItem label="Recommended level" value={levelLabel(result.recommended_level_id)} />
            <DetailItem label="Recorded" value={when(result.recorded_at)} />
            <DetailItem label="Recorded by" value={result.recorded_by ?? '—'} />
            <DetailItem label="Outcome notes" value={result.raw_outcome ?? '—'} />
          </div>
          <p className="text-muted" role="note">
            This is what placement recommended, and it stays as recorded. An override
            is listed below it, never in place of it.
          </p>
        </div>
      ) : null}
      {result && canOverride ? (
        <div className="field" style={{ marginTop: 16 }}>
          <h4>Override the level</h4>
          <p className="text-muted" role="note">
            Recording an override does not carry it out and does not rewrite the
            recommendation above: no enrolment is written and no group changes.
          </p>
          <label className="label" htmlFor="placement-override-level">
            Override to level (required)
          </label>
          <select
            id="placement-override-level"
            className="select"
            value={overrideLevelId}
            onChange={(e) => setOverrideLevelId(e.target.value)}
          >
            <option value="">Choose a level…</option>
            {offerableLevels.map((l) => (
              <option key={l.id} value={l.id}>{levelContext.label(l)}</option>
            ))}
          </select>
          <label className="label" style={{ marginTop: 8 }} htmlFor="placement-override-reason">
            Reason (optional, max 2000)
          </label>
          <textarea
            id="placement-override-reason"
            className="input"
            style={{ width: '100%' }}
            rows={2}
            maxLength={2000}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
          />
          <button
            className="btn btn-primary"
            style={{ marginTop: 8 }}
            disabled={busy || !overrideLevelId}
            onClick={override}
          >
            Record override
          </button>
        </div>
      ) : null}
      {result && canView ? (
        <div style={{ marginTop: 16 }}>
          <h4>Level overrides</h4>
          {overrides.length === 0 ? (
            <p className="text-muted">No override has been recorded for this result.</p>
          ) : (
            <table className="table">
              <caption className="text-muted" style={{ captionSide: 'bottom', textAlign: 'left' }}>
                Append-only — every override stays here, and none of them is marked as
                the winning one.
              </caption>
              <thead>
                <tr>
                  <th scope="col">Overridden to</th>
                  <th scope="col">Decided</th>
                  <th scope="col">By</th>
                  <th scope="col">Reason</th>
                </tr>
              </thead>
              <tbody>
                {overrides.map((o) => (
                  <tr key={o.id}>
                    <td>{levelLabel(o.overridden_to_level_id)}</td>
                    <td>{when(o.decided_at)}</td>
                    <td>{o.decided_by ?? '—'}</td>
                    <td>{o.reason ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      ) : null}
    </section>
  )
}
