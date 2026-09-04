import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  api,
  type CompletionPolicy,
  type CertificateItem,
  type EligibilityResult,
} from '../api/client'
import { useAuth } from '../auth/AuthContext'

// ADR-045 T4 — Eligibility evaluation + issuance. The two actions are
// EXPLICITLY distinct:
//   "Evaluate Eligibility" — deterministic evaluation only (no side effects);
//   "Issue Certificate"   — creates the DRAFT (eligibility-gated) with its
//                           historical snapshot + immutable document.
// Achievement contexts: LEVEL_COMPLETION (level + student) and
// COURSE/WORKSHOP/TRAINING_COMPLETION (context reference; Q7 — no Level
// required). Completion Policy criteria are school-configurable; no QR.
export default function CertificateEligibility() {
  const { user } = useAuth()
  const canIssue = user?.permissions?.includes('certificate.issue') ?? false
  const [policies, setPolicies] = useState<CompletionPolicy[]>([])
  const [form, setForm] = useState({
    achievement_context_type: 'LEVEL_COMPLETION',
    context_ref: '',
    student_id: '',
    administrative_approval: 'false',
  })
  const [result, setResult] = useState<EligibilityResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState<string | null>(null)
  const navigate = useNavigate()

  useEffect(() => {
    void api.get<CompletionPolicy[]>('/api/v1/certificates/policies').then((r) => {
      if (r.ok) setPolicies(r.data ?? [])
    })
  }, [])

  const evaluate = async () => {
    setError(null)
    setResult(null)
    if (!form.context_ref) {
      setError('Context reference is required (Level id or course/workshop/training reference).')
      return
    }
    setBusy('evaluate')
    const r = await api.post<EligibilityResult>('/api/v1/certificates/eligibility', {
      achievement_context_type: form.achievement_context_type,
      context_ref: form.context_ref.trim(),
      student_id: form.student_id.trim() || null,
      administrative_approval: form.administrative_approval === 'true',
    })
    setBusy(null)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Eligibility evaluation failed')
      return
    }
    setResult(r.data)
  }

  const issue = async () => {
    setError(null)
    setResult(null)
    if (!form.context_ref) {
      setError('Context reference is required.')
      return
    }
    setBusy('issue')
    const r = await api.post<CertificateItem>('/api/v1/certificates/issue', {
      achievement_context_type: form.achievement_context_type,
      context_ref: form.context_ref.trim(),
      student_id: form.student_id.trim() || null,
      administrative_approval: form.administrative_approval === 'true',
    })
    setBusy(null)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Issuance failed')
      return
    }
    navigate(`/certificates/${r.data.id}`)
  }

  return (
    <div>
      <div className="mb-4">
        <Link to="/certificates" className="text-sm text-blue-700">
          ← Certificates
        </Link>
        <h1 className="text-xl font-semibold">Evaluate Eligibility / Issue Certificate</h1>
        <p className="mt-1 text-xs text-slate-500">
          Evaluate Eligibility runs the school's Completion Policy against authoritative domain
          data only (no changes). Issue Certificate creates a DRAFT with its historical snapshot
          and immutable document — then finalize on the certificate page.
        </p>
      </div>

      <section className="card max-w-xl">
        <div className="grid gap-3">
          <label className="block text-sm">
            Achievement context
            <select
              className="input mt-1"
              value={form.achievement_context_type}
              onChange={(e) => setForm({ ...form, achievement_context_type: e.target.value })}
            >
              <option value="LEVEL_COMPLETION">Level completion</option>
              <option value="COURSE_COMPLETION">Course completion</option>
              <option value="WORKSHOP_COMPLETION">Workshop completion</option>
              <option value="TRAINING_COMPLETION">Training completion</option>
            </select>
          </label>
          <label className="block text-sm">
            Context reference
            <input
              className="input mt-1"
              value={form.context_ref}
              onChange={(e) => setForm({ ...form, context_ref: e.target.value })}
              placeholder={form.achievement_context_type === 'LEVEL_COMPLETION' ? 'Level id (e.g. lvl-1)' : 'Course / workshop / training reference'}
            />
          </label>
          <label className="block text-sm">
            Student id (optional for course/workshop/training; recommended for level completion)
            <input
              className="input mt-1"
              value={form.student_id}
              onChange={(e) => setForm({ ...form, student_id: e.target.value })}
              placeholder="student id"
            />
          </label>
          <label className="block text-sm">
            Administrative approval (Completion Policy criterion)
            <select
              className="input mt-1"
              value={form.administrative_approval}
              onChange={(e) => setForm({ ...form, administrative_approval: e.target.value })}
            >
              <option value="false">Not granted</option>
              <option value="true">Granted</option>
            </select>
          </label>
          <div className="flex gap-2">
            <button className="btn" onClick={() => void evaluate()} disabled={busy !== null}>
              {busy === 'evaluate' ? 'Evaluating…' : 'Evaluate Eligibility'}
            </button>
            {canIssue && (
              <button className="btn btn-primary" onClick={() => void issue()} disabled={busy !== null}>
                {busy === 'issue' ? 'Issuing…' : 'Issue Certificate'}
              </button>
            )}
          </div>
          {error && <p className="text-sm text-red-600">{error}</p>}
        </div>
      </section>

      {result && (
        <section className="card mt-4 max-w-xl">
          <h2 className="text-sm font-semibold text-slate-500">
            Eligibility result:{' '}
            <span className={result.eligible ? 'text-green-700' : 'text-red-700'}>
              {result.eligible ? 'ELIGIBLE' : 'NOT ELIGIBLE'}
            </span>
          </h2>
          <ul className="mt-2 space-y-1 text-sm">
            {result.criteria_results.map((c, i) => (
              <li key={i} className="flex items-start gap-2">
                <span className={c.passed ? 'text-green-700' : 'text-red-700'}>
                  {c.passed ? '✓' : '✗'}
                </span>
                <span>
                  <strong>{c.type}</strong> — {c.detail}
                </span>
              </li>
            ))}
          </ul>
          {policies.length === 0 && (
            <p className="mt-3 text-xs text-slate-500">
              No completion policies configured yet — create one on the Certificates page.
              That needs permission to issue certificates.
            </p>
          )}
        </section>
      )}
    </div>
  )
}
