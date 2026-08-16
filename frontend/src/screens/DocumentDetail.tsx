import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type OfficialDocument } from '../api/client'
import { ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-045 T3 — generic Official Document detail: integrity metadata,
// retention metadata, snapshot summary, controlled download.
export default function DocumentDetail() {
  const { documentId } = useParams<{ documentId: string }>()
  const { user } = useAuth()
  const canDownload = user?.permissions?.includes('document.download') ?? false
  const canGenerate = user?.permissions?.includes('document.generate') ?? false

  const [doc, setDoc] = useState<OfficialDocument | null>(null)
  const [snapshot, setSnapshot] = useState<{
    template_version: number
    locale: string
    template_definition: string
  } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const [d, s] = await Promise.all([
        api.get<OfficialDocument>(`/api/v1/documents/${documentId}`),
        api.get<{ template_version: number; locale: string; template_definition: string }>(`/api/v1/documents/${documentId}/snapshot`),
      ])
      if (!d.ok || !d.data) {
        setError(d.error?.message ?? 'Document not found')
        return
      }
      setDoc(d.data)
      if (s.ok && s.data) setSnapshot(s.data)
    }
    void load()
  }, [documentId])

  const finalize = async () => {
    if (!window.confirm('Finalize this document? It becomes FINAL (immutable lifecycle state).')) return
    setBusy(true)
    const r = await api.post<OfficialDocument>(`/api/v1/documents/${documentId}/finalize`, {})
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Finalize failed')
      return
    }
    setDoc(r.data)
  }

  const download = async () => {
    const r = await api.getBinary(`/api/v1/documents/${documentId}/download`)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Download failed')
      return
    }
    const url = URL.createObjectURL(r.data)
    const link = document.createElement('a')
    link.href = url
    link.download = `${documentId}.${doc?.mime === 'application/pdf' ? 'pdf' : 'html'}`
    link.click()
    URL.revokeObjectURL(url)
  }

  if (!doc && !error) return <LoadingState label="Loading document…" />

  return (
    <div>
      <Link to="/documents">← Documents</Link>
      <h1 style={{ marginTop: 8 }}>Official Document</h1>
      {error ? <ErrorState message={error} /> : null}
      {doc ? (
        <div className="card">
          <div className="detail-grid">
            <div><span className="label">ID</span><div>{doc.id}</div></div>
            <div><span className="label">Lifecycle</span><div><StatusBadge status={doc.lifecycle} /></div></div>
            <div><span className="label">MIME / Size</span><div>{doc.mime} · {doc.size} B</div></div>
            <div><span className="label">Generated</span><div>{doc.generated_at ? new Date(doc.generated_at).toLocaleString() : '—'}</div></div>
            <div><span className="label">Retention</span><div>{doc.retention_class}{doc.retention_policy_ref ? ` · ${doc.retention_policy_ref}` : ''}</div></div>
            <div><span className="label">Replaces</span><div>{doc.replaces_document_id ?? '—'}</div></div>
            <div style={{ gridColumn: '1 / -1' }}>
              <span className="label">SHA-256</span>
              <div><code style={{ fontSize: 11 }}>{doc.sha256}</code></div>
            </div>
            {snapshot ? (
              <div style={{ gridColumn: '1 / -1' }}>
                <span className="label">Historical snapshot</span>
                <div>Template v{snapshot.template_version} · locale {snapshot.locale}</div>
                <details style={{ marginTop: 4 }}>
                  <summary>Definition content (frozen at generation)</summary>
                  <pre style={{ fontSize: 11, maxHeight: 160, overflow: 'auto', background: '#f9fafb', padding: 8 }}>{snapshot.template_definition}</pre>
                </details>
              </div>
            ) : null}
          </div>
          <div className="toolbar" style={{ marginTop: 16 }}>
            {canDownload ? (
              <button className="btn btn-primary" type="button" onClick={() => void download()}>Download</button>
            ) : null}
            {canGenerate && doc.lifecycle === 'GENERATED' ? (
              <button className="btn btn-secondary" type="button" disabled={busy} onClick={() => void finalize()}>Finalize</button>
            ) : null}
          </div>
        </div>
      ) : null}
    </div>
  )
}
