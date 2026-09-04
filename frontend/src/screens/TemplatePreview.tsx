import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type TemplateVersionItem } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// ADR-045 T1 — Template Preview.
// Renders the SAME sandboxed pipeline as production output, but preview
// is rendering-only: it NEVER issues a Certificate/Receipt/Official
// Document and never persists anything. Print is manual (browser print).
export default function TemplatePreview() {
  const { templateId, number } = useParams<{ templateId: string; number: string }>()
  const { user } = useAuth()
  const canView = user?.permissions?.includes('template.view') ?? false

  const [version, setVersion] = useState<TemplateVersionItem | null>(null)
  const [locales, setLocales] = useState<string[]>([])
  const [locale, setLocale] = useState('')
  const [payload, setPayload] = useState('{}')
  const [html, setHtml] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const frameRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<TemplateVersionItem>(`/api/v1/templates/${templateId}/versions/${number}`)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Version not found')
        return
      }
      setVersion(r.data)
      const data = r.data
      const keys = Object.keys(data.definition?.localization_variants ?? {})
      setLocales(keys)
      const def = keys.find((k) => (data.definition?.localization_variants[k] as { default?: boolean })?.default) ?? keys[0]
      setLocale(def ?? '')
      setPayload(JSON.stringify({ name: 'Sample Name' }, null, 2))
    }
    void load()
  }, [templateId, number])

  if (!canView) {
    return <EmptyState title="No access" hint={permissionDenied('template.view', { contact: true })} />
  }

  const render = async () => {
    setError(null)
    let parsed: unknown
    try {
      parsed = JSON.parse(payload)
    } catch {
      setError('Invalid JSON in the sample payload.')
      return
    }
    setBusy(true)
    const r = await api.post<string>(`/api/v1/templates/${templateId}/versions/${number}/preview`, {
      locale: locale === '' ? null : locale,
      payload: parsed as Record<string, unknown>,
    })
    setBusy(false)
    if (!r.ok) {
      setError(r.error?.message ?? 'Preview failed')
      return
    }
    setHtml(r.data ?? '')
  }

  const downloadPdf = async () => {
    setError(null)
    let parsed: unknown
    try {
      parsed = JSON.parse(payload)
    } catch {
      setError('Invalid JSON in the sample payload.')
      return
    }
    setBusy(true)
    const r = await api.postBinary(`/api/v1/templates/${templateId}/versions/${number}/pdf`, {
      locale: locale === '' ? null : locale,
      payload: parsed as Record<string, unknown>,
    })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'PDF failed')
      return
    }
    const url = URL.createObjectURL(r.data)
    window.open(url, '_blank')
  }

  if (!version && !error) return <LoadingState label="Loading version…" />

  return (
    <div>
      <Link to={`/templates/${templateId}`}>← Versions</Link>
      <h1 style={{ marginTop: 8 }}>Preview — v{number} ({version?.status ?? ''})</h1>
      {version && version.status !== 'DRAFT' ? null : (
        <div className="alert alert-info" role="note">Draft preview — publish the version to freeze it.</div>
      )}
      {error ? <ErrorState message={error} /> : null}
      <div className="card">
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="locale">Locale</label>
            <select id="locale" className="select" style={{ width: '100%' }} value={locale} onChange={(e) => setLocale(e.target.value)}>
              {locales.map((l) => <option key={l} value={l}>{l}</option>)}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="payload">Sample payload (JSON — validated against the allowed schema)</label>
            <textarea id="payload" className="input" style={{ width: '100%', minHeight: 100, fontFamily: 'monospace' }} value={payload} onChange={(e) => setPayload(e.target.value)} />
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 12 }}>
          <button className="btn btn-primary" type="button" disabled={busy} onClick={() => void render()}>Render preview</button>
          <button className="btn btn-secondary" type="button" disabled={busy || !html} onClick={() => window.print()}>Print</button>
          <button className="btn btn-secondary" type="button" disabled={busy} onClick={() => void downloadPdf()}>Open PDF</button>
        </div>
        {html !== null ? (
          <div ref={frameRef} className="preview-frame" style={{ marginTop: 16, border: '1px solid #e5e7eb', padding: 16, background: '#fff' }}>
            <div dangerouslySetInnerHTML={{ __html: html }} />
          </div>
        ) : null}
      </div>
    </div>
  )
}
