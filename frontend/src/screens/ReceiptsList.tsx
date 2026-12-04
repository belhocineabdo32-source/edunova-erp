import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type ReceiptConfig, type ReceiptItem, type TemplateItem } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-045 T5 — Receipts list + receipt configuration (template + optional
// numbering). Receipts are immutable Official Documents (type
// payment_receipt); print is a manual browser action on the detail screen.
export default function ReceiptsList() {
  const { user } = useAuth()
  const canGenerate = user?.permissions?.includes('receipt.generate') ?? false
  const canDownload = user?.permissions?.includes('receipt.download') ?? false
  const [receipts, setReceipts] = useState<ReceiptItem[] | null>(null)
  const [config, setConfig] = useState<ReceiptConfig | null>(null)
  const [templates, setTemplates] = useState<TemplateItem[]>([])
  const [configForm, setConfigForm] = useState({ template_id: '', template_version: '1', numbering_enabled: 'false', numbering_prefix: 'REC-' })
  const [error, setError] = useState<string | null>(null)
  const [listError, setListError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const load = async () => {
    setError(null)
    setListError(null)
    const [r, c, t] = await Promise.all([
      api.get<ReceiptItem[]>('/api/v1/receipts'),
      api.get<ReceiptConfig>('/api/v1/receipts/config'),
      api.get<TemplateItem[]>('/api/v1/templates'),
    ])
    if (!r.ok) {
      // A failed read is a failed read: it must not leave the loading state
      // running forever, and it must not read as "no receipts" (PA-01 P2-5).
      setListError(r.error?.message ?? `Could not load receipts (HTTP ${r.status}).`)
      setReceipts(null)
    } else {
      setReceipts(r.data ?? [])
    }
    if (c.ok && c.data) {
      setConfig(c.data)
      setConfigForm({
        template_id: c.data.template_id,
        template_version: String(c.data.template_version),
        numbering_enabled: c.data.numbering_enabled ? 'true' : 'false',
        numbering_prefix: c.data.numbering_prefix,
      })
    }
    if (t.ok && Array.isArray(t.data)) setTemplates(t.data)
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const saveConfig = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!configForm.template_id) {
      setError('Select a published receipt template.')
      return
    }
    setBusy(true)
    const r = await api.put<ReceiptConfig>('/api/v1/receipts/config', {
      template_id: configForm.template_id,
      template_version: Number(configForm.template_version),
      numbering_enabled: configForm.numbering_enabled === 'true',
      numbering_prefix: configForm.numbering_prefix,
    })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Failed to save receipt configuration')
      return
    }
    setConfig(r.data)
  }

  const download = async (receipt: ReceiptItem) => {
    const r = await api.getBinary(`/api/v1/receipts/${receipt.id}/download`)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Download failed')
      return
    }
    const url = URL.createObjectURL(r.data)
    const link = document.createElement('a')
    link.href = url
    link.download = `receipt-${receipt.id.slice(0, 8)}.${receipt.mime === 'application/pdf' ? 'pdf' : 'html'}`
    link.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div>
      <div className="card-header"><h1>Payment Receipts</h1></div>
      <div className="toolbar">
        <span className="text-muted">Immutable receipts — generated from confirmed Finance payments</span>
      </div>
      {listError ? <ErrorState message={listError} /> : null}
      {error ? <ErrorState message={error} /> : null}
      {canGenerate ? (
        <form className="card" onSubmit={saveConfig} style={{ marginBottom: 16 }}>
          <h3 style={{ marginBottom: 8 }}>Receipt configuration</h3>
          <div className="detail-grid">
            <div className="field">
              <label className="label" htmlFor="template_id">Receipt template (published)</label>
              <select id="template_id" className="select" style={{ width: '100%' }} value={configForm.template_id} onChange={(e) => setConfigForm({ ...configForm, template_id: e.target.value })}>
                <option value="">Select template</option>
                {templates.map((t) => <option key={t.id} value={t.id}>{t.code} · {t.name}</option>)}
              </select>
            </div>
            <div className="field">
              <label className="label" htmlFor="numbering_enabled">Numbering (optional)</label>
              <select id="numbering_enabled" className="select" style={{ width: '100%' }} value={configForm.numbering_enabled} onChange={(e) => setConfigForm({ ...configForm, numbering_enabled: e.target.value })}>
                <option value="false">Disabled</option>
                <option value="true">Enabled</option>
              </select>
            </div>
            <div className="field">
              <label className="label" htmlFor="numbering_prefix">Number prefix</label>
              <input id="numbering_prefix" className="input" style={{ width: '100%' }} maxLength={20} value={configForm.numbering_prefix} onChange={(e) => setConfigForm({ ...configForm, numbering_prefix: e.target.value })} />
            </div>
          </div>
          <div className="toolbar" style={{ marginTop: 12 }}>
            <button className="btn btn-primary" type="submit" disabled={busy}>Save configuration</button>
          </div>
          {config ? (
            <p className="text-muted" role="note" style={{ marginTop: 8 }}>
              Current: template {templates.find((t) => t.id === config.template_id)?.code ?? 'selected'} v{config.template_version}
              {config.numbering_enabled ? ` · numbering ${config.numbering_prefix}${String(config.next_sequence).padStart(6, '0')}` : ' · numbering disabled'}
            </p>
          ) : null}
        </form>
      ) : null}
      {!receipts && !listError ? <LoadingState label="Loading receipts…" /> : null}
      {receipts && receipts.length === 0 && !listError ? (
        <EmptyState title="No receipts" hint="Generate receipts from a recorded payment on the invoice screen." />
      ) : null}
      {receipts && receipts.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Receipt</th><th>Lifecycle</th><th>MIME</th><th>Size</th><th>Generated</th><th></th></tr>
            </thead>
            <tbody>
              {receipts.map((r) => (
                <tr key={r.id}>
                  <td><Link to={`/receipts/${r.id}`}>{r.generated_at ? `Receipt — ${new Date(r.generated_at).toLocaleDateString()}` : 'Receipt'}</Link></td>
                  <td><StatusBadge status={r.lifecycle} /></td>
                  <td>{r.mime}</td>
                  <td>{r.size} B</td>
                  <td>{r.generated_at ? new Date(r.generated_at).toLocaleString() : '—'}</td>
                  <td>{canDownload ? (
                    <button className="linklike" onClick={() => void download(r)}>Download</button>
                  ) : null}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}
