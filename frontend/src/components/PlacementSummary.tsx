import { useEffect, useMemo, useState } from 'react'
import {
  api,
  type LevelRef,
  type PlacementLevelOverride,
  type PlacementResult,
  type PlacementTest,
} from '../api/client'
import { DetailItem } from './ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied, permissionRequiredNote } from '../auth/permissionMessages'
import { buildLevelContext, type CurriculumLike, type ProgramLike } from '../api/academicContext'

// ACT-29 (Enrollment V2) — the READ-ONLY placement reading, for surfaces that
// need to *see* a placement decision without being the place it is made.
//
// `PlacementPanel` stays the one place placement is recorded and overridden
// (ADR-033 §20.6 / ACT-24). This component adds no write, no picker and no
// button: the enrolment desk needs the answer, not the authority. Mounting it
// twice on a screen would be two reads of the same rows, which is why the
// admission screen keeps the panel and the enrolment card takes this.
//
// What it can and cannot say, per §20.6:
//   * there is NO score, band or grade — `raw_outcome` is free text and is
//     shown as text, never parsed, never compared, never coloured;
//   * an override is recorded BESIDE the recommendation, never over it, so
//     both lines are shown and the recommendation keeps its own value after an
//     override exists;
//   * the actor behind a row is an internal user id. It is NOT printed
//     (S360-6: no raw uuid as a label) and no name is invented for it — the
//     honest attribution is the *kind* of act, and an override is by
//     definition an `admission.decide` act, i.e. a management override.
//
// R-2.1 — the recommended and final levels name the program they belong to,
// because nothing constrains a recommendation to the program applied for and
// "Level 1" alone cannot show whether it agrees with the rest of the path.
// `curricula`/`programs` are optional: without them the label degrades to the
// level's own name rather than failing.
export default function PlacementSummary({
  admissionId,
  levels,
  canViewLevels,
  enrollmentLevelId = null,
  curricula = [],
  programs = [],
}: {
  admissionId: string
  levels: LevelRef[]
  canViewLevels: boolean
  /** The level the enrollment carries, when there is one to compare against. */
  enrollmentLevelId?: string | null
  curricula?: CurriculumLike[]
  programs?: ProgramLike[]
}) {
  const { user } = useAuth()
  const canView = user?.permissions?.includes('admission.view') ?? false

  const [loading, setLoading] = useState(true)
  const [tests, setTests] = useState<PlacementTest[]>([])
  const [result, setResult] = useState<PlacementResult | null>(null)
  const [overrides, setOverrides] = useState<PlacementLevelOverride[]>([])

  useEffect(() => {
    if (!canView) {
      setLoading(false)
      return
    }
    let live = true
    const load = async () => {
      setLoading(true)
      const t = await api.listPlacementTests(admissionId)
      const list = t.ok && Array.isArray(t.data) ? t.data : []
      if (!live) return
      setTests(list)
      // Oldest-first from the server; the newest test is the one a desk means.
      // §20.10 item 4 leaves retake semantics undecided, so nothing here marks
      // a test as "the current one" — this is a display choice, not a rule.
      const newest = list[list.length - 1]
      if (!newest) {
        setResult(null); setOverrides([]); setLoading(false)
        return
      }
      const r = await api.getPlacementResult(newest.id)
      if (!live) return
      // 404 while the test is still SCHEDULED is the expected answer, not a
      // failure: an unrecorded test simply has no result.
      if (!r.ok || !r.data) {
        setResult(null); setOverrides([]); setLoading(false)
        return
      }
      setResult(r.data)
      const o = await api.listPlacementLevelOverrides(r.data.id)
      if (!live) return
      setOverrides(o.ok && Array.isArray(o.data) ? o.data : [])
      setLoading(false)
    }
    void load()
    return () => { live = false }
  }, [admissionId, canView])

  const levelContext = useMemo(() => buildLevelContext(curricula, programs), [curricula, programs])
  const levelLabel = (id: string | null | undefined) => {
    if (!id) return '—'
    const level = levels.find((l) => l.id === id)
    const named = level ? levelContext.optionLabel(level) : ''
    if (named) return named
    return canViewLevels ? '—' : `— ${permissionRequiredNote('levels.view')}`
  }
  const when = (value?: string | null) => (value ? new Date(value).toLocaleDateString() : '—')

  if (!canView) {
    return (
      <p className="text-muted" role="note">
        {permissionDenied('admission.view')}
      </p>
    )
  }
  if (loading) return <p className="text-muted">Reading the placement record…</p>
  if (tests.length === 0) {
    return (
      <p className="text-muted">
        No placement test was scheduled for this admission.
      </p>
    )
  }
  if (!result) {
    return (
      <p className="text-muted">
        A placement test exists but no result has been recorded yet. Record it on the
        admission before relying on a recommended level.
      </p>
    )
  }

  // Append-only and unranked (§20.6): nothing marks one override as the winner,
  // so the *latest recorded* one is what the desk reads as final — and the line
  // says so rather than implying the domain ranked them.
  const latest = overrides.length > 0 ? overrides[overrides.length - 1] : null
  const finalLevelId = latest ? latest.overridden_to_level_id : result.recommended_level_id
  const diverges = !!enrollmentLevelId && finalLevelId !== enrollmentLevelId

  return (
    <div>
      <div className="detail-grid">
        <DetailItem label="Recommended level" value={levelLabel(result.recommended_level_id)} />
        <DetailItem
          label="Final level"
          value={
            <>
              {levelLabel(finalLevelId)}
              {latest ? (
                <span className="text-muted"> · management override</span>
              ) : (
                <span className="text-muted"> · as recommended</span>
              )}
            </>
          }
        />
        <DetailItem label="Result recorded" value={when(result.recorded_at)} />
        {latest ? <DetailItem label="Override recorded" value={when(latest.decided_at)} /> : null}
        <DetailItem label="Outcome notes" value={result.raw_outcome ?? '—'} />
        {latest ? <DetailItem label="Override reason" value={latest.reason ?? '—'} /> : null}
      </div>
      {overrides.length > 1 ? (
        <p className="text-muted" role="note">
          {overrides.length} overrides are recorded on this result. They are kept in full and
          none of them is marked as the winning one — the most recently recorded is shown above.
        </p>
      ) : null}
      {diverges ? (
        <p className="text-muted" role="note">
          The enrollment is on {levelLabel(enrollmentLevelId)}, which is not the level above.
          A placement result and an override are records, not commands — neither moves an
          enrollment (§20.6), so changing the level is a separate decision taken on the
          enrollment itself.
        </p>
      ) : null}
    </div>
  )
}
