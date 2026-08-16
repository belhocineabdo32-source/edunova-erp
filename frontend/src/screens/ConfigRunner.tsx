import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type ReportConfig } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-045 T2 — generic runner for Reports and Operational Forms.
// Enter typed parameters → Preview (HTML) / Open PDF / Export Excel.
// Browser print is manual. Preview is rendering-only — never issues a
// business document.
export default function ConfigRunner({ category }: { category: 'reports' | 'operational-forms' }) {
  const { itemId } = useParams<{ itemId: string }>()
  const { user } = useAuth()
  const perm = category === 'reports' ? 'report' : 'operational_form'
  const canView = user?.permissions?.includes(`${perm}.view`) ?? false
  const canGenerate = user?.permissions?.includes(`${perm}.generate`) ?? false
  const canExport = user?.permissions?.includes(perm === 'report' ? 'report.export' : 'operational_form.generate') ?? false

  const [item, setItem] = useState<ReportConfig | null>(null)
  const [parameters, setParameters] = useState('{}')
  const [html, setHtml] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<ReportConfig>(`/api/v1/${category}/${itemId}`)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Not found')
        return
      }
      setItem(r.data)
      setParameters(JSON.stringify(r.data.default_parameters ?? {}, null, 2))
    }
    void load()
  }, [category, itemId])

  if (!canView) {
    return <EmptyState title="No access" hint={`You need ${perm}.view.`} />
  }

  const run = async (action: 'preview' | 'pdf' | 'excel') => {
    setError(null)
    let parsed: Record<string, unknown>
    try {
      parsed = JSON.parse(parameters)
    } catch {
      setError('Invalid JSON in parameters.')
      return
    }
    setBusy(true)
    if (action === 'preview') {
      const r = await api.post<string>(`/api/v1/${category}/${itemId}/preview`, { parameters: parsed })
      setBusy(false)
      if (!r.ok) {
        setError(r.error?.message ?? 'Preview failed')
        return
      }
      setHtml(r.data ?? '')
      return
    }
    const endpoint = action === 'pdf' ? 'pdf' : 'excel'
    const r = await api.postBinary(`/api/v1/${category}/${itemId}/${endpoint}`, { parameters: parsed })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? `${endpoint} failed`)
      return
    }
    const url = URL.createObjectURL(r.data)
    window.open(url, '_blank')
  }

  if (!item && !error) return <LoadingState label="Loading…" />

  return (
    <div>
      <Link to={`/${category}`}>← {category === 'reports' ? 'Reports' : 'Operational Forms'}</Link>
      <h1 style={{ marginTop: 8 }}>{item?.name ?? 'Run'}</h1>
      {error ? <ErrorState message={error} /> : null}
      <div className="card">
        <div className="field">
          <label className="label" htmlFor="parameters">Parameters (JSON — validated against the data source)</label>
          <textarea id="parameters" className="input" style={{ width: '100%', minHeight: 110, fontFamily: 'monospace' }} value={parameters} onChange={(e) => setParameters(e.target.value)} />
          <p className="text-muted" role="note" style={{ marginTop: 4 }}>
            Data source: <code>{item?.data_source_code}</code> · Template v{item?.template_version}
          </p>
        </div>
        <div className="toolbar" style={{ marginTop: 12 }}>
          <button className="btn btn-primary" type="button" disabled={busy} onClick={() => void run('preview')}>Preview</button>
          <button className="btn btn-secondary" type="button" disabled={busy || !canGenerate} onClick={() => void run('pdf')}>Open PDF</button>
          <button className="btn btn-secondary" type="button" disabled={busy || !canExport} onClick={() => void run('excel')}>Export Excel</button>
          <button className="btn btn-secondary" type="button" disabled={busy || !html} onClick={() => window.print()}>Print</button>
        </div>
        {html !== null ? (
          <div style={{ marginTop: 16, border: '1px solid #e5e7eb', padding: 16, background: '#fff' }}>
            <div dangerouslySetInnerHTML={{ __html: html }} />
          </div>
        ) : null}
      </div>
    </div>
  )
}
