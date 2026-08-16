import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type OfficialDocument } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-045 T3 — generic Official Documents list (foundation UI).
// No certificate/receipt-specific semantics — this is the generic
// immutable-document management surface.
export default function DocumentsList() {
  const { user } = useAuth()
  const canDownload = user?.permissions?.includes('document.download') ?? false
  const [documents, setDocuments] = useState<OfficialDocument[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<OfficialDocument[]>('/api/v1/documents')
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load documents')
        return
      }
      setDocuments(r.data ?? [])
    }
    void load()
  }, [])

  const download = async (doc: OfficialDocument) => {
    const r = await api.getBinary(`/api/v1/documents/${doc.id}/download`)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Download failed')
      return
    }
    const url = URL.createObjectURL(r.data)
    const a = document.createElement('a')
    a.href = url
    a.download = `${doc.id}.${doc.mime === 'application/pdf' ? 'pdf' : 'html'}`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div>
      <div className="card-header"><h1>Official Documents</h1></div>
      <div className="toolbar">
        <span className="text-muted">Immutable official documents — historical snapshots preserved</span>
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!documents && !error ? <LoadingState label="Loading documents…" /> : null}
      {documents && documents.length === 0 ? (
        <EmptyState title="No official documents" hint="Official documents are generated through the API foundation." />
      ) : null}
      {documents && documents.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>ID</th><th>Type</th><th>Lifecycle</th><th>MIME</th><th>Size</th><th>Created</th><th>SHA-256</th><th></th></tr>
            </thead>
            <tbody>
              {documents.map((d) => (
                <tr key={d.id}>
                  <td><Link to={`/documents/${d.id}`}>{d.id.slice(0, 8)}…</Link></td>
                  <td>{d.document_type}</td>
                  <td><StatusBadge status={d.lifecycle} /></td>
                  <td>{d.mime}</td>
                  <td>{d.size} B</td>
                  <td>{d.generated_at ? new Date(d.generated_at).toLocaleString() : '—'}</td>
                  <td><code style={{ fontSize: 11 }}>{d.sha256.slice(0, 12)}…</code></td>
                  <td>{canDownload ? (
                    <button className="linklike" onClick={() => void download(d)}>Download</button>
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
