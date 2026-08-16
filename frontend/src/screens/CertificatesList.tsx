import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  api,
  type CertificateConfig,
  type CertificateItem,
  type CompletionPolicy,
  type TemplateItem,
} from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-045 T4 — Certificates: list + configuration (published template +
// locale + OPTIONAL numbering + eligible Levels + active Completion
// Policy). "Evaluate Eligibility", "Issue Certificate", "Revoke" and
// "Reissue" are always distinct actions (never conflated in the UI).
export default function CertificatesList() {
  const { user } = useAuth()
  const canIssue = user?.permissions?.includes('certificate.issue') ?? false
  const [certificates, setCertificates] = useState<CertificateItem[] | null>(null)
  const [config, setConfig] = useState<CertificateConfig | null>(null)
  const [policies, setPolicies] = useState<CompletionPolicy[]>([])
  const [templates, setTemplates] = useState<TemplateItem[]>([])
  const [configForm, setConfigForm] = useState({
    template_id: '',
    template_version: '1',
    numbering_enabled: 'false',
    numbering_prefix: 'CERT-',
    eligible_level_ids: '',
    active_policy_id: '',
  })
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const load = async () => {
    setError(null)
    const [r, c, p, t] = await Promise.all([
      api.get<CertificateItem[]>('/api/v1/certificates'),
      api.get<CertificateConfig>('/api/v1/certificates/config'),
      api.get<CompletionPolicy[]>('/api/v1/certificates/policies'),
      api.get<TemplateItem[]>('/api/v1/templates'),
    ])
    if (r.ok) setCertificates(r.data ?? [])
    if (p.ok) setPolicies(p.data ?? [])
    if (t.ok) setTemplates(t.data ?? [])
    if (c.ok && c.data) {
      setConfig(c.data)
      setConfigForm({
        template_id: c.data.template_id,
        template_version: String(c.data.template_version),
        numbering_enabled: c.data.numbering_enabled ? 'true' : 'false',
        numbering_prefix: c.data.numbering_prefix,
        eligible_level_ids: c.data.eligible_level_ids.join(', '),
        active_policy_id: c.data.active_policy_id ?? '',
      })
    }
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const saveConfig = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!configForm.template_id || !configForm.active_policy_id) {
      setError('Select a published template and an active completion policy.')
      return
    }
    setBusy(true)
    const r = await api.put<CertificateConfig>('/api/v1/certificates/config', {
      template_id: configForm.template_id,
      template_version: Number(configForm.template_version),
      numbering_enabled: configForm.numbering_enabled === 'true',
      numbering_prefix: configForm.numbering_prefix,
      eligible_level_ids: configForm.eligible_level_ids
        .split(',')
        .map((v) => v.trim())
        .filter(Boolean),
      active_policy_id: configForm.active_policy_id,
    })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Failed to save certificate configuration')
      return
    }
    setConfig(r.data)
  }

  if (certificates === null && !error) return <LoadingState label="Loading certificates…" />
  if (error && certificates === null) return <ErrorState message={error} />

  return (
    <div>
      <div className="mb-4 flex items-center justify-between">
        <h1 className="text-xl font-semibold">Certificates</h1>
        {canIssue && (
          <Link to="/certificates/eligibility" className="btn btn-primary">
            Evaluate Eligibility / Issue
          </Link>
        )}
      </div>

      {canIssue && (
        <section className="card mb-6">
          <h2 className="text-sm font-semibold text-slate-500">
            Certificate configuration (template · optional numbering · eligible Levels · policy)
          </h2>
          <form onSubmit={saveConfig} className="mt-3 grid gap-3 md:grid-cols-3">
            <label className="block text-sm">
              Published template
              <select
                className="input mt-1"
                value={configForm.template_id}
                onChange={(e) => {
                  const t = templates.find((x) => x.id === e.target.value)
                  setConfigForm({ ...configForm, template_id: e.target.value, template_version: String(t?.latest_version ?? 1) })
                }}
              >
                <option value="">— select —</option>
                {templates.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.code} (v{t.latest_version})
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm">
              Completion policy
              <select
                className="input mt-1"
                value={configForm.active_policy_id}
                onChange={(e) => setConfigForm({ ...configForm, active_policy_id: e.target.value })}
              >
                <option value="">— select —</option>
                {policies.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} ({p.code}) v{p.version}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm">
              Eligible Level IDs (comma-separated)
              <input
                className="input mt-1"
                value={configForm.eligible_level_ids}
                onChange={(e) => setConfigForm({ ...configForm, eligible_level_ids: e.target.value })}
                placeholder="lvl-1, lvl-3"
              />
            </label>
            <label className="block text-sm">
              Optional numbering
              <select
                className="input mt-1"
                value={configForm.numbering_enabled}
                onChange={(e) => setConfigForm({ ...configForm, numbering_enabled: e.target.value })}
              >
                <option value="false">Disabled (no number)</option>
                <option value="true">Enabled</option>
              </select>
            </label>
            <label className="block text-sm">
              Number prefix (when enabled)
              <input
                className="input mt-1"
                value={configForm.numbering_prefix}
                onChange={(e) => setConfigForm({ ...configForm, numbering_prefix: e.target.value })}
              />
            </label>
            <div className="flex items-end">
              <button className="btn btn-primary" disabled={busy}>
                {busy ? 'Saving…' : config ? 'Update configuration' : 'Save configuration'}
              </button>
            </div>
          </form>
          {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
          {config && (
            <p className="mt-3 text-xs text-slate-500">
              Next sequence: {config.next_sequence} · eligible levels:{' '}
              {config.eligible_level_ids.length > 0 ? config.eligible_level_ids.join(', ') : 'none'}
            </p>
          )}
        </section>
      )}

      {certificates === null ? (
        <LoadingState label="Loading certificates…" />
      ) : certificates.length === 0 ? (
        <EmptyState title="No certificates issued yet." />
      ) : (
        <table className="table">
          <thead>
            <tr>
              <th>Certificate</th>
              <th>Achievement context</th>
              <th>Number</th>
              <th>Lifecycle</th>
              <th>Issued</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {certificates.map((c) => (
              <tr key={c.id}>
                <td>
                  <Link to={`/certificates/${c.id}`} className="font-medium text-blue-700">
                    {c.id.slice(0, 8)}…
                  </Link>
                </td>
                <td>
                  {c.achievement_context_type} <span className="text-xs text-slate-500">({c.context_ref})</span>
                  {c.reissued_from_id && (
                    <span className="ml-1 text-xs text-amber-600">reissue</span>
                  )}
                </td>
                <td>{c.certificate_number ?? '—'}</td>
                <td>
                  <StatusBadge status={c.lifecycle.toLowerCase()} />
                </td>
                <td className="text-xs">{c.issued_at ? new Date(c.issued_at).toLocaleString() : '—'}</td>
                <td>
                  <Link to={`/certificates/${c.id}`} className="btn btn-sm">
                    View
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}
